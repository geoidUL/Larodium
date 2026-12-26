<div align="center">

<img src="larodium-icon.png" alt="Larodium Logo" width="128">

# Larodium

**Your AMD or Intel GPU, visible and under control on Linux.**

![Version](https://img.shields.io/badge/version-1.3.0-19A3FF)
![MIT License](https://img.shields.io/badge/license-MIT-00E676)
![Linux](https://img.shields.io/badge/platform-Linux-333333?logo=linux&logoColor=white)
![PyQt6](https://img.shields.io/badge/GUI-PyQt6-41CD52?logo=qt&logoColor=white)
![GPU](https://img.shields.io/badge/GPU-AMD%20%7C%20Intel-E63946)

[Features](#-features) • [Installation](#-installation) • [Profiles](#-profiles) • [Safety](#-how-it-works-and-safety) • [Common Issues](#-common-issues)

<img src="docs/dashboard-cobalt.png" alt="Main dashboard, Cobalt theme" width="820">

<sub>App screenshots with sample values.</sub>

</div>

---

## ✨ Features

- 📊 **Live telemetry:** clock speed, power draw, utilization, and temperature, with a real-time graph.
- ⚡ **4 one-click profiles:** Eco, Balanced, Performance, and Max.
- 🎛️ **Manual tuning:** power limit and DPM mode on AMD; minimum and maximum clock speeds on Intel.
- 🖥️ **Multiple GPUs:** pick the GPU you want to control from a list.
- 🎨 **Two themes:** Cobalt (blue) and Crimson (red).
- 🔔 **Lives in the system tray:** switch profiles without opening the window, running as a single instance.
- 🚀 **Auto-start** at login and restore the last used profile.
- 🧩 **Graphical installer**, with full uninstallation.

<div align="center">
<img src="docs/tuning-crimson.png" alt="Tuning page, Crimson theme" width="820">
</div>

## 🧠 Compatibility

| GPU | Driver | What You Can Tune | What You Can Monitor |
|---|---|---|---|
| AMD Radeon | `amdgpu` | DPM mode, power limit* | GPU and VRAM clock speeds, power draw, utilization, temperature |
| Intel | `i915`, `xe` | minimum and maximum clock speeds | clock speed; power draw and temperature* |

\* Only if the GPU and driver expose that sensor or control. Integrated GPUs usually provide fewer metrics.

> **NVIDIA is not supported.** These GPUs are intentionally ignored.

## 📦 Installation

Download the project (**Code → Download ZIP**), extract the archive, and open the folder.

### Graphical Installer

Double-click `Larodium-Installer.desktop`. If your system doesn't open it, run:

```bash
bash install-gui.sh
```

### From the Terminal

On Arch Linux, install the dependencies first:

```bash
sudo pacman -S --needed python-pyqt6 pciutils
bash install.sh
```

After installation, you will find **Larodium** in your application menu.

**Requirements:** Python 3, PyQt6, `pciutils`, `sudo`. Recommended: Polkit (`pkexec`). Optional: `powerprofilesctl`, for power profile syncing.

## ⚡ Profiles

| Profile | AMD | Intel |
|---|---|---|
| 🟢 **Eco** | DPM `low`, minimum power limit | max clock reduced to about 45% of the range |
| ⚪ **Balanced** | DPM `auto`, default power limit | full hardware clock range |
| 🔴 **Performance** | DPM `high`, +5% power limit (up to the card's limit) | min clock raised to about 65% of the range |
| 🟣 **Max** | DPM `high`, maximum power limit | clock locked to maximum |

## 🔐 How It Works and Safety

The app runs as a regular user and reads data from `sysfs`. To apply changes, it uses a single root-privileged script, `/usr/local/bin/larodium-helper`, which:

- only accepts GPUs using the `amdgpu`, `i915`, or `xe` driver;
- keeps all values within the limits reported by the driver;
- is allowed via a `sudoers` rule restricted to this file (`/etc/sudoers.d/larodium`).

The rule does not require a password, so any program launched by your user can invoke the helper.

> ⚠️ Changing clock speeds and power limits is done at your own risk. Rebooting restores default values unless the app starts automatically and reapplies the profile.

## 🩺 Common Issues

| Issue | Solution |
|---|---|
| The logo doesn't appear in the menu | Log out and log back in. |
| No tray icon on GNOME | Install the *AppIndicator and KStatusNotifierItem Support* extension. |
| "Missing helper" appears | Reopen the installer and reinstall. |
| Double-clicking the installer does nothing | Run `bash install-gui.sh`. |

## 🗑️ Uninstallation

From the app: **Settings → Install / Uninstall Manager → Uninstall**. From the terminal: `bash uninstall.sh`.

## 🗂️ Project Structure

| File | Purpose |
|---|---|
| `larodium.py` | main application |
| `larodium-helper` | validated writes to `sysfs` (root) |
| `larodium_installer.py` | graphical installer |
| `larodium_root_action.sh` | privileged installation steps |
| `install-gui.sh`, `install.sh`, `uninstall.sh` | install and uninstall scripts |

## 🤝 Contributing

Found a bug or have an idea? Open an **Issue**. For hardware-related problems, please include your distro and the output of:

```bash
lspci -k | grep -A3 -Ei 'vga|3d|display'
```

## 📄 License

Larodium's code is distributed under the [MIT License](LICENSE). The interface uses [PyQt6](https://www.riverbankcomputing.com/software/pyqt/), installed separately and available under GPL v3 or a commercial license.

Larodium is an independent project, unaffiliated with Intel or AMD. Product names belong to their respective owners.
