#!/usr/bin/env bash
set -euo pipefail

export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

if [ "$(id -u)" -ne 0 ]; then
    echo "ERROR: Acest script trebuie rulat cu drepturi de administrator (root)." >&2
    exit 1
fi

ACTION="${1:-}"

install_missing_deps() {
    local pkg_mgr="$1"
    echo "STEP:deps"
    case "$pkg_mgr" in
        pacman)
            local pkgs=()
            command -v lspci >/dev/null 2>&1 || pkgs+=("pciutils")
            if [ "${#pkgs[@]}" -gt 0 ]; then
                echo "LOG: Instalare pachete cu pacman: ${pkgs[*]}"
                if ! pacman -S --needed --noconfirm "${pkgs[@]}"; then
                    echo "LOG: ATENTIE: pacman nu a putut instala ${pkgs[*]}. Dacă baza de date e veche, actualizează sistemul (pacman -Syu)."
                fi
            else
                echo "LOG: Dependențele pacman sunt deja instalate."
            fi
            ;;
        dnf)
            local pkgs=()
            command -v lspci >/dev/null 2>&1 || pkgs+=("pciutils")
            if [ "${#pkgs[@]}" -gt 0 ]; then
                echo "LOG: Instalare pachete cu dnf: ${pkgs[*]}"
                dnf install -y "${pkgs[@]}" || echo "LOG: ATENTIE: dnf nu a putut instala ${pkgs[*]}."
            else
                echo "LOG: Dependențele dnf sunt deja instalate."
            fi
            ;;
        apt-get)
            local pkgs=()
            command -v lspci >/dev/null 2>&1 || pkgs+=("pciutils")
            if [ "${#pkgs[@]}" -gt 0 ]; then
                echo "LOG: Instalare pachete cu apt-get: ${pkgs[*]}"
                if ! DEBIAN_FRONTEND=noninteractive apt-get install -y "${pkgs[@]}"; then
                    DEBIAN_FRONTEND=noninteractive apt-get update -qq || true
                    DEBIAN_FRONTEND=noninteractive apt-get install -y "${pkgs[@]}" || echo "LOG: ATENTIE: apt-get nu a putut instala ${pkgs[*]}."
                fi
            else
                echo "LOG: Dependențele apt-get sunt deja instalate."
            fi
            ;;
        zypper)
            local pkgs=()
            command -v lspci >/dev/null 2>&1 || pkgs+=("pciutils")
            if [ "${#pkgs[@]}" -gt 0 ]; then
                echo "LOG: Instalare pachete cu zypper: ${pkgs[*]}"
                zypper --non-interactive install "${pkgs[@]}" || echo "LOG: ATENTIE: zypper nu a putut instala ${pkgs[*]}."
            else
                echo "LOG: Dependențele zypper sunt deja instalate."
            fi
            ;;
        none)
            echo "LOG: Manager de pachete necunoscut — sar peste instalarea pachetelor opționale."
            ;;
        *)
            echo "ERROR: Manager de pachete invalid: $pkg_mgr" >&2
            exit 2
            ;;
    esac
}

case "$ACTION" in
    install)
        TARGET_USER="${2:-}"
        HELPER_SRC="${3:-}"
        DO_DEPS="${4:-0}"
        PKG_MGR="${5:-none}"

        if ! [[ "$TARGET_USER" =~ ^[a-zA-Z0-9._-]+$ ]] || [ "$TARGET_USER" = "root" ] || ! id -u "$TARGET_USER" >/dev/null 2>&1; then
            echo "ERROR: Utilizator țintă invalid: $TARGET_USER" >&2
            exit 2
        fi
        if [ ! -f "$HELPER_SRC" ] || [ -L "$HELPER_SRC" ] || [ "$(basename "$HELPER_SRC")" != "larodium-helper" ]; then
            echo "ERROR: Sursă helper invalidă: $HELPER_SRC" >&2
            exit 2
        fi
        if [ "$DO_DEPS" != "0" ] && [ "$DO_DEPS" != "1" ]; then
            echo "ERROR: Argument DO_DEPS invalid." >&2
            exit 2
        fi

        if [ "$DO_DEPS" = "1" ]; then
            install_missing_deps "$PKG_MGR"
        fi

        echo "STEP:helper"
        echo "LOG: Instalare /usr/local/bin/larodium-helper (root:root, 0755)"
        install -o root -g root -m 755 "$HELPER_SRC" /usr/local/bin/larodium-helper

        echo "STEP:sudoers"
        SUDOERS_TMP="$(mktemp)"
        trap 'rm -f "$SUDOERS_TMP"' EXIT
        printf '%s ALL=(root) NOPASSWD: /usr/local/bin/larodium-helper\n' "$TARGET_USER" > "$SUDOERS_TMP"
        if visudo -cf "$SUDOERS_TMP" >/dev/null 2>&1; then
            install -o root -g root -m 440 "$SUDOERS_TMP" /etc/sudoers.d/larodium
            echo "LOG: Regulă sudoers validată și salvată în /etc/sudoers.d/larodium"
        else
            echo "ERROR: Validarea visudo a eșuat. Nu am modificat /etc/sudoers.d/." >&2
            exit 1
        fi
        echo "DONE"
        ;;

    uninstall)
        echo "STEP:remove_root"
        echo "LOG: Ștergere /usr/local/bin/larodium-helper și /etc/sudoers.d/larodium"
        rm -f /usr/local/bin/larodium-helper /etc/sudoers.d/larodium
        echo "DONE"
        ;;

    *)
        echo "ERROR: Acțiune invalidă (folosește install sau uninstall)." >&2
        exit 2
        ;;
esac
