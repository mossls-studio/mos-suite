#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 MOSSLS
#
# build-linux.sh — stages all 43 effects (38 Linux Rust helpers + 5 WASM x 4 language variants),
# companion scripts, AI depth worker, M3 PyQt6 GUI wizard, CLI scripts, and bilingual docs,
# then produces release archives under suite/release/.
set -euo pipefail

SUITE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MOS="$(cd "$SUITE/.." && pwd)"
MANIFEST="$SUITE/manifest.json"
RELEASE="$SUITE/release"
STAGE="$SUITE/installer/stage-linux"
VERSION="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["suiteVersion"])' "$MANIFEST")"
EC_HELPERS="${EC_HELPERS:-/run/media/koggua/43B58C294509EAD9/ruanjian/EffectCraft/EffectCraftData/helpers}"

echo "==> Building MOS Suite v${VERSION} Linux release bundle"
rm -rf "$STAGE"
mkdir -p "$RELEASE"

BUNDLE_NAME="MOS-Suite-${VERSION}-linux-x86_64"
MANUAL_NAME="MOS-Suite-Manual-${VERSION}-linux-x86_64"
BUNDLE="$STAGE/$BUNDLE_NAME"
MANUAL="$BUNDLE/manual"

mkdir -p "$BUNDLE/assets" "$BUNDLE/docs/zh" "$BUNDLE/docs/en"
mkdir -p "$MANUAL/helpers" "$MANUAL/plug-ins" "$MANUAL/Scripts/Startup" "$MANUAL/Scripts/ScriptUI Panels" "$MANUAL/models"

python3 - "$MOS" "$MANIFEST" "$MANUAL" "$EC_HELPERS" <<'PY'
import json, os, shutil, sys
from pathlib import Path

mos = Path(sys.argv[1])
manifest = json.load(open(sys.argv[2], encoding="utf-8"))
manual = Path(sys.argv[3])
ec_helpers = Path(sys.argv[4])
variants = ["zh-zh", "zh-en", "en-zh", "en-en"]

h_cnt = w_cnt = 0
for eff in manifest["effects"]:
    repo = mos / eff["repo"]
    if eff["type"] == "helper":
        bn = eff["bin"]
        src = repo / "dist" / bn
        if not src.is_file():
            # Fallback to installed Linux binary if dist/ only holds legacy Windows .exe
            alt = ec_helpers / bn
            if alt.is_file():
                src = alt
            else:
                raise SystemExit(f"ERROR: missing Linux helper binary for {eff['id']}: {src} (and {alt})")
        dst = manual / "helpers" / bn
        shutil.copy2(src, dst)
        dst.chmod(0o755)
        h_cnt += 1
    else:
        fn = eff["wasm"]
        for v in variants:
            src = repo / "dist" / v / fn
            if not src.is_file():
                raise SystemExit(f"ERROR: missing WASM variant: {src}")
            dst = manual / "plug-ins" / v / fn
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        w_cnt += 1

print(f"Staged {h_cnt} Linux helpers + {w_cnt} WASM plugins x {len(variants)} variants.")
PY

# Companion & startup scripts + AI depth worker
cp "$MOS/形变/mos_液态/mos_雨滴/tools/mos-load-helpers.jsx" "$MANUAL/Scripts/Startup/mos-load-helpers.jsx"
cp "$MOS/调色/mos_looks/editor/mos_looks_editor.jsx" "$MANUAL/Scripts/ScriptUI Panels/mos_looks_editor.jsx"
cp "$MOS/vfx/mos_光影重构/tools/mos_depth_worker.py" "$MANUAL/models/mos_depth_worker.py"
cp "$MOS/vfx/mos_AI法线/tools/mos_normal_worker.py" "$MANUAL/models/mos_normal_worker.py"
cp "$MOS/vfx/mos_抠像/tools/mos_cutout_worker.py" "$MANUAL/models/mos_cutout_worker.py"
chmod +x "$MANUAL/models/mos_depth_worker.py" "$MANUAL/models/mos_normal_worker.py" "$MANUAL/models/mos_cutout_worker.py"

# Language config templates
cat > "$MANUAL/mos-suite.zh.json" <<EOF
{
  "schema": 2,
  "suiteVersion": "${VERSION}",
  "namesLanguage": "system",
  "paramsLanguage": "zh",
  "namesResolved": "zh",
  "paramsResolved": "zh",
  "effectsLanguage": "zh"
}
EOF
cat > "$MANUAL/mos-suite.en.json" <<EOF
{
  "schema": 2,
  "suiteVersion": "${VERSION}",
  "namesLanguage": "en",
  "paramsLanguage": "en",
  "namesResolved": "en",
  "paramsResolved": "en",
  "effectsLanguage": "en"
}
EOF

# Installer runtime, assets, docs, manifest, license
cp "$SUITE/manifest.json" "$BUNDLE/manifest.json"
cp "$SUITE/LICENSE" "$BUNDLE/LICENSE"
cp "$SUITE/installer/assets/logo.png" "$BUNDLE/assets/logo.png"
cp "$SUITE/docs/zh/安装说明.md" "$BUNDLE/docs/zh/安装说明.md"
cp "$SUITE/docs/en/Install-Guide.md" "$BUNDLE/docs/en/Install-Guide.md"

cp "$SUITE/linux/mos_installer_core.py" "$BUNDLE/mos_installer_core.py"
cp "$SUITE/linux/installer_gui.py" "$BUNDLE/installer_gui.py"
cp "$SUITE/linux/install.sh" "$BUNDLE/install.sh"
cp "$SUITE/linux/uninstall.sh" "$BUNDLE/uninstall.sh"
cp "$SUITE/linux/download-depth-model.sh" "$BUNDLE/download-depth-model.sh"
cp "$SUITE/linux/MOS-Suite-Setup.sh" "$BUNDLE/MOS-Suite-Setup.sh"
chmod +x "$BUNDLE/installer_gui.py" "$BUNDLE/install.sh" "$BUNDLE/uninstall.sh" "$BUNDLE/download-depth-model.sh" "$BUNDLE/MOS-Suite-Setup.sh"

cat > "$BUNDLE/README_请先阅读.md" <<EOF
# MOS Suite v${VERSION} for EffectCraft (Linux x86_64)

包含 **43 款开源效果**（38 个 Rust 外部助手 + 5 个 WASM 插件），共 **8 个分组**（已移除 \`MOS 效果\` 与 \`MOS 液态\`，旧 \`mos_镜头光晕\` 已并入 \`mos_光工厂\` v1.1.0）。

## 安装方式（任选其一）

1. **图形化 M3 向导（推荐）**：运行 \`./MOS-Suite-Setup.sh\`（需要 Python 3 + PyQt6；无桌面环境时自动回退到命令行）
2. **命令行安装**：\`./install.sh --dir "<EffectCraftData 或 ~/.config/effectcraft>" --download-model\`
3. **纯手动安装**：打开 \`manual/\`，参照 \`docs/zh/安装说明.md\` 或 \`docs/en/Install-Guide.md\` 复制到目标目录

## AI 深度模型（mos_光影重构 / mos_z模糊）

- 安装器支持在线下载 **Depth Anything V2 Small**（约 94.5 MB，自动 HF → hf-mirror 回退并校验 SHA-256）。
- 也可单独执行 \`./download-depth-model.sh --dir "<目标目录>"\`，或参照 \`docs/zh/安装说明.md\` 手动下载后放入 \`<目标目录>/models/depth_anything_v2_small.onnx\`。

## 交互 UI 说明

- \`mos_particular\`、\`mos_looks\`、\`mos_调色台\` 新增交互式曲线 / 渐变色带 / 三路色轮编辑器，需配合 **EffectCraft-m**；官方 0.27.0 将回退为普通参数控件。
EOF

# Build standalone manual-only stage
MAN_STAGE="$STAGE/$MANUAL_NAME"
mkdir -p "$MAN_STAGE"
cp -a "$MANUAL" "$MAN_STAGE/manual"
cp -a "$BUNDLE/docs" "$MAN_STAGE/docs"
cp "$BUNDLE/manifest.json" "$MAN_STAGE/manifest.json"
cp "$BUNDLE/LICENSE" "$MAN_STAGE/LICENSE"
cp "$BUNDLE/mos_installer_core.py" "$MAN_STAGE/mos_installer_core.py"
cp "$BUNDLE/download-depth-model.sh" "$MAN_STAGE/download-depth-model.sh"
chmod +x "$MAN_STAGE/download-depth-model.sh"
cp "$BUNDLE/README_请先阅读.md" "$MAN_STAGE/README_请先阅读.md"

# Package archives
TAR_FULL="$RELEASE/${BUNDLE_NAME}.tar.gz"
TAR_MAN="$RELEASE/${MANUAL_NAME}.tar.gz"
rm -f "$TAR_FULL" "$TAR_MAN"
tar -C "$STAGE" -czf "$TAR_FULL" "$BUNDLE_NAME"
tar -C "$STAGE" -czf "$TAR_MAN" "$MANUAL_NAME"

# Also emit SHA256SUMS for v${VERSION} Linux archives
(cd "$RELEASE" && sha256sum "${BUNDLE_NAME}.tar.gz" "${MANUAL_NAME}.tar.gz" > "SHA256SUMS-${VERSION}-linux.txt")

ls -lh "$TAR_FULL" "$TAR_MAN" "$RELEASE/SHA256SUMS-${VERSION}-linux.txt"
