<div align="center">

<img src="larodium-icon.png" alt="Logo Larodium" width="128">

# Larodium

**Placa ta video AMD sau Intel, la vedere și sub control, pe Linux.**

![Versiune](https://img.shields.io/badge/versiune-1.3.0-19A3FF)
![Licență MIT](https://img.shields.io/badge/licen%C8%9B%C4%83-MIT-00E676)
![Linux](https://img.shields.io/badge/platform%C4%83-Linux-333333?logo=linux&logoColor=white)
![PyQt6](https://img.shields.io/badge/GUI-PyQt6-41CD52?logo=qt&logoColor=white)
![GPU](https://img.shields.io/badge/GPU-AMD%20%7C%20Intel-E63946)

[Ce face](#-ce-face) • [Instalare](#-instalare) • [Profiluri](#-profiluri) • [Siguranță](#-cum-funcționează-și-siguranță) • [Probleme frecvente](#-probleme-frecvente)

<img src="docs/dashboard-cobalt.png" alt="Panoul principal, tema Cobalt" width="820">

<sub>Capturi din aplicație cu valori demonstrative.</sub>

</div>

---

## ✨ Ce face

- 📊 **Telemetrie live:** frecvență, consum, utilizare și temperatură, cu grafic în timp real.
- ⚡ **4 profiluri cu un click:** Eco, Balanced, Performance și Max.
- 🎛️ **Reglaje manuale:** limită de putere și mod DPM pe AMD, frecvență minimă și maximă pe Intel.
- 🖥️ **Mai multe plăci video:** alegi din listă placa pe care o controlezi.
- 🎨 **Două teme:** Cobalt (albastru) și Crimson (roșu).
- 🔔 **Stă în tray:** schimbi profilul fără să deschizi fereastra, într-o singură instanță.
- 🚀 **Pornire automată** la login și restaurarea ultimului profil.
- 🧩 **Installer grafic**, cu dezinstalare completă.

<div align="center">
<img src="docs/tuning-crimson.png" alt="Pagina Tuning, tema Crimson" width="820">
</div>

## 🧠 Compatibilitate

| Placă | Driver | Ce poți regla | Ce poți vedea |
|---|---|---|---|
| AMD Radeon | `amdgpu` | mod DPM, limită de putere* | frecvență GPU și VRAM, consum, utilizare, temperatură |
| Intel | `i915`, `xe` | frecvență minimă și maximă | frecvență; consum și temperatură* |

\* Doar dacă placa și driverul expun senzorul sau reglajul respectiv. Plăcile integrate oferă de obicei mai puține date.

> **NVIDIA nu este suportată.** Aceste plăci sunt ignorate intenționat.

## 📦 Instalare

Descarcă proiectul (**Code → Download ZIP**), extrage arhiva și deschide folderul.

### Varianta grafică

Dublu-click pe `Larodium-Installer.desktop`. Dacă sistemul nu îl deschide, rulează:

```bash
bash install-gui.sh
```

### Varianta din terminal

Pe Arch Linux instalează întâi dependențele:

```bash
sudo pacman -S --needed python-pyqt6 pciutils
bash install.sh
```

După instalare găsești **Larodium** în meniul de aplicații.

**Cerințe:** Python 3, PyQt6, `pciutils`, `sudo`. Recomandat: Polkit (`pkexec`). Opțional: `powerprofilesctl`, pentru sincronizarea profilului de energie.

## ⚡ Profiluri

| Profil | AMD | Intel |
|---|---|---|
| 🟢 **Eco** | DPM `low`, limită de putere minimă | frecvență maximă redusă la circa 45% din interval |
| ⚪ **Balanced** | DPM `auto`, limită implicită | tot intervalul hardware |
| 🔴 **Performance** | DPM `high`, limită +5% (cât permite placa) | frecvență minimă ridicată la circa 65% din interval |
| 🟣 **Max** | DPM `high`, limită de putere maximă | frecvență fixată la maxim |

## 🔐 Cum funcționează și siguranță

Aplicația rulează ca utilizator normal și citește datele din `sysfs`. Pentru modificări folosește un singur script cu drepturi de root, `/usr/local/bin/larodium-helper`, care:

- acceptă doar plăci cu driver `amdgpu`, `i915` sau `xe`;
- ține valorile în limitele raportate de driver;
- este permis printr-o regulă `sudoers` limitată la acest fișier (`/etc/sudoers.d/larodium`).

Regula nu cere parolă, deci orice program pornit de utilizatorul tău poate apela helperul.

> ⚠️ Modificarea frecvențelor și a limitei de putere se face pe propria răspundere. O repornire readuce valorile implicite, dacă aplicația nu pornește automat și nu reaplică profilul.

## 🩺 Probleme frecvente

| Problemă | Soluție |
|---|---|
| Logoul nu apare în meniu | Ieși din sesiune și intră din nou. |
| Nu există iconiță în tray pe GNOME | Instalează extensia *AppIndicator and KStatusNotifierItem Support*. |
| Apare „Helper lipsă” | Deschide din nou installerul și reinstalează. |
| Dublu-click pe installer nu face nimic | Rulează `bash install-gui.sh`. |

## 🗑️ Dezinstalare

Din aplicație: **Setări → Manager instalare / dezinstalare → Dezinstalează**. Din terminal: `bash uninstall.sh`.

## 🗂️ Structura proiectului

| Fișier | Rol |
|---|---|
| `larodium.py` | aplicația principală |
| `larodium-helper` | scrierile validate în `sysfs` (root) |
| `larodium_installer.py` | installerul grafic |
| `larodium_root_action.sh` | pașii privilegiați ai instalării |
| `install-gui.sh`, `install.sh`, `uninstall.sh` | scripturi de instalare și dezinstalare |

## 🤝 Contribuții

Ai găsit o eroare sau ai o idee? Deschide un **Issue**. Pentru probleme hardware, atașează distribuția și rezultatul comenzii:

```bash
lspci -k | grep -A3 -Ei 'vga|3d|display'
```

## 📄 Licență

Codul Larodium este distribuit sub [licența MIT](LICENSE). Interfața folosește [PyQt6](https://www.riverbankcomputing.com/software/pyqt/), instalat separat și disponibil sub GPL v3 sau licență comercială.

Larodium este un proiect independent, neafiliat cu Intel sau AMD. Numele produselor aparțin proprietarilor lor.
