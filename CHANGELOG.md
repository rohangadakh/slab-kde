# Changelog

All notable changes to **Slab** (`slab-kde`) by **Rohan Gadakh** (`rohangadakh`) are documented here.

## [1.2.9] - 2027-01-01

- Synced Dynamic Island temperature (`C`/`F`) and wind (`km/h`/`mph`) units live from Slab Hub's `hub_config.json` on startup, the existing 2s poll timer, and popup expand using local metric conversion with zero extra weather fetches or cache invalidation.
- Added a `scripts/verify_all.py` regression gate verifying Dynamic Island `tempUnit` syncing, safe `"C"` fallback, local conversion helpers, and removal of hardcoded weather unit suffixes.

## [1.2.8] - 2027-01-01

- Fixed Global Menu hover dismissal on Wayland (GitHub Issue #12): set `shadowless_popup=false` with `menu_shadow_depth=0`, `tooltip_shadow_depth=0`, and `submenu_overlap=0` in both Kvantum themes.
- Fixed Global Menu hover pill vertical alignment: symmetric `4/4` translucent panel margins and 1:1 `44px` `widgets/menubaritem.svg` (`inset=(2,7)`) for a centered `30px` pill.
- Fixed 1:1 Kvantum corner scaling for menu highlights (`44x32`, `r=5`, `inset=(3,1)`, crisp `2px` borders) and tabs (`48x44`, `r=6`, `inset=(4,2)`).
- Redesigned Slab Dark tabs: removed leaked `#C9C0B3` inactive border; warm dark amber active tab (`#3D3418` fill, `2px` `#FFE066` border) and `#181715`/`#3E3A34` inactive tabs.
- Enforced `org.kde.kwin.aurorae.v2` in `scripts/install_local_fedora.sh`, `install.sh`, and `scripts/slab_theme_mode.py` so KWin decorations cannot get stuck on Breeze.
- Improved 12H/24H clock support and live sync (GitHub Issue #11): added `clockFormat` (`auto`/`24h`/`12h`) to Dynamic Island Configure UI, synced Slab Hub's `clock_24` with shared `clock_format.json`, added 2s live polling across Split-Flap Clock/Island/Hub, and added locale-based 12H/24H AM/PM support to `LockScreenUi.qml`.
- Improved live Light/Dark theme switching (GitHub Issue #13): apply Kvantum before `plasma-apply-colorscheme`, emit `KGlobalSettings` `StyleChanged` (`int32:2`) during a `SIGINT`/`SIGTERM`-guarded `widgetStyle` bounce, and selectively switch running Slab Konsole sessions/windows over D-Bus.
- Fixed Slab Deck and Dynamic Island popup anchoring offset by preserving `CompactApplet.qml`'s declarative `margin` binding and matching `TopEdge` `floating` behavior.
- Added regression checks in `scripts/verify_all.py` for all fixes above.

## [1.2.7] - 2026-12-31

- Removed the Deck shortcut button (`5cfdcb0`).
- Added Kvantum `menuitem-toggled` so menu hover highlights render in both themes (GitHub Issue #7).
- Added Plasma `widgets/menubaritem.svg` to fix Slab Dark Global Menu contrast (GitHub Issue #8).
- Hardened `konsolerc`, `uninstall.sh`, and related KDE INI readers against keys before the first section header (GitHub Issue #9).
- Added Kvantum `[ToolTip]` `frame=true` and aligned tooltip colors with `[Colors:Tooltip]` (GitHub Issue #10).
- Switched Slab Dark active tabs to `#36301C` fill with `#FFE066` border and `#F4EFE6` text/close icon so symbolic tab icons stay readable.

## [1.2.6] - 2026-12-31

- Hardened border sharpness and integer pixel-locked geometry across Slab icons, Aurorae buttons, Plasma Style widgets, and QML overlays, with concentric `BentoCard` corner radii matching outer/inner frames cleanly.
- Refined UI polish and motion: added `Translate` transitions on Slab Deck subpages, cleaned up the Slab Hub Weather card layout and spacing, and switched Dynamic Island tabs and icons to `Plus Jakarta Sans` with crisp vector alignment.
- Refreshed showcase media and README branding: converted all 28 Light/Dark screenshots (including the new Calendar pair) into sharp-YUV WebP files under `previews/showcase/gallery/`, re-encoded `previews/showcase/slab-demo.webp` as a `1366x768` lossless looping animated WebP with `20px` rounded transparent corners, and replaced the `stars.svg` badge icon with a mathematically symmetric, softly rounded marigold 5-point Bezier star aligned precisely to `STARS` cap height.
- Removed obsolete unreferenced v1.1.9 dev sheets (`previews/sheet_01..06*.png`, `previews/preview.html`) and throwaway VM screenshot (`vm_test_output/vm_desktop_20261212_123949.png`), and updated version gates, docs, installers, badges, and release packaging to `1.2.6`.

## [1.2.5] - 2026-12-24

- Fixed GitHub Issue #4 (unreadable GTK3/GTK4 apps and stuck Light/Dark overrides): switched `render_gtk_override_css` to live `*_breeze` variables from `colors.css` (without shadowing any `*_breeze` definition) so already-open GTK3 and GTK4 apps switch cleanly live, kept static `#FFE066` / `#1C1B19` accent rules with `background-image: none;`, added `button:active/checked image` `#1C1B19` rules for symbolic icons (e.g., `list-add-symbolic`), added GTK3 named colors (`theme_*`, `insensitive_*`, `borders`), and added explicit WCAG >= 4.5:1 disabled state rules (`button:disabled`, `button:active:disabled`, `button:checked:disabled`, `label`/`image` with `opacity: 1;`, `entry:disabled`, `row:selected:disabled`, `menuitem:disabled`) resolving `pavucontrol` Dark readability (Light `4.96:1`, Dark `6.55:1`). Omitted GTK3-invalid `-gtk-icon-filter` so both GTK 3.24 and GTK 4.24 parse with zero errors.
- Fixed Dark `#F4EFE6`-on-`#FFE066` contrast bugs outside GTK: updated Kvantum `SlabDark.kvconfig` (`#1C1B19` fg count `3` -> `11` on verified yellow-painted states while preserving chalk `#F4EFE6` on dark `[CheckBox]`/`[RadioButton]`/`[Progressbar]` tracks) and 21 checked/tristate SVG inner glyphs in `SlabDark.svg`, updated Kitty (`active_tab_foreground`, `cursor_text_color`) and Alacritty (`[colors.cursor] text`), and fixed Plasma Dark `radiobutton.svg` checked inner dot.
- Hardened GTK `gtk.css` installation, toggling, migration, and cleanup across `scripts/slab_theme_mode.py`, `install.sh`, `uninstall.sh`, `scripts/install_local_fedora.sh`, and `scripts/rollback_breeze.sh`: replaced destructive full-file overwrite and `"slab" in content` checks with independent `gtk-3.0`/`gtk-4.0` canonical marker blocks (`/* BEGIN SLAB OVERRIDE */ ... /* END SLAB OVERRIDE */`, legacy `LIGHT`/`DARK` compatible) placed right after `@import 'colors.css';` and above user rules, kept `install_local_fedora.sh` strictly opt-in (`--with-gtk-css`), removed dead `dist/gtk/gtk.css` copy, copied/removed both `slab-light-override.css` and `slab-dark-override.css`, split glued `}@import 'colors.css';`, auto-stripped broken markerless raw Slab CSS on upgrade/uninstall, avoided backing up raw/marked Slab CSS into `.bak.*`, and kept plain user `gtk.css` untouched.
- Centered all 5 top-panel pill faces exactly at panel center (`0.0 px`, Option B): removed `verticalCenterOffset: -1` in Deck, Island `Row`, and Pager, and compensated the `SlabBox` `shadowOffset / 2` shift (`+1 px`) on both Island `SatChip`s and the Hub chip.
- Expanded `scripts/verify_all.py` with regression gates for live `*_breeze` overrides, disabled state contrast, Dark Kvantum/Kitty/Alacritty/Plasma contrast, raw-Slab upgrade/uninstall roundtrips (Cases A-bak, B-raw, B-marked, C, plain untouched), and top-panel pill face centering.

## [1.2.4] - 2026-12-23

- Hardened SDDM theming and precedence: updated `/etc/sddm.conf.d/kde_settings.conf` `[Theme] Current=` in place with a timestamped backup when present, fell back to `/etc/sddm.conf.d/zz-slab.conf` otherwise, backed up and removed legacy `10-slab.conf` / `slab-light.conf` drop-ins, warned on overriding `Current=` / `InputMethod=` entries, handled optional whitespace around `=`, added `Theme-Id=` to `metadata.desktop`, switched `AutoFocusPassword=false` in `theme.conf`, and walked `kde_settings.conf.bak.*` from newest to oldest on `--remove-sddm` to restore the first non-slab theme value.
- Added host Aurorae plugin detection (`org.kde.kwin.aurorae.v2` vs `org.kde.kwin.aurorae`) and Fedora/Debian/Arch/OpenMandriva `plasma-apply-aurorae` lookup paths (`/usr/libexec/`, `/usr/lib64/libexec/`, `/usr/lib/*/libexec/`, `/usr/lib/`) in `install.sh` and `scripts/install_local_fedora.sh`, plus dual-library restore in `uninstall.sh`.
- Fixed duplicate Konsole profiles by emitting `"Slab Light.profile"` and `"Slab Dark.profile"` matching internal `Name=`, adding `Parent=FALLBACK/`, skipping overwrites on reinstall, and safely migrating/deduplicating legacy no-space profiles.
- Cleared stale `konsolerc` `[UiSettings] ColorScheme` values (`SlabLight` / `SlabDark`) in `install.sh`, `scripts/install_local_fedora.sh`, `scripts/slab_theme_mode.py` (with `dry_run` forwarded properly), and `uninstall.sh` so Konsole toolbar icons follow `kdeglobals` instead of rendering dark-on-dark in Slab Dark.
- Guarded `paConfig.saveChanges()` with a `typeof` fallback to `paConfig.save()` in `VolumeBridge.qml` for both `org.kde.slab.island` and `org.kde.slab.deck` on Plasma 6.3.6.
- Improved Slab Hub overlay reliability: switched `hubLoader` to `hubLoader.setSource("HubOverlay.qml", { hubRoot: root })` plus `hubLoader.active = true`, deferred error reset via `Qt.callLater`, removed explicit `LayerShell.Window.anchors` bitwise flag binding for `layer-shell-qt` 6.3.4 (KDE bug #507602), fixed `onActiveChanged:` auto-close shadowing, and added a `qml6-module-org-kde-layershell` check in `install.sh`.
- Fixed Kvantum Slab Dark contrast: aligned `highlight.color` to `#36301C` with `highlight.text.color=#F4EFE6` matching `SlabDark.colors` `[Colors:Selection]`, set `progress.indicator.text.color=#1C1B19` on `#FFE066`, lightened inactive `[Tab] text.normal.color` to `#F4EFE6`, added `tab-close-toggled` with `#1C1B19` ink, and switched focused/pressed `tab-close` glyph ink to `#1C1B19` while keeping dark-tab hover text `#F4EFE6`.
- Fixed repo-wide Qt 6.8 / Plasma 6.3.6 / Debian 13 issues: converted `SlabIcon.qml` in `hub`, `island`, and `pager` to the `Item`-wrapper pattern, removed shadowed zero-arg signal parameters in `LockScreenUi.qml` (`onTextChanged:`) and `NetworkBridge.qml` (`onActiveConnectionsChanged:`), added Debian multiarch and `dpkg-query` Plasma version detection to `scripts/slab_sysinfo.py`, and standardized `qdbus6` -> `qdbus-qt6` -> `qdbus` fallbacks.

## [1.2.3] - 2026-12-22

- Fixed invisible Dark mode calendar date text in `org.kde.slab.island` when a task/event dot is present by applying `root.cInkOnAccent` only on `modelData.isToday && modelData.currentMonth` and using `root.inkColor` otherwise (`13.85:1` rest / `11.47:1` hover in Dark mode).
- Fixed Dark mode timed event pill contrast in `org.kde.slab.island` (`calSubView === 1`) by switching text color from `root.inkColor` to `root.cInkOnAccent` when `parent.hasTm` is true (`8.66:1` on `#CFA8F5` in both Light and Dark modes).

## [1.2.2] - 2026-12-22

- Moved `fc-cache`, `icon-cache.kcache`, `ksycoca6*`, and `kbuildsycoca6 --noincremental` cleanup in `uninstall.sh` to immediately before restarting `plasma-plasmashell.service` while keeping the targeted `remove_target` calls for `plasma_theme_${SLUG}*` and `plasma_theme_${DARK_SLUG}*` in place.
- Expanded that moved cleanup block to also delete `"${CACHE_DIR}"/plasma_theme_*.kcache` and use `rm -rf` for `icon-cache.kcache`, `plasma_theme_*.kcache`, and `ksycoca6*`.

## [1.2.1] - 2026-12-22 (SDDM, Logout Icons, Dark Mode Polish, and README Cleanup)

- Fixed Plasma logout screen black-on-black icons in Slab Light by adding `FollowsColorScheme=true` to both `slab-icons-light` and `slab-icons-dark` `index.theme` files and removing the duplicate `apps/*/system-log-out.svg` 2x2 logo tile that shadowed `actions/*/system-log-out.svg`.
- Updated SDDM theming for both Slab Dark and Slab Light: switched drop-in config to `/etc/sddm.conf.d/10-slab.conf` (backing up and removing legacy `slab-light.conf`), added `plasmalogin` skip detection in `install.sh`, added `AutoFocusPassword` toggle in `theme.conf`, moved Session and Keyboard Layout chips to the bottom utility strip, fixed Dark border/shadow/button hover contrast, fixed calendar weekday width, and changed error banner text to `#1C1B19`.
- Fixed Dynamic Island Dark mode media/timer icon badges and filled weather icons, Slab Deck vertical alignment and icon sizing, Slab Hub dark section icons and neutral fallback strings, `qdbus` fallbacks, cursor theme syncing in `slab_theme_mode.py`, and cleaned `README.md`.

## [1.2.0] - 2026-12-20 (Zero-Flag Install, Clean Uninstall Restore, Breeze Default Cursors)

- Changed bare `./install.sh` to install both Light and Dark packages, copy bundled fonts and run `fc-cache`, save an immutable pre-Slab backup snapshot (printing the path before panel changes), apply the selected variant, and rebuild primary-screen top and bottom panels automatically without requiring `--apply` or `--reset-layout`.
- Added interactive Light/Dark choice in `./install.sh` with `--light` and `--dark` flags for non-interactive runs, plus `--keep-layout` (`--no-layout` alias) and `--no-apply`. Kept `--apply` and `--reset-layout` as silent compatibility aliases.
- Suppressed stray `true`/`false` stdout from KWin `loadEffect` D-Bus calls and `evaluateScript` output so layout configuration no longer prints a trailing `false`.
- Upgraded `./uninstall.sh` to automatically restore the pre-Slab baseline backup by default, clean stale Slab keys in `kdeglobals`, `kcminputrc` (resetting `slab-cursors-*`), and `plasma-org.kde.plasma.desktop-appletsrc` (Slab wallpaper paths and widget entries), fall back to `plasma-apply-lookandfeel -a org.kde.breeze.desktop --resetLayout` when no baseline backup exists, remove legacy `slab-cursors-*` folders/symlinks, and restart `plasma-plasmashell.service`.
- Removed custom `slab-cursors-light` from this release (`dist/`, `release/`, installers, and build wiring) while keeping `scripts/build_cursors.py` parked for a future relaunch. Default cursors are now `Breeze_Light` (Light) and `breeze_cursors` (Dark) across Global Theme `contents/defaults` and installers.
- Skipped `check_fonts` during `--dry-run` so bundled Plus Jakarta Sans and JetBrains Mono are only checked after real installation and `fc-cache -f`.
- Updated `README.md`, `STORE_LISTING.md` (covering both Dark `p/2384864` and Light `p/2384881` pages), and `LAUNCH_CHECKLIST.md` to v1.2.0.

## [1.1.9] - 2026-12-19 (Final Backlash Shield: Sandbox Guard, Locale Hardening, ANSI Contrast & Repo Dedupe)

- Added `IS_SANDBOX_HOME` protection in `install.sh` and `uninstall.sh` so redirected-`HOME` runs never invoke `systemctl --user restart`, `busctl --user`, `qdbus*`, `gsettings`, `fc-cache`, or `kbuildsycoca6` against the host session.
- Cleaned `HIDDEN_TRAY_ITEMS` in `scripts/setup_slab_layout.sh` to only replaced built-in Plasma tray items, removing `Antigravity*` and stopping it from hiding CJK input methods (`fcitx5`, `ibus-ui-gtk3`, `manage-inputmethod`), `kdeconnect`, `printmanager`, `vault`, and browser icons.
- Added upfront Plasma 5 / missing Plasma 6 safeguard in `install.sh` and read-only `/usr` check for `--with-sddm` on immutable distros.
- Closed write-vs-uninstall parity gaps in `uninstall.sh`: explicit `${CONFIG_DIR}/kglobalshortcutsrc` path, Slab-scoped GTK3/GTK4 `settings.ini` and `gsettings` restoration, `kscreenlockerrc [Daemon] Theme`, `ksplashrc Engine`, `plasmanotifyrc` keys, and `plasma_theme_slab-dark*` cache cleanup.
- Enforced `LC_ALL=C` / `LANG=C` across CLI-parsing subprocess calls in Python helpers (`slab_net_bt.py`, `slab_updates.py`, `slab_theme_mode.py`, `slab_sysinfo.py`, `slab_wallpapers.py`, `slab_widgets_mgr.py`) while keeping GUI dialogs localized.
- Raised `SlabDark` Konsole ANSI `Color0` to `#877E72` and `Color0Intense` to `#A69D90` for legible dim/comment text.
- Deduplicated dark wallpapers onto canonical `dist/wallpapers/SlabDark/` (removing duplicate `dist/wallpapers/slab-dark/`), fixed SDDM dark `metadata.desktop` description (`Warm Obsidian`), moved `weather_city.json` to `XDG_STATE_HOME` (with legacy cache read-fallback), and removed the `/tmp/slab-nightlight-state.json` fallback.
- Updated `README.md`, `STORE_LISTING.md` (all 12 archives), and `LAUNCH_CHECKLIST.md` with accurate Plasma 6.2+ / Qt 6.7+ requirements, Wayland/X11 notes, FAQ, and contributor docs.

## [1.1.8] - 2026-12-19 (Pre-Push CI Fix, Cross-Distro Kickoff, Preview Contrast & Privacy Hardening)

- Fixed `uninstall.sh` headless CI crash (`busctl --user call org.kde.kglobalaccel` under `set -euo pipefail`) and guarded all live-session D-Bus/systemd/gsettings/cache mutations behind `CUSTOM_PREFIX == 0`; added symmetric `SlabDark.profile` and Slab-owned GTK dark preference cleanup.
- Gated `*-fedora` Kickoff icon candidates in `scripts/setup_slab_layout.sh` on `/etc/os-release` so non-Fedora distros (Arch, CachyOS, EndeavourOS, openSUSE, Kubuntu, Debian, NixOS) get their authentic distro icon instead of the bundled Fedora icon.
- Fixed unreadable white-on-yellow text and stale `"Warm Paper #181715"` label in `org.kde.slab-dark` `preview.png`, and low-contrast yellow prompt text in `org.kde.slab-light` `preview.png`.
- Replaced plaintext personal/device strings in `scripts/verify_all.py`'s PII denylist with SHA-256 digests and added generic structural path checks.
- Added the Fedora / Red Hat trademark notice to `README.md` and `LICENSE`, ignored `.agents/` in `.gitignore`, updated `LAUNCH_CHECKLIST.md` to 12 archives, expanded CI `bash -n` to all shell scripts, aligned `README.md` font list and `--with-extras` dark installs, and removed duplicate `slab-light-*.png` wallpaper copies inside `SlabDark/`.

## [1.1.7] - 2026-12-19 (Kickoff Edge & Live Icon Recoloring, Shut Down Contrast)

- Enable floating applet margins on the top panel and persist floatingApplets as integer 1 so Kickoff floats clear of the left screen edge with a clean 12px leading spacer and aligned 14px header/dialog corners.
- Convert every monochrome icon to KDE ColorScheme-Text dynamic recoloring and broadcast the Plasma 6 KIconLoader iconChanged D-Bus signal on live Light/Dark flips without restarting plasmashell.
- Replace the pale yellow Light Mode Shut Down icon with crisp high-contrast ink and document the upstream deterministic avatar color.

## [1.1.6] - 2026-12-19 (Final Pre-Push Polish: Dark Kickoff Icons, Dark Fastfetch Contrast, Idle Fork Reduction)

- Fixed invisible Dark Kickoff sidebar category icons with explicit chalk strokes and unreadable Dark fastfetch output colors.
- Bundled LICENSE and LICENSES texts into every per-category release archive.
- Added corrupt-JSON backup preservation to the timer state helper and reduced idle Island/widget polling forks.
- Improved weather privacy disclosure and CJK city geocoding, zypper parsing resilience, and helper CLI ergonomics.
- Pruned confirmed dead QML, Python, icon, and token items at generator sources.

## [1.1.5] - 2026-12-18 (Pre-Launch Polish, Dark Timer LCD Fix, CI Mode Hardening)

- Fixed Dark Mode Dynamic Island timer LCD contrast, Media tonearm ReferenceError, openSUSE zypper name parsing, weather cross-city offline guard, and Dark wallpaper wireframe grid.
- Hardened GitHub Actions CI against exFAT file-mode drift with scripts/fix_git_modes.sh and core.fileMode=false content-diff.

## [1.1.4] - 2026-12-18 (Simple English Hub, Dark File Picker Fix)

- Slab Hub Widgets now uses short, everyday English and shows full-width Add buttons with no raw package IDs.
- Theme switching now restarts the persistent xdg-desktop-portal-kde service so file pickers never keep stale light Kvantum/icon caches in Dark Mode.
- Version gates, docs, installers, and packaging advance to `1.1.4`.

## [1.1.3] - 2026-12-18 (Real Miniature Widget Previews for the Four Core Widgets)

- Rebuilt Slab Hub Widgets tab with real miniature visual previews for Flip Clock, Desk Notepad, Vinyl Player, and Stopwatch.
- Version gates, docs, installers, and packaging advance to `1.1.3`.

## [1.1.2] - 2026-12-18 (Final Pre-Audit Polish: Weather Widget Removal, Vinyl Sheen/Tonearm, Desk Pad, Clock Colon, Island AM/PM & Live Weather Tab, Control Center & Slab Hub Theme Icons)

- Removed the standalone Sky Weather desktop widget; four desktop widgets now use a zero-hole left-side Swiss masonry layout.
- Circularly clipped the vinyl sheen inside the disc and unified the tonearm and yellow headshell in one SVG assembly.
- Added per-task delete buttons, clean bottom padding, crisp checkboxes, and aligned spiral loops on Desk Notepad.
- Centered the split-flap colon optically, vertically centered the weekday label, and spaced the 24H pill below the calendar.
- Show AM/PM in Dynamic Island 12-hour mode synced to the clock format file, and bind the WEATHER tab icon to live weather.
- Removed the Control Center theme tooltip, upgraded moon/sun theme icons, fixed Slab Hub tabs, and replaced the profile Settings button with a theme toggle.
- Version gates, docs, installers, and packaging advance to `1.1.2`.

## [1.1.1] - 2026-12-17 (Desktop Widgets Polish, Shadow Harmonization & Live Island Sync)
### Added
- `scripts/slab_timer_state.py` shared lock-safe stopwatch/focus-timer state engine synced bidirectionally between the Bench Stopwatch desktop widget and Dynamic Island, with a single-notification completion guard.
- Slab Hub Widgets tab header actions: one-click Place by Default (left-side Swiss masonry) and Remove All, backed by `slab_widgets_mgr.py place-default` / `remove-all`.
- Vinyl Turntable album art is masked into a true circle with QtQuick.Effects MultiEffect; the tonearm is rebuilt with in-card pivot geometry.
### Changed
- Removed the CPU Usage / Telemetry Strip widget (`org.kde.slab.widget.meters`) from builders, whitelists, installers and packaging; `slab_sysinfo.py` stays for Slab Hub.
- Desktop widget card shadows harmonized to +3/+3 and control shadows to +2/+2.
- Split-Flap Clock, Sky Weather, Desk Notepad and Bench Stopwatch docked headers/footers use Qt 6.7 per-corner radii plus an unbroken outer border overlay; clock sheen is inset and the stray format caption is gone.
- Bench Stopwatch 12-segment bar fills the LCD via RowLayout and the empty lap strip shows L0 / NO LAPS YET / --.
- Desk Notepad punch holes sit on their own row above DESK PAD and the OPEN pill.
- Dynamic Island top-bar timer pill always uses #1C1B19 ink on bright fills.
- Edit-mode widget handle toolbutton hover uses #FFF3BF (Light) / #33302B (Dark).
- Version gates, docs, installers, and packaging advance to `1.1.1`.

## [1.1.0] - 2026-12-17 (Slab Dark Warm Obsidian + Instant Light/Dark Toggle)
### Added
- Complete Slab Dark (Warm Obsidian) companion theme generated parametrically from the new `dark` palette in `design/tokens.json`: SlabDark color scheme, SlabDark Kvantum theme, slab-dark Plasma Style, slab-dark Aurorae v2 Deep Gold titlebar, slab-icons-dark, Slab Studio Dark wallpaper, org.kde.slab-dark Global Theme (Splash, Lock Screen, OSD), opt-in slab-dark SDDM theme, Konsole/Fastfetch/Chrome dark extras.
- Instant atomic Light/Dark switcher `scripts/slab_theme_mode.py` (get/set/toggle) bundled into the Slab Deck plasmoid and installed to `~/.local/share/slab-light/scripts/`; the Control Center header Sun/Moon chip flips the whole desktop without restarting plasmashell or touching panels.
- All four Slab plasmoids (Deck, Island, Hub, Pager) are live-reactive to the Kirigami palette luminance with exact Warm Obsidian dark tokens and chalk icon variants on dark surfaces.
- Six standalone desktop widgets (`org.kde.slab.widget.clock/weather/notes/media/timer/meters`) generated by `scripts/build_widgets.py`: frameless Split-Flap Clock, Sky Weather poster card, spiral Desk Notepad synced to the planner, spinning Vinyl Turntable with pivoting tonearm, Bench Stopwatch & Focus Timer, and Telemetry Strip; Slab Hub Widgets tab adds/removes them in one click via `scripts/slab_widgets_mgr.py`.
### Changed
- Version gates, docs, installers, and packaging advance to `1.1.0`; Slab Light remains the untouched default.

## [1.0.9] — 2026-12-16 (Live UI, Icon, Color & Animation Fixes)
### Added
- Bright Neo-Brutalist danger tokens `accent_danger` `#FF8080` (AAA), `accent_danger_hover` `#FF6666`, and `accent_danger_pressed` `#FF5252` for window close and power actions.
- Permanent `verify_v109_gates` covering danger contrast, real hover lift with clip headroom, colorful Dynamic Island tabs, Hub tactile wiring, Fedora Kickoff + Grid Hub branding, zero legacy "S" logo, and authentic full-color application icons.
### Changed
- Wave 4 equivalent: redesigned Wi-Fi connected/disconnected/off state icons for razor-sharp 18px rendering with a separated danger badge and clean diagonal slash cutout.
- Restored full (-1,-1) hover micro-lift everywhere in Control Center by adding 2px breathing headroom to clip viewports instead of suppressing lift.
- Dynamic Island Weather, Calendar, Timer, and Media tabs use the full finalized pastel palette (sky hero tile, colored metric pills, coral weekday strip, lilac timer badge, sky/lilac presets, mint START, coral RESET).
- Removed the custom "S" brand logo everywhere: Kickoff uses the live distro/Fedora icon, Slab Hub chip and header use the 4-tile Bento Grid, Boot Splash renders an inline Bento Grid, and OSD falls back to `slab-bento.svg`.
- `slab-icons-light` no longer overrides third-party application icons (Chrome, Dolphin, Konsole, Discover, Settings, browsers, editors); real official full-color app icons resolve through `Inherits=breeze,hicolor`, and Slab Hub Quick App pills render live `Kirigami.Icon` app icons with Slab fallbacks.
- Aurorae close button is bright danger red in all states (never yellow with a white X); Control Center/footer/drawer, Lock Screen, and SDDM power actions use `#FF8080`/`#FF6666`/`#FF5252`.
- Version gates, docs, installers, and packaging advance to `1.0.9`.

## [1.0.8] — 2026-12-15 (Vibrant Palette Upgrade + Bruteon Tactile Animations)
### Added
- Finalized Vibrant Neo-Brutalist palette in `design/tokens.json` (`#FFE066` Hero Yellow, `#63E6BE` Mint, `#FF9E8A` Editorial Coral, `#8DB4FF` Sky, `#CFA8F5` Lilac, `#FFC078` Apricot, `#FFF3BF` Calm Selection Wash, `#E85D3F` Graphic Punch, warm paper canvas, and crisp white cards).
- Unified Bruteon-style tactile hover-lift, press-into-shadow, sliding tab pill, toggle thumb, meter/slider, and 110ms content fade animations across Slab Hub, Control Center, Dynamic Island, Pager, Lock Screen, and SDDM.
- Non-adjacent Coral/Apricot ordering in Slab Hub Quick Links and Control Center tiles, plus Color & Adjacency + Animation verification gates.
### Changed
- Aurorae active titlebars, GTK headerbars, Chrome frames, and active controls use Hero Yellow `#FFE066`; brand logo uses Graphic Punch `#E85D3F` S on Hero Yellow lower slab.
- Kvantum and `SlabLight.colors` selected rows use calm `#FFF3BF` with ink borders, idle hover uses warm linen `#EFE8DC`, and active/pressed controls/checks use `#FFE066`.
- Version gates, docs, installers, and packaging advance to `1.0.8`.

## [1.0.7] — 2026-12-15 (Pre-Launch Audit Hardening, Wave 4)
### Added
- Vendored Hugeicons subset in `assets/hugeicons_subset.json` so a fresh clone builds fully offline without `.tools/` or network access.
- Root `LICENSE` and a complete `LICENSES/` set (GPL-3.0-or-later, CC-BY-SA-4.0, MIT Hugeicons, OFL Plus Jakarta Sans, OFL JetBrains Mono), packaged in every release archive.
- Wave 4 verification gates: global version-drift, PII/repo hygiene, clean-clone offline build, licensing, executable git modes, and standalone Global Theme defaults.
### Changed
- Version is single-sourced from `design/tokens.json` and synchronized across installers, manifests, docs, store listing, and release archives.
- `org.kde.slab-light` `contents/defaults` no longer forces `widgetStyle=kvantum`, keeping standalone KDE Store `cat121` installs safe; `install.sh` still applies Kvantum when `kvantummanager` is present.
- Compatibility documentation now states the verified platform (Plasma 6.8.1 Wayland on Fedora 45) and honest X11 / 6.3–6.6 LTS notes.
- Shell scripts are tracked with executable git index modes (`100755`) for clean-clone installs.
### Removed
- Personal host/user identifiers from generated previews and stale internal v0.2.0 critique logs.
- Local live-capture directories containing personal network and location data; `previews/live_loop_*/` is now gitignored.

## [1.0.6] — 2026-12-15 (Slab Light Brand Mark + Muted Audio Badge)
### Added
- **Parametric Slab Light Brand Mark (`dist/icons/slab-light-logo.svg`):** 64×64 integer geometry with a 3px ink frame, solid +3/+3 ink shadow, paper face, coral block-S, and marigold lower slab, generated from `design/tokens.json` by `scripts/slab_brand.py`.
- **Unified Brand Wiring:** Kickoff now resolves `slab-light`, the icon theme ships `slab-light`, `start-here-slab-light`, and `slab-launcher` at every app size plus `places/48`, and the boot splash, Slab Hub header, and Slab Hub top-bar chip bundle and render the exact same SVG.
- **Dedicated Muted Audio Symbols:** `audio-volume-muted-symbolic.svg` and its RTL variant now resolve directly from `slab-icons-light`, using a filled speaker plus a bold X marker so the dock badge stays visible at 9–22px; the Plasma tray `audio.svg` sheet uses the same muted glyph, and the layout script pins `interactiveMute=true` so clicking the badge toggles mute and unmute.
### Changed
- Version gates, changelog, and installer banners advance to `1.0.6`.
- `scripts/verify_all.py` adds v1.0.6 brand-master, icon-alias, splash/hub wiring, Kickoff, and muted-audio regression gates.

## [1.0.0] — 2026-12-14 (Complete KDE Global Theme & Extras Release)
### Added
- **Complete Self-Contained KDE Global Theme (`dist/plasma/look-and-feel/org.kde.slab-light/`):**
  - `metadata.json` (`Plasma/LookAndFeel`, `X-Plasma-APIVersion: 2`) and `contents/defaults` mapping `SlabLight`, `kvantum`, `slab-light`, Aurorae v2, `SlabLight` wallpaper, and `KSplashQML`.
  - Self-contained bundled `contents/images/wallpaper.png` and `1.5px` Hugeicons Rounded SVGs (`eye`, `eye-off`, `lock`, `sleep`, `restart`, `power`, `warning`, `user`, `volume`, `sun`).
  - Neo-Brutalist Boot Splash (`contents/splash/Splash.qml`), Lock Screen (`contents/lockscreen/LockScreen.qml` + `LockScreenUi.qml` with Bento flip clock, Caps Lock badge, reveal toggle, and `SessionManagement` power controls), On-Screen Display (`contents/osd/Osd.qml`), and Global Theme preview composites (`preview.png`, `fullscreenpreview.jpg`).
- **Opt-In Qt6 SDDM Theme (`dist/sddm/slab-light/`):** Matching Neo-Brutalist login greeter with user switcher, session selector, keyboard layout pill, and power controls.
- **Extras (`extras/`):**
  - Boxed Neo-Brutalist Fastfetch config (`extras/fastfetch/slab-light.jsonc`) tuned for `#FBF7F0` Konsole contrast.
  - Ready-to-use Konsole profile (`extras/konsole/SlabLight.profile`).
  - Chrome / Chromium Manifest V3 Theme (`extras/chrome-slab-light/manifest.json` + `README_CHROME.txt`).
- **Release-Grade Installer & Packaging:**
  - Upgraded `install.sh` / `uninstall.sh` with `--dry-run`, `--no-sddm-theme` (default), `--with-sddm`, `--no-layout`, `--no-fonts`, `--no-extras`, `--restore-latest`, font detection, and timestamped config backups with `manifest.json`.
  - Updated `scripts/install_local_fedora.sh`, `scripts/rollback_breeze.sh`, and `scripts/package_release.sh` producing 7 local `.tar.gz` release bundles + `SHA256SUMS.txt`.
  - Added offscreen `PySide6.QtQml.QQmlComponent` compile verification across `Splash.qml`, `LockScreen.qml`, `Osd.qml`, and `Main.qml`.

## [0.1.0] — 2026-12-12 (Initial Light "Paper" Edition)
### Added
- Parametric Neo-Brutalist design system in `design/tokens.json`.
- Standalone KDE Color Scheme `SlabLight.colors`, 25-SVG Plasma 6 Plasma Style, Aurorae v2 Window Decoration, Konsole/Kate/Kitty/Alacritty themes, procedural 4K/1080p wallpapers, and verification suite.
