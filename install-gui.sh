#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:${PATH:-}"

notify_error() {
    local msg="$1"
    if command -v kdialog >/dev/null 2>&1; then
        kdialog --title "Larodium Setup" --error "$msg" || true
    elif command -v zenity >/dev/null 2>&1; then
        zenity --error --title="Larodium Setup" --width=420 --text="$msg" || true
    else
        echo "EROARE: $msg" >&2
    fi
}

ask_yes_no() {
    local msg="$1"
    if command -v kdialog >/dev/null 2>&1; then
        kdialog --title "Larodium Setup" --yesno "$msg"
        return $?
    elif command -v zenity >/dev/null 2>&1; then
        zenity --question --title="Larodium Setup" --width=440 --ok-label="Instalează" --cancel-label="Anulează" --text="$msg"
        return $?
    elif [ -t 0 ]; then
        read -r -p "$msg [d/N]: " ans
        [[ "$ans" =~ ^[dDyY]$ ]]
        return $?
    else
        return 1
    fi
}

detect_pkg_mgr() {
    if command -v pacman >/dev/null 2>&1; then
        echo "pacman"
    elif command -v dnf >/dev/null 2>&1; then
        echo "dnf"
    elif command -v apt-get >/dev/null 2>&1; then
        echo "apt-get"
    elif command -v zypper >/dev/null 2>&1; then
        echo "zypper"
    else
        echo "none"
    fi
}

launch_in_terminal() {
    local cmd="$1"
    if command -v konsole >/dev/null 2>&1; then
        konsole -e bash -c "$cmd"
    elif command -v kitty >/dev/null 2>&1; then
        kitty bash -c "$cmd"
    elif command -v alacritty >/dev/null 2>&1; then
        alacritty -e bash -c "$cmd"
    elif command -v gnome-terminal >/dev/null 2>&1; then
        gnome-terminal --wait -- bash -c "$cmd"
    elif command -v xterm >/dev/null 2>&1; then
        xterm -e bash -c "$cmd"
    else
        return 1
    fi
}

if ! command -v python3 >/dev/null 2>&1; then
    notify_error "python3 nu a fost găsit pe sistem. Instalează Python 3 din managerul de pachete al distribuției."
    exit 1
fi

if ! python3 -c "import PyQt6.QtWidgets" >/dev/null 2>&1; then
    PKG_MGR="$(detect_pkg_mgr)"
    case "$PKG_MGR" in
        pacman)
            PKGS="python-pyqt6 pciutils"
            INSTALL_CMD="pacman -S --needed --noconfirm python-pyqt6 pciutils"
            ;;
        dnf)
            PKGS="python3-pyqt6 pciutils"
            INSTALL_CMD="dnf install -y python3-pyqt6 pciutils"
            ;;
        apt-get)
            PKGS="python3-pyqt6 pciutils"
            INSTALL_CMD="DEBIAN_FRONTEND=noninteractive apt-get install -y python3-pyqt6 pciutils"
            ;;
        zypper)
            PKGS="python3-qt6 pciutils"
            INSTALL_CMD="zypper --non-interactive install python3-qt6 pciutils"
            ;;
        *)
            notify_error "PyQt6 nu este instalat și nu am recunoscut managerul de pachete.\nInstalează manual pachetul PyQt6 și apoi redeschide Larodium-Installer.desktop."
            exit 1
            ;;
    esac

    if ! ask_yes_no "Pentru a porni interfața grafică Larodium Setup este necesar pachetul:\n\n  $PKGS\n\nVrei să îl instalez automat acum? (Vei introduce parola de administrator.)"; then
        exit 0
    fi

    if command -v pkexec >/dev/null 2>&1; then
        STATUS=0
        BOOT_ERR="$(mktemp)"
        if command -v zenity >/dev/null 2>&1; then
            set +e
            pkexec bash -c "export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin; $INSTALL_CMD" 2>"$BOOT_ERR"                 | zenity --progress --pulsate --auto-close --no-cancel --title="Larodium Setup" --text="Se instalează $PKGS..."
            STATUS="${PIPESTATUS[0]}"
            set -e
        else
            pkexec bash -c "export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin; $INSTALL_CMD" 2>"$BOOT_ERR" || STATUS=$?
        fi
        ERR_TXT="$(tail -n 10 "$BOOT_ERR" 2>/dev/null || true)"
        rm -f "$BOOT_ERR"
        if [ "$STATUS" -eq 126 ]; then
            exit 0
        elif [ "$STATUS" -ne 0 ] && ! python3 -c "import PyQt6.QtWidgets" >/dev/null 2>&1; then
            if ! launch_in_terminal "echo 'Instalare $PKGS...'; sudo $INSTALL_CMD; echo ''; read -r -p 'Apasă Enter pentru a continua...' _"; then
                notify_error "Nu am putut instala $PKGS automat.\n\nDetalii:\n$ERR_TXT"
                exit 1
            fi
        fi
    else
        if ! launch_in_terminal "echo 'Instalare $PKGS...'; sudo $INSTALL_CMD; echo ''; read -r -p 'Apasă Enter pentru a continua...' _"; then
            notify_error "Nici pkexec și nici un terminal grafic nu au fost găsite.\nInstalează manual: $PKGS"
            exit 1
        fi
    fi

    if ! python3 -c "import PyQt6.QtWidgets" >/dev/null 2>&1; then
        notify_error "PyQt6 tot lipsește după tentativa de instalare.\nDacă folosești SteamOS cu sistem read-only sau nu ai internet, verifică conexiunea și încearcă din nou."
        exit 1
    fi
fi

exec python3 "$SCRIPT_DIR/larodium_installer.py"
