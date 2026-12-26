#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ "$(id -u)" -eq 0 ]; then
    echo "Rulează scriptul ca utilizator normal (fără sudo): bash install.sh" >&2
    exit 1
fi
TARGET_USER="$(id -un)"
TARGET_HOME="$HOME"

echo "==> Instalare Larodium (mod CLI) pentru: $TARGET_USER"
sudo bash "$SCRIPT_DIR/larodium_root_action.sh" install "$TARGET_USER" "$SCRIPT_DIR/larodium-helper" 0 none

mkdir -p "$TARGET_HOME/.local/bin" "$TARGET_HOME/.local/share/applications" "$TARGET_HOME/.local/share/icons/hicolor/128x128/apps" "$TARGET_HOME/.local/share/larodium"
pkill -u "$TARGET_USER" -f 'python[0-9.]* .*/larodium\.py' || true
install -m 755 "$SCRIPT_DIR/larodium.py" "$TARGET_HOME/.local/bin/larodium.py"
install -m 644 "$SCRIPT_DIR/larodium-icon.png" "$TARGET_HOME/.local/share/icons/hicolor/128x128/apps/larodium.png"
rm -f "$TARGET_HOME/.local/share/icons/hicolor/scalable/apps/larodium.svg"
for f in larodium.py larodium_installer.py larodium_root_action.sh larodium-helper larodium-icon.png install-gui.sh Larodium-Installer.desktop; do
    [ -f "$SCRIPT_DIR/$f" ] && install -m 755 "$SCRIPT_DIR/$f" "$TARGET_HOME/.local/share/larodium/$f"
done

cat > "$TARGET_HOME/.local/share/applications/larodium.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Larodium
Comment=Utilitar independent de telemetrie și profiluri GPU pentru Linux
Exec=python3 "$TARGET_HOME/.local/bin/larodium.py"
Icon=$TARGET_HOME/.local/share/icons/hicolor/128x128/apps/larodium.png
Terminal=false
Categories=System;Settings;Utility;
Keywords=gpu;telemetry;profile;larodium;
EOF

command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$TARGET_HOME/.local/share/applications" >/dev/null 2>&1 || true
command -v kbuildsycoca6 >/dev/null 2>&1 && kbuildsycoca6 >/dev/null 2>&1 || true

echo "Gata! Pornește Larodium din meniul de aplicații sau cu: python3 ~/.local/bin/larodium.py"
