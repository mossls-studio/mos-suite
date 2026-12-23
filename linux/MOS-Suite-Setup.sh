#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 MOSSLS
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]] && python3 -c "import PyQt6" >/dev/null 2>&1; then
  exec python3 "$HERE/installer_gui.py" "$@"
fi
echo "PyQt6 or graphical display unavailable; running CLI installer."
exec "$HERE/install.sh" "$@"
