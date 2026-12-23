# MOS Suite v2.0.0 · Installation & User Guide

Built for **EffectCraft**. Version 2.0.0 is a major expansion from 11 to **39 open-source effects** (34 Rust external helpers + 5 WASM plug-ins) organized into **8 clean groups**.

## What's New in v2.0.0

- **Streamlined Groups**: Removed `MOS Effects` and `MOS Liquid`; moved `mos_lightsweep` to `MOS Light`, `mos_dissolve` to `MOS 3D`, and `mos_rain` / `mos_lens` / `mos_ripple` into `MOS Deform`
- **Merged Light Factory**: Unique features from `mos_opticalflares` are now merged into `mos_lightfactory` (v1.1.0); legacy `mos_opticalflares` binaries are automatically retired into `helpers_disabled/`
- **Interactive Custom UI**: `mos_particular` (size/opacity curves & gradient ramp), `mos_looks`, and `mos_colorista` (3-way HSV color wheels & palette swatches) feature interactive canvas UIs with `↗` standalone pop-out windows (requires **EffectCraft-m**; official 0.27.0 falls back to standard controls), plus companion panel `mos_looks_editor.jsx`
- **AI Auto-Depth**: `mos_relight` (v1.1.0) and `mos_zblur` now support **Depth Anything V2 Small** (Apache-2.0), downloadable online during setup or manually anytime

## Complete Effect Lineup (39 Effects / 8 Groups)

| Group | Effect | Effect ID | Type | Version | Notes |
| --- | --- | --- | --- | --- | --- |
| MOS 3D | mos_dissolve | `mos.dissolve` | Helper | 1.0.0 | Moved from MOS Effects |
| MOS 3D | mos_mir | `mos.mir` | Helper | 1.0.0 | 3D procedural terrain |
| MOS 3D | mos_particular | `mos.particular` | Helper | 1.0.0 | Custom curve & ramp UI |
| MOS Repair | mos_deband | `mos.deband` | Helper | 1.0.0 | Gradient debanding |
| MOS Repair | mos_deflicker | `mos.deflicker` | Helper | 1.0.0 | Temporal deflicker |
| MOS Light | mos_deepglow | `mos.deepglow` | Helper | 1.0.0 | Inverse-square glow |
| MOS Light | mos_lightfactory | `mos.lightfactory` | Helper | 1.1.0 | Merged optical flares |
| MOS Light | mos_lightsweep | `mos.lightsweep` | Helper | 1.2.0 | Moved from MOS Effects |
| MOS Light | mos_shine | `mos.shine` | Helper | 1.0.0 | Volumetric rays |
| MOS Deform | mos_shake | `mos.shake` | WASM | 1.2.0 | Camera shake |
| MOS Deform | mos_收缩 (Warp) | `mos.ae.warp` | WASM | 1.3.0 | Chinese-only manifest |
| MOS Deform | mos_ripple | `mos.ripple` | WASM | 1.1.0 | Moved from MOS Liquid |
| MOS Deform | mos_rain | `mos.rain` | Helper | 5.0.0 | Moved from MOS Liquid |
| MOS Deform | mos_lens | `mos.lens` | Helper | 2.0.0 | Moved from MOS Liquid |
| MOS Deform | mos_linearwipe | `mos.linearwipe` | Helper | 1.0.0 | Linear wipe |
| MOS Deform | mos_wipecircle | `mos.wipecircle` | Helper | 1.0.0 | Circle wipe |
| MOS Deform | mos_warpchroma | `mos.warpchroma` | Helper | 1.0.0 | Chromatic warp |
| MOS Blur | mos_blur | `mos.blur` | WASM | 0.1.0 | Feathered blur |
| MOS Blur | mos_bokeh | `mos.bokeh` | Helper | 1.0.0 | Aperture bokeh |
| MOS Blur | mos_dirblur | `mos.dirblur` | Helper | 1.0.0 | Directional blur |
| MOS Blur | mos_radialblur | `mos.radialblur` | Helper | 1.0.0 | Radial blur |
| MOS Blur | mos_zblur | `mos.zblur` | Helper | 1.0.0 | AI auto-depth support |
| MOS VFX | mos_shadow | `mos.shadow` | WASM | 0.6.2 | Drop shadow |
| MOS VFX | mos_lightmix | `mos.lightwrap` | Helper | 1.5.0 | Light wrap |
| MOS VFX | mos_rimlight | `mos.rimlight` | Helper | 1.0.0 | 2D offset rim light |
| MOS VFX | mos_shadowstudio | `mos.shadowstudio` | Helper | 1.0.0 | Multi-layer shadow |
| MOS VFX | mos_normalmap | `mos.normalmap` | Helper | 1.0.0 | Normal map generator |
| MOS VFX | mos_relight | `mos.relight` | Helper | 1.1.0 | AI auto-depth support |
| MOS Color | mos_colorista | `mos.colorista` | Helper | 1.0.0 | Custom 3-way wheels UI |
| MOS Color | mos_looks | `mos.looks` | Helper | 1.0.0 | Custom UI + ScriptUI panel |
| MOS Color | mos_vibrance | `mos.vibrance` | Helper | 1.0.0 | Skin-safe vibrance |
| MOS Stylize | mos_halftone | `mos.halftone` | Helper | 1.0.0 | Mono/CMYK/RGB/pop |
| MOS Stylize | mos_pixelsort | `mos.pixelsort` | Helper | 1.0.0 | Pixel sorting |
| MOS Stylize | mos_posterize | `mos.posterize` | Helper | 1.0.0 | Posterization |
| MOS Stylize | mos_psykoblobs | `mos.psykoblobs` | Helper | 1.0.0 | Liquid blobs |
| MOS Stylize | mos_scanlines | `mos.scanlines` | Helper | 1.0.0 | CRT scanlines |
| MOS Stylize | mos_texturecells | `mos.texturecells` | Helper | 1.0.0 | Voronoi cells |
| MOS Stylize | mos_twitch | `mos.twitch` | Helper | 1.0.0 | Multi-operator twitch |
| MOS Stylize | mos_vignette | `mos.vignette` | Helper | 1.0.0 | Lens vignette |

---

## Linux Installation

### Option 1 — Graphical M3 Wizard (Recommended)

Extract `MOS-Suite-2.0.0-linux-x86_64.tar.gz` and run:

```bash
./MOS-Suite-Setup.sh
```

Uses the same Material Design 3 dark palette as the Windows installer with group filtering, independent name/parameter languages, and optional online AI depth model download (Hugging Face → hf-mirror fallback with SHA-256 verification). Requires Python 3 + PyQt6; automatically falls back to CLI when headless.

### Option 2 — CLI Installer

```bash
./install.sh --dir "<EffectCraftData or ~/.config/effectcraft>" --download-model
```

Flags: `--names=system|en`, `--params=system|zh|en`, `--only=relight,zblur,lightfactory`, `--mirror=auto|hf|mirror`, `--uninstall`.

### Option 3 — Manual Copy

Copy files from `manual/` into your target folder (`<EffectCraft>/EffectCraftData/` for portable mode or `~/.config/effectcraft/`):

- `manual/plug-ins/<zh-zh|zh-en|en-zh|en-en>/*.wasm` → `Plug-ins/` (5 files)
- `manual/helpers/effectcraft-helper-mos-*` → `helpers/` (34 binaries, `chmod +x`)
- `manual/Scripts/Startup/mos-load-helpers.jsx` → `Scripts/Startup/`
- `manual/Scripts/ScriptUI Panels/mos_looks_editor.jsx` → `Scripts/ScriptUI Panels/`
- `manual/models/mos_depth_worker.py` → `models/` (`chmod +x`)
- `manual/mos-suite.en.json` (or `mos-suite.zh.json`) → `mos-suite.json`

When upgrading, remove or disable legacy `mos_shrink.wasm`, `mos_rain.wasm`, `mos_lens.wasm`, and `effectcraft-helper-mos-opticalflares`.

---

## Windows Installer Sources

The Windows C# installer sources (`suite/installer/src/*.cs`) and PowerShell build scripts (`suite/build.ps1`, `suite/installer/build.ps1`) are synced to v2.0.0 (scrollable 39-effect grid, 8 groups, retired helper cleanup, and optional online depth model download). Build on Windows once all 34 `.exe` helpers are compiled: `powershell -ExecutionPolicy Bypass -File suite\build.ps1`.

Silent switches: `/S /names=en /params=zh /download-model /mirror=auto /dir="..."` and `/S /uninstall`.

---

## AI Depth Model Download (Optional — `mos_relight` / `mos_zblur`)

The 94.5 MB model is NOT bundled inside the main archive so the installer stays compact (~10 MB):

1. **In-installer download**: Check **Download Depth Anything V2 Small** during setup (HF → hf-mirror fallback + SHA-256 verification)
2. **Standalone script** (included in the Linux bundle):
   ```bash
   ./download-depth-model.sh --dir "<target>" --mirror auto
   ```
3. **Manual download**:
   - Filename: `depth_anything_v2_small.onnx`
   - Size: `99,060,839` bytes (~94.5 MiB)
   - SHA-256: `afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c`
   - Official URL: <https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx>
   - Mirror URL: <https://hf-mirror.com/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx>
   - Destination: `<target>/models/depth_anything_v2_small.onnx` (alongside `mos_depth_worker.py`)

**Runtime requirement**: Python 3 with `onnxruntime` and `numpy` (override via `MOS_DEPTH_PYTHON=/path/to/python` or `MOS_DEPTH_MODEL=/path/to/model.onnx`). Uninstalling preserves the downloaded model file.

---

## Troubleshooting & License

- **Helpers not showing up**: Enable **Settings ▸ Scripting & Expressions ▸ Allow Scripts to Write Files and Access Network**, then restart or run **Effects ▸ Scan Effect Helpers…**
- **Custom UI missing**: Curve/ramp and 3-way color wheel panels require **EffectCraft-m**; official EffectCraft 0.27.0 falls back to standard controls
- **License**: All effects and installers are open source under **Apache-2.0**
