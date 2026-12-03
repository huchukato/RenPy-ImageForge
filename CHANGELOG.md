# Changelog

All RenPy ImageForge releases with their respective release notes.

---

## [0.4.0] — 2026-12-03

GUI redesign release: the settings panel now mirrors the real processing pipeline, the app wears the logo's palette and artwork, and pure AI upscaling is a two-click operation.

### Added

- **Pure upscale presets `x2`/`x4`**: AI upscale only — no crop, no resize, keeps the source format. Output lands next to the input as `name_xN.ext`. Empty destination now means "same folder as the source" with automatic `_xN`/`_out` suffix.
- **Fit-to target presets**: `1080p`/`1440p`/`4K`/`Custom`/`Original` — every image fits inside the target box preserving aspect ratio (portraits are no longer squashed to landscape).
- **Output modes**: "Overwrite in game (Ren'Py)" vs "Save to folder" radio — the panel adapts to the context; **Export ZIP for distribution** packages processed images as `GameName-HD.zip` ready to share.
- **Window background** painted from the logo artwork (cover-scaled on resize, dimmed veil, semi-transparent panels) + new theme from the logo palette (charcoal/steel/teal).
- **Info dialog** with banner, author/license, GitHub link and BuyMeACoffee button (ⓘ button + Help → About).
- **macOS Dock icon** for dev runs via `NSApplication.setApplicationIconImage` (ctypes, no extra deps).
- Input column rebuilt: clear sources (`+ File` / `+ Folder` / `Scan Ren'Py game…`), empty-state hint, image counter, compact Remove/Clear.

### Changed

- Settings panel reorganized in true pipeline order: target → `1 · Crop` → `2 · AI Upscale` → `3 · Output`, with a live summary line; advanced options (tile size, TTA) collapsed.
- Model combo shows names only; descriptions moved to localized (EN/IT/ES) hover tooltips.
- Anchor selector replaced by a compact 9-dot grid widget.
- Smart-skip now uses `min()` scale factor: oversized images are resized with LANCZOS instead of wasting an AI pass.
- New README (EN/IT) with banner, badges and feature table.
- `format` option "Same as source" available in folder mode.

### Fixed

- `.rpa` re-extraction: a stale `.rpa.extracted` marker could skip extraction even when the extracted files were gone (e.g. after a game update). The marker now records the extracted file list and re-extracts when verification fails or the archive is newer.

## [0.3.2] — 2026-12-03

### Fixed

- Ren'Py extraction/decompilation in packaged builds: rpatool/unrpyc now run through the app itself (`--run-script`) instead of relaunching the GUI (decompilation runs single-threaded in packaged builds).

## [0.3.1] — 2026-12-03

### Added

- Automated release builds via GitHub Actions: DMG (macOS), ZIP (Windows) and TAR.GZ (Linux) published on GitHub Releases.

## [0.3.0] — 2026-09-09

Maintenance release focused on upscaler reliability and UI clarity.

### Bug fixes

- **Collage/garbled output with Real-ESRGAN**: the x4-only models
  (`realesrgan-x4plus`, `realesrgan-x4plus-anime`) produced corrupt
  images when used with scale x2 or x3. The upscaler now raises a clear
  error for invalid model/scale combinations, and the UI keeps them
  consistent automatically.
- **GPU out of memory (VK_ERROR_DEVICE_LOST)**: Real-ESRGAN on MoltenVK
  could report `Insufficient Memory` while returning exit code 0 and
  leaving a partial output file. The upscaler now scans stdout/stderr for
  GPU OOM markers, removes partial output, and retries with a smaller
  tile size down to 256px — no manual tile size tuning needed.
- **Rule-of-thirds overlay in crop preview**: the lines were drawn using
  `QRectF` with absolute coordinates instead of width/height, producing
  a random grid instead of two clean thirds lines. Fixed with `QPointF`
  endpoints.
- **start.sh used the uv-managed Python**: on some machines the
  uv-managed Python 3.12.11 is killed by the OS (SIGKILL). `start.sh`
  now pins `--python 3.12.13` to use the system pyenv Python.

### Improvements

- **Automatic tile size**: when tile size is left at 0 (auto), the
  upscaler computes a large tile (1024 or 2048) based on image dimensions,
  minimising tiling seams without manual tuning.
- **Default model is now `realesr-animevideov3`**: it supports x2/x3/x4
  and is the safest default for the 1080p/1440p/4K presets.
- **Anchor grid with labels**: the 3x3 crop anchor buttons now show
  `TL/T/TR/L/C/R/BL/B/BR` text and a clear checked state (bronze fill),
  so the active anchor is immediately readable.
- **Tooltip on tile size spinbox** explaining the auto behaviour.

### Downloads
- macOS: `dist/RenPy-ImageForge-v0.3.0-macOS.dmg` (native .app)
- Linux: `dist/RenPy-ImageForge-v0.3.0-Linux.tar.gz` (source + start.sh)
- Windows: `dist/RenPy-ImageForge-v0.3.0-Windows.zip` (source + start.bat)

---

## [0.2.0] — 2026-08-28

First public release of RenPy ImageForge — cross-platform tool
(macOS, Linux, Windows) for batch image cropping, resizing, AI upscaling,
and Ren'Py game integration.

### Features

#### Batch image processing
- Crop with fixed aspect ratio (16:9, 16:10, 3:2, 4:3, 1:1, 9:16, 21:9, custom)
- Positional anchor on 3x3 grid (top-left, center, bottom-right, etc.)
- Final resize with proportional lock
- Supported formats: WebP, JPEG, PNG, TIFF, HEIC (read)
- Output formats: WebP, JPEG, PNG
- Configurable output quality (1-100, default 98)
- Optional suffix for generated files
- Live crop preview with overlay
- Pipeline: crop → (AI upscale) → final resize

#### AI Upscaling (Real-ESRGAN)
- Real-ESRGAN ncnn/Vulkan integration (Metal/MoltenVK on Apple Silicon)
- Models: realesrgan-x4plus (photorealistic, default), realesr-animevideov3, realesrgan-x4plus-anime
- Scale: x2, x3, x4
- **Smart Upscale**: automatically skips AI for small enlargements (factor < 1.5x) and uses only high-quality LANCZOS — avoids artifacts and detail loss
- Also skips AI for images already above the final target (downscale only)
- Binary + models bundled in `vendor/`

#### Ren'Py mode
- Ren'Py game selection (macOS .app or game/ folder)
- Automatic .rpa archive extraction (via rpatool)
- .rpyc decompilation (via unrpyc)
- .rpy scan for `scene`/`show` references
- Detection of **all** images on disk (not only referenced ones)
- "Ref." column indicating whether the image is used in scene/show
- Resolution reading with PIL
- Classification: full HD, below, above, unknown
- Automatic UI/button filtering (images below 800x400)
- Default filter: "To process (below full-HD, no UI)"
- Table with: name, file, resolution, status, ref., uses
- Filters: to process, all, below, above, full HD, UI, unknown
- Multi-selection and add to batch list
- Configurable full-HD target (default 1920x1080)

#### In-place processing (Ren'Py)
- Overwrites originals keeping name, extension and path
- Game code continues to work without modifications
- Preserves subfolder structure (images/P1/, images/P2/, etc.)
- **Automatic ZIP backup** before processing (`game/imageforge_backup.zip`)
  - Ren'Py does not read .zip files, safe
  - Preserves the first backup (does not overwrite if one exists)
- **Restore Backup** (panic button): restores original images by selecting the .app or the ZIP

#### Quick presets
- **Full HD 1080p**: crop 16:9 + smart upscale + resize 1920x1080
- **1440p**: crop 16:9 + AI upscale x2 + resize 2560x1440
- **4K UHD**: crop 16:9 + AI upscale x3 + resize 3840x2160

#### GUI
- PySide6 (Qt6) with dark Fusion theme
- Bronze/gold graphic theme inspired by the logo
- File and folder drag & drop
- Crop preview with overlay and pipeline dimensions
- Real-time log with output path for each file
- Progress bar with status
- Cancel processing
- Custom app icon (logo)

#### Infrastructure
- Cross-platform: macOS, Linux, Windows
- Launch with `uv` (automatic dependency and venv management)
- `start.sh` (macOS/Linux) and `start.bat` (Windows) to launch the app
- `build.sh` to create distributable packages
  - macOS: native .app + DMG
  - Linux: source + TAR.GZ (with start.sh)
  - Windows: source + ZIP (with start.bat)
- `pyproject.toml` with dependencies and metadata
- GitHub repo: https://github.com/huchukato/RenPy-ImageForge

### Bug fixes
- Fix `QThread: Destroyed while thread is still running` crash (Ren'Py dialog and batch worker)
- Fix undefined `_read_image_size` in workers.py (processing failed silently)
- Fix .app selection on macOS (file dialog instead of getExistingDirectory)
- Fix quality loss: default model changed from anime to photorealistic
- Fix quality loss: default WebP quality raised from 92 to 98
- Fix smart upscale: AI no longer used for factors < 1.5x (LANCZOS is better)

### Requirements
- macOS 11+ (Apple Silicon or Intel), Linux, or Windows 10+
- Python 3.10+ (managed by uv)
- [uv](https://docs.astral.sh/uv/) for launching
- Real-ESRGAN bundled in `vendor/` (no installation needed)

### Downloads
- macOS: `dist/RenPy-ImageForge-v0.2.0-macOS.dmg` (native .app)
- Linux: `dist/RenPy-ImageForge-v0.2.0-Linux.tar.gz` (source + start.sh)
- Windows: `dist/RenPy-ImageForge-v0.2.0-Windows.zip` (source + start.bat)
