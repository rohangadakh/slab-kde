<div align="center">

<img src="previews/showcase/logo.png" alt="Slab logo" width="520" />

<br />

**Neo-Brutalist KDE Plasma 6 suite in Warm Risograph Light and Warm Obsidian Dark.**

[![GitHub stars](https://raw.githubusercontent.com/rohangadakh/slab-kde/badges/stars.svg)](https://github.com/rohangadakh/slab-kde/stargazers)
[![Release v1.2.9](docs/badges/release.svg)](https://github.com/rohangadakh/slab-kde/releases)
[![KDE Plasma 6.2+ Wayland](docs/badges/plasma.svg)](#compatibility-matrix)
<br />
[![Themes: Light + Dark](docs/badges/themes.svg)](#full-light-and-dark-gallery)
[![KDE Store: Global Theme](docs/badges/kde-store.svg)](#kde-store-packages)
[![License: GPL-3.0 / CC-BY-SA](docs/badges/license.svg)](LICENSE)

</div>

<a id="showcase"></a>
<div align="center">

<img src="previews/showcase/slab-demo.webp" alt="Slab KDE Dark and Light showcase" width="880" />

</div>

<br />

<div><a id="quick-start"></a><img src="docs/badges/section-quick-start.svg" alt="Quick Start" /></div>

```bash
git clone https://github.com/rohangadakh/slab-kde.git
cd slab-kde
./install.sh
```

---

<a id="full-light-and-dark-gallery"></a>
<details>
<summary><strong>Full Light and Dark Gallery</strong></summary>

| Slab Dark | Slab Light |
| :---: | :---: |
| **Widgets, Desktop & Control Center**<br>![Slab Dark widgets, desktop and Control Center](previews/showcase/gallery/dark-theme/widgets-desktop-control-center-dark.webp) | **Widgets, Desktop & Control Center**<br>![Slab Light widgets, desktop and Control Center](previews/showcase/gallery/light-theme/widgets-desktop-control-center-light.webp) |
| **Konsole & Dolphin**<br>![Slab Dark Konsole and Dolphin](previews/showcase/gallery/dark-theme/konsole-dolphin-dark.webp) | **Konsole & Dolphin**<br>![Slab Light Konsole and Dolphin](previews/showcase/gallery/light-theme/konsole-dolphin-light.webp) |
| **Dashboard**<br>![Slab Dark dashboard](previews/showcase/gallery/dark-theme/dashboard-dark.webp) | **Dashboard**<br>![Slab Light dashboard](previews/showcase/gallery/light-theme/dashboard-light.webp) |
| **Desktop**<br>![Slab Dark desktop](previews/showcase/gallery/dark-theme/desktop.webp) | **Desktop**<br>![Slab Light desktop](previews/showcase/gallery/light-theme/desktop-light.webp) |
| **Kickoff**<br>![Slab Dark Kickoff](previews/showcase/gallery/dark-theme/kickoff-dark.webp) | **Kickoff**<br>![Slab Light Kickoff](previews/showcase/gallery/light-theme/kickoff-light.webp) |
| **KRunner**<br>![Slab Dark KRunner](previews/showcase/gallery/dark-theme/krunner-dark.webp) | **KRunner**<br>![Slab Light KRunner](previews/showcase/gallery/light-theme/krunner-light.webp) |
| **Control Center**<br>![Slab Dark Control Center](previews/showcase/gallery/dark-theme/control-center-dark.webp) | **Control Center**<br>![Slab Light Control Center](previews/showcase/gallery/light-theme/control-center-light.webp) |
| **Notification**<br>![Slab Dark notification](previews/showcase/gallery/dark-theme/notification-dark.webp) | **Notification**<br>![Slab Light notification](previews/showcase/gallery/light-theme/notification-light.webp) |
| **Media Player**<br>![Slab Dark media player](previews/showcase/gallery/dark-theme/media-player-dark.webp) | **Media Player**<br>![Slab Light media player](previews/showcase/gallery/light-theme/media-player-light.webp) |
| **Weather**<br>![Slab Dark weather](previews/showcase/gallery/dark-theme/weather-dark.webp) | **Weather**<br>![Slab Light weather](previews/showcase/gallery/light-theme/weather-light.webp) |
| **Calendar**<br>![Slab Dark calendar](previews/showcase/gallery/dark-theme/calendar-dark.webp) | **Calendar**<br>![Slab Light calendar](previews/showcase/gallery/light-theme/calendar-light.webp) |
| **Stopwatch**<br>![Slab Dark stopwatch](previews/showcase/gallery/dark-theme/stopwatch-dark.webp) | **Stopwatch**<br>![Slab Light stopwatch](previews/showcase/gallery/light-theme/stopwatch-light.webp) |
| **Konsole**<br>![Slab Dark Konsole](previews/showcase/gallery/dark-theme/konsole-dark.webp) | **Konsole**<br>![Slab Light Konsole](previews/showcase/gallery/light-theme/konsole-light.webp) |
| **Dolphin**<br>![Slab Dark Dolphin](previews/showcase/gallery/dark-theme/dolphin-dark.webp) | **Dolphin**<br>![Slab Light Dolphin](previews/showcase/gallery/light-theme/dolphin-light.webp) |

<br />

</details>

<a id="installation"></a>
<details>
<summary><strong>Installation</strong></summary>

```bash
./install.sh
./install.sh --dark
./install.sh --dark --keep-layout
./install.sh --with-extras --with-gtk-css --with-sddm
```

- Bare `./install.sh` installs both Light and Dark packages, copies bundled `Plus Jakarta Sans` and `JetBrains Mono` fonts, lets you pick Light or Dark interactively (defaults to Light non-interactively), applies Breeze cursors (`Breeze_Light` / `breeze_cursors`), configures the Slab top bar and floating dock, and auto-detects Kvantum when `kvantummanager` is present.
- Saves an immutable pre-Slab baseline backup under `${XDG_STATE_HOME:-$HOME/.local/state}/slab-light/backups/baseline/` before modifying your session.
- Alternatively, extract `slab-light-v1.2.9-complete.tar.gz` and run `./install.sh` from inside it (reopen apps or log out and back in if updated fonts do not appear immediately).

### Flags

<table>
<thead>
<tr>
<th align="left" width="28%">Flag&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;</th>
<th align="left" width="72%">Description</th>
</tr>
</thead>
<tbody>
<tr><td width="28%"><code>--light / --dark</code></td><td width="72%">Select and apply Slab Light (non-interactive default) or Slab Dark.</td></tr>
<tr><td width="28%"><code>--keep-layout</code></td><td width="72%">Keep existing Plasma panels untouched (<code>--no-layout</code> alias).</td></tr>
<tr><td width="28%"><code>--no-apply</code></td><td width="72%">Copy theme files only without changing the active session.</td></tr>
<tr><td width="28%"><code>--with-gtk-css</code></td><td width="72%">Opt-in GTK3/GTK4 Neo-Brutalist override (backs up existing <code>gtk.css</code>).</td></tr>
<tr><td width="28%"><code>--with-extras</code></td><td width="72%">Also install Kate, Kitty, and Alacritty color themes.</td></tr>
<tr><td width="28%"><code>--with-sddm</code></td><td width="72%">Opt-in SDDM login theme install; updates <code>/etc/sddm.conf.d/kde_settings.conf</code> (or writes <code>zz-slab.conf</code> fallback) with backup (prompts for <code>sudo</code>).</td></tr>
<tr><td width="28%"><code>--no-sddm-theme</code></td><td width="72%">Default: skip system-wide SDDM installation (zero <code>sudo</code>).</td></tr>
<tr><td width="28%"><code>--no-extras</code></td><td width="72%">Skip Konsole profile and Fastfetch config.</td></tr>
<tr><td width="28%"><code>--no-fonts</code></td><td width="72%">Skip font availability checks (<code>Plus Jakarta Sans</code>, <code>JetBrains Mono</code>).</td></tr>
<tr><td width="28%"><code>--dry-run</code></td><td width="72%">Preview planned backups, copies, and KDE CLI commands without touching disk.</td></tr>
<tr><td width="28%"><code>--prefix &lt;dir&gt;</code></td><td width="72%">Install to a custom XDG data directory (default <code>${XDG_DATA_HOME:-$HOME/.local/share}</code>).</td></tr>
</tbody>
</table>

<a id="sddm-note"></a>
### Note about `--with-sddm`

Optional and skipped by default (zero `sudo`). On `plasmalogin` hosts like Fedora 45, `install.sh` auto-skips SDDM. On SDDM hosts like Debian 13, `--with-sddm` installs both Light and Dark login themes, backs up and removes legacy `10-slab.conf` and `slab-light.conf` configs if present, and updates `[Theme] Current=` in `/etc/sddm.conf.d/kde_settings.conf` (with timestamped backup) or writes `/etc/sddm.conf.d/zz-slab.conf` if `kde_settings.conf` does not exist. `AutoFocusPassword=false` is already enabled by default in `theme.conf` for touchscreen safety.

### Network & Privacy

The Weather view inside Slab Strip is the only component that makes outbound network requests:

- When no manual city is set, it queries `get.geojs.io` (with fallback `ipwho.is`) to detect your approximate city from your IP address.
- It queries `api.open-meteo.com` for current conditions and forecasts.
- Setting a manual city (in the Weather editor or widget settings) disables IP geolocation completely.

### Uninstall

```bash
./uninstall.sh
```

Removes Slab files, restores your pre-Slab baseline backup when present (without resetting your active appearance or panel layout if no backup exists unless you pass `--reset-appearance`), and restarts Plasma Shell without rebooting. If you installed with `--with-sddm`, pass `--remove-sddm` to remove the system-wide SDDM theme and config. Back up `~/.local/share/slab-light/{tasks,events}.json` first if you want to keep Slab Planner data.

| Flag | Description |
| :--- | :--- |
| `--remove-sddm` | Remove system-wide SDDM theme and restore previous `kde_settings.conf` `Current=` value (prompts for `sudo`). |
| `--restore-latest` | Restore the newest backup snapshot instead of baseline. |
| `--restore-baseline` | Restore the immutable pre-Slab baseline snapshot (default). |
| `--list-backups` | List available backup snapshots and exit. |
| `--reset-appearance` | Force reset of ColorScheme, Plasma Theme, LookAndFeel, KSplash, window decoration, and panel layout to Breeze. |
| `--dry-run` | Preview removals and restores without modifying disk. |
| `--prefix <dir>` | Uninstall from a custom XDG data directory (cannot be combined with `--remove-sddm`). |

<br />

</details>

<a id="kde-store-packages"></a>
<details>
<summary><strong>KDE Store Standalone Packages</strong></summary>

Standalone `cat121` Global Theme archives ship only `org.kde.slab-light` ([Light on KDE Store](https://www.opendesktop.org/p/2384881)) or `org.kde.slab-dark` ([Dark on KDE Store](https://www.opendesktop.org/p/2384864/)) and do **not** force a widget style, keeping them safe without Kvantum. Note that the standalone `org.kde.slab-dark` Global Theme requires installing the companion Dark packages below (or running `./install.sh --dark`). Standalone `cat121` tarballs target Plasma `6.4+` (`aurorae.v2`); running `./install.sh` supports Plasma `6.2+` (including Debian 13 Plasma `6.3`) and auto-detects classic `aurorae`.

| Category | Light Archive | Dark Archive |
| :--- | :--- | :--- |
| 112 · Color Schemes | `slab-light-cat112-color-scheme.tar.gz` | `slab-dark-cat112-color-scheme.tar.gz` |
| 104 · Plasma Styles | `slab-light-cat104-plasma-style.tar.gz` | `slab-dark-cat104-plasma-style.tar.gz` |
| 114 · Window Decorations | `slab-light-cat114-aurorae.tar.gz` | `slab-dark-cat114-aurorae.tar.gz` |
| SDDM Login Screens | `slab-light-sddm-theme.tar.gz` | `slab-dark-sddm-theme.tar.gz` |
| Extras Bundle | `slab-light-extras-bundle.tar.gz` (Light & Dark extras) | Included in shared bundle |

<br />

</details>

<a id="compatibility-matrix"></a>
<details>
<summary><strong>Compatibility Matrix</strong></summary>

| Platform | Plasma / Session | Status | Install Notes |
| :--- | :--- | :--- | :--- |
| **Fedora 45 KDE** | Plasma 6.8.1 · Wayland | **Verified** | Primary live desktop target; `dnf` font guidance included. |
| **Minimum baseline** | Plasma 6.2+ · Qt 6.7+ | Supported | Required for per-corner radii in QML; Plasma 5 is blocked cleanly upfront. |
| **X11 session** | Plasma 6.2+ · X11 | Partial | Core theme and widgets work; full-screen Slab Hub overlay requires Wayland `layer-shell-qt`. |
| **Arch / CachyOS / EndeavourOS** | Plasma 6.2+ · Wayland | Tested offline | `pacman` font guidance and distro Kickoff icon gate. |
| **openSUSE** | Plasma 6.2+ · Wayland | Tested offline | Distro Kickoff icon gate. |
| **Debian 13 / Kubuntu** | Plasma 6.3+ / 6.x | Tested offline | `apt` font guidance; Kubuntu 24.04 (Plasma 5) rejected upfront. |
| **Kinoite / Bazzite / SteamOS** | Plasma 6.2+ · Immutable | User-space supported | Default install works with read-only `/usr`; `--with-sddm` skips cleanly. |

**Debian 13 (Plasma 6.3) Qt6 / QML runtime packages:** Ensure `layer-shell-qt` / `qml6-module-org-kde-layershell` (Slab Hub overlay), `qml6-module-org-kde-plasma-plasma5support`, `qml6-module-org-kde-notificationmanager`, `qml6-module-org-kde-bluezqt`, `qml6-module-org-kde-networkmanagement`, `qml6-module-org-kde-kirigami`, `qml6-module-org-kde-kcmutils`, `qml6-module-org-kde-taskmanager`, plus `qdbus6`/`qdbus-qt6`/`qdbus` and Plasma private modules (`battery`, `brightnesscontrolplugin`, `keyboardindicator`, `mpris`, `sessions`, `volume`) are installed. Install `sddm` / `sddm-greeter-qt6` if using `--with-sddm`.

<br />

</details>

<a id="chrome-themes"></a>
<details>
<summary><strong>Chrome Themes (Manifest V3)</strong></summary>

Matching unpacked themes for Google Chrome and Chromium live in `extras/`:

- **Slab Light (`extras/chrome-slab-light/`):** warm paper `#FBF7F0` toolbar, Hero Yellow `#FFE066` active frame, `#1C1B19` ink text, white omnibox.
- **Slab Dark (`extras/chrome-slab-dark/`):** warm obsidian `#181715` toolbar, Hero Yellow `#FFE066` active frame, `#F4EFE6` chalk text, `#24221F` omnibox.

Open `chrome://extensions` → enable **Developer mode** → click **Load unpacked** → select `extras/chrome-slab-light` or `extras/chrome-slab-dark`. Optionally right-click the tab strip and enable **Use system title bar and borders**.

<br />

</details>

---

<div align="center">

<a href="LICENSE"><img src="docs/badges/footer-code.svg" alt="Code: GPL-3.0" /></a>
<a href="LICENSES/CC-BY-SA-4.0.txt"><img src="docs/badges/footer-wallpapers.svg" alt="Wallpapers: CC-BY-SA-4.0" /></a>
<a href="LICENSES/"><img src="docs/badges/footer-assets.svg" alt="Icons &amp; Fonts: MIT / OFL-1.1" /></a>

<sub>Fedora and the Infinity design logo are trademarks of Red Hat, Inc., included solely as an optional system distributor icon and automatically selected only on Fedora systems. See <a href="TRADEMARKS.md">TRADEMARKS.md</a> for full trademark acknowledgements.</sub>

</div>
