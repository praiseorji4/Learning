#!/usr/bin/env bash
# Study Studio as a desktop app: start it at login (systemd user service) and add it to the app menu.
# Run once per laptop:  desktop/install.sh        Undo:  desktop/uninstall.sh
set -euo pipefail
REPO="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
[ -x "$REPO/.venv/bin/python" ] || { echo "No .venv in $REPO. Run ./studio setup first."; exit 1; }

mkdir -p "$CONFIG/systemd/user" "$DATA/applications" "$DATA/icons/hicolor/scalable/apps"

cat > "$CONFIG/systemd/user/study-studio.service" <<UNIT
[Unit]
Description=Robotics Study Studio (local, syncs progress with the Command Center hub)

[Service]
WorkingDirectory=$REPO
# ROS's PYTHONPATH must never reach the 3.12 venv.
UnsetEnvironment=PYTHONPATH
Environment=PYTHONUNBUFFERED=1
ExecStart=$REPO/.venv/bin/python -m studio serve --no-browser
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
UNIT

cat > "$DATA/applications/study-studio.desktop" <<ENTRY
[Desktop Entry]
Type=Application
Name=Study Studio
Comment=Lessons, books, the tutor and your robot code
Exec=$REPO/desktop/open-studio
Icon=study-studio
Terminal=false
Categories=Education;
StartupNotify=true
ENTRY

cp "$REPO/studio-ui/public/favicon.svg" "$DATA/icons/hicolor/scalable/apps/study-studio.svg"
update-desktop-database "$DATA/applications" >/dev/null 2>&1 || true
gtk-update-icon-cache -q "$DATA/icons/hicolor" >/dev/null 2>&1 || true

systemctl --user daemon-reload
systemctl --user enable --now study-studio.service
echo "Study Studio starts at login and is in the app menu. Status: systemctl --user status study-studio"
