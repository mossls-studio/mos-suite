#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 MOSSLS
"""Pure-stdlib install, uninstall, state detection, and AI depth model downloader
for MOS Suite on Linux. Shared by both the PyQt6 M3 GUI wizard and CLI scripts.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import locale
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

ProgressFn = Callable[[float, str], None]

CONFIG_NAME = "mos-suite.json"
RECORD_DIR = "mos-suite"
STARTUP_SCRIPT = "mos-load-helpers.jsx"
LOOKS_SCRIPT = "mos_looks_editor.jsx"


def bundle_root() -> Path:
    return Path(__file__).resolve().parent


def load_manifest(root: Optional[Path] = None) -> dict:
    base = root or bundle_root()
    with open(base / "manifest.json", "r", encoding="utf-8") as f:
        return json.load(f)


def system_lang() -> str:
    for env_key in ("LC_ALL", "LC_MESSAGES", "LANG"):
        val = os.environ.get(env_key, "")
        if val.lower().startswith("zh"):
            return "zh"
    try:
        loc = (locale.getdefaultlocale()[0] or "").lower()
        if loc.startswith("zh"):
            return "zh"
    except Exception:
        pass
    return "en"


def resolve_names(raw: str) -> str:
    return "en" if raw == "en" else system_lang()


def resolve_params(raw: str) -> str:
    if raw in ("zh", "en"):
        return raw
    return system_lang()


def default_target_dir() -> Path:
    # Prefer explicit env override, then existing EffectCraft config/portable dirs.
    env_dir = os.environ.get("EFFECTCRAFT_CONFIG_DIR", "").strip()
    if env_dir:
        return Path(env_dir)
    xdg = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))
    candidates = [
        xdg / "effectcraft",
        xdg / "EffectCraft",
        Path.home() / ".local" / "share" / "effectcraft",
        Path.home() / ".local" / "share" / "EffectCraft",
    ]
    for c in candidates:
        if (c / "helpers").is_dir() or (c / "Plug-ins").is_dir() or (c / CONFIG_NAME).is_file():
            return c
    return xdg / "effectcraft"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def is_depth_model_valid(target_dir: Path, model_info: dict) -> bool:
    p = target_dir / "models" / model_info["filename"]
    if not p.is_file():
        return False
    try:
        if p.stat().st_size != int(model_info["sizeBytes"]):
            return False
        return sha256_file(p).lower() == model_info["sha256"].lower()
    except OSError:
        return False


def detect_state(target_dir: Path, manifest: dict) -> dict:
    cfg_path = target_dir / CONFIG_NAME
    state = {
        "installed": False,
        "suiteVersion": "",
        "namesLanguage": "system",
        "paramsLanguage": "system",
        "files": [],
        "installedIds": set(),
    }
    if cfg_path.is_file():
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
            state["installed"] = True
            state["suiteVersion"] = str(data.get("suiteVersion") or "")
            if data.get("namesLanguage") in ("system", "en"):
                state["namesLanguage"] = data["namesLanguage"]
            if data.get("paramsLanguage") in ("system", "zh", "en"):
                state["paramsLanguage"] = data["paramsLanguage"]
            state["files"] = list(data.get("files") or [])
        except Exception:
            pass
    for eff in manifest.get("effects", []):
        if eff["type"] == "helper":
            if (target_dir / "helpers" / eff["bin"]).is_file():
                state["installedIds"].add(eff["id"])
        else:
            if (target_dir / "Plug-ins" / eff["wasm"]).is_file():
                state["installedIds"].add(eff["id"])
    return state


def kill_running_helpers(target_dir: Path, names: List[str]) -> None:
    """Best-effort SIGTERM/SIGKILL for running helper processes matching installed names."""
    target_set = set(names)
    try:
        proc_root = Path("/proc")
        if proc_root.is_dir():
            my_pid = os.getpid()
            for entry in proc_root.iterdir():
                if not entry.name.isdigit():
                    continue
                pid = int(entry.name)
                if pid == my_pid:
                    continue
                try:
                    exe = os.readlink(entry / "exe").replace(" (deleted)", "")
                    base = os.path.basename(exe)
                    if base in target_set:
                        # Only kill helpers under target_dir or any MOS helper matching exact name
                        os.kill(pid, signal.SIGTERM)
                except OSError:
                    continue
            time.sleep(0.25)
    except Exception:
        pass


def atomic_copy(src: Path, dst: Path, executable: bool = False) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.parent / f".{dst.name}.tmp-{os.getpid()}"
    try:
        shutil.copy2(src, tmp)
        if executable:
            mode = tmp.stat().st_mode
            tmp.chmod(mode | 0o755)
        os.replace(tmp, dst)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def retire_legacy(target_dir: Path, sub_src: str, sub_dst: str, filename: str) -> None:
    src = target_dir / sub_src / filename
    if not src.exists():
        return
    dst_dir = target_dir / sub_dst
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / filename
    try:
        os.replace(src, dst)
    except OSError:
        try:
            shutil.move(str(src), str(dst))
        except OSError:
            pass


def download_depth_model(
    target_dir: Path,
    model_info: dict,
    mirror_mode: str = "auto",
    progress: Optional[ProgressFn] = None,
    p_start: float = 0.0,
    p_end: float = 1.0,
    ui_lang: str = "zh",
) -> Tuple[str, str]:
    """Download Depth Anything V2 Small ONNX with fallback and SHA-256 verification.
    Returns (status, error_message) where status in {'present', 'downloaded', 'failed'}.
    """
    if is_depth_model_valid(target_dir, model_info):
        return ("present", "")

    urls_map = model_info.get("urls") or {}
    if mirror_mode == "hf":
        urls = [urls_map["hf"]]
    elif mirror_mode == "mirror":
        urls = [urls_map["mirror"]]
    else:
        urls = [urls_map["hf"], urls_map["mirror"]]

    models_dir = target_dir / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    dest = models_dir / model_info["filename"]
    part = models_dir / f"{model_info['filename']}.part"
    expected_size = int(model_info["sizeBytes"])
    expected_sha = model_info["sha256"].lower()
    last_err = ""

    for url in urls:
        try:
            if progress:
                msg = (
                    f"正在连接下载深度模型（{'hf-mirror' if 'hf-mirror' in url else 'Hugging Face'}）…"
                    if ui_lang == "zh"
                    else f"Connecting to {'hf-mirror' if 'hf-mirror' in url else 'Hugging Face'}…"
                )
                progress(p_start, msg)

            req = urllib.request.Request(
                url,
                headers={"User-Agent": "MOS-Suite-Setup/2.0.0"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp, open(part, "wb") as out:
                total = int(resp.headers.get("Content-Length") or expected_size)
                received = 0
                t0 = time.monotonic()
                last_report = 0.0
                while True:
                    chunk = resp.read(128 * 1024)
                    if not chunk:
                        break
                    out.write(chunk)
                    received += len(chunk)
                    now = time.monotonic()
                    if progress and (now - last_report >= 0.12 or received >= total):
                        last_report = now
                        pct = min(100.0, received * 100.0 / max(1, total))
                        speed = received / max(0.05, now - t0) / 1048576.0
                        frac = p_start + (p_end - p_start) * 0.92 * (pct / 100.0)
                        msg = (
                            f"正在下载深度模型：{received/1048576:.1f} / {total/1048576:.1f} MB ({pct:.0f}% · {speed:.1f} MB/s)"
                            if ui_lang == "zh"
                            else f"Downloading depth model: {received/1048576:.1f} / {total/1048576:.1f} MB ({pct:.0f}% · {speed:.1f} MB/s)"
                        )
                        progress(frac, msg)

            if progress:
                msg = "正在校验深度模型 SHA-256…" if ui_lang == "zh" else "Verifying depth model SHA-256…"
                progress(p_start + (p_end - p_start) * 0.95, msg)

            actual_sha = sha256_file(part).lower()
            if actual_sha != expected_sha:
                try:
                    part.unlink()
                except OSError:
                    pass
                last_err = f"SHA-256 mismatch (got {actual_sha[:12]}…)"
                continue

            os.replace(part, dest)
            return ("downloaded", "")
        except Exception as exc:
            try:
                if part.exists():
                    part.unlink()
            except OSError:
                pass
            last_err = str(exc)

    return ("failed", last_err)


def install_suite(
    target_dir: Path,
    selected_ids: List[str],
    names_lang: str = "system",
    params_lang: str = "system",
    download_model: bool = False,
    mirror_mode: str = "auto",
    ui_lang: str = "zh",
    bundle_dir: Optional[Path] = None,
    progress: Optional[ProgressFn] = None,
) -> dict:
    base = bundle_dir or bundle_root()
    manifest = load_manifest(base)
    manual = base / "manual"
    version = manifest["suiteVersion"]
    model_info = (manifest.get("models") or [None])[0]

    sel_set = set(selected_ids)
    chosen = [e for e in manifest["effects"] if e["id"] in sel_set]
    if not chosen:
        return {"ok": False, "error": "No effects selected." if ui_lang == "en" else "未选择任何效果。"}

    def emit(frac: float, msg: str) -> None:
        if progress:
            progress(frac, msg)

    try:
        helper_names = [e["bin"] for e in manifest["effects"] if e["type"] == "helper"]
        helper_names += list((manifest.get("retired") or {}).get("helpers") or [])
        kill_running_helpers(target_dir, helper_names)
        target_dir.mkdir(parents=True, exist_ok=True)

        # Retire merged / obsolete items cleanly
        retired = manifest.get("retired") or {}
        for old_h in retired.get("helpers", []):
            retire_legacy(target_dir, "helpers", "helpers_disabled", old_h)
        for old_w in retired.get("wasm", []):
            retire_legacy(target_dir, "Plug-ins", "Plug-ins-disabled", old_w)

        names_res = resolve_names(names_lang)
        params_res = resolve_params(params_lang)
        variant = f"{names_res}-{params_res}"

        any_helper = any(e["type"] == "helper" for e in chosen)
        any_ai = any(e.get("aiDepth") for e in chosen)
        want_dl = bool(download_model and any_ai and model_info is not None)
        phase_end = 0.56 if want_dl else 0.86
        step = (phase_end - 0.06) / max(1, len(chosen) + (1 if any_helper else 0))
        cur = 0.06

        recorded_files: List[str] = []
        installed_components: Dict[str, str] = {}

        for eff in chosen:
            if eff.get("legacyWasm"):
                retire_legacy(target_dir, "Plug-ins", "Plug-ins-disabled", eff["legacyWasm"])
            disp = eff["nameEn"] if names_res == "en" else eff["nameZh"]
            if eff["type"] == "helper":
                emit(cur, f"正在安装外部助手 {disp}…" if ui_lang == "zh" else f"Installing helper {disp}…")
                src = manual / "helpers" / eff["bin"]
                if not src.is_file():
                    raise FileNotFoundError(f"Missing helper binary: {src}")
                rel = f"helpers/{eff['bin']}"
                atomic_copy(src, target_dir / rel, executable=True)
                recorded_files.append(rel)
            else:
                emit(cur, f"正在安装 {disp}…" if ui_lang == "zh" else f"Installing {disp}…")
                src = manual / "plug-ins" / variant / eff["wasm"]
                if not src.is_file():
                    raise FileNotFoundError(f"Missing WASM plugin: {src}")
                rel = f"Plug-ins/{eff['wasm']}"
                atomic_copy(src, target_dir / rel, executable=False)
                recorded_files.append(rel)

            companion = eff.get("companion")
            if companion:
                c_src = manual / companion
                if c_src.is_file():
                    atomic_copy(c_src, target_dir / companion, executable=False)
                    recorded_files.append(companion)

            installed_components[eff["id"]] = eff["version"]
            cur += step

        if any_helper:
            emit(cur, "正在写入启动脚本…" if ui_lang == "zh" else "Installing helper startup script…")
            jsx_src = manual / "Scripts" / "Startup" / STARTUP_SCRIPT
            if jsx_src.is_file():
                rel = f"Scripts/Startup/{STARTUP_SCRIPT}"
                atomic_copy(jsx_src, target_dir / rel, executable=False)
                recorded_files.append(rel)

        if any_ai and model_info:
            w_name = model_info["worker"]
            w_src = manual / "models" / w_name
            if w_src.is_file():
                rel = f"models/{w_name}"
                atomic_copy(w_src, target_dir / rel, executable=True)
                recorded_files.append(rel)

        emit(phase_end + 0.02, "正在写入双语文档…" if ui_lang == "zh" else "Writing bilingual guides…")
        for lang, fn in (("zh", "安装说明.md"), ("en", "Install-Guide.md")):
            m_src = base / "docs" / lang / fn
            if m_src.is_file():
                rel = f"{RECORD_DIR}/manual/{lang}/{fn}"
                atomic_copy(m_src, target_dir / rel, executable=False)
                recorded_files.append(rel)

        emit(phase_end + 0.05, "正在写入语言配置…" if ui_lang == "zh" else "Writing language configuration…")
        cfg = {
            "schema": 2,
            "suiteVersion": version,
            "namesLanguage": names_lang,
            "paramsLanguage": params_lang,
            "namesResolved": names_res,
            "paramsResolved": params_res,
            "effectsLanguage": names_res,
            "installerLanguage": ui_lang,
            "installedAt": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "root": str(target_dir),
            "components": installed_components,
            "files": recorded_files,
        }
        rec_dir = target_dir / RECORD_DIR
        rec_dir.mkdir(parents=True, exist_ok=True)
        cfg_text = json.dumps(cfg, ensure_ascii=False, indent=2)
        (target_dir / CONFIG_NAME).write_text(cfg_text, encoding="utf-8")
        (rec_dir / "install.json").write_text(cfg_text, encoding="utf-8")

        # Verify installed files
        emit(phase_end + 0.08, "正在校验已安装文件…" if ui_lang == "zh" else "Verifying installed files…")
        for rel in recorded_files:
            if not (target_dir / rel).is_file():
                raise IOError(f"Verification failed: {target_dir / rel}")

        model_status = "skipped"
        model_error = ""
        if want_dl and model_info:
            model_status, model_error = download_depth_model(
                target_dir=target_dir,
                model_info=model_info,
                mirror_mode=mirror_mode,
                progress=emit,
                p_start=phase_end + 0.10,
                p_end=0.99,
                ui_lang=ui_lang,
            )
        elif any_ai and model_info and is_depth_model_valid(target_dir, model_info):
            model_status = "present"

        emit(1.0, "全部完成" if ui_lang == "zh" else "All done")
        return {
            "ok": True,
            "installedCount": len(chosen),
            "installedAnyHelper": any_helper,
            "installedAnyAiDepth": any_ai,
            "modelStatus": model_status,
            "modelError": model_error,
            "root": str(target_dir),
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc), "root": str(target_dir)}


def uninstall_suite(
    target_dir: Path,
    ui_lang: str = "zh",
    bundle_dir: Optional[Path] = None,
    progress: Optional[ProgressFn] = None,
) -> dict:
    base = bundle_dir or bundle_root()
    manifest = load_manifest(base)
    model_info = (manifest.get("models") or [None])[0]
    model_filename = model_info["filename"] if model_info else "depth_anything_v2_small.onnx"

    def emit(frac: float, msg: str) -> None:
        if progress:
            progress(frac, msg)

    try:
        helper_names = [e["bin"] for e in manifest["effects"] if e["type"] == "helper"]
        helper_names += list((manifest.get("retired") or {}).get("helpers") or [])
        kill_running_helpers(target_dir, helper_names)

        state = detect_state(target_dir, manifest)
        to_remove = list(state["files"])
        retired = manifest.get("retired") or {}
        known = [f"Plug-ins/{w}" for w in retired.get("wasm", [])]
        known += [f"helpers/{h}" for h in retired.get("helpers", [])]
        for eff in manifest["effects"]:
            if eff["type"] == "helper":
                known.append(f"helpers/{eff['bin']}")
            else:
                known.append(f"Plug-ins/{eff['wasm']}")
            if eff.get("companion"):
                known.append(eff["companion"])
        known.append(f"Scripts/Startup/{STARTUP_SCRIPT}")
        if model_info:
            known.append(f"models/{model_info['worker']}")
        known.append(f"{RECORD_DIR}/manual/zh/安装说明.md")
        known.append(f"{RECORD_DIR}/manual/en/Install-Guide.md")

        for k in known:
            if k not in to_remove:
                to_remove.append(k)

        for i, rel in enumerate(to_remove):
            if model_filename in rel:
                continue  # Preserve user-downloaded 94.5 MB model
            emit(0.15 + 0.75 * (i / max(1, len(to_remove))), f"正在移除 {os.path.basename(rel)}…" if ui_lang == "zh" else f"Removing {os.path.basename(rel)}…")
            p = target_dir / rel.replace("\\", "/")
            if p.is_file():
                try:
                    p.unlink()
                except OSError:
                    pass

        rec_dir = target_dir / RECORD_DIR
        if rec_dir.is_dir():
            shutil.rmtree(rec_dir, ignore_errors=True)
        cfg = target_dir / CONFIG_NAME
        if cfg.is_file():
            try:
                cfg.unlink()
            except OSError:
                pass

        emit(1.0, "全部完成" if ui_lang == "zh" else "All done")
        return {"ok": True, "root": str(target_dir)}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "root": str(target_dir)}
