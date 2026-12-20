#!/usr/bin/env bash
set -euo pipefail

LOOP_NUM="${1:-1}"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="${ROOT_DIR}/previews/live_loop_p8_${LOOP_NUM}"
PY_BIN="${ROOT_DIR}/.venv/bin/python3"
if [[ ! -x "${PY_BIN}" ]]; then
  PY_BIN="python3"
fi

rm -rf "${OUT_DIR}"
mkdir -p "${OUT_DIR}"

ACTIVE_PLASMA_PID="$(systemctl --user show plasma-plasmashell.service --property=MainPID --value 2>/dev/null || echo "")"
if [[ -z "${ACTIVE_PLASMA_PID}" || "${ACTIVE_PLASMA_PID}" == "0" ]]; then
  ACTIVE_PLASMA_PID="$(pgrep -u "${USER}" -x plasmashell | head -n1 || echo "")"
fi
echo "[capture] Phase 8 Loop ${LOOP_NUM} | plasmashell MainPID=${ACTIVE_PLASMA_PID:-unknown}"

"${PY_BIN}" "${ROOT_DIR}/scripts/slab_net_bt.py" status > "${OUT_DIR}/slab_net_bt_status.json"
"${PY_BIN}" "${ROOT_DIR}/scripts/slab_weather.py" > "${OUT_DIR}/slab_weather.json"

IDS_RAW="$(qdbus-qt6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript '
var ps = panels();
var out = [];
for (var i = 0; i < ps.length; i++) {
  var ws = ps[i].widgets();
  for (var j = 0; j < ws.length; j++) {
    if (ws[j].type === "org.kde.slab.island") out.push("island:" + ws[j].id);
    if (ws[j].type === "org.kde.slab.deck") out.push("deck:" + ws[j].id);
  }
}
print(out.join(","));
')"
ISLAND_ID="$(echo "${IDS_RAW}" | tr ',' '\n' | awk -F: '$1=="island"{print $2; exit}')"
DECK_ID="$(echo "${IDS_RAW}" | tr ',' '\n' | awk -F: '$1=="deck"{print $2; exit}')"
echo "[capture] Applet IDs: island=${ISLAND_ID} deck=${DECK_ID}"

CUR_DESK="$(qdbus-qt6 org.kde.KWin /KWin currentDesktop 2>/dev/null || echo 1)"
qdbus-qt6 org.kde.KWin /KWin setCurrentDesktop 2 >/dev/null 2>&1 || true
sleep 0.6

cat > /tmp/p8_minimize_d2.js <<'EOF'
for (var i = 0; i < workspace.windowList().length; i++) {
  var w = workspace.windowList()[i];
  if (!w.skipTaskbar && !w.minimized && w.normalWindow) {
    w.minimized = true;
  }
}
EOF
qdbus-qt6 org.kde.KWin /Scripting loadScript /tmp/p8_minimize_d2.js p8_minimize_d2 >/dev/null 2>&1 || true
qdbus-qt6 org.kde.KWin /Scripting start >/dev/null 2>&1 || true
sleep 0.6
qdbus-qt6 org.kde.KWin /Scripting unloadScript p8_minimize_d2 >/dev/null 2>&1 || true
sleep 0.4

hover_and_click_wayland() {
  local mode="$1"
  local tx="$2"
  local ty="$3"
  local sw="$4"
  local sh="$5"
  "${PY_BIN}" - "$mode" "$tx" "$ty" "$sw" "$sh" <<'PY'
import fcntl, os, struct, sys, time
mode = sys.argv[1]
tx, ty, sw, sh = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
fcntl.ioctl(fd, 0x40045564, 1)
fcntl.ioctl(fd, 0x40045565, 0x110)
fcntl.ioctl(fd, 0x40045564, 3)
fcntl.ioctl(fd, 0x40045567, 0x00)
fcntl.ioctl(fd, 0x40045567, 0x01)
fcntl.ioctl(fd, 0x401c5504, struct.pack("Hiiiiii", 0x00, 0, 0, sw - 1, 0, 0, 0))
fcntl.ioctl(fd, 0x401c5504, struct.pack("Hiiiiii", 0x01, 0, 0, sh - 1, 0, 0, 0))
fcntl.ioctl(fd, 0x405c5503, struct.pack("HHHH80si", 0x03, 0x1234, 0x5678, 1, b"slab-uinput-p8", 0))
fcntl.ioctl(fd, 0x5501)
time.sleep(0.25)
def ev(t, c, v):
    os.write(fd, struct.pack("llHHi", 0, 0, t, c, v))
ev(3, 0x00, tx)
ev(3, 0x01, ty)
ev(0, 0, 0)
time.sleep(0.15)
if mode == "click":
    ev(1, 0x110, 1)
    ev(0, 0, 0)
    time.sleep(0.05)
    ev(1, 0x110, 0)
    ev(0, 0, 0)
    time.sleep(0.25)
else:
    time.sleep(0.6)
fcntl.ioctl(fd, 0x5502)
os.close(fd)
PY
}

SCR_DIMS="$("${PY_BIN}" - <<'PY'
from PySide6.QtWidgets import QApplication
import sys
app = QApplication(sys.argv)
g = app.primaryScreen().geometry()
print(f"{g.width()} {g.height()}")
PY
)"
read -r SCR_W SCR_H <<< "${SCR_DIMS}"

hover_and_click_wayland "hover" "$((SCR_W - 60))" "20" "${SCR_W}" "${SCR_H}"
notify-send -a "Slab Light" -i "notifications" "Slab Light" "Notification from Dynamic Island" || true
sleep 0.5
spectacle -b -n -f -o "${OUT_DIR}/01_top_bar_alignment_and_notification.png"
sleep 4.6

cat > /tmp/p8_dark_backdrop.py <<'PY'
import sys
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget
app = QApplication(sys.argv)
w = QWidget()
w.setWindowTitle("SlabDarkAuditWindow")
w.setWindowFlag(Qt.FramelessWindowHint, True)
w.setStyleSheet("background-color: #18181B;")
w.setGeometry(0, 46, 1366, 722)
w.show()
app.exec()
PY
"${PY_BIN}" /tmp/p8_dark_backdrop.py >/dev/null 2>&1 &
DARK_PID=$!
sleep 1.2

qdbus-qt6 org.kde.kglobalaccel /component/plasmashell invokeShortcut "activate widget ${DECK_ID}" >/dev/null 2>&1
sleep 0.9
spectacle -b -n -f -o /tmp/p8_deck_before.png

DND_BEFORE="$(qdbus-qt6 org.freedesktop.Notifications /org/freedesktop/Notifications org.freedesktop.DBus.Properties.Get org.freedesktop.Notifications Inhibited 2>/dev/null || echo unknown)"
DND_COORDS="$("${PY_BIN}" - /tmp/p8_deck_before.png <<'PY'
import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB")
w, h = im.size
px = im.load()
xs, ys = [], []
for y in range(52, min(h, 450)):
    for x in range(max(0, w - 450), w):
        if px[x, y] == (255, 246, 232):
            xs.append(x)
            ys.append(y)
if not xs:
    x0, y0, x1 = 980, 56, 1363
else:
    x0, y0, x1 = min(xs), min(ys), max(xs)
dnd_x = int(round(x0 + (x1 - x0) * 0.72))
dnd_y = int(round(y0 + 12 + 48 + 8 + 24))
bright_x = int(round(x0 + 12 + (x1 - x0 - 24) * 0.58))
bright_y = int(round(y0 + 260))
print(f"{x0} {y0} {x1} {dnd_x} {dnd_y} {bright_x} {bright_y}")
PY
)"
read -r DK_X0 DK_Y0 DK_X1 DND_X DND_Y BR_X BR_Y <<< "${DND_COORDS}"

hover_and_click_wayland "click" "${DND_X}" "${DND_Y}" "${SCR_W}" "${SCR_H}"
sleep 0.5
DND_AFTER="$(qdbus-qt6 org.freedesktop.Notifications /org/freedesktop/Notifications org.freedesktop.DBus.Properties.Get org.freedesktop.Notifications Inhibited 2>/dev/null || echo unknown)"
hover_and_click_wayland "click" "${BR_X}" "${BR_Y}" "${SCR_W}" "${SCR_H}"
sleep 0.4
spectacle -b -n -f -o "${OUT_DIR}/02_control_center_over_dark_window.png"
hover_and_click_wayland "click" "${DND_X}" "${DND_Y}" "${SCR_W}" "${SCR_H}"
sleep 0.4
DND_RESTORED="$(qdbus-qt6 org.freedesktop.Notifications /org/freedesktop/Notifications org.freedesktop.DBus.Properties.Get org.freedesktop.Notifications Inhibited 2>/dev/null || echo unknown)"
echo "Inhibited before=${DND_BEFORE} after_click=${DND_AFTER} restored=${DND_RESTORED}" > "${OUT_DIR}/dnd_dbus_check.txt"

qdbus-qt6 org.kde.kglobalaccel /component/plasmashell invokeShortcut "activate widget ${DECK_ID}" >/dev/null 2>&1
sleep 0.5

qdbus-qt6 org.kde.kglobalaccel /component/plasmashell invokeShortcut "activate application launcher" >/dev/null 2>&1 || true
sleep 0.9
spectacle -b -n -f -o "${OUT_DIR}/03_kickoff_polish_audit.png"
qdbus-qt6 org.kde.kglobalaccel /component/plasmashell invokeShortcut "activate application launcher" >/dev/null 2>&1 || true
sleep 0.5

kill "${DARK_PID}" 2>/dev/null || true
wait "${DARK_PID}" 2>/dev/null || true
sleep 0.5

qdbus-qt6 org.kde.kglobalaccel /component/plasmashell invokeShortcut "activate widget ${ISLAND_ID}" >/dev/null 2>&1
sleep 0.9
spectacle -b -n -f -o /tmp/p8_island_media.png
qdbus-qt6 org.kde.kglobalaccel /component/plasmashell invokeShortcut "activate widget ${ISLAND_ID}" >/dev/null 2>&1
sleep 0.5

qdbus-qt6 org.kde.plasmashell /org/kde/osdService org.kde.osdService.brightnessChanged 65 >/dev/null 2>&1 || true
sleep 0.25
spectacle -b -n -f -o /tmp/p8_brightness_osd.png

qdbus-qt6 org.kde.KWin /KWin setCurrentDesktop "${CUR_DESK}" >/dev/null 2>&1 || true

"${PY_BIN}" - "${OUT_DIR}" <<'PY'
import sys
from pathlib import Path
from PIL import Image

out_dir = Path(sys.argv[1])
top_img = Image.open(out_dir / "01_top_bar_alignment_and_notification.png").convert("RGB")
cc_img = Image.open(out_dir / "02_control_center_over_dark_window.png").convert("RGB")
ko_img = Image.open(out_dir / "03_kickoff_polish_audit.png").convert("RGB")
med_img = Image.open("/tmp/p8_island_media.png").convert("RGB")
osd_img = Image.open("/tmp/p8_brightness_osd.png").convert("RGB")

sw, sh = med_img.size
med_crop = med_img.crop((sw // 2 - 220, 0, sw // 2 + 220, 320))
osd_crop = osd_img.crop((sw // 2 - 190, sh // 2 + 120, sw // 2 + 190, sh - 60))
ch = max(med_crop.height, osd_crop.height) + 24
comb = Image.new("RGB", (med_crop.width + osd_crop.width + 36, ch), (255, 246, 232))
comb.paste(med_crop, (12, 12))
comb.paste(osd_crop, (24 + med_crop.width, 12 + (ch - 24 - osd_crop.height) // 2))
comb.save(out_dir / "04_island_media_and_osd_audit.png")

def check_no_d8_line(img, x_start, x_end, label):
    px = img.load()
    d8_hits = 0
    for y in range(40, 66):
        row_d8 = sum(1 for x in range(x_start, x_end) if px[x, y] == (216, 203, 184))
        if row_d8 > 20:
            d8_hits += row_d8
    print(f"[audit] {label} #D8CBB8 line pixels in y=40..65: {d8_hits}")
    return d8_hits

c1 = check_no_d8_line(cc_img, max(0, sw - 420), sw - 10, "Control Center")
c2 = check_no_d8_line(ko_img, 0, min(sw, 560), "Kickoff")
tpx = top_img.load()
yellow_hover = 0
for y in range(42, 110):
    for x in range(max(0, sw - 160), sw):
        if tpx[x, y] == (255, 208, 47):
            yellow_hover += 1
print(f"[audit] Top-right hover yellow tooltip pixels: {yellow_hover}")
if c1 > 0 or c2 > 0 or yellow_hover > 5:
    print("[FAIL] Residual top line or yellow hover tooltip detected!", file=sys.stderr)
    sys.exit(1)
PY

if [[ -n "${ACTIVE_PLASMA_PID}" ]]; then
  journalctl --user _PID="${ACTIVE_PLASMA_PID}" --since "3 minutes ago" --no-pager > "${OUT_DIR}/plasma_runtime.log" || true
else
  journalctl --user -u plasma-plasmashell.service --since "3 minutes ago" --no-pager > "${OUT_DIR}/plasma_runtime.log" || true
fi

if grep -E -i "(org\.kde\.slab\.(island|deck|pager).*(Error|TypeError|ReferenceError|Cannot assign|Binding loop|No QSGTexture))|(TypeError|ReferenceError|Cannot assign|Binding loop|QML Image: Cannot open)" "${OUT_DIR}/plasma_runtime.log"; then
  echo "[FAIL] Runtime QML/texture error found in ${OUT_DIR}/plasma_runtime.log" >&2
  exit 1
fi

echo "[capture] Saved 4 Phase 8 captures + clean plasma_runtime.log in ${OUT_DIR}"
