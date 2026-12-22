# MOS Suite · Linux 适配报告

- 日期：2026-12-17
- 适用目标：Linux 便携版 EffectCraft (`/run/media/koggua/43B58C294509EAD9/ruanjian/EffectCraft`)

## 问题原因

1. 套件安装器仅自带 Windows `.exe` 外部助手（6 个），Linux 版 EffectCraft 无法直接运行 `.exe`。
2. 6 个外部助手源码中的 `src/lang.rs` 仅读取环境变量 `APPDATA` 下的 `EffectCraft/mos-suite.json`，在 Linux（及便携模式）下找不到配置，导致部分助手回退成英文名称与分组（如 `mos_lens` / `mos_lightmix` / `mos_rain`）。

## 改动内容

1. 修改以下 6 个外部助手的 `helper/src/lang.rs` 中 `suite_config()`，按顺序查找 `mos-suite.json`：
   - `EFFECTCRAFT_HELPER_STATE_DIR`（EffectCraft 宿主传入的数据目录，含便携版 `EffectCraftData`）
   - `EFFECTCRAFT_CONFIG_DIR`
   - `APPDATA/EffectCraft`
   - `XDG_CONFIG_HOME/effectcraft`
   - `HOME/.config/effectcraft`
   - 可执行文件上级目录（`<exe>/../mos-suite.json`）
   涉及目录：
   - `vfx/mos_打光/helper/src/lang.rs`
   - `vfx/mos_扫光/helper/src/lang.rs`
   - `vfx/mos_消散/helper/src/lang.rs`
   - `vfx/mos_灯光混合/helper/src/lang.rs`
   - `形变/mos_液态/mos_透镜/helper/src/lang.rs`
   - `形变/mos_液态/mos_雨滴/helper/src/lang.rs`
2. 全部 6 个助手已在 Linux x86_64 下以 `cargo build --release` 原生重编，并部署到 `EffectCraftData/helpers/`。
3. 5 个 WASM 插件（`ae_warp.wasm`、`mos_blur.wasm`、`mos_ripple.wasm`、`mos_shadow.wasm`、`mos_shake.wasm`）与平台无关，直接沿用 `zh-zh` 构建。

## 验证结果

通过 `launch.sh --control 19879` 实机查询 `effect.plugins.list`：
- 全部 11 个效果均正常加载（`error: null`），且 6 个外部助手均已正确读取 `EffectCraftData/mos-suite.json` 显示中文分组与中文名称（`mos_打光`、`mos_扫光`、`mos_消散`、`mos_灯光混合`、`mos_透镜`、`mos_雨滴`）。
