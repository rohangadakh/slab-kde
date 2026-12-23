<div align="center">

<img src="previews/showcase/logo.png" alt="Slab logo" width="520" />

# Slab KDE v1.2.4

**Neo-Brutalist KDE Plasma 6 suite in Warm Risograph Light and Warm Obsidian Dark.**

[![CI Verify](https://github.com/rohangadakh/slab-kde/actions/workflows/verify.yml/badge.svg)](https://github.com/rohangadakh/slab-kde/actions/workflows/verify.yml)
[![Release v1.2.4](https://img.shields.io/badge/release-v1.2.4-F2B13C?style=flat-square)](https://github.com/rohangadakh/slab-kde/releases)
[![KDE Plasma 6.2+ (Wayland)](https://img.shields.io/badge/KDE_Plasma-6.2%2B_%28Wayland%29-8DB4FF?style=flat-square)](https://kde.org/plasma-desktop/)
[![License: GPL-3.0 / CC-BY-SA-4.0](https://img.shields.io/badge/license-GPL--3.0_%2F_CC--BY--SA--4.0-1C1B19?style=flat-square)](https://github.com/rohangadakh/slab-kde/blob/main/LICENSE)

</div>

## Showcase

Widgets, Desktop, Control Center, Konsole, and Dolphin in both finishes:

| Slab Dark | Slab Light |
| :---: | :---: |
| **Widgets, Desktop & Control Center**<br>![Slab Dark widgets, desktop and Control Center](previews/showcase/dark-theme/widgets-desktop-control-center-dark.png) | **Widgets, Desktop & Control Center**<br>![Slab Light widgets, desktop and Control Center](previews/showcase/light-theme/widgets-desktop-control-center-light.png) |
| **Konsole & Dolphin**<br>![Slab Dark Konsole and Dolphin](previews/showcase/dark-theme/konsole-dolphin-dark.png) | **Konsole & Dolphin**<br>![Slab Light Konsole and Dolphin](previews/showcase/light-theme/konsole-dolphin-light.png) |

## Quick Start

```bash
git clone https://github.com/rohangadakh/slab-kde.git
cd slab-kde
./install.sh
```

### Optional Extras

| Flag&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | What it adds |
| :--- | :--- |
| `--with-extras` | Kate, Kitty, and Alacritty color themes |
| `--with-gtk-css` | Opt-in GTK3/GTK4 `gtk.css` Neo-Brutalist framed override (backs up your existing `gtk.css`) |
| `--with-sddm` | Opt-in SDDM login screen install (prompts for `sudo`) |

<details>
<summary><strong>Note about SDDM</strong></summary>

(optional, skipped by default)

- **Fedora 45:** Typically uses `plasmalogin` instead of SDDM, so `install.sh` skips it when `sddm` is not installed.
- **Debian 13 / SDDM:** Run `./install.sh --dark --with-sddm` or `--light --with-sddm` to install both variants and write `/etc/sddm.conf.d/10-slab.conf`.
- **Manual upgrades:** Delete `/etc/sddm.conf.d/slab-light.conf` if present (`install.sh` backs it up and removes it).
- **Touchscreens:** Set `AutoFocusPassword=false` under `[General]` in `/usr/share/sddm/themes/slab-{light,dark}/theme.conf` (default `true`).
- **Fallback to Breeze:** Install `sddm`, `sddm-greeter-qt6`, and the Qt6/QML packages listed in Compatibility Matrix.

</details>

## Index

- [Showcase](#showcase)
- [Quick Start](#quick-start)
- [Full Light and Dark Gallery](#full-light-and-dark-gallery)
- [Installation](#installation)
- [Chrome Themes](#chrome-themes)
- [Compatibility Matrix](#compatibility-matrix)
- [Complete v1.2.4 Stack](#complete-v124-stack)
- [Slab Dark and Instant Light/Dark Toggle](#slab-dark-and-instant-lightdark-toggle)
- [Licenses and Third-Party Assets](#licenses-and-third-party-assets)
- [FAQ](#faq)
- [Deterministic Build, Verification, and Local Packaging](#deterministic-build-verification-and-local-packaging)

<a id="full-light-and-dark-gallery"></a>
<details open>
<summary><strong>Full Light and Dark Gallery</strong></summary>

| Slab Dark | Slab Light |
| :---: | :---: |
| **Dashboard**<br>![Slab Dark dashboard](previews/showcase/dark-theme/dashboard-dark.png) | **Dashboard**<br>![Slab Light dashboard](previews/showcase/light-theme/dashboard-light.png) |
| **Desktop**<br>![Slab Dark desktop](previews/showcase/dark-theme/desktop.png) | **Desktop**<br>![Slab Light desktop](previews/showcase/light-theme/desktop-light.png) |
| **Kickoff**<br>![Slab Dark Kickoff](previews/showcase/dark-theme/kickoff-dark.png) | **Kickoff**<br>![Slab Light Kickoff](previews/showcase/light-theme/kickoff-light.png) |
| **KRunner**<br>![Slab Dark KRunner](previews/showcase/dark-theme/krunner-dark.png) | **KRunner**<br>![Slab Light KRunner](previews/showcase/light-theme/krunner-light.png) |
| **Control Center**<br>![Slab Dark Control Center](previews/showcase/dark-theme/control-center-dark.png) | **Control Center**<br>![Slab Light Control Center](previews/showcase/light-theme/control-center-light.png) |
| **Notification**<br>![Slab Dark notification](previews/showcase/dark-theme/notification-dark.png) | **Notification**<br>![Slab Light notification](previews/showcase/light-theme/notification-light.png) |
| **Media Player**<br>![Slab Dark media player](previews/showcase/dark-theme/media-player-dark.png) | **Media Player**<br>![Slab Light media player](previews/showcase/light-theme/media-player-light.png) |
| **Weather**<br>![Slab Dark weather](previews/showcase/dark-theme/weather-dark.png) | **Weather**<br>![Slab Light weather](previews/showcase/light-theme/weather-light.png) |
| **Stopwatch**<br>![Slab Dark stopwatch](previews/showcase/dark-theme/stopwatch-dark.png) | **Stopwatch**<br>![Slab Light stopwatch](previews/showcase/light-theme/stopwatch-light.png) |
| **Konsole**<br>![Slab Dark Konsole](previews/showcase/dark-theme/konsole-dark.png) | **Konsole**<br>![Slab Light Konsole](previews/showcase/light-theme/konsole-light.png) |
| **Dolphin**<br>![Slab Dark Dolphin](previews/showcase/dark-theme/dolphin-dark.png) | **Dolphin**<br>![Slab Light Dolphin](previews/showcase/light-theme/dolphin-light.png) |

</details>

<a id="installation"></a>
<details>
<summary><strong>Installation</strong></summary>

### Quick Install

Recommended for most users:

```bash
./install.sh
```

Running bare `./install.sh` installs both Light and Dark packages, copies bundled Plus Jakarta Sans and JetBrains Mono fonts and refreshes `fc-cache`, saves an immutable pre-Slab backup snapshot under `~/.local/state/slab-light/backups/baseline/`, lets you choose Light or Dark in interactive terminals (defaults to Light in non-interactive runs), applies the theme with Breeze cursors (`Breeze_Light` for Light, `breeze_cursors` for Dark), replaces your primary-screen top and bottom panels with the Slab top bar and floating centered dock, and auto-detects Kvantum when `kvantummanager` is available.

Optional flags: `--keep-layout` keeps your existing Plasma panels untouched, `--no-apply` copies files only without changing the active session, `--light` or `--dark` selects a variant non-interactively.

Or extract `slab-light-v1.2.4-complete.tar.gz` and run `./install.sh` from inside it.

If updated fonts do not appear right away, reopen open apps or log out and back in.

### Full Extras Install

```bash
./install.sh --with-extras --with-gtk-css --with-sddm
```

### Custom Flag Combos

Preview every action without touching disk:

```bash
./install.sh --dry-run
```

Apply Slab Dark non-interactively:

```bash
./install.sh --dark
```

Keep your existing Plasma panels:

```bash
./install.sh --keep-layout
```

Copy theme files only without touching your live session:

```bash
./install.sh --no-apply
```

Extras and the GTK override:

```bash
./install.sh --with-extras --with-gtk-css
```

Install or refresh the SDDM login screen alongside the theme:

```bash
./install.sh --with-sddm
```

### KDE Store Standalone `cat121` Global Themes

The standalone Global Theme archives (`slab-light-cat121-global-theme.tar.gz` for [Light on KDE Store](https://www.opendesktop.org/p/2384881) and `slab-dark-cat121-global-theme.tar.gz` for [Dark on KDE Store](https://www.opendesktop.org/p/2384864/)) contain **only** the `org.kde.slab-light` or `org.kde.slab-dark` Look-and-Feel package. They deliberately do **not** force a widget style, so they stay safe on machines without Kvantum. Companion packages:

| Category | Light Archive | Dark Archive |
| :--- | :--- | :--- |
| 112 - Color Schemes | `slab-light-cat112-color-scheme.tar.gz` (`SlabLight.colors`) | `slab-dark-cat112-color-scheme.tar.gz` (`SlabDark.colors`) |
| 104 - Plasma Styles | `slab-light-cat104-plasma-style.tar.gz` (`slab-light`) | `slab-dark-cat104-plasma-style.tar.gz` (`slab-dark`) |
| 114 - Window Decorations | `slab-light-cat114-aurorae.tar.gz` (`slab-light`) | `slab-dark-cat114-aurorae.tar.gz` (`slab-dark`) |
| SDDM Login Screens | `slab-light-sddm-theme.tar.gz` (`slab-light`) | `slab-dark-sddm-theme.tar.gz` (`slab-dark`) |
| Extras Bundle | `slab-light-extras-bundle.tar.gz` (includes Light and Dark extras, Breeze cursors by default) | Included in shared bundle |
| Kvantum | Optional `SlabLight` theme (auto-detected by `install.sh`) | Optional `SlabDark` theme (auto-detected by `install.sh`) |

### Installer Options

- `--light` - Selects and applies Slab Light (non-interactive default).
- `--dark` - Selects and applies Slab Dark.
- `--dry-run` - Previews every planned backup, copy, and KDE CLI command without modifying disk.
- `--prefix <dir>` - Installs to a custom XDG data directory (defaults to `${XDG_DATA_HOME:-$HOME/.local/share}`).
- `--keep-layout` - Keeps your existing Plasma panels untouched instead of rebuilding them (`--no-layout` is an alias).
- `--no-apply` - Copies files only without changing the active Plasma session.
- `--no-sddm-theme` - Default: skips system-wide SDDM installation (100% zero-`sudo`).
- `--with-sddm` - Explicit opt-in: installs SDDM themes and configures `/etc/sddm.conf.d/10-slab.conf` (prompts for `sudo`).
- `--no-extras` - Skips Konsole profile and Fastfetch config.
- `--no-fonts` - Skips font availability checks (`Plus Jakarta Sans`, `JetBrains Mono`).
- `--with-extras` - Also installs Kate, Kitty, and Alacritty themes.
- `--with-gtk-css` - Opt-in GTK3/GTK4 Neo-Brutalist framed override (backs up existing `gtk.css`).

Every run creates a timestamped config snapshot + `manifest.json` under `${XDG_STATE_HOME:-$HOME/.local/state}/slab-light/backups/` and preserves an immutable `baseline/` snapshot on first install.

### Uninstall

To remove Slab files, clean legacy cursor/config entries, restore your previous pre-Slab layout backup, and restart Plasma Shell without needing a reboot:

```bash
./uninstall.sh
```

If no baseline backup exists, `./uninstall.sh` cleans stale Slab keys in `kdeglobals`, `kcminputrc`, and `plasma-org.kde.plasma.desktop-appletsrc`, resets to Breeze (`plasma-apply-lookandfeel -a org.kde.breeze.desktop --resetLayout`), and restarts `plasma-plasmashell.service`.

> **Keeping Slab Planner data:** back up `~/.local/share/slab-light/tasks.json` and `events.json` before uninstalling if you want to keep your tasks.

</details>

<a id="chrome-themes"></a>
<details>
<summary><strong>Chrome Themes</strong></summary>

Matching Manifest V3 themes for Google Chrome and Chromium ship in `extras/`:

- **Slab Light (`extras/chrome-slab-light/`):** v1.2.4, warm paper `#FBF7F0` toolbar and new-tab background, Hero Yellow `#FFE066` active window frame, crisp ink `#1C1B19` text, white omnibox.
- **Slab Dark (`extras/chrome-slab-dark/`):** v1.2.4, warm obsidian `#181715` toolbar and new-tab background, Hero Yellow `#FFE066` active window frame, chalk `#F4EFE6` text, `#24221F` omnibox.

Install steps:

1. Open `chrome://extensions` in a new tab.
2. Enable **Developer mode** (top-right toggle).
3. Click **Load unpacked** and select `extras/chrome-slab-light` (Light) or `extras/chrome-slab-dark` (Dark).
4. Optional: right-click the tab strip and enable **Use system title bar and borders** to frame the browser window with the Slab Aurorae v2 border.

</details>

<a id="compatibility-matrix"></a>
<details>
<summary><strong>Compatibility Matrix</strong></summary>

| Platform | Status | Notes |
| :--- | :--- | :--- |
| **KDE Plasma 6.8.1 · Wayland (Fedora 45 KDE)** | **Verified** | Primary live desktop development and verification target for every release gate. |
| KDE Plasma 6.2+ (Qt 6.7+) | Supported | Core theme packages and widgets require Plasma 6.2+ and Qt 6.7+ (per-corner radii in QML). Plasma 5 is blocked cleanly upfront by `install.sh`. |
| X11 session | Partial | Designed for Plasma 6 Wayland. On X11, colors, Kvantum, Aurorae, icons, Dynamic Island, Control Center, and widgets work, while the full-screen Slab Hub overlay requires Wayland layer-shell (`layer-shell-qt`). |
| Fedora | Supported | Live-verified with `dnf` font install guidance in the installer. |
| Arch / CachyOS / EndeavourOS | Tested offline/sandboxed | `pacman` font install guidance and distro Kickoff icon gate. |
| openSUSE | Tested offline/sandboxed | Distro Kickoff icon gate. |
| Debian / Kubuntu | Tested offline/sandboxed | `apt` font install guidance and Plasma 5 guard for Kubuntu 24.04 LTS. On Debian 13 (Plasma 6.3), ensure Qt6/QML runtime modules are installed for Slab widgets: `layer-shell-qt` / `qml6-module-org-kde-layershell` (Slab Hub overlay), `qml6-module-org-kde-plasma-plasma5support`, `qml6-module-org-kde-notificationmanager`, `qml6-module-org-kde-bluezqt`, `qml6-module-org-kde-networkmanagement`, `qml6-module-org-kde-kirigami`, `qml6-module-org-kde-kcmutils`, `qml6-module-org-kde-taskmanager`, plus `qdbus6`/`qdbus-qt6`/`qdbus` and Plasma private modules (`battery`, `brightnesscontrolplugin`, `keyboardindicator`, `mpris`, `sessions`, `volume`); also install `sddm` / `sddm-greeter-qt6` if using the optional SDDM theme. |
| Fedora Kinoite / Bazzite / SteamOS | User-space supported | Default `./install.sh` works with read-only `/usr`. `--with-sddm` detects read-only `/usr` and skips cleanly. |

</details>

<a id="complete-v124-stack"></a>
<details>
<summary><strong>Complete v1.2.4 Stack</strong></summary>

Four core desktop widgets ship with Slab Hub Widgets: Flip Clock, Desk Notepad, Vinyl Player, and Stopwatch.

- **Global Themes (`org.kde.slab-light` / `org.kde.slab-dark`):** Self-contained `Plasma/LookAndFeel` packages with Neo-Brutalist Boot Splash (`Splash.qml`), multi-monitor Lock Screen (`LockScreen.qml` + Bento flip clock + Caps Lock badge + power actions), On-Screen Display (`Osd.qml`), bundled `1.5px` Hugeicons SVGs, Breeze cursor defaults, and System Settings previews (`preview.png`, `fullscreenpreview.jpg`).
- **Opt-In Qt6 SDDM Login Screens (`dist/sddm/slab-light` / `dist/sddm/slab-dark`):** Visual twin of the Lock Screen with user switcher, session selector, keyboard layout pill, and power controls (`./install.sh --with-sddm`).
- **Plasma 6 Desktop & Widgets:**
  - `slab-light` and `slab-dark` Plasma Styles + `SlabLight.colors` / `SlabDark.colors` + `SlabLight` / `SlabDark` Kvantum themes
  - Aurorae v2 Window Decorations (`decoration.svg` + 10-button x 8-state SVG matrix) + KWin TabBox + `slab-krunner-pos` + `slab-window-gaps`
  - `org.kde.slab.island` (`Slab Strip` `384x282` Dynamic Island + calendar reminders), `org.kde.slab.deck` (`Slab Deck` `376x374` Control Center), `org.kde.slab.pager` (`Slab Pager`), and `org.kde.slab.hub` (`Slab Hub` — quick overview/launcher overlay toggled via `Meta+Shift+D` or its `30x30` top-bar chip, plus the Desktop Widgets manager tab)
- **Terminal, Editor & Browser Extras (`extras/`):**
  - **Fastfetch:** `extras/fastfetch/slab-light.jsonc` and `extras/fastfetch/slab-dark.jsonc`
  - **Konsole:** `dist/konsole/SlabLight.colorscheme` / `SlabDark.colorscheme` + `extras/konsole/Slab Light.profile` / `Slab Dark.profile`
  - **Chrome / Chromium (MV3):** `extras/chrome-slab-light/` and `extras/chrome-slab-dark/` (see [Chrome Themes](#chrome-themes))
  - **Kate / Kitty / Alacritty / Opt-In GTK CSS**

</details>

<a id="slab-dark-and-instant-lightdark-toggle"></a>
<details>
<summary><strong>Slab Dark and Instant Light/Dark Toggle</strong></summary>

Slab Dark (`slab-dark`) ships alongside Slab Light: `SlabDark.colors`, `SlabDark` Kvantum, `slab-dark` Plasma Style and Aurorae (Hero Yellow `#FFE066` titlebar), `slab-icons-dark`, Slab Editorial 4K and Studio Dark wallpapers, `org.kde.slab-dark` Global Theme (Splash, Lock Screen, OSD), opt-in `slab-dark` SDDM, and dark Konsole/Fastfetch/Chrome extras. All variants are generated from `design/tokens.json`.

Flip the whole desktop instantly with the Sun/Moon chip in the Control Center (Slab Deck) header, or from any terminal:

```bash
python3 ~/.local/share/slab-light/scripts/slab_theme_mode.py toggle
python3 ~/.local/share/slab-light/scripts/slab_theme_mode.py set dark
python3 ~/.local/share/slab-light/scripts/slab_theme_mode.py get
```

Switching is atomic and non-destructive: no plasmashell restart, no panel or dock-pin changes, cursor theme syncs to `breeze_cursors` (Dark) or `Breeze_Light` (Light) when available, and your wallpaper is only swapped when it is currently a Slab wallpaper (Slab Editorial 4K default alongside Studio variants).

</details>

<a id="licenses-and-third-party-assets"></a>
<details>
<summary><strong>Licenses and Third-Party Assets</strong></summary>

The project is licensed under **GPL-3.0-or-later**. See the root [LICENSE](LICENSE).

| Asset | License | License Text |
| :--- | :--- | :--- |
| Theme code, QML, generators, scripts | GPL-3.0-or-later | [LICENSES/GPL-3.0-or-later.txt](LICENSES/GPL-3.0-or-later.txt) |
| Original Slab wallpapers | CC-BY-SA-4.0 | [LICENSES/CC-BY-SA-4.0.txt](LICENSES/CC-BY-SA-4.0.txt) |
| Hugeicons Free Icons subset (`assets/hugeicons_subset.json`) | MIT | [LICENSES/MIT-Hugeicons.txt](LICENSES/MIT-Hugeicons.txt) |
| Plus Jakarta Sans | OFL-1.1 | [LICENSES/OFL-PlusJakartaSans.txt](LICENSES/OFL-PlusJakartaSans.txt) |
| JetBrains Mono | OFL-1.1 | [LICENSES/OFL-JetBrainsMono.txt](LICENSES/OFL-JetBrainsMono.txt) |

Fedora and the Infinity design logo are trademarks of Red Hat, Inc., included solely as an optional system distributor icon and automatically selected only on Fedora systems.

</details>

<a id="faq"></a>
<details>
<summary><strong>FAQ</strong></summary>

### Does this work on Arch / CachyOS / openSUSE / Kubuntu / Kinoite / Bazzite?

Yes on Plasma 6.2+ (Qt 6.7+). Fedora 45 Wayland is live-verified. Arch, openSUSE, and Debian/Kubuntu package-manager and Kickoff-icon helpers are tested offline/sandboxed. On immutable distros (Kinoite, Bazzite, SteamOS), the default zero-`sudo` user-space install works with read-only `/usr`, while `--with-sddm` detects read-only `/usr` and skips cleanly. Kubuntu 24.04 LTS (Plasma 5.27) is politely rejected upfront before modifying any files.

---

### Will it replace my existing panels, dock pins, or Konsole profile?

By default, `./install.sh` saves an immutable pre-Slab baseline snapshot under `${XDG_STATE_HOME:-$HOME/.local/state}/slab-light/backups/baseline/`, prints its path, and cleanly replaces your primary-screen top and bottom panels with the Slab top bar and floating centered dock. Left/right side panels, secondary-screen panels, existing desktop widgets, and existing dock pins are preserved. Pass `--keep-layout` to leave existing panels untouched.

---

### How do I uninstall cleanly back to my previous layout?

Run `./uninstall.sh`. It removes Slab files and legacy cursor themes, restores your immutable pre-Slab baseline snapshot (or cleans stale Slab references and resets to Breeze if no backup exists), and restarts Plasma Shell without needing a reboot.

---

### Does Weather use my location or track me?

Weather uses automatic IP geolocation (get.geojs.io / ipwho.is, cached for 24 hours) only when no manual city is set. Setting a city manually skips IP geolocation completely. Forecasts come from open-meteo.com (no hardcoded location, zero tracking).

---

### Why does the Kickoff avatar color look different?

Kickoff's circular user initials avatar color is generated upstream by Kirigami from the user's full name (`NameUtils.colorsFromString`), independent of the Slab color scheme. Its pale peach tone on the yellow header is Plasma behavior, not a theme palette value.

</details>

<a id="deterministic-build-verification-and-local-packaging"></a>
<details>
<summary><strong>Deterministic Build, Verification, and Local Packaging</strong></summary>

The build is fully offline: the Hugeicons subset is vendored in `assets/hugeicons_subset.json`, and fonts are vendored in `assets/fonts/`, so a fresh clone needs no network access.

```bash
python3 scripts/build_all.py
python3 scripts/verify_all.py --check-rendered-seams --print-wcag
bash scripts/package_release.sh
```

</details>

---

<div align="center">

**Slab v1.2.4** · KDE Plasma 6.2+ · Qt 6.7+ · Wayland-first

</div>
