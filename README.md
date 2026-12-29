# MOS 套件 / MOS Suite v2.1.0

EffectCraft 的 **43 款开源效果**（38 个 Rust 外部助手 + 5 个 WASM 插件），统一整理为 **8 大分组**。每款效果均有独立仓库（Apache-2.0），套件安装器、清单与双语说明汇总于本仓库 [mos-suite](https://github.com/mossls-studio/mos-suite)。

> **v2.1.0 新增**
> - 收录 4 款新开源独立插件：`mos_AI法线`（`mos-ainormal`）、`mos_抠像`（`mos-cutout` v1.7.0）、`mos_深度图`（`mos-depthmap` v1.1.0）、`mos_光学补偿`（`mos-optics`）
> - 同步更新 Linux 安装包（含 `mos_particular` / `mos_光工厂` / `mos_looks` M3 编辑器 UI 及各插件参数分组/WASM 重编）

> **v2.0.0 重大变化**
> - 移除 `MOS 效果` 与 `MOS 液态` 两个分组：`mos_扫光` 并入 `MOS 光效`，`mos_消散` 并入 `MOS 3D`，`mos_雨滴` / `mos_透镜` / `mos_涟漪` 统一并入 `MOS 形变`
> - `mos_镜头光晕`（`mos.opticalflares`）独特特性已并入 `mos_光工厂`（v1.1.0），安装时自动停用旧助手
> - `mos_particular`（曲线 / 渐变色带）、`mos_looks` 与 `mos_调色台`（三路色轮 + 色板）支持画布交互 UI 与独立弹出窗口（需配合 **EffectCraft-m**；官方 0.27.0 回退为普通控件）
> - `mos_光影重构`（v1.1.0）与 `mos_z模糊` 接入 **Depth Anything V2 Small**（Apache-2.0），安装器支持在线下载（Hugging Face → hf-mirror 自动回退并校验 SHA-256），也可手动下载

## 全部 43 款效果与独立仓库汇总（8 大分组）

| 分组 Group | 效果名 Name | ID | 类型 Type | 版本 | 特性 / 说明 | 独立仓库 Repository |
| --- | --- | --- | --- | --- | --- | --- |
| MOS 3D / MOS 3D | `mos_消散` / `mos_dissolve` | `mos.dissolve` | 外部助手 / Helper | 1.0.0 | 粒子与像素分离消散 | [mos-dissolve](https://github.com/mossls-studio/mos-dissolve) |
| MOS 3D / MOS 3D | `mos_mir` / `mos_mir` | `mos.mir` | 外部助手 / Helper | 1.0.0 | 3D 程序化地形网格 | [mos-mir](https://github.com/mossls-studio/mos-mir) |
| MOS 3D / MOS 3D | `mos_particular` / `mos_particular` | `mos.particular` | 外部助手 / Helper | 1.0.0 | 3D 粒子系统（曲线/色带 UI） | [mos-particular](https://github.com/mossls-studio/mos-particular) |
| MOS 修复 / MOS Repair | `mos_去带` / `mos_deband` | `mos.deband` | 外部助手 / Helper | 1.0.0 | 色带平滑消除 | [mos-deband](https://github.com/mossls-studio/mos-deband) |
| MOS 修复 / MOS Repair | `mos_去闪烁` / `mos_deflicker` | `mos.deflicker` | 外部助手 / Helper | 1.0.0 | 时序亮度去闪烁 | [mos-deflicker](https://github.com/mossls-studio/mos-deflicker) |
| MOS 光效 / MOS Light | `mos_深层辉光` / `mos_deepglow` | `mos.deepglow` | 外部助手 / Helper | 1.0.0 | 物理反平方多层辉光 | [mos-deepglow](https://github.com/mossls-studio/mos-deepglow) |
| MOS 光效 / MOS Light | `mos_光工厂` / `mos_lightfactory` | `mos.lightfactory` | 外部助手 / Helper | 1.1.0 | 已合并镜头光晕特性 | [mos-lightfactory](https://github.com/mossls-studio/mos-lightfactory) |
| MOS 光效 / MOS Light | `mos_扫光` / `mos_lightsweep` | `mos.lightsweep` | 外部助手 / Helper | 1.2.0 | 直线/径向扫光与轮廓高光 | [mos-lightsweep](https://github.com/mossls-studio/mos-lightsweep) |
| MOS 光效 / MOS Light | `mos_射光` / `mos_shine` | `mos.shine` | 外部助手 / Helper | 1.0.0 | 体积放射光线 | [mos-shine](https://github.com/mossls-studio/mos-shine) |
| MOS 形变 / MOS Deform | `mos_抖动` / `mos_shake` | `mos.shake` | WASM | 1.2.0 | 镜头震动与弹性抖动 | [mos-shake](https://github.com/mossls-studio/mos-shake) |
| MOS 形变 / MOS Deform | `mos_收缩` / `mos_收缩` | `mos.ae.warp` | WASM | 1.3.0 | 变形·白点（仅中文清单） | [mos-shrink](https://github.com/mossls-studio/mos-shrink) |
| MOS 形变 / MOS Deform | `mos_涟漪` / `mos_ripple` | `mos.ripple` | WASM | 1.1.0 | 波峰高光与折射涟漪 | [mos-ripple](https://github.com/mossls-studio/mos-ripple) |
| MOS 形变 / MOS Deform | `mos_雨滴` / `mos_rain` | `mos.rain` | 外部助手 / Helper | 5.0.0 | 重力水滴与自定义图层 | [mos-rain](https://github.com/mossls-studio/mos-rain) |
| MOS 形变 / MOS Deform | `mos_透镜` / `mos_lens` | `mos.lens` | 外部助手 / Helper | 2.0.0 | 6 形状折射透镜与自定义图层 | [mos-lens](https://github.com/mossls-studio/mos-lens) |
| MOS 形变 / MOS Deform | `mos_线性擦除` / `mos_linearwipe` | `mos.linearwipe` | 外部助手 / Helper | 1.0.0 | 带羽化线性擦除 | [mos-linearwipe](https://github.com/mossls-studio/mos-linearwipe) |
| MOS 形变 / MOS Deform | `mos_圆形擦除` / `mos_wipecircle` | `mos.wipecircle` | 外部助手 / Helper | 1.0.0 | 带羽化圆形擦除 | [mos-wipecircle](https://github.com/mossls-studio/mos-wipecircle) |
| MOS 形变 / MOS Deform | `mos_色散扭曲` / `mos_warpchroma` | `mos.warpchroma` | 外部助手 / Helper | 1.0.0 | 径向/方向色散扭曲 | [mos-warpchroma](https://github.com/mossls-studio/mos-warpchroma) |
| MOS 形变 / MOS Deform | `mos_光学补偿` / `mos_optics` | `mos.optics` | 外部助手 / Helper | 1.0.0 | 基于视场角的径向镜头畸变与反向拉伸 | [mos-optics](https://github.com/mossls-studio/mos-optics) |
| MOS 模糊 / MOS Blur | `mos_模糊` / `mos_blur` | `mos.blur` | WASM | 0.1.0 | 蒙版边缘真实羽化模糊 | [mos-blur](https://github.com/mossls-studio/mos-blur) |
| MOS 模糊 / MOS Blur | `mos_散景` / `mos_bokeh` | `mos.bokeh` | 外部助手 / Helper | 1.0.0 | 光圈形状散景模糊 | [mos-bokeh](https://github.com/mossls-studio/mos-bokeh) |
| MOS 模糊 / MOS Blur | `mos_方向模糊` / `mos_dirblur` | `mos.dirblur` | 外部助手 / Helper | 1.0.0 | 线性方向运动模糊 | [mos-dirblur](https://github.com/mossls-studio/mos-dirblur) |
| MOS 模糊 / MOS Blur | `mos_径向模糊` / `mos_radialblur` | `mos.radialblur` | 外部助手 / Helper | 1.0.0 | 缩放与旋转径向模糊 | [mos-radialblur](https://github.com/mossls-studio/mos-radialblur) |
| MOS 模糊 / MOS Blur | `mos_z模糊` / `mos_zblur` | `mos.zblur` | 外部助手 / Helper | 1.0.0 | 景深模糊（支持 AI 自动深度） | [mos-zblur](https://github.com/mossls-studio/mos-zblur) |
| MOS 视效 / MOS VFX | `mos_阴影` / `mos_shadow` | `mos.shadow` | WASM | 0.6.2 | 轻量投影阴影 | [mos-shadow](https://github.com/mossls-studio/mos-shadow) |
| MOS 视效 / MOS VFX | `mos_灯光混合` / `mos_lightmix` | `mos.lightwrap` | 外部助手 / Helper | 1.5.0 | 环境光包裹混合 | [mos-lightmix](https://github.com/mossls-studio/mos-lightmix) |
| MOS 视效 / MOS VFX | `mos_打光` / `mos_rimlight` | `mos.rimlight` | 外部助手 / Helper | 1.0.0 | 2D 偏移边缘打光 | [mos-rimlight](https://github.com/mossls-studio/mos-rimlight) |
| MOS 视效 / MOS VFX | `mos_多层阴影` / `mos_shadowstudio` | `mos.shadowstudio` | 外部助手 / Helper | 1.0.0 | 多层柔和衰减阴影 | [mos-shadowstudio](https://github.com/mossls-studio/mos-shadowstudio) |
| MOS 视效 / MOS VFX | `mos_法线贴图` / `mos_normalmap` | `mos.normalmap` | 外部助手 / Helper | 1.0.0 | 高度/深度转切线法线图 | [mos-normalmap](https://github.com/mossls-studio/mos-normalmap) |
| MOS 视效 / MOS VFX | `mos_光影重构` / `mos_relight` | `mos.relight` | 外部助手 / Helper | 1.1.0 | AI 自动深度重打光 | [mos-relight](https://github.com/mossls-studio/mos-relight) |
| MOS 视效 / MOS VFX | `mos_AI法线` / `mos_ainormal` | `mos.ainormal` | 外部助手 / Helper | 1.0.0 | AI 表面法线估计（Metric3D / Depth Anything V2） | [mos-ainormal](https://github.com/mossls-studio/mos-ainormal) |
| MOS 视效 / MOS VFX | `mos_抠像` / `mos_cutout` | `mos.cutout` | 外部助手 / Helper | 1.7.0 | 双模式 AI 抠像（绿幕/纯色 + 视频抠像） | [mos-cutout](https://github.com/mossls-studio/mos-cutout) |
| MOS 视效 / MOS VFX | `mos_深度图` / `mos_depthmap` | `mos.depthmap` | 外部助手 / Helper | 1.1.0 | AI 单目深度图生成（Depth Anything V2 Small/Base） | [mos-depthmap](https://github.com/mossls-studio/mos-depthmap) |
| MOS 调色 / MOS Color | `mos_调色台` / `mos_colorista` | `mos.colorista` | 外部助手 / Helper | 1.0.0 | 三路色轮与色板调色（UI） | [mos-colorista](https://github.com/mossls-studio/mos-colorista) |
| MOS 调色 / MOS Color | `mos_looks` / `mos_looks` | `mos.looks` | 外部助手 / Helper | 1.0.0 | 电影感调色栈 + 随附脚本面板 | [mos-looks](https://github.com/mossls-studio/mos-looks) |
| MOS 调色 / MOS Color | `mos_色彩鲜艳` / `mos_vibrance` | `mos.vibrance` | 外部助手 / Helper | 1.0.0 | 肤色保护自然饱和度 | [mos-vibrance](https://github.com/mossls-studio/mos-vibrance) |
| MOS 风格化 / MOS Stylize | `mos_半调网点` / `mos_halftone` | `mos.halftone` | 外部助手 / Helper | 1.0.0 | 单色/CMYK/RGB/波普半调 | [mos-halftone](https://github.com/mossls-studio/mos-halftone) |
| MOS 风格化 / MOS Stylize | `mos_像素排序` / `mos_pixelsort` | `mos.pixelsort` | 外部助手 / Helper | 1.0.0 | 阈值像素拉丝故障 | [mos-pixelsort](https://github.com/mossls-studio/mos-pixelsort) |
| MOS 风格化 / MOS Stylize | `mos_色调分离` / `mos_posterize` | `mos.posterize` | 外部助手 / Helper | 1.0.0 | 阶梯色调量化 | [mos-posterize](https://github.com/mossls-studio/mos-posterize) |
| MOS 风格化 / MOS Stylize | `mos_液态斑块` / `mos_psykoblobs` | `mos.psykoblobs` | 外部助手 / Helper | 1.0.0 | 有机液态斑块纹理 | [mos-psykoblobs](https://github.com/mossls-studio/mos-psykoblobs) |
| MOS 风格化 / MOS Stylize | `mos_扫描线` / `mos_scanlines` | `mos.scanlines` | 外部助手 / Helper | 1.0.0 | CRT 扫描线与色散 | [mos-scanlines](https://github.com/mossls-studio/mos-scanlines) |
| MOS 风格化 / MOS Stylize | `mos_细胞纹理` / `mos_texturecells` | `mos.texturecells` | 外部助手 / Helper | 1.0.0 | Voronoi 细胞噪声 | [mos-texturecells](https://github.com/mossls-studio/mos-texturecells) |
| MOS 风格化 / MOS Stylize | `mos_twitch` / `mos_twitch` | `mos.twitch` | 外部助手 / Helper | 1.0.0 | 卡点抖动闪烁综合故障 | [mos-twitch](https://github.com/mossls-studio/mos-twitch) |
| MOS 风格化 / MOS Stylize | `mos_暗角` / `mos_vignette` | `mos.vignette` | 外部助手 / Helper | 1.0.0 | 光学暗角压边 | [mos-vignette](https://github.com/mossls-studio/mos-vignette) |

### 按分组统计

| 分组 | 数量 |
| --- | --- |
| MOS 3D | 3 |
| MOS 修复 / MOS Repair | 2 |
| MOS 光效 / MOS Light | 4 |
| MOS 形变 / MOS Deform | 9 |
| MOS 模糊 / MOS Blur | 5 |
| MOS 视效 / MOS VFX | 9 |
| MOS 调色 / MOS Color | 3 |
| MOS 风格化 / MOS Stylize | 8 |
| **合计** | **43（38 外部助手 + 5 WASM）** |

> 注：原 `mos_镜头光晕`（`mos.opticalflares`）已合并入 [mos-lightfactory](https://github.com/mossls-studio/mos-lightfactory) v1.1.0，不再单独发版或建仓。

## 安装器界面预览（Linux M3 Expressive 向导）

| 1. 欢迎 Welcome | 2. 选择效果（43 款可筛选） |
| --- | --- |
| ![Welcome](docs/screenshots/linux-setup-welcome.png) | ![Effects](docs/screenshots/linux-setup-effects.png) |
| **3. 安装位置与在线模型下载** | **4. 安装进度（花瓣加载器）** |
| ![Location](docs/screenshots/linux-setup-location.png) | ![Working](docs/screenshots/linux-setup-working.png) |

## 安装与文档

- 完整中英安装指南：[docs/zh/安装说明.md](docs/zh/安装说明.md) ｜ [docs/en/Install-Guide.md](docs/en/Install-Guide.md)
- 下载最新包：[GitHub Releases · v2.1.0](https://github.com/mossls-studio/mos-suite/releases/tag/v2.1.0)
  - `MOS-Suite-2.1.0-linux-x86_64.tar.gz`（Linux 完整版：PyQt6 M3 向导 + CLI + 手动版）
  - `MOS-Suite-Manual-2.1.0-linux-x86_64.tar.gz`（Linux 纯手动版）
  - `SHA256SUMS-2.1.0-linux.txt`

```bash
# Linux 图形化向导（无桌面环境自动回退 CLI）
./MOS-Suite-Setup.sh

# Linux 命令行安装（可选在线拉取 AI 深度模型）
./install.sh --dir "<EffectCraftData 或 ~/.config/effectcraft>" --download-model
```

## AI 深度模型（`mos_光影重构` / `mos_z模糊`）

主包保持轻量（约 11 MB），不内置 94.5 MB 模型文件。可在安装器内勾选在线下载，或单独运行 `./download-depth-model.sh`，也可手动下载放入 `<目标目录>/models/depth_anything_v2_small.onnx`：

- 文件名：`depth_anything_v2_small.onnx`
- 大小：`99,060,839` 字节（约 94.5 MiB）
- SHA-256：`afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c`
- 官方源：<https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx>
- 镜像源：<https://hf-mirror.com/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx>

需要可运行 `onnxruntime` 与 `numpy` 的 Python 3 环境（可通过 `MOS_DEPTH_PYTHON` 指定路径）。

## 目录结构

- `manifest.json`：43 款效果、8 个分组、仓库链接、停用旧文件与深度模型元数据的单一数据源
- `build-linux.sh` + `linux/`：Linux 发布打包、PyQt6 M3 向导与 CLI 安装/卸载/模型下载脚本
- `build.ps1` + `installer/`：Windows M3 Expressive C# / .NET Framework 4 安装器源码与构建脚本（待 Windows 环境构建 38 个 `.exe` 助手与 `MOS-Suite-Setup-2.1.0.exe`）
- `docs/{zh,en}/`：双语安装说明与截图

## 许可

Apache-2.0（见 [LICENSE](LICENSE)）。

---

# MOS Suite v2.1.0 (English)

43 open-source EffectCraft effects (38 Rust external helpers + 5 WASM plug-ins) organized across 8 groups. Every effect lives in its own repository under **Apache-2.0** (linked in the table above), while installers, metadata, and bilingual guides live in [mos-suite](https://github.com/mossls-studio/mos-suite).

- **Linux release** (`MOS-Suite-2.1.0-linux-x86_64.tar.gz` & `MOS-Suite-Manual-2.1.0-linux-x86_64.tar.gz`): ships a Material Design 3 Expressive PyQt6 wizard (`./MOS-Suite-Setup.sh`), CLI scripts (`./install.sh`, `./uninstall.sh`, `./download-depth-model.sh`), and a ready-to-copy `manual/` edition.
- **Windows installer sources**: synced to `manifest.json` v2.1.0 (43 effects, retired `mos_opticalflares` cleanup, optional online Depth Anything V2 Small download with HF → hf-mirror fallback and SHA-256 verification). Build on Windows once all 38 `.exe` helpers are compiled: `powershell -ExecutionPolicy Bypass -File suite\build.ps1`.
- **Interactive UI note**: Curve/ramp and 3-way color wheel panels in `mos_particular`, `mos_looks`, and `mos_colorista` require **EffectCraft-m** (official 0.27.0 falls back to standard controls).
