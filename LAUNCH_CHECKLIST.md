# Local Verification & Ship Readiness Checklist: Slab KDE (`v1.2.8`)

**Maintainer:** Rohan Gadakh (`rohangadakh`)
**Policy:** Strictly local until manual KDE Plasma desktop testing passes cleanly.

---

## Compatibility Summary

- **Verified:** KDE Plasma 6.8.1 · Wayland · Fedora 45 KDE.
- **Requirements:** KDE Plasma 6.2+ (Qt 6.7+) via `./install.sh`; standalone `cat121` targets Plasma 6.4+ (`aurorae.v2`). Plasma 5 rejected cleanly upfront by `install.sh`.
- **Standalone Dark note:** `org.kde.slab-dark` standalone Global Theme requires companion Dark `112`/`104`/`114` packages or `./install.sh --dark`.
- **Network & Privacy:** Only the Weather view makes outbound calls (`get.geojs.io` / `ipwho.is` IP lookup when no manual city is configured, plus `api.open-meteo.com`). Setting a manual city disables IP lookup.
- **Cursors:** Default Breeze cursors (`Breeze_Light` for Light, `breeze_cursors` for Dark). Custom Slab cursors are parked out of v1.2.8.
- **X11:** Core theme, Island, Control Center, and widgets work. Full-screen Slab Hub overlay requires Wayland layer-shell (`layer-shell-qt`).
- **Cross-distro installer guidance:** Tested offline/sandboxed for Fedora (`dnf5`/`dnf`), Arch / CachyOS / EndeavourOS (`pacman`/`checkupdates`), openSUSE (`zypper`), and Debian / Kubuntu (`apt`/`pkcon`). User-space install works on immutable distros (Kinoite, Bazzite, SteamOS).

---

## 1. Local Pre-Flight
- [ ] Step 1: `bash scripts/fix_git_modes.sh && git ls-files -s -- '*.sh'` confirms every tracked shell script is `100755` before committing (exFAT file-mode drift guard).
- [x] Deterministic offline build passes without `.tools/` (`.venv/bin/python3 scripts/build_all.py`).
- [x] Offscreen `QQmlComponent` compile verification passes on `Splash.qml`, `LockScreen.qml`, `LockScreenUi.qml`, `Osd.qml`, `dist/sddm/slab-light/Main.qml`, and `dist/sddm/slab-dark/Main.qml`.
- [x] All `scripts/verify_all.py` gates pass including version-drift, PII, licensing, executable-mode, clean-clone, Breeze cursor defaults, and WCAG 2.1 AA checks.
- [x] All 12 local `.tar.gz` archives and `release/SHA256SUMS.txt` generated cleanly with zero symlinks, zero CRLF bytes, and zero `slab-cursors-*` folders.
- [x] Root `LICENSE` plus all 5 `LICENSES/*.txt` texts are present and packaged in the complete archive.
- [x] Shell syntax (`bash -n`) and `./install.sh --dry-run` verified.

## 2. Manual Desktop Verification (Local Fedora 45)
- [ ] Fresh install test: run bare `./install.sh` (verify backup snapshot path prints before panel rebuild, fonts detected after `fc-cache`, no trailing `false`, Breeze cursor applied, both Light and Dark switch cleanly).
- [ ] Non-interactive Dark test: run `./install.sh --dark` and verify `SlabDark` + `breeze_cursors`.
- [ ] Opt-out flag test: run `./install.sh --keep-layout` and `./install.sh --no-apply`.
- [ ] Uninstall test: run `./uninstall.sh` and verify baseline restore, legacy `slab-cursors-*` removal, config cleanup, and immediate `plasma-plasmashell.service` restart without reboot.
- [ ] Test Lock Screen (`Meta+L`) for Bento clock, Caps Lock badge, password reveal toggle, and unlock flow.
- [ ] Test Fastfetch: `fastfetch --config ~/.config/fastfetch/slab-light.jsonc` inside Konsole with the `Slab Light` profile.
- [ ] Check `journalctl --user` for `plasmashell` to confirm zero QML errors or warnings.

## 3. Remote Publish (ONLY After Manual Approval)
- Do NOT run `git push`, `gh repo create`, or upload to `store.kde.org` until manual verification is signed off by Rohan Gadakh.
