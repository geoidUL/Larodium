#!/usr/bin/env bash
set -euo pipefail

if [ "$(id -u)" -eq 0 ] && [ -n "${SUDO_USER:-}" ] && [ "$SUDO_USER" != "root" ]; then
    TARGET_HOME="$(getent passwd "$SUDO_USER" | cut -d: -f6)"
else
    TARGET_HOME="$HOME"
fi

echo "==> Dezinstalare Larodium..."
pkill -u "${SUDO_USER:-$(id -un)}" -f 'python[0-9.]* .*/larodium\.py' || true
sudo rm -f /usr/local/bin/larodium-helper /etc/sudoers.d/larodium
rm -f "$TARGET_HOME/.local/bin/larodium.py"
rm -f "$TARGET_HOME/.local/share/applications/larodium.desktop"
rm -f "$TARGET_HOME/.local/share/icons/hicolor/scalable/apps/larodium.svg"
rm -f "$TARGET_HOME/.local/share/icons/hicolor/128x128/apps/larodium.png"
rm -f "$TARGET_HOME/.config/autostart/larodium.desktop"
rm -rf "$TARGET_HOME/.config/larodium"
rm -rf "$TARGET_HOME/.local/share/larodium"
rm -rf "$TARGET_HOME/.local/bin/__pycache__/larodium."*

command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$TARGET_HOME/.local/share/applications" >/dev/null 2>&1 || true
command -v kbuildsycoca6 >/dev/null 2>&1 && kbuildsycoca6 >/dev/null 2>&1 || true

echo "Larodium a fost dezinstalat complet."
