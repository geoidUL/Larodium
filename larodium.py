#!/usr/bin/env python3
"""Larodium — utilitar independent de telemetrie și profiluri GPU pentru Linux.

Proiect open-source (licență MIT), neafiliat cu niciun producător hardware.
"""

from __future__ import annotations

import fcntl
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import (
    QEasingCurve,
    QPointF,
    QRectF,
    QStandardPaths,
    Qt,
    QTimer,
    QVariantAnimation,
)
from PyQt6.QtGui import (
    QAction,
    QBrush,
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QPushButton,
    QSlider,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

APP_NAME = "Larodium"
APP_VERSION = "1.3.0"
HELPER_PATH = "/usr/local/bin/larodium-helper"
SCRIPT_PATH = str(Path(__file__).resolve())
ICON_PATH = Path.home() / ".local" / "share" / "icons" / "hicolor" / "128x128" / "apps" / "larodium.png"
CONFIG_DIR = Path.home() / ".config" / "larodium"
CONFIG_FILE = CONFIG_DIR / "config.json"
AUTOSTART_DIR = Path.home() / ".config" / "autostart"
AUTOSTART_FILE = AUTOSTART_DIR / "larodium.desktop"
INSTALLER_HOME_DIR = Path.home() / ".local" / "share" / "larodium"
INSTALLER_SCRIPT = INSTALLER_HOME_DIR / "larodium_installer.py"

LANGUAGES = {"en": "English", "ro": "Română", "fr": "Français", "pl": "Polski", "de": "Deutsch", "ru": "Русский"}
# ro|en|fr|pl|de|ru
TRANSLATIONS = r"""Consum redus & liniște|Low power, quiet|Économe et silencieux|Oszczędny i cichy|Sparsam und leise|Экономно и тихо
Echilibru zilnic automat|Automatic daily balance|Équilibre automatique|Automatyczna równowaga|Automatische Balance|Автоматический баланс
Prioritate FPS & răspuns rapid|FPS and fast response first|Priorité aux FPS|Priorytet FPS|FPS haben Vorrang|Приоритет FPS
Plafon maxim / overdrive|Maximum limit / overdrive|Limite maximale / overdrive|Maksymalny limit / overdrive|Maximales Limit / Overdrive|Максимум / разгон
Consum redus|Low power|Économie|Oszczędny|Sparsam|Экономия
Uz zilnic|Daily use|Usage courant|Na co dzień|Alltag|На каждый день
FPS mai mare|More FPS|Plus de FPS|Więcej FPS|Mehr FPS|Больше FPS
Putere maximă|Max power|Puissance max|Pełna moc|Volle Leistung|Максимум
Temă albastră rece (Cobalt)|Cool blue theme (Cobalt)|Thème bleu (Cobalt)|Niebieski motyw (Cobalt)|Blaues Design (Cobalt)|Синяя тема (Cobalt)
Temă roșie contrastantă (Crimson)|Red theme (Crimson)|Thème rouge (Crimson)|Czerwony motyw (Crimson)|Rotes Design (Crimson)|Красная тема (Crimson)
Setări|Settings|Réglages|Ustawienia|Optionen|Настройки
Utilitar Linux independent|Independent Linux utility|Utilitaire Linux indépendant|Niezależne narzędzie Linux|Unabhängiges Linux-Tool|Независимая утилита Linux
Telemetrie & Profiluri|Telemetry and Profiles|Télémétrie et profils|Telemetria i profile|Telemetrie und Profile|Телеметрия и профили
Gata.|Ready.|Prêt.|Gotowe.|Bereit.|Готово.
Niciun GPU Intel/AMD detectat|No Intel/AMD GPU detected|Aucun GPU Intel/AMD détecté|Nie wykryto GPU Intel/AMD|Keine Intel/AMD-GPU gefunden|GPU Intel/AMD не найден
Niciun GPU detectat|No GPU detected|Aucun GPU détecté|Nie wykryto GPU|Keine GPU gefunden|GPU не найден
Profil curent: |Current profile: |Profil actuel : |Bieżący profil: |Aktuelles Profil: |Текущий профиль: 
Profil: |Profile: |Profil : |Profil: |Profil: |Профиль: 
Se citesc senzorii...|Reading sensors...|Lecture des capteurs...|Odczyt czujników...|Sensoren werden gelesen...|Чтение датчиков...
Frecvență GPU|GPU clock|Fréquence GPU|Takt GPU|GPU-Takt|Частота GPU
Utilizare GPU|GPU usage|Utilisation GPU|Użycie GPU|GPU-Last|Загрузка GPU
Temperatură|Temperature|Température|Temperatura|Temperatur|Температура
Consum live (hwmon)|Live power (hwmon)|Conso en direct (hwmon)|Pobór na żywo (hwmon)|Live-Verbrauch (hwmon)|Потребление (hwmon)
Consum|Power draw|Consommation|Pobór mocy|Verbrauch|Потребление
PROFILURI RAPIDE|QUICK PROFILES|PROFILS RAPIDES|SZYBKIE PROFILE|SCHNELLPROFILE|БЫСТРЫЕ ПРОФИЛИ
Reglaje Manuale|Manual tuning|Réglages manuels|Ustawienia ręczne|Manuelle Regler|Ручная настройка
Frecvență minimă (MHz)|Minimum clock (MHz)|Fréquence minimale (MHz)|Takt minimalny (MHz)|Mindesttakt (MHz)|Мин. частота (МГц)
Frecvență maximă (MHz)|Maximum clock (MHz)|Fréquence maximale (MHz)|Takt maksymalny (MHz)|Höchsttakt (MHz)|Макс. частота (МГц)
Mod DPM|DPM mode|Mode DPM|Tryb DPM|DPM-Modus|Режим DPM
Limită de putere / Power Limit (W)|Power limit (W)|Limite de puissance (W)|Limit mocy (W)|Leistungslimit (W)|Лимит мощности (Вт)
Aplică acum pe placa video|Apply to GPU now|Appliquer au GPU|Zastosuj na GPU|Jetzt auf GPU anwenden|Применить к GPU
Pornire, fundal și aplicare automată|Startup, background and auto-apply|Démarrage, arrière-plan, application auto|Start, tło i automatyczne stosowanie|Start, Hintergrund und Auto-Anwenden|Запуск, фон и автоприменение
Pornește odată cu sistemul (în fundal)|Start with the system (in background)|Lancer au démarrage (en arrière-plan)|Uruchamiaj z systemem (w tle)|Mit dem System starten (im Hintergrund)|Запускать с системой (в фоне)
Pornește minimizat (direct în system tray)|Start minimized (to system tray)|Démarrer réduit (dans la zone de notification)|Uruchamiaj zminimalizowany (w zasobniku)|Minimiert starten (im Tray)|Запускать свёрнутым (в трее)
Când închid fereastra, lasă Larodium activ în tray|Keep Larodium in tray when window closes|Garder Larodium actif à la fermeture|Po zamknięciu okna zostaw w zasobniku|Beim Schließen im Tray weiterlaufen|При закрытии окна оставаться в трее
Aplică automat setările pe GPU când mișc sliderele|Apply automatically when moving sliders|Appliquer en déplaçant les curseurs|Stosuj przy przesuwaniu suwaków|Beim Verschieben der Regler anwenden|Применять при движении ползунков
Restaurează automat ultimul profil la pornirea aplicației|Restore last profile on start|Restaurer le dernier profil au lancement|Przywracaj ostatni profil po starcie|Letztes Profil beim Start laden|Восстанавливать профиль при запуске
Sincronizează profilul și cu powerprofilesctl (CPU/TDP)|Also sync with powerprofilesctl (CPU/TDP)|Synchroniser avec powerprofilesctl (CPU/TDP)|Synchronizuj z powerprofilesctl (CPU/TDP)|Mit powerprofilesctl abgleichen (CPU/TDP)|Синхронизировать с powerprofilesctl (CPU/TDP)
Notă: Larodium este un utilitar open-source independent (licență MIT),\ncare folosește exclusiv interfețele publice sysfs/hwmon ale kernelului Linux.|Larodium is an independent open-source tool (MIT)\nusing only public Linux sysfs/hwmon interfaces.|Outil open source indépendant (MIT)\nutilisant les interfaces publiques sysfs/hwmon.|Niezależne narzędzie open source (MIT)\nużywające publicznych interfejsów sysfs/hwmon.|Unabhängiges Open-Source-Tool (MIT)\nmit öffentlichen sysfs/hwmon-Schnittstellen.|Независимая программа с открытым кодом (MIT)\nчерез публичные интерфейсы sysfs/hwmon.
Manager instalare / dezinstalare|Install / uninstall manager|Gestionnaire d'installation|Menedżer instalacji|Installationsverwaltung|Установка / удаление
Deschide Larodium|Open Larodium|Ouvrir Larodium|Otwórz Larodium|Larodium öffnen|Открыть Larodium
Ieșire completă|Quit|Quitter|Zakończ|Beenden|Выход
Helper sysfs: instalat|Sysfs helper: installed|Assistant sysfs : installé|Helper sysfs: zainstalowany|Sysfs-Helfer: installiert|Помощник sysfs: установлен
Helper lipsă (deschide Larodium Setup)|Helper missing (open Larodium Setup)|Assistant absent (ouvrir Larodium Setup)|Brak helpera (otwórz Larodium Setup)|Helfer fehlt (Larodium Setup öffnen)|Нет помощника (откройте Larodium Setup)
Fără GPU|No GPU|Aucun GPU|Brak GPU|Keine GPU|Нет GPU
Limite hardware: |Hardware limits: |Limites matérielles : |Limity sprzętowe: |Hardware-Grenzen: |Пределы: 
Modificările se scriu direct în sysfs.|Changes are written to sysfs.|Écrit directement dans sysfs.|Zmiany trafiają do sysfs.|Änderungen gehen direkt an sysfs.|Изменения пишутся в sysfs.
Limită putere: |Power limit: |Limite de puissance : |Limit mocy: |Leistungslimit: |Лимит мощности: 
(prin interfața standard hwmon)|(standard hwmon interface)|(interface hwmon standard)|(interfejs hwmon)|(über hwmon)|(интерфейс hwmon)
Acest GPU (tipic iGPU) nu expune power1_cap reglabil — poți controla modul DPM (Low / Auto / High).|No adjustable power limit on this GPU; use the DPM mode.|Pas de limite réglable sur ce GPU ; utilisez le mode DPM.|Ta karta nie ma regulacji mocy; użyj trybu DPM.|Kein Leistungslimit einstellbar; DPM-Modus nutzen.|Лимит мощности недоступен; используйте режим DPM.
Limite aplicate: |Limits applied: |Limites appliquées : |Zastosowano limity: |Grenzen angewendet: |Пределы применены: 
Setări aplicate: |Settings applied: |Réglages appliqués : |Zastosowano: |Angewendet: |Применено: 
Setări salvate.|Settings saved.|Réglages enregistrés.|Zapisano ustawienia.|Gespeichert.|Настройки сохранены.
Aplicat |Applied |Appliqué : |Zastosowano |Angewendet: |Применено: 
 pe | on | sur | na | auf | на 
Interval activ: |Active range: |Plage active : |Aktywny zakres: |Aktiver Bereich: |Диапазон: 
Plafon HW: |HW limit: |Limite HW : |Limit HW: |HW-Limit: |Предел: 
Nedisponibil fără senzor|No sensor|Pas de capteur|Brak czujnika|Kein Sensor|Нет датчика
Driverul nu expune %|Not reported by driver|Non fourni par le pilote|Sterownik nie podaje|Vom Treiber nicht gemeldet|Драйвер не сообщает
Senzor GPU (hwmon)|GPU sensor (hwmon)|Capteur GPU (hwmon)|Czujnik GPU (hwmon)|GPU-Sensor (hwmon)|Датчик GPU (hwmon)
Fără senzor temp|No temperature sensor|Pas de capteur|Brak czujnika|Kein Temperatursensor|Нет датчика
Larodium rulează în fundal. Click pe iconiță pentru a redeschide.|Larodium is running in the background. Click the icon to reopen.|Larodium tourne en arrière-plan. Cliquez sur l'icône.|Larodium działa w tle. Kliknij ikonę.|Larodium läuft im Hintergrund. Zum Öffnen Symbol anklicken.|Larodium работает в фоне. Нажмите на значок."""
try:
    LANG = json.loads(CONFIG_FILE.read_text(encoding="utf-8")).get("language", "en")
except Exception:
    LANG = "en"
if LANG not in LANGUAGES:
    LANG = "en"
_ROWS = [line.replace("\\n", "\n").split("|") for line in TRANSLATIONS.splitlines()]
_MAP = {r[0]: r[("ro", "en", "fr", "pl", "de", "ru").index(LANG)] for r in _ROWS}
_PATTERN = re.compile("|".join(map(re.escape, sorted(_MAP, key=len, reverse=True))))


def tr(text: str) -> str:
    return _PATTERN.sub(lambda m: _MAP[m.group()], text)


def _translated(base):
    class Translated(base):
        def __init__(self, text="", *args):
            super().__init__(tr(text), *args)

        def setText(self, text):
            super().setText(tr(text))

        def setToolTip(self, text):
            super().setToolTip(tr(text))

    return Translated


QLabel, QPushButton, QCheckBox, QAction = map(_translated, (QLabel, QPushButton, QCheckBox, QAction))

CARD_RE = re.compile(r"^card\d+$")

PROFILE_META = {
    "eco": {
        "label": "Eco",
        "desc": "Consum redus & liniște",
        "short": "Consum redus",
        "color": "#00E676",
        "ppd": "power-saver",
    },
    "balanced": {
        "label": "Balanced",
        "desc": "Echilibru zilnic automat",
        "short": "Uz zilnic",
        "color": "#F1F5F9",
        "ppd": "balanced",
    },
    "performance": {
        "label": "Performance",
        "desc": "Prioritate FPS & răspuns rapid",
        "short": "FPS mai mare",
        "color": "#FF2942",
        "ppd": "performance",
    },
    "max": {
        "label": "Max",
        "desc": "Plafon maxim / overdrive",
        "short": "Putere maximă",
        "color": "#B44CFF",
        "ppd": "performance",
    },
}

# Două teme vizuale complet originale (fără nume sau active protejate de marcă)
THEMES = {
    "cobalt": {
        "name": "COBALT",
        "subtitle": "Telemetry & Profiles • Linux",
        "tooltip": "Temă albastră rece (Cobalt)",
        "bg_start": "#060E1F",
        "bg_mid": "#0A1833",
        "bg_end": "#0D2347",
        "sidebar_bg": "rgba(6, 13, 28, 0.92)",
        "sidebar_border": "#193055",
        "card_bg": "rgba(13, 27, 52, 0.88)",
        "card_border": "#1E3A66",
        "hero_start": "rgba(15, 34, 68, 0.96)",
        "hero_end": "rgba(9, 20, 42, 0.94)",
        "hero_border": "#264F8C",
        "radius": 16,
        "btn_radius": 12,
        "accent_dark": "#0F5FAF",
        "accent_main": "#19A3FF",
        "accent_bright": "#47E6FF",
        "accent_soft": "rgba(25, 163, 255, 0.16)",
        "accent_border": "rgba(71, 230, 255, 0.50)",
        "text_main": "#F1F6FF",
        "text_dim": "#8AA4CB",
        "track_bg": "#162C50",
        "combo_bg": "#0C1C38",
        "gauge_glow": (25, 163, 255, 115),
    },
    "crimson": {
        "name": "CRIMSON",
        "subtitle": "Performance Tuning • Linux",
        "tooltip": "Temă roșie contrastantă (Crimson)",
        "bg_start": "#0C0B0E",
        "bg_mid": "#151014",
        "bg_end": "#241016",
        "sidebar_bg": "rgba(12, 11, 14, 0.95)",
        "sidebar_border": "#2D2228",
        "card_bg": "rgba(22, 19, 24, 0.94)",
        "card_border": "#36272E",
        "hero_start": "rgba(38, 17, 23, 0.96)",
        "hero_end": "rgba(17, 14, 18, 0.95)",
        "hero_border": "#61202A",
        "radius": 5,
        "btn_radius": 4,
        "accent_dark": "#B31828",
        "accent_main": "#E63946",
        "accent_bright": "#FF6B6B",
        "accent_soft": "rgba(230, 57, 70, 0.16)",
        "accent_border": "rgba(255, 107, 107, 0.55)",
        "text_main": "#F8F4F5",
        "text_dim": "#AC9BA0",
        "track_bg": "#2E2226",
        "combo_bg": "#181317",
        "gauge_glow": (230, 57, 70, 120),
    },
}


def build_qss(theme_key: str) -> str:
    t = THEMES[theme_key]
    return f"""
* {{
    font-family: "Inter", "Noto Sans", "DejaVu Sans", sans-serif;
    color: {t["text_main"]};
}}
QFrame#RootBg {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t["bg_start"]}, stop:0.55 {t["bg_mid"]}, stop:1 {t["bg_end"]});
}}
QFrame#Sidebar {{
    background-color: {t["sidebar_bg"]};
    border-right: 1px solid {t["sidebar_border"]};
}}
QLabel {{
    background: transparent;
}}
QLabel#BrandTitle {{
    font-size: 16px;
    font-weight: 800;
    letter-spacing: 1.2px;
}}
QLabel#BrandSub {{
    font-size: 11px;
    color: {t["text_dim"]};
}}
QLabel#PageTitle {{
    font-size: 21px;
    font-weight: 700;
}}
QLabel#SectionLabel {{
    font-size: 11px;
    font-weight: 700;
    color: {t["text_dim"]};
    letter-spacing: 1px;
}}
QLabel#StatusBadge {{
    background-color: {t["accent_soft"]};
    border: 1px solid {t["accent_border"]};
    border-radius: {t["btn_radius"]}px;
    padding: 4px 11px;
    font-size: 11px;
    font-weight: 700;
    color: {t["accent_bright"]};
}}
QLabel#FeedbackLbl {{
    font-size: 12px;
    color: {t["accent_bright"]};
}}
QLabel#DisclaimerLbl {{
    font-size: 10px;
    color: {t["text_dim"]};
}}
QFrame#Card {{
    background-color: {t["card_bg"]};
    border: 1px solid {t["card_border"]};
    border-radius: {t["radius"]}px;
}}
QFrame#HeroCard {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t["hero_start"]}, stop:1 {t["hero_end"]});
    border: 1px solid {t["hero_border"]};
    border-radius: {t["radius"]}px;
}}
QFrame#MetricCard {{
    background-color: {t["card_bg"]};
    border: 1px solid {t["card_border"]};
    border-top: 2px solid {t["accent_main"]};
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
    padding: 6px 8px;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 0.8px;
    color: {t["text_dim"]};
    background: transparent;
}}
QPushButton#ThemeCobaltBtn:hover {{
    color: #8BEAFF;
    background-color: rgba(25, 163, 255, 0.14);
}}
QPushButton#ThemeCobaltBtn:checked {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #0F5FAF, stop:1 #19A3FF);
    color: #FFFFFF;
}}
QPushButton#ThemeCrimsonBtn:hover {{
    color: #FF949A;
    background-color: rgba(230, 57, 70, 0.14);
}}
QPushButton#ThemeCrimsonBtn:checked {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #B31828, stop:1 #E63946);
    color: #FFFFFF;
}}
QPushButton#NavBtn {{
    text-align: left;
    padding: 10px 14px;
    border: none;
    border-left: 3px solid transparent;
    border-radius: {t["btn_radius"]}px;
    background: transparent;
    color: {t["text_dim"]};
    font-size: 13px;
    font-weight: 600;
}}
QPushButton#NavBtn:hover {{
    background-color: {t["accent_soft"]};
    color: {t["text_main"]};
}}
QPushButton#NavBtn:checked {{
    background-color: {t["accent_soft"]};
    border-left: 3px solid {t["accent_bright"]};
    color: #FFFFFF;
}}
QPushButton#ProfileBtn {{
    background-color: {t["card_bg"]};
    border: 1px solid {t["card_border"]};
    border-radius: {t["btn_radius"]}px;
    padding: 12px 10px;
    font-size: 13px;
    font-weight: 700;
    color: {t["text_main"]};
}}
QPushButton#ProfileBtn:hover {{
    border: 1px solid {t["accent_main"]};
    background-color: {t["accent_soft"]};
}}
QPushButton#ProfileBtn:checked {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t["accent_dark"]}, stop:1 {t["accent_main"]});
    border: 1px solid {t["accent_bright"]};
    color: #FFFFFF;
}}
QPushButton#ApplyBtn {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t["accent_dark"]}, stop:1 {t["accent_main"]});
    border: 1px solid {t["accent_bright"]};
    border-radius: {t["btn_radius"]}px;
    padding: 8px 18px;
    font-size: 12px;
    font-weight: 700;
    color: #FFFFFF;
}}
QPushButton#ApplyBtn:hover {{
    background: {t["accent_main"]};
}}
QComboBox {{
    background-color: {t["combo_bg"]};
    border: 1px solid {t["card_border"]};
    border-radius: {t["btn_radius"]}px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
    min-width: 190px;
}}
QComboBox:hover {{
    border: 1px solid {t["accent_main"]};
}}
QComboBox QAbstractItemView {{
    background-color: {t["combo_bg"]};
    border: 1px solid {t["accent_main"]};
    selection-background-color: {t["accent_dark"]};
    color: {t["text_main"]};
}}
QSlider::groove:horizontal {{
    height: 6px;
    background: {t["track_bg"]};
    border-radius: 3px;
}}
QSlider::sub-page:horizontal {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t["accent_dark"]}, stop:1 {t["accent_bright"]});
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    width: 16px;
    height: 16px;
    margin: -5px 0;
    border-radius: 8px;
    background: #FFFFFF;
    border: 3px solid {t["accent_main"]};
}}
QSlider::handle:horizontal:hover {{
    border: 3px solid {t["accent_bright"]};
}}
QCheckBox {{
    spacing: 10px;
    font-size: 13px;
    color: {t["text_main"]};
    background: transparent;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 1px solid {t["card_border"]};
    background-color: {t["combo_bg"]};
}}
QCheckBox::indicator:checked {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t["accent_dark"]}, stop:1 {t["accent_main"]});
    border: 1px solid {t["accent_bright"]};
}}
"""


# --------------------- Detectare GPU & Telemetrie ---------------------


def read_text(path: Path) -> Optional[str]:
    try:
        return path.read_text(encoding="utf-8").strip()
    except Exception:
        return None


def read_int(path: Path) -> Optional[int]:
    txt = read_text(path)
    if txt is None:
        return None
    try:
        return int(txt, 0)
    except ValueError:
        return None


def parse_lspci_name(pci_slot: str) -> Optional[str]:
    if not pci_slot or not shutil.which("lspci"):
        return None
    try:
        out = subprocess.check_output(
            ["lspci", "-s", pci_slot],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=1.5,
        ).strip()
        if not out:
            return None
        parts = out.split(": ", 1)
        name = parts[1] if len(parts) == 2 else out
        name = re.sub(r"\s*\(rev [^)]+\)\s*$", "", name)
        name = name.replace("Advanced Micro Devices, Inc. [AMD/ATI]", "AMD")
        name = name.replace("Intel Corporation", "Intel")
        # lspci pune numele comercial în paranteze drepte: "Navi 48 [Radeon RX 9070 XT]"
        brackets = re.findall(r"\[([^\]]+)\]", name.replace("[AMD/ATI]", ""))
        if brackets:
            vendor = "AMD" if name.startswith("AMD") else "Intel"
            model = brackets[-1]
            return model if model.startswith(vendor) else f"{vendor} {model}"
        return name.strip()
    except Exception:
        return None


@dataclass
class GPUDevice:
    card: str
    vendor_key: str
    driver: str
    name: str
    pci_slot: str
    kind: str
    card_dir: Path
    dev_dir: Path
    hwmon_dir: Optional[Path]
    vram_gib: Optional[float]
    intel_freq_dir: Optional[Path] = None
    intel_min_file: Optional[Path] = None
    intel_max_file: Optional[Path] = None
    intel_act_file: Optional[Path] = None
    intel_cur_file: Optional[Path] = None
    rpn_mhz: int = 100
    rp0_mhz: int = 2350
    amd_cap_min_w: Optional[int] = None
    amd_cap_max_w: Optional[int] = None
    amd_cap_def_w: Optional[int] = None

    def label(self) -> str:
        vram = f" • {self.vram_gib:.0f} GB" if self.vram_gib and self.vram_gib >= 1 else ""
        return f"{self.name} [{self.kind}{vram}]"  # driverul apare în insigna de alături


def find_intel_files(card_dir: Path, dev_dir: Path, driver: str):
    if driver == "xe":
        best = None
        best_rp0 = -1
        for d in sorted(glob.glob(str(dev_dir / "tile*" / "gt*" / "freq*"))):
            p = Path(d)
            if (p / "min_freq").exists() and (p / "max_freq").exists():
                rp0 = read_int(p / "rp0_freq") or 0
                if rp0 > best_rp0:
                    best_rp0 = rp0
                    best = p
        if best:
            return (
                best,
                best / "min_freq",
                best / "max_freq",
                best / "act_freq",
                best / "cur_freq",
                read_int(best / "rpn_freq") or 100,
                read_int(best / "rp0_freq") or 2000,
            )

    gt0 = card_dir / "gt" / "gt0"
    if (gt0 / "rps_min_freq_mhz").exists():
        return (
            gt0,
            gt0 / "rps_min_freq_mhz",
            gt0 / "rps_max_freq_mhz",
            gt0 / "rps_act_freq_mhz",
            gt0 / "rps_cur_freq_mhz",
            read_int(gt0 / "rps_RPn_freq_mhz") or 100,
            read_int(gt0 / "rps_RP0_freq_mhz") or 2000,
        )

    if (card_dir / "gt_min_freq_mhz").exists():
        return (
            card_dir,
            card_dir / "gt_min_freq_mhz",
            card_dir / "gt_max_freq_mhz",
            card_dir / "gt_act_freq_mhz",
            card_dir / "gt_cur_freq_mhz",
            read_int(card_dir / "gt_RPn_freq_mhz") or 100,
            read_int(card_dir / "gt_RP0_freq_mhz") or 2000,
        )

    return None, None, None, None, None, 100, 2000


def detect_gpus() -> list[GPUDevice]:
    gpus: list[GPUDevice] = []
    drm_root = Path("/sys/class/drm")
    if not drm_root.exists():
        return gpus

    for entry in sorted(drm_root.iterdir(), key=lambda p: p.name):
        if not CARD_RE.match(entry.name):
            continue
        dev_dir = entry / "device"
        if not dev_dir.exists():
            continue

        vendor_hex = (read_text(dev_dir / "vendor") or "").lower()
        if vendor_hex == "0x8086":
            vendor_key = "intel"
        elif vendor_hex == "0x1002":
            vendor_key = "amd"
        else:
            # Doar AMD și Intel; restul (inclusiv NVIDIA) sunt ignorate
            continue

        driver = ""
        drv_link = dev_dir / "driver"
        if drv_link.exists() or drv_link.is_symlink():
            driver = os.path.basename(os.path.realpath(drv_link))

        pci_slot = ""
        uevent = read_text(dev_dir / "uevent") or ""
        for line in uevent.splitlines():
            if line.startswith("PCI_SLOT_NAME="):
                pci_slot = line.split("=", 1)[1].strip()
                break

        hwmon_matches = sorted(glob.glob(str(dev_dir / "hwmon" / "hwmon*")))
        hwmon_dir = Path(hwmon_matches[0]) if hwmon_matches else None

        vram_bytes = read_int(dev_dir / "mem_info_vram_total")
        vram_gib = (vram_bytes / (1024**3)) if vram_bytes else None

        if vendor_key == "intel":
            # Placa Intel integrată stă mereu la 00:02.0; xe/i915 nu raportează VRAM în sysfs
            kind = "iGPU" if (not pci_slot or pci_slot.endswith("00:02.0")) else "dGPU"
        else:
            kind = "dGPU" if (vram_gib is not None and vram_gib >= 3.0) else "iGPU"

        pretty = parse_lspci_name(pci_slot) or f"{vendor_key.upper()} GPU ({entry.name})"
        if len(pretty) > 46:
            pretty = pretty[:43] + "..."

        gpu = GPUDevice(
            card=entry.name,
            vendor_key=vendor_key,
            driver=driver or "unknown",
            name=pretty,
            pci_slot=pci_slot or entry.name,
            kind=kind,
            card_dir=entry,
            dev_dir=dev_dir,
            hwmon_dir=hwmon_dir,
            vram_gib=vram_gib,
        )

        if vendor_key == "intel" and driver in ("xe", "i915"):
            fdir, fmin, fmax, fact, fcur, rpn, rp0 = find_intel_files(entry, dev_dir, driver)
            gpu.intel_freq_dir = fdir
            gpu.intel_min_file = fmin
            gpu.intel_max_file = fmax
            gpu.intel_act_file = fact
            gpu.intel_cur_file = fcur
            gpu.rpn_mhz = rpn
            gpu.rp0_mhz = rp0

        if vendor_key == "amd" and hwmon_dir is not None:
            cmin = read_int(hwmon_dir / "power1_cap_min")
            cmax = read_int(hwmon_dir / "power1_cap_max")
            cdef = read_int(hwmon_dir / "power1_cap_default") or read_int(hwmon_dir / "power1_cap")
            if cmin is not None and cmax is not None and cmin < cmax:
                gpu.amd_cap_min_w = cmin // 1_000_000
                gpu.amd_cap_max_w = cmax // 1_000_000
                gpu.amd_cap_def_w = (cdef // 1_000_000) if cdef else gpu.amd_cap_max_w

        gpus.append(gpu)

    gpus.sort(key=lambda g: (0 if g.kind == "dGPU" else 1, g.card))
    return gpus


def read_amd_dpm_clock(path: Path) -> Optional[int]:
    txt = read_text(path)
    if not txt:
        return None
    for line in txt.splitlines():
        if "*" in line:
            m = re.search(r"(\d+)\s*M[Hh]z", line)
            if m:
                return int(m.group(1))
    return None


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

    # Hexagon geometric subtil (emblema originală Larodium)
    poly = QPolygonF()
    for i in range(6):
        ang = math.radians(60 * i - 30)
        poly.append(QPointF(32 + 21 * math.cos(ang), 32 + 21 * math.sin(ang)))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(255, 255, 255, 70), 2.0))
    p.drawPolygon(poly)

    # Litera L stilizată
    p.setPen(QPen(QColor("#FFFFFF"), 4.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawLine(QPointF(25, 20), QPointF(25, 42))
    p.drawLine(QPointF(25, 42), QPointF(41, 42))

    # Punct energetic accent
    p.setBrush(QColor(t["accent_bright"]))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(QPointF(41, 23), 4.0, 4.0)
    p.end()
    return QIcon(pix)


def app_icon(theme_key: str) -> QIcon:
    """Logoul aplicației (PNG); desenul din cod e doar rezervă."""
    for path in (ICON_PATH, Path(__file__).resolve().parent / "larodium-icon.png"):
        if path.is_file():
            return QIcon(str(path))
    return make_larodium_icon(theme_key)


# --------------------- Componente UI originale ---------------------


class LarodiumMark(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._theme = "cobalt"
        self.setFixedSize(28, 28)

    def set_theme(self, theme_key: str):
        self._theme = theme_key
        self.update()

    def paintEvent(self, event):
        ico = make_larodium_icon(self._theme)
        p = QPainter(self)
        p.drawPixmap(0, 0, ico.pixmap(self.width(), self.height()))


class ProfilePulseOverlay(QWidget):
    """Animație radială declanșată strict la schimbarea profilurilor."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self._progress = 0.0
        self._active = False
        self._color = QColor("#00E676")
        self._radius = 16

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(760)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_tick)
        self._anim.finished.connect(self._on_done)

    def set_radius(self, radius: int):
        self._radius = radius

    def trigger(self, hex_color: str):
        self._color = QColor(hex_color)
        self._active = True
        self._progress = 0.0
        self._anim.stop()
        self.raise_()
        self._anim.start()
        self.update()

    def _on_tick(self, value):
        self._progress = float(value)
        self.update()

    def _on_done(self):
        self._active = False
        self.update()

    def paintEvent(self, event):
        if not self._active:
            return
        t = self._progress
        fade = max(0.0, 1.0 - t)

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        clip = QPainterPath()
        clip.addRoundedRect(rect, self._radius, self._radius)
        p.setClipPath(clip)

        max_r = max(rect.width(), rect.height()) * 0.92
        cur_r = 32.0 + max_r * t
        center = rect.center()

        rad = QRadialGradient(center, cur_r)
        c_core = QColor(self._color)
        c_core.setAlphaF(0.28 * fade)
        c_edge = QColor(self._color)
        c_edge.setAlphaF(0.0)
        rad.setColorAt(0.0, c_core)
        rad.setColorAt(0.65, c_core)
        rad.setColorAt(1.0, c_edge)
        p.fillRect(rect, QBrush(rad))

        c_ring = QColor(self._color)
        c_ring.setAlphaF(0.75 * fade)
        p.setPen(QPen(c_ring, 2.5 + 3.0 * fade))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(center, cur_r * 0.72, cur_r * 0.72)

        p.setClipping(False)
        c_border = QColor(self._color)
        c_border.setAlphaF(0.95 * fade)
        p.setPen(QPen(c_border, 2.5))
        p.drawRoundedRect(rect, self._radius, self._radius)


class HeroFrame(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("HeroCard")
        self.overlay = ProfilePulseOverlay(self)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.overlay.setGeometry(self.rect())
        self.overlay.raise_()


class ArcGauge(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._value = 0
        self._max = 2400
        self._subtext = "MHz LIVE"
        self._theme = "cobalt"
        self.setFixedSize(178, 178)

        self._glow = QGraphicsDropShadowEffect(self)
        self._glow.setBlurRadius(24)
        self._glow.setOffset(0, 0)
        self._glow.setColor(QColor(*THEMES["cobalt"]["gauge_glow"]))
        self.setGraphicsEffect(self._glow)

    def set_theme(self, theme_key: str):
        self._theme = theme_key
        self._glow.setColor(QColor(*THEMES[theme_key]["gauge_glow"]))
        self.update()

    def set_reading(self, value: int, max_value: int, subtext: str = "MHz LIVE"):
        self._value = max(0, value)
        self._max = max(1, max_value)
        self._subtext = subtext
        self.update()

    def paintEvent(self, event):
        t = THEMES[self._theme]
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        side = min(self.width(), self.height())
        margin = 16
        rect = QRectF(
            (self.width() - side) / 2 + margin,
            (self.height() - side) / 2 + margin,
            side - 2 * margin,
            side - 2 * margin,
        )

        # Gradații discrete originale Larodium
        cx, cy = rect.center().x(), rect.center().y()
        tick_r_out = rect.width() / 2 + 10
        tick_r_in = rect.width() / 2 + 5
        p.setPen(QPen(QColor(255, 255, 255, 42), 1.5))
        for i in range(13):
            deg = 225 - i * (270 / 12)
            rad = math.radians(deg)
            p.drawLine(
                QPointF(cx + tick_r_in * math.cos(rad), cy - tick_r_in * math.sin(rad)),
                QPointF(cx + tick_r_out * math.cos(rad), cy - tick_r_out * math.sin(rad)),
            )

        cap = Qt.PenCapStyle.RoundCap if self._theme == "cobalt" else Qt.PenCapStyle.FlatCap
        p.setPen(QPen(QColor(t["track_bg"]), 11, Qt.PenStyle.SolidLine, cap))
        p.drawArc(rect, 225 * 16, -270 * 16)

        ratio = min(1.0, self._value / self._max) if self._max > 0 else 0.0
        grad = QLinearGradient(rect.bottomLeft(), rect.topRight())
        grad.setColorAt(0.0, QColor(t["accent_dark"]))
        grad.setColorAt(0.6, QColor(t["accent_main"]))
        grad.setColorAt(1.0, QColor(t["accent_bright"]))
        p.setPen(QPen(QBrush(grad), 11, Qt.PenStyle.SolidLine, cap))
        p.drawArc(rect, 225 * 16, int(-270 * ratio * 16))

        p.setPen(QColor("#FFFFFF"))
        p.setFont(QFont("Inter", 24, QFont.Weight.Bold))
        p.drawText(rect.adjusted(0, -10, 0, -10), Qt.AlignmentFlag.AlignCenter, str(self._value))

        p.setPen(QColor(t["accent_bright"]))
        p.setFont(QFont("Inter", 9, QFont.Weight.Bold))
        p.drawText(rect.adjusted(0, 42, 0, 0), Qt.AlignmentFlag.AlignCenter, self._subtext)


class SparklineWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._data: deque[float] = deque([0.0] * 48, maxlen=48)
        self._max_val = 2400.0
        self._theme = "cobalt"
        self.setMinimumHeight(58)

    def set_theme(self, theme_key: str):
        self._theme = theme_key
        self.update()

    def clear(self):
        self._data = deque([0.0] * 48, maxlen=48)
        self.update()

    def push(self, val: float, max_val: float):
        self._max_val = max(100.0, max_val)
        self._data.append(max(0.0, val))
        self.update()

    def paintEvent(self, event):
        t = THEMES[self._theme]
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        if w < 10 or h < 10 or len(self._data) < 2:
            return

        grid_pen = QPen(QColor(255, 255, 255, 20), 1, Qt.PenStyle.DashLine)
        p.setPen(grid_pen)
        p.drawLine(0, int(h * 0.5), w, int(h * 0.5))

        step = w / (len(self._data) - 1)
        points = [
            QPointF(i * step, h - 4 - min(1.0, v / self._max_val) * (h - 10))
            for i, v in enumerate(self._data)
        ]

        line_path = QPainterPath()
        line_path.moveTo(points[0])
        for pt in points[1:]:
            line_path.lineTo(pt)

        fill_path = QPainterPath(line_path)
        fill_path.lineTo(w, h)
        fill_path.lineTo(0, h)
        fill_path.closeSubpath()

        fill_grad = QLinearGradient(0, 0, 0, h)
        c_top = QColor(t["accent_main"])
        c_top.setAlpha(90)
        c_bot = QColor(t["accent_main"])
        c_bot.setAlpha(0)
        fill_grad.setColorAt(0.0, c_top)
        fill_grad.setColorAt(1.0, c_bot)
        p.fillPath(fill_path, QBrush(fill_grad))

        p.setPen(QPen(QColor(t["accent_bright"]), 2.0))
        p.drawPath(line_path)


class MetricCard(QFrame):
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setObjectName("MetricCard")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(2)

        self.title_lbl = QLabel(tr(title).upper())
        self.title_lbl.setObjectName("SectionLabel")
        self.val_lbl = QLabel("—")
        self.val_lbl.setStyleSheet("font-size: 20px; font-weight: 800;")
        self.sub_lbl = QLabel("")
        self.sub_lbl.setObjectName("BrandSub")

        lay.addWidget(self.title_lbl)
        lay.addWidget(self.val_lbl)
        lay.addWidget(self.sub_lbl)

    def set_data(self, value: str, sub: str = ""):
        self.val_lbl.setText(value)
        self.sub_lbl.setText(sub)


# --------------------- Fereastra principală ---------------------


class MainWindow(QMainWindow):
    def __init__(self, start_minimized: bool = False):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — GPU Control")
        self.resize(970, 635)
        self.setMinimumSize(840, 560)

        self._force_quit = False
        self._notified_tray = False
        self._prev_energy_uj: Optional[int] = None
        self._prev_energy_ts: Optional[float] = None
        self._current_profile = "balanced"

        self.cfg = self._load_config()
        self.gpus = detect_gpus()
        self.current_gpu: Optional[GPUDevice] = None
        if self.gpus:
            saved_slot = self.cfg.get("last_gpu_slot")
            match = next((g for g in self.gpus if g.pci_slot == saved_slot), None)
            self.current_gpu = match or self.gpus[0]

        saved_theme = self.cfg.get("theme")
        if saved_theme in THEMES:
            self._theme = saved_theme
        elif self.current_gpu and self.current_gpu.vendor_key == "amd":
            self._theme = "crimson"
        else:
            self._theme = "cobalt"

        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(260)
        self._debounce.timeout.connect(self._apply_manual_controls)

        self._build_ui()
        self._build_tray()
        self._apply_theme(self._theme, save=False)
        self._populate_gpu_controls()

        if self.cfg.get("restore_on_start", True) and self.current_gpu:
            # Aplicăm ceva doar dacă utilizatorul chiar a ales un profil înainte
            saved_prof = self.cfg.get("profiles_by_gpu", {}).get(self.current_gpu.pci_slot)
            if saved_prof in PROFILE_META:
                self._current_profile = saved_prof
                self._select_profile_button(saved_prof)
                self._populate_gpu_controls()
                self._sync_sliders_to_profile(saved_prof)
                self._apply_profile_hardware(saved_prof)

        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(1000)
        self._poll_timer.timeout.connect(self._update_telemetry)
        self._poll_timer.start()
        self._update_telemetry()

        if start_minimized:
            self._tray_checks = 0
            self._wait_for_tray()

    def _wait_for_tray(self):
        """Pornire în fundal: dacă după ~20s nu există tray, arată fereastra (să nu rămână proces invizibil)."""
        if QSystemTrayIcon.isSystemTrayAvailable() or self.isVisible():
            return
        self._tray_checks += 1
        if self._tray_checks > 20:
            self.showMinimized()
        else:
            QTimer.singleShot(1000, self._wait_for_tray)

    # ---------- Config & Autostart ----------

    def _default_config(self) -> dict:
        return {
            "theme": "",
            "last_gpu_slot": "",
            "profiles_by_gpu": {},
            "autostart": False,
            "start_minimized": True,
            "close_to_tray": True,
            "auto_apply": True,
            "restore_on_start": True,
            "sync_ppd": False,
        }

    def _load_config(self) -> dict:
        cfg = self._default_config()
        if CONFIG_FILE.exists():
            try:
                loaded = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    cfg.update(loaded)
            except Exception:
                pass
        return cfg

    def _save_config(self):
        try:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            CONFIG_FILE.write_text(json.dumps(self.cfg, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _sync_autostart_file(self):
        if self.cfg.get("autostart", False):
            AUTOSTART_DIR.mkdir(parents=True, exist_ok=True)
            extra = " --minimized" if self.cfg.get("start_minimized", True) else ""
            icon_val = str(ICON_PATH) if ICON_PATH.exists() else "preferences-system-performance"
            content = (
                "[Desktop Entry]\n"
                "Type=Application\n"
                f"Name={APP_NAME}\n"
                f'Exec=python3 "{SCRIPT_PATH}"{extra}\n'
                f"Icon={icon_val}\n"
                "Terminal=false\n"
                "Categories=System;Utility;\n"
                "X-GNOME-Autostart-enabled=true\n"
            )
            AUTOSTART_FILE.write_text(content, encoding="utf-8")
        else:
            if AUTOSTART_FILE.exists():
                try:
                    AUTOSTART_FILE.unlink()
                except Exception:
                    pass

    # ---------- UI ----------

    def _build_ui(self):
        root = QFrame()
        root.setObjectName("RootBg")
        self.setCentralWidget(root)

        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ---- Sidebar stânga ----
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(224)
        sb = QVBoxLayout(sidebar)
        sb.setContentsMargins(14, 14, 14, 16)
        sb.setSpacing(8)

        # Switcher temă sus în stânga în colț (Cobalt albastru / Crimson roșu)
        theme_box = QFrame()
        theme_box.setObjectName("ThemeBox")
        tb_lay = QHBoxLayout(theme_box)
        tb_lay.setContentsMargins(4, 4, 4, 4)
        tb_lay.setSpacing(4)

        self.theme_group = QButtonGroup(self)
        self.theme_group.setExclusive(True)

        self.btn_cobalt = QPushButton("● COBALT")
        self.btn_cobalt.setObjectName("ThemeCobaltBtn")
        self.btn_cobalt.setToolTip(THEMES["cobalt"]["tooltip"])
        self.btn_cobalt.setCheckable(True)
        self.btn_cobalt.clicked.connect(lambda: self._apply_theme("cobalt"))

        self.btn_crimson = QPushButton("● CRIMSON")
        self.btn_crimson.setObjectName("ThemeCrimsonBtn")
        self.btn_crimson.setToolTip(THEMES["crimson"]["tooltip"])
        self.btn_crimson.setCheckable(True)
        self.btn_crimson.clicked.connect(lambda: self._apply_theme("crimson"))

        self.theme_group.addButton(self.btn_cobalt)
        self.theme_group.addButton(self.btn_crimson)
        tb_lay.addWidget(self.btn_cobalt)
        tb_lay.addWidget(self.btn_crimson)
        sb.addWidget(theme_box)

        sb.addSpacing(10)
        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        self.brand_mark = LarodiumMark()
        brand_text_col = QVBoxLayout()
        brand_text_col.setSpacing(1)
        self.brand_title = QLabel("LARODIUM")
        self.brand_title.setObjectName("BrandTitle")
        self.brand_sub = QLabel(THEMES[self._theme]["subtitle"])
        self.brand_sub.setObjectName("BrandSub")
        brand_text_col.addWidget(self.brand_title)
        brand_text_col.addWidget(self.brand_sub)
        brand_row.addWidget(self.brand_mark)
        brand_row.addLayout(brand_text_col, 1)
        sb.addLayout(brand_row)
        sb.addSpacing(14)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        for i, (text, idx) in enumerate([("Dashboard", 0), ("Tuning", 1), ("Setări", 2)]):
            b = QPushButton(text)
            b.setObjectName("NavBtn")
            b.setCheckable(True)
            if i == 0:
                b.setChecked(True)
            b.clicked.connect(lambda _c, target=idx: self.pages.setCurrentIndex(target))
            self.nav_group.addButton(b)
            sb.addWidget(b)

        sb.addStretch()

        self.helper_status_lbl = QLabel()
        self.helper_status_lbl.setObjectName("BrandSub")
        self.helper_status_lbl.setWordWrap(True)
        sb.addWidget(self.helper_status_lbl)

        self.disclaimer_lbl = QLabel(f"Larodium v{APP_VERSION} • MIT\nUtilitar Linux independent")
        self.disclaimer_lbl.setObjectName("DisclaimerLbl")
        sb.addWidget(self.disclaimer_lbl)
        self._refresh_helper_status()

        outer.addWidget(sidebar)

        # ---- Zonă principală ----
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(24, 18, 24, 16)
        rl.setSpacing(14)

        hdr = QHBoxLayout()
        hdr.setSpacing(12)
        self.page_title = QLabel("Telemetrie & Profiluri")
        self.page_title.setObjectName("PageTitle")
        hdr.addWidget(self.page_title)
        hdr.addStretch()

        self.gpu_combo = QComboBox()
        for g in self.gpus:
            self.gpu_combo.addItem(g.label(), g.card)
        if self.current_gpu:
            idx = next((i for i, g in enumerate(self.gpus) if g.card == self.current_gpu.card), 0)
            self.gpu_combo.setCurrentIndex(idx)
        self.gpu_combo.currentIndexChanged.connect(self._on_gpu_changed)
        hdr.addWidget(self.gpu_combo)

        self.driver_badge = QLabel("—")
        self.driver_badge.setObjectName("StatusBadge")
        hdr.addWidget(self.driver_badge)
        rl.addLayout(hdr)

        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_dashboard_page())
        self.pages.addWidget(self._build_tuning_page())
        self.pages.addWidget(self._build_settings_page())
        rl.addWidget(self.pages, 1)

        self.feedback_lbl = QLabel("Gata.")
        self.feedback_lbl.setObjectName("FeedbackLbl")
        rl.addWidget(self.feedback_lbl)

        outer.addWidget(right, 1)

    def _build_dashboard_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)

        self.hero = HeroFrame()
        hl = QHBoxLayout(self.hero)
        hl.setContentsMargins(20, 14, 22, 14)
        hl.setSpacing(20)

        self.gauge = ArcGauge()
        hl.addWidget(self.gauge)

        info = QVBoxLayout()
        info.setSpacing(6)
        self.hero_gpu_name = QLabel("Niciun GPU detectat")
        self.hero_gpu_name.setStyleSheet("font-size: 18px; font-weight: 800;")
        self.hero_profile_lbl = QLabel("Profil: Balanced")
        self.hero_profile_lbl.setStyleSheet("font-size: 13px; font-weight: 700;")
        self.hero_detail_lbl = QLabel("Se citesc senzorii...")
        self.hero_detail_lbl.setObjectName("BrandSub")

        self.sparkline = SparklineWidget()
        info.addWidget(self.hero_gpu_name)
        info.addWidget(self.hero_profile_lbl)
        info.addWidget(self.hero_detail_lbl)
        info.addSpacing(4)
        info.addWidget(self.sparkline)
        hl.addLayout(info, 1)
        lay.addWidget(self.hero)

        metrics_row = QGridLayout()
        metrics_row.setSpacing(12)
        self.card_clock = MetricCard("Frecvență GPU")
        self.card_power = MetricCard("Consum")
        self.card_usage = MetricCard("Utilizare GPU")
        self.card_temp = MetricCard("Temperatură")
        metrics_row.addWidget(self.card_clock, 0, 0)
        metrics_row.addWidget(self.card_power, 0, 1)
        metrics_row.addWidget(self.card_usage, 0, 2)
        metrics_row.addWidget(self.card_temp, 0, 3)
        lay.addLayout(metrics_row)

        prof_hdr = QLabel("PROFILURI RAPIDE")
        prof_hdr.setObjectName("SectionLabel")
        lay.addWidget(prof_hdr)

        prof_row = QHBoxLayout()
        prof_row.setSpacing(12)
        self.prof_group = QButtonGroup(self)
        self.prof_group.setExclusive(True)
        self.profile_buttons: dict[str, QPushButton] = {}

        for key in ("eco", "balanced", "performance", "max"):
            meta = PROFILE_META[key]
            btn = QPushButton(f"{meta['label']}\n{meta['short']}")
            btn.setToolTip(meta["desc"])
            btn.setObjectName("ProfileBtn")
            btn.setCheckable(True)
            btn.clicked.connect(lambda _c, k=key: self.activate_profile(k, animate=True))
            self.prof_group.addButton(btn)
            self.profile_buttons[key] = btn
            prof_row.addWidget(btn)

        self.profile_buttons["balanced"].setChecked(True)
        lay.addLayout(prof_row)
        lay.addStretch()
        return page

    def _build_tuning_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)

        self.tuning_card = QFrame()
        self.tuning_card.setObjectName("Card")
        tl = QVBoxLayout(self.tuning_card)
        tl.setContentsMargins(20, 18, 20, 18)
        tl.setSpacing(14)

        self.tuning_title = QLabel("Reglaje Manuale")
        self.tuning_title.setStyleSheet("font-size: 15px; font-weight: 700;")
        self.tuning_hint = QLabel("")
        self.tuning_hint.setObjectName("BrandSub")
        self.tuning_hint.setWordWrap(True)
        tl.addWidget(self.tuning_title)
        tl.addWidget(self.tuning_hint)

        self.intel_box = QWidget()
        il = QVBoxLayout(self.intel_box)
        il.setContentsMargins(0, 0, 0, 0)
        il.setSpacing(10)

        h1 = QHBoxLayout()
        h1.addWidget(QLabel("Frecvență minimă (MHz)"))
        h1.addStretch()
        self.intel_min_lbl = QLabel("—")
        self.intel_min_lbl.setStyleSheet("font-weight: 700;")
        h1.addWidget(self.intel_min_lbl)
        il.addLayout(h1)

        self.intel_min_slider = QSlider(Qt.Orientation.Horizontal)
        self.intel_min_slider.valueChanged.connect(self._on_intel_slider)
        self.intel_min_slider.sliderReleased.connect(self._flush_manual_apply)
        il.addWidget(self.intel_min_slider)

        h2 = QHBoxLayout()
        h2.addWidget(QLabel("Frecvență maximă (MHz)"))
        h2.addStretch()
        self.intel_max_lbl = QLabel("—")
        self.intel_max_lbl.setStyleSheet("font-weight: 700;")
        h2.addWidget(self.intel_max_lbl)
        il.addLayout(h2)

        self.intel_max_slider = QSlider(Qt.Orientation.Horizontal)
        self.intel_max_slider.valueChanged.connect(self._on_intel_slider)
        self.intel_max_slider.sliderReleased.connect(self._flush_manual_apply)
        il.addWidget(self.intel_max_slider)
        tl.addWidget(self.intel_box)

        self.amd_box = QWidget()
        al = QVBoxLayout(self.amd_box)
        al.setContentsMargins(0, 0, 0, 0)
        al.setSpacing(12)

        dpm_row = QHBoxLayout()
        dpm_row.addWidget(QLabel("Mod DPM (power_dpm_force_performance_level)"))
        dpm_row.addStretch()
        self.amd_dpm_combo = QComboBox()
        self.amd_dpm_combo.addItem("Eco / Low", "low")
        self.amd_dpm_combo.addItem("Balanced / Auto", "auto")
        self.amd_dpm_combo.addItem("Performance / High", "high")
        self.amd_dpm_combo.currentIndexChanged.connect(self._on_amd_change)
        dpm_row.addWidget(self.amd_dpm_combo)
        al.addLayout(dpm_row)

        self.amd_cap_wrap = QWidget()
        cl = QVBoxLayout(self.amd_cap_wrap)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(8)
        ch = QHBoxLayout()
        ch.addWidget(QLabel("Limită de putere / Power Limit (W)"))
        ch.addStretch()
        self.amd_cap_lbl = QLabel("—")
        self.amd_cap_lbl.setStyleSheet("font-weight: 700;")
        ch.addWidget(self.amd_cap_lbl)
        cl.addLayout(ch)
        self.amd_cap_slider = QSlider(Qt.Orientation.Horizontal)
        self.amd_cap_slider.valueChanged.connect(self._on_amd_slider)
        self.amd_cap_slider.sliderReleased.connect(self._flush_manual_apply)
        cl.addWidget(self.amd_cap_slider)
        al.addWidget(self.amd_cap_wrap)
        tl.addWidget(self.amd_box)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.apply_manual_btn = QPushButton("Aplică acum pe placa video")
        self.apply_manual_btn.setObjectName("ApplyBtn")
        self.apply_manual_btn.clicked.connect(self._apply_manual_controls)
        btn_row.addWidget(self.apply_manual_btn)
        tl.addLayout(btn_row)

        lay.addWidget(self.tuning_card)
        lay.addStretch()
        return page

    def _build_settings_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)

        card = QFrame()
        card.setObjectName("Card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(20, 18, 20, 18)
        cl.setSpacing(14)

        title = QLabel("Pornire, fundal și aplicare automată")
        title.setStyleSheet("font-size: 15px; font-weight: 700;")
        cl.addWidget(title)

        self.cb_autostart = QCheckBox("Pornește odată cu sistemul (în fundal)")
        self.cb_autostart.setChecked(self.cfg.get("autostart", False))
        self.cb_autostart.toggled.connect(self._on_settings_changed)

        self.cb_minimized = QCheckBox("Pornește minimizat (direct în system tray)")
        self.cb_minimized.setChecked(self.cfg.get("start_minimized", True))
        self.cb_minimized.toggled.connect(self._on_settings_changed)

        self.cb_close_tray = QCheckBox("Când închid fereastra, lasă Larodium activ în tray")
        self.cb_close_tray.setChecked(self.cfg.get("close_to_tray", True))
        self.cb_close_tray.toggled.connect(self._on_settings_changed)

        self.cb_auto_apply = QCheckBox("Aplică automat setările pe GPU când mișc sliderele")
        self.cb_auto_apply.setChecked(self.cfg.get("auto_apply", True))
        self.cb_auto_apply.toggled.connect(self._on_settings_changed)

        self.cb_restore = QCheckBox("Restaurează automat ultimul profil la pornirea aplicației")
        self.cb_restore.setChecked(self.cfg.get("restore_on_start", True))
        self.cb_restore.toggled.connect(self._on_settings_changed)

        self.cb_ppd = QCheckBox("Sincronizează profilul și cu powerprofilesctl (CPU/TDP)")
        self.cb_ppd.setChecked(self.cfg.get("sync_ppd", False))
        self.cb_ppd.toggled.connect(self._on_settings_changed)

        for cb in (
            self.cb_autostart,
            self.cb_minimized,
            self.cb_close_tray,
            self.cb_auto_apply,
            self.cb_restore,
            self.cb_ppd,
        ):
            cl.addWidget(cb)

        self.lang_combo = QComboBox()
        for code, name in LANGUAGES.items():
            self.lang_combo.addItem(name, code)
        self.lang_combo.setCurrentIndex(self.lang_combo.findData(LANG))
        self.lang_combo.currentIndexChanged.connect(self._on_language)
        cl.addWidget(self.lang_combo)

        cl.addSpacing(8)
        self.settings_info = QLabel(
            f"Config: {CONFIG_FILE}\n"
            f"Autostart: {AUTOSTART_FILE}\n"
            f"Helper root: {HELPER_PATH}\n\n"
            "Notă: Larodium este un utilitar open-source independent (licență MIT),\n"
            "care folosește exclusiv interfețele publice sysfs/hwmon ale kernelului Linux."
        )
        self.settings_info.setObjectName("BrandSub")
        cl.addWidget(self.settings_info)

        mgr_row = QHBoxLayout()
        self.open_setup_btn = QPushButton("Manager instalare / dezinstalare (Larodium Setup)")
        self.open_setup_btn.setObjectName("ApplyBtn")
        self.open_setup_btn.clicked.connect(self._open_installer_gui)
        mgr_row.addWidget(self.open_setup_btn)
        mgr_row.addStretch()
        cl.addLayout(mgr_row)

        lay.addWidget(card)
        lay.addStretch()
        return page

    def _on_language(self):
        """Salvează limba și repornește aplicația."""
        self.cfg["language"] = self.lang_combo.currentData()
        self._save_config()
        self.tray.hide()
        os.execv(sys.executable, [sys.executable, SCRIPT_PATH])

    def _build_tray(self):
        self.tray = QSystemTrayIcon(app_icon(self._theme), self)
        self.tray.setToolTip(APP_NAME)

        menu = QMenu()
        open_act = QAction("Deschide Larodium", self)
        open_act.triggered.connect(self._restore_window)
        menu.addAction(open_act)
        menu.addSeparator()

        for key in ("eco", "balanced", "performance", "max"):
            act = QAction(f"Profil: {PROFILE_META[key]['label']}", self)
            act.triggered.connect(lambda _c, k=key: self.activate_profile(k, animate=True))
            menu.addAction(act)

        menu.addSeparator()
        quit_act = QAction("Ieșire completă", self)
        quit_act.triggered.connect(self._quit_app)
        menu.addAction(quit_act)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        # show() mereu: la login panoul poate porni după aplicație, iar Qt atașează iconița când apare
        self.tray.show()

    def _open_installer_gui(self):
        candidates = [
            Path(__file__).resolve().parent / "larodium_installer.py",
            INSTALLER_SCRIPT,
        ]
        target = next((p for p in candidates if p.exists()), None)
        if not target:
            self.feedback_lbl.setText("⚠ Nu am găsit larodium_installer.py. Extrage din nou arhiva Larodium.")
            return
        try:
            subprocess.Popen(
                [sys.executable, str(target)],
                cwd=str(target.parent),
                start_new_session=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self.feedback_lbl.setText("✓ Am deschis asistentul Larodium Setup.")
        except Exception as exc:
            self.feedback_lbl.setText(f"⚠ Nu am putut deschide Larodium Setup: {exc}")

    def _refresh_helper_status(self):
        if Path(HELPER_PATH).exists():
            self.helper_status_lbl.setText("● Helper sysfs: instalat")
        else:
            self.helper_status_lbl.setText("○ Helper lipsă (deschide Larodium Setup)")

    # ---------- Teme ----------

    def _apply_theme(self, theme_key: str, save: bool = True):
        if theme_key not in THEMES:
            return
        self._theme = theme_key
        self.btn_cobalt.blockSignals(True)
        self.btn_crimson.blockSignals(True)
        self.btn_cobalt.setChecked(theme_key == "cobalt")
        self.btn_crimson.setChecked(theme_key == "crimson")
        self.btn_cobalt.blockSignals(False)
        self.btn_crimson.blockSignals(False)

        self.setStyleSheet(build_qss(theme_key))
        self.brand_sub.setText(THEMES[theme_key]["subtitle"])
        self.brand_mark.set_theme(theme_key)
        self.hero.overlay.set_radius(THEMES[theme_key]["radius"])
        self.gauge.set_theme(theme_key)
        self.sparkline.set_theme(theme_key)

        icon = app_icon(theme_key)
        self.setWindowIcon(icon)
        self.tray.setIcon(icon)

        if save:
            self.cfg["theme"] = theme_key
            self._save_config()

    # ---------- Multi-GPU & Controale ----------

    def _on_gpu_changed(self, idx: int):
        if idx < 0 or idx >= len(self.gpus):
            return
        self.current_gpu = self.gpus[idx]
        self._prev_energy_uj = None
        self._prev_energy_ts = None
        self.sparkline.clear()

        self.cfg["last_gpu_slot"] = self.current_gpu.pci_slot
        self._save_config()

        saved_prof = self.cfg.get("profiles_by_gpu", {}).get(self.current_gpu.pci_slot, "balanced")
        if saved_prof in PROFILE_META:
            self._current_profile = saved_prof
            self._select_profile_button(saved_prof)

        self._populate_gpu_controls()
        self._update_telemetry()

    def _populate_gpu_controls(self):
        g = self.current_gpu
        if not g:
            self.driver_badge.setText("Fără GPU")
            self.hero_gpu_name.setText("Niciun GPU Intel/AMD detectat")
            self.intel_box.hide()
            self.amd_box.hide()
            return

        self.driver_badge.setText(f"● {g.kind} • {g.driver}")
        self.hero_gpu_name.setText(g.name)
        meta = PROFILE_META[self._current_profile]
        self.hero_profile_lbl.setText(f"Profil curent: {meta['label']} ({meta['desc']})")
        self.hero_profile_lbl.setStyleSheet(f"font-size: 13px; font-weight: 700; color: {meta['color']};")

        if g.vendor_key == "intel" and g.intel_min_file and g.intel_max_file:
            self.intel_box.show()
            self.amd_box.hide()
            self.tuning_title.setText(f"Tuning ({g.driver}) — {g.name}")
            self.tuning_hint.setText(
                f"Limite hardware: {g.rpn_mhz} – {g.rp0_mhz} MHz. Modificările se scriu direct în sysfs."
            )
            cur_min = read_int(g.intel_min_file) or g.rpn_mhz
            cur_max = read_int(g.intel_max_file) or g.rp0_mhz

            self.intel_min_slider.blockSignals(True)
            self.intel_max_slider.blockSignals(True)
            self.intel_min_slider.setRange(g.rpn_mhz, g.rp0_mhz)
            self.intel_max_slider.setRange(g.rpn_mhz, g.rp0_mhz)
            self.intel_min_slider.setValue(max(g.rpn_mhz, min(cur_min, g.rp0_mhz)))
            self.intel_max_slider.setValue(max(g.rpn_mhz, min(cur_max, g.rp0_mhz)))
            self.intel_min_slider.blockSignals(False)
            self.intel_max_slider.blockSignals(False)
            self.intel_min_lbl.setText(f"{self.intel_min_slider.value()} MHz")
            self.intel_max_lbl.setText(f"{self.intel_max_slider.value()} MHz")

        elif g.vendor_key == "amd":
            self.intel_box.hide()
            self.amd_box.show()
            self.tuning_title.setText(f"Tuning ({g.driver}) — {g.name}")
            dpm_now = read_text(g.dev_dir / "power_dpm_force_performance_level") or "auto"
            lvl = dpm_now if dpm_now in ("low", "auto", "high") else "auto"
            self.amd_dpm_combo.blockSignals(True)
            self.amd_dpm_combo.setCurrentIndex(max(0, self.amd_dpm_combo.findData(lvl)))
            self.amd_dpm_combo.blockSignals(False)

            if g.amd_cap_min_w is not None and g.amd_cap_max_w is not None:
                self.amd_cap_wrap.show()
                cur_cap_uw = read_int(g.hwmon_dir / "power1_cap") if g.hwmon_dir else None
                cur_cap_w = (cur_cap_uw // 1_000_000) if cur_cap_uw else (g.amd_cap_def_w or g.amd_cap_max_w)
                self.amd_cap_slider.blockSignals(True)
                self.amd_cap_slider.setRange(g.amd_cap_min_w, g.amd_cap_max_w)
                self.amd_cap_slider.setValue(max(g.amd_cap_min_w, min(cur_cap_w, g.amd_cap_max_w)))
                self.amd_cap_slider.blockSignals(False)
                self.amd_cap_lbl.setText(f"{self.amd_cap_slider.value()} W")
                self.tuning_hint.setText(
                    f"Limită putere: {g.amd_cap_min_w} – {g.amd_cap_max_w} W (prin interfața standard hwmon)."
                )
            else:
                self.amd_cap_wrap.hide()
                self.tuning_hint.setText(
                    "Acest GPU (tipic iGPU) nu expune power1_cap reglabil — poți controla modul DPM (Low / Auto / High)."
                )
        else:
            self.intel_box.hide()
            self.amd_box.hide()
            self.tuning_title.setText(f"Vizualizare — {g.name}")
            self.tuning_hint.setText("Driverul acestui GPU nu are controale sysfs configurate.")

    def _select_profile_button(self, key: str):
        for k, btn in self.profile_buttons.items():
            btn.blockSignals(True)
            btn.setChecked(k == key)
            btn.blockSignals(False)

    def _sync_sliders_to_profile(self, key: str):
        g = self.current_gpu
        if not g:
            return
        if g.vendor_key == "intel" and g.intel_min_file:
            span = max(0, g.rp0_mhz - g.rpn_mhz)
            if key == "eco":
                lo, hi = g.rpn_mhz, g.rpn_mhz + round(span * 0.45)
            elif key == "balanced":
                lo, hi = g.rpn_mhz, g.rp0_mhz
            elif key == "performance":
                lo, hi = g.rpn_mhz + round(span * 0.65), g.rp0_mhz
            else:
                lo, hi = g.rp0_mhz, g.rp0_mhz

            self.intel_min_slider.blockSignals(True)
            self.intel_max_slider.blockSignals(True)
            self.intel_min_slider.setValue(lo)
            self.intel_max_slider.setValue(hi)
            self.intel_min_slider.blockSignals(False)
            self.intel_max_slider.blockSignals(False)
            self.intel_min_lbl.setText(f"{lo} MHz")
            self.intel_max_lbl.setText(f"{hi} MHz")

        elif g.vendor_key == "amd":
            if key == "eco":
                lvl, cap = "low", g.amd_cap_min_w
            elif key == "balanced":
                lvl, cap = "auto", g.amd_cap_def_w
            elif key == "performance":
                lvl = "high"
                cap = min(g.amd_cap_max_w, round(g.amd_cap_def_w * 1.05)) if (g.amd_cap_max_w and g.amd_cap_def_w) else g.amd_cap_def_w
            else:
                lvl, cap = "high", g.amd_cap_max_w

            self.amd_dpm_combo.blockSignals(True)
            self.amd_dpm_combo.setCurrentIndex(max(0, self.amd_dpm_combo.findData(lvl)))
            self.amd_dpm_combo.blockSignals(False)
            if cap is not None and g.amd_cap_min_w is not None:
                self.amd_cap_slider.blockSignals(True)
                self.amd_cap_slider.setValue(max(g.amd_cap_min_w, min(cap, g.amd_cap_max_w)))
                self.amd_cap_slider.blockSignals(False)
                self.amd_cap_lbl.setText(f"{self.amd_cap_slider.value()} W")

    def activate_profile(self, key: str, animate: bool = True):
        if key not in PROFILE_META:
            return
        self._current_profile = key
        self._select_profile_button(key)
        meta = PROFILE_META[key]
        self.hero_profile_lbl.setText(f"Profil curent: {meta['label']} ({meta['desc']})")
        self.hero_profile_lbl.setStyleSheet(f"font-size: 13px; font-weight: 700; color: {meta['color']};")

        # Animația se declanșează STRICT la schimbarea profilurilor
        if animate:
            self.hero.overlay.trigger(meta["color"])

        if self.current_gpu:
            self.cfg.setdefault("profiles_by_gpu", {})[self.current_gpu.pci_slot] = key
            self._save_config()
            self._sync_sliders_to_profile(key)
            self._apply_profile_hardware(key)

    def _run_helper(self, args: list[str]) -> tuple[bool, str]:
        if not Path(HELPER_PATH).exists():
            return False, "Helper-ul /usr/local/bin/larodium-helper lipsește. Deschide Larodium Setup (Larodium-Installer.desktop)."
        try:
            res = subprocess.run(
                ["sudo", "-n", HELPER_PATH, *args],
                capture_output=True,
                text=True,
                timeout=3.0,
            )
            if res.returncode == 0:
                return True, ""
            return False, (res.stderr or res.stdout or "Eroare la executarea helper-ului.").strip()
        except Exception as exc:
            return False, str(exc)

    def _sync_power_profile(self, profile_key: str):
        if not self.cfg.get("sync_ppd", False) or not shutil.which("powerprofilesctl"):
            return
        ppd = PROFILE_META[profile_key]["ppd"]
        try:
            subprocess.Popen(
                ["powerprofilesctl", "set", ppd],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass

    def _apply_profile_hardware(self, key: str):
        g = self.current_gpu
        if not g:
            return
        if g.vendor_key == "intel" and g.intel_min_file:
            lo = self.intel_min_slider.value()
            hi = self.intel_max_slider.value()
            ok, err = self._run_helper(["intel", g.card, str(lo), str(hi)])
            msg = f"Aplicat {PROFILE_META[key]['label']} pe {g.card}: {lo}–{hi} MHz"
        elif g.vendor_key == "amd":
            lvl = self.amd_dpm_combo.currentData()
            cap = self.amd_cap_slider.value() if g.amd_cap_min_w is not None else -1
            ok, err = self._run_helper(["amd", g.card, lvl, str(cap)])
            extra = f", {cap} W" if cap >= 0 else ""
            msg = f"Aplicat {PROFILE_META[key]['label']} pe {g.card}: DPM={lvl}{extra}"
        else:
            ok, err = False, "GPU nesuportat pentru tuning."
            msg = err

        if ok:
            self._sync_power_profile(key)
            self.feedback_lbl.setText(f"✓ {msg}")
        else:
            self.feedback_lbl.setText(f"⚠ {err}")

    def _on_intel_slider(self):
        lo = self.intel_min_slider.value()
        hi = self.intel_max_slider.value()
        if lo > hi:
            if self.sender() is self.intel_min_slider:
                self.intel_max_slider.blockSignals(True)
                self.intel_max_slider.setValue(lo)
                self.intel_max_slider.blockSignals(False)
                hi = lo
            else:
                self.intel_min_slider.blockSignals(True)
                self.intel_min_slider.setValue(hi)
                self.intel_min_slider.blockSignals(False)
                lo = hi
        self.intel_min_lbl.setText(f"{lo} MHz")
        self.intel_max_lbl.setText(f"{hi} MHz")
        if self.cfg.get("auto_apply", True):
            self._debounce.start()

    def _on_amd_slider(self):
        self.amd_cap_lbl.setText(f"{self.amd_cap_slider.value()} W")
        if self.cfg.get("auto_apply", True):
            self._debounce.start()

    def _on_amd_change(self):
        if self.cfg.get("auto_apply", True):
            self._apply_manual_controls()

    def _flush_manual_apply(self):
        if self.cfg.get("auto_apply", True):
            self._debounce.stop()
            self._apply_manual_controls()

    def _apply_manual_controls(self):
        g = self.current_gpu
        if not g:
            return
        if g.vendor_key == "intel" and g.intel_min_file:
            lo = self.intel_min_slider.value()
            hi = self.intel_max_slider.value()
            ok, err = self._run_helper(["intel", g.card, str(lo), str(hi)])
            self.feedback_lbl.setText(f"✓ Limite aplicate: {lo}–{hi} MHz" if ok else f"⚠ {err}")
        elif g.vendor_key == "amd":
            lvl = self.amd_dpm_combo.currentData()
            cap = self.amd_cap_slider.value() if g.amd_cap_min_w is not None else -1
            ok, err = self._run_helper(["amd", g.card, lvl, str(cap)])
            extra = f", {cap} W" if cap >= 0 else ""
            self.feedback_lbl.setText(f"✓ Setări aplicate: DPM={lvl}{extra}" if ok else f"⚠ {err}")

    # ---------- Telemetrie live ----------

    def _update_telemetry(self):
        g = self.current_gpu
        if not g:
            return

        clock_mhz: Optional[int] = None
        max_clock_mhz = g.rp0_mhz if g.vendor_key == "intel" else 2800
        vram_mhz: Optional[int] = None
        watts: Optional[float] = None
        usage_pct: Optional[int] = None
        temp_c: Optional[float] = None

        if g.vendor_key == "intel":
            if g.intel_act_file:
                clock_mhz = read_int(g.intel_act_file)
            if (clock_mhz is None or clock_mhz == 0) and g.intel_cur_file:
                clock_mhz = read_int(g.intel_cur_file)
            lo = read_int(g.intel_min_file) if g.intel_min_file else None
            hi = read_int(g.intel_max_file) if g.intel_max_file else None
            self.hero_detail_lbl.setText(
                f"{g.card} • Interval activ: {lo or g.rpn_mhz}–{hi or g.rp0_mhz} MHz (max HW {g.rp0_mhz} MHz)"
            )

        elif g.vendor_key == "amd":
            if g.hwmon_dir:
                f1 = read_int(g.hwmon_dir / "freq1_input")
                if f1 is not None:
                    clock_mhz = f1 // 1_000_000
                f2 = read_int(g.hwmon_dir / "freq2_input")
                if f2 is not None:
                    vram_mhz = f2 // 1_000_000
            if clock_mhz is None:
                clock_mhz = read_amd_dpm_clock(g.dev_dir / "pp_dpm_sclk")
            if vram_mhz is None:
                vram_mhz = read_amd_dpm_clock(g.dev_dir / "pp_dpm_mclk")
            usage_pct = read_int(g.dev_dir / "gpu_busy_percent")
            dpm = read_text(g.dev_dir / "power_dpm_force_performance_level") or "auto"
            max_clock_mhz = 3200 if g.kind == "dGPU" else 2400
            self.hero_detail_lbl.setText(f"{g.card} • DPM: {dpm} • Slot PCI: {g.pci_slot}")

        if g.hwmon_dir:
            pwr_uw = read_int(g.hwmon_dir / "power1_average")
            if pwr_uw is None:
                pwr_uw = read_int(g.hwmon_dir / "power1_input")
            if pwr_uw is not None:
                watts = pwr_uw / 1_000_000.0
            else:
                e_uj = read_int(g.hwmon_dir / "energy1_input")
                now = time.monotonic()
                if e_uj is not None:
                    if self._prev_energy_uj is not None and self._prev_energy_ts is not None:
                        dt = now - self._prev_energy_ts
                        de = e_uj - self._prev_energy_uj
                        if dt > 0.2 and de >= 0:
                            watts = de / (dt * 1_000_000.0)
                    self._prev_energy_uj = e_uj
                    self._prev_energy_ts = now

            t_mc = read_int(g.hwmon_dir / "temp1_input")
            if t_mc is not None:
                temp_c = t_mc / 1000.0

        disp_clock = clock_mhz if clock_mhz is not None else 0
        self.gauge.set_reading(disp_clock, max_clock_mhz, "MHz LIVE")
        self.sparkline.push(float(disp_clock), float(max_clock_mhz))

        self.card_clock.set_data(
            f"{clock_mhz} MHz" if clock_mhz is not None else "—",
            f"VRAM: {vram_mhz} MHz" if vram_mhz is not None else f"Plafon HW: {max_clock_mhz} MHz",
        )
        self.card_power.set_data(
            f"{watts:.1f} W" if watts is not None else "—",
            "Consum live (hwmon)" if watts is not None else "Nedisponibil fără senzor",
        )
        self.card_usage.set_data(
            f"{usage_pct}%" if usage_pct is not None else "—",
            "gpu_busy_percent" if usage_pct is not None else "Driverul nu expune %",
        )
        self.card_temp.set_data(
            f"{temp_c:.0f} °C" if temp_c is not None else "—",
            "Senzor GPU (hwmon)" if temp_c is not None else "Fără senzor temp",
        )

    # ---------- Setări & Tray ----------

    def _on_settings_changed(self):
        self.cfg["autostart"] = self.cb_autostart.isChecked()
        self.cfg["start_minimized"] = self.cb_minimized.isChecked()
        self.cfg["close_to_tray"] = self.cb_close_tray.isChecked()
        self.cfg["auto_apply"] = self.cb_auto_apply.isChecked()
        self.cfg["restore_on_start"] = self.cb_restore.isChecked()
        self.cfg["sync_ppd"] = self.cb_ppd.isChecked()
        self._save_config()
        self._sync_autostart_file()
        self.feedback_lbl.setText("✓ Setări salvate.")

    def _on_tray_activated(self, reason):
        # Doar Trigger: la dublu-click vine și Trigger, iar fereastra s-ar deschide și închide imediat
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            if self.isVisible() and not self.isMinimized():
                self.hide()
            else:
                self._restore_window()

    def _restore_window(self):
        self.showNormal()
        self.activateWindow()
        self.raise_()

    def _quit_app(self):
        self._force_quit = True
        QApplication.quit()

    def closeEvent(self, event):
        if (
            not self._force_quit
            and self.cfg.get("close_to_tray", True)
            and QSystemTrayIcon.isSystemTrayAvailable()
        ):
            event.ignore()
            self.hide()
            if not self._notified_tray:
                self._notified_tray = True
                self.tray.showMessage(
                    APP_NAME,
                    tr("Larodium rulează în fundal. Click pe iconiță pentru a redeschide."),
                    QSystemTrayIcon.MessageIcon.Information,
                    2500,
                )
        else:
            event.accept()
            # quitOnLastWindowClosed este oprit, deci trebuie să ieșim explicit
            if not self._force_quit:
                QApplication.quit()


# --------------------- O singură instanță ---------------------


def acquire_instance_lock(lock_path: str) -> Optional[int]:
    """Întoarce descriptorul blocat sau None dacă Larodium rulează deja.

    flock este eliberat automat de kernel la închiderea procesului (și la crash).
    """
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        return None
    return fd


def notify_running_instance(socket_path: str, message: str) -> bool:
    for _ in range(20):  # prima instanță poate fi încă în curs de pornire
        sock = QLocalSocket()
        sock.connectToServer(socket_path)
        if sock.waitForConnected(250):
            sock.write((message + "\n").encode())
            sock.waitForBytesWritten(1000)
            sock.disconnectFromServer()
            return True
        time.sleep(0.25)
    return False


def listen_for_instances(server: QLocalServer, win: MainWindow):
    def on_connection():
        # Citire simplă, fără callback-uri legate de socket (acestea pot crăpa la porniri simultane)
        while server.hasPendingConnections():
            conn = server.nextPendingConnection()
            if not conn.bytesAvailable():
                conn.waitForReadyRead(500)
            parts = bytes(conn.readAll()).decode(errors="ignore").split()
            conn.close()
            conn.deleteLater()
            if parts and parts[0] == "show":
                if len(parts) > 1:  # permite aducerea ferestrei în față pe Wayland
                    os.environ["XDG_ACTIVATION_TOKEN"] = parts[1]
                win._restore_window()

    server.newConnection.connect(on_connection)


def main() -> int:
    start_minimized = "--minimized" in sys.argv
    token = os.environ.get("XDG_ACTIVATION_TOKEN", "")
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    # Leagă fereastra de larodium.desktop, altfel pe Wayland nu apare logoul în bara de aplicații
    app.setDesktopFileName("larodium")
    app.setStyle("Fusion")
    app.setQuitOnLastWindowClosed(False)

    runtime = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.RuntimeLocation) or tempfile.gettempdir()
    base = os.path.join(runtime, f"larodium-{os.getuid()}")
    lock_fd = acquire_instance_lock(base + ".lock")
    if lock_fd is None:
        if not start_minimized:
            notify_running_instance(base + ".sock", f"show {token}".strip())
        return 0

    server = QLocalServer(app)
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    QLocalServer.removeServer(base + ".sock")
    server.listen(base + ".sock")

    win = MainWindow(start_minimized=start_minimized)
    listen_for_instances(server, win)
    if not start_minimized:
        win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
