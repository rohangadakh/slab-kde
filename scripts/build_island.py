#!/usr/bin/env python3
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from lxml import etree

from hugeicons_loader import render_hugeicon_svg

SVG_NS = "http://www.w3.org/2000/svg"
NSMAP = {None: SVG_NS}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def _new_weather_svg() -> etree._Element:
    return etree.Element(
        f"{{{SVG_NS}}}svg",
        nsmap=NSMAP,
        attrib={
            "version": "1.1",
            "width": "48",
            "height": "48",
            "viewBox": "0 0 48 48",
            "shape-rendering": "geometricPrecision",
        },
    )


def _w_el(parent: etree._Element, tag: str, **attrib: Any) -> etree._Element:
    return etree.SubElement(parent, f"{{{SVG_NS}}}{tag}", attrib={k.replace("_", "-"): str(v) for k, v in attrib.items()})


def _draw_sun(root: etree._Element, cx: int, cy: int, r: int, ink: str, sun_col: str, ray_gap: int = 3, ray_len: int = 7, sw_ray: float = 2.2, sw_sun: float = 2.0, outline: bool = False) -> None:
    import math
    for deg in range(0, 360, 45):
        rad = math.radians(deg)
        x1 = round(cx + (r + ray_gap) * math.cos(rad), 1)
        y1 = round(cy + (r + ray_gap) * math.sin(rad), 1)
        x2 = round(cx + (r + ray_len) * math.cos(rad), 1)
        y2 = round(cy + (r + ray_len) * math.sin(rad), 1)
        _w_el(root, "line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=ink, stroke_width=1.9 if outline else sw_ray, stroke_linecap="round")
    _w_el(root, "circle", cx=cx, cy=cy, r=r, fill="none" if outline else sun_col, stroke=ink, stroke_width=1.9 if outline else sw_sun)


def _draw_moon(root: etree._Element, cx: int, cy: int, ink: str, moon_col: str, star_col: str, sw_moon: float = 1.6, sw_star: float = 1.1, outline: bool = False) -> None:
    d = f"M {cx + 5} {cy - 10} A 11 11 0 1 0 {cx + 10} {cy + 5} A 8 8 0 1 1 {cx + 5} {cy - 10} Z"
    _w_el(root, "path", d=d, fill="none" if outline else moon_col, stroke=ink, stroke_width=1.8 if outline else sw_moon, stroke_linejoin="round", stroke_linecap="round")
    _w_el(root, "path", d=f"M {cx + 9} {cy - 9} L {cx + 10.5} {cy - 6} L {cx + 13.5} {cy - 4.5} L {cx + 10.5} {cy - 3} L {cx + 9} {cy} L {cx + 7.5} {cy - 3} L {cx + 4.5} {cy - 4.5} L {cx + 7.5} {cy - 6} Z", fill="none" if outline else star_col, stroke=ink, stroke_width=1.5 if outline else sw_star, stroke_linejoin="round", stroke_linecap="round")


def _draw_cloud(root: etree._Element, tx: int, ty: int, scale: float, ink: str, fill: str, sw: float = 1.9, outline: bool = False) -> None:
    g = _w_el(root, "g", transform=f"translate({tx},{ty}) scale({scale})")
    d = "M 10 26 L 34 26 A 7 7 0 0 0 35 12 A 10 10 0 0 0 16 9 A 7.5 7.5 0 0 0 10 26 Z"
    _w_el(g, "path", d=d, fill="none" if outline else fill, stroke=ink, stroke_width=1.9 if outline else sw, stroke_linejoin="round", stroke_linecap="round")


def _render_weather_icon(kind: str, c: dict[str, str], outline: bool = False) -> bytes:
    ink = c["ink"]
    yellow = c["accent_secondary"]
    cyan = c["pastel_sky"]
    lilac = c["pastel_lilac"]
    orange = c["accent_primary"]
    indigo = c["pastel_lilac"]
    white = c["surface"]
    cloud_back = c["canvas_alt"]

    root = _new_weather_svg()
    if kind == "clear-day":
        _draw_sun(root, 24, 24, 10, ink, yellow, ray_gap=4, ray_len=10, sw_ray=2.8, sw_sun=2.6, outline=outline)
    elif kind == "clear-night":
        g = _w_el(root, "g", transform="translate(-14.37,-15.6) scale(1.65)")
        _draw_moon(g, 22, 24, ink, indigo, yellow, sw_moon=1.5, sw_star=1.0, outline=outline)
    elif kind == "partly-cloudy-day":
        g = _w_el(root, "g", transform="translate(-2.3,2.7) scale(1.04)")
        _draw_sun(g, 18, 17, 7, ink, yellow, ray_gap=3, ray_len=6, sw_ray=2.0, sw_sun=1.9, outline=outline)
        _draw_cloud(g, 8, 13, 0.92, ink, white, sw=2.1, outline=outline)
    elif kind == "partly-cloudy-night":
        g = _w_el(root, "g", transform="translate(-2.8,1.7) scale(1.04)")
        _draw_moon(g, 17, 17, ink, indigo, yellow, sw_moon=1.8, sw_star=1.2, outline=outline)
        _draw_cloud(g, 8, 13, 0.92, ink, white, sw=2.1, outline=outline)
    elif kind == "overcast":
        g = _w_el(root, "g", transform="translate(-3.3,-1.0) scale(1.12)")
        _draw_cloud(g, 8, 4, 0.8, ink, cloud_back, sw=1.9, outline=outline)
        _draw_cloud(g, 3, 12, 0.95, ink, white, sw=2.0, outline=outline)
    elif kind == "fog":
        g = _w_el(root, "g", transform="translate(-3.6,-4.75) scale(1.15)")
        _draw_cloud(g, 4, 4, 0.9, ink, white, sw=2.0, outline=outline)
        for fy in (32, 37, 42):
            _w_el(g, "line", x1="10", y1=fy, x2="38", y2=fy, stroke=ink, stroke_width="2.0", stroke_linecap="round")
    elif kind in ("drizzle", "rain", "heavy-rain"):
        g = _w_el(root, "g", transform="translate(-2.8,-4.1) scale(1.1)")
        _draw_cloud(g, 4, 3, 0.94, ink, white if kind != "heavy-rain" else cloud_back, sw=2.0, outline=outline)
        xs = (15, 24, 33) if kind != "drizzle" else (18, 29)
        for rx in xs:
            if outline:
                _w_el(g, "line", x1=rx, y1="31", x2=rx - 3, y2="39", stroke=ink, stroke_width="1.9", stroke_linecap="round")
            else:
                _w_el(g, "line", x1=rx, y1="31", x2=rx - 3, y2="39", stroke=cyan, stroke_width="3.2", stroke_linecap="round")
                _w_el(g, "line", x1=rx, y1="31", x2=rx - 3, y2="39", stroke=ink, stroke_width="1.4", stroke_linecap="round")
    elif kind == "thunderstorm":
        g = _w_el(root, "g", transform="translate(-2.8,-4.1) scale(1.1)")
        _draw_cloud(g, 4, 3, 0.94, ink, cloud_back, sw=2.0, outline=outline)
        _w_el(g, "path", d="M 24 27 L 18 36 L 23 36 L 20 44 L 30 33 L 25 33 Z", fill="none" if outline else yellow, stroke=ink, stroke_width="1.9" if outline else "1.6", stroke_linejoin="round", stroke_linecap="round")
        _w_el(g, "line", x1="14", y1="31", x2="11", y2="38", stroke=ink if outline else cyan, stroke_width="1.9" if outline else "2.4", stroke_linecap="round")
        _w_el(g, "line", x1="35", y1="31", x2="32", y2="38", stroke=ink if outline else orange, stroke_width="1.9" if outline else "2.4", stroke_linecap="round")
    elif kind == "snow":
        g = _w_el(root, "g", transform="translate(-2.8,-4.1) scale(1.1)")
        _draw_cloud(g, 4, 3, 0.94, ink, white, sw=2.0, outline=outline)
        for sx, sy in ((15, 34), (24, 38), (33, 34)):
            _w_el(g, "circle", cx=sx, cy=sy, r="2.7", fill="none" if outline else lilac, stroke=ink, stroke_width="1.8" if outline else "1.3")
    else:
        _draw_sun(root, 24, 24, 11, ink, yellow, ray_gap=3, ray_len=9, sw_ray=2.4, sw_sun=2.2, outline=outline)

    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def build_metadata_json(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    isl = tokens["island"]
    payload = {
        "KPackageStructure": "Plasma/Applet",
        "KPlugin": {
            "Authors": [{"Email": m["author_email"], "Name": m["author_name"]}],
            "Category": "System Information",
            "Description": "Slab Strip dynamic island with full-bleed hero media card, wavy progress, live Open-Meteo weather, calendar, and timer",
            "Icon": "slab-bento",
            "Id": isl["applet_id"],
            "License": m["license_code"],
            "Name": isl["name"],
            "Version": m["version"],
            "Website": m["repo_url"],
        },
        "X-Plasma-API-Minimum-Version": "6.0",
    }
    return json.dumps(payload, indent=2) + "\n"


def build_main_xml(tokens: dict[str, Any]) -> str:
    isl = tokens["island"]
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<kcfg xmlns="http://www.kde.org/standards/kcfg/1.0"
      xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      xsi:schemaLocation="http://www.kde.org/standards/kcfg/1.0 http://www.kde.org/standards/kcfg/1.0/kcfg.xsd">
  <kcfgfile name=""/>
  <group name="General">
    <entry name="accentColor" type="String">
      <default>{isl['accent_primary']}</default>
    </entry>
    <entry name="compactWidth" type="Int">
      <default>{isl['compact_width']}</default>
    </entry>
    <entry name="enableMedia" type="Bool">
      <default>true</default>
    </entry>
    <entry name="enableTimer" type="Bool">
      <default>true</default>
    </entry>
    <entry name="enableVolumeHud" type="Bool">
      <default>true</default>
    </entry>
    <entry name="enablePrivacy" type="Bool">
      <default>true</default>
    </entry>
    <entry name="weatherCity" type="String">
      <default></default>
    </entry>
    <entry name="autoReturnSeconds" type="Int">
      <default>15</default>
    </entry>
    <entry name="clockFormat" type="String">
      <default>auto</default>
    </entry>
  </group>
</kcfg>
"""


def build_config_qml() -> str:
    return """import QtQuick
import org.kde.plasma.configuration

ConfigModel {
    ConfigCategory {
        name: "Slab Strip"
        icon: "preferences-desktop-theme"
        source: "configGeneral.qml"
    }
}
"""


def build_config_general_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    return f"""import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {{
    property alias cfg_accentColor: accentCombo.currentValue
    property alias cfg_compactWidth: widthSpin.value
    property alias cfg_enableMedia: mediaCheck.checked
    property alias cfg_enableTimer: timerCheck.checked
    property alias cfg_enableVolumeHud: volCheck.checked
    property alias cfg_enablePrivacy: privacyCheck.checked
    property alias cfg_weatherCity: cityField.text
    property alias cfg_autoReturnSeconds: autoReturnSpin.value
    property alias cfg_clockFormat: clockFmtCombo.currentValue

    Kirigami.FormLayout {{
        QQC2.ComboBox {{
            id: accentCombo
            Kirigami.FormData.label: "Live accent:"
            textRole: "text"
            valueRole: "value"
            model: [
                {{ text: "Coral-Vermilion ({c['accent_brand_punch']})", value: "{c['accent_brand_punch']}" }},
                {{ text: "Studio Marigold ({c['accent_secondary']})", value: "{c['accent_secondary']}" }},
                {{ text: "Soft Sea-Teal ({c['accent_tertiary_fill']})", value: "{c['accent_tertiary_fill']}" }},
                {{ text: "Studio Sage-Mint ({c['accent_mint']})", value: "{c['accent_mint']}" }}
            ]
        }}
        QQC2.SpinBox {{
            id: widthSpin
            Kirigami.FormData.label: "Idle strip width (px):"
            from: 150
            to: 240
            stepSize: 4
        }}
        QQC2.TextField {{
            id: cityField
            Kirigami.FormData.label: "Weather city:"
            placeholderText: "Auto-detect via IP if empty"
        }}
        QQC2.Label {{
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            font.pixelSize: 11
            font.hintingPreference: Font.PreferDefaultHinting
            renderType: Text.NativeRendering
            opacity: 0.78
            text: "Auto-location uses IP geolocation (get.geojs.io / ipwho.is) and Open-Meteo. Setting a manual city disables IP lookup."
        }}
        QQC2.ComboBox {{
            id: clockFmtCombo
            Kirigami.FormData.label: "Clock format:"
            textRole: "text"
            valueRole: "value"
            model: [
                {{ text: "Follow Clock Widget / System", value: "auto" }},
                {{ text: "24-hour (14:30)", value: "24h" }},
                {{ text: "12-hour (2:30 PM)", value: "12h" }}
            ]
        }}
        QQC2.SpinBox {{
            id: autoReturnSpin
            Kirigami.FormData.label: "Auto-return to time (s, 0=off):"
            from: 0
            to: 120
            stepSize: 5
        }}
        QQC2.CheckBox {{
            id: mediaCheck
            Kirigami.FormData.label: "Live Activities:"
            text: "Now Playing media & visualizer"
        }}
        QQC2.CheckBox {{
            id: timerCheck
            text: "Focus Timer & stopwatch satellite"
        }}
        QQC2.CheckBox {{
            id: volCheck
            text: "Volume HUD pulse"
        }}
        QQC2.CheckBox {{
            id: privacyCheck
            text: "Mic/Camera privacy dot"
        }}
    }}
}}
"""


def build_slab_icon_qml() -> str:
    return """import QtQuick
import QtQuick.Window

Item {
    id: iconRoot
    width: 16
    height: 16
    implicitWidth: 16
    implicitHeight: 16
    anchors.alignWhenCentered: true

    property alias source: img.source
    property alias fillMode: img.fillMode
    property alias smooth: img.smooth
    property alias mipmap: img.mipmap
    property alias asynchronous: img.asynchronous
    property alias status: img.status
    property alias sourceSize: img.sourceSize

    Image {
        id: img
        anchors.fill: parent
        sourceSize.width: Math.max(1, Math.round(iconRoot.width * (Screen.devicePixelRatio || 1)))
        sourceSize.height: Math.max(1, Math.round(iconRoot.height * (Screen.devicePixelRatio || 1)))
        fillMode: Image.PreserveAspectFit
        smooth: true
        mipmap: false
        asynchronous: false
        anchors.alignWhenCentered: true
    }
}
"""


def build_mpris_bridge_qml() -> str:
    return """import QtQuick
import org.kde.plasma.private.mpris as Mpris

Item {
    id: bridge
    visible: false
    property bool hasPlayer: model.currentPlayer !== null && model.currentPlayer !== undefined
    property bool playing: hasPlayer && model.currentPlayer.playbackStatus === Mpris.PlaybackStatus.Playing
    property string track: hasPlayer ? (model.currentPlayer.track || "") : ""
    property string artist: hasPlayer ? (model.currentPlayer.artist || "") : ""
    property string artUrl: hasPlayer ? (model.currentPlayer.artUrl ? model.currentPlayer.artUrl.toString() : "") : ""
    property bool canGoNext: hasPlayer && Boolean(model.currentPlayer.canGoNext)
    property bool canGoPrevious: hasPlayer && Boolean(model.currentPlayer.canGoPrevious)
    property bool canPlayPause: hasPlayer && Boolean(model.currentPlayer.canPlay || model.currentPlayer.canPause)
    property bool canSeek: hasPlayer && Boolean(model.currentPlayer.canSeek)
    property real positionMicros: hasPlayer && model.currentPlayer.position !== undefined ? Number(model.currentPlayer.position) : 0
    property real lengthMicros: hasPlayer && model.currentPlayer.length !== undefined ? Number(model.currentPlayer.length) : 0
    property real progress: lengthMicros > 0 ? Math.max(0, Math.min(1, positionMicros / lengthMicros)) : 0

    function selectBestPlayer() {
        if (bridge.hasPlayer && String(model.currentPlayer.track || "").length > 0 && model.currentPlayer.playbackStatus === Mpris.PlaybackStatus.Playing) {
            return
        }
        var bestPlaying = -1
        var bestTrack = -1
        for (var i = 0; i < playerScan.count; i++) {
            var it = playerScan.itemAt(i)
            if (!it) continue
            if (it.isPlaying && it.hasTrack) {
                bestPlaying = i
                break
            }
            if (bestTrack < 0 && it.hasTrack) {
                bestTrack = i
            }
        }
        var target = bestPlaying >= 0 ? bestPlaying : bestTrack
        if (target >= 0 && Number(model.currentIndex) !== target) {
            model.currentIndex = target
        }
    }

    Mpris.Mpris2Model {
        id: model
        onCurrentPlayerChanged: Qt.callLater(bridge.selectBestPlayer)
    }

    Repeater {
        id: playerScan
        model: model
        Item {
            readonly property bool isPlaying: model.playbackStatus === Mpris.PlaybackStatus.Playing
            readonly property bool hasTrack: String(model.track || "").length > 0
            onIsPlayingChanged: Qt.callLater(bridge.selectBestPlayer)
            onHasTrackChanged: Qt.callLater(bridge.selectBestPlayer)
            Component.onCompleted: Qt.callLater(bridge.selectBestPlayer)
        }
        onCountChanged: Qt.callLater(bridge.selectBestPlayer)
    }

    Timer {
        interval: 1000
        running: bridge.hasPlayer && bridge.playing
        repeat: true
        onTriggered: {
            if (model.currentPlayer && model.currentPlayer.updatePosition) {
                model.currentPlayer.updatePosition()
            }
        }
    }

    function playPause() {
        if (hasPlayer && model.currentPlayer.PlayPause) {
            model.currentPlayer.PlayPause()
        }
    }
    function next() {
        if (canGoNext && model.currentPlayer.Next) {
            model.currentPlayer.Next()
        }
    }
    function previous() {
        if (canGoPrevious && model.currentPlayer.Previous) {
            model.currentPlayer.Previous()
        }
    }
    function seekToFraction(frac) {
        if (!hasPlayer || !canSeek || lengthMicros <= 0) {
            return
        }
        var clamped = Math.max(0, Math.min(1, frac))
        var target = Math.round(clamped * lengthMicros)
        var delta = target - Math.round(positionMicros)
        if (model.currentPlayer.Seek) {
            model.currentPlayer.Seek(delta)
            if (model.currentPlayer.updatePosition) {
                model.currentPlayer.updatePosition()
            }
        }
    }
}
"""


def build_notification_bridge_qml() -> str:
    return """import QtQuick
import org.kde.notificationmanager as NotifManager

Item {
    id: nbridge
    visible: false
    property bool ready: false
    property int latestId: 0
    property string latestSummary: ""
    property string latestBody: ""
    property string latestIconName: ""
    signal alertArrived(int nid, string summary, string body, string iconName)

    Timer {
        interval: 600
        running: true
        repeat: false
        onTriggered: nbridge.ready = true
    }

    NotifManager.Notifications {
        id: notifModel
        showExpired: false
        showDismissed: false
        urgencies: NotifManager.Notifications.LowUrgency | NotifManager.Notifications.NormalUrgency | NotifManager.Notifications.CriticalUrgency
        limit: 5

        onRowsInserted: function(parent, first, last) {
            if (!nbridge.ready) return
            var suppressIds = []
            for (var r = first; r <= last; r++) {
                var idx = notifModel.index(r, 0, parent)
                var nid = Number(notifModel.data(idx, NotifManager.Notifications.IdRole) || 0)
                var sum = String(notifModel.data(idx, NotifManager.Notifications.SummaryRole) || "")
                var body = String(notifModel.data(idx, NotifManager.Notifications.BodyRole) || "")
                var appIcon = String(notifModel.data(idx, NotifManager.Notifications.ApplicationIconNameRole) || "")
                var ico = String(notifModel.data(idx, NotifManager.Notifications.IconNameRole) || "")
                var iconUse = ico.length > 0 ? ico : appIcon
                if (sum.length === 0) {
                    sum = String(notifModel.data(idx, NotifManager.Notifications.ApplicationNameRole) || "Notification")
                }
                if ((sum.length > 0 || body.length > 0) && !NotifManager.Server.inhibited) {
                    nbridge.latestId = nid
                    nbridge.latestSummary = sum
                    nbridge.latestBody = body
                    nbridge.latestIconName = iconUse
                    nbridge.alertArrived(nid, sum, body, iconUse)
                    var urg = Number(notifModel.data(idx, NotifManager.Notifications.UrgencyRole) || 1)
                    var act = notifModel.data(idx, NotifManager.Notifications.ActionNamesRole) || []
                    if (urg !== NotifManager.Notifications.CriticalUrgency && !(act && act.length > 0)) suppressIds.push(nid)
                }
            }
            for (var s = 0; s < suppressIds.length; s++) nbridge.expireById(suppressIds[s])
        }
    }

    NotifManager.Notifications {
        id: lookupModel
        showExpired: true
        showDismissed: false
        urgencies: NotifManager.Notifications.LowUrgency | NotifManager.Notifications.NormalUrgency | NotifManager.Notifications.CriticalUrgency
        limit: 15
    }

    function expireById(targetId) {
        var cnt = notifModel.rowCount()
        for (var i = 0; i < cnt; i++) {
            var idx = notifModel.index(i, 0)
            var nid = Number(notifModel.data(idx, NotifManager.Notifications.IdRole) || 0)
            if (nid === targetId) {
                notifModel.expire(idx)
                return
            }
        }
    }

    function activateLatestToast() {
        var models = [notifModel, lookupModel]
        for (var m = 0; m < models.length; m++) {
            var mod = models[m]
            var cnt = mod.rowCount()
            for (var i = 0; i < cnt; i++) {
                var idx = mod.index(i, 0)
                var nid = Number(mod.data(idx, NotifManager.Notifications.IdRole) || 0)
                if (nid === nbridge.latestId) {
                    if (Boolean(mod.data(idx, NotifManager.Notifications.HasDefaultActionRole))) {
                        mod.invokeDefaultAction(idx, NotifManager.Notifications.None)
                    }
                    if (m === 0) {
                        mod.expire(idx)
                    }
                    return
                }
            }
        }
    }

    function dismissLatest() {
        var cnt = notifModel.rowCount()
        if (cnt <= 0) return
        for (var i = 0; i < cnt; i++) {
            var idx = notifModel.index(i, 0)
            var nid = Number(notifModel.data(idx, NotifManager.Notifications.IdRole) || 0)
            if (nid === nbridge.latestId || i === 0) {
                notifModel.expire(idx)
                return
            }
        }
    }
}
"""


def build_volume_bridge_qml() -> str:
    return """import QtQuick
import org.kde.plasma.private.volume as PlasmaVolume

Item {
    id: vbridge
    visible: false
    property var sink: PlasmaVolume.PreferredDevice.sink
    property var source: PlasmaVolume.PreferredDevice.source
    property bool available: sink !== null && sink !== undefined
    property int volumePercent: available ? Math.min(100, Math.max(0, Math.round((sink.volume / 65536.0) * 100))) : 60
    property bool muted: available ? Boolean(sink.muted) : false
    property bool micUnmuted: source !== null && source !== undefined ? !Boolean(source.muted) : false
    property string sinkLabel: {
        if (!available) return "Speaker"
        var raw = sink.description || sink.name || "Speaker"
        var low = String(raw).toLowerCase()
        if (low.indexOf("headphone") !== -1 || low.indexOf("headset") !== -1 || low.indexOf("buds") !== -1) return "Headphones"
        if (low.indexOf("hdmi") !== -1 || low.indexOf("displayport") !== -1) return "HDMI"
        if (low.indexOf("bluetooth") !== -1) return "Bluetooth"
        return "Speaker"
    }
    property bool initialized: false

    signal hudPulse()

    PlasmaVolume.GlobalConfig {
        id: paConfig
        Component.onCompleted: {
            if (paConfig.volumeOsd || paConfig.muteOsd) {
                paConfig.volumeOsd = false
                paConfig.muteOsd = false
                if (typeof paConfig.saveChanges === "function") {
                    paConfig.saveChanges()
                } else if (typeof paConfig.save === "function") {
                    paConfig.save()
                }
            }
        }
    }

    property bool micActive: false

    PlasmaVolume.SourceOutputModel {
        id: soModel
    }

    PlasmaVolume.PulseObjectFilterModel {
        id: filteredMicModel
        filters: [
            { role: "VirtualStream", value: false },
            { role: "Corked", value: false }
        ]
        sourceModel: soModel
    }

    function syncMicActive() {
        var next = filteredMicModel.rowCount() > 0
        if (micActive !== next) {
            micActive = next
        }
    }

    Connections {
        target: filteredMicModel
        function onRowsInserted() { vbridge.syncMicActive() }
        function onRowsRemoved() { vbridge.syncMicActive() }
        function onModelReset() { vbridge.syncMicActive() }
        function onLayoutChanged() { vbridge.syncMicActive() }
    }

    Timer {
        interval: 600
        running: true
        repeat: false
        onTriggered: {
            vbridge.initialized = true
            vbridge.syncMicActive()
        }
    }

    onVolumePercentChanged: {
        if (available && initialized) {
            hudPulse()
        }
    }
    onMutedChanged: {
        if (available && initialized) {
            hudPulse()
        }
    }

    function setVolumePercent(pct) {
        if (!available) {
            return
        }
        var clamped = Math.max(0, Math.min(100, pct))
        if (sink.volumeWritable === undefined || sink.volumeWritable) {
            sink.volume = Math.round((clamped / 100.0) * 65536.0)
            if (clamped > 0 && sink.muted) {
                sink.muted = false
            }
        }
    }

    function toggleMute() {
        if (PlasmaVolume.GlobalService && PlasmaVolume.GlobalService.globalMuteSinks) {
            PlasmaVolume.GlobalService.globalMuteSinks()
        } else if (available) {
            sink.muted = !sink.muted
        }
    }

    function stepUp() {
        if (PlasmaVolume.GlobalService && PlasmaVolume.GlobalService.volumeUp) {
            PlasmaVolume.GlobalService.volumeUp()
        } else {
            setVolumePercent(volumePercent + 5)
        }
    }

    function stepDown() {
        if (PlasmaVolume.GlobalService && PlasmaVolume.GlobalService.volumeDown) {
            PlasmaVolume.GlobalService.volumeDown()
        } else {
            setVolumePercent(volumePercent - 5)
        }
    }
}
"""


def build_battery_bridge_qml() -> str:
    return """import QtQuick
import org.kde.plasma.private.battery as BatteryPlugin

Item {
    id: bbridge
    visible: false
    property bool hasBattery: batModel.hasBatteries && batModel.percent > 0
    property bool pluggedIn: batModel.pluggedIn
    property int percent: hasBattery ? Math.round(batModel.percent) : 100

    BatteryPlugin.BatteryControlModel {
        id: batModel
    }
}
"""


def build_weather_bridge_qml() -> str:
    return """import QtQuick
import org.kde.plasma.plasma5support as Plasma5Support

Item {
    id: wbridge
    visible: false
    property bool _updatingCity: false
    property string cityQuery: ""
    property string scriptPath: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_weather.py"))
    property bool loading: false
    property bool ok: false
    property bool needsCity: false
    property string city: "Local"
    property int temp: 24
    property bool tempValid: false
    property int feelsLike: 24
    property int humidity: 50
    property int windKmh: 8
    property string condition: "Clear Sky"
    property string iconName: "clear-day"
    property string updatedAt: "--:--"
    property real lastRefreshMs: 0
    property var hourly: [
        { label: "+3h", time: "+3h", temp: 25, icon: "clear-day", condition: "Clear Sky" },
        { label: "+6h", time: "+6h", temp: 23, icon: "partly-cloudy-day", condition: "Partly Cloudy" },
        { label: "+9h", time: "+9h", temp: 20, icon: "clear-night", condition: "Clear Sky" },
        { label: "+12h", time: "+12h", temp: 18, icon: "clear-night", condition: "Clear Sky" }
    ]

    function shellQuote(s) {
        return "'" + String(s).replace(/'/g, "'\\\\''") + "'"
    }

    function localPathFromUrl(rawUrl) {
        var s = String(rawUrl || "")
        if (s.indexOf("file://") === 0) s = s.substring(7)
        try {
            return decodeURIComponent(s)
        } catch (e) {
            return s
        }
    }

    function refresh(force) {
        loading = true
        var cmd = "python3 " + shellQuote(scriptPath)
        if (cityQuery.length > 0) {
            cmd += " --city " + shellQuote(cityQuery)
        }
        if (force) {
            cmd += " --force"
        }
        weatherDs.connectSource(cmd)
    }

    function saveCity(q) {
        var nextCity = String(q || "").trim()
        _updatingCity = true
        try {
            if (cityQuery !== nextCity) {
                cityQuery = nextCity
            }
        } finally {
            _updatingCity = false
        }
        loading = true
        var cmd = "python3 " + shellQuote(scriptPath) + " --set-city " + shellQuote(nextCity) + " --force"
        weatherDs.connectSource(cmd)
    }

    function refreshIfStale() {
        if ((Date.now() - lastRefreshMs) > 900000) {
            refresh(false)
        }
    }

    Component.onCompleted: refresh(false)
    onCityQueryChanged: { if (!_updatingCity) refresh(false) }

    Timer {
        interval: 1200000
        running: true
        repeat: true
        onTriggered: wbridge.refresh(false)
    }

    Plasma5Support.DataSource {
        id: weatherDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            wbridge.loading = false
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (out.length > 0) {
                try {
                    var parsed = JSON.parse(out)
                    wbridge.ok = Boolean(parsed.ok)
                    wbridge.needsCity = Boolean(parsed.needs_city)
                    wbridge.city = String(parsed.city || (parsed.needs_city ? "Set City" : "Local"))
                    wbridge.tempValid = (parsed.temp !== null && parsed.temp !== undefined)
                    wbridge.temp = wbridge.tempValid ? Math.round(Number(parsed.temp)) : 0
                    wbridge.feelsLike = (parsed.feels_like !== null && parsed.feels_like !== undefined) ? Math.round(Number(parsed.feels_like)) : wbridge.temp
                    wbridge.humidity = Math.round(Number(parsed.humidity || 0))
                    wbridge.windKmh = Math.round(Number(parsed.wind_kmh || 0))
                    wbridge.condition = String(parsed.condition || "Clear Sky")
                    wbridge.iconName = String(parsed.icon || "clear-day")
                    wbridge.updatedAt = String(parsed.updated || "--:--")
                    wbridge.lastRefreshMs = Date.now()
                    if (parsed.hourly && parsed.hourly.length > 0) {
                        wbridge.hourly = parsed.hourly
                    }
                } catch (e) {
                }
            }
            disconnectSource(sourceName)
        }
    }
}
"""


def build_main_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    dk = tokens.get("dark", {})
    t = tokens["typography"]
    isl = tokens["island"]
    rad = tokens["radii"]
    return f"""import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import QtQuick.Effects
import QtQuick.Controls as QQC2
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.plasma.private.keyboardindicator as KeyIndicator
import org.kde.plasma.networkmanagement as PlasmaNM
import org.kde.bluezqt as BluezQt
import org.kde.taskmanager as TaskManager
import org.kde.kirigami as Kirigami

PlasmoidItem {{
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.constraintHints: Plasmoid.CanFillArea
    toolTipMainText: ""
    toolTipSubText: ""

    property string accentColor: Plasmoid.configuration.accentColor || "{isl['accent_primary']}"
    property int idleWidth: Plasmoid.configuration.compactWidth || {isl['compact_width']}
    property bool mediaEnabled: Plasmoid.configuration.enableMedia !== false
    property bool timerEnabled: Plasmoid.configuration.enableTimer !== false
    property bool volumeHudEnabled: Plasmoid.configuration.enableVolumeHud !== false
    property bool privacyEnabled: Plasmoid.configuration.enablePrivacy !== false
    property string weatherCityCfg: Plasmoid.configuration.weatherCity || ""
    property int autoReturnSeconds: Plasmoid.configuration.autoReturnSeconds !== undefined ? Plasmoid.configuration.autoReturnSeconds : 15

    readonly property bool isDark: (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5
    readonly property color cInkOnAccent: "#1C1B19"
    readonly property color cHoverNeutral: isDark ? "{dk['hover_neutral']}" : "{c['tint_yellow']}"
    readonly property string inkColor: isDark ? "{dk['ink_primary']}" : "{c['ink']}"
    readonly property string frameColor: isDark ? "{dk['border_primary']}" : "{c['ink']}"
    readonly property string shadowHardColor: isDark ? "{dk['shadow_hard']}" : "{c['ink']}"
    readonly property string barBgColor: isDark ? "{dk['surface_topbar']}" : "{c['surface_topbar']}"
    readonly property string barHoverColor: isDark ? "{dk['hover_neutral']}" : "{c['surface_topbar_hover']}"
    readonly property string barMutedColor: isDark ? "{dk['surface_muted']}" : "{c['surface_topbar_muted']}"
    readonly property string seaTealText: isDark ? "{dk['pastel_sky']}" : "{c['accent_link_text']}"
    readonly property string creamColor: isDark ? "{dk['surface_canvas']}" : "{c['canvas']}"
    readonly property string altPaperColor: isDark ? "{dk['surface_sidebar_recessed']}" : "{c['canvas_alt']}"
    readonly property string surfaceColor: isDark ? "{dk['surface_card']}" : "{c['surface']}"
    readonly property string signalYellow: "{c['accent_primary']}"
    readonly property string selectionSoft: isDark ? "{dk['hover_neutral']}" : "{c['accent_selection_soft']}"
    readonly property string coralAccent: "{c['pastel_coral']}"
    readonly property string skyAccent: "{c['pastel_sky']}"
    readonly property string cyanAccent: "{c['pastel_sky']}"
    readonly property string mintAccent: "{c['accent_mint']}"
    readonly property string lilacAccent: "{c['pastel_lilac']}"
    readonly property string mintHoverTint: "#9EF0D6"
    readonly property string mintWashTint: isDark ? "{dk['focus_dnd_off_hover']}" : "#D0F9EB"
    readonly property string skyHoverTint: "#B8D2FF"
    readonly property string lilacHoverTint: "#DFC4FA"
    readonly property string yellowHoverTint: "#FFEB99"
    readonly property string coralHoverTint: "#FFBCAE"
    readonly property string dangerPressColor: "{c['accent_danger_pressed']}"
    readonly property string tintYellow: "{c['tint_yellow']}"
    readonly property string subtleDivider: isDark ? "{dk['border_subtle']}" : "#C9C0B3"
    readonly property string mutedInk: isDark ? "{dk['ink_muted']}" : "{c['ink_inactive']}"
    readonly property string overflowInk: isDark ? "{dk['ink_muted']}" : "{c['ink_overflow']}"
    readonly property string dateColor: isDark ? "{dk['ink_muted']}" : "{c['ink_topbar_muted']}"
    readonly property string errorText: isDark ? "{dk['danger']}" : "{c['negative_text']}"
    readonly property string mediaBaseColor: "{isl['media_base']}"
    readonly property string mediaDiscColor: isDark ? "{dk['surface_muted']}" : "{isl['media_disc']}"
    readonly property string mediaArtistColor: "{isl['media_artist']}"
    readonly property string uiFont: "{t['ui_font']}"
    readonly property string monoFont: "{t['mono_font']}"
    readonly property int rPopup: {rad['radius_popup']}
    readonly property int rInner: {rad['radius_popup_inner']}
    readonly property int rCard: {rad['radius_card']}
    readonly property int rCtrl: {rad['radius_control']}
    readonly property int rMicro: {rad['radius_micro']}

    property string clockText: Qt.formatTime(new Date(), "HH:mm")
    property int clockHour24: new Date().getHours()
    property bool locale12Hour: false
    property bool clockFormatKnown: false
    property bool clockFormatUse24: true
    property bool clockFmtReady: false
    readonly property string clockFormatPref: String(Plasmoid.configuration.clockFormat || "auto")
    readonly property bool use24HourClock: clockFormatPref === "24h" ? true : (clockFormatPref === "12h" ? false : (clockFormatKnown ? clockFormatUse24 : !locale12Hour))
    readonly property bool is12Hour: !use24HourClock
    readonly property string ampmText: clockHour24 < 12 ? "AM" : "PM"
    onClockFormatPrefChanged: {{
        if (clockFormatPref === "24h" || clockFormatPref === "12h") {{
            var nextUse24 = (clockFormatPref === "24h")
            root.clockFormatKnown = true
            root.clockFormatUse24 = nextUse24
            if (root.clockFmtReady) {{
                root.saveClockFormat(nextUse24)
            }}
        }}
        root.syncClockDisplay(new Date())
    }}
    property string dateShortText: Qt.formatDate(new Date(), "MMM dd").toUpperCase()
    property string focusedMode: "calendar"
    property string activeTab: "calendar"
    property int tabDirection: 1
    readonly property var tabOrder: ["media", "weather", "calendar", "timer"]
    property bool cityEditing: false
    property bool leftSatHovered: false
    property bool centerPillHovered: false
    property bool rightSatHovered: false
    readonly property bool pillHovered: leftSatHovered || centerPillHovered || rightSatHovered
    readonly property bool isNonDefaultView: focusedMode !== "calendar" || activeTab !== "calendar" || calSubView !== 0

    property int calYear: new Date().getFullYear()
    property int calMonth: new Date().getMonth()
    property int lastCalYear: -1
    property int lastCalMonth: -1
    property int lastCalDay: -1
    property var calendarCells: []
    readonly property var monthNames: ["JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER"]

    property bool hudVisible: false
    property string toastText: ""
    property string toastIcon: (root.isDark ? "../icons/bat-full-ink-chalk.svg" : "../icons/bat-full-ink.svg")
    property string toastBgColor: signalYellow
    property string toastFgColor: inkColor
    property bool toastVisible: false
    property string reminderToastDateKey: ""
    property string lastCheckedMinute: ""
    property bool reminderBootDone: false
    property bool alertVisible: false
    property string alertTitle: ""
    property string alertBody: ""
    property string alertIcon: ""
    property bool hasFullscreenWindow: false
    property bool camActive: false
    property bool camInitialized: false
    property string updateState: "idle"
    property int updateCount: 0
    property bool updatesInitialized: false
    property var plannerTasks: []
    property var plannerEvents: ({{}})
    property int calSubView: 0
    property int calSubDir: 1
    property string selectedDateKey: ""
    property string cachedArtUrl: ""
    property string cachedTrackKey: ""
    property bool keysInitialized: false
    property bool batInitialized: false
    property bool connInitialized: false
    property int prevBatteryPct: -1
    property bool lastNetConnected: false
    property bool lastWifiEnabled: true
    property bool lastBtOperational: false
    property string lastBtConnectedNames: ""

    function localPathFromUrl(rawUrl) {{
        var s = String(rawUrl || "")
        if (s.indexOf("file://") === 0) s = s.substring(7)
        try {{
            return decodeURIComponent(s)
        }} catch (e) {{
            return s
        }}
    }}

    readonly property string privacyScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_privacy.py"))
    readonly property string updatesScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_updates.py"))
    readonly property string plannerScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_planner.py"))
    readonly property int openTaskCount: {{
        var n = 0
        for (var i = 0; i < plannerTasks.length; i++) {{
            if (!Boolean(plannerTasks[i].done)) n += 1
        }}
        return n
    }}

    property int timerSeconds: 0
    property int timerInitialSeconds: 1500
    property bool timerRunning: false
    property bool stopwatchMode: false
    property double timerEndEpochMs: 0
    property double stopwatchStartEpochMs: 0
    property int stopwatchBaseSeconds: 0

    property real timerPendingUntil: 0
    property real timerLastClaimMs: 0
    readonly property string timerStateScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_timer_state.py"))
    function timerStateCmd(rest) {{
        var base = "python3 " + shellQuote(timerStateScript) + " " + rest
        var xdgPath = "${{XDG_DATA_HOME:-$HOME/.local/share}}/slab-light/scripts/slab_timer_state.py"
        var xdg = "python3 \\\"" + xdgPath + "\\\" " + rest
        return "(test -f \\\"" + xdgPath + "\\\" && " + xdg + ") || " + base
    }}
    function pushTimerState(rest) {{
        timerPendingUntil = Date.now() + 1200
        timerStateDs.connectSource(timerStateCmd(rest))
    }}
    function pollTimerState() {{ timerStateDs.connectSource(timerStateCmd("get")) }}
    function claimTimerEnd(endMs) {{
        if (endMs <= 0 || endMs === timerLastClaimMs) return
        timerLastClaimMs = endMs
        timerClaimDs.connectSource(timerStateCmd("mark-notified " + endMs))
    }}
    function applyTimerState(obj) {{
        if (!obj || obj.ok === false) return
        if (Date.now() < timerPendingUntil) {{ if (Number(obj.due_end_ms || 0) > 0) claimTimerEnd(Number(obj.due_end_ms)); return }}
        var wasRunning = timerRunning
        var mode = String(obj.mode || "stopwatch")
        stopwatchMode = mode === "stopwatch"
        var running = Boolean(obj.running)
        if (stopwatchMode) {{
            var elapsedMs = Number(obj.sw_elapsed_ms || 0)
            stopwatchBaseSeconds = Math.floor(elapsedMs / 1000)
            if (running) stopwatchStartEpochMs = Date.now() - (elapsedMs % 1000)
            timerSeconds = stopwatchBaseSeconds
            timerRunning = running
        }} else {{
            var totalSec = Number(obj.timer_total_sec || 1500)
            if (totalSec > 0) timerInitialSeconds = totalSec
            timerSeconds = Number(obj.timer_live_remaining_sec || 0)
            timerEndEpochMs = running ? Number(obj.timer_end_ms || 0) : 0
            timerRunning = running
        }}
        if (Number(obj.due_end_ms || 0) > 0) claimTimerEnd(Number(obj.due_end_ms))
        if (running && !wasRunning && !expanded && timerEnabled) focusedMode = "timer"
    }}
    Timer {{
        interval: (timerRunning || expanded) ? 2000 : 30000
        running: timerEnabled
        repeat: true
        triggeredOnStart: true
        onTriggered: pollTimerState()
    }}
    Plasma5Support.DataSource {{
        id: clockFormatDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            disconnectSource(sourceName)
            if (out.length === 0) return
            try {{
                var obj = JSON.parse(out)
                if (obj && obj.use24Hour !== undefined) {{
                    root.clockFormatKnown = true
                    root.clockFormatUse24 = Boolean(obj.use24Hour)
                }}
            }} catch (e) {{}}
        }}
    }}
    Plasma5Support.DataSource {{
        id: tempUnitDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            disconnectSource(sourceName)
            if (out.length === 0) return
            try {{
                var obj = JSON.parse(out)
                var u = (obj && typeof obj.temp_unit === "string") ? obj.temp_unit.trim().toUpperCase() : "C"
                root.tempUnit = (u === "F") ? "F" : "C"
            }} catch (e) {{
                root.tempUnit = "C"
            }}
        }}
    }}
    Plasma5Support.DataSource {{
        id: timerStateDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            disconnectSource(sourceName)
            if (out.length === 0) return
            try {{ applyTimerState(JSON.parse(out)) }} catch (e) {{}}
        }}
    }}
    Plasma5Support.DataSource {{
        id: timerClaimDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            disconnectSource(sourceName)
            if (out.length === 0) return
            try {{
                var obj = JSON.parse(out)
                if (obj && obj.claimed) triggerToast("TIMER DONE", "../icons/timer-ink.svg", root.signalYellow, root.inkColor, 2500)
            }} catch (e) {{}}
        }}
    }}

    readonly property bool hasMediaPlaying: mediaEnabled && mprisLoader.item !== null && Boolean(mprisLoader.item.playing)
    readonly property bool hasMediaPlayer: mediaEnabled && mprisLoader.item !== null && Boolean(mprisLoader.item.hasPlayer)
    readonly property bool hasActiveTrack: hasMediaPlayer && String(mprisLoader.item.track || "").length > 0
    readonly property string mediaTitle: hasActiveTrack ? mprisLoader.item.track : "Ready for Playback"
    readonly property string mediaArtist: (hasActiveTrack && mprisLoader.item.artist) ? mprisLoader.item.artist : "Slab Studio Audio"
    readonly property string rawTrackKey: hasActiveTrack ? (mediaTitle + "::" + mediaArtist) : ""
    readonly property string rawArtUrl: (hasActiveTrack && mprisLoader.item && mprisLoader.item.artUrl) ? String(mprisLoader.item.artUrl) : ""
    readonly property string mediaArtUrl: cachedArtUrl
    onRawTrackKeyChanged: syncMediaCache()
    onRawArtUrlChanged: syncMediaCache()
    onHasActiveTrackChanged: syncMediaCache()
    readonly property real mediaProgress: (mprisLoader.item && mprisLoader.item.lengthMicros > 0) ? mprisLoader.item.progress : 0.0
    readonly property real mediaPosMicros: (mprisLoader.item && mprisLoader.item.positionMicros !== undefined) ? mprisLoader.item.positionMicros : 0
    readonly property real mediaLenMicros: (mprisLoader.item && mprisLoader.item.lengthMicros !== undefined) ? mprisLoader.item.lengthMicros : 0
    readonly property int volPercent: (volumeLoader.item && volumeLoader.item.available) ? volumeLoader.item.volumePercent : 60
    readonly property bool volMuted: (volumeLoader.item && volumeLoader.item.muted) ? true : false
    readonly property string audioSinkName: (volumeLoader.item && volumeLoader.item.sinkLabel) ? volumeLoader.item.sinkLabel : "Speaker"
    readonly property bool hasBattery: batteryLoader.item !== null && Boolean(batteryLoader.item.hasBattery)
    readonly property bool pluggedIn: hasBattery && Boolean(batteryLoader.item.pluggedIn)
    readonly property int batteryPercent: (batteryLoader.item && batteryLoader.item.percent !== undefined) ? batteryLoader.item.percent : 100
    readonly property bool micActive: volumeLoader.item !== null && Boolean(volumeLoader.item.micActive)
    readonly property bool effectivePrivacy: privacyEnabled && (micActive || camActive)
    readonly property bool hasActiveTimer: timerEnabled && (timerRunning || timerSeconds > 0)

    property string tempUnit: "C"
    readonly property int weatherTemp: weatherLoader.item ? weatherLoader.item.temp : 24
    readonly property bool weatherTempValid: weatherLoader.item ? Boolean(weatherLoader.item.tempValid) : false
    readonly property int weatherFeels: weatherLoader.item ? weatherLoader.item.feelsLike : 24
    readonly property int weatherHum: weatherLoader.item ? weatherLoader.item.humidity : 50
    readonly property int weatherWind: weatherLoader.item ? weatherLoader.item.windKmh : 8
    readonly property string weatherCity: weatherLoader.item ? weatherLoader.item.city : "Local"
    readonly property string weatherCondition: weatherLoader.item ? weatherLoader.item.condition : "Clear Sky"
    readonly property string weatherIconName: weatherLoader.item ? weatherLoader.item.iconName : "clear-day"
    readonly property string weatherUpdated: weatherLoader.item ? weatherLoader.item.updatedAt : "--:--"
    readonly property bool weatherLoading: weatherLoader.item ? weatherLoader.item.loading : false
    readonly property bool weatherNeedsCity: weatherLoader.item ? weatherLoader.item.needsCity : false
    readonly property var weatherHourly: weatherLoader.item ? weatherLoader.item.hourly : []

    readonly property string leftSatMode: focusedMode === "media" ? "weather" : "media"
    readonly property string rightSatMode: focusedMode === "timer" ? "calendar" : "timer"

    function syncMediaCache() {{
        if (!hasActiveTrack) {{
            if (cachedArtUrl !== "") cachedArtUrl = ""
            if (cachedTrackKey !== "") cachedTrackKey = ""
            return
        }}
        if (rawTrackKey !== cachedTrackKey) {{
            cachedTrackKey = rawTrackKey
        }}
        if (rawArtUrl !== "" && cachedArtUrl !== rawArtUrl) {{
            cachedArtUrl = rawArtUrl
        }}
    }}

    function detect12Hour(now) {{
        try {{
            var s = Qt.formatTime(now, Locale.ShortFormat)
            return s.indexOf("AP") >= 0 || s.indexOf("ap") >= 0
        }} catch (e) {{
            return false
        }}
    }}
    function formatTemp(cVal) {{
        if (cVal === null || cVal === undefined || isNaN(Number(cVal))) return "--°"
        var num = Number(cVal)
        var v = tempUnit === "F" ? Math.round(num * 9 / 5 + 32) : Math.round(num)
        return v + "°"
    }}
    function formatWind(kmhVal) {{
        if (!weatherTempValid && kmhVal === 0) return "--"
        if (tempUnit === "F") return Math.round(Number(kmhVal) * 0.621371) + " mph"
        return Math.round(Number(kmhVal)) + " km/h"
    }}
    function refreshTempUnit() {{
        var code = "import os,json\\np=os.path.join(os.environ.get('XDG_STATE_HOME',os.path.expanduser('~/.local/state')),'slab-light','hub_config.json')\\nu='C'\\ntry:\\n with open(p,'r',encoding='utf-8') as f:\\n  d=json.load(f)\\n if isinstance(d,dict):\\n  v=str(d.get('temp_unit','C')).strip().upper()\\n  if v in ('C','F'):\\n   u=v\\nexcept Exception:\\n pass\\nprint(json.dumps({{'temp_unit':u}}))"
        tempUnitDs.connectSource("python3 -c " + shellQuote(code))
    }}
    function refreshClockFormat() {{
        var code = "import os,json,sys; p=os.path.join(os.environ.get('XDG_STATE_HOME', os.path.expanduser('~/.local/state')), 'slab-light', 'clock_format.json'); print(json.dumps({{'use24Hour': json.load(open(p)).get('use24Hour', True)}}) if os.path.isfile(p) else '')"
        clockFormatDs.connectSource("python3 -c " + shellQuote(code))
    }}
    function saveClockFormat(nextUse24) {{
        var code = "import json,os,sys,tempfile\nd=os.path.join(os.environ.get('XDG_STATE_HOME',os.path.expanduser('~/.local/state')),'slab-light')\nos.makedirs(d,exist_ok=True)\np=os.path.join(d,'clock_format.json')\ndata=json.dumps({{'use24Hour':sys.stdin.read().strip()=='true'}}).encode('utf-8')\nfd,t=tempfile.mkstemp(dir=d,prefix='.clock_format.',suffix='.tmp')\ntry:\n with os.fdopen(fd,'wb') as fh:\n  fd=-1\n  fh.write(data)\n  fh.flush()\n  os.fsync(fh.fileno())\n os.replace(t,p)\nexcept BaseException:\n if fd>=0:\n  os.close(fd)\n try:\n  os.unlink(t)\n except OSError:\n  pass\n raise\n"
        clockFormatDs.connectSource("printf '%s' " + (nextUse24 ? "true" : "false") + " | python3 -c " + shellQuote(code))
    }}
    function syncClockDisplay(now) {{
        root.clockHour24 = now.getHours()
        root.locale12Hour = root.detect12Hour(now)
        if (root.is12Hour) {{
            var h12 = now.getHours() % 12
            if (h12 === 0) h12 = 12
            root.clockText = h12 + ":" + Qt.formatTime(now, "mm")
        }} else {{
            root.clockText = Qt.formatTime(now, "HH:mm")
        }}
        root.dateShortText = Qt.formatDate(now, "MMM dd").toUpperCase()
    }}
    function pad2(v) {{
        return v < 10 ? ("0" + v) : String(v)
    }}

    function makeDateKey(y, m, d) {{
        return y + "-" + pad2(m + 1) + "-" + pad2(d)
    }}

    function formatDateHeader(dkey) {{
        var parts = String(dkey || "").split("-")
        if (parts.length !== 3) return String(dkey || "")
        var mIdx = parseInt(parts[1], 10) - 1
        var mShort = (mIdx >= 0 && mIdx < 12) ? monthNames[mIdx].slice(0, 3) : parts[1]
        return mShort + " " + parseInt(parts[2], 10)
    }}

    function shellQuote(s) {{
        return "'" + String(s || "").replace(/'/g, "'\\\\''") + "'"
    }}

    function runPlanner(argsStr) {{
        plannerProbe.connectSource("python3 " + shellQuote(root.plannerScript) + " " + argsStr)
    }}

    function addPlannerTask(txt) {{
        var clean = String(txt || "").trim()
        if (clean.length === 0) return
        runPlanner("add-task " + shellQuote(clean))
    }}

    function togglePlannerTask(tid) {{
        runPlanner("toggle-task " + shellQuote(tid))
    }}

    function deletePlannerTask(tid) {{
        runPlanner("delete-task " + shellQuote(tid))
    }}

    function addPlannerEvent(dkey, tm, title) {{
        var clean = String(title || "").trim()
        if (clean.length === 0 || !dkey) return
        runPlanner("add-event " + shellQuote(dkey) + " " + shellQuote(String(tm || "").trim()) + " " + shellQuote(clean))
    }}

    function deletePlannerEvent(dkey, eid) {{
        runPlanner("delete-event " + shellQuote(dkey) + " " + shellQuote(eid))
    }}

    function rebuildCalendar(force) {{
        var today = new Date()
        var ty = today.getFullYear()
        var tm = today.getMonth()
        var td = today.getDate()
        if (!force && lastCalYear === calYear && lastCalMonth === calMonth && lastCalDay === td && calendarCells.length === 42) {{
            return
        }}
        var first = new Date(calYear, calMonth, 1)
        var startOffset = (first.getDay() + 6) % 7
        var daysInMonth = new Date(calYear, calMonth + 1, 0).getDate()
        var prevMonthDays = new Date(calYear, calMonth, 0).getDate()
        var prevY = calMonth === 0 ? (calYear - 1) : calYear
        var prevM = calMonth === 0 ? 11 : (calMonth - 1)
        var nextY = calMonth === 11 ? (calYear + 1) : calYear
        var nextM = calMonth === 11 ? 0 : (calMonth + 1)
        var cells = []
        for (var i = 0; i < 42; i++) {{
            var dNum = 0
            var curM = false
            var isToday = false
            var dk = ""
            if (i < startOffset) {{
                dNum = prevMonthDays - startOffset + i + 1
                dk = makeDateKey(prevY, prevM, dNum)
            }} else if (i < startOffset + daysInMonth) {{
                dNum = i - startOffset + 1
                curM = true
                isToday = (calYear === ty && calMonth === tm && dNum === td)
                dk = makeDateKey(calYear, calMonth, dNum)
            }} else {{
                dNum = i - startOffset - daysInMonth + 1
                dk = makeDateKey(nextY, nextM, dNum)
            }}
            cells.push({{ day: dNum, currentMonth: curM, isToday: isToday, dateKey: dk }})
        }}
        lastCalYear = calYear
        lastCalMonth = calMonth
        lastCalDay = td
        if (selectedDateKey === "") {{
            selectedDateKey = makeDateKey(ty, tm, td)
        }}
        calendarCells = cells
    }}

    function stepMonth(delta) {{
        var m = calMonth + delta
        var y = calYear
        if (m < 0) {{ m = 11; y -= 1 }}
        else if (m > 11) {{ m = 0; y += 1 }}
        calMonth = m
        calYear = y
        rebuildCalendar(true)
    }}

    function jumpToday() {{
        var today = new Date()
        calYear = today.getFullYear()
        calMonth = today.getMonth()
        rebuildCalendar(true)
    }}

    function fmtTimer(sec) {{
        var total = Math.max(0, Math.floor(sec))
        var h = Math.floor(total / 3600)
        var m = Math.floor((total % 3600) / 60)
        var s = total % 60
        if (h > 0) return h + ":" + pad2(m) + ":" + pad2(s)
        return pad2(m) + ":" + pad2(s)
    }}
    function fmtMediaTime(micros) {{
        var total = Math.max(0, Math.floor(micros / 1000000))
        var m = Math.floor(total / 60)
        var s = total % 60
        return m + ":" + (s < 10 ? "0" + s : s)
    }}
    function syncTimerFromClock() {{
        if (!timerRunning) return
        var nowMs = Date.now()
        if (stopwatchMode) {{
            timerSeconds = stopwatchBaseSeconds + Math.floor((nowMs - stopwatchStartEpochMs) / 1000)
            return
        }}
        var remaining = Math.ceil((timerEndEpochMs - nowMs) / 1000)
        if (remaining <= 0) {{
            timerSeconds = 0
            timerRunning = false
            triggerToast("TIMER DONE", "../icons/timer-ink.svg", root.signalYellow, root.inkColor, 2500)
        }} else {{
            timerSeconds = remaining
        }}
    }}
    function startCountdown(secs) {{
        pushTimerState("set-preset " + Math.max(1, Math.round(secs / 60)))
        pushTimerState("start-tmr")
        stopwatchMode = false
        timerInitialSeconds = secs
        timerSeconds = secs
        timerEndEpochMs = Date.now() + secs * 1000
        timerRunning = true
    }}
    function startStopwatch() {{
        pushTimerState("start-sw")
        stopwatchMode = true
        timerSeconds = 0
        stopwatchBaseSeconds = 0
        stopwatchStartEpochMs = Date.now()
        timerRunning = true
    }}
    function pauseTimer() {{
        pushTimerState(stopwatchMode ? "pause-sw" : "pause-tmr")
        syncTimerFromClock()
        timerRunning = false
        if (stopwatchMode) stopwatchBaseSeconds = timerSeconds
    }}
    function resumeTimer() {{
        pushTimerState(stopwatchMode ? "start-sw" : "start-tmr")
        if (stopwatchMode) {{
            stopwatchStartEpochMs = Date.now() - timerSeconds * 1000
        }} else {{
            timerEndEpochMs = Date.now() + timerSeconds * 1000
        }}
        timerRunning = true
    }}
    function toggleTimerRunning() {{
        if (timerRunning) pauseTimer()
        else resumeTimer()
    }}
    function resetTimer() {{
        pushTimerState("reset-sw")
        pushTimerState("reset-tmr")
        timerRunning = false
        timerSeconds = 0
        stopwatchMode = false
        timerEndEpochMs = 0
        stopwatchStartEpochMs = 0
        stopwatchBaseSeconds = 0
    }}
    function btConnectedNames() {{
        var names = []
        try {{
            var devs = BluezQt.Manager.connectedDevices || []
            for (var i = 0; i < devs.length; i++) {{
                var d = devs[i]
                names.push(String(d ? (d.name || d.alias || "") : ""))
            }}
        }} catch (e) {{
        }}
        return names
    }}
    function syncBtConnectedToast() {{
        var names = root.btConnectedNames()
        var joined = names.join("|")
        if (!root.connInitialized) {{
            root.lastBtConnectedNames = joined
            return
        }}
        if (joined === root.lastBtConnectedNames) return
        var prev = root.lastBtConnectedNames.length > 0 ? root.lastBtConnectedNames.split("|") : []
        root.lastBtConnectedNames = joined
        if (!BluezQt.Manager.bluetoothOperational) return
        for (var i = 0; i < names.length; i++) {{
            if (prev.indexOf(names[i]) === -1) {{
                root.triggerToast("BT CONNECTED" + (names[i].length > 0 ? " · " + names[i] : ""), "../icons/bt-ink.svg", root.skyAccent, root.inkColor, 2200)
                return
            }}
        }}
        for (var j = 0; j < prev.length; j++) {{
            if (names.indexOf(prev[j]) === -1) {{
                root.triggerToast("BT DISCONNECTED" + (prev[j].length > 0 ? " · " + prev[j] : ""), (root.isDark ? "../icons/bt-ink-chalk.svg" : "../icons/bt-ink.svg"), root.barMutedColor, root.inkColor, 2200)
                return
            }}
        }}
    }}
    function triggerToast(label, iconPath, bgHex, fgHex, durMs, dateKey) {{
        root.toastText = label
        root.toastIcon = iconPath || (root.isDark ? "../icons/bat-full-ink-chalk.svg" : "../icons/bat-full-ink.svg")
        root.toastBgColor = bgHex || root.signalYellow
        root.toastFgColor = fgHex || root.inkColor
        root.reminderToastDateKey = String(dateKey || "")
        root.toastVisible = true
        toastHideTimer.interval = durMs || 2200
        toastHideTimer.restart()
    }}
    function runDueCheck() {{
        reminderProbe.connectSource("python3 " + shellQuote(root.plannerScript) + " check-due --notify")
    }}
    function activateSatellite(mode) {{
        if (mode === "calendar") {{
            root.calSubView = 0
        }}
        root.focusedMode = mode
        root.selectTab(mode)
        if (!root.expanded) {{
            root.expanded = true
        }}
    }}
    function selectTab(nextTab) {{
        var oldIdx = root.tabOrder.indexOf(root.activeTab)
        var newIdx = root.tabOrder.indexOf(nextTab)
        if (oldIdx >= 0 && newIdx >= 0) {{
            root.tabDirection = newIdx >= oldIdx ? 1 : -1
        }} else {{
            root.tabDirection = 1
        }}
        if (root.activeTab !== nextTab) {{
            root.activeTab = nextTab
        }}
        if (nextTab === "media" || nextTab === "timer" || nextTab === "calendar" || nextTab === "weather") {{
            root.focusedMode = nextTab
        }}
        if (nextTab !== "weather") {{
            root.cityEditing = false
        }}
        root.syncAutoReturn()
    }}
    function submitCityEdit(rawText) {{
        var clean = String(rawText || "").trim()
        if (weatherLoader.item) {{
            weatherLoader.item._updatingCity = true
            try {{
                Plasmoid.configuration.weatherCity = clean
                root.weatherCityCfg = clean
            }} finally {{
                weatherLoader.item._updatingCity = false
            }}
            weatherLoader.item.saveCity(clean)
        }} else {{
            Plasmoid.configuration.weatherCity = clean
            root.weatherCityCfg = clean
        }}
        root.cityEditing = false
    }}
    function syncAutoReturn() {{
        if (root.autoReturnSeconds > 0 && !root.expanded && !root.pillHovered && !root.hudVisible && !root.toastVisible && !root.alertVisible && root.isNonDefaultView) {{
            autoReturnTimer.restart()
        }} else {{
            autoReturnTimer.stop()
        }}
    }}
    function modeHasAlert(mode) {{
        if (mode === "media") return hasMediaPlaying
        if (mode === "timer") return hasActiveTimer
        return false
    }}
    function satIconFile(mode, useInk) {{
        if (mode === "media") return useInk ? "../icons/music-ink.svg" : "../icons/music-ink-chalk.svg"
        if (mode === "timer") return useInk ? "../icons/timer-ink.svg" : "../icons/timer-ink-chalk.svg"
        if (mode === "weather") return "../icons/weather-" + root.weatherIconName + (useInk ? ".svg" : "-dark.svg")
        return useInk ? "../icons/calendar-ink.svg" : "../icons/calendar-ink-chalk.svg"
    }}
    function volumeIconFile(percent, muted) {{
        if (muted) return root.isDark ? "../icons/mute-ink-chalk.svg" : "../icons/mute-red.svg"
        if (percent < 35) return root.isDark ? "../icons/vol-low-chalk.svg" : "../icons/vol-low.svg"
        return root.isDark ? "../icons/vol-ink-chalk.svg" : "../icons/vol-ink.svg"
    }}
    function weatherIconUrl(key) {{
        return Qt.resolvedUrl("../icons/weather-" + (key || "clear-day") + ".svg")
    }}

    preferredRepresentation: (Plasmoid.location === PlasmaCore.Types.Floating) ? fullRepresentation : compactRepresentation

    Component.onCompleted: {{
        Plasmoid.toolTipMainText = ""
        Plasmoid.toolTipSubText = ""
        rebuildCalendar(true)
        root.locale12Hour = root.detect12Hour(new Date())
        root.refreshClockFormat()
        root.refreshTempUnit()
        root.clockFmtReady = true
        root.syncClockDisplay(new Date())
        syncMediaCache()
        if (Plasmoid.location === PlasmaCore.Types.Floating) {{
            root.expanded = true
        }}
    }}

    Timer {{
        id: weatherDeferredTimer
        interval: 260
        repeat: false
        onTriggered: {{
            if (root.expanded && weatherLoader.item) {{
                weatherLoader.item.refreshIfStale()
            }}
        }}
    }}

    Timer {{
        id: plannerDeferredTimer
        interval: 240
        repeat: false
        onTriggered: {{
            if (root.expanded) {{
                root.runPlanner("load")
            }}
        }}
    }}

    Timer {{
        id: clockFmtPollTimer
        interval: 2000
        running: true
        repeat: true
        onTriggered: {{
            root.refreshClockFormat()
            root.refreshTempUnit()
        }}
    }}

    onExpandedChanged: {{
        if (root.expanded) {{
            weatherDeferredTimer.restart()
            plannerDeferredTimer.restart()
            root.refreshClockFormat()
            root.refreshTempUnit()
        }} else {{
            weatherDeferredTimer.stop()
            plannerDeferredTimer.stop()
            root.cityEditing = false
        }}
        root.syncAutoReturn()
    }}
    onFocusedModeChanged: root.syncAutoReturn()
    onActiveTabChanged: root.syncAutoReturn()
    onCalSubViewChanged: root.syncAutoReturn()
    onPillHoveredChanged: root.syncAutoReturn()
    onHudVisibleChanged: root.syncAutoReturn()
    onToastVisibleChanged: root.syncAutoReturn()
    onAlertVisibleChanged: root.syncAutoReturn()
    onAutoReturnSecondsChanged: root.syncAutoReturn()

    Timer {{
        id: autoReturnTimer
        interval: Math.max(1, root.autoReturnSeconds) * 1000
        repeat: false
        onTriggered: {{
            if (!root.expanded && !root.pillHovered && !root.hudVisible && !root.toastVisible && !root.alertVisible) {{
                root.focusedMode = "calendar"
                root.activeTab = "calendar"
                root.calSubView = 0
            }}
        }}
    }}

    function updateFullscreenState() {{
        var anyFs = false
        for (var i = 0; i < fsRep.count; i++) {{
            var it = fsRep.itemAt(i)
            if (it && it.isFs) {{
                anyFs = true
                break
            }}
        }}
        root.hasFullscreenWindow = anyFs
    }}

    Item {{
        id: fsProbeRoot
        visible: false
        Repeater {{
            id: fsRep
            model: TaskManager.TasksModel {{
                filterByVirtualDesktop: false
                filterByScreen: true
                groupMode: TaskManager.TasksModel.GroupDisabled
            }}
            Item {{
                readonly property bool isFs: Boolean(model.IsFullScreen)
                onIsFsChanged: root.updateFullscreenState()
                Component.onCompleted: root.updateFullscreenState()
                Component.onDestruction: Qt.callLater(root.updateFullscreenState)
            }}
            onCountChanged: root.updateFullscreenState()
        }}
    }}

    Plasma5Support.DataSource {{
        id: osdRunner
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            disconnectSource(sourceName)
        }}
    }}

    Loader {{
        id: mprisLoader
        active: root.mediaEnabled
        asynchronous: false
        source: Qt.resolvedUrl("MprisBridge.qml")
    }}
    Loader {{
        id: volumeLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("VolumeBridge.qml")
    }}
    Connections {{
        target: volumeLoader.item
        ignoreUnknownSignals: true
        function onHudPulse() {{
            if (root.hasFullscreenWindow) {{
                var pct = root.volMuted ? 0 : root.volPercent
                osdRunner.connectSource("sh -c 'qdbus6 org.kde.plasmashell /org/kde/osdService org.kde.osdService.volumeChanged " + pct + " 100 2>/dev/null || qdbus-qt6 org.kde.plasmashell /org/kde/osdService org.kde.osdService.volumeChanged " + pct + " 100 2>/dev/null || qdbus org.kde.plasmashell /org/kde/osdService org.kde.osdService.volumeChanged " + pct + " 100'")
            }} else if (root.volumeHudEnabled) {{
                root.hudVisible = true
                hudHideTimer.restart()
            }}
        }}
    }}
    Loader {{
        id: notifLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("NotificationBridge.qml")
    }}
    Connections {{
        target: notifLoader.item
        ignoreUnknownSignals: true
        function onAlertArrived(nid, summary, body, iconName) {{
            root.alertTitle = summary
            root.alertBody = body
            root.alertIcon = iconName
            root.alertVisible = true
            alertHideTimer.restart()
        }}
    }}
    Timer {{
        id: alertHideTimer
        interval: 4500
        running: false
        repeat: false
        onTriggered: root.alertVisible = false
    }}
    Loader {{
        id: batteryLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("BatteryBridge.qml")
    }}
    Loader {{
        id: weatherLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("WeatherBridge.qml")
        onLoaded: item.cityQuery = Qt.binding(function() {{ return root.weatherCityCfg }})
    }}

    function textFieldHasFocus() {{
        if (typeof cityEditField !== "undefined" && cityEditField.activeFocus) return true
        if (typeof evTitleInput !== "undefined" && evTitleInput.activeFocus) return true
        if (typeof evTimeInput !== "undefined" && evTimeInput.activeFocus) return true
        if (typeof taskTextInput !== "undefined" && taskTextInput.activeFocus) return true
        return false
    }}

    onHasMediaPlayingChanged: {{
        if (hasMediaPlaying && !root.expanded && !root.textFieldHasFocus()) {{
            focusedMode = "media"
            activeTab = "media"
        }} else if (!hasMediaPlaying && focusedMode === "media") {{
            focusedMode = "calendar"
        }}
    }}

    onPluggedInChanged: {{
        if (hasBattery && batInitialized) {{
            if (pluggedIn) {{
                triggerToast("CHARGING " + batteryPercent + "%", "../icons/bat-chg-ink.svg", root.mintAccent, root.inkColor, 2400)
            }} else if (batteryPercent <= 15) {{
                triggerToast("LOW BATTERY " + batteryPercent + "%", "../icons/bat-low-ink.svg", root.coralAccent, root.inkColor, 2400)
            }} else {{
                triggerToast("ON BATTERY " + batteryPercent + "%", (root.isDark ? "../icons/bat-full-ink-chalk.svg" : "../icons/bat-full-ink.svg"), root.barMutedColor, root.inkColor, 2400)
            }}
        }}
    }}

    onBatteryPercentChanged: {{
        if (hasBattery && batInitialized) {{
            if (!pluggedIn && batteryPercent <= 15 && (prevBatteryPct > 15 || prevBatteryPct < 0)) {{
                triggerToast("LOW BATTERY " + batteryPercent + "%", "../icons/bat-low-ink.svg", root.coralAccent, root.inkColor, 2400)
            }}
            prevBatteryPct = batteryPercent
        }}
    }}

    KeyIndicator.KeyState {{
        id: capsKeyState
        key: Qt.Key_CapsLock
        onLockedChanged: {{
            if (root.keysInitialized) {{
                if (capsKeyState.locked) root.triggerToast("CAPS ON", "../icons/key-caps-ink.svg", root.signalYellow, root.inkColor, 2000)
                else root.triggerToast("CAPS OFF", (root.isDark ? "../icons/key-caps-ink-chalk.svg" : "../icons/key-caps-ink.svg"), root.barMutedColor, root.inkColor, 2000)
            }}
        }}
    }}

    KeyIndicator.KeyState {{
        id: numKeyState
        key: Qt.Key_NumLock
        onLockedChanged: {{
            if (root.keysInitialized) {{
                if (numKeyState.locked) root.triggerToast("NUM ON", "../icons/key-num-ink.svg", root.signalYellow, root.inkColor, 2000)
                else root.triggerToast("NUM OFF", (root.isDark ? "../icons/key-num-ink-chalk.svg" : "../icons/key-num-ink.svg"), root.barMutedColor, root.inkColor, 2000)
            }}
        }}
    }}

    PlasmaNM.EnabledConnections {{
        id: nmEnabledConn
        onWirelessEnabledChanged: {{
            if (root.connInitialized && nmEnabledConn.wirelessEnabled !== root.lastWifiEnabled) {{
                root.lastWifiEnabled = nmEnabledConn.wirelessEnabled
                if (!nmEnabledConn.wirelessEnabled) {{
                    root.triggerToast("WI-FI OFF", (root.isDark ? "../icons/wifi-ink-chalk.svg" : "../icons/wifi-ink.svg"), root.barMutedColor, root.inkColor, 2200)
                }}
            }}
        }}
    }}

    PlasmaNM.NetworkStatus {{
        id: nmNetStatus
        onActiveConnectionsChanged: {{
            var isConn = String(nmNetStatus.activeConnections || "").indexOf("Connected") !== -1
            if (root.connInitialized && isConn && !root.lastNetConnected) {{
                root.triggerToast("WI-FI CONNECTED", "../icons/wifi-ink.svg", root.signalYellow, root.inkColor, 2200)
            }}
            root.lastNetConnected = isConn
        }}
    }}

    Connections {{
        target: BluezQt.Manager
        ignoreUnknownSignals: true
        function onBluetoothOperationalChanged(op) {{
            var nowOp = Boolean(BluezQt.Manager.bluetoothOperational)
            if (root.connInitialized && nowOp !== root.lastBtOperational) {{
                root.lastBtOperational = nowOp
                if (nowOp) root.triggerToast("BT ON", "../icons/bt-ink.svg", root.skyAccent, root.inkColor, 2200)
                else root.triggerToast("BT OFF", (root.isDark ? "../icons/bt-ink-chalk.svg" : "../icons/bt-ink.svg"), root.barMutedColor, root.inkColor, 2200)
            }}
        }}
        function onConnectedDevicesChanged() {{
            root.syncBtConnectedToast()
        }}
    }}

    Plasma5Support.DataSource {{
        id: camProbe
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (raw.length > 0) {{
                try {{
                    var obj = JSON.parse(raw)
                    var nxt = Boolean(obj.camera_active)
                    if (root.camInitialized && nxt !== root.camActive) {{
                        root.camActive = nxt
                        root.triggerToast(nxt ? "CAMERA ACTIVE" : "CAMERA OFF", nxt ? "../icons/cam-ink.svg" : (root.isDark ? "../icons/cam-ink-chalk.svg" : "../icons/cam-ink.svg"), nxt ? root.signalYellow : root.barMutedColor, root.inkColor, 2200)
                    }} else {{
                        root.camActive = nxt
                    }}
                    root.camInitialized = true
                }} catch (e) {{
                }}
            }}
            disconnectSource(sourceName)
        }}
    }}

    Timer {{
        interval: 12000
        running: root.privacyEnabled
        repeat: true
        triggeredOnStart: true
        onTriggered: camProbe.connectSource("python3 " + root.shellQuote(root.privacyScript))
    }}

    Plasma5Support.DataSource {{
        id: updatesProbe
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (raw.length > 0) {{
                try {{
                    var obj = JSON.parse(raw)
                    var nxtState = String(obj.state || "idle")
                    var nxtCount = Number(obj.count || 0)
                    var prevState = root.updateState
                    root.updateState = nxtState
                    root.updateCount = nxtCount
                    if (root.updatesInitialized && nxtState !== "unsupported") {{
                        if (nxtState === "done" && prevState !== "done") {{
                            root.triggerToast("SYSTEM UPDATED", "../icons/check-ink.svg", root.mintAccent, root.inkColor, 3000)
                        }} else if (nxtState === "error" && prevState !== "error") {{
                            root.triggerToast("UPDATE CHECK ERR", "../icons/update-ink.svg", root.coralAccent, root.inkColor, 3000)
                        }}
                    }}
                    root.updatesInitialized = true
                }} catch (e) {{
                }}
            }}
            disconnectSource(sourceName)
        }}
    }}

    Timer {{
        id: updatesBootTimer
        interval: 15000
        running: true
        repeat: false
        onTriggered: updatesProbe.connectSource("python3 " + root.shellQuote(root.updatesScript))
    }}

    Timer {{
        interval: 3600000
        running: true
        repeat: true
        onTriggered: updatesProbe.connectSource("python3 " + root.shellQuote(root.updatesScript) + " --force")
    }}

    Plasma5Support.DataSource {{
        id: plannerProbe
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (raw.length > 0) {{
                try {{
                    var obj = JSON.parse(raw)
                    if (obj.tasks !== undefined) root.plannerTasks = obj.tasks
                    if (obj.events !== undefined) root.plannerEvents = obj.events
                }} catch (e) {{
                }}
            }}
            disconnectSource(sourceName)
        }}
    }}

    Timer {{
        interval: 350
        running: true
        repeat: false
        onTriggered: root.runPlanner("load")
    }}

    Plasma5Support.DataSource {{
        id: reminderProbe
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (raw.length > 0) {{
                try {{
                    var obj = JSON.parse(raw)
                    if (obj.due && obj.due.length > 0) {{
                        root.runPlanner("load")
                        var first = obj.due[0]
                        var tStr = String(first.time || "")
                        var ttl = String(first.title || "Reminder")
                        var lbl = (tStr.length > 0 ? (tStr + " · ") : "") + ttl
                        if (obj.due.length > 1) {{
                            lbl = lbl + " (+" + (obj.due.length - 1) + ")"
                        }}
                        var dKey = String(first.date || root.makeDateKey(new Date().getFullYear(), new Date().getMonth(), new Date().getDate()))
                        root.triggerToast(lbl, "../icons/bell-ink.svg", root.signalYellow, root.inkColor, 4000, dKey)
                    }}
                }} catch (e) {{
                }}
            }}
            disconnectSource(sourceName)
        }}
    }}

    Timer {{
        id: reminderBootTimer
        interval: 10000
        running: true
        repeat: false
        onTriggered: {{
            root.reminderBootDone = true
            root.lastCheckedMinute = Qt.formatDateTime(new Date(), "yyyy-MM-dd HH:mm")
            root.runDueCheck()
        }}
    }}

    Timer {{
        interval: 900
        running: true
        repeat: false
        onTriggered: {{
            root.prevBatteryPct = root.batteryPercent
            root.lastWifiEnabled = nmEnabledConn.wirelessEnabled
            root.lastNetConnected = String(nmNetStatus.activeConnections || "").indexOf("Connected") !== -1
            root.lastBtOperational = Boolean(BluezQt.Manager.bluetoothOperational)
            root.lastBtConnectedNames = root.btConnectedNames().join("|")
            root.keysInitialized = true
            root.batInitialized = true
            root.connInitialized = true
        }}
    }}

    Timer {{
        interval: 1000
        running: true
        repeat: true
        onTriggered: {{
            var now = new Date()
            root.syncClockDisplay(now)
            var minKey = Qt.formatDateTime(now, "yyyy-MM-dd HH:mm")
            if (root.reminderBootDone && minKey !== root.lastCheckedMinute) {{
                root.lastCheckedMinute = minKey
                root.runDueCheck()
                root.refreshClockFormat()
            }}
            if (now.getDate() !== root.lastCalDay && root.calYear === now.getFullYear() && root.calMonth === now.getMonth()) {{
                root.rebuildCalendar(true)
            }}
            if (root.timerRunning) {{
                root.syncTimerFromClock()
            }}
        }}
    }}

    Timer {{
        id: hudHideTimer
        interval: 2200
        onTriggered: root.hudVisible = false
    }}

    Timer {{
        id: toastHideTimer
        interval: 2500
        onTriggered: {{
            root.toastVisible = false
            root.reminderToastDateKey = ""
        }}
    }}

    component SatChip: SlabBox {{
        id: chip
        property string mode: "media"
        width: 32
        height: 32
        radius: root.rCard
        shadowOffset: 2
        borderWidth: 2
        borderColor: chip.chipColored ? root.cInkOnAccent : root.frameColor
        pressed: chipMouse.pressed
        hovered: chipMouse.containsMouse
        hoverLiftX: 1
        readonly property bool activeAlert: root.modeHasAlert(mode)
        readonly property bool chipColored: chip.activeAlert || (chip.mode === "media" && root.focusedMode === "media") || (chip.mode === "timer" && root.focusedMode === "timer")
        readonly property color activeFill: chip.mode === "timer" ? root.mintAccent : root.coralAccent
        readonly property color activeHoverFill: chip.mode === "timer" ? root.mintHoverTint : root.coralHoverTint
        readonly property bool useDarkIcon: !root.isDark || chip.chipColored
        fillColor: chip.chipColored ? (chipMouse.containsMouse ? chip.activeHoverFill : chip.activeFill) : (chipMouse.containsMouse ? root.barHoverColor : root.barBgColor)

        SlabIcon {{
            width: 18
            height: 18
            sourceSize.width: Math.round(18 * (Screen.devicePixelRatio || 1))
            sourceSize.height: Math.round(18 * (Screen.devicePixelRatio || 1))
            anchors.centerIn: parent
            source: Qt.resolvedUrl(root.satIconFile(chip.mode, chip.useDarkIcon))
        }}

        MouseArea {{
            id: chipMouse
            anchors.fill: parent
            hoverEnabled: true
            onClicked: root.activateSatellite(chip.mode)
        }}
    }}

    compactRepresentation: Item {{
        id: compactBox
        readonly property int pillH: root.alertVisible ? 34 : {isl['compact_height']}
        readonly property bool idleSplitActive: !root.alertVisible && !root.hudVisible && !root.toastVisible && root.focusedMode !== "media" && root.focusedMode !== "timer"
        readonly property int splitBoundX: Math.max(1, Math.min(mainPill.width - 1, Math.round(mainContentRow.x + idleCompactRow.x + idleMidDiv.x)))
        function syncPillHover() {{
            root.centerPillHovered = centerMouse.containsMouse || (idleSplitActive && (clockDateZone.containsMouse || weatherZone.containsMouse))
        }}
        readonly property int chipPad: 6
        readonly property int textPad: 12
        readonly property int groupGap: 8
        readonly property bool hasLeadingBadge: !root.alertVisible && (root.effectivePrivacy || root.updateState === "updating")
        readonly property int pillLeftPad: root.alertVisible ? chipPad : ((hasLeadingBadge || root.hudVisible === false && (root.toastVisible || root.focusedMode === "media")) ? chipPad : textPad)
        readonly property int pillRightPad: root.alertVisible ? chipPad : textPad
        readonly property int privBlockW: (!root.alertVisible && root.effectivePrivacy) ? Math.round(privBadge.width + groupGap) : 0
        readonly property int updBlockW: (!root.alertVisible && root.updateState === "updating") ? Math.round(updBadge.width + groupGap) : 0
        readonly property int activeContentW: root.alertVisible ? 328 : (root.hudVisible ? 204 : (root.toastVisible ? Math.round(eventToastRow.implicitWidth) : (root.focusedMode === "media" ? Math.round(mediaCompactRow.implicitWidth) : (root.focusedMode === "timer" ? Math.round(timerCompactRow.implicitWidth) : Math.round(idleCompactRow.implicitWidth)))))
        readonly property int targetPillW: Math.round(activeContentW + pillLeftPad + pillRightPad + privBlockW + updBlockW)
        property int centerPillW: targetPillW
        readonly property int targetRowW: root.alertVisible ? 348 : Math.round(34 + 8 + targetPillW + 8 + 32 + 8)
        property int slotW: targetRowW

        onTargetRowWChanged: {{
            if (targetRowW >= slotW) {{
                slotShrinkTimer.stop()
                slotW = targetRowW
            }} else {{
                slotShrinkTimer.restart()
            }}
        }}

        Timer {{
            id: slotShrinkTimer
            interval: 200
            repeat: false
            onTriggered: compactBox.slotW = compactBox.targetRowW
        }}

        Component.onCompleted: compactBox.slotW = compactBox.targetRowW

        Text {{
            id: mediaTitleMeasure
            visible: false
            text: root.mediaTitle
            font.family: root.uiFont
            font.pixelSize: 12
            font.weight: Font.DemiBold
            font.hintingPreference: Font.PreferDefaultHinting
            renderType: Text.NativeRendering
        }}

        implicitWidth: slotW
        implicitHeight: parent ? parent.height : 36
        Layout.minimumWidth: slotW
        Layout.preferredWidth: slotW
        Layout.maximumWidth: slotW
        Layout.minimumHeight: 36
        Layout.preferredHeight: 36
        Layout.maximumHeight: 36

        Behavior on centerPillW {{
            NumberAnimation {{
                duration: 180
                easing.type: Easing.OutQuint
            }}
        }}

        Row {{
            anchors.centerIn: parent
            anchors.verticalCenterOffset: 0
            spacing: root.alertVisible ? 0 : 8

            Item {{
                width: 34
                height: 32
                visible: !root.alertVisible
                anchors.verticalCenter: parent.verticalCenter

                SatChip {{
                    x: 2
                    y: 1
                    mode: root.leftSatMode
                    onHoveredChanged: root.leftSatHovered = hovered
                }}
            }}

            Item {{
                id: centerSlot
                width: compactBox.centerPillW
                height: compactBox.pillH
                anchors.verticalCenter: parent.verticalCenter

                Kirigami.ShadowedRectangle {{
                    x: root.alertVisible ? 3 : 2
                    y: root.alertVisible ? 3 : 2
                    width: parent.width
                    height: parent.height
                    radius: root.rCard
                    shadow.size: 0
                    color: root.shadowHardColor
                }}

                Kirigami.ShadowedRectangle {{
                    id: mainPill
                    x: centerMouse.pressed ? 2 : (centerMouse.containsMouse ? -1 : 0)
                    y: centerMouse.pressed ? 2 : (centerMouse.containsMouse ? -1 : 0)
                    width: parent.width
                    height: parent.height
                    radius: root.rCard
                    shadow.size: 0
                    color: (!compactBox.idleSplitActive && centerMouse.containsMouse) ? root.barHoverColor : root.barBgColor
                    border.color: root.frameColor
                    border.width: 2
                    clip: true
                    Behavior on x {{
                        NumberAnimation {{
                            duration: centerMouse.pressed ? 55 : 130
                            easing.type: centerMouse.pressed ? Easing.OutQuad : (centerMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                        }}
                    }}
                    Behavior on y {{
                        NumberAnimation {{
                            duration: centerMouse.pressed ? 55 : 130
                            easing.type: centerMouse.pressed ? Easing.OutQuad : (centerMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                        }}
                    }}
                    Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}

                    Kirigami.ShadowedRectangle {{
                        visible: compactBox.idleSplitActive
                        opacity: clockDateZone.containsMouse ? 1.0 : 0.0
                        x: 3
                        y: 3
                        width: Math.max(8, compactBox.splitBoundX - 5)
                        height: Math.max(8, mainPill.height - 6)
                        radius: 6
                        shadow.size: 0
                        border.width: 0
                        color: root.barHoverColor
                        Behavior on opacity {{ NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                    }}

                    Kirigami.ShadowedRectangle {{
                        visible: compactBox.idleSplitActive
                        opacity: weatherZone.containsMouse ? 1.0 : 0.0
                        x: compactBox.splitBoundX + 2
                        y: 3
                        width: Math.max(8, mainPill.width - x - 3)
                        height: Math.max(8, mainPill.height - 6)
                        radius: 6
                        shadow.size: 0
                        border.width: 0
                        color: root.barHoverColor
                        Behavior on opacity {{ NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                    }}

                    RowLayout {{
                        id: mainContentRow
                        anchors.fill: parent
                        anchors.leftMargin: compactBox.pillLeftPad
                        anchors.rightMargin: compactBox.pillRightPad
                        spacing: compactBox.groupGap

                        RowLayout {{
                            id: notifToastRow
                            visible: root.alertVisible
                            Layout.fillWidth: true
                            spacing: 8

                            Kirigami.ShadowedRectangle {{
                                width: 24
                                height: 24
                                radius: root.rCtrl
                                shadow.size: 0
                                color: root.signalYellow
                                border.color: root.frameColor
                                border.width: 1
                                Kirigami.Icon {{
                                    width: 16
                                    height: 16
                                    anchors.centerIn: parent
                                    source: root.alertIcon.length > 0 ? root.alertIcon : "notifications"
                                    fallback: "notifications"
                                }}
                            }}

                            ColumnLayout {{
                                Layout.fillWidth: true
                                spacing: 0
                                Text {{
                                    Layout.fillWidth: true
                                    text: root.alertTitle
                                    color: root.inkColor
                                    font.family: root.uiFont
                                    font.pixelSize: 12
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                    elide: Text.ElideRight
                                }}
                                Text {{
                                    visible: root.alertBody.length > 0
                                    Layout.fillWidth: true
                                    text: root.alertBody
                                    color: root.mutedInk
                                    font.family: root.uiFont
                                    font.pixelSize: 11
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                    elide: Text.ElideRight
                                }}
                            }}

                            SlabBox {{
                                width: 20
                                height: 20
                                radius: root.rMicro
                                borderWidth: 1
                                borderColor: root.frameColor
                                shadowOffset: 2
                                fillColor: alertCloseMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                pressed: alertCloseMouse.pressed
                                hovered: alertCloseMouse.containsMouse
                                z: 5
                                SlabIcon {{
                                    width: 12
                                    height: 12
                                    anchors.centerIn: parent
                                    source: Qt.resolvedUrl((root.isDark ? "../icons/close-ink-chalk.svg" : "../icons/close-ink.svg"))
                                }}
                                MouseArea {{
                                    id: alertCloseMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: {{
                                        root.alertVisible = false
                                        if (notifLoader.item) notifLoader.item.dismissLatest()
                                    }}
                                }}
                            }}
                        }}

                        Kirigami.ShadowedRectangle {{
                            id: privBadge
                            visible: root.effectivePrivacy && !root.alertVisible
                            width: Math.round(privInnerRow.implicitWidth + 12)
                            height: 20
                            radius: 6
                            border.width: 0
                            shadow.size: 0
                            color: (root.camActive && !root.micActive) ? root.signalYellow : root.coralAccent
                            Row {{
                                id: privInnerRow
                                anchors.centerIn: parent
                                spacing: 4
                                SlabIcon {{
                                    visible: root.camActive
                                    width: 13
                                    height: 13
                                    sourceSize.width: Math.round(13 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(13 * (Screen.devicePixelRatio || 1))
                                    anchors.verticalCenter: parent.verticalCenter
                                    source: Qt.resolvedUrl("../icons/cam-ink.svg")
                                }}
                                SlabIcon {{
                                    visible: root.micActive
                                    width: 13
                                    height: 13
                                    sourceSize.width: Math.round(13 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(13 * (Screen.devicePixelRatio || 1))
                                    anchors.verticalCenter: parent.verticalCenter
                                    source: Qt.resolvedUrl("../icons/mic-ink.svg")
                                }}
                                Text {{
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: (root.camActive && root.micActive) ? "LIVE" : (root.camActive ? "CAM" : "MIC")
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                            }}
                        }}

                        Kirigami.ShadowedRectangle {{
                            id: updBadge
                            visible: !root.alertVisible && root.updateState === "updating"
                            width: Math.round(updInnerRow.implicitWidth + 12)
                            height: 20
                            radius: 6
                            border.width: 0
                            shadow.size: 0
                            color: root.cyanAccent
                            Row {{
                                id: updInnerRow
                                anchors.centerIn: parent
                                spacing: 4
                                SlabIcon {{
                                    width: 12
                                    height: 12
                                    sourceSize.width: Math.round(12 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(12 * (Screen.devicePixelRatio || 1))
                                    anchors.verticalCenter: parent.verticalCenter
                                    source: Qt.resolvedUrl("../icons/update-ink.svg")
                                }}
                                Text {{
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: "UPDATING"
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                            }}
                        }}

                        RowLayout {{
                            id: volumeCompactRow
                            visible: !root.alertVisible && root.hudVisible
                            Layout.fillWidth: true
                            spacing: 8

                            Row {{
                                Layout.alignment: Qt.AlignVCenter
                                spacing: 6
                                SlabIcon {{
                                    width: 16
                                    height: 16
                                    sourceSize.width: Math.round(16 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(16 * (Screen.devicePixelRatio || 1))
                                    anchors.verticalCenter: parent.verticalCenter
                                    source: Qt.resolvedUrl(root.volumeIconFile(root.volPercent, root.volMuted))
                                }}
                                Text {{
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: root.volMuted ? "MUTE" : "VOL"
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                            }}

                            Item {{
                                id: hudSegTrack
                                Layout.fillWidth: true
                                Layout.alignment: Qt.AlignVCenter
                                height: 12

                                Row {{
                                    anchors.fill: parent
                                    spacing: 3
                                    Repeater {{
                                        model: 10
                                        Kirigami.ShadowedRectangle {{
                                            width: Math.max(4, Math.floor((hudSegTrack.width - 27) / 10))
                                            height: 12
                                            radius: 3
                                            shadow.size: 0
                                            color: (!root.volMuted && Math.ceil(root.volPercent / 10) > index) ? (index >= 7 ? root.coralAccent : root.inkColor) : root.barMutedColor
                                            Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                        }}
                                    }}
                                }}
                            }}

                            Text {{
                                Layout.alignment: Qt.AlignVCenter
                                horizontalAlignment: Text.AlignRight
                                text: root.volPercent + "%"
                                color: root.inkColor
                                font.family: root.monoFont
                                font.pixelSize: 12
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}
                        }}

                        Row {{
                            id: eventToastRow
                            visible: !root.alertVisible && !root.hudVisible && root.toastVisible
                            Layout.alignment: Qt.AlignVCenter
                            spacing: 8

                            Kirigami.ShadowedRectangle {{
                                width: 20
                                height: 20
                                radius: 6
                                border.width: 0
                                shadow.size: 0
                                anchors.verticalCenter: parent.verticalCenter
                                color: root.toastBgColor
                                SlabIcon {{
                                    width: 14
                                    height: 14
                                    sourceSize.width: Math.round(14 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(14 * (Screen.devicePixelRatio || 1))
                                    anchors.centerIn: parent
                                    source: Qt.resolvedUrl(root.toastIcon)
                                }}
                            }}

                            Text {{
                                id: toastTextRef
                                anchors.verticalCenter: parent.verticalCenter
                                text: root.toastText
                                color: root.inkColor
                                font.family: root.monoFont
                                font.pixelSize: 12
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}

                            Rectangle {{
                                width: 1
                                height: 12
                                anchors.verticalCenter: parent.verticalCenter
                                color: root.subtleDivider
                            }}

                            Text {{
                                anchors.verticalCenter: parent.verticalCenter
                                text: root.clockText
                                color: root.inkColor
                                font.family: root.monoFont
                                font.pixelSize: 12
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}
                        }}

                        Row {{
                            id: mediaCompactRow
                            visible: !root.alertVisible && !root.hudVisible && !root.toastVisible && root.focusedMode === "media"
                            Layout.alignment: Qt.AlignVCenter
                            spacing: 8
                            Kirigami.ShadowedRectangle {{
                                width: 20
                                height: 20
                                radius: root.rCtrl
                                border.width: 0
                                shadow.size: 0
                                anchors.verticalCenter: parent.verticalCenter
                                color: root.accentColor
                                Image {{
                                    id: pillArtImg
                                    anchors.fill: parent
                                    visible: false
                                    cache: true
                                    asynchronous: true
                                    sourceSize.width: Math.round(20 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(20 * (Screen.devicePixelRatio || 1))
                                    source: root.cachedArtUrl
                                    fillMode: Image.PreserveAspectCrop
                                    smooth: true
                                    layer.enabled: true
                                    layer.smooth: true
                                    layer.textureSize: Qt.size(Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))), Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))))
                                }}
                                Rectangle {{
                                    id: pillArtMask
                                    anchors.fill: parent
                                    radius: root.rCtrl
                                    color: "#000000"
                                    visible: false
                                    layer.enabled: true
                                    layer.smooth: true
                                    layer.textureSize: Qt.size(Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))), Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))))
                                }}
                                MultiEffect {{
                                    anchors.fill: parent
                                    visible: pillArtImg.status === Image.Ready
                                    source: pillArtImg
                                    maskSource: pillArtMask
                                    maskEnabled: true
                                    maskThresholdMin: 0.5
                                    maskSpreadAtMin: 1.0
                                }}
                                SlabIcon {{
                                    width: 12
                                    height: 12
                                    anchors.centerIn: parent
                                    source: Qt.resolvedUrl("../icons/music-ink.svg")
                                    visible: pillArtImg.status !== Image.Ready
                                }}
                                Rectangle {{
                                    anchors.fill: parent
                                    radius: root.rCtrl
                                    color: "transparent"
                                    border.width: 1
                                    border.color: root.frameColor
                                    z: 50
                                }}
                            }}
                            Text {{
                                id: mediaTitleRef
                                width: Math.min(140, Math.ceil(mediaTitleMeasure.implicitWidth))
                                anchors.verticalCenter: parent.verticalCenter
                                text: root.mediaTitle
                                color: root.inkColor
                                font.family: root.uiFont
                                font.pixelSize: 12
                                font.weight: Font.DemiBold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                                elide: Text.ElideRight
                            }}
                            Row {{
                                id: eqRow
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 2
                                property int tick: 0
                                Timer {{
                                    interval: 220
                                    running: root.hasMediaPlaying
                                    repeat: true
                                    onTriggered: eqRow.tick = (eqRow.tick + 1) % 6
                                }}
                                Repeater {{
                                    model: 4
                                    Rectangle {{
                                        width: 2
                                        height: root.hasMediaPlaying ? [7, 13, 10, 14][(eqRow.tick + index) % 4] : 5
                                        anchors.verticalCenter: parent.verticalCenter
                                        color: [root.coralAccent, root.inkColor, root.seaTealText, root.inkColor][index]
                                    }}
                                }}
                            }}
                        }}

                        Row {{
                            id: timerCompactRow
                            visible: !root.alertVisible && !root.hudVisible && !root.toastVisible && root.focusedMode === "timer"
                            Layout.alignment: Qt.AlignVCenter
                            spacing: 8
                            Row {{
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 6
                                Kirigami.ShadowedRectangle {{
                                    width: 20
                                    height: 20
                                    radius: root.rCtrl
                                    shadow.size: 0
                                    border.width: 1
                                    border.color: root.frameColor
                                    anchors.verticalCenter: parent.verticalCenter
                                    color: (root.timerRunning && root.timerSeconds <= 60) ? root.coralAccent : root.signalYellow
                                    SlabIcon {{
                                        width: 13
                                        height: 13
                                        sourceSize.width: Math.round(13 * (Screen.devicePixelRatio || 1))
                                        sourceSize.height: Math.round(13 * (Screen.devicePixelRatio || 1))
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl("../icons/timer-ink.svg")
                                    }}
                                }}
                                Kirigami.ShadowedRectangle {{
                                    height: 22
                                    width: Math.round(timerCompactText.implicitWidth + 12)
                                    radius: root.rMicro
                                    shadow.size: 0
                                    border.width: 0
                                    anchors.verticalCenter: parent.verticalCenter
                                    color: (root.timerRunning && root.timerSeconds <= 60) ? root.coralAccent : root.signalYellow
                                    Text {{
                                        id: timerCompactText
                                        anchors.centerIn: parent
                                        text: root.fmtTimer(root.timerSeconds > 0 ? root.timerSeconds : root.timerInitialSeconds)
                                        color: root.cInkOnAccent
                                        font.family: root.monoFont
                                        font.pixelSize: 12
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                }}
                            }}
                            Rectangle {{
                                width: 1
                                height: 12
                                anchors.verticalCenter: parent.verticalCenter
                                color: root.subtleDivider
                            }}
                            Row {{
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 3
                                Text {{
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: root.clockText
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 12
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                                Text {{
                                    visible: root.is12Hour
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: root.ampmText
                                    color: root.mutedInk
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                            }}
                        }}

                        Row {{
                            id: idleCompactRow
                            visible: !root.alertVisible && !root.hudVisible && !root.toastVisible && root.focusedMode !== "media" && root.focusedMode !== "timer"
                            Layout.alignment: Qt.AlignVCenter
                            spacing: 8
                            Row {{
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 3
                                Text {{
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: root.clockText
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 12
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                                Text {{
                                    visible: root.is12Hour
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: root.ampmText
                                    color: root.mutedInk
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                            }}
                            Rectangle {{
                                width: 1
                                height: 12
                                anchors.verticalCenter: parent.verticalCenter
                                color: root.subtleDivider
                            }}
                            Text {{
                                anchors.verticalCenter: parent.verticalCenter
                                text: root.dateShortText
                                color: (root.hasBattery && root.batteryPercent <= 15 && !root.pluggedIn) ? root.errorText : root.dateColor
                                font.family: root.monoFont
                                font.pixelSize: 11
                                font.weight: Font.DemiBold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}
                            Rectangle {{
                                id: idleMidDiv
                                width: 1
                                height: 12
                                anchors.verticalCenter: parent.verticalCenter
                                color: root.subtleDivider
                            }}
                            Row {{
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 6
                                SlabIcon {{
                                    width: 18
                                    height: 18
                                    anchors.verticalCenter: parent.verticalCenter
                                    sourceSize.width: Math.round(18 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(18 * (Screen.devicePixelRatio || 1))
                                    source: root.isDark ? Qt.resolvedUrl("../icons/weather-" + root.weatherIconName + "-dark.svg") : root.weatherIconUrl(root.weatherIconName)
                                }}
                                Text {{
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: (root.weatherNeedsCity || !root.weatherTempValid) ? "--°" : root.formatTemp(root.weatherTemp)
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 12
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                            }}
                        }}
                    }}

                    MouseArea {{
                        id: centerMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                        onContainsMouseChanged: {{
                            compactBox.syncPillHover()
                            if (root.alertVisible) {{
                                if (containsMouse) alertHideTimer.stop()
                                else alertHideTimer.restart()
                            }}
                        }}
                        onClicked: function(mouse) {{
                            if (root.alertVisible) {{
                                root.alertVisible = false
                                if (notifLoader.item) notifLoader.item.activateLatestToast()
                                return
                            }}
                            if (root.toastVisible && root.reminderToastDateKey.length > 0) {{
                                root.selectedDateKey = root.reminderToastDateKey
                                root.calSubView = 1
                                root.selectTab("calendar")
                                root.toastVisible = false
                                root.reminderToastDateKey = ""
                                if (!root.expanded) root.expanded = true
                                return
                            }}
                            if (mouse.button === Qt.MiddleButton && mprisLoader.item) {{
                                mprisLoader.item.playPause()
                            }} else {{
                                root.expanded = !root.expanded
                            }}
                        }}
                        onWheel: function(wheel) {{
                            if (volumeLoader.item) {{
                                if (wheel.angleDelta.y > 0) volumeLoader.item.stepUp()
                                else volumeLoader.item.stepDown()
                            }}
                        }}
                    }}

                    MouseArea {{
                        id: clockDateZone
                        visible: compactBox.idleSplitActive
                        x: 0
                        y: 0
                        width: compactBox.splitBoundX
                        height: mainPill.height
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                        onContainsMouseChanged: compactBox.syncPillHover()
                        onClicked: function(mouse) {{
                            if (mouse.button === Qt.MiddleButton && mprisLoader.item) {{
                                mprisLoader.item.playPause()
                                return
                            }}
                            if (root.expanded && root.activeTab === "calendar") {{
                                root.expanded = false
                            }} else {{
                                root.calSubView = 0
                                root.selectTab("calendar")
                                if (!root.expanded) root.expanded = true
                            }}
                        }}
                        onWheel: function(wheel) {{
                            if (volumeLoader.item) {{
                                if (wheel.angleDelta.y > 0) volumeLoader.item.stepUp()
                                else volumeLoader.item.stepDown()
                            }}
                        }}
                    }}

                    MouseArea {{
                        id: weatherZone
                        visible: compactBox.idleSplitActive
                        x: compactBox.splitBoundX
                        y: 0
                        width: Math.max(1, mainPill.width - compactBox.splitBoundX)
                        height: mainPill.height
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                        onContainsMouseChanged: compactBox.syncPillHover()
                        onClicked: function(mouse) {{
                            if (mouse.button === Qt.MiddleButton && mprisLoader.item) {{
                                mprisLoader.item.playPause()
                                return
                            }}
                            if (root.expanded && root.activeTab === "weather") {{
                                root.expanded = false
                            }} else {{
                                root.selectTab("weather")
                                if (!root.expanded) root.expanded = true
                            }}
                        }}
                        onWheel: function(wheel) {{
                            if (volumeLoader.item) {{
                                if (wheel.angleDelta.y > 0) volumeLoader.item.stepUp()
                                else volumeLoader.item.stepDown()
                            }}
                        }}
                    }}
                }}
            }}

            SatChip {{
                mode: root.rightSatMode
                visible: !root.alertVisible
                anchors.verticalCenter: parent.verticalCenter
                anchors.verticalCenterOffset: 1
                onHoveredChanged: root.rightSatHovered = hovered
            }}
        }}
    }}

    fullRepresentation: Item {{
        id: popupBody
        readonly property int targetW: {isl['expanded_width']}
        readonly property int targetH: {isl['expanded_height']}

        width: targetW
        height: targetH
        implicitWidth: targetW
        implicitHeight: targetH
        Layout.minimumWidth: targetW
        Layout.preferredWidth: targetW
        Layout.maximumWidth: targetW
        Layout.minimumHeight: targetH
        Layout.preferredHeight: targetH
        Layout.maximumHeight: targetH

        function popupNeedsSync(win) {{
            if (!win) return false
            var wantFloating = Plasmoid.location === PlasmaCore.Types.Floating
            if (win.removeBorderStrategy !== undefined && win.removeBorderStrategy !== 0) return true
            if (win.floating !== undefined && Boolean(win.floating) !== wantFloating) return true
            if (win.animated !== undefined && !win.animated) return true
            return false
        }}

        function enforceRoundedPopup() {{
            var w = popupBody.Window.window
            if (!w) return
            var wantFloating = Plasmoid.location === PlasmaCore.Types.Floating
            if (w.removeBorderStrategy !== undefined && w.removeBorderStrategy !== 0) {{
                w.removeBorderStrategy = 0
            }}
            if (w.floating !== undefined && Boolean(w.floating) !== wantFloating) {{
                w.floating = wantFloating
            }}
            if (w.animated !== undefined && !w.animated) {{
                w.animated = true
            }}
        }}

        Component.onCompleted: {{
            enforceRoundedPopup()
        }}
        Window.onWindowChanged: enforceRoundedPopup()
        Connections {{
            target: root
            function onExpandedChanged() {{
                if (root.expanded) {{
                    if (popupBody.popupNeedsSync(popupBody.Window.window)) {{
                        popupBody.enforceRoundedPopup()
                    }}
                }}
            }}
            function onActiveTabChanged() {{
                if (root.expanded) {{
                    tabSwitchAnim.restart()
                }} else {{
                    tabSlideTx.x = 0
                    tabViewportInner.opacity = 1.0
                }}
            }}
        }}
        Rectangle {{
            anchors.fill: parent
            color: root.creamColor
            visible: Plasmoid.location === PlasmaCore.Types.Floating
        }}

        Item {{
            id: islandAnimWrap
            anchors.fill: parent
            opacity: 1.0

        ColumnLayout {{
            anchors.fill: parent
            anchors.margins: Plasmoid.location === PlasmaCore.Types.Floating ? 12 : 0
            spacing: 10

            RowLayout {{
                Layout.fillWidth: true
                Layout.preferredHeight: 32
                spacing: 6

                Item {{
                    Layout.fillWidth: true
                    Layout.preferredHeight: 32

                    readonly property int tabW: Math.floor((width - 24 - 32) / 4)
                    readonly property int activeIdx: root.tabOrder.indexOf(root.activeTab)

                    Kirigami.ShadowedRectangle {{
                        id: islandTabPill
                        x: parent.activeIdx * (parent.tabW + 6)
                        y: 0
                        width: parent.tabW
                        height: 32
                        radius: root.rCtrl
                        shadow.size: 0
                        color: root.signalYellow
                        border.color: root.frameColor
                        border.width: 2
                        Behavior on x {{ NumberAnimation {{ duration: 160; easing.type: Easing.OutCubic }} }}
                        Behavior on width {{ NumberAnimation {{ duration: 160; easing.type: Easing.OutCubic }} }}
                    }}

                    Row {{
                        spacing: 6
                        Repeater {{
                            model: [
                                {{ id: "media", label: "MEDIA", icon: "../icons/music-ink.svg" }},
                                {{ id: "weather", label: "WEATHER", icon: "../icons/weather-clear-day-ink.svg" }},
                                {{ id: "calendar", label: "CALENDAR", icon: "../icons/calendar-ink.svg" }},
                                {{ id: "timer", label: "TIMER", icon: "../icons/timer-ink.svg" }}
                            ]
                            Kirigami.ShadowedRectangle {{
                                width: parent.parent.tabW
                                height: 32
                                radius: root.rCtrl
                                shadow.size: 0
                                color: statTabMouse.containsMouse && root.activeTab !== modelData.id ? root.selectionSoft : Qt.alpha(root.selectionSoft, 0)
                                border.color: "transparent"
                                border.width: 0
                                Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                Row {{
                                    anchors.centerIn: parent
                                    spacing: 3
                                    SlabIcon {{
                                        width: 14
                                        height: 14
                                        anchors.verticalCenter: parent.verticalCenter
                                        source: Qt.resolvedUrl(modelData.id === "weather" ? (root.activeTab === "weather" ? "../icons/weather-" + root.weatherIconName + ".svg" : (root.isDark ? "../icons/weather-" + root.weatherIconName + "-dark.svg" : "../icons/weather-" + root.weatherIconName + ".svg")) : (root.activeTab === modelData.id ? modelData.icon : (root.isDark ? String(modelData.icon).replace("-ink.svg", "-ink-chalk.svg") : modelData.icon)))
                                    }}
                                    Text {{
                                        anchors.verticalCenter: parent.verticalCenter
                                        text: modelData.label
                                        color: root.activeTab === modelData.id ? root.cInkOnAccent : root.inkColor
                                        font.family: root.uiFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                }}
                                MouseArea {{
                                    id: statTabMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: root.selectTab(modelData.id)
                                }}
                            }}
                        }}
                    }}

                    SlabBox {{
                        x: parent.width - 32
                        y: 0
                        width: 32
                        height: 32
                        radius: root.rCtrl
                        shadowOffset: 2
                        borderWidth: 2
                        borderColor: root.frameColor
                        fillColor: closeChipMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                        pressed: closeChipMouse.pressed
                        hovered: closeChipMouse.containsMouse
                        SlabIcon {{
                            width: 15
                            height: 15
                            anchors.centerIn: parent
                            source: Qt.resolvedUrl((root.isDark ? "../icons/close-ink-chalk.svg" : "../icons/close-ink.svg"))
                        }}
                        MouseArea {{
                            id: closeChipMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            onClicked: root.expanded = false
                        }}
                    }}
                }}
            }}

            Item {{
                id: tabViewport
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true

                ParallelAnimation {{
                    id: tabSwitchAnim
                    NumberAnimation {{
                        target: tabSlideTx
                        property: "x"
                        from: root.tabDirection * 12
                        to: 0
                        duration: 110
                        easing.type: Easing.OutCubic
                    }}
                    NumberAnimation {{
                        target: tabViewportInner
                        property: "opacity"
                        from: 0.2
                        to: 1.0
                        duration: 110
                        easing.type: Easing.OutCubic
                    }}
                }}

                Item {{
                    id: tabViewportInner
                    anchors.fill: parent
                    anchors.margins: 2
                    transform: Translate {{
                        id: tabSlideTx
                        x: 0
                    }}

                ColumnLayout {{
                    anchors.fill: parent
                    visible: root.activeTab === "media"
                    spacing: 8

                    Item {{
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.minimumHeight: 164

                        Kirigami.ShadowedRectangle {{
                            x: 3
                            y: 3
                            width: parent.width - 3
                            height: parent.height - 3
                            radius: root.rInner
                            shadow.size: 0
                            color: root.shadowHardColor
                        }}

                        Item {{
                            id: heroCard
                            x: 0
                            y: 0
                            width: parent.width - 3
                            height: parent.height - 3

                            Kirigami.ShadowedRectangle {{
                                anchors.fill: parent
                                radius: root.rInner
                                shadow.size: 0
                                color: root.mediaBaseColor
                            }}

                            Item {{
                                id: artClipContainer
                                anchors.fill: parent
                                anchors.margins: 2
                                clip: true

                                Kirigami.ShadowedRectangle {{
                                    anchors.fill: parent
                                    radius: Math.max(2, root.rInner - 2)
                                    shadow.size: 0
                                    color: root.mediaBaseColor
                                    visible: heroArtImg.status !== Image.Ready

                                    Kirigami.ShadowedRectangle {{
                                        x: -24
                                        y: -28
                                        width: 168
                                        height: 168
                                        radius: 84
                                        shadow.size: 0
                                        color: root.mediaDiscColor
                                        border.color: root.signalYellow
                                        border.width: 3
                                    }}
                                    Kirigami.ShadowedRectangle {{
                                        x: parent.width - 134
                                        y: -18
                                        width: 112
                                        height: 112
                                        radius: 56
                                        shadow.size: 0
                                        color: root.lilacAccent
                                        border.color: root.frameColor
                                        border.width: 2
                                        Kirigami.ShadowedRectangle {{
                                            width: 42
                                            height: 42
                                            radius: 21
                                            shadow.size: 0
                                            anchors.centerIn: parent
                                            color: root.signalYellow
                                            border.color: root.frameColor
                                            border.width: 2
                                        }}
                                    }}
                                    Kirigami.ShadowedRectangle {{
                                        x: 18
                                        y: 26
                                        width: 90
                                        height: 8
                                        radius: 4
                                        shadow.size: 0
                                        color: root.cyanAccent
                                        opacity: 0.75
                                    }}
                                    Kirigami.ShadowedRectangle {{
                                        x: 18
                                        y: 42
                                        width: 58
                                        height: 6
                                        radius: 3
                                        shadow.size: 0
                                        color: root.creamColor
                                        opacity: 0.4
                                    }}
                                }}

                                Image {{
                                    id: heroArtImg
                                    anchors.fill: parent
                                    visible: false
                                    cache: true
                                    asynchronous: true
                                    sourceSize.width: Math.round(360 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(360 * (Screen.devicePixelRatio || 1))
                                    source: root.cachedArtUrl
                                    fillMode: Image.PreserveAspectCrop
                                    smooth: true
                                    layer.enabled: true
                                    layer.smooth: true
                                    layer.textureSize: Qt.size(Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))), Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))))
                                }}

                                Rectangle {{
                                    id: heroArtMask
                                    anchors.fill: parent
                                    radius: Math.max(2, root.rInner - 2)
                                    color: "#000000"
                                    visible: false
                                    layer.enabled: true
                                    layer.smooth: true
                                    layer.textureSize: Qt.size(Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))), Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))))
                                }}

                                MultiEffect {{
                                    anchors.fill: parent
                                    visible: heroArtImg.status === Image.Ready
                                    source: heroArtImg
                                    maskSource: heroArtMask
                                    maskEnabled: true
                                    maskThresholdMin: 0.5
                                    maskSpreadAtMin: 1.0
                                }}

                                Rectangle {{
                                    anchors.fill: parent
                                    radius: Math.max(2, root.rInner - 2)
                                    gradient: Gradient {{
                                        GradientStop {{ position: 0.0; color: Qt.rgba(28 / 255, 27 / 255, 25 / 255, 0.20) }}
                                        GradientStop {{ position: 0.5; color: Qt.rgba(28 / 255, 27 / 255, 25 / 255, 0.62) }}
                                        GradientStop {{ position: 1.0; color: Qt.rgba(28 / 255, 27 / 255, 25 / 255, 0.92) }}
                                    }}
                                }}
                            }}

                            ColumnLayout {{
                                anchors.fill: parent
                                anchors.margins: 12
                                spacing: 6
                                z: 5

                                RowLayout {{
                                    Layout.fillWidth: true
                                    Kirigami.ShadowedRectangle {{
                                        width: 26
                                        height: 26
                                        radius: 13
                                        shadow.size: 0
                                        color: root.signalYellow
                                        border.color: root.frameColor
                                        border.width: 2
                                        SlabIcon {{
                                            width: 16
                                            height: 16
                                            anchors.centerIn: parent
                                            source: Qt.resolvedUrl("../icons/music-ink.svg")
                                        }}
                                    }}
                                    Item {{ Layout.fillWidth: true }}
                                    SlabBox {{
                                        height: 24
                                        width: outRow.implicitWidth + 14
                                        radius: root.rCtrl
                                        shadowOffset: 2
                                        fillColor: outMuteMouse.containsMouse ? root.selectionSoft : root.creamColor
                                        borderColor: root.frameColor
                                        borderWidth: 2
                                        pressed: outMuteMouse.pressed
                                        hovered: outMuteMouse.containsMouse
                                        Row {{
                                            id: outRow
                                            anchors.centerIn: parent
                                            spacing: 5
                                            SlabIcon {{
                                                width: 15
                                                height: 15
                                                anchors.verticalCenter: parent.verticalCenter
                                                source: Qt.resolvedUrl(root.volumeIconFile(root.volPercent, root.volMuted))
                                            }}
                                            Text {{
                                                anchors.verticalCenter: parent.verticalCenter
                                                width: Math.min(implicitWidth, 170)
                                                elide: Text.ElideRight
                                                text: root.volMuted ? "Muted" : root.audioSinkName
                                                color: root.inkColor
                                                font.family: root.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                        }}
                                        MouseArea {{
                                            id: outMuteMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: {{
                                                if (volumeLoader.item) volumeLoader.item.toggleMute()
                                            }}
                                        }}
                                    }}
                                }}

                                Item {{ Layout.fillHeight: true }}

                                RowLayout {{
                                    Layout.fillWidth: true
                                    spacing: 10

                                    ColumnLayout {{
                                        Layout.fillWidth: true
                                        spacing: 2
                                        Text {{
                                            Layout.fillWidth: true
                                            text: root.mediaTitle
                                            color: root.isDark ? root.inkColor : root.creamColor
                                            font.family: root.uiFont
                                            font.pixelSize: 15
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            elide: Text.ElideRight
                                        }}
                                        Text {{
                                            Layout.fillWidth: true
                                            text: root.mediaArtist
                                            color: root.mediaArtistColor
                                            font.family: root.uiFont
                                            font.pixelSize: 13
                                            font.weight: Font.DemiBold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            elide: Text.ElideRight
                                        }}
                                    }}

                                    SlabBox {{
                                        width: 44
                                        height: 44
                                        radius: root.rCard
                                        shadowOffset: 2
                                        borderWidth: 2
                                        borderColor: root.frameColor
                                        pressed: heroPlayMouse.pressed
                                        hovered: heroPlayMouse.containsMouse
                                        fillColor: heroPlayMouse.containsMouse ? root.yellowHoverTint : root.signalYellow
                                        SlabIcon {{
                                            width: 20
                                            height: 20
                                            anchors.centerIn: parent
                                            source: Qt.resolvedUrl(root.hasMediaPlaying ? "../icons/pause-ink.svg" : "../icons/play-ink.svg")
                                        }}
                                        MouseArea {{
                                            id: heroPlayMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: {{
                                                if (mprisLoader.item) mprisLoader.item.playPause()
                                            }}
                                        }}
                                    }}
                                }}

                                RowLayout {{
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 28
                                    spacing: 6

                                    SlabBox {{
                                        width: 30
                                        height: 28
                                        radius: root.rCard
                                        shadowOffset: 2
                                        borderWidth: 1
                                        borderColor: root.frameColor
                                        fillColor: prevMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                        pressed: prevMouse.pressed
                                        hovered: prevMouse.containsMouse
                                        SlabIcon {{
                                            width: 17
                                            height: 17
                                            anchors.centerIn: parent
                                            source: Qt.resolvedUrl((root.isDark ? "../icons/prev-ink-chalk.svg" : "../icons/prev-ink.svg"))
                                        }}
                                        MouseArea {{
                                            id: prevMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: {{
                                                if (mprisLoader.item) mprisLoader.item.previous()
                                            }}
                                        }}
                                    }}

                                    Item {{
                                        Layout.fillWidth: true
                                        height: 22

                                        Canvas {{
                                            id: waveCanvas
                                            anchors.fill: parent
                                            property real wavePhase: 0.0
                                            readonly property real displayProgress: root.hasMediaPlayer && root.mediaLenMicros > 0 ? root.mediaProgress : 0.36

                                            onDisplayProgressChanged: requestPaint()
                                            onWavePhaseChanged: requestPaint()
                                            onWidthChanged: requestPaint()
                                            onHeightChanged: requestPaint()

                                            Timer {{
                                                id: waveTimer
                                                interval: 33
                                                running: root.hasMediaPlaying && root.expanded && root.activeTab === "media"
                                                repeat: true
                                                onTriggered: waveCanvas.wavePhase = (waveCanvas.wavePhase + 0.18) % (Math.PI * 2)
                                            }}

                                            onPaint: {{
                                                var ctx = getContext("2d")
                                                ctx.clearRect(0, 0, width, height)
                                                var cy = height / 2
                                                var pad = 6
                                                var trackW = Math.max(10, width - pad * 2)
                                                var splitX = pad + trackW * Math.max(0, Math.min(1, displayProgress))

                                                ctx.strokeStyle = "rgba(251, 247, 240, 0.35)"
                                                ctx.lineWidth = 2.0
                                                ctx.lineCap = "round"
                                                ctx.beginPath()
                                                ctx.moveTo(splitX, cy)
                                                ctx.lineTo(pad + trackW, cy)
                                                ctx.stroke()

                                                ctx.strokeStyle = root.hasMediaPlaying ? root.coralAccent : (root.isDark ? "#F4EFE6" : root.creamColor)
                                                ctx.lineWidth = 2.5
                                                ctx.lineCap = "round"
                                                ctx.lineJoin = "round"
                                                ctx.beginPath()
                                                var amp = root.hasMediaPlaying ? 3.2 : 2.2
                                                var freq = 0.26
                                                for (var px = pad; px <= splitX; px += 2) {{
                                                    var py = cy + Math.sin((px - pad) * freq - wavePhase) * amp
                                                    if (px === pad) ctx.moveTo(px, py)
                                                    else ctx.lineTo(px, py)
                                                }}
                                                ctx.stroke()
                                            }}
                                        }}

                                        Kirigami.ShadowedRectangle {{
                                            width: 10
                                            height: 16
                                            radius: 5
                                            shadow.size: 0
                                            anchors.verticalCenter: parent.verticalCenter
                                            x: Math.max(1, Math.min(parent.width - width - 1, Math.round(6 + (parent.width - 12) * waveCanvas.displayProgress - width / 2)))
                                            color: root.isDark ? "#F4EFE6" : root.creamColor
                                            border.color: root.frameColor
                                            border.width: 2
                                            Behavior on x {{
                                                enabled: !seekMouse.dragging
                                                NumberAnimation {{ duration: 130; easing.type: Easing.OutCubic }}
                                            }}
                                        }}

                                        MouseArea {{
                                            id: seekMouse
                                            readonly property bool dragging: pressed
                                            anchors.fill: parent
                                            onPressed: function(mouse) {{
                                                if (mprisLoader.item) mprisLoader.item.seekToFraction((mouse.x - 6) / Math.max(1, width - 12))
                                            }}
                                            onPositionChanged: function(mouse) {{
                                                if (pressed && mprisLoader.item) mprisLoader.item.seekToFraction((mouse.x - 6) / Math.max(1, width - 12))
                                            }}
                                        }}
                                    }}

                                    SlabBox {{
                                        width: 30
                                        height: 28
                                        radius: root.rCard
                                        shadowOffset: 2
                                        borderWidth: 1
                                        borderColor: root.frameColor
                                        fillColor: nextMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                        pressed: nextMouse.pressed
                                        hovered: nextMouse.containsMouse
                                        SlabIcon {{
                                            width: 17
                                            height: 17
                                            anchors.centerIn: parent
                                            source: Qt.resolvedUrl((root.isDark ? "../icons/next-ink-chalk.svg" : "../icons/next-ink.svg"))
                                        }}
                                        MouseArea {{
                                            id: nextMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: {{
                                                if (mprisLoader.item) mprisLoader.item.next()
                                            }}
                                        }}
                                    }}
                                }}
                            }}

                            Kirigami.ShadowedRectangle {{
                                anchors.fill: parent
                                radius: root.rInner
                                shadow.size: 0
                                color: "transparent"
                                border.color: root.frameColor
                                border.width: 2
                                z: 20
                            }}
                        }}
                    }}

                    Kirigami.ShadowedRectangle {{
                        Layout.fillWidth: true
                        Layout.preferredHeight: 34
                        radius: root.rCtrl
                        shadow.size: 0
                        color: root.surfaceColor
                        border.color: root.frameColor
                        border.width: 2

                        RowLayout {{
                            anchors.fill: parent
                            anchors.leftMargin: 8
                            anchors.rightMargin: 10
                            spacing: 8

                            Item {{
                                width: 22
                                height: 22
                                SlabIcon {{
                                    width: 18
                                    height: 18
                                    anchors.centerIn: parent
                                    source: Qt.resolvedUrl(root.volumeIconFile(root.volPercent, root.volMuted))
                                }}
                                MouseArea {{
                                    anchors.fill: parent
                                    onClicked: {{
                                        if (volumeLoader.item) volumeLoader.item.toggleMute()
                                    }}
                                }}
                            }}

                            Item {{
                                Layout.fillWidth: true
                                height: 20
                                Kirigami.ShadowedRectangle {{
                                    anchors.verticalCenter: parent.verticalCenter
                                    width: parent.width
                                    height: 10
                                    radius: root.rMicro
                                    shadow.size: 0
                                    color: root.isDark ? root.barMutedColor : root.creamColor
                                    border.color: root.frameColor
                                    border.width: 1
                                    Kirigami.ShadowedRectangle {{
                                        id: islandVolFill
                                        x: 2
                                        y: 2
                                        width: Math.max(4, (parent.width - 4) * (root.volPercent / 100.0))
                                        height: parent.height - 4
                                        radius: 2
                                        shadow.size: 0
                                        color: root.volMuted ? root.mutedInk : root.skyAccent
                                        Behavior on width {{
                                            enabled: !islandVolMouse.pressed
                                            NumberAnimation {{ duration: 130; easing.type: Easing.OutCubic }}
                                        }}
                                    }}
                                }}
                                Kirigami.ShadowedRectangle {{
                                    id: islandVolKnob
                                    width: 14
                                    height: 16
                                    radius: root.rMicro
                                    shadow.size: 0
                                    anchors.verticalCenter: parent.verticalCenter
                                    x: Math.max(0, Math.min(parent.width - width, Math.round((parent.width - width) * (root.volPercent / 100.0))))
                                    color: root.surfaceColor
                                    border.color: root.frameColor
                                    border.width: 2
                                    Behavior on x {{
                                        enabled: !islandVolMouse.pressed
                                        NumberAnimation {{ duration: 130; easing.type: Easing.OutCubic }}
                                    }}
                                }}
                                MouseArea {{
                                    id: islandVolMouse
                                    anchors.fill: parent
                                    onPressed: function(mouse) {{
                                        if (volumeLoader.item) volumeLoader.item.setVolumePercent(Math.round((mouse.x / width) * 100))
                                    }}
                                    onPositionChanged: function(mouse) {{
                                        if (pressed && volumeLoader.item) volumeLoader.item.setVolumePercent(Math.round((mouse.x / width) * 100))
                                    }}
                                }}
                            }}

                            Text {{
                                width: 34
                                horizontalAlignment: Text.AlignRight
                                text: root.volPercent + "%"
                                color: root.inkColor
                                font.family: root.monoFont
                                font.pixelSize: 11
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}
                        }}
                    }}
                }}

                ColumnLayout {{
                    anchors.fill: parent
                    visible: root.activeTab === "weather"
                    spacing: 6

                    Item {{
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.minimumHeight: 118

                        Kirigami.ShadowedRectangle {{
                            x: 2
                            y: 2
                            width: parent.width - 2
                            height: parent.height - 2
                            radius: root.rCard
                            shadow.size: 0
                            color: root.shadowHardColor
                        }}

                        Kirigami.ShadowedRectangle {{
                            x: 0
                            y: 0
                            width: parent.width - 2
                            height: parent.height - 2
                            radius: root.rCard
                            shadow.size: 0
                            color: root.surfaceColor
                            border.color: root.frameColor
                            border.width: 2

                            ColumnLayout {{
                                anchors.fill: parent
                                anchors.leftMargin: 10
                                anchors.rightMargin: 10
                                anchors.topMargin: root.cityEditing ? 8 : 10
                                anchors.bottomMargin: root.cityEditing ? 8 : 10
                                spacing: root.cityEditing ? 4 : 6

                              RowLayout {{
                                Layout.fillWidth: true
                                spacing: 12

                                Item {{
                                    width: 58
                                    height: 58
                                    Kirigami.ShadowedRectangle {{
                                        x: 2
                                        y: 2
                                        width: 56
                                        height: 56
                                        radius: 12
                                        shadow.size: 0
                                        color: root.shadowHardColor
                                    }}
                                    Kirigami.ShadowedRectangle {{
                                        x: 0
                                        y: 0
                                        width: 56
                                        height: 56
                                        radius: 12
                                        shadow.size: 0
                                        color: root.skyAccent
                                        border.color: root.frameColor
                                        border.width: 2
                                        SlabIcon {{
                                            anchors.centerIn: parent
                                            width: 42
                                            height: 42
                                            sourceSize.width: Math.round(42 * Screen.devicePixelRatio)
                                            sourceSize.height: Math.round(42 * Screen.devicePixelRatio)
                                            source: root.weatherIconUrl(root.weatherIconName)
                                        }}
                                    }}
                                }}

                                ColumnLayout {{
                                    Layout.fillWidth: true
                                    spacing: 0
                                    Text {{
                                        text: (root.weatherNeedsCity || !root.weatherTempValid) ? ("--°" + root.tempUnit) : (root.formatTemp(root.weatherTemp) + root.tempUnit)
                                        color: root.inkColor
                                        font.family: root.uiFont
                                        font.pixelSize: 26
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                    Text {{
                                        text: root.weatherCondition
                                        color: root.inkColor
                                        font.family: root.uiFont
                                        font.pixelSize: 13
                                        font.weight: Font.DemiBold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                        elide: Text.ElideRight
                                        Layout.fillWidth: true
                                    }}
                                    Item {{
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 24

                                        Row {{
                                            visible: !root.cityEditing
                                            anchors.verticalCenter: parent.verticalCenter
                                            width: parent.width
                                            spacing: 5
                                            Text {{
                                                width: Math.min(implicitWidth, parent.width - 18)
                                                anchors.verticalCenter: parent.verticalCenter
                                                text: (root.weatherNeedsCity ? "Set City" : root.weatherCity) + " · " + root.weatherUpdated
                                                color: root.mutedInk
                                                font.family: root.monoFont
                                                font.pixelSize: 11
                                                font.weight: Font.Medium
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                                elide: Text.ElideRight
                                            }}
                                            SlabIcon {{
                                                width: 12
                                                height: 12
                                                anchors.verticalCenter: parent.verticalCenter
                                                source: Qt.resolvedUrl((root.isDark ? "../icons/edit-ink-chalk.svg" : "../icons/edit-ink.svg"))
                                            }}
                                        }}
                                        MouseArea {{
                                            visible: !root.cityEditing
                                            anchors.fill: parent
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: {{
                                                cityEditField.text = root.weatherCityCfg
                                                root.cityEditing = true
                                                cityEditField.forceActiveFocus()
                                            }}
                                        }}

                                        RowLayout {{
                                            visible: root.cityEditing
                                            anchors.fill: parent
                                            spacing: 4
                                            QQC2.TextField {{
                                                id: cityEditField
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 24
                                                Layout.minimumHeight: 24
                                                topPadding: 2
                                                bottomPadding: 2
                                                leftPadding: 7
                                                rightPadding: 7
                                                placeholderText: "Enter city..."
                                                color: root.inkColor
                                                placeholderTextColor: root.isDark ? "#B3AA9C" : "#5B554C"
                                                selectionColor: root.signalYellow
                                                selectedTextColor: root.cInkOnAccent
                                                verticalAlignment: TextInput.AlignVCenter
                                                font.family: root.uiFont
                                                font.pixelSize: 11
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                                background: Kirigami.ShadowedRectangle {{
                                                    radius: root.rMicro
                                                    shadow.size: 0
                                                    color: root.isDark ? "{dk['surface_canvas']}" : root.surfaceColor
                                                    border.color: cityEditField.activeFocus ? (root.isDark ? root.inkColor : root.frameColor) : root.frameColor
                                                    border.width: 1
                                                }}
                                                onAccepted: root.submitCityEdit(text)
                                            }}
                                            SlabBox {{
                                                width: 24
                                                height: 24
                                                radius: root.rMicro
                                                shadowOffset: 2
                                                fillColor: cityOkMouse.containsMouse ? root.yellowHoverTint : root.signalYellow
                                                borderColor: root.frameColor
                                                borderWidth: 1
                                                pressed: cityOkMouse.pressed
                                                hovered: cityOkMouse.containsMouse
                                                SlabIcon {{
                                                    width: 13
                                                    height: 13
                                                    anchors.centerIn: parent
                                                    source: Qt.resolvedUrl("../icons/check-ink.svg")
                                                }}
                                                MouseArea {{
                                                    id: cityOkMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    onClicked: root.submitCityEdit(cityEditField.text)
                                                }}
                                            }}
                                            SlabBox {{
                                                width: 24
                                                height: 24
                                                radius: root.rMicro
                                                shadowOffset: 2
                                                fillColor: cityCancelMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                                borderColor: root.frameColor
                                                borderWidth: 1
                                                pressed: cityCancelMouse.pressed
                                                hovered: cityCancelMouse.containsMouse
                                                SlabIcon {{
                                                    width: 12
                                                    height: 12
                                                    anchors.centerIn: parent
                                                    source: Qt.resolvedUrl((root.isDark ? "../icons/close-ink-chalk.svg" : "../icons/close-ink.svg"))
                                                }}
                                                MouseArea {{
                                                    id: cityCancelMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    onClicked: root.cityEditing = false
                                                }}
                                            }}
                                        }}
                                    }}
                                }}

                                SlabBox {{
                                    Layout.alignment: Qt.AlignTop
                                    width: 24
                                    height: 24
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: wRefMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: wRefMouse.pressed
                                    hovered: wRefMouse.containsMouse
                                    SlabIcon {{
                                        width: 15
                                        height: 15
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl((root.isDark ? "../icons/refresh-ink-chalk.svg" : "../icons/refresh-ink.svg"))
                                    }}
                                    MouseArea {{
                                        id: wRefMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: {{
                                            if (weatherLoader.item) weatherLoader.item.refresh(true)
                                        }}
                                    }}
                                }}
                              }}

                              Text {{
                                visible: root.cityEditing
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                text: "Auto uses IP lookup (geojs.io / ipwho.is) + Open-Meteo; manual city disables IP lookup."
                                color: root.mutedInk
                                font.family: root.uiFont
                                font.pixelSize: 9
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                              }}

                              RowLayout {{
                                Layout.fillWidth: true
                                Layout.preferredHeight: 24
                                Layout.minimumHeight: 24
                                Layout.maximumHeight: 24
                                implicitHeight: 24
                                spacing: 6

                                Kirigami.ShadowedRectangle {{
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    Layout.preferredHeight: 24
                                    Layout.minimumHeight: 24
                                    implicitHeight: 24
                                    radius: root.rMicro
                                    shadow.size: 0
                                    color: root.tintYellow
                                    border.color: root.frameColor
                                    border.width: 1
                                    Text {{
                                        id: feelsTxt
                                        anchors.centerIn: parent
                                        text: (root.weatherNeedsCity || !root.weatherTempValid) ? "FEELS --°" : ("FEELS " + root.formatTemp(root.weatherFeels))
                                        color: root.cInkOnAccent
                                        font.family: root.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                }}
                                Kirigami.ShadowedRectangle {{
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    Layout.preferredHeight: 24
                                    Layout.minimumHeight: 24
                                    implicitHeight: 24
                                    radius: root.rMicro
                                    shadow.size: 0
                                    color: root.surfaceColor
                                    border.color: root.frameColor
                                    border.width: 1
                                    Text {{
                                        id: humTxt
                                        anchors.centerIn: parent
                                        text: "HUM " + root.weatherHum + "%"
                                        color: root.inkColor
                                        font.family: root.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                }}
                                Kirigami.ShadowedRectangle {{
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    Layout.preferredHeight: 24
                                    Layout.minimumHeight: 24
                                    implicitHeight: 24
                                    radius: root.rMicro
                                    shadow.size: 0
                                    color: root.surfaceColor
                                    border.color: root.frameColor
                                    border.width: 1
                                    Text {{
                                        id: windTxt
                                        anchors.centerIn: parent
                                        text: "WIND " + root.formatWind(root.weatherWind)
                                        color: root.inkColor
                                        font.family: root.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                }}
                              }}
                            }}
                        }}
                    }}
                    RowLayout {{
                        Layout.fillWidth: true
                        Layout.preferredHeight: root.cityEditing ? 72 : 84
                        spacing: 6

                        Repeater {{
                            model: root.weatherHourly
                            SlabBox {{
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                radius: root.rCtrl
                                shadowOffset: 2
                                fillColor: (hqMouse.containsMouse || hqMouse.pressed) ? root.cHoverNeutral : root.surfaceColor
                                borderColor: root.frameColor
                                borderWidth: 1
                                pressed: hqMouse.pressed
                                hovered: hqMouse.containsMouse

                                Kirigami.ShadowedRectangle {{
                                    id: hourTimePill
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    anchors.top: parent.top
                                    anchors.topMargin: root.cityEditing ? 4 : 7
                                    height: 18
                                    width: hourTimeTxt.implicitWidth + 14
                                    radius: root.rMicro
                                    shadow.size: 0
                                    color: index === 0 ? root.signalYellow : root.altPaperColor
                                    border.color: root.frameColor
                                    border.width: 1
                                    Text {{
                                        id: hourTimeTxt
                                        anchors.centerIn: parent
                                        text: String(modelData.time || modelData.label || "")
                                        color: index === 0 ? root.cInkOnAccent : root.inkColor
                                        font.family: root.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                }}
                                SlabIcon {{
                                    id: hourIcon
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    anchors.top: hourTimePill.bottom
                                    anchors.topMargin: root.cityEditing ? 2 : 6
                                    width: root.cityEditing ? 24 : 28
                                    height: root.cityEditing ? 24 : 28
                                    sourceSize.width: Math.round((root.cityEditing ? 24 : 28) * Screen.devicePixelRatio)
                                    sourceSize.height: Math.round((root.cityEditing ? 24 : 28) * Screen.devicePixelRatio)
                                    source: root.isDark ? Qt.resolvedUrl("../icons/weather-" + String(modelData.icon).replace("-chalk", "").replace("-dark", "") + "-dark.svg") : root.weatherIconUrl(modelData.icon)
                                }}
                                Text {{
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    anchors.top: hourIcon.bottom
                                    anchors.topMargin: root.cityEditing ? 1 : 3
                                    text: root.formatTemp(modelData.temp)
                                    color: root.inkColor
                                    font.family: root.uiFont
                                    font.pixelSize: 12
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                                MouseArea {{
                                    id: hqMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                }}
                            }}
                        }}
                    }}
                }}

                Item {{
                    id: calTabRoot
                    anchors.fill: parent
                    visible: root.activeTab === "calendar"
                    clip: true

                    function switchCalSubView(nxt) {{
                        root.calSubDir = nxt >= root.calSubView ? 1 : -1
                        root.calSubView = nxt
                        calSubAnim.restart()
                    }}

                    ParallelAnimation {{
                        id: calSubAnim
                        NumberAnimation {{
                            target: calSubSlideTx
                            property: "x"
                            from: root.calSubDir * 12
                            to: 0
                            duration: 110
                            easing.type: Easing.OutCubic
                        }}
                        NumberAnimation {{
                            target: calSubWrap
                            property: "opacity"
                            from: 0.2
                            to: 1.0
                            duration: 110
                            easing.type: Easing.OutCubic
                        }}
                    }}

                    Item {{
                        id: calSubWrap
                        anchors.fill: parent
                        anchors.margins: 2
                        transform: Translate {{
                            id: calSubSlideTx
                            x: 0
                        }}

                        ColumnLayout {{
                            anchors.fill: parent
                            visible: root.calSubView === 0
                            spacing: 4

                            RowLayout {{
                                Layout.fillWidth: true
                                Layout.preferredHeight: 28
                                spacing: 5
                                Text {{
                                    text: root.monthNames[root.calMonth] + " " + root.calYear
                                    color: root.inkColor
                                    font.family: root.uiFont
                                    font.pixelSize: 13
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                                Item {{ Layout.fillWidth: true }}
                                SlabBox {{
                                    height: 24
                                    width: Math.max(100, Math.ceil(tasksBtnTxt.implicitWidth) + 22)
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: tasksBtnMouse.pressed ? root.mintWashTint : (tasksBtnMouse.containsMouse ? root.mintHoverTint : root.mintAccent)
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: tasksBtnMouse.pressed
                                    hovered: tasksBtnMouse.containsMouse
                                    Text {{
                                        id: tasksBtnTxt
                                        anchors.centerIn: parent
                                        text: "Tasks (" + root.openTaskCount + ")"
                                        color: tasksBtnMouse.pressed && root.isDark ? root.inkColor : root.cInkOnAccent
                                        font.family: root.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                    MouseArea {{
                                        id: tasksBtnMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: calTabRoot.switchCalSubView(2)
                                    }}
                                }}
                                SlabBox {{
                                    visible: root.calYear !== new Date().getFullYear() || root.calMonth !== new Date().getMonth()
                                    height: 24
                                    width: todayTxt.implicitWidth + 10
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: todayMouse.containsMouse ? root.yellowHoverTint : root.signalYellow
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: todayMouse.pressed
                                    hovered: todayMouse.containsMouse
                                    Text {{
                                        id: todayTxt
                                        anchors.centerIn: parent
                                        text: "TODAY"
                                        color: root.cInkOnAccent
                                        font.family: root.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                    MouseArea {{
                                        id: todayMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: root.jumpToday()
                                    }}
                                }}
                                SlabBox {{
                                    width: 24
                                    height: 24
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: calPrevMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: calPrevMouse.pressed
                                    hovered: calPrevMouse.containsMouse
                                    SlabIcon {{
                                        width: 14
                                        height: 14
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl((root.isDark ? "../icons/cal-prev-ink-chalk.svg" : "../icons/cal-prev-ink.svg"))
                                    }}
                                    MouseArea {{
                                        id: calPrevMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: root.stepMonth(-1)
                                    }}
                                }}
                                SlabBox {{
                                    width: 24
                                    height: 24
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: calNextMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: calNextMouse.pressed
                                    hovered: calNextMouse.containsMouse
                                    SlabIcon {{
                                        width: 14
                                        height: 14
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl((root.isDark ? "../icons/cal-next-ink-chalk.svg" : "../icons/cal-next-ink.svg"))
                                    }}
                                    MouseArea {{
                                        id: calNextMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: root.stepMonth(1)
                                    }}
                                }}
                            }}

                            Item {{
                                Layout.fillWidth: true
                                Layout.preferredHeight: 20

                                Row {{
                                    width: parent.width
                                    height: 18
                                    spacing: 4
                                    Repeater {{
                                        model: ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
                                        Item {{
                                            width: Math.floor((parent.width - 24) / 7)
                                            height: 18
                                            Text {{
                                                anchors.centerIn: parent
                                                text: modelData
                                                color: root.mutedInk
                                                font.family: root.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                        }}
                                    }}
                                }}
                                Rectangle {{
                                    anchors.left: parent.left
                                    anchors.right: parent.right
                                    anchors.bottom: parent.bottom
                                    height: 1
                                    color: root.subtleDivider
                                }}
                            }}
                            Grid {{
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                columns: 7
                                rows: 6
                                columnSpacing: 4
                                rowSpacing: 4
                                Repeater {{
                                    model: root.calendarCells
                                    Item {{
                                        readonly property bool hov: dayMouse.containsMouse
                                        readonly property bool hasEv: (root.plannerEvents[modelData.dateKey] || []).length > 0
                                        width: Math.floor((parent.width - 24) / 7)
                                        height: Math.floor((parent.height - 20) / 6)

                                        Kirigami.ShadowedRectangle {{
                                            visible: Boolean(modelData.isToday)
                                            x: 1
                                            y: 1
                                            width: parent.width - 1
                                            height: parent.height - 1
                                            radius: root.rCtrl
                                            shadow.size: 0
                                            color: root.shadowHardColor
                                        }}

                                        Kirigami.ShadowedRectangle {{
                                            x: dayMouse.pressed ? 1 : ((hov && modelData.currentMonth) ? -1 : 0)
                                            y: dayMouse.pressed ? 1 : ((hov && modelData.currentMonth) ? -1 : 0)
                                            width: parent.width - (modelData.isToday ? 1 : 0)
                                            height: parent.height - (modelData.isToday ? 1 : 0)
                                            radius: root.rCtrl
                                            shadow.size: 0
                                            color: modelData.isToday ? (dayMouse.pressed ? root.signalYellow : (hov ? root.yellowHoverTint : root.signalYellow)) : (parent.parent.hasEv && modelData.currentMonth ? root.lilacAccent : ((hov || dayMouse.pressed) && modelData.currentMonth ? root.selectionSoft : Qt.alpha(root.selectionSoft, 0)))
                                            border.color: modelData.isToday ? root.inkColor : (parent.parent.hasEv && modelData.currentMonth ? root.inkColor : (hov && modelData.currentMonth ? root.mutedInk : Qt.alpha(root.mutedInk, 0)))
                                            border.width: modelData.isToday ? 2 : (parent.parent.hasEv && modelData.currentMonth ? 2 : 1)
                                            Behavior on x {{
                                                NumberAnimation {{
                                                    duration: dayMouse.pressed ? 55 : 130
                                                    easing.type: dayMouse.pressed ? Easing.OutQuad : (dayMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                                                }}
                                            }}
                                            Behavior on y {{
                                                NumberAnimation {{
                                                    duration: dayMouse.pressed ? 55 : 130
                                                    easing.type: dayMouse.pressed ? Easing.OutQuad : (dayMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                                                }}
                                            }}
                                            Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                            Text {{
                                                anchors.centerIn: parent
                                                anchors.verticalCenterOffset: parent.parent.hasEv ? -2 : 0
                                                text: String(modelData.day)
                                                color: modelData.isToday && modelData.currentMonth ? root.cInkOnAccent : (modelData.currentMonth ? root.inkColor : root.overflowInk)
                                                font.family: root.monoFont
                                                font.pixelSize: 11
                                                font.weight: (Boolean(modelData.isToday) || Boolean(modelData.currentMonth)) ? Font.Bold : Font.Medium
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            Kirigami.ShadowedRectangle {{
                                                visible: parent.parent.hasEv
                                                width: 4
                                                height: 4
                                                radius: 2
                                                shadow.size: 0
                                                anchors.horizontalCenter: parent.horizontalCenter
                                                anchors.bottom: parent.bottom
                                                anchors.bottomMargin: 2
                                                color: root.mintAccent
                                                border.color: root.frameColor
                                                border.width: 1
                                            }}
                                        }}

                                        MouseArea {{
                                            id: dayMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: {{
                                                root.selectedDateKey = modelData.dateKey
                                                calTabRoot.switchCalSubView(1)
                                            }}
                                        }}
                                    }}
                                }}
                            }}
                        }}

                        ColumnLayout {{
                            anchors.fill: parent
                            visible: root.calSubView === 1
                            spacing: 6

                            RowLayout {{
                                Layout.fillWidth: true
                                Layout.preferredHeight: 28
                                spacing: 6

                                SlabBox {{
                                    height: 24
                                    width: evBackRow.implicitWidth + 12
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: evBackMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: evBackMouse.pressed
                                    hovered: evBackMouse.containsMouse
                                    Row {{
                                        id: evBackRow
                                        anchors.centerIn: parent
                                        spacing: 4
                                        SlabIcon {{
                                            width: 13
                                            height: 13
                                            anchors.verticalCenter: parent.verticalCenter
                                            source: Qt.resolvedUrl((root.isDark ? "../icons/cal-prev-ink-chalk.svg" : "../icons/cal-prev-ink.svg"))
                                        }}
                                        Text {{
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: "Back"
                                            color: root.inkColor
                                            font.family: root.monoFont
                                            font.pixelSize: 10
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}
                                    }}
                                    MouseArea {{
                                        id: evBackMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: calTabRoot.switchCalSubView(0)
                                    }}
                                }}

                                Text {{
                                    Layout.fillWidth: true
                                    text: root.formatDateHeader(root.selectedDateKey) + " · " + ((root.plannerEvents[root.selectedDateKey] || []).length) + " EVENTS"
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 11
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                    elide: Text.ElideRight
                                }}
                            }}

                            RowLayout {{
                                Layout.fillWidth: true
                                Layout.preferredHeight: 30
                                spacing: 6

                                QQC2.TextField {{
                                    id: evTitleInput
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 30
                                    placeholderText: "Add reminder..."
                                    color: root.inkColor
                                    placeholderTextColor: root.mutedInk
                                    font.family: root.uiFont
                                    font.pixelSize: 12
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                    verticalAlignment: TextInput.AlignVCenter
                                    leftPadding: 8
                                    rightPadding: 8
                                    background: Kirigami.ShadowedRectangle {{
                                        radius: root.rCtrl
                                        shadow.size: 0
                                        color: root.surfaceColor
                                        border.color: evTitleInput.activeFocus ? root.seaTealText : root.inkColor
                                        border.width: 1
                                    }}
                                    Keys.onReturnPressed: {{
                                        root.addPlannerEvent(root.selectedDateKey, evTimeInput.text, evTitleInput.text)
                                        evTimeInput.text = ""
                                        evTitleInput.text = ""
                                    }}
                                }}

                                QQC2.TextField {{
                                    id: evTimeInput
                                    Layout.preferredWidth: 58
                                    Layout.preferredHeight: 30
                                    placeholderText: "HH:MM"
                                    color: root.inkColor
                                    placeholderTextColor: root.mutedInk
                                    font.family: root.monoFont
                                    font.pixelSize: 11
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                    verticalAlignment: TextInput.AlignVCenter
                                    leftPadding: 6
                                    rightPadding: 6
                                    background: Kirigami.ShadowedRectangle {{
                                        radius: root.rCtrl
                                        shadow.size: 0
                                        color: root.surfaceColor
                                        border.color: evTimeInput.activeFocus ? root.seaTealText : root.inkColor
                                        border.width: 1
                                    }}
                                    Keys.onReturnPressed: {{
                                        root.addPlannerEvent(root.selectedDateKey, evTimeInput.text, evTitleInput.text)
                                        evTimeInput.text = ""
                                        evTitleInput.text = ""
                                    }}
                                }}

                                SlabBox {{
                                    width: 30
                                    height: 30
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: evAddMouse.containsMouse ? root.yellowHoverTint : root.signalYellow
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: evAddMouse.pressed
                                    hovered: evAddMouse.containsMouse
                                    SlabIcon {{
                                        width: 15
                                        height: 15
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl("../icons/plus-ink.svg")
                                    }}
                                    MouseArea {{
                                        id: evAddMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: {{
                                            root.addPlannerEvent(root.selectedDateKey, evTimeInput.text, evTitleInput.text)
                                            evTimeInput.text = ""
                                            evTitleInput.text = ""
                                        }}
                                    }}
                                }}
                            }}

                            ListView {{
                                id: dayEventsList
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                clip: true
                                spacing: 5
                                model: root.plannerEvents[root.selectedDateKey] || []

                                delegate: Kirigami.ShadowedRectangle {{
                                    width: dayEventsList.width
                                    height: 32
                                    radius: root.rCtrl
                                    shadow.size: 0
                                    color: root.surfaceColor
                                    border.color: root.frameColor
                                    border.width: 1

                                    RowLayout {{
                                        anchors.fill: parent
                                        anchors.leftMargin: 8
                                        anchors.rightMargin: 6
                                        spacing: 6

                                        Kirigami.ShadowedRectangle {{
                                            readonly property bool hasTm: String(modelData.time || "").length > 0
                                            height: 20
                                            width: evTmTxt.implicitWidth + 10
                                            radius: root.rMicro
                                            shadow.size: 0
                                            color: hasTm ? root.lilacAccent : root.altPaperColor
                                            border.color: root.frameColor
                                            border.width: 1
                                            Text {{
                                                id: evTmTxt
                                                anchors.centerIn: parent
                                                text: parent.hasTm ? String(modelData.time || "") : "ALL DAY"
                                                color: parent.hasTm ? root.cInkOnAccent : root.mutedInk
                                                font.family: root.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                        }}

                                        SlabIcon {{
                                            width: 13
                                            height: 13
                                            Layout.alignment: Qt.AlignVCenter
                                            source: Qt.resolvedUrl(Boolean(modelData.notified) ? (root.isDark ? "../icons/check-ink-chalk.svg" : "../icons/check-ink.svg") : (root.isDark ? "../icons/bell-ink-chalk.svg" : "../icons/bell-ink.svg"))
                                        }}

                                        Text {{
                                            Layout.fillWidth: true
                                            text: String(modelData.title || "")
                                            color: root.inkColor
                                            font.family: root.uiFont
                                            font.pixelSize: 12
                                            font.weight: Font.DemiBold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            elide: Text.ElideRight
                                        }}

                                        SlabBox {{
                                            width: 22
                                            height: 22
                                            radius: root.rMicro
                                            shadowOffset: 2
                                            fillColor: evDelMouse.containsMouse ? root.coralAccent : root.altPaperColor
                                            borderColor: root.frameColor
                                            borderWidth: 1
                                            pressed: evDelMouse.pressed
                                            hovered: evDelMouse.containsMouse
                                            SlabIcon {{
                                                width: 12
                                                height: 12
                                                anchors.centerIn: parent
                                                source: Qt.resolvedUrl((!root.isDark || evDelMouse.containsMouse || evDelMouse.pressed) ? "../icons/close-ink.svg" : "../icons/close-ink-chalk.svg")
                                            }}
                                            MouseArea {{
                                                id: evDelMouse
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                onClicked: root.deletePlannerEvent(root.selectedDateKey, String(modelData.id))
                                            }}
                                        }}
                                    }}
                                }}

                                Text {{
                                    visible: dayEventsList.count === 0
                                    anchors.centerIn: parent
                                    text: "No events scheduled for this day"
                                    color: root.mutedInk
                                    font.family: root.uiFont
                                    font.pixelSize: 11
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                            }}
                        }}

                        ColumnLayout {{
                            anchors.fill: parent
                            visible: root.calSubView === 2
                            spacing: 6

                            RowLayout {{
                                Layout.fillWidth: true
                                Layout.preferredHeight: 28
                                spacing: 6

                                SlabBox {{
                                    height: 24
                                    width: tBackRow.implicitWidth + 12
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: tBackMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: tBackMouse.pressed
                                    hovered: tBackMouse.containsMouse
                                    Row {{
                                        id: tBackRow
                                        anchors.centerIn: parent
                                        spacing: 4
                                        SlabIcon {{
                                            width: 13
                                            height: 13
                                            anchors.verticalCenter: parent.verticalCenter
                                            source: Qt.resolvedUrl((root.isDark ? "../icons/cal-prev-ink-chalk.svg" : "../icons/cal-prev-ink.svg"))
                                        }}
                                        Text {{
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: "Month"
                                            color: root.inkColor
                                            font.family: root.monoFont
                                            font.pixelSize: 10
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}
                                    }}
                                    MouseArea {{
                                        id: tBackMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: calTabRoot.switchCalSubView(0)
                                    }}
                                }}

                                Text {{
                                    Layout.fillWidth: true
                                    text: "TASKS"
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 12
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}

                                Text {{
                                    text: (root.plannerTasks.length - root.openTaskCount) + "/" + root.plannerTasks.length + " done"
                                    color: root.mutedInk
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                            }}

                            RowLayout {{
                                Layout.fillWidth: true
                                Layout.preferredHeight: 30
                                spacing: 6

                                QQC2.TextField {{
                                    id: taskTextInput
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 30
                                    placeholderText: "Add a task..."
                                    color: root.inkColor
                                    placeholderTextColor: root.mutedInk
                                    font.family: root.uiFont
                                    font.pixelSize: 12
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                    verticalAlignment: TextInput.AlignVCenter
                                    leftPadding: 8
                                    rightPadding: 8
                                    background: Kirigami.ShadowedRectangle {{
                                        radius: root.rCtrl
                                        shadow.size: 0
                                        color: root.surfaceColor
                                        border.color: taskTextInput.activeFocus ? root.seaTealText : root.inkColor
                                        border.width: 1
                                    }}
                                    Keys.onReturnPressed: {{
                                        root.addPlannerTask(taskTextInput.text)
                                        taskTextInput.text = ""
                                    }}
                                }}

                                SlabBox {{
                                    width: 30
                                    height: 30
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: taskAddMouse.containsMouse ? root.yellowHoverTint : root.signalYellow
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: taskAddMouse.pressed
                                    hovered: taskAddMouse.containsMouse
                                    SlabIcon {{
                                        width: 15
                                        height: 15
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl("../icons/plus-ink.svg")
                                    }}
                                    MouseArea {{
                                        id: taskAddMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: {{
                                            root.addPlannerTask(taskTextInput.text)
                                            taskTextInput.text = ""
                                        }}
                                    }}
                                }}
                            }}

                            ListView {{
                                id: tasksList
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                clip: true
                                spacing: 5
                                model: root.plannerTasks

                                delegate: Kirigami.ShadowedRectangle {{
                                    readonly property bool isDone: Boolean(modelData.done)
                                    width: tasksList.width
                                    height: 32
                                    radius: root.rCtrl
                                    shadow.size: 0
                                    color: isDone ? root.altPaperColor : root.surfaceColor
                                    border.color: root.frameColor
                                    border.width: 1

                                    RowLayout {{
                                        anchors.fill: parent
                                        anchors.leftMargin: 8
                                        anchors.rightMargin: 6
                                        spacing: 8

                                        Kirigami.ShadowedRectangle {{
                                            width: 18
                                            height: 18
                                            radius: root.rMicro
                                            shadow.size: 0
                                            color: parent.parent.isDone ? root.mintAccent : root.surfaceColor
                                            border.color: root.frameColor
                                            border.width: 1
                                            Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                            SlabIcon {{
                                                visible: parent.parent.parent.isDone
                                                width: 12
                                                height: 12
                                                anchors.centerIn: parent
                                                source: Qt.resolvedUrl("../icons/check-ink.svg")
                                            }}
                                            MouseArea {{
                                                anchors.fill: parent
                                                onClicked: root.togglePlannerTask(String(modelData.id))
                                            }}
                                        }}

                                        Text {{
                                            Layout.fillWidth: true
                                            text: String(modelData.text || "")
                                            color: parent.parent.isDone ? root.mutedInk : root.inkColor
                                            font.family: root.uiFont
                                            font.pixelSize: 12
                                            font.weight: Font.Medium
                                            font.strikeout: parent.parent.isDone
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            elide: Text.ElideRight
                                            MouseArea {{
                                                anchors.fill: parent
                                                onClicked: root.togglePlannerTask(String(modelData.id))
                                            }}
                                        }}

                                        SlabBox {{
                                            width: 22
                                            height: 22
                                            radius: root.rMicro
                                            shadowOffset: 2
                                            fillColor: taskDelMouse.containsMouse ? root.coralAccent : root.surfaceColor
                                            borderColor: root.frameColor
                                            borderWidth: 1
                                            pressed: taskDelMouse.pressed
                                            hovered: taskDelMouse.containsMouse
                                            SlabIcon {{
                                                width: 12
                                                height: 12
                                                anchors.centerIn: parent
                                                source: Qt.resolvedUrl((!root.isDark || taskDelMouse.containsMouse || taskDelMouse.pressed) ? "../icons/close-ink.svg" : "../icons/close-ink-chalk.svg")
                                            }}
                                            MouseArea {{
                                                id: taskDelMouse
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                onClicked: root.deletePlannerTask(String(modelData.id))
                                            }}
                                        }}
                                    }}
                                }}

                                Text {{
                                    visible: tasksList.count === 0
                                    anchors.centerIn: parent
                                    text: "No tasks yet — add one above"
                                    color: root.mutedInk
                                    font.family: root.uiFont
                                    font.pixelSize: 11
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                            }}
                        }}
                    }}
                }}

                ColumnLayout {{
                    anchors.fill: parent
                    visible: root.activeTab === "timer"
                    spacing: 10

                    Item {{
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.minimumHeight: 106

                        Kirigami.ShadowedRectangle {{
                            x: 2
                            y: 2
                            width: parent.width - 2
                            height: parent.height - 2
                            radius: root.rCard
                            shadow.size: 0
                            color: root.shadowHardColor
                        }}

                        Kirigami.ShadowedRectangle {{
                            x: 0
                            y: 0
                            width: parent.width - 2
                            height: parent.height - 2
                            radius: root.rCard
                            shadow.size: 0
                            color: root.timerRunning ? (root.isDark ? "#2F2C27" : root.tintYellow) : root.surfaceColor
                            border.color: (root.timerRunning && root.isDark) ? "#FFE066" : root.frameColor
                            border.width: 2
                            Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}

                            ColumnLayout {{
                                anchors.centerIn: parent
                                spacing: 6

                                Kirigami.ShadowedRectangle {{
                                    Layout.alignment: Qt.AlignHCenter
                                    height: 22
                                    width: Math.max(112, Math.ceil(timerBadgeTxt.implicitWidth) + 22)
                                    radius: root.rMicro
                                    shadow.size: 0
                                    color: root.lilacAccent
                                    border.color: root.frameColor
                                    border.width: 1
                                    Text {{
                                        id: timerBadgeTxt
                                        anchors.centerIn: parent
                                        text: root.stopwatchMode ? (root.timerRunning ? "STOPWATCH RUNNING" : "STOPWATCH PAUSED") : (root.timerRunning ? "FOCUS COUNTDOWN" : "QUICK FOCUS TIMER")
                                        color: root.cInkOnAccent
                                        font.family: root.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                }}

                                Text {{
                                    Layout.alignment: Qt.AlignHCenter
                                    text: root.fmtTimer(root.timerSeconds)
                                    color: (root.timerRunning && !root.isDark) ? root.cInkOnAccent : root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 32
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                            }}
                        }}
                    }}

                    RowLayout {{
                        Layout.fillWidth: true
                        Layout.preferredHeight: 36
                        spacing: 6
                        Repeater {{
                            model: [
                                {{ label: "5m", sec: 300, sw: false }},
                                {{ label: "15m", sec: 900, sw: false }},
                                {{ label: "25m", sec: 1500, sw: false }},
                                {{ label: "45m", sec: 2700, sw: false }},
                                {{ label: "Stopwatch", sec: 0, sw: true }}
                            ]
                            SlabBox {{
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                radius: root.rCtrl
                                shadowOffset: 2
                                fillColor: (modelData.sw && root.stopwatchMode) ? (presetMouse.containsMouse ? root.lilacHoverTint : root.lilacAccent) : ((!modelData.sw && !root.stopwatchMode && root.timerInitialSeconds === modelData.sec && root.timerSeconds > 0) ? (presetMouse.containsMouse ? root.skyHoverTint : root.skyAccent) : (presetMouse.containsMouse ? root.selectionSoft : root.surfaceColor))
                                borderColor: root.frameColor
                                borderWidth: 1
                                pressed: presetMouse.pressed
                                hovered: presetMouse.containsMouse
                                Text {{
                                    anchors.centerIn: parent
                                    text: modelData.label
                                    color: ((modelData.sw && root.stopwatchMode) || (!modelData.sw && !root.stopwatchMode && root.timerInitialSeconds === modelData.sec && root.timerSeconds > 0)) ? root.cInkOnAccent : root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                                MouseArea {{
                                    id: presetMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: {{
                                        if (modelData.sw) root.startStopwatch()
                                        else root.startCountdown(modelData.sec)
                                    }}
                                }}
                            }}
                        }}
                    }}

                    RowLayout {{
                        Layout.fillWidth: true
                        Layout.preferredHeight: 46
                        spacing: 8

                        SlabBox {{
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            radius: root.rCtrl
                            shadowOffset: 2
                            fillColor: root.timerRunning ? (tStartMouse.containsMouse ? root.yellowHoverTint : root.signalYellow) : (tStartMouse.pressed ? root.mintWashTint : (tStartMouse.containsMouse ? root.mintHoverTint : root.mintAccent))
                            borderColor: root.frameColor
                            borderWidth: 2
                            pressed: tStartMouse.pressed
                            hovered: tStartMouse.containsMouse
                            Text {{
                                anchors.centerIn: parent
                                text: root.timerRunning ? "PAUSE" : "START"
                                color: root.cInkOnAccent
                                font.family: root.monoFont
                                font.pixelSize: 12
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}
                            MouseArea {{
                                id: tStartMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                onClicked: {{
                                    if (root.timerSeconds === 0 && !root.stopwatchMode) {{
                                        root.startCountdown(root.timerInitialSeconds)
                                    }} else {{
                                        root.toggleTimerRunning()
                                    }}
                                }}
                            }}
                        }}

                        SlabBox {{
                            Layout.preferredWidth: 112
                            Layout.fillHeight: true
                            radius: root.rCtrl
                            shadowOffset: 2
                            fillColor: tResetMouse.pressed ? root.dangerPressColor : (tResetMouse.containsMouse ? root.coralHoverTint : root.coralAccent)
                            borderColor: root.frameColor
                            borderWidth: 2
                            pressed: tResetMouse.pressed
                            hovered: tResetMouse.containsMouse
                            Text {{
                                anchors.centerIn: parent
                                text: "RESET"
                                color: root.cInkOnAccent
                                font.family: root.monoFont
                                font.pixelSize: 12
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}
                            MouseArea {{
                                id: tResetMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                onClicked: root.resetTimer()
                            }}
                        }}
                    }}
                }}
                }}
            }}
        }}
        }}
    }}
}}
"""


def build_slab_box_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    dk = tokens.get("dark", {})
    rad = tokens["radii"]
    return f"""import QtQuick
import org.kde.kirigami as Kirigami

Item {{
    property bool isDark: (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5
    id: boxRoot
    default property alias content: surfaceRect.data
    property real radius: {rad['radius_card']}
    property color fillColor: isDark ? "{dk['surface_card']}" : "{c['surface']}"
    property color borderColor: isDark ? "{dk['border_primary']}" : "{c['ink']}"
    property real borderWidth: 2
    property color shadowColor: isDark ? "{dk['shadow_hard']}" : "{c['ink']}"
    property int shadowOffset: 0
    property bool pressed: false
    property bool hovered: false
    property real topLeftRadius: -1
    property real topRightRadius: -1
    property real bottomLeftRadius: -1
    property real bottomRightRadius: -1

    property int hoverLift: 1
    property int hoverLiftX: boxRoot.hoverLift
    property int hoverLiftY: boxRoot.hoverLift
    readonly property int faceX: (boxRoot.pressed && boxRoot.shadowOffset > 0) ? boxRoot.shadowOffset : ((boxRoot.hovered && boxRoot.shadowOffset > 0) ? -boxRoot.hoverLiftX : 0)
    readonly property int faceY: (boxRoot.pressed && boxRoot.shadowOffset > 0) ? boxRoot.shadowOffset : ((boxRoot.hovered && boxRoot.shadowOffset > 0) ? -boxRoot.hoverLiftY : 0)
    readonly property int boxW: Math.max(0, Math.round(width - shadowOffset))
    readonly property int boxH: Math.max(0, Math.round(height - shadowOffset))

    Kirigami.ShadowedRectangle {{
        visible: boxRoot.shadowOffset > 0
        x: boxRoot.shadowOffset
        y: boxRoot.shadowOffset
        width: boxRoot.boxW
        height: boxRoot.boxH
        radius: boxRoot.radius
        color: boxRoot.shadowColor
        border.width: 0
        shadow.size: 0
        corners.topLeftRadius: boxRoot.topLeftRadius >= 0 ? boxRoot.topLeftRadius : boxRoot.radius
        corners.topRightRadius: boxRoot.topRightRadius >= 0 ? boxRoot.topRightRadius : boxRoot.radius
        corners.bottomLeftRadius: boxRoot.bottomLeftRadius >= 0 ? boxRoot.bottomLeftRadius : boxRoot.radius
        corners.bottomRightRadius: boxRoot.bottomRightRadius >= 0 ? boxRoot.bottomRightRadius : boxRoot.radius
    }}

    Kirigami.ShadowedRectangle {{
        id: surfaceRect
        x: boxRoot.faceX
        y: boxRoot.faceY
        width: boxRoot.boxW
        height: boxRoot.boxH
        radius: boxRoot.radius
        color: boxRoot.fillColor
        border.width: boxRoot.borderWidth
        border.color: boxRoot.borderColor
        shadow.size: 0
        corners.topLeftRadius: boxRoot.topLeftRadius >= 0 ? boxRoot.topLeftRadius : boxRoot.radius
        corners.topRightRadius: boxRoot.topRightRadius >= 0 ? boxRoot.topRightRadius : boxRoot.radius
        corners.bottomLeftRadius: boxRoot.bottomLeftRadius >= 0 ? boxRoot.bottomLeftRadius : boxRoot.radius
        corners.bottomRightRadius: boxRoot.bottomRightRadius >= 0 ? boxRoot.bottomRightRadius : boxRoot.radius

        Behavior on x {{
            NumberAnimation {{
                duration: boxRoot.pressed ? 55 : 130
                easing.type: boxRoot.pressed ? Easing.OutQuad : (boxRoot.hovered ? Easing.OutCubic : Easing.OutBack)
            }}
        }}
        Behavior on y {{
            NumberAnimation {{
                duration: boxRoot.pressed ? 55 : 130
                easing.type: boxRoot.pressed ? Easing.OutQuad : (boxRoot.hovered ? Easing.OutCubic : Easing.OutBack)
            }}
        }}
        Behavior on color {{
            ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
        }}
    }}
}}
"""


def build_all_island(tokens: dict[str, Any], root: Path) -> list[Path]:
    c = tokens["colors"]
    isl = tokens["island"]
    base = root / "dist" / "plasmoids" / isl["applet_id"]
    files = {
        base / "metadata.json": build_metadata_json(tokens),
        base / "contents" / "config" / "main.xml": build_main_xml(tokens),
        base / "contents" / "config" / "config.qml": build_config_qml(),
        base / "contents" / "ui" / "configGeneral.qml": build_config_general_qml(tokens),
        base / "contents" / "ui" / "SlabIcon.qml": build_slab_icon_qml(),
        base / "contents" / "ui" / "SlabBox.qml": build_slab_box_qml(tokens),
        base / "contents" / "ui" / "MprisBridge.qml": build_mpris_bridge_qml(),
        base / "contents" / "ui" / "NotificationBridge.qml": build_notification_bridge_qml(),
        base / "contents" / "ui" / "VolumeBridge.qml": build_volume_bridge_qml(),
        base / "contents" / "ui" / "BatteryBridge.qml": build_battery_bridge_qml(),
        base / "contents" / "ui" / "WeatherBridge.qml": build_weather_bridge_qml(),
        base / "contents" / "ui" / "main.qml": build_main_qml(tokens),
    }
    written: list[Path] = []
    for path, content in files.items():
        write_text(path, content)
        written.append(path)

    for helper_name in ("slab_weather.py", "slab_privacy.py", "slab_updates.py", "slab_planner.py", "slab_timer_state.py"):
        h_src = root / "scripts" / helper_name
        h_dst = base / "contents" / "scripts" / helper_name
        h_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(h_src, h_dst)
        h_dst.chmod(0o755)
        written.append(h_dst)

    icon_specs = {
        "music-ink.svg": ("MusicNote03Icon", c["ink"], 2.0),
        "timer-ink.svg": ("Timer02Icon", c["ink"], 2.0),
        "timer-yellow.svg": ("Timer02Icon", c["accent_secondary"], 2.0),
        "calendar-ink.svg": ("Calendar03Icon", c["ink"], 1.8),
        "bell-ink.svg": ("BellIcon", c["ink"], 2.0),
        "cal-prev-ink.svg": ("ArrowLeft01Icon", c["ink"], 2.0),
        "cal-next-ink.svg": ("ArrowRight01Icon", c["ink"], 2.0),
        "close-ink.svg": ("Cancel01Icon", c["ink"], 2.0),
        "play-ink.svg": ("PlayIcon", c["ink"], 2.0),
        "pause-ink.svg": ("PauseIcon", c["ink"], 2.0),
        "prev-cream.svg": ("PreviousIcon", c["canvas"], 2.0),
        "next-cream.svg": ("NextIcon", c["canvas"], 2.0),
        "prev-ink.svg": ("PreviousIcon", c["ink"], 2.0),
        "next-ink.svg": ("NextIcon", c["ink"], 2.0),
        "vol-ink.svg": ("VolumeHighIcon", c["ink"], 2.0),
        "vol-low.svg": ("VolumeLowIcon", c["ink"], 2.0),
        "vol-cream.svg": ("VolumeHighIcon", c["canvas"], 2.0),
        "mute-ink.svg": ("VolumeMute01Icon", c["ink"], 2.0),
        "mute-red.svg": ("VolumeMute01Icon", c["accent_brand_punch"], 2.0),
        "refresh-ink.svg": ("RefreshIcon", c["ink"], 2.0),
        "mic-cream.svg": ("Mic01Icon", c["canvas"], 2.0),
        "mic-ink.svg": ("Mic01Icon", c["ink"], 2.0),
        "cam-ink.svg": ("Camera01Icon", c["ink"], 2.0),
        "cam-cream.svg": ("Camera01Icon", c["canvas"], 2.0),
        "update-ink.svg": ("Download01Icon", c["ink"], 2.0),
        "update-cream.svg": ("Download01Icon", c["canvas"], 2.0),
        "check-cream.svg": ("Tick02Icon", c["canvas"], 1.8),
        "check-ink.svg": ("Tick02Icon", c["ink"], 1.8),
        "edit-ink.svg": ("Edit02Icon", c["ink"], 2.0),
        "plus-ink.svg": ("Add01Icon", c["ink"], 1.8),
        "trash-ink.svg": ("Delete02Icon", c["ink"], 2.0),
        "list-ink.svg": ("CheckmarkSquare02Icon", c["ink"], 2.0),
        "key-caps-ink.svg": ("LockIcon", c["ink"], 2.0),
        "key-caps-cream.svg": ("LockIcon", c["canvas"], 2.0),
        "key-num-ink.svg": ("KeyboardIcon", c["ink"], 2.0),
        "key-num-cream.svg": ("KeyboardIcon", c["canvas"], 2.0),
        "bat-chg-ink.svg": ("BatteryCharging01Icon", c["ink"], 2.0),
        "bat-chg-cream.svg": ("BatteryCharging01Icon", c["canvas"], 2.0),
        "bat-full-ink.svg": ("BatteryFullIcon", c["ink"], 2.0),
        "bat-full-cream.svg": ("BatteryFullIcon", c["canvas"], 2.0),
        "bat-low-cream.svg": ("BatteryLowIcon", c["canvas"], 2.0),
        "bat-low-ink.svg": ("BatteryLowIcon", c["ink"], 2.0),
        "wifi-ink.svg": ("Wifi01Icon", c["ink"], 2.0),
        "wifi-cream.svg": ("Wifi01Icon", c["canvas"], 2.0),
        "bt-cream.svg": ("BluetoothIcon", c["canvas"], 2.0),
        "bt-ink.svg": ("BluetoothIcon", c["ink"], 2.0),
    }
    icons_dir = base / "contents" / "icons"
    icons_dir.mkdir(parents=True, exist_ok=True)
    for fname, (hname, scol, sw) in icon_specs.items():
        ip = icons_dir / fname
        ip.write_bytes(render_hugeicon_svg(hname, size=24, stroke=scol, stroke_width=sw))
        written.append(ip)
    cal_svg = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="24" height="24" viewBox="0 0 24 24" shape-rendering="geometricPrecision">\n'
        f'  <rect x="3" y="5" width="18" height="16" rx="3" fill="none" stroke="{c["ink"]}" stroke-width="2.2" stroke-linejoin="round"/>\n'
        f'  <line x1="8" y1="2.5" x2="8" y2="7" stroke="{c["ink"]}" stroke-width="2.2" stroke-linecap="round"/>\n'
        f'  <line x1="16" y1="2.5" x2="16" y2="7" stroke="{c["ink"]}" stroke-width="2.2" stroke-linecap="round"/>\n'
        f'  <line x1="3" y1="10" x2="21" y2="10" stroke="{c["ink"]}" stroke-width="2.2"/>\n'
        f'  <line x1="7.5" y1="15" x2="11.5" y2="15" stroke="{c["ink"]}" stroke-width="2.2" stroke-linecap="round"/>\n'
        f'  <line x1="14.5" y1="15" x2="16.5" y2="15" stroke="{c["ink"]}" stroke-width="2.2" stroke-linecap="round"/>\n'
        "</svg>\n"
    ).encode("utf-8")
    cal_path = icons_dir / "calendar-ink.svg"
    cal_path.write_bytes(cal_svg)
    written.append(cal_path)
    timer_svg = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="24" height="24" viewBox="0 0 24 24" shape-rendering="geometricPrecision">\n'
        f'  <line x1="9.5" y1="2.5" x2="14.5" y2="2.5" stroke="{c["ink"]}" stroke-width="2.2" stroke-linecap="round"/>\n'
        f'  <circle cx="12" cy="13.5" r="8" fill="none" stroke="{c["ink"]}" stroke-width="2.2"/>\n'
        f'  <path d="M12 9.5V13.5L15 15.5" fill="none" stroke="{c["ink"]}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>\n'
        "</svg>\n"
    ).encode("utf-8")
    timer_path = icons_dir / "timer-ink.svg"
    timer_path.write_bytes(timer_svg)
    written.append(timer_path)

    for w_kind in ("clear-day", "clear-night", "partly-cloudy-day", "partly-cloudy-night", "overcast", "fog", "drizzle", "rain", "heavy-rain", "thunderstorm", "snow"):
        wp = icons_dir / f"weather-{w_kind}.svg"
        wp.write_bytes(_render_weather_icon(w_kind, c))
        written.append(wp)
    for stale_pill in sorted(icons_dir.glob("weather-pill-*.svg")):
        stale_pill.unlink()

    dkd = tokens.get("dark", {})
    chalk_col = dkd.get("ink_primary", "#F4EFE6")
    muted_col = dkd.get("ink_muted", "#B3AA9C")
    for src_icon in list(icons_dir.glob("*.svg")):
        if src_icon.stem.endswith("-chalk"):
            continue
        chalk_path = icons_dir / f"{src_icon.stem}-chalk.svg"
        chalk_text = src_icon.read_text(encoding="utf-8").replace(c["ink"], chalk_col).replace(c["ink_inactive"], muted_col)
        chalk_path.write_text(chalk_text, encoding="utf-8", newline="\n")
        written.append(chalk_path)
    for w_kind in ("clear-day", "clear-night", "partly-cloudy-day", "partly-cloudy-night", "overcast", "fog", "drizzle", "rain", "heavy-rain", "thunderstorm", "snow"):
        c_dark = dict(c)
        c_dark["ink"] = chalk_col
        dark_path = icons_dir / f"weather-{w_kind}-dark.svg"
        dark_path.write_bytes(_render_weather_icon(w_kind, c_dark))
        written.append(dark_path)
        for suffix, mono in (("-ink", "#1C1B19"), ("-chalk", "#F4EFE6")):
            c_mono = dict(c)
            for mono_key in ("ink", "accent_secondary", "accent_primary", "accent_tertiary_fill", "pastel_sky", "pastel_lilac", "accent_indigo", "surface", "canvas_alt"):
                if mono_key in c_mono:
                    c_mono[mono_key] = mono
            mono_path = icons_dir / f"weather-{w_kind}{suffix}.svg"
            mono_path.write_bytes(_render_weather_icon(w_kind, c_mono, outline=True))
            written.append(mono_path)
    return written


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    tokens_data = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    out = build_all_island(tokens_data, root_dir)
    print(f"Built {len(out)} Slab Strip plasmoid files.")
