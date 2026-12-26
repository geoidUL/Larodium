#!/usr/bin/env python3
"""Larodium Setup — asistent grafic de instalare și dezinstalare pentru Linux.

Nu necesită comenzi în terminal: folosește Polkit (pkexec) pentru parola de
administrator, cu fallback automat la un dialog mascat sudo -S dacă lipsește
un agent Polkit activ.
"""

from __future__ import annotations

import getpass
import glob
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QPointF, Qt, QThread, pyqtSignal
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPen,
    QPixmap,
    QPolygonF,
)
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

APP_NAME = "Larodium"
APP_VERSION = "1.3.0"

SCRIPT_DIR = Path(__file__).resolve().parent
LOCAL_BIN = Path.home() / ".local" / "bin"
TARGET_APP = LOCAL_BIN / "larodium.py"
ICON_DIR = Path.home() / ".local" / "share" / "icons" / "hicolor" / "128x128" / "apps"
TARGET_ICON = ICON_DIR / "larodium.png"
OLD_SVG_ICON = Path.home() / ".local" / "share" / "icons" / "hicolor" / "scalable" / "apps" / "larodium.svg"
DESKTOP_DIR = Path.home() / ".local" / "share" / "applications"
TARGET_DESKTOP = DESKTOP_DIR / "larodium.desktop"
AUTOSTART_DIR = Path.home() / ".config" / "autostart"
TARGET_AUTOSTART = AUTOSTART_DIR / "larodium.desktop"
CONFIG_DIR = Path.home() / ".config" / "larodium"
CONFIG_FILE = CONFIG_DIR / "config.json"
SETUP_STORE_DIR = Path.home() / ".local" / "share" / "larodium"
HELPER_PATH = Path("/usr/local/bin/larodium-helper")
SUDOERS_PATH = Path("/etc/sudoers.d/larodium")

CARD_RE = re.compile(r"^card\d+$")

THEMES = {
    "cobalt": {
        "bg_start": "#060E1F",
        "bg_mid": "#0A1833",
        "bg_end": "#0D2347",
        "card_bg": "rgba(13, 27, 52, 0.90)",
        "card_border": "#1E3A66",
        "radius": 14,
        "btn_radius": 10,
        "accent_dark": "#0F5FAF",
        "accent_main": "#19A3FF",
        "accent_bright": "#47E6FF",
        "accent_soft": "rgba(25, 163, 255, 0.16)",
        "text_main": "#F1F6FF",
        "text_dim": "#8AA4CB",
        "track_bg": "#162C50",
        "input_bg": "#0B1933",
    },
    "crimson": {
        "bg_start": "#0C0B0E",
        "bg_mid": "#151014",
        "bg_end": "#241016",
        "card_bg": "rgba(22, 19, 24, 0.94)",
        "card_border": "#36272E",
        "radius": 6,
        "btn_radius": 5,
        "accent_dark": "#B31828",
        "accent_main": "#E63946",
        "accent_bright": "#FF6B6B",
        "accent_soft": "rgba(230, 57, 70, 0.16)",
        "text_main": "#F8F4F5",
        "text_dim": "#AC9BA0",
        "track_bg": "#2E2226",
        "input_bg": "#161115",
    },
}


def build_qss(theme_key: str) -> str:
    t = THEMES[theme_key]
    return f"""
* {{
    font-family: "Inter", "Noto Sans", "DejaVu Sans", sans-serif;
    color: {t["text_main"]};
}}
QFrame#RootBg, QDialog {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t["bg_start"]}, stop:0.55 {t["bg_mid"]}, stop:1 {t["bg_end"]});
}}
QLabel {{
    background: transparent;
}}
QLabel#TitleLbl {{
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 0.5px;
}}
QLabel#SubLbl {{
    font-size: 12px;
    color: {t["text_dim"]};
}}
QLabel#SectionLbl {{
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.9px;
    color: {t["text_dim"]};
}}
QFrame#Card {{
    background-color: {t["card_bg"]};
    border: 1px solid {t["card_border"]};
    border-radius: {t["radius"]}px;
}}
QFrame#ThemeBox {{
    background-color: rgba(0, 0, 0, 0.34);
    border: 1px solid {t["card_border"]};
    border-radius: {t["btn_radius"]}px;
}}
QPushButton#ThemeCobaltBtn, QPushButton#ThemeCrimsonBtn {{
    border: none;
    border-radius: {max(3, t["btn_radius"] - 3)}px;
    padding: 5px 8px;
    font-size: 10px;
    font-weight: 800;
    color: {t["text_dim"]};
    background: transparent;
}}
QPushButton#ThemeCobaltBtn:checked {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0F5FAF, stop:1 #19A3FF);
    color: #FFFFFF;
}}
QPushButton#ThemeCrimsonBtn:checked {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #B31828, stop:1 #E63946);
    color: #FFFFFF;
}}
QPushButton#PrimaryBtn {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t["accent_dark"]}, stop:1 {t["accent_main"]});
    border: 1px solid {t["accent_bright"]};
    border-radius: {t["btn_radius"]}px;
    padding: 10px 22px;
    font-size: 13px;
    font-weight: 700;
    color: #FFFFFF;
}}
QPushButton#PrimaryBtn:hover {{
    background: {t["accent_main"]};
}}
QPushButton#PrimaryBtn:disabled {{
    background: {t["track_bg"]};
    border: 1px solid {t["card_border"]};
    color: {t["text_dim"]};
}}
QPushButton#SecondaryBtn {{
    background-color: transparent;
    border: 1px solid {t["card_border"]};
    border-radius: {t["btn_radius"]}px;
    padding: 10px 18px;
    font-size: 12px;
    font-weight: 600;
    color: {t["text_main"]};
}}
QPushButton#SecondaryBtn:hover {{
    border: 1px solid {t["accent_main"]};
    background-color: {t["accent_soft"]};
}}
QPushButton#DangerBtn {{
    background-color: rgba(230, 57, 70, 0.14);
    border: 1px solid rgba(255, 107, 107, 0.55);
    border-radius: {t["btn_radius"]}px;
    padding: 10px 18px;
    font-size: 12px;
    font-weight: 700;
    color: #FF8E95;
}}
QPushButton#DangerBtn:hover {{
    background-color: rgba(230, 57, 70, 0.30);
    color: #FFFFFF;
}}
QCheckBox {{
    spacing: 9px;
    font-size: 12.5px;
    color: {t["text_main"]};
    background: transparent;
}}
QCheckBox::indicator {{
    width: 17px;
    height: 17px;
    border-radius: 4px;
    border: 1px solid {t["card_border"]};
    background-color: {t["input_bg"]};
}}
QCheckBox::indicator:checked {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t["accent_dark"]}, stop:1 {t["accent_main"]});
    border: 1px solid {t["accent_bright"]};
}}
QProgressBar {{
    background-color: {t["track_bg"]};
    border: 1px solid {t["card_border"]};
    border-radius: 6px;
    height: 12px;
    text-align: center;
    font-size: 10px;
    color: transparent;
}}
QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t["accent_dark"]}, stop:1 {t["accent_bright"]});
    border-radius: 5px;
}}
QPlainTextEdit {{
    background-color: {t["input_bg"]};
    border: 1px solid {t["card_border"]};
    border-radius: 8px;
    padding: 6px;
    font-family: "JetBrains Mono", "DejaVu Sans Mono", monospace;
    font-size: 11px;
    color: {t["text_dim"]};
}}
QLineEdit {{
    background-color: {t["input_bg"]};
    border: 1px solid {t["card_border"]};
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 13px;
    color: {t["text_main"]};
}}
QLineEdit:focus {{
    border: 1px solid {t["accent_bright"]};
}}
"""


def make_larodium_icon(theme_key: str) -> QIcon:
    t = THEMES[theme_key]
    pix = QPixmap(64, 64)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    grad = QLinearGradient(0, 0, 64, 64)
    grad.setColorAt(0.0, QColor(t["accent_dark"]))
    grad.setColorAt(1.0, QColor(t["accent_main"]))
    p.setBrush(QBrush(grad))
    p.setPen(Qt.PenStyle.NoPen)
    r = 14 if theme_key == "cobalt" else 6
    p.drawRoundedRect(4, 4, 56, 56, r, r)

    poly = QPolygonF()
    for i in range(6):
        ang = math.radians(60 * i - 30)
        poly.append(QPointF(32 + 21 * math.cos(ang), 32 + 21 * math.sin(ang)))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(255, 255, 255, 70), 2.0))
    p.drawPolygon(poly)

    p.setPen(QPen(QColor("#FFFFFF"), 4.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawLine(QPointF(25, 20), QPointF(25, 42))
    p.drawLine(QPointF(25, 42), QPointF(41, 42))

    p.setBrush(QColor(t["accent_bright"]))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(QPointF(41, 23), 4.0, 4.0)
    p.end()
    return QIcon(pix)


class LogoBadge(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._theme = "cobalt"
        self.setFixedSize(44, 44)

    def set_theme(self, theme_key: str):
        self._theme = theme_key
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.drawPixmap(0, 0, make_larodium_icon(self._theme).pixmap(self.width(), self.height()))


def detect_distro() -> str:
    os_release = Path("/etc/os-release")
    if os_release.exists():
        for line in os_release.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"')
    return "Linux"


def detect_pkg_mgr() -> str:
    for mgr in ("pacman", "dnf", "apt-get", "zypper"):
        if shutil.which(mgr):
            return mgr
    return "none"


def detect_gpus_summary() -> list[str]:
    drm = Path("/sys/class/drm")
    found: list[str] = []
    if not drm.exists():
        return found
    for entry in sorted(drm.iterdir(), key=lambda p: p.name):
        if not CARD_RE.match(entry.name):
            continue
        dev = entry / "device"
        if not dev.exists():
            continue
        try:
            vendor = (dev / "vendor").read_text(encoding="utf-8").strip().lower()
        except Exception:
            continue
        if vendor not in ("0x8086", "0x1002"):  # doar Intel și AMD
            continue
        vname = {"0x8086": "Intel", "0x1002": "AMD"}[vendor]
        drv = "unknown"
        if (dev / "driver").exists() or (dev / "driver").is_symlink():
            drv = os.path.basename(os.path.realpath(dev / "driver"))
        found.append(f"{vname} ({entry.name} • {drv})")
    return found


def stop_running_instances() -> int:
    """Închide toate copiile Larodium ale utilizatorului (inclusiv cele vechi rămase în tray)."""
    stopped = 0
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            if proc.stat().st_uid != os.getuid():
                continue
            argv = (proc / "cmdline").read_bytes().split(b"\0")
            if (
                len(argv) > 1
                and b"python" in os.path.basename(argv[0])
                and os.path.basename(argv[1]) == b"larodium.py"
            ):
                os.kill(int(proc.name), signal.SIGTERM)
                stopped += 1
        except OSError:
            continue
    return stopped


class PasswordDialog(QDialog):
    """Dialog mascat de rezervă folosit doar dacă pkexec / Polkit nu este disponibil."""

    def __init__(self, theme_key: str, error_msg: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Autentificare administrator — Larodium")
        self.setModal(True)
        self.setFixedWidth(430)
        self.setStyleSheet(build_qss(theme_key))

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(12)

        t = QLabel("Introdu parola de administrator (sudo)")
        t.setStyleSheet("font-size: 15px; font-weight: 700;")
        lay.addWidget(t)

        desc = QLabel(
            "Agentul grafic Polkit (pkexec) nu a răspuns, așa că poți introduce parola direct aici. "
            "Parola este trimisă prin stdin către sudo doar în memorie și nu este salvată pe disc."
        )
        desc.setObjectName("SubLbl")
        desc.setWordWrap(True)
        lay.addWidget(desc)

        if error_msg:
            err = QLabel(error_msg)
            err.setStyleSheet("color: #FF7B82; font-size: 12px; font-weight: 600;")
            err.setWordWrap(True)
            lay.addWidget(err)

        self.pwd_edit = QLineEdit()
        self.pwd_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.pwd_edit.setPlaceholderText("Parola contului tău...")
        lay.addWidget(self.pwd_edit)

        self.show_cb = QCheckBox("Arată parola")
        self.show_cb.toggled.connect(
            lambda checked: self.pwd_edit.setEchoMode(
                QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
            )
        )
        lay.addWidget(self.show_cb)

        btns = QHBoxLayout()
        btns.addStretch()
        cancel_btn = QPushButton("Anulează")
        cancel_btn.setObjectName("SecondaryBtn")
        cancel_btn.clicked.connect(self.reject)
        ok_btn = QPushButton("Continuă")
        ok_btn.setObjectName("PrimaryBtn")
        ok_btn.setDefault(True)
        ok_btn.clicked.connect(self.accept)
        btns.addWidget(cancel_btn)
        btns.addWidget(ok_btn)
        lay.addLayout(btns)

    def password(self) -> str:
        return self.pwd_edit.text()


def needs_sudo_fallback(rc: int, output: str) -> bool:
    if not shutil.which("pkexec"):
        return True
    if rc == 127:
        low = output.lower()
        markers = (
            "no authentication agent",
            "error executing command as another user",
            "no session for cookie",
            "polkit",
            "authentication agent",
        )
        return any(m in low for m in markers)
    return False


class PrivilegedWorker(QThread):
    log_line = pyqtSignal(str)
    progress = pyqtSignal(int, str)
    # status: "ok", "cancelled", "need_sudo_pwd", "wrong_pwd", "error"
    done = pyqtSignal(str, str)

    def __init__(
        self,
        cmd_args: list[str],
        use_sudo: bool = False,
        password: Optional[str] = None,
        mode: str = "install",
        parent=None,
    ):
        super().__init__(parent)
        self.cmd_args = cmd_args
        self.use_sudo = use_sudo
        self.password = password
        self.mode = mode

    def run(self):
        if not self.use_sudo and not shutil.which("pkexec"):
            self.done.emit("need_sudo_pwd", "")
            return

        if self.use_sudo:
            full_cmd = ["sudo", "-S", "-k", "-p", "", *self.cmd_args]
        else:
            full_cmd = ["pkexec", *self.cmd_args]

        proc = None
        collected: list[str] = []
        try:
            proc = subprocess.Popen(
                full_cmd,
                stdin=subprocess.PIPE if self.use_sudo else subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            if self.use_sudo and proc.stdin is not None:
                pwd = self.password or ""
                self.password = None
                try:
                    proc.stdin.write(pwd + "\n")
                    proc.stdin.flush()
                except Exception:
                    pass
                finally:
                    del pwd
                    try:
                        proc.stdin.close()
                    except Exception:
                        pass

            assert proc.stdout is not None
            for raw in proc.stdout:
                line = raw.rstrip("\r\n")
                if not line:
                    continue
                collected.append(line)
                if line == "STEP:deps":
                    self.progress.emit(30, "Se instalează dependențele de sistem...")
                elif line == "STEP:helper":
                    self.progress.emit(46, "Se instalează helper-ul sysfs...")
                elif line == "STEP:sudoers":
                    self.progress.emit(60, "Se configurează regula sudoers...")
                elif line == "STEP:remove_root":
                    self.progress.emit(50, "Se elimină helper-ul root și regula sudoers...")
                elif line.startswith("LOG:"):
                    self.log_line.emit(line[4:].strip())
                elif line == "DONE":
                    continue
                else:
                    self.log_line.emit(line)

            rc = proc.wait()
        except FileNotFoundError as exc:
            self.done.emit("error", str(exc))
            return
        except Exception as exc:
            self.done.emit("error", str(exc))
            return
        finally:
            self.password = None

        joined = "\n".join(collected)
        if rc == 0:
            self.done.emit("ok", "")
            return

        if not self.use_sudo:
            if rc == 126:
                self.done.emit("cancelled", "Autentificarea a fost anulată.")
                return
            if needs_sudo_fallback(rc, joined):
                self.done.emit("need_sudo_pwd", "")
                return
        else:
            low = joined.lower()
            if any(k in low for k in ("sorry, try again", "incorrect password", "authentication failure", "parolă incorectă")):
                self.done.emit("wrong_pwd", "Parolă incorectă. Încearcă din nou.")
                return

        self.done.emit("error", joined.strip() or f"Comanda a eșuat cu codul {rc}.")


class InstallerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} Setup — v{APP_VERSION}")
        self.resize(670, 585)
        self.setMinimumSize(620, 530)

        self._theme = "cobalt"
        self._worker: Optional[PrivilegedWorker] = None
        self._busy = False
        self._pending_mode = "install"
        self._pending_delete_cfg = False
        self._pkg_mgr = detect_pkg_mgr()
        self._distro = detect_distro()
        self._gpus = detect_gpus_summary()
        self._has_lspci = shutil.which("lspci") is not None
        self._has_pkexec = shutil.which("pkexec") is not None
        self._has_ppd = shutil.which("powerprofilesctl") is not None

        self._build_ui()
        # Reinstalarea nu trebuie să dezactiveze pornirea automată deja activată
        self.cb_autostart.setChecked(TARGET_AUTOSTART.exists())
        self._apply_theme("cobalt")
        self._refresh_state()

    def _source_files_present(self) -> bool:
        required = ("larodium.py", "larodium-helper", "larodium_root_action.sh", "larodium-icon.png")
        return all((SCRIPT_DIR / name).exists() for name in required)

    def _is_installed(self) -> bool:
        return TARGET_APP.exists() or HELPER_PATH.exists() or SUDOERS_PATH.exists()

    def _build_ui(self):
        root = QFrame()
        root.setObjectName("RootBg")
        self.setCentralWidget(root)

        outer = QVBoxLayout(root)
        outer.setContentsMargins(24, 20, 24, 18)
        outer.setSpacing(14)

        # ---- Header ----
        hdr = QHBoxLayout()
        hdr.setSpacing(12)
        self.logo = LogoBadge()
        hdr.addWidget(self.logo)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        t_lbl = QLabel(f"{APP_NAME} Setup")
        t_lbl.setObjectName("TitleLbl")
        s_lbl = QLabel(f"Asistent grafic de instalare & dezinstalare • v{APP_VERSION}")
        s_lbl.setObjectName("SubLbl")
        title_col.addWidget(t_lbl)
        title_col.addWidget(s_lbl)
        hdr.addLayout(title_col, 1)

        theme_box = QFrame()
        theme_box.setObjectName("ThemeBox")
        tb = QHBoxLayout(theme_box)
        tb.setContentsMargins(3, 3, 3, 3)
        tb.setSpacing(3)
        self.theme_group = QButtonGroup(self)
        self.theme_group.setExclusive(True)
        self.btn_cobalt = QPushButton("COBALT")
        self.btn_cobalt.setObjectName("ThemeCobaltBtn")
        self.btn_cobalt.setCheckable(True)
        self.btn_cobalt.clicked.connect(lambda: self._apply_theme("cobalt"))
        self.btn_crimson = QPushButton("CRIMSON")
        self.btn_crimson.setObjectName("ThemeCrimsonBtn")
        self.btn_crimson.setCheckable(True)
        self.btn_crimson.clicked.connect(lambda: self._apply_theme("crimson"))
        self.theme_group.addButton(self.btn_cobalt)
        self.theme_group.addButton(self.btn_crimson)
        tb.addWidget(self.btn_cobalt)
        tb.addWidget(self.btn_crimson)
        hdr.addWidget(theme_box)
        outer.addLayout(hdr)

        # ---- Card sistem detectat ----
        sys_card = QFrame()
        sys_card.setObjectName("Card")
        sl = QVBoxLayout(sys_card)
        sl.setContentsMargins(18, 14, 18, 14)
        sl.setSpacing(7)

        sec1 = QLabel("VERIFICARE SISTEM")
        sec1.setObjectName("SectionLbl")
        sl.addWidget(sec1)

        self.lbl_os = QLabel()
        self.lbl_gpu = QLabel()
        self.lbl_deps = QLabel()
        self.lbl_state = QLabel()
        for l in (self.lbl_os, self.lbl_gpu, self.lbl_deps, self.lbl_state):
            l.setWordWrap(True)
            l.setStyleSheet("font-size: 12.5px;")
            sl.addWidget(l)
        outer.addWidget(sys_card)

        # ---- Card opțiuni ----
        opt_card = QFrame()
        opt_card.setObjectName("Card")
        ol = QVBoxLayout(opt_card)
        ol.setContentsMargins(18, 14, 18, 14)
        ol.setSpacing(9)

        sec2 = QLabel("OPȚIUNI DE INSTALARE")
        sec2.setObjectName("SectionLbl")
        ol.addWidget(sec2)

        self.cb_deps = QCheckBox("Instalează automat dependențele lipsă (pciutils / lspci)")
        self.cb_deps.setChecked(not self._has_lspci and self._pkg_mgr != "none")
        self.cb_deps.setEnabled(self._pkg_mgr != "none")

        self.cb_shortcut = QCheckBox("Creează scurtătură în meniul de aplicații (Larodium)")
        self.cb_shortcut.setChecked(True)

        self.cb_autostart = QCheckBox("Pornește automat la login (minimizat în system tray)")
        self.cb_autostart.setChecked(False)

        self.cb_launch = QCheckBox("Deschide Larodium automat după finalizarea instalării")
        self.cb_launch.setChecked(True)

        for cb in (self.cb_deps, self.cb_shortcut, self.cb_autostart, self.cb_launch):
            ol.addWidget(cb)

        pwd_note = QLabel(
            "🔐 Drepturi administrator: când apeși Instalează, sistemul îți va cere parola o singură dată "
            "(prin dialogul grafic Polkit) pentru a instala helper-ul sysfs și regula sudoers."
        )
        pwd_note.setObjectName("SubLbl")
        pwd_note.setWordWrap(True)
        ol.addWidget(pwd_note)
        outer.addWidget(opt_card)

        # ---- Card progres & jurnal ----
        prog_card = QFrame()
        prog_card.setObjectName("Card")
        pl = QVBoxLayout(prog_card)
        pl.setContentsMargins(18, 12, 18, 12)
        pl.setSpacing(8)

        self.status_lbl = QLabel("Gata de instalare.")
        self.status_lbl.setStyleSheet("font-size: 12.5px; font-weight: 700;")
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setFixedHeight(96)
        self.log_box.setPlaceholderText("Jurnalul instalării va apărea aici...")
        pl.addWidget(self.status_lbl)
        pl.addWidget(self.progress)
        pl.addWidget(self.log_box)
        outer.addWidget(prog_card, 1)

        # ---- Butoane acțiune ----
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.btn_uninstall = QPushButton("Dezinstalează")
        self.btn_uninstall.setObjectName("DangerBtn")
        self.btn_uninstall.clicked.connect(self._start_uninstall)
        btn_row.addWidget(self.btn_uninstall)

        btn_row.addStretch()

        self.btn_open_app = QPushButton("Deschide Larodium")
        self.btn_open_app.setObjectName("SecondaryBtn")
        self.btn_open_app.clicked.connect(self._launch_larodium)
        self.btn_open_app.hide()
        btn_row.addWidget(self.btn_open_app)

        self.btn_close = QPushButton("Închide")
        self.btn_close.setObjectName("SecondaryBtn")
        self.btn_close.clicked.connect(self.close)
        btn_row.addWidget(self.btn_close)

        self.btn_install = QPushButton("Instalează Larodium")
        self.btn_install.setObjectName("PrimaryBtn")
        self.btn_install.clicked.connect(self._start_install)
        btn_row.addWidget(self.btn_install)

        outer.addLayout(btn_row)

    def _apply_theme(self, theme_key: str):
        self._theme = theme_key
        self.btn_cobalt.blockSignals(True)
        self.btn_crimson.blockSignals(True)
        self.btn_cobalt.setChecked(theme_key == "cobalt")
        self.btn_crimson.setChecked(theme_key == "crimson")
        self.btn_cobalt.blockSignals(False)
        self.btn_crimson.blockSignals(False)
        self.setStyleSheet(build_qss(theme_key))
        self.logo.set_theme(theme_key)
        logo = SCRIPT_DIR / "larodium-icon.png"
        self.setWindowIcon(QIcon(str(logo)) if logo.is_file() else make_larodium_icon(theme_key))

    def _refresh_state(self):
        self.lbl_os.setText(f"• Sistem: <b>{self._distro}</b>  |  Manager pachete: <b>{self._pkg_mgr}</b>")
        gpu_txt = ", ".join(self._gpus) if self._gpus else "Niciun GPU Intel/AMD detectat în sysfs"
        self.lbl_gpu.setText(f"• Plăci video: <b>{gpu_txt}</b>")

        lspci_s = "✓ pciutils" if self._has_lspci else "○ pciutils lipsă (recomandat)"
        pk_s = "✓ Polkit (pkexec)" if self._has_pkexec else "○ fără pkexec (voi folosi dialog sudo)"
        ppd_s = "✓ powerprofilesctl" if self._has_ppd else "○ powerprofilesctl opțional"
        self.lbl_deps.setText(f"• Componente: <b>PyQt6 ✓</b>  •  {lspci_s}  •  {pk_s}  •  {ppd_s}")

        installed = self._is_installed()
        src_ok = self._source_files_present()

        self.btn_uninstall.setVisible(installed)
        self.btn_open_app.setVisible(TARGET_APP.exists())
        if installed:
            self.lbl_state.setText("• Stare Larodium: <span style='color:#47E6FF'><b>Instalat</b></span> — poți reinstala/actualiza sau dezinstala.")
            self.btn_install.setText("Reinstalează / Actualizează")
        else:
            self.lbl_state.setText("• Stare Larodium: <span style='color:#94A3B8'>Neinstalat</span>")
            self.btn_install.setText("Instalează Larodium")

        if not src_ok:
            self.btn_install.setEnabled(False)
            self.status_lbl.setText("⚠ Lipsesc fișiere sursă din folderul kit-ului (poți doar dezinstala).")
        else:
            self.btn_install.setEnabled(not self._busy)

    def _log(self, msg: str):
        self.log_box.appendPlainText(msg)

    def _set_busy(self, busy: bool):
        self._busy = busy
        self.btn_install.setEnabled((not busy) and self._source_files_present())
        self.btn_uninstall.setEnabled(not busy)
        self.btn_open_app.setEnabled(not busy)
        self.cb_deps.setEnabled((not busy) and self._pkg_mgr != "none")
        self.cb_shortcut.setEnabled(not busy)
        self.cb_autostart.setEnabled(not busy)
        self.cb_launch.setEnabled(not busy)

    def _start_install(self):
        if self._busy or not self._source_files_present():
            return
        self._pending_mode = "install"
        self.log_box.clear()
        self.progress.setValue(10)
        self.status_lbl.setText("Se pregătește instalarea...")
        self._log(f"Pornire instalare Larodium v{APP_VERSION} pentru utilizatorul {getpass.getuser()}...")
        self._set_busy(True)

        root_script = SCRIPT_DIR / "larodium_root_action.sh"
        helper_src = SCRIPT_DIR / "larodium-helper"
        do_deps = "1" if self.cb_deps.isChecked() else "0"
        cmd_args = ["bash", str(root_script), "install", getpass.getuser(), str(helper_src), do_deps, self._pkg_mgr]
        self._run_privileged(cmd_args, use_sudo=False, password=None)

    def _start_uninstall(self):
        if self._busy:
            return
        box = QMessageBox(self)
        box.setWindowTitle("Confirmă dezinstalarea")
        box.setIcon(QMessageBox.Icon.Question)
        box.setText("Vrei să dezinstalezi complet Larodium de pe acest sistem?")
        cb_cfg = QCheckBox("Șterge și preferințele salvate (~/.config/larodium)")
        cb_cfg.setChecked(True)
        box.setCheckBox(cb_cfg)
        btn_yes = box.addButton("Dezinstalează", QMessageBox.ButtonRole.DestructiveRole)
        box.addButton("Anulează", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is not btn_yes:
            return

        self._pending_mode = "uninstall"
        self._pending_delete_cfg = cb_cfg.isChecked()
        self.log_box.clear()
        self.progress.setValue(15)
        self.status_lbl.setText("Se dezinstalează Larodium...")
        self._log("Se solicită permisiuni de administrator pentru ștergerea helper-ului...")
        self._set_busy(True)

        root_script = self._find_root_action_script()
        if not root_script:
            self._set_busy(False)
            self.status_lbl.setText("⚠ Nu am găsit scriptul larodium_root_action.sh.")
            return
        self._run_privileged(["bash", str(root_script), "uninstall"], use_sudo=False, password=None)

    def _find_root_action_script(self) -> Optional[Path]:
        for p in (SCRIPT_DIR / "larodium_root_action.sh", SETUP_STORE_DIR / "larodium_root_action.sh"):
            if p.exists():
                return p
        return None

    def _run_privileged(self, cmd_args: list[str], use_sudo: bool, password: Optional[str]):
        self._last_cmd_args = cmd_args
        self.status_lbl.setText(
            "Aștept parola de administrator..." if not use_sudo else "Se execută cu sudo..."
        )
        self._worker = PrivilegedWorker(
            cmd_args=cmd_args,
            use_sudo=use_sudo,
            password=password,
            mode=self._pending_mode,
            parent=self,
        )
        self._worker.log_line.connect(self._log)
        self._worker.progress.connect(self._on_progress)
        self._worker.done.connect(self._on_privileged_done)
        self._worker.start()

    def _on_progress(self, val: int, text: str):
        self.progress.setValue(val)
        self.status_lbl.setText(text)

    def _on_privileged_done(self, status: str, message: str):
        if status in ("need_sudo_pwd", "wrong_pwd"):
            dlg = PasswordDialog(self._theme, error_msg=message if status == "wrong_pwd" else "", parent=self)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                pwd = dlg.password()
                self._run_privileged(self._last_cmd_args, use_sudo=True, password=pwd)
                del pwd
                return
            status = "cancelled"
            message = "Autentificarea a fost anulată."

        if status == "cancelled":
            self._set_busy(False)
            self.progress.setValue(0)
            self.status_lbl.setText("Operație anulată — nu s-au făcut modificări parțiale.")
            self._log(message)
            return

        if status != "ok":
            self._set_busy(False)
            self.progress.setValue(0)
            self.status_lbl.setText("⚠ A apărut o eroare la pasul cu drepturi de administrator.")
            self._log(f"EROARE: {message}")
            return

        if self._pending_mode == "install":
            self._finish_user_install()
        else:
            self._finish_user_uninstall()

    def _finish_user_install(self):
        try:
            self.progress.setValue(72)
            self.status_lbl.setText("Se copiază aplicația și iconița...")
            LOCAL_BIN.mkdir(parents=True, exist_ok=True)
            ICON_DIR.mkdir(parents=True, exist_ok=True)
            SETUP_STORE_DIR.mkdir(parents=True, exist_ok=True)

            stopped = stop_running_instances()
            if stopped:
                self._log(f"Închise {stopped} copii Larodium care rulau.")
            shutil.copy2(SCRIPT_DIR / "larodium.py", TARGET_APP)
            os.chmod(TARGET_APP, 0o755)
            self._log(f"Copiat {TARGET_APP}")

            shutil.copy2(SCRIPT_DIR / "larodium-icon.png", TARGET_ICON)
            os.chmod(TARGET_ICON, 0o644)
            self._log(f"Copiat {TARGET_ICON}")

            # Păstrăm o copie a asistentului pentru reparare / dezinstalare ulterioară
            for fname, mode in (
                ("larodium.py", 0o755),
                ("larodium_installer.py", 0o755),
                ("larodium_root_action.sh", 0o755),
                ("larodium-helper", 0o755),
                ("larodium-icon.png", 0o644),
                ("install-gui.sh", 0o755),
                ("Larodium-Installer.desktop", 0o755),
            ):
                src = SCRIPT_DIR / fname
                if src.exists() and src.resolve() != (SETUP_STORE_DIR / fname).resolve():
                    dst = SETUP_STORE_DIR / fname
                    shutil.copy2(src, dst)
                    os.chmod(dst, mode)

            self.progress.setValue(86)
            if self.cb_shortcut.isChecked():
                DESKTOP_DIR.mkdir(parents=True, exist_ok=True)
                desktop_txt = (
                    "[Desktop Entry]\n"
                    "Type=Application\n"
                    f"Name={APP_NAME}\n"
                    "Comment=Utilitar independent de telemetrie și profiluri GPU pentru Linux\n"
                    f'Exec=python3 "{TARGET_APP}"\n'
                    f"Icon={TARGET_ICON}\n"
                    "Terminal=false\n"
                    "Categories=System;Settings;Utility;\n"
                    "Keywords=gpu;telemetry;profile;larodium;\n"
                )
                TARGET_DESKTOP.write_text(desktop_txt, encoding="utf-8")
                OLD_SVG_ICON.unlink(missing_ok=True)
                self._log(f"Creat {TARGET_DESKTOP}")

            # Sync autostart & config.json
            cfg: dict = {}
            if CONFIG_FILE.exists():
                try:
                    loaded = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
                    if isinstance(loaded, dict):
                        cfg = loaded
                except Exception:
                    pass
            if self.cb_autostart.isChecked():
                AUTOSTART_DIR.mkdir(parents=True, exist_ok=True)
                auto_txt = (
                    "[Desktop Entry]\n"
                    "Type=Application\n"
                    f"Name={APP_NAME}\n"
                    f'Exec=python3 "{TARGET_APP}" --minimized\n'
                    f"Icon={TARGET_ICON}\n"
                    "Terminal=false\n"
                    "Categories=System;Utility;\n"
                    "X-GNOME-Autostart-enabled=true\n"
                )
                TARGET_AUTOSTART.write_text(auto_txt, encoding="utf-8")
                cfg["autostart"] = True
                cfg["start_minimized"] = True
                self._log(f"Activat autostart: {TARGET_AUTOSTART}")
            else:
                if TARGET_AUTOSTART.exists():
                    TARGET_AUTOSTART.unlink()
                if "autostart" in cfg:
                    cfg["autostart"] = False

            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

            self._refresh_desktop_cache()

            self.progress.setValue(100)
            self.status_lbl.setText("✓ Larodium a fost instalat cu succes!")
            self._log("Instalare completă!")
            self._set_busy(False)
            self._refresh_state()

            if self.cb_launch.isChecked():
                self._launch_larodium()
        except Exception as exc:
            self._set_busy(False)
            self.status_lbl.setText("⚠ Eroare la copierea fișierelor utilizator.")
            self._log(f"EROARE: {exc}")

    def _finish_user_uninstall(self):
        try:
            self.progress.setValue(78)
            stop_running_instances()
            for p in (TARGET_APP, TARGET_DESKTOP, TARGET_ICON, OLD_SVG_ICON, TARGET_AUTOSTART):
                if p.exists():
                    p.unlink()
                    self._log(f"Șters {p}")
            for pyc in glob.glob(str(LOCAL_BIN / "__pycache__" / "larodium.*")):
                try:
                    os.unlink(pyc)
                except Exception:
                    pass
            if self._pending_delete_cfg and CONFIG_DIR.exists():
                shutil.rmtree(CONFIG_DIR, ignore_errors=True)
                self._log(f"Șters {CONFIG_DIR}")
            if SETUP_STORE_DIR.exists():
                shutil.rmtree(SETUP_STORE_DIR, ignore_errors=True)
                self._log(f"Șters {SETUP_STORE_DIR}")

            self._refresh_desktop_cache()
            self.progress.setValue(100)
            self.status_lbl.setText("✓ Larodium a fost dezinstalat complet.")
            self._log("Repornește sistemul dacă vrei să revii instant la limitele implicite ale driverului.")
            self._set_busy(False)
            self._refresh_state()
        except Exception as exc:
            self._set_busy(False)
            self.status_lbl.setText("⚠ Eroare la curățarea fișierelor utilizator.")
            self._log(f"EROARE: {exc}")

    def _refresh_desktop_cache(self):
        if shutil.which("update-desktop-database"):
            subprocess.run(
                ["update-desktop-database", str(DESKTOP_DIR)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        if shutil.which("kbuildsycoca6"):
            subprocess.run(
                ["kbuildsycoca6"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

    def _launch_larodium(self):
        if not TARGET_APP.exists():
            return
        try:
            subprocess.Popen(
                [sys.executable, str(TARGET_APP)],
                start_new_session=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._log("Larodium a fost pornit.")
        except Exception as exc:
            self._log(f"Nu am putut porni Larodium: {exc}")


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = InstallerWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
