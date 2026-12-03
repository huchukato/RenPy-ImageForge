# 🖼️ Ren'Py ImageForge

![RenPy ImageForge](img/banner.jpeg)

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![GUI](https://img.shields.io/badge/GUI-PySide6-green)
![Status](https://img.shields.io/badge/Status-Active-brightgreen)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧-English-blue?style=flat-square)](README.md)

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/S6S21U9QDE)
> Tool con GUI per **upscaling AI** (Real-ESRGAN ncnn/Vulkan), crop ad aspect ratio e processing batch di immagini — con **integrazione Ren'Py** profonda: estrazione archivi, scansione immagini, sostituzione in-place. Funziona su macOS, Linux e Windows.

![GUI di RenPy ImageForge](img/gui.png)

**[Scarica l'ultima release](https://github.com/huchukato/RenPy-ImageForge/releases/latest)**

---

## ✨ Funzionalità

| Funzione | Descrizione |
|---|---|
| ⚡ **Preset upscale puro** | Bottoni `x2` / `x4`: solo upscale AI — niente crop, niente resize, formato sorgente mantenuto. Il risultato va accanto all'input come `nome_x2.jpg` |
| 🎯 **Preset fit-to** | `1080p` / `1440p` / `4K` / `Custom` — ogni immagine entra nel box target mantenendo le proporzioni (landscape e portrait) |
| ✂️ **Crop ad aspect ratio** | Preset (16:9, 2:3, 1:1, …) o custom, con griglia di ancoraggio compatta a 9 punti |
| 🤖 **AI Real-ESRGAN** | Binario ncnn/Vulkan + modelli bundled — niente installazione. Metal su Apple Silicon, Vulkan altrove. Smart-skip usa LANCZOS quando l'AI non serve |
| 🎮 **Scan Ren'Py** | Estrae `.rpa`, decompila `.rpyc`, trova solo le immagini usate in `scene`/`show` — niente menu, bottoni o UI |
| 📥 **Sovrascrittura in-place** | Le immagini processate sovrascrivono le originali in `game/` (Ren'Py preferisce i file sciolti agli archivi) con backup ZIP automatico |
| 📦 **Export ZIP** | Impacchetta le immagini processate come `NomeGioco-HD.zip` — pronto da condividere con altri possessori del gioco |
| 🗂️ **Output flessibile** | Salva in una cartella o accanto a ogni file sorgente con suffisso automatico `_xN`. Formato: webp/png/jpg o *come sorgente* |
| 🌐 **UI EN / IT / ES** | Interfaccia in inglese, italiano e spagnolo |

---

## 🚀 Avvio

**macOS / Linux:**
```bash
./start.sh
```

**Windows:**
```bat
start.bat
```

`uv` crea il venv e installa le dipendenze da `pyproject.toml` al primo avvio.

---

## 🔧 Workflow

### Upscalare una singola immagine (o una cartella)

1. Trascina le immagini, o usa `+ File` / `+ Cartella`
2. Clicca **`x2`** o **`x4`** nella riga *Upscale*
3. **Avvia elaborazione** — ottieni `nome_x2.est` accanto al sorgente, stesso formato, niente crop, niente resize

### Upscalare un gioco Ren'Py a 1080p/1440p

1. **Scansiona gioco Ren'Py…** — seleziona la `.app` o la cartella del gioco
2. Il tool estrae gli archivi, decompila gli script ed elenca le immagini realmente mostrate in `scene`/`show`
3. Filtra *non-full-HD*, seleziona, aggiungi al batch
4. Scegli un preset **Fit to** (es. `1440p`) — tutte le immagini escono esattamente in quel box, proporzioni mantenute
5. L'output è già su **Sovrascrivi nel gioco** — premi Avvia. Gli originali vengono prima salvati in `imageforge_backup.zip`
6. Opzionale: **Export ZIP per distribuzione** per condividere la patch HD

### Pipeline per-immagine

```
sorgente ──crop (aspect + anchor)──> ──upscale AI xN──> ──resize fit──> output
```

Il resize finale è *fit-inside*: il target è un bounding box, mai una distorsione. Se l'AI non serve (sorgente già più grande del target), viene saltata automaticamente.

---

## 🤖 Modelli Real-ESRGAN

| Modello | Ideale per | Scale |
|---|---|---|
| `realesr-animevideov3` | Anime/illustrazioni, veloce (default) | 2 / 3 / 4 |
| `realesrgan-x4plus` | Foto realistiche/generali, alta qualità | 4 |
| `realesrgan-x4plus-anime` | Anime, alta qualità | 4 |

L'UI mantiene modello e scala coerenti automaticamente (i modelli solo-x4 forzano la scala 4). Le descrizioni dei modelli compaiono al passaggio del mouse nel dropdown.

---

## 🛠️ Build

```bash
./build.sh              # build completo + tutti i pacchetti
./build.sh --mac-only   # solo macOS (DMG + ZIP)
./build.sh --source     # solo distribuzioni sorgente
```

Output in `dist/`: DMG, ZIP, TAR.GZ per macOS / Windows / Linux.

---

## ⚙️ Note

- **Tool Ren'Py**: usa gli UnRen Tools (`rpatool` + `unrpyc`) dal progetto fratello [`RenPy-Fan-Video`](https://github.com/huchukato/RenPy-Fan-Video). Path personalizzabile con `UNREN_TOOLS_DIR`
- **Override ambiente**: `REALESRGAN_BIN`, `REALESRGAN_MODELS`, `PYTHON`
- Il pulsante **Ripristina Backup** annulla un batch in-place partendo dallo ZIP automatico

Vedi [CHANGELOG.md](CHANGELOG.md) per la cronologia delle release.

---

## 🙏 Crediti

- Tool di **[huchukato](https://f95zone.to/members/huchukato.11155677/)** (F95Zone)
- UnRen Tools di **huchukato, goobdoob, jimmy5 & Sam**
- unrpyc di **[CensoredUsername](https://github.com/CensoredUsername/unrpyc)**, aggiornato da **huchukato** per la decompilazione Ren'Py 8.5/8.6 ([fork](https://github.com/huchukato/unrpyc))
- Build ncnn/Vulkan di [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) di **xinntao**
