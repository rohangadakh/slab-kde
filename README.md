<div align="center">

<img src="previews/showcase/logo.png" alt="Slab logo" width="520" />

# Slab KDE v1.1.9

**Neo-Brutalist KDE Plasma 6 suite in Warm Risograph Light and Warm Obsidian Dark.**

> **Warm Risograph Paper · Crisp `#1C1B19` Ink Frames · Hard Offset Shadows · Zero Blur · Zero `sudo` by Default**

[![CI Verify](https://github.com/rohangadakh/slab-kde/actions/workflows/verify.yml/badge.svg)](https://github.com/rohangadakh/slab-kde/actions/workflows/verify.yml)
[![Release v1.1.9](https://img.shields.io/badge/release-v1.1.9-F2B13C?style=flat-square)](https://github.com/rohangadakh/slab-kde/releases)
[![KDE Plasma 6.2+ (Wayland)](https://img.shields.io/badge/KDE_Plasma-6.2%2B_%28Wayland%29-8DB4FF?style=flat-square)](https://kde.org/plasma-desktop/)
[![License: GPL-3.0 / CC-BY-SA-4.0](https://img.shields.io/badge/license-GPL--3.0_%2F_CC--BY--SA--4.0-1C1B19?style=flat-square)](https://github.com/rohangadakh/slab-kde/blob/main/LICENSE)

**Author:** Rohan Gadakh ([`@rohangadakh`](https://github.com/rohangadakh))<br>
**Source:** [github.com/rohangadakh/slab-kde](https://github.com/rohangadakh/slab-kde)

</div>

## Showcase

Widgets, desktop, and the Control Center in both finishes:

| Slab Dark | Slab Light |
| :---: | :---: |
| ![Slab Dark widgets, desktop and Control Center](previews/showcase/dark-theme/widgets-desktop-control-center-dark.png) | ![Slab Light widgets, desktop and Control Center](previews/showcase/light-theme/widgets-desktop-control-center-light.png) |

## Quick Install & Extras

```bash
git clone https://github.com/rohangadakh/slab-kde.git
cd slab-kde
./install.sh --apply
```

**Jump to:** [Quick Install](#quick-install) · [Full Extras Install](#full-extras-install) · [Custom Flag Combos](#custom-flag-combos) · [Installer Options](#installer-options)

### Optional Extras

<table width="100%">
<thead>
<tr>
<th align="left" width="24%">Flag&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;</th>
<th align="left" width="76%">What it adds</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>--with-extras</code></td>
<td>Kate, Kitty, and Alacritty color themes</td>
</tr>
<tr>
<td><code>--with-gtk-css</code></td>
<td>Opt-in GTK3/GTK4 <code>gtk.css</code> Neo-Brutalist framed override (backs up your existing <code>gtk.css</code>)</td>
</tr>
<tr>
<td><code>--with-sddm</code></td>
<td>Opt-in SDDM login screen install (prompts for <code>sudo</code>)</td>
</tr>
</tbody>
</table>

**Chrome MV3:** open `chrome://extensions`, enable **Developer mode**, then **Load unpacked** → `extras/chrome-slab-light` (Light) or `extras/chrome-slab-dark` (Dark).

## Index

<table width="100%">
<thead>
<tr>
<th align="center" width="6%">#</th>
<th align="left" width="34%">Section</th>
<th align="left" width="60%">Contents</th>
</tr>
</thead>
<tbody>
<tr>
<td align="center">1</td>
<td><a href="#showcase">Showcase</a></td>
<td>Slab Dark and Slab Light hero previews side by side.</td>
</tr>
<tr>
<td align="center">2</td>
<td><a href="#full-light-dark-gallery">Full Light &amp; Dark Gallery</a></td>
<td>Desktop, Dashboard, Kickoff, KRunner, Control Center, notifications, media player, weather, stopwatch, Konsole, and Dolphin in both finishes.</td>
</tr>
<tr>
<td align="center">3</td>
<td><a href="#compatibility-matrix">Compatibility Matrix</a></td>
<td>Verified platform, Plasma and Qt minimums, X11 limits, and distro notes.</td>
</tr>
<tr>
<td align="center">4</td>
<td><a href="#complete-v119-stack">Complete v1.1.9 Stack</a></td>
<td>Global Theme, SDDM, Plasma widgets, and terminal and browser extras.</td>
</tr>
<tr>
<td align="center">5</td>
<td><a href="#slab-dark-warm-obsidian--instant-lightdark-toggle">Slab Dark &amp; Instant Toggle</a></td>
<td>The Warm Obsidian variant and instant Light/Dark switching commands.</td>
</tr>
<tr>
<td align="center">6</td>
<td><a href="#installation">Installation</a></td>
<td>Quick Install, full extras, flag combinations, KDE Store cat121, installer options, and uninstall.</td>
</tr>
<tr>
<td align="center">7</td>
<td><a href="#licenses--third-party-assets">Licenses &amp; Third-Party Assets</a></td>
<td>GPL-3.0-or-later, wallpaper and asset licenses, and the Fedora trademark notice.</td>
</tr>
<tr>
<td align="center">8</td>
<td><a href="#faq">FAQ</a></td>
<td>Distro support, panel safety, uninstall, weather privacy, and the Kickoff avatar color.</td>
</tr>
<tr>
<td align="center">9</td>
<td><a href="#contributing--development">Contributing &amp; Development</a></td>
<td>Build dependencies and the CI verification gate.</td>
</tr>
<tr>
<td align="center">10</td>
<td><a href="#deterministic-build-verification--local-packaging">Deterministic Build, Verification &amp; Local Packaging</a></td>
<td>Offline deterministic build, verification, and local release packaging.</td>
</tr>
</tbody>
</table>

<a id="full-light-dark-gallery"></a>
<details open>
<summary><strong>View Full Light & Dark Gallery</strong></summary>

| Slab Dark | Slab Light |
| :---: | :---: |
| **Desktop**<br>![Slab Dark desktop](previews/showcase/dark-theme/desktop.png) | **Desktop**<br>![Slab Light desktop](previews/showcase/light-theme/desktop-light.png) |
| **Dashboard**<br>![Slab Dark dashboard](previews/showcase/dark-theme/dashboard-dark.png) | **Dashboard**<br>![Slab Light dashboard](previews/showcase/light-theme/dashboard-light.png) |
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

<a id="compatibility-matrix"></a>
<details>
<summary><strong>Compatibility Matrix</strong></summary>

| Platform | Status | Notes |
| :--- | :--- | :--- |
| **KDE Plasma 6.8.1 · Wayland (Fedora 45 KDE)** | **Verified** | Primary live desktop development and verification target for every release gate. |
| KDE Plasma 6.2+ (Qt 6.7+) | Supported | Core theme packages and widgets require Plasma 6.2+ and Qt 6.7+ (per-corner radii in QML). Plasma 5 is blocked cleanly upfront by `install.sh`. |
| X11 session | Partial | Designed for Plasma 6 Wayland. On X11, colors, Kvantum, Aurorae, icons, Dynamic Island, Control Center, and widgets work, while the full-screen Slab Hub overlay requires Wayland layer-shell (`layer-shell-qt`). |
| Fedora | Supported | Live-verified; `dnf5` / `dnf` install guidance in the installer. |
| Arch / CachyOS / EndeavourOS | Tested offline/sandboxed | `pacman` / `checkupdates` detection and distro Kickoff icon gate. |
| openSUSE | Tested offline/sandboxed | `zypper` detection and distro Kickoff icon gate. |
| Debian / Kubuntu | Tested offline/sandboxed | `apt` / `pkcon` detection and Plasma 5 guard for Kubuntu 24.04 LTS. |
| Fedora Kinoite / Bazzite / SteamOS | User-space supported | Default `./install.sh --apply` works with read-only `/usr`; `--with-sddm` detects read-only `/usr` and skips cleanly. |

Slab KDE is a data-only Plasma theme plus opt-in widgets. No system-wide files are written unless you explicitly request SDDM with `--with-sddm`.

</details>

<a id="complete-v119-stack"></a>
<details>
<summary><strong>Complete v1.1.9 Stack</strong></summary>

Four core desktop widgets ship with Slab Hub → Widgets: Flip Clock, Desk Notepad, Vinyl Player, and Stopwatch, each with a real miniature preview and a one-click full-width Add button.

- **Global Theme (`org.kde.slab-light`):** Self-contained `Plasma/LookAndFeel` package with Neo-Brutalist Boot Splash (`Splash.qml`), multi-monitor Lock Screen (`LockScreen.qml` + Bento flip clock + Caps Lock badge + power actions), On-Screen Display (`Osd.qml`), bundled `1.5px` Hugeicons SVGs, and System Settings previews (`preview.png`, `fullscreenpreview.jpg`).
- **Opt-In Qt6 SDDM Login Screen (`dist/sddm/slab-light`):** Visual twin of the Lock Screen with user switcher, session selector, keyboard layout pill, and power controls (`./install.sh --with-sddm`).
- **Plasma 6 Desktop & Widgets:**
  - `slab-light` Plasma Style + `SlabLight.colors` + `SlabLight` Kvantum theme
  - Aurorae v2 Window Decoration (`decoration.svg` + 10-button × 8-state SVG matrix) + KWin TabBox + `slab-krunner-pos` + `slab-window-gaps`
  - `org.kde.slab.island` (`Slab Strip` `384×282` Dynamic Island + calendar reminders), `org.kde.slab.deck` (`Slab Deck` `376×374` Control Center), `org.kde.slab.pager` (`Slab Pager`), and `org.kde.slab.hub` (`Slab Hub` `Meta+Shift+D` + `30×30` top-bar chip with `#8DB4FF` brightness slider).
- **Terminal, Editor & Browser Extras (`extras/`):**
  - **Fastfetch:** `extras/fastfetch/slab-light.jsonc` (high-contrast boxed card for `#FBF7F0` paper Konsole)
  - **Konsole:** `dist/konsole/SlabLight.colorscheme` + `extras/konsole/SlabLight.profile`
  - **Chrome / Chromium (MV3):** `extras/chrome-slab-light/manifest.json` and `extras/chrome-slab-dark/manifest.json` (`chrome://extensions` -> `Load unpacked` on either folder)
  - **Kate / Kitty / Alacritty / Opt-In GTK CSS**

</details>

<a id="slab-dark-warm-obsidian--instant-lightdark-toggle"></a>
<details>
<summary><strong>Slab Dark (Warm Obsidian) + Instant Light/Dark Toggle</strong></summary>

Slab Dark (`slab-dark`) ships alongside Slab Light: `SlabDark.colors`, `SlabDark` Kvantum, `slab-dark` Plasma Style and Aurorae (Hero Yellow `#FFE066` titlebar), `slab-icons-dark`, Slab Studio Dark wallpaper, `org.kde.slab-dark` Global Theme (Splash, Lock Screen, OSD), opt-in `slab-dark` SDDM, and dark Konsole/Fastfetch/Chrome extras - all generated from the `dark` palette in `design/tokens.json` by Rohan Gadakh.

Flip the whole desktop instantly with the Sun/Moon chip in the Control Center (Slab Deck) header, or from any terminal:

```bash
python3 ~/.local/share/slab-light/scripts/slab_theme_mode.py toggle
python3 ~/.local/share/slab-light/scripts/slab_theme_mode.py set dark
python3 ~/.local/share/slab-light/scripts/slab_theme_mode.py get
```

Switching is atomic and non-destructive: no plasmashell restart, no panel or dock-pin changes, and your wallpaper is only swapped when it is currently a Slab Studio wallpaper.

</details>

<a id="installation"></a>
<details>
<summary><strong>Installation</strong></summary>

<a id="quick-install"></a>

### Quick Install

Recommended for most users:

```bash
./install.sh --apply
```

or extract `slab-light-v1.1.9-complete.tar.gz` and run `./install.sh --apply` from inside it. This installs every layer (Global Theme, Color Scheme, Plasma Style, Aurorae, Icons, Cursors, wallpapers, widgets, extras) and auto-detects Kvantum when `kvantummanager` is available.

<a id="full-extras-install"></a>

### Full Extras Install

Everything in one pass, including the opt-in SDDM login screen:

```bash
./install.sh --apply --with-extras --with-gtk-css --with-sddm
```

`--with-sddm` prompts for `sudo`; omit it to stay 100% user-space.

<a id="custom-flag-combos"></a>

### Custom Flag Combos

Preview every action without touching disk:

```bash
./install.sh --dry-run --apply
```

Keep your existing Plasma panels:

```bash
./install.sh --apply --no-layout
```

Extras and the GTK override without SDDM:

```bash
./install.sh --apply --with-extras --with-gtk-css
```

Install or refresh only the SDDM login screen (prompts for `sudo`):

```bash
./install.sh --with-sddm
```

### KDE Store Standalone `cat121` Global Theme

`slab-light-cat121-global-theme.tar.gz` contains **only** the `org.kde.slab-light` Look-and-Feel package. It intentionally does **not** force a widget style, so it stays safe on machines without Kvantum. Install the companion packages for the complete look:

| Category | Companion Package |
| :--- | :--- |
| 112 - Color Schemes | `slab-light-cat112-color-scheme.tar.gz` (`SlabLight.colors`) |
| 104 - Plasma Styles | `slab-light-cat104-plasma-style.tar.gz` (`slab-light`) |
| 114 - Window Decorations | `slab-light-cat114-aurorae.tar.gz` (`slab-light`) |
| Icons & Cursors | Bundled in `slab-light-extras-bundle.tar.gz` / complete suite |
| Kvantum | Optional `SlabLight` Kvantum theme (auto-detected by `install.sh`) |

<a id="installer-options"></a>

### Installer Options

- `--dry-run` - Preview every planned backup, copy, and KDE CLI command without modifying disk.
- `--prefix <dir>` - Install to a custom XDG data directory (defaults to `${XDG_DATA_HOME:-$HOME/.local/share}`).
- `--apply` - Applies Global Theme, Color Scheme, Plasma Style, Aurorae v2, KSplash, Kvantum, Plasmoids, and top-bar/dock layout.
- `--no-sddm-theme` - Default: skips system-wide SDDM installation (100% zero-`sudo`).
- `--with-sddm` - Explicit opt-in: installs `dist/sddm/slab-light` to `/usr/share/sddm/themes/slab-light` and configures `/etc/sddm.conf.d/slab-light.conf` (prompts for `sudo`).
- `--no-layout` - Keeps your existing Plasma panels untouched.
- `--no-extras` - Skips Konsole profile and Fastfetch config.
- `--no-fonts` - Skips font availability checks (`Plus Jakarta Sans`, `JetBrains Mono`).
- `--with-extras` - Also installs Kate, Kitty, and Alacritty themes.
- `--with-gtk-css` - Opt-in GTK3/GTK4 Neo-Brutalist framed override (backs up existing `gtk.css`).

Every run creates a timestamped config snapshot + `manifest.json` under `${XDG_STATE_HOME:-$HOME/.local/state}/slab-light/backups/`.

### Uninstall

To uninstall and restore your latest snapshot:

```bash
./uninstall.sh --restore-latest
```

> **Keeping Slab Planner data:** back up `~/.local/share/slab-light/tasks.json` and `events.json` before uninstalling if you want to keep your tasks.

</details>

<a id="licenses--third-party-assets"></a>
<details>
<summary><strong>Licenses & Third-Party Assets</strong></summary>

The project is licensed under **GPL-3.0-or-later**; see the root [LICENSE](LICENSE).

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

Yes on Plasma 6.2+ (Qt 6.7+). Fedora 45 Wayland is live-verified; Arch, openSUSE, and Debian/Kubuntu package-manager and Kickoff-icon helpers are tested offline/sandboxed. On immutable distros (Kinoite, Bazzite, SteamOS), the default zero-`sudo` user-space install works with read-only `/usr`, while `--with-sddm` detects read-only `/usr` and skips cleanly. Kubuntu 24.04 LTS (Plasma 5.27) is politely rejected upfront before modifying any files.

---

### Will it wipe my existing panels, dock pins, or Konsole profile?

No. Secondary/side panels, existing dock pins, and unrelated Konsole profiles are preserved. On the first run, `install.sh` saves an immutable pre-Slab baseline snapshot under `${XDG_STATE_HOME:-$HOME/.local/state}/slab-light/backups/baseline/`.

---

### How do I uninstall cleanly back to Breeze?

Run `./uninstall.sh --restore-latest` (or `./uninstall.sh --restore-latest --reset-appearance` if no backup snapshot exists).

---

### Does Weather use my location or track me?

Weather uses automatic IP geolocation (get.geojs.io / ipwho.is, cached for 24 hours) only when no manual city is set; setting a city manually skips IP geolocation completely. Forecasts come from open-meteo.com (no hardcoded location, zero tracking).

---

### Why does the Kickoff avatar color look different?

Kickoff's circular user initials avatar color is generated upstream by Kirigami from the user's full name (`NameUtils.colorsFromString`), independent of the Slab color scheme; its pale peach tone on the yellow header is Plasma behavior, not a theme palette value.

</details>

<a id="contributing--development"></a>
<details>
<summary><strong>Contributing & Development</strong></summary>

End-users running `./install.sh` need no Python build dependencies. Contributors rebuilding from `design/tokens.json` need `python3-pillow`, `lxml`, and `pyside6` (plus `pyyaml` if running the full verification suite).
CI runs `python3 scripts/verify_all.py --check-rendered-seams --print-wcag`, which includes strict LF line-ending checks, WCAG 2.1 AA contrast gates, and the repository's zero-comment code style rule.

</details>

<a id="deterministic-build-verification--local-packaging"></a>
<details>
<summary><strong>Deterministic Build, Verification & Local Packaging</strong></summary>

The build is fully offline: the Hugeicons subset is vendored in `assets/hugeicons_subset.json`, and fonts are vendored in `assets/fonts/`, so a fresh clone needs no `.tools/` directory and no network access.

```bash
.venv/bin/python3 scripts/build_all.py
.venv/bin/python3 scripts/verify_all.py --check-rendered-seams --print-wcag
bash scripts/package_release.sh
```

</details>

---

<div align="center">

**Slab v1.1.9** · KDE Plasma 6.2+ · Qt 6.7+ · Wayland-first<br>
Built by [Rohan Gadakh](https://github.com/rohangadakh) · [GitHub](https://github.com/rohangadakh/slab-kde) · [License](LICENSE)

</div>
