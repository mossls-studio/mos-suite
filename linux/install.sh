#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 MOSSLS
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 - "$HERE" "$@" <<'PY'
import argparse
import os
import sys
from pathlib import Path

bundle = Path(sys.argv[1])
sys.path.insert(0, str(bundle))
import mos_installer_core as core

ap = argparse.ArgumentParser(
    prog="install.sh",
    description="MOS Suite v2.0.0 installer for EffectCraft (Linux).",
)
ap.add_argument("--dir", dest="target_dir", default="", help="Target EffectCraftData or config folder.")
ap.add_argument("--names", choices=["system", "en"], default="system", help="Effect names language (system/en).")
ap.add_argument("--params", choices=["system", "zh", "en"], default="system", help="Parameter language (system/zh/en).")
ap.add_argument("--only", default="", help="Comma-separated effect IDs to install (default: all 39).")
ap.add_argument("--download-model", action="store_true", help="Download Depth Anything V2 Small (~94.5 MB, SHA-256 verified).")
ap.add_argument("--mirror", choices=["auto", "hf", "mirror"], default="auto", help="Model download source (auto/hf/mirror).")
ap.add_argument("--uninstall", action="store_true", help="Uninstall MOS Suite from target folder.")
ap.add_argument("--gui", action="store_true", help="Launch graphical PyQt6 M3 wizard.")
ap.add_argument("--lang", choices=["zh", "en"], default="", help="Installer message language.")
args = ap.parse_args(sys.argv[2:])

if args.gui:
    gui_args = [sys.executable, str(bundle / "installer_gui.py")]
    if args.target_dir:
        gui_args += ["--dir", args.target_dir]
    if args.lang:
        gui_args += ["--lang", args.lang]
    os.execv(sys.executable, gui_args)

ui_lang = args.lang or core.system_lang()
target = Path(args.target_dir).expanduser() if args.target_dir else core.default_target_dir()
manifest = core.load_manifest(bundle)

def log_prog(frac: float, msg: str) -> None:
    print(f"[{int(frac*100):3d}%] {msg}", flush=True)

if args.uninstall:
    res = core.uninstall_suite(target, ui_lang=ui_lang, bundle_dir=bundle, progress=log_prog)
    if not res.get("ok"):
        print(f"ERROR: {res.get('error')}", file=sys.stderr)
        raise SystemExit(1)
    print(f"Uninstalled MOS Suite from {target} (depth_anything_v2_small.onnx preserved if present).")
    raise SystemExit(0)

if args.only.strip():
    selected = [x.strip() for x in args.only.split(",") if x.strip()]
else:
    selected = [e["id"] for e in manifest["effects"]]

res = core.install_suite(
    target_dir=target,
    selected_ids=selected,
    names_lang=args.names,
    params_lang=args.params,
    download_model=args.download_model,
    mirror_mode=args.mirror,
    ui_lang=ui_lang,
    bundle_dir=bundle,
    progress=log_prog,
)
if not res.get("ok"):
    print(f"ERROR: {res.get('error')}", file=sys.stderr)
    raise SystemExit(1)

print(f"Installed {res['installedCount']} effect(s) into {target}.")
if res.get("installedAnyAiDepth"):
    ms = res.get("modelStatus")
    if ms in ("downloaded", "present"):
        print(f"AI depth model status: {ms} (ready).")
    elif ms == "failed":
        print(f"WARNING: AI depth model download failed: {res.get('modelError')}", file=sys.stderr)
        print("You can retry with ./download-depth-model.sh or download manually (see docs/).")
    else:
        print("AI depth model skipped. Run ./download-depth-model.sh or download manually anytime.")
PY
