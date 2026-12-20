# Local Verification & Ship Readiness Checklist — Slab Light (`v1.1.9`)

**Maintainer:** Rohan Gadakh (`rohangadakh`)
**Policy:** Strictly local until manual KDE Plasma desktop testing passes cleanly.

---

## Compatibility Summary

- **Verified:** KDE Plasma 6.8.1 · Wayland · Fedora 45 KDE.
- **Requirements:** KDE Plasma 6.2+ (Qt 6.7+); Plasma 5 rejected cleanly upfront by `install.sh`.
- **X11:** Core theme, Island, Control Center, and widgets work; full-screen Slab Hub overlay requires Wayland layer-shell (`layer-shell-qt`).
- **Cross-distro installer guidance:** Tested offline/sandboxed for Fedora (`dnf5`/`dnf`), Arch / CachyOS / EndeavourOS (`pacman`/`checkupdates`), openSUSE (`zypper`), and Debian / Kubuntu (`apt`/`pkcon`). User-space install works on immutable distros (Kinoite, Bazzite, SteamOS).

---

## 1. Local Pre-Flight
- [ ] Step 1: `bash scripts/fix_git_modes.sh && git ls-files -s -- '*.sh'` — confirm every tracked shell script is `100755` before committing (exFAT file-mode drift guard).
- [x] Deterministic offline build passes without `.tools/` (`.venv/bin/python3 scripts/build_all.py`).
- [x] Offscreen `QQmlComponent` compile verification passes on `Splash.qml`, `LockScreen.qml`, `LockScreenUi.qml`, `Osd.qml`, and `dist/sddm/slab-light/Main.qml`.
- [x] All `scripts/verify_all.py` gates pass including version-drift, PII, licensing, executable-mode, clean-clone, and WCAG 2.1 AA checks.
- [x] All 12 local `.tar.gz` archives and `release/SHA256SUMS.txt` generated cleanly with zero symlinks and zero CRLF bytes.
- [x] Root `LICENSE` plus all 5 `LICENSES/*.txt` texts are present and packaged in the complete archive.
- [x] Shell syntax (`bash -n`) and `./install.sh --dry-run` verified.

## 2. Manual Desktop Verification (Local Fedora 45)
- [ ] Test Lock Screen (`Meta+L`) -> verify Bento clock, Caps Lock badge, password reveal toggle, and unlock flow.
- [ ] Test Fastfetch: `fastfetch --config ~/.config/fastfetch/slab-light.jsonc` inside Konsole with the `Slab Light` profile.
- [ ] Test Chrome MV3 theme: open `chrome://extensions` -> Developer Mode -> `Load unpacked` -> `extras/chrome-slab-light`.
- [ ] Optional SDDM test on an SDDM-enabled system: `./install.sh --with-sddm`.
- [ ] Check `journalctl --user` for `plasmashell` to confirm zero QML errors or warnings.

## 3. Remote Publish (ONLY After Manual Approval!)
- Do NOT run `git push`, `gh repo create`, or upload to `store.kde.org` until manual verification is signed off by Rohan Gadakh.
