# KDE Store (`store.kde.org`) Listing Pack — Slab Light (`v1.1.9`)

**Creator:** Rohan Gadakh (`rohangadakh`)
**Source Repository:** `https://github.com/rohangadakh/slab-kde`
**Security & Trust Guarantee:** Zero `sudo` by default · Zero symlinks · Zero CRLF bytes · Every QML file passes offscreen Qt6 `QQmlComponent` compile verification.

---

## Ready-to-Upload Archive Mapping (`release/`)

| KDE Store Category | Product Name | Local Archive File | License |
| :--- | :--- | :--- | :--- |
| **121 — Global Themes** | Slab Light (Global Theme) | `slab-light-cat121-global-theme.tar.gz` | `GPL-3.0-or-later` |
| **104 — Plasma Styles** | Slab Light (Plasma Style) | `slab-light-cat104-plasma-style.tar.gz` | `GPL-3.0-or-later` |
| **112 — Color Schemes** | Slab Light (Color Scheme) | `slab-light-cat112-color-scheme.tar.gz` | `GPL-3.0-or-later` |
| **114 — Window Decorations (Aurorae)** | Slab Light (Aurorae) | `slab-light-cat114-aurorae.tar.gz` | `GPL-3.0-or-later` |
| **SDDM Login Themes (Opt-In)** | Slab Light (SDDM Qt6) | `slab-light-sddm-theme.tar.gz` | `GPL-3.0-or-later` |
| **121 — Global Themes (Dark)** | Slab Dark (Global Theme) | `slab-dark-cat121-global-theme.tar.gz` | `GPL-3.0-or-later` |
| **104 — Plasma Styles (Dark)** | Slab Dark (Plasma Style) | `slab-dark-cat104-plasma-style.tar.gz` | `GPL-3.0-or-later` |
| **112 — Color Schemes (Dark)** | Slab Dark (Color Scheme) | `slab-dark-cat112-color-scheme.tar.gz` | `GPL-3.0-or-later` |
| **114 — Window Decorations (Dark)** | Slab Dark (Aurorae) | `slab-dark-cat114-aurorae.tar.gz` | `GPL-3.0-or-later` |
| **SDDM Login Themes (Dark, Opt-In)** | Slab Dark (SDDM Qt6) | `slab-dark-sddm-theme.tar.gz` | `GPL-3.0-or-later` |
| **Extras Bundle** | Fastfetch, Konsole, Chrome MV3, Kate, Kitty, Alacritty | `slab-light-extras-bundle.tar.gz` | `GPL-3.0-or-later` |
| **Complete Suite** | Slab Light + Dark v1.1.9 Complete | `slab-light-v1.1.9-complete.tar.gz` | `GPL-3.0-or-later` + `CC-BY-SA-4.0` |

Every archive ships with the root `LICENSE` plus the full `LICENSES/` directory (GPL-3.0-or-later, CC-BY-SA-4.0, MIT Hugeicons, OFL Plus Jakarta Sans, OFL JetBrains Mono).

---

## Standalone `cat121` Global Theme Notice

The `cat121` archive contains only the `org.kde.slab-light` Look-and-Feel package. It deliberately does **not** set `widgetStyle=kvantum`, so it never breaks widget rendering on systems without Kvantum. For the complete Slab Light look, install the companion packages:

- **112** Color Scheme (`SlabLight.colors`)
- **104** Plasma Style (`slab-light`)
- **114** Window Decoration (`slab-light` Aurorae)
- Icons and Cursors (extras bundle or complete suite)
- Kvantum `SlabLight` theme (optional; `install.sh` auto-detects `kvantummanager`)

Recommended full installation: `./install.sh --apply` or `slab-light-v1.1.9-complete.tar.gz`.

---

## Copy-Paste Store Description

**Tagline:** High-contrast Neo-Brutalism for KDE Plasma 6 — Warm Risograph Paper, crisp `#1C1B19` ink frames, Studio Marigold accents, hard offset shadows, and zero blur.

**Description:**
Slab Light (`slab-light`) v1.1.9 is a deterministic, WCAG 2.1 AA audited Neo-Brutalist desktop suite:

- **Verified Platform:** KDE Plasma 6.8.1 · Wayland (Fedora 45 KDE).
- **Requirements:** KDE Plasma 6.2+ (Qt 6.7+). Plasma 5 is safely rejected upfront by `install.sh`.
- **Cross-Distro:** Tested offline/sandboxed for Fedora (`dnf5`/`dnf`), Arch / CachyOS / EndeavourOS (`pacman`/`checkupdates`), openSUSE (`zypper`), and Debian / Kubuntu (`apt`/`pkcon`). Default user-space install works on immutable distros (Kinoite, Bazzite, SteamOS).
- **X11 Note:** Designed for Plasma 6 Wayland. On X11, colors, Kvantum, Aurorae, icons, Dynamic Island, Control Center, and widgets work, while the full-screen Slab Hub overlay requires Wayland layer-shell (`layer-shell-qt`).
- **Complete Global Theme (`org.kde.slab-light`):** Warm Paper Boot Splash (`Splash.qml`), Bento Flip-Clock Lock Screen (`LockScreen.qml`), Neo-Brutalist OSD (`Osd.qml`), and matching opt-in Qt6 SDDM Login Screen.
- **Full Desktop Suite:** Plasma Style (`slab-light`), `SlabLight.colors`, Kvantum `SlabLight`, Aurorae v2 window decoration, custom top-bar & dock widgets (`Slab Strip`, `Slab Deck`, `Slab Pager`, `Slab Hub`), plus Fastfetch, Konsole, and Chrome MV3 extras.
- **Safe User Install:** Installs 100% in user space with zero `sudo` by default and timestamped config backups.

**Tags:** `neo-brutalism`, `brutalist`, `light`, `high-contrast`, `plasma6`, `global-theme`, `aurorae`, `lockscreen`, `sddm`, `wcag`
