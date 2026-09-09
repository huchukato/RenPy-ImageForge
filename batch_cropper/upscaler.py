"""Wrapper per Real-ESRGAN ncnn-vulkan (binario esterno).

Su Apple Silicon usa Metal via MoltenVK. Il binario e i modelli sono
bundled in vendor/realesrgan-ncnn-vulkan/.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

from PIL import Image


# Modelli disponibili nel bundle
MODELS = {
    "realesrgan-x4plus": "Foto generali - alta qualità (solo x4)",
    "realesr-animevideov3": "Anime/video - veloce, buono per illustrazioni",
    "realesrgan-x4plus-anime": "Anime/illustrazioni - alta qualità (solo x4)",
}

VALID_SCALES = (2, 3, 4)
MODELS_ONLY_4X = {"realesrgan-x4plus", "realesrgan-x4plus-anime"}


def _auto_tile_size(width: int, height: int) -> int:
    """Calcola un tile size che minimizzi le cuciture di tiling.

    Su GPU moderne (incluso Apple Silicon con memoria unificata) possiamo
    usare tile grandi. Per immagini fino a 2K usiamo un singolo tile,
    altrimenti un tile grande ma ragionevole per evitare artefatti ai bordi.
    """
    max_dim = max(width, height)
    if max_dim <= 1024:
        return 1024
    if max_dim <= 2048:
        return 2048
    return 2048


def _is_gpu_oom(line: str) -> bool:
    """True se la linea di log indica out-of-memory della GPU/Vulkan."""
    low = line.lower()
    return any(
        marker in low
        for marker in (
            "vk_error_device_lost",
            "insufficient memory",
            "outofmemory",
            "out of memory",
        )
    )


def _has_fatal_error(lines: list[str]) -> bool:
    """True se l'output contiene un errore fatale di Real-ESRGAN."""
    for line in lines:
        low = line.lower()
        if "vk_error" in low or "insufficient memory" in low or "failed" in low:
            return True
    return False


@dataclass
class UpscaleSettings:
    enabled: bool = False
    scale: int = 2
    model: str = "realesrgan-x4plus"
    tile_size: int = 0  # 0 = auto
    output_format: str = "png"  # formato intermedio per upscaler
    tta: bool = False


def _vendor_root() -> Path:
    """Root del progetto (4 livelli sopra questo file: batch_cropper/upscaler.py
    -> batch_cropper/ -> progetto/)."""
    return Path(__file__).resolve().parent.parent


def find_realesrgan_binary() -> str | None:
    """Trova il binario realesrgan-ncnn-vulkan.

    Ordine di ricerca:
    1. Variabile d'ambiente REALESRGAN_BIN
    2. vendor/realesrgan-ncnn-vulkan/realesrgan-ncnn-vulkan (bundle)
    3. PATH di sistema
    """
    env = os.environ.get("REALESRGAN_BIN")
    if env and os.path.isfile(env):
        return env

    bundled = _vendor_root() / "vendor" / "realesrgan-ncnn-vulkan" / "realesrgan-ncnn-vulkan"
    if bundled.is_file():
        return str(bundled)

    found = shutil.which("realesrgan-ncnn-vulkan")
    return found


def find_models_dir() -> str | None:
    """Trova la cartella models/ per Real-ESRGAN."""
    env = os.environ.get("REALESRGAN_MODELS")
    if env and os.path.isdir(env):
        return env

    bundled = _vendor_root() / "vendor" / "realesrgan-ncnn-vulkan" / "models"
    if bundled.is_dir():
        return str(bundled)

    return None


def is_available() -> bool:
    """True se binario + modelli sono disponibili."""
    return find_realesrgan_binary() is not None and find_models_dir() is not None


def upscale(src_path: str, dst_path: str, settings: UpscaleSettings,
            on_progress=None) -> Tuple[int, int]:
    """Esegue l'upscaling di una singola immagine.

    Ritorna la dimensione finale (w, h). Solleva RuntimeError se Real-ESRGAN
    non è disponibile o l'esecuzione fallisce.
    """
    binary = find_realesrgan_binary()
    models = find_models_dir()
    if not binary or not models:
        raise RuntimeError(
            "Real-ESRGAN non trovato. Imposta REALESRGAN_BIN e REALESRGAN_MODELS "
            "oppure installa il bundle in vendor/."
        )

    if settings.scale not in VALID_SCALES:
        raise RuntimeError(f"Scala non valida: {settings.scale}. Validi: {VALID_SCALES}")

    if settings.model in MODELS_ONLY_4X and settings.scale != 4:
        raise RuntimeError(
            f"Il modello {settings.model} supporta solo scala x4. "
            "Usa scale=4 oppure scegli realesr-animevideov3."
        )

    # Tile size: 0 = calcolo automatico in base alla dimensione dell'immagine.
    # Così l'utente non deve mai toccare il valore a mano.
    with Image.open(src_path) as img:
        img_w, img_h = img.size
    tile_size = settings.tile_size if settings.tile_size > 0 else _auto_tile_size(img_w, img_h)
    min_tile = 256

    # Assicura estensione coerente con output_format fin da ora per la cleanup.
    base, _ = os.path.splitext(dst_path)
    expected = f"{base}.{settings.output_format}"

    while True:
        cmd = [
            binary,
            "-i", src_path,
            "-o", dst_path,
            "-s", str(settings.scale),
            "-n", settings.model,
            "-m", models,
            "-t", str(tile_size),
            "-f", settings.output_format,
        ]
        if settings.tta:
            cmd.append("-x")

        proc = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=1,
        )
        assert proc.stdout is not None
        output_lines: list[str] = []
        for line in proc.stdout:
            line = line.rstrip()
            if not line:
                continue
            output_lines.append(line)
            if on_progress is not None:
                on_progress(line)
        proc.wait()

        oom = any(_is_gpu_oom(line) for line in output_lines)
        fatal = _has_fatal_error(output_lines)

        if proc.returncode == 0 and not fatal:
            break

        # Rimuovi eventuale output parziale prima di riprovare o fallire.
        for candidate in (expected, dst_path):
            try:
                os.remove(candidate)
            except FileNotFoundError:
                pass

        if oom and tile_size > min_tile:
            tile_size = max(tile_size // 2, min_tile)
            if on_progress is not None:
                on_progress(f"GPU OOM, riprovo con tile size={tile_size}")
            continue

        raise RuntimeError(
            "Real-ESRGAN fallito:\n" + "\n".join(output_lines[-20:])
        )

    if os.path.exists(expected):
        dst_path = expected

    with Image.open(dst_path) as img:
        return img.size


def status_message() -> str:
    """Messaggio di stato leggibile per la GUI."""
    binary = find_realesrgan_binary()
    models = find_models_dir()
    if binary and models:
        return f"Real-ESRGAN pronto (Metal/MoltenVK)\n  binario: {binary}\n  modelli: {models}"
    missing = []
    if not binary:
        missing.append("binario")
    if not models:
        missing.append("modelli")
    return f"Real-ESRGAN non disponibile (manca: {', '.join(missing)})"
