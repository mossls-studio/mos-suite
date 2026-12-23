#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 MOSSLS
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Works both from bundle root and from manual/ directory.
if [[ -f "$HERE/manifest.json" && -f "$HERE/mos_installer_core.py" ]]; then
  BUNDLE="$HERE"
else
  BUNDLE="$(cd "$HERE/.." && pwd)"
fi

exec python3 - "$BUNDLE" "$@" <<'PY'
import argparse
import sys
from pathlib import Path

bundle = Path(sys.argv[1])
sys.path.insert(0, str(bundle))
import mos_installer_core as core

ap = argparse.ArgumentParser(
    prog="download-depth-model.sh",
    description="Download Depth Anything V2 Small ONNX (~94.5 MB) with SHA-256 verification.",
)
ap.add_argument("--dir", dest="target_dir", default="", help="Target EffectCraftData or config folder.")
ap.add_argument("--mirror", choices=["auto", "hf", "mirror"], default="auto", help="Download source.")
args = ap.parse_args(sys.argv[2:])

manifest = core.load_manifest(bundle)
model = manifest["models"][0]
target = Path(args.target_dir).expanduser() if args.target_dir else core.default_target_dir()
ui_lang = core.system_lang()

def prog(frac: float, msg: str) -> None:
    print(f"[{int(frac*100):3d}%] {msg}", flush=True)

status, err = core.download_depth_model(
    target_dir=target,
    model_info=model,
    mirror_mode=args.mirror,
    progress=prog,
    ui_lang=ui_lang,
)
if status in ("present", "downloaded"):
    print(f"OK ({status}): {target / 'models' / model['filename']}")
    raise SystemExit(0)
print(f"ERROR: {err}", file=sys.stderr)
print(f"Manual URL (HF):     {model['urls']['hf']}")
print(f"Manual URL (Mirror): {model['urls']['mirror']}")
print(f"Expected SHA-256:    {model['sha256']}")
raise SystemExit(1)
PY
