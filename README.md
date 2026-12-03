# 🖼️ Ren'Py ImageForge

![RenPy ImageForge](img/banner.jpeg)

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![GUI](https://img.shields.io/badge/GUI-PySide6-green)
![Status](https://img.shields.io/badge/Status-Active-brightgreen)
[![🇮🇹 Italiano](https://img.shields.io/badge/🇮🇹-Italiano-green?style=flat-square)](README.it.md)

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/S6S21U9QDE)
> A GUI tool for **AI upscaling** (Real-ESRGAN ncnn/Vulkan), aspect-ratio cropping and batch image processing — with deep **Ren'Py game integration**: archive extraction, image scanning, in-place replacement. Runs on macOS, Linux and Windows.

![RenPy ImageForge GUI](img/gui.png)

**[Download the latest release](https://github.com/huchukato/RenPy-ImageForge/releases/latest)**

---

## ✨ Features

| Feature | Description |
|---|---|
| ⚡ **Pure upscale presets** | `x2` / `x4` buttons: AI upscale only — no crop, no resize, keeps the source format. Output lands next to the input as `name_x2.jpg` |
| 🎯 **Fit-to presets** | `1080p` / `1440p` / `4K` / `Custom` — every image fits inside the target box keeping its aspect ratio (landscape and portrait alike) |
| ✂️ **Aspect-ratio crop** | Presets (16:9, 2:3, 1:1, …) or custom, with a compact 9-point anchor grid |
| 🤖 **Real-ESRGAN AI** | Bundled ncnn/Vulkan binary + models — no install. Metal on Apple Silicon, Vulkan elsewhere. Smart-skip uses LANCZOS when AI isn't needed |
| 🎮 **Ren'Py scan** | Extracts `.rpa`, decompiles `.rpyc`, finds images used in `scene`/`show` only — no menus, buttons or UI clutter |
| 📥 **In-place overwrite** | Processed images overwrite the originals in `game/` (Ren'Py prefers loose files over archives) with automatic ZIP backup |
| 📦 **Export ZIP** | Package the processed images as `GameName-HD.zip` — ready to share with other owners of the game |
| 🗂️ **Flexible output** | Save to a folder, or next to each source file with an automatic `_xN` suffix. Format: webp/png/jpg or *same as source* |
| 🌐 **EN / IT / ES UI** | English, Italian and Spanish interface |

---

## 🚀 Quick Start

**macOS / Linux:**
```bash
./start.sh
```

**Windows:**
```bat
start.bat
```

`uv` creates the venv and installs dependencies from `pyproject.toml` on first run.

---

## 🔧 Workflows

### Upscale a single image (or a folder of them)

1. Drag the image(s) in, or use `+ File` / `+ Folder`
2. Click **`x2`** or **`x4`** in the *Upscale* row
3. **Start processing** — you get `name_x2.ext` next to the source, same format, no crop, no resize

### Upscale a Ren'Py game to 1080p/1440p

1. **Scan Ren'Py game…** — select the `.app` or game folder
2. The tool extracts archives, decompiles scripts and lists the images actually shown in `scene`/`show` statements
3. Filter *non-full-HD*, select, add to batch
4. Pick a **Fit to** preset (e.g. `1440p`) — all images come out at exactly that box, aspect preserved
5. Output is already on **Overwrite in game** — press Start. Originals are backed up to `imageforge_backup.zip` first
6. Optional: **Export ZIP for distribution** to share the HD patch

### Per-image pipeline

```
source ──crop (aspect + anchor)──> ──AI upscale xN──> ──fit-to resize──> output
```

The final resize is *fit-inside*: the target is a bounding box, never a distortion. If the AI isn't needed (source already larger than target), it's skipped automatically.

---

## 🤖 Real-ESRGAN models

| Model | Best for | Scales |
|---|---|---|
| `realesr-animevideov3` | Anime/illustrations, fast (default) | 2 / 3 / 4 |
| `realesrgan-x4plus` | Photorealistic/general, high quality | 4 |
| `realesrgan-x4plus-anime` | Anime, high quality | 4 |

The UI keeps model and scale consistent automatically (x4-only models force scale 4). Model descriptions appear on hover in the dropdown.

---

## 🛠️ Build

```bash
./build.sh              # full build + all packages
./build.sh --mac-only   # macOS only (DMG + ZIP)
./build.sh --source     # source distributions only
```

Output in `dist/`: DMG, ZIP, TAR.GZ for macOS / Windows / Linux.

---

## ⚙️ Notes

- **Ren'Py tools**: uses UnRen Tools (`rpatool` + `unrpyc`) from the sibling [`RenPy-Fan-Video`](https://github.com/huchukato/RenPy-Fan-Video) project. Override path with `UNREN_TOOLS_DIR`
- **Env overrides**: `REALESRGAN_BIN`, `REALESRGAN_MODELS`, `PYTHON`
- **Restore Backup** button rolls back an in-place batch from the automatic ZIP

See [CHANGELOG.md](CHANGELOG.md) for the release history.

---

## 🙏 Credits

- Tool by **[huchukato](https://f95zone.to/members/huchukato.11155677/)** (F95Zone)
- UnRen Tools by **huchukato, goobdoob, jimmy5 & Sam**
- unrpyc by **[CensoredUsername](https://github.com/CensoredUsername/unrpyc)**, updated by **huchukato** for Ren'Py 8.5/8.6 decompilation ([fork](https://github.com/huchukato/unrpyc))
- [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) ncnn/Vulkan builds by **xinntao**
