#!/usr/bin/env bash
# Undo desktop/install.sh: stop the login service and remove the menu entry and icon.
set -euo pipefail
CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
systemctl --user disable --now study-studio.service || true
rm -f "$CONFIG/systemd/user/study-studio.service" "$DATA/applications/study-studio.desktop" \
      "$DATA/icons/hicolor/scalable/apps/study-studio.svg"
systemctl --user daemon-reload || true
echo "Study Studio no longer starts at login. ./studio still works."
