#!/usr/bin/env python3
from __future__ import annotations

import json
import math
import shutil
from pathlib import Path
from typing import Any

from lxml import etree

import slab_brand
from hugeicons_loader import render_hugeicon_svg

__author__ = "Rohan Gadakh"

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


def _draw_sun(root: etree._Element, cx: int, cy: int, r: int, ink: str, sun_col: str, ray_gap: int = 3, ray_len: int = 7, sw_ray: float = 2.2, sw_sun: float = 2.0) -> None:
    for deg in range(0, 360, 45):
        rad = math.radians(deg)
        x1 = round(cx + (r + ray_gap) * math.cos(rad), 1)
        y1 = round(cy + (r + ray_gap) * math.sin(rad), 1)
        x2 = round(cx + (r + ray_len) * math.cos(rad), 1)
        y2 = round(cy + (r + ray_len) * math.sin(rad), 1)
        _w_el(root, "line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=ink, stroke_width=sw_ray, stroke_linecap="round")
    _w_el(root, "circle", cx=cx, cy=cy, r=r, fill=sun_col, stroke=ink, stroke_width=sw_sun)


def _draw_moon(root: etree._Element, cx: int, cy: int, ink: str, moon_col: str, star_col: str, sw_moon: float = 1.6, sw_star: float = 1.1) -> None:
    d = f"M {cx + 5} {cy - 10} A 11 11 0 1 0 {cx + 10} {cy + 5} A 8 8 0 1 1 {cx + 5} {cy - 10} Z"
    _w_el(root, "path", d=d, fill=moon_col, stroke=ink, stroke_width=sw_moon, stroke_linejoin="round")
    _w_el(root, "path", d=f"M {cx + 9} {cy - 9} L {cx + 10.5} {cy - 6} L {cx + 13.5} {cy - 4.5} L {cx + 10.5} {cy - 3} L {cx + 9} {cy} L {cx + 7.5} {cy - 3} L {cx + 4.5} {cy - 4.5} L {cx + 7.5} {cy - 6} Z", fill=star_col, stroke=ink, stroke_width=sw_star, stroke_linejoin="round")


def _draw_cloud(root: etree._Element, tx: int, ty: int, scale: float, ink: str, fill: str, sw: float = 1.9) -> None:
    g = _w_el(root, "g", transform=f"translate({tx},{ty}) scale({scale})")
    d = "M 10 26 L 34 26 A 7 7 0 0 0 35 12 A 10 10 0 0 0 16 9 A 7.5 7.5 0 0 0 10 26 Z"
    _w_el(g, "path", d=d, fill=fill, stroke=ink, stroke_width=sw, stroke_linejoin="round", stroke_linecap="round")


def _render_weather_icon(kind: str, c: dict[str, str]) -> bytes:
    ink = c["ink"]
    yellow = c["accent_secondary"]
    cyan = c["accent_tertiary_fill"]
    orange = c["accent_primary"]
    indigo = c["accent_indigo"]
    white = c["surface"]
    cloud_back = c["canvas_alt"]

    root = _new_weather_svg()
    if kind == "clear-day":
        _draw_sun(root, 24, 24, 11, ink, yellow, ray_gap=3, ray_len=9, sw_ray=2.4, sw_sun=2.2)
    elif kind == "clear-night":
        g = _w_el(root, "g", transform="translate(-14.37,-15.6) scale(1.65)")
        _draw_moon(g, 22, 24, ink, indigo, yellow, sw_moon=1.5, sw_star=1.0)
    elif kind == "partly-cloudy-day":
        g = _w_el(root, "g", transform="translate(-2.3,2.7) scale(1.04)")
        _draw_sun(g, 18, 17, 7, ink, yellow, ray_gap=3, ray_len=6, sw_ray=2.0, sw_sun=1.9)
        _draw_cloud(g, 8, 13, 0.92, ink, white, sw=2.1)
    elif kind == "partly-cloudy-night":
        g = _w_el(root, "g", transform="translate(-2.8,1.7) scale(1.04)")
        _draw_moon(g, 17, 17, ink, indigo, yellow, sw_moon=1.8, sw_star=1.2)
        _draw_cloud(g, 8, 13, 0.92, ink, white, sw=2.1)
    elif kind == "overcast":
        g = _w_el(root, "g", transform="translate(-3.3,-1.0) scale(1.12)")
        _draw_cloud(g, 8, 4, 0.8, ink, cloud_back, sw=1.9)
        _draw_cloud(g, 3, 12, 0.95, ink, white, sw=2.0)
    elif kind == "fog":
        g = _w_el(root, "g", transform="translate(-3.6,-4.75) scale(1.15)")
        _draw_cloud(g, 4, 4, 0.9, ink, white, sw=2.0)
        for fy in (32, 37, 42):
            _w_el(g, "line", x1="10", y1=fy, x2="38", y2=fy, stroke=ink, stroke_width="2.0", stroke_linecap="round")
    elif kind in ("drizzle", "rain", "heavy-rain"):
        g = _w_el(root, "g", transform="translate(-2.8,-4.1) scale(1.1)")
        _draw_cloud(g, 4, 3, 0.94, ink, white if kind != "heavy-rain" else cloud_back, sw=2.0)
        xs = (15, 24, 33) if kind != "drizzle" else (18, 29)
        for rx in xs:
            _w_el(g, "line", x1=rx, y1="31", x2=rx - 3, y2="39", stroke=cyan, stroke_width="3.2", stroke_linecap="round")
            _w_el(g, "line", x1=rx, y1="31", x2=rx - 3, y2="39", stroke=ink, stroke_width="1.4", stroke_linecap="round")
    elif kind == "thunderstorm":
        g = _w_el(root, "g", transform="translate(-2.8,-4.1) scale(1.1)")
        _draw_cloud(g, 4, 3, 0.94, ink, cloud_back, sw=2.0)
        _w_el(g, "path", d="M 24 27 L 18 36 L 23 36 L 20 44 L 30 33 L 25 33 Z", fill=yellow, stroke=ink, stroke_width="1.6", stroke_linejoin="round")
        _w_el(g, "line", x1="14", y1="31", x2="11", y2="38", stroke=cyan, stroke_width="2.4", stroke_linecap="round")
        _w_el(g, "line", x1="35", y1="31", x2="32", y2="38", stroke=orange, stroke_width="2.4", stroke_linecap="round")
    elif kind == "snow":
        g = _w_el(root, "g", transform="translate(-2.8,-4.1) scale(1.1)")
        _draw_cloud(g, 4, 3, 0.94, ink, white, sw=2.0)
        for sx, sy in ((15, 34), (24, 38), (33, 34)):
            _w_el(g, "circle", cx=sx, cy=sy, r="2.7", fill=cyan, stroke=ink, stroke_width="1.3")
    else:
        _draw_sun(root, 24, 24, 11, ink, yellow, ray_gap=3, ray_len=9, sw_ray=2.4, sw_sun=2.2)

    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def build_metadata_json(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    hb = tokens["hub"]
    payload = {
        "KPackageStructure": "Plasma/Applet",
        "KPlugin": {
            "Authors": [{"Email": m["author_email"], "Name": m["author_name"]}],
            "Category": "System Information",
            "Description": "Quick overview/launcher overlay (Meta+Shift+D) and desktop widgets manager for KDE Plasma 6",
            "Icon": "view-grid",
            "Id": hb["applet_id"],
            "License": m["license_code"],
            "Name": hb["name"],
            "Version": m["version"],
            "Website": m["repo_url"],
        },
        "X-Plasma-API-Minimum-Version": "6.0",
    }
    return json.dumps(payload, indent=2) + "\n"


def build_main_xml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<kcfg xmlns="http://www.kde.org/standards/kcfg/1.0"
      xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      xsi:schemaLocation="http://www.kde.org/standards/kcfg/1.0 http://www.kde.org/standards/kcfg/1.0/kcfg.xsd">
  <kcfgfile name=""/>
  <group name="General">
    <entry name="accentColor" type="String">
      <default>{c['accent_secondary']}</default>
    </entry>
    <entry name="showTopBarButton" type="Bool">
      <default>true</default>
    </entry>
    <entry name="lastTab" type="Int">
      <default>0</default>
    </entry>
  </group>
</kcfg>
"""


def build_config_qml() -> str:
    return """import QtQuick
import org.kde.plasma.configuration

ConfigModel {
    ConfigCategory {
        name: "Slab Hub"
        icon: "view-grid"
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
    property alias cfg_showTopBarButton: showBtnCheck.checked

    Kirigami.FormLayout {{
        QQC2.ComboBox {{
            id: accentCombo
            Kirigami.FormData.label: "Hub accent:"
            textRole: "text"
            valueRole: "value"
            model: [
                {{ text: "Hero Yellow ({c['accent_primary']})", value: "{c['accent_primary']}" }},
                {{ text: "Pastel Mint ({c['pastel_mint']})", value: "{c['pastel_mint']}" }},
                {{ text: "Pastel Sky ({c['pastel_sky']})", value: "{c['pastel_sky']}" }}
            ]
        }}
        QQC2.CheckBox {{
            id: showBtnCheck
            Kirigami.FormData.label: "Top bar:"
            text: "Show Slab Hub button next to Desktop Pager"
        }}
    }}
}}
"""


def build_widgets_manifest(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    widgets = [
        {
            "id": "clock-slab",
            "title": "Flip Clock",
            "description": "Flip-style clock with a date card.",
            "sizeTag": "WIDE",
            "sizeLabel": "400\u00d7126",
            "icon": "../icons/w-clock.svg",
            "tint": c["tint_yellow"],
            "status": "Desktop widget",
            "pluginId": "org.kde.slab.widget.clock",
        },
        {
            "id": "quick-notes",
            "title": "Desk Notepad",
            "description": "Quick to-do list and notes on your desktop.",
            "sizeTag": "TALL",
            "sizeLabel": "256\u00d7346",
            "icon": "../icons/w-notes.svg",
            "tint": c["pastel_mint"],
            "status": "Desktop widget",
            "pluginId": "org.kde.slab.widget.notes",
        },
        {
            "id": "vinyl-media",
            "title": "Vinyl Player",
            "description": "Spinning record player for your music.",
            "sizeTag": "HERO",
            "sizeLabel": "492\u00d7208",
            "icon": "../icons/w-media.svg",
            "tint": c["pastel_lilac"],
            "status": "Desktop widget",
            "pluginId": "org.kde.slab.widget.media",
        },
        {
            "id": "focus-timer",
            "title": "Stopwatch & Timer",
            "description": "Simple stopwatch and focus timer.",
            "sizeTag": "COMPACT",
            "sizeLabel": "262\u00d7238",
            "icon": "../icons/w-timer.svg",
            "tint": c["pastel_apricot"],
            "status": "Desktop widget",
            "pluginId": "org.kde.slab.widget.timer",
        },
    ]
    return json.dumps({"version": tokens["meta"]["version"], "widgets": widgets}, indent=2) + "\n"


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


def build_slab_box_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    dk = tokens.get("dark", {})
    rad = tokens["radii"]
    return f"""import QtQuick
import org.kde.kirigami as Kirigami

Item {{
    property bool isDark: (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5
    id: boxRoot
    property real radius: {rad['radius_card']}
    property real topLeftRadius: -1
    property real topRightRadius: -1
    property real bottomLeftRadius: -1
    property real bottomRightRadius: -1
    property int shadowOffset: 2
    property real borderWidth: 2
    property color fillColor: isDark ? "{dk['surface_card']}" : "{c['surface']}"
    property color borderColor: isDark ? "{dk['border_primary']}" : "{c['ink']}"
    property color shadowColor: isDark ? "{dk['shadow_hard']}" : "{c['ink']}"
    property bool pressed: false
    property bool hovered: false
    property alias surfaceItem: surfaceRect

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
    property string album: hasPlayer ? (model.currentPlayer.album || "") : ""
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
        onCurrentIndexChanged: Qt.callLater(bridge.selectBestPlayer)
    }

    Repeater {
        id: playerScan
        model: model
        delegate: Item {
            visible: false
            readonly property bool isPlaying: model.playbackStatus === Mpris.PlaybackStatus.Playing
            readonly property bool hasTrack: String(model.track || "").length > 0
            onIsPlayingChanged: Qt.callLater(bridge.selectBestPlayer)
            onHasTrackChanged: Qt.callLater(bridge.selectBestPlayer)
            Component.onCompleted: Qt.callLater(bridge.selectBestPlayer)
        }
        onCountChanged: Qt.callLater(bridge.selectBestPlayer)
    }

    Timer {
        id: posPoll
        interval: 250
        running: bridge.playing
        repeat: true
        onTriggered: {
            if (model.currentPlayer && model.currentPlayer.updatePosition) {
                model.currentPlayer.updatePosition()
            }
        }
    }

    function playPause() {
        if (model.currentPlayer && canPlayPause) {
            model.currentPlayer.PlayPause()
        }
    }

    function next() {
        if (model.currentPlayer && canGoNext) {
            model.currentPlayer.Next()
        }
    }

    function previous() {
        if (model.currentPlayer && canGoPrevious) {
            model.currentPlayer.Previous()
        }
    }

    function seekRatio(ratio) {
        if (!model.currentPlayer || !canSeek || lengthMicros <= 0) return
        var clamped = Math.max(0, Math.min(1, ratio))
        var targetUs = Math.round(clamped * lengthMicros)
        if (typeof model.currentPlayer.setPosition === "function") {
            model.currentPlayer.setPosition(targetUs)
        } else if (model.currentPlayer.position !== undefined) {
            model.currentPlayer.position = targetUs
        } else if (typeof model.currentPlayer.Seek === "function") {
            model.currentPlayer.Seek(targetUs - positionMicros)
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
    property bool available: sink !== null && sink !== undefined
    property int volumePercent: available ? Math.min(100, Math.max(0, Math.round((sink.volume / 65536.0) * 100))) : 55
    property bool muted: available ? Boolean(sink.muted) : false

    function setVolumePercent(pct) {
        if (!available) return
        var clamped = Math.max(0, Math.min(100, Math.round(pct)))
        if (sink.volumeWritable === undefined || sink.volumeWritable) {
            sink.volume = Math.round((clamped / 100.0) * 65536.0)
            if (clamped > 0 && sink.muted) sink.muted = false
        }
    }

    function toggleMute() {
        if (PlasmaVolume.GlobalService && PlasmaVolume.GlobalService.globalMuteSinks) {
            PlasmaVolume.GlobalService.globalMuteSinks()
        } else if (available) {
            sink.muted = !sink.muted
        }
    }
}
"""


def build_display_bridge_qml() -> str:
    return """import QtQuick
import org.kde.plasma.private.brightnesscontrolplugin as BrightnessPlugin

Item {
    id: dbridge
    visible: false
    property bool brightnessAvailable: brightCtrl.isBrightnessAvailable
    property var primaryDisplay: dispInst.count > 0 ? dispInst.objectAt(0) : null
    property int brightnessLevel: (primaryDisplay && primaryDisplay.maxBrightness > 0) ? Math.round((primaryDisplay.brightness / primaryDisplay.maxBrightness) * 100) : 80

    BrightnessPlugin.ScreenBrightnessControl {
        id: brightCtrl
    }

    Instantiator {
        id: dispInst
        model: brightCtrl.displays
        delegate: QtObject {
            required property string displayName
            required property int brightness
            required property int maxBrightness
        }
    }

    function setBrightnessPercent(pct) {
        var clamped = Math.max(5, Math.min(100, Math.round(pct)))
        if (primaryDisplay && primaryDisplay.maxBrightness > 0) {
            brightCtrl.setBrightness(primaryDisplay.displayName, Math.round((clamped / 100.0) * primaryDisplay.maxBrightness))
        }
    }
}
"""


def build_dnd_bridge_qml() -> str:
    return """import QtQuick
import org.kde.notificationmanager as NotifManager

Item {
    id: dndbridge
    visible: false
    property bool untilInhibited: false
    property bool dndActive: Boolean(NotifManager.Server.inhibited || untilInhibited)

    NotifManager.Settings {
        id: notifSettings
        live: true
    }

    function reevaluateUntil() {
        var until = notifSettings.notificationsInhibitedUntil
        untilInhibited = Boolean(until && until.getTime && until.getTime() > Date.now())
    }

    Component.onCompleted: reevaluateUntil()

    Connections {
        target: notifSettings
        function onNotificationsInhibitedUntilChanged() { dndbridge.reevaluateUntil() }
    }

    Timer {
        interval: 60000
        running: dndbridge.untilInhibited
        repeat: true
        onTriggered: dndbridge.reevaluateUntil()
    }

    function toggleDnd() {
        if (dndActive) {
            notifSettings.notificationsInhibitedUntil = new Date(0)
        } else {
            notifSettings.notificationsInhibitedUntil = new Date(Date.now() + 3153600000000)
        }
        notifSettings.save()
        reevaluateUntil()
    }
}
"""


def build_hub_overlay_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    dk = tokens.get("dark", {})
    t = tokens["typography"]
    rad = tokens["radii"]
    hb = tokens["hub"]
    return f"""import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import QtQuick.Window
import QtQuick.Effects
import org.kde.layershell as LayerShell
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.plasma.plasmoid

Item {{
    id: overlayRoot
    visible: false
    property var hubRoot: null

    readonly property int hubW: {hb['width']}
    readonly property int hubH: {hb['height']}
    property bool startOpen: false

    function openOverlay() {{
        overlayWin.openOverlay()
    }}

    function closeOverlay() {{
        overlayWin.closeOverlay()
    }}

    function scaleFor(w, h) {{
        if (!isFinite(w) || !isFinite(h) || w < 320 || h < 240) {{
            return 1.0
        }}
        return Math.max(0.5, Math.min(1.0, (w - 24) / hubW, (h - 48) / hubH))
    }}

    function offsetXFor(w, s) {{
        if (!isFinite(w) || !isFinite(s) || s <= 0) {{
            return 8
        }}
        return Math.max(8, Math.round((w - hubW * s) / 2))
    }}

    function offsetYFor(h, s) {{
        if (!isFinite(h) || !isFinite(s) || s <= 0) {{
            return 8
        }}
        return Math.max(8, Math.round((h - hubH * s) / 2))
    }}

    component SlabToggle: Item {{
        id: togRoot
        property bool checked: false
        property bool isDark: false
        property string accentColor: "#63E6BE"
        property string frameColor: "#1C1B19"
        property string surfaceColor: "#FFFFFF"
        property string offBg: "#F2ECE1"
        signal toggled()

        implicitWidth: 38
        implicitHeight: 20
        width: 38
        height: 20

        Kirigami.ShadowedRectangle {{
            anchors.fill: parent
            radius: 10
            shadow.size: 0
            color: togRoot.checked ? togRoot.accentColor : togRoot.offBg
            border.width: 2
            border.color: togRoot.checked ? "#1C1B19" : togRoot.frameColor
            Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}

            Kirigami.ShadowedRectangle {{
                x: togRoot.checked ? 20 : 2
                y: 2
                width: 16
                height: 16
                radius: 8
                shadow.size: 0
                color: togRoot.checked ? "#1C1B19" : (togRoot.isDark ? "#F4EFE6" : "#FFFFFF")
                border.width: togRoot.checked ? 0 : 2
                border.color: togRoot.frameColor
                Behavior on x {{ NumberAnimation {{ duration: 120; easing.type: Easing.OutCubic }} }}
            }}
        }}

        MouseArea {{
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: togRoot.toggled()
        }}
    }}

    component DeckBtn: Item {{
        id: dbRoot
        property real radius: 8
        property real topLeftRadius: -1
        property real topRightRadius: -1
        property real bottomLeftRadius: -1
        property real bottomRightRadius: -1
        property real shadowOffset: 2
        property real borderWidth: 2
        property color fillColor: "#FFFFFF"
        property color borderColor: "#262421"
        property color shadowColor: "#262421"
        property bool pressed: false
        property bool hovered: false
        property int hoverLift: 1
        property real liftXHover: -1.0
        property real liftYHover: -1.0
        property real liftXPress: 1.0
        property real liftYPress: 1.0
        default property alias content: dbFace.data

        readonly property real useLift: (dbRoot.hoverLift > 0 && dbRoot.shadowOffset > 0) ? 1.0 : 0.0
        readonly property real faceLiftX: dbRoot.pressed ? (dbRoot.liftXPress * useLift) : (dbRoot.hovered ? (dbRoot.liftXHover * useLift) : 0)
        readonly property real faceLiftY: dbRoot.pressed ? (dbRoot.liftYPress * useLift) : (dbRoot.hovered ? (dbRoot.liftYHover * useLift) : 0)
        readonly property int shadX: dbRoot.shadowOffset <= 0 ? 0 : (dbRoot.pressed ? 1 : ((dbRoot.hovered && dbRoot.hoverLift > 0) ? Math.max(Math.round(dbRoot.shadowOffset) + 1, 3) : Math.round(dbRoot.shadowOffset)))
        readonly property int shadY: dbRoot.shadowOffset <= 0 ? 0 : (dbRoot.pressed ? 1 : ((dbRoot.hovered && dbRoot.hoverLift > 0) ? Math.max(Math.round(dbRoot.shadowOffset) + 1, 3) : Math.round(dbRoot.shadowOffset)))
        readonly property int faceW: Math.max(0, Math.round(width - Math.max(0, dbRoot.shadowOffset)))
        readonly property int faceH: Math.max(0, Math.round(height - Math.max(0, dbRoot.shadowOffset)))
        clip: false

        Kirigami.ShadowedRectangle {{
            visible: dbRoot.shadowOffset > 0
            x: dbRoot.shadX
            y: dbRoot.shadY
            width: dbRoot.faceW
            height: dbRoot.faceH
            radius: dbRoot.radius
            color: dbRoot.shadowColor
            border.width: 0
            shadow.size: 0
            corners.topLeftRadius: dbRoot.topLeftRadius >= 0 ? dbRoot.topLeftRadius : dbRoot.radius
            corners.topRightRadius: dbRoot.topRightRadius >= 0 ? dbRoot.topRightRadius : dbRoot.radius
            corners.bottomLeftRadius: dbRoot.bottomLeftRadius >= 0 ? dbRoot.bottomLeftRadius : dbRoot.radius
            corners.bottomRightRadius: dbRoot.bottomRightRadius >= 0 ? dbRoot.bottomRightRadius : dbRoot.radius
            Behavior on x {{
                NumberAnimation {{
                    duration: dbRoot.pressed ? 55 : 130
                    easing.type: dbRoot.pressed ? Easing.OutQuad : Easing.OutCubic
                }}
            }}
            Behavior on y {{
                NumberAnimation {{
                    duration: dbRoot.pressed ? 55 : 130
                    easing.type: dbRoot.pressed ? Easing.OutQuad : Easing.OutCubic
                }}
            }}
        }}

        Kirigami.ShadowedRectangle {{
            id: dbFace
            x: 0
            y: 0
            width: dbRoot.faceW
            height: dbRoot.faceH
            radius: dbRoot.radius
            color: dbRoot.fillColor
            border.width: dbRoot.borderWidth
            border.color: dbRoot.borderColor
            shadow.size: 0
            clip: false
            corners.topLeftRadius: dbRoot.topLeftRadius >= 0 ? dbRoot.topLeftRadius : dbRoot.radius
            corners.topRightRadius: dbRoot.topRightRadius >= 0 ? dbRoot.topRightRadius : dbRoot.radius
            corners.bottomLeftRadius: dbRoot.bottomLeftRadius >= 0 ? dbRoot.bottomLeftRadius : dbRoot.radius
            corners.bottomRightRadius: dbRoot.bottomRightRadius >= 0 ? dbRoot.bottomRightRadius : dbRoot.radius
            transform: Translate {{
                x: dbRoot.faceLiftX
                y: dbRoot.faceLiftY
                Behavior on x {{
                    NumberAnimation {{
                        duration: dbRoot.pressed ? 55 : 130
                        easing.type: dbRoot.pressed ? Easing.OutQuad : Easing.OutCubic
                    }}
                }}
                Behavior on y {{
                    NumberAnimation {{
                        duration: dbRoot.pressed ? 55 : 130
                        easing.type: dbRoot.pressed ? Easing.OutQuad : Easing.OutCubic
                    }}
                }}
            }}
            Behavior on color {{
                ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
            }}
        }}
    }}

    component HubFlipTile: Item {{
        id: hfRoot
        property string targetDigit: "00"
        property string shownDigit: ""
        property string prevDigit: ""
        property bool ready: false
        property real flipProgress: 1.0
        property color tileBg: "#FFF3BF"
        property color tileBorder: "#1C1B19"
        property color tileInk: "#1C1B19"
        property color tileShadow: "#262421"
        property string tileFont: "JetBrains Mono"
        property int tilePixelSize: 42
        property real tileRadius: 14
        readonly property real halfH: Math.round(faceH / 2)
        readonly property real faceW: Math.max(0, width - 2)
        readonly property real faceH: Math.max(0, height - 2)

        Component.onCompleted: {{
            shownDigit = targetDigit
            prevDigit = targetDigit
            ready = true
            flipProgress = 1.0
        }}

        onTargetDigitChanged: {{
            if (!ready || targetDigit === shownDigit) return
            prevDigit = shownDigit
            shownDigit = targetDigit
            hfFlipAnim.restart()
        }}

        NumberAnimation {{
            id: hfFlipAnim
            target: hfRoot
            property: "flipProgress"
            from: 0.0
            to: 1.0
            duration: 300
            easing.type: Easing.InOutCubic
        }}

        Rectangle {{
            x: 2
            y: 2
            width: hfRoot.faceW
            height: hfRoot.faceH
            radius: hfRoot.tileRadius
            color: hfRoot.tileShadow
        }}

        Rectangle {{
            x: 0
            y: 0
            width: hfRoot.faceW
            height: hfRoot.faceH
            radius: hfRoot.tileRadius
            color: hfRoot.tileBg
            border.width: 2
            border.color: hfRoot.tileBorder
            clip: true

            Item {{
                x: 0
                y: 0
                width: hfRoot.faceW
                height: hfRoot.halfH
                clip: true
                Rectangle {{
                    width: hfRoot.faceW
                    height: hfRoot.faceH
                    radius: hfRoot.tileRadius
                    color: hfRoot.tileBg
                    Rectangle {{
                        x: 2
                        y: 2
                        width: Math.max(0, parent.width - 4)
                        height: Math.max(0, hfRoot.halfH - 3)
                        topLeftRadius: Math.max(0, hfRoot.tileRadius - 2)
                        topRightRadius: Math.max(0, hfRoot.tileRadius - 2)
                        bottomLeftRadius: 0
                        bottomRightRadius: 0
                        color: Qt.rgba(1, 1, 1, 0.34)
                    }}
                    Text {{
                        anchors.centerIn: parent
                        text: hfRoot.shownDigit
                        color: hfRoot.tileInk
                        font.family: hfRoot.tileFont
                        font.pixelSize: 42
                        font.weight: Font.Bold
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }}
                }}
            }}

            Item {{
                x: 0
                y: hfRoot.halfH
                width: hfRoot.faceW
                height: Math.max(0, hfRoot.faceH - hfRoot.halfH)
                clip: true
                Rectangle {{
                    y: -hfRoot.halfH
                    width: hfRoot.faceW
                    height: hfRoot.faceH
                    radius: hfRoot.tileRadius
                    color: hfRoot.tileBg
                    Text {{
                        anchors.centerIn: parent
                        text: hfRoot.flipProgress < 1.0 ? hfRoot.prevDigit : hfRoot.shownDigit
                        color: hfRoot.tileInk
                        font.family: hfRoot.tileFont
                        font.pixelSize: 42
                        font.weight: Font.Bold
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }}
                }}
            }}

            Item {{
                visible: hfRoot.flipProgress < 0.5
                x: 0
                y: 0
                width: hfRoot.faceW
                height: hfRoot.halfH
                clip: true
                transform: Scale {{
                    origin.x: hfRoot.faceW / 2
                    origin.y: hfRoot.halfH
                    yScale: Math.max(0.01, 1.0 - hfRoot.flipProgress * 2.0)
                }}
                Rectangle {{
                    width: hfRoot.faceW
                    height: hfRoot.faceH
                    radius: hfRoot.tileRadius
                    color: hfRoot.tileBg
                    Rectangle {{
                        x: 2
                        y: 2
                        width: Math.max(0, parent.width - 4)
                        height: Math.max(0, hfRoot.halfH - 3)
                        topLeftRadius: Math.max(0, hfRoot.tileRadius - 2)
                        topRightRadius: Math.max(0, hfRoot.tileRadius - 2)
                        bottomLeftRadius: 0
                        bottomRightRadius: 0
                        color: Qt.rgba(1, 1, 1, 0.34)
                    }}
                    Text {{
                        anchors.centerIn: parent
                        text: hfRoot.prevDigit
                        color: hfRoot.tileInk
                        font.family: hfRoot.tileFont
                        font.pixelSize: 42
                        font.weight: Font.Bold
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }}
                    Rectangle {{
                        width: hfRoot.faceW
                        height: hfRoot.halfH
                        color: "#1C1B19"
                        opacity: Math.min(0.42, hfRoot.flipProgress * 0.84)
                    }}
                }}
            }}

            Item {{
                visible: hfRoot.flipProgress >= 0.5 && hfRoot.flipProgress < 1.0
                x: 0
                y: hfRoot.halfH
                width: hfRoot.faceW
                height: Math.max(0, hfRoot.faceH - hfRoot.halfH)
                clip: true
                transform: Scale {{
                    origin.x: hfRoot.faceW / 2
                    origin.y: 0
                    yScale: Math.max(0.01, (hfRoot.flipProgress - 0.5) * 2.0)
                }}
                Rectangle {{
                    y: -hfRoot.halfH
                    width: hfRoot.faceW
                    height: hfRoot.faceH
                    radius: hfRoot.tileRadius
                    color: hfRoot.tileBg
                    Text {{
                        anchors.centerIn: parent
                        text: hfRoot.shownDigit
                        color: hfRoot.tileInk
                        font.family: hfRoot.tileFont
                        font.pixelSize: 42
                        font.weight: Font.Bold
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }}
                    Rectangle {{
                        y: hfRoot.halfH
                        width: hfRoot.faceW
                        height: Math.max(0, hfRoot.faceH - hfRoot.halfH)
                        color: "#1C1B19"
                        opacity: Math.min(0.42, (1.0 - hfRoot.flipProgress) * 0.84)
                    }}
                }}
            }}

            Rectangle {{
                y: hfRoot.halfH - 1
                width: hfRoot.faceW
                height: 2
                color: Qt.rgba(0.11, 0.106, 0.098, 0.24)
                z: 20
            }}
            Rectangle {{
                x: 2
                y: hfRoot.halfH - 1
                width: 4
                height: 4
                radius: 2
                color: hfRoot.tileBorder
                z: 25
            }}
            Rectangle {{
                x: Math.max(0, hfRoot.faceW - 6)
                y: hfRoot.halfH - 1
                width: 4
                height: 4
                radius: 2
                color: hfRoot.tileBorder
                z: 25
            }}
            Rectangle {{
                anchors.fill: parent
                radius: hfRoot.tileRadius
                color: "transparent"
                border.width: 2
                border.color: hfRoot.tileBorder
                z: 50
            }}
        }}
    }}

    component BentoCard: Item {{
        id: bcRoot
        property real cardRadius: 13
        property real cardShadow: 3
        property real borderWidth: 2
        property color fillColor: "#FFFFFF"
        property color borderColor: "#262421"
        property color shadowColor: "#262421"
        property bool coloredRibbon: false
        property int ribbonHeight: coloredRibbon ? 30 : 28
        property color ribbonColor: "#F2ECE0"
        property color hairlineColor: "#DDD5C6"
        property alias ribbonContent: bcRibbonRow.data
        property alias bodyContent: bcBody.data
        clip: false

        readonly property int bwInt: Math.max(0, Math.round(bcRoot.borderWidth))
        readonly property int faceW: Math.max(0, Math.round(width - cardShadow))
        readonly property int faceH: Math.max(0, Math.round(height - cardShadow))
        readonly property real innerR: Math.max(0, bcRoot.cardRadius - bcRoot.borderWidth)

        Kirigami.ShadowedRectangle {{
            x: Math.round(bcRoot.cardShadow)
            y: Math.round(bcRoot.cardShadow)
            width: bcRoot.faceW
            height: bcRoot.faceH
            radius: bcRoot.cardRadius
            shadow.size: 0
            border.width: 0
            color: bcRoot.shadowColor
        }}

        Kirigami.ShadowedRectangle {{
            x: 0
            y: 0
            width: bcRoot.faceW
            height: bcRoot.faceH
            radius: bcRoot.cardRadius
            shadow.size: 0
            border.width: 0
            color: bcRoot.borderColor
            clip: false

            Kirigami.ShadowedRectangle {{
                x: bcRoot.bwInt
                y: bcRoot.bwInt
                width: Math.max(0, parent.width - bcRoot.bwInt * 2)
                height: Math.max(0, parent.height - bcRoot.bwInt * 2)
                radius: bcRoot.innerR
                shadow.size: 0
                border.width: 0
                color: bcRoot.fillColor
                clip: false

                Kirigami.ShadowedRectangle {{
                    x: 0
                    y: 0
                    width: parent.width
                    height: bcRoot.ribbonHeight
                    radius: 0
                    corners.topLeftRadius: bcRoot.innerR
                    corners.topRightRadius: bcRoot.innerR
                    corners.bottomLeftRadius: 0
                    corners.bottomRightRadius: 0
                    shadow.size: 0
                    border.width: 0
                    color: bcRoot.ribbonColor
                    clip: false

                    Rectangle {{
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.bottom: parent.bottom
                        height: bcRoot.coloredRibbon ? 2 : 1
                        color: bcRoot.coloredRibbon ? "#1C1B19" : bcRoot.hairlineColor
                    }}

                    Item {{
                        id: bcRibbonRow
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.top: parent.top
                        anchors.bottom: parent.bottom
                        anchors.leftMargin: 10
                        anchors.rightMargin: 9
                        anchors.bottomMargin: bcRoot.coloredRibbon ? 2 : 1
                        clip: false
                    }}
                }}

                Item {{
                    id: bcBody
                    x: 0
                    y: bcRoot.ribbonHeight
                    width: parent.width
                    height: Math.max(0, parent.height - bcRoot.ribbonHeight)
                    clip: false
                }}
            }}
        }}
    }}

        Window {{
        id: overlayWin
        property var hubRoot: overlayRoot.hubRoot
        property bool isOpen: false
        property real openProgress: 0.0
        visible: openProgress > 0.001 || isOpen
        screen: {{
            var appletWindow = overlayRoot.hubRoot ? overlayRoot.hubRoot.Window.window : null
            if (appletWindow && appletWindow.screen) return appletWindow.screen
            var screens = Qt.application.screens
            return (screens && screens.length > 0) ? screens[0] : null
        }}
        width: availW
        height: availH
        color: "transparent"
        flags: Qt.FramelessWindowHint
        LayerShell.Window.layer: LayerShell.Window.LayerOverlay
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.keyboardInteractivity: overlayWin.isOpen ? LayerShell.Window.KeyboardInteractivityOnDemand : LayerShell.Window.KeyboardInteractivityNone
        LayerShell.Window.scope: "slab-hub"

        NumberAnimation {{
            id: hubAnim
            target: overlayWin
            property: "openProgress"
            duration: 210
            easing.type: Easing.OutQuint
        }}

        function openOverlay() {{
            wasActivated = false
            isOpen = true
            runHubConfig("get")
            refreshClock()
            hubAnim.stop()
            hubAnim.from = openProgress
            hubAnim.to = 1.0
            hubAnim.duration = 210
            hubAnim.easing.type = Easing.OutQuint
            hubAnim.start()
            openRefreshTimer.restart()
            Qt.callLater(function() {{
                if (overlayWin.isOpen) keyScope.forceActiveFocus()
            }})
        }}

        function closeOverlay() {{
            isOpen = false
            openRefreshTimer.stop()
            hubAnim.stop()
            hubAnim.from = openProgress
            hubAnim.to = 0.0
            hubAnim.duration = 150
            hubAnim.easing.type = Easing.InCubic
            hubAnim.start()
        }}

        readonly property bool isDark: hubRoot ? hubRoot.isDark : (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5
        readonly property color cInkOnAccent: "#1C1B19"
        readonly property color cHoverNeutral: isDark ? "#2E2B26" : "#FFF4C7"
        readonly property color cBorder: isDark ? "#46413A" : "#262421"

        readonly property int availW: (screen && screen.width > 0) ? screen.width : 1366
        readonly property int availH: (screen && screen.height > 0) ? screen.height : 768
        readonly property real hubScale: overlayRoot.scaleFor(availW, availH)

        readonly property int rPopup: 18
        readonly property int rInner: {rad['radius_popup_inner']}
        readonly property int rCardBase: 13
        readonly property int rCard: cfgCompactCards ? 10 : rCardBase
        readonly property real cardShadow: cfgCompactCards ? 2 : 3
        readonly property int cardBorderW: 2
        readonly property int rCtrl: {rad['radius_control']}
        readonly property int rMicro: {rad['radius_micro']}

        readonly property string canvasColor: isDark ? "#151412" : "#F6F1E6"
        readonly property string canvasAltColor: isDark ? "#171614" : "#F1EBE0"
        readonly property string surfaceColor: isDark ? "#201E1B" : "#FFFFFF"
        readonly property string ribbonNeutralBg: isDark ? "#26231F" : "#F2ECE0"
        readonly property string wellBg: isDark ? "#171614" : "#F1EBE0"
        readonly property string wellMidBg: isDark ? "#2B2824" : "#E8E0D0"
        readonly property string wellBorder: isDark ? "#302C27" : "#DDD5C6"
        readonly property string trackBg: isDark ? "#2D2A25" : "#E3DCD0"
        readonly property string tabHoverBg: isDark ? "#2E2B26" : "#FFF4C7"
        readonly property string flipWellBg: isDark ? "#292622" : "#FFF3BF"
        readonly property string flipWellBorder: isDark ? "#6E675C" : "#1C1B19"
        readonly property string flipWellInk: isDark ? "#F4EFE6" : "#1C1B19"
        readonly property string highTempColor: isDark ? "#FF9E8A" : "#B43422"
        readonly property string lowTempColor: isDark ? "#8DB4FF" : "#1D4ED8"
        readonly property string inputBg: isDark ? "#151412" : "#FFFFFF"
        readonly property string inputPlaceholder: isDark ? "#A39A8C" : "#5F594F"
        readonly property string inputBorder: isDark ? "#46413A" : "#262421"
        readonly property string inputFocusBorder: isDark ? "#FFE066" : "#1C1B19"
        readonly property string inkColor: isDark ? "#F4EFE6" : "#1C1B19"
        readonly property string frameColor: isDark ? "#46413A" : "#262421"
        readonly property string shadowHardColor: isDark ? "#050504" : "#262421"
        readonly property string mutedInk: isDark ? "#A39A8C" : "#5F594F"
        readonly property string darkRibbonInk: isDark ? "#DDD5C6" : "#4A443B"
        readonly property string ribbonPillIdleBg: isDark ? "#24221E" : "#FFFFFF"
        readonly property string ribbonPillIdleInk: isDark ? "#EAE4D8" : "#1C1B19"
        readonly property string subtleRule: isDark ? "#302C27" : "#DDD5C6"
        readonly property string coralColor: "#FF9E8A"
        readonly property string marigoldColor: "#FFE066"
        readonly property string yellowHoverTint: "#FFE885"
        readonly property string dangerLightTint: "#FF9E8A"
        readonly property string mintColor: "#63E6BE"
        readonly property string mintHoverTint: "#7BF0CC"
        readonly property string skyColor: "#8DB4FF"
        readonly property string skyHoverTint: "#B8D2FF"
        readonly property string lilacColor: "#CFA8F5"
        readonly property string lilacHoverTint: "#DFC4FA"
        readonly property string apricotColor: "#FFC078"
        readonly property string apricotHoverTint: "#FFD6A5"
        readonly property string coralHoverTint: "#FFBCAE"
        readonly property string dangerPressColor: "{c['accent_danger_pressed']}"
        readonly property string selectionSoft: isDark ? "#2E2B26" : "{c['accent_selection_soft']}"
        readonly property string tintYellow: "{c['tint_yellow']}"
        readonly property string tintCoral: "{c['tint_coral']}"
        readonly property string tintMint: "{c['tint_mint']}"
        readonly property string tintPeriwinkle: "{c['tint_periwinkle']}"
        readonly property string brightFillColor: "#FFE066"
        readonly property string meterDiskFill: "#8DB4FF"
        readonly property string unfilledSeg: isDark ? "#2D2A25" : "#E3DCD0"
        readonly property string uiFont: "{t['ui_font']}"
        readonly property string monoFont: "{t['mono_font']}"
        readonly property string cPreviewWell: isDark ? "#141311" : "#E6DEC9"
        readonly property string cInnerBorder: isDark ? "#3E3A34" : "#DDD4C5"

        property int activeTab: Plasmoid.configuration.lastTab !== undefined ? Math.max(0, Math.min(2, Number(Plasmoid.configuration.lastTab))) : 0
        property int todaySubTab: 0
        property bool wasActivated: false

        property string cfgTempUnit: "C"
        property bool cfgClock24: true
        property bool cfgCloseOnLaunch: true
        property bool cfgCompactCards: false
        property bool modSearch: true
        property bool modWeather: true
        property bool modMedia: true
        property bool modToday: true
        property bool modTimer: true
        property bool modLinks: true
        property bool modSystem: true
        property var quickLinks: [
            {{ id: "github", label: "GitHub", url: "https://github.com", icon: "github", color: "lilac" }},
            {{ id: "youtube", label: "YouTube", url: "https://youtube.com", icon: "youtube", color: "coral" }},
            {{ id: "gemini", label: "Gemini", url: "https://gemini.google.com", icon: "spark", color: "sky" }},
            {{ id: "gmail", label: "Mail", url: "https://mail.google.com", icon: "mail", color: "yellow" }},
            {{ id: "reddit", label: "Reddit", url: "https://reddit.com", icon: "reddit", color: "apricot" }},
            {{ id: "fedora", label: "Fedora", url: "https://fedoraproject.org", icon: "globe", color: "mint" }}
        ]
        property string linkError: ""
        property string configSavedStamp: ""
        property string addLinkIcon: "globe"
        property string addLinkColor: "sky"
        readonly property var iconCycle: ["github", "youtube", "spark", "mail", "reddit", "globe", "code", "music"]
        readonly property var colorCycle: ["yellow", "coral", "sky", "lilac", "apricot", "mint"]

        property string specUser: ""
        property string specFullName: "Slab User"
        property string specHost: "localhost"
        property string specOs: "Linux"
        property string specDesktop: "Plasma 6"
        property string specShell: "bash"
        property string specUptime: "0m"
        property string specPackages: "..."
        property string specAvatar: ""

        property int cpuPct: 0
        property var cpuTempC: null
        property int ramPct: 0
        property real ramUsedGb: 0
        property real ramTotalGb: 0
        property int diskPct: 0
        property real diskFreeGb: 0
        property bool batPresent: false
        property var batPct: null
        property bool batCharging: false
        readonly property bool hasRealBattery: batPresent && batPct !== null && (batPct > 0 || batCharging)

        property int updatesCount: 0
        property string updatesState: "idle"

        property int wTemp: 0
        property bool wTempValid: false
        property int wHigh: 0
        property int wLow: 0
        property int wFeels: 0
        property string wCond: "Loading..."
        property string wIcon: "clear-day"
        property string wCity: "Local"
        property string wCityQuery: ""
        property bool wIsAuto: true
        property bool wNeedsCity: false
        property int wHum: 0
        property int wWind: 0
        property var wHourly: []
        property bool weatherCityDirty: false

        property var taskItems: []
        property int openTaskCount: 0
        property string quickNoteDraft: ""
        property bool quickNoteLoading: false
        property string quickNoteSavedLabel: ""

        property string timerMode: "timer"
        property bool timerRunning: false
        property int timerPresetMin: 25
        property int timerTotalSec: 1500
        property int timerRemainingSec: 1500
        property real timerEndMs: 0
        property int timerDisplaySec: 1500

        property var widgetManifestItems: []
        property var activeWidgetIds: []
        property var installedWidgetIds: []
        readonly property var widgetDisplayItems: widgetManifestItems
        readonly property var coreRowItems: widgetManifestItems.slice(0, 3)
        readonly property var timerCardItem: widgetManifestItems.length > 3 ? widgetManifestItems[3] : ({{}})
        property bool themeSwitching: false

        property string clockText: Qt.formatTime(new Date(), "HH:mm")
        property string clockAmPm: ""
        property string greetingText: "Good day"
        property string dateWeekday: Qt.formatDate(new Date(), "dddd").toUpperCase()
        property string dateShort: Qt.formatDate(new Date(), "MMM d, yyyy").toUpperCase()
        property string dateFull: Qt.formatDate(new Date(), "dddd, MMM d")
        property string dateRibbon: Qt.formatDate(new Date(), "ddd · MMM dd").toUpperCase()
        property string clockHH: Qt.formatTime(new Date(), "HH")
        property string clockMM: Qt.formatTime(new Date(), "mm")
        readonly property int doneTaskCount: Math.max(0, taskItems.length - openTaskCount)
        readonly property int totalTaskCount: taskItems.length
        readonly property int taskDonePct: totalTaskCount > 0 ? Math.round((doneTaskCount / totalTaskCount) * 100) : 0
        readonly property bool volAvailable: volLoader.item !== null && Boolean(volLoader.item.available)
        readonly property int volPct: volLoader.item ? Number(volLoader.item.volumePercent || 0) : 55
        readonly property bool volMuted: volLoader.item ? Boolean(volLoader.item.muted) : false
        readonly property bool briAvailable: dispLoader.item !== null && Boolean(dispLoader.item.brightnessAvailable)
        readonly property int briPct: dispLoader.item ? Number(dispLoader.item.brightnessLevel || 0) : 0
        readonly property string mediaPlayerBadge: hasActiveTrack ? (mediaPlaying ? "NOW" : "PAUSED") : "IDLE"

        readonly property string sysinfoScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_sysinfo.py"))
        readonly property string weatherScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_weather.py"))
        readonly property string plannerScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_planner.py"))
        readonly property string timerScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_timer_state.py"))
        readonly property string updatesScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_updates.py"))
        readonly property string hubConfigScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_hub_config.py"))
        readonly property string manifestPath: localPathFromUrl(Qt.resolvedUrl("../config/slab_widgets_manifest.json"))
        readonly property string widgetsMgrScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_widgets_mgr.py"))
        readonly property string themeModeScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_theme_mode.py"))

        readonly property bool dndOn: dndLoader.item !== null && Boolean(dndLoader.item.dndActive)

        readonly property bool hasMediaPlayer: mprisLoader.item !== null && Boolean(mprisLoader.item.hasPlayer)
        readonly property bool mediaPlaying: mprisLoader.item !== null && Boolean(mprisLoader.item.playing)
        readonly property bool hasActiveTrack: hasMediaPlayer && String(mprisLoader.item.track || "").length > 0
        readonly property string mediaTitle: hasActiveTrack ? String(mprisLoader.item.track) : "Nothing Playing"
        readonly property string mediaSubtitle: {{
            if (!hasActiveTrack) return "Open Spotify, Chrome, or a media player"
            var art = String(mprisLoader.item.artist || "")
            var alb = String(mprisLoader.item.album || "")
            if (art.length > 0 && alb.length > 0) return art + " · " + alb
            return art.length > 0 ? art : (alb.length > 0 ? alb : "Active Media")
        }}
        readonly property string mediaArtUrl: (hasActiveTrack && mprisLoader.item.artUrl) ? String(mprisLoader.item.artUrl) : ""
        readonly property real mediaProgress: (mprisLoader.item && mprisLoader.item.lengthMicros > 0) ? mprisLoader.item.progress : 0.0
        readonly property real mediaPosMicros: (mprisLoader.item && mprisLoader.item.positionMicros !== undefined) ? mprisLoader.item.positionMicros : 0
        readonly property real mediaLenMicros: (mprisLoader.item && mprisLoader.item.lengthMicros !== undefined) ? mprisLoader.item.lengthMicros : 0

        function shellQuote(s) {{
            return "'" + String(s).replace(/'/g, "'\\\\''") + "'"
        }}

        function localPathFromUrl(rawUrl) {{
            var s = String(rawUrl || "")
            if (s.indexOf("file://") === 0) s = s.substring(7)
            try {{
                return decodeURIComponent(s)
            }} catch (e) {{
                return s
            }}
        }}

        function encodeUtf8Base64(text) {{
            var s = String(text || "")
            var utf8 = []
            for (var i = 0; i < s.length; i++) {{
                var code = s.charCodeAt(i)
                if (code < 0x80) {{
                    utf8.push(code)
                }} else if (code < 0x800) {{
                    utf8.push(0xC0 | (code >> 6), 0x80 | (code & 0x3F))
                }} else if (code >= 0xD800 && code <= 0xDBFF && i + 1 < s.length) {{
                    var next = s.charCodeAt(i + 1)
                    if (next >= 0xDC00 && next <= 0xDFFF) {{
                        code = 0x10000 + (((code - 0xD800) << 10) | (next - 0xDC00))
                        i++
                        utf8.push(0xF0 | (code >> 18), 0x80 | ((code >> 12) & 0x3F), 0x80 | ((code >> 6) & 0x3F), 0x80 | (code & 0x3F))
                    }} else {{
                        utf8.push(0xEF, 0xBF, 0xBD)
                    }}
                }} else if (code >= 0xD800 && code <= 0xDFFF) {{
                    utf8.push(0xEF, 0xBF, 0xBD)
                }} else {{
                    utf8.push(0xE0 | (code >> 12), 0x80 | ((code >> 6) & 0x3F), 0x80 | (code & 0x3F))
                }}
            }}
            var alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
            var out = ""
            for (var j = 0; j < utf8.length; j += 3) {{
                var b0 = utf8[j]
                var hasB1 = (j + 1) < utf8.length
                var hasB2 = (j + 2) < utf8.length
                var b1 = hasB1 ? utf8[j + 1] : 0
                var b2 = hasB2 ? utf8[j + 2] : 0
                var triplet = (b0 << 16) | (b1 << 8) | b2
                out += alphabet.charAt((triplet >> 18) & 0x3F)
                out += alphabet.charAt((triplet >> 12) & 0x3F)
                out += hasB1 ? alphabet.charAt((triplet >> 6) & 0x3F) : "="
                out += hasB2 ? alphabet.charAt(triplet & 0x3F) : "="
            }}
            return out
        }}

        function closeHub() {{
            if (hubRoot) hubRoot.closeHub()
        }}

        function formatTemp(cVal) {{
            if (cVal === null || cVal === undefined || isNaN(Number(cVal))) return "--°"
            var num = Number(cVal)
            var v = cfgTempUnit === "F" ? Math.round(num * 9 / 5 + 32) : Math.round(num)
            return v + "°"
        }}

        function formatWind(kmhVal) {{
            if (!wTempValid && kmhVal === 0) return "--"
            if (cfgTempUnit === "F") return Math.round(Number(kmhVal) * 0.621371) + " mph"
            return Math.round(Number(kmhVal)) + " km/h"
        }}

        function formatMicros(us) {{
            if (!us || us <= 0) return "0:00"
            var sec = Math.floor(us / 1000000)
            var m = Math.floor(sec / 60)
            var s = sec % 60
            return m + ":" + (s < 10 ? "0" + s : s)
        }}

        function formatTimerSec(sec) {{
            var clamped = Math.max(0, Math.round(Number(sec || 0)))
            var m = Math.floor(clamped / 60)
            var s = clamped % 60
            return (m < 10 ? "0" + m : m) + ":" + (s < 10 ? "0" + s : s)
        }}

        function initialsFromName(name) {{
            var parts = String(name || "SL").trim().split(/\\s+/)
            if (parts.length >= 2) {{
                return (parts[0].charAt(0) + parts[parts.length - 1].charAt(0)).toUpperCase()
            }}
            return String(name || "SL").slice(0, 2).toUpperCase()
        }}

        function firstName(name) {{
            var parts = String(name || "User").trim().split(/\\s+/)
            return parts[0] || "User"
        }}

        function accentHex(id) {{
            var k = String(id || "sky")
            if (k === "yellow") return marigoldColor
            if (k === "coral") return coralColor
            if (k === "lilac") return lilacColor
            if (k === "apricot") return apricotColor
            if (k === "mint") return mintColor
            return skyColor
        }}

        function accentHoverHex(id) {{
            var k = String(id || "sky")
            if (k === "yellow") return yellowHoverTint
            if (k === "coral") return coralHoverTint
            if (k === "lilac") return lilacHoverTint
            if (k === "apricot") return "#FFD6A5"
            if (k === "mint") return mintHoverTint
            return skyHoverTint
        }}

        function linkIconFile(iconId) {{
            var k = String(iconId || "globe")
            if (k === "github") return "../icons/link-github.svg"
            if (k === "youtube") return "../icons/link-youtube.svg"
            if (k === "spark") return "../icons/link-gemini.svg"
            if (k === "mail") return "../icons/link-gmail.svg"
            if (k === "reddit") return "../icons/link-reddit.svg"
            if (k === "code") return "../icons/link-code.svg"
            if (k === "music") return "../icons/link-music.svg"
            return "../icons/link-fedora.svg"
        }}

        function nextCycle(arr, cur) {{
            var idx = arr.indexOf(String(cur || ""))
            return arr[(idx + 1) % arr.length]
        }}

        function refreshClock() {{
            var now = new Date()
            var hr = now.getHours()
            greetingText = hr < 12 ? "Good morning" : (hr < 17 ? "Good afternoon" : "Good evening")
            var mmVal = now.getMinutes()
            var mmStr = mmVal < 10 ? "0" + mmVal : String(mmVal)
            if (cfgClock24) {{
                var hh24 = hr < 10 ? "0" + hr : String(hr)
                clockHH = hh24
                clockMM = mmStr
                clockText = hh24 + ":" + mmStr
                clockAmPm = ""
            }} else {{
                var h12 = hr % 12
                if (h12 === 0) h12 = 12
                var hh12 = h12 < 10 ? "0" + h12 : String(h12)
                clockHH = hh12
                clockMM = mmStr
                clockText = h12 + ":" + mmStr
                clockAmPm = hr < 12 ? "AM" : "PM"
            }}
            dateWeekday = Qt.formatDate(now, "dddd").toUpperCase()
            dateShort = Qt.formatDate(now, "MMM d, yyyy").toUpperCase()
            dateFull = Qt.formatDate(now, "dddd, MMM d")
            dateRibbon = Qt.formatDate(now, "ddd").toUpperCase() + " · " + Qt.formatDate(now, "MMM d").toUpperCase()
        }}

        function applyHubConfig(obj) {{
            if (!obj || typeof obj !== "object") return
            if (obj.temp_unit === "C" || obj.temp_unit === "F") cfgTempUnit = obj.temp_unit
            if (typeof obj.clock_24 === "boolean") {{
                cfgClock24 = obj.clock_24
                refreshClock()
            }}
            if (typeof obj.close_on_launch === "boolean") cfgCloseOnLaunch = obj.close_on_launch
            if (typeof obj.compact_cards === "boolean") cfgCompactCards = obj.compact_cards
            if (obj.modules && typeof obj.modules === "object") {{
                if (typeof obj.modules.search === "boolean") modSearch = obj.modules.search
                if (typeof obj.modules.weather === "boolean") modWeather = obj.modules.weather
                if (typeof obj.modules.media === "boolean") modMedia = obj.modules.media
                if (typeof obj.modules.today === "boolean") modToday = obj.modules.today
                if (typeof obj.modules.timer === "boolean") modTimer = obj.modules.timer
                if (typeof obj.modules.links === "boolean") modLinks = obj.modules.links
                if (typeof obj.modules.system === "boolean") modSystem = obj.modules.system
            }}
            if (Array.isArray(obj.quick_links)) quickLinks = obj.quick_links
            if (obj.ok === false && obj.error) {{
                linkError = String(obj.error)
            }} else if (obj.ok === true) {{
                linkError = ""
            }}
            refreshClock()
        }}

        function applyPlannerData(obj) {{
            if (!obj) return
            var tasks = obj.tasks || []
            taskItems = tasks
            var openN = 0
            for (var k = 0; k < tasks.length; k++) {{
                if (!tasks[k].done) openN++
            }}
            openTaskCount = openN
        }}

        function applyTimerData(obj) {{
            if (!obj) return
            timerMode = String(obj.mode || "timer")
            timerRunning = (timerMode === "timer" && Boolean(obj.running))
            timerPresetMin = Math.max(1, Number(obj.timer_preset_min || 25))
            timerTotalSec = Math.max(60, Number(obj.timer_total_sec || (timerPresetMin * 60)))
            timerRemainingSec = Math.max(0, Number(obj.timer_remaining_sec || 0))
            timerEndMs = Number(obj.timer_end_ms || 0)
            syncTimerDisplay()
        }}

        function syncTimerDisplay() {{
            if (timerRunning && timerEndMs > 0) {{
                var left = Math.max(0, Math.round((timerEndMs - Date.now()) / 1000.0))
                timerDisplaySec = left
                if (left === 0) {{
                    timerRunning = false
                    timerDs.connectSource("python3 " + shellQuote(timerScript) + " get")
                }}
            }} else {{
                timerDisplaySec = timerRemainingSec
            }}
        }}

        function runHubConfig(argsStr) {{
            hubConfigDs.connectSource("python3 " + shellQuote(hubConfigScript) + " " + argsStr)
        }}

        function setCfg(key, value) {{
            runHubConfig("set " + shellQuote(key) + " " + shellQuote(String(value)))
            configSavedStamp = "Saved"
            savedBadgeTimer.restart()
        }}

        function addQuickLink(label, url, iconId, colorId) {{
            var cleanUrl = String(url || "").trim()
            if (!/^https?:\\/\\/\\S+$/i.test(cleanUrl)) {{
                linkError = "URL must start with http:// or https://"
                return false
            }}
            var lb = encodeUtf8Base64(String(label || "").trim())
            var ub = encodeUtf8Base64(cleanUrl)
            runHubConfig("--b64 add-link " + shellQuote(lb) + " " + shellQuote(ub) + " " + shellQuote(iconId) + " " + shellQuote(colorId))
            configSavedStamp = "Saved"
            savedBadgeTimer.restart()
            return true
        }}

        function updateQuickLink(lid, label, url, iconId, colorId) {{
            var cleanUrl = String(url || "").trim()
            if (!/^https?:\\/\\/\\S+$/i.test(cleanUrl)) {{
                linkError = "URL must start with http:// or https://"
                return
            }}
            var lb = encodeUtf8Base64(String(label || "").trim())
            var ub = encodeUtf8Base64(cleanUrl)
            runHubConfig("--b64 update-link " + shellQuote(lid) + " " + shellQuote(lb) + " " + shellQuote(ub) + " " + shellQuote(iconId) + " " + shellQuote(colorId))
            configSavedStamp = "Saved"
            savedBadgeTimer.restart()
        }}

        function deleteQuickLink(lid) {{
            runHubConfig("delete-link " + shellQuote(lid))
            configSavedStamp = "Saved"
            savedBadgeTimer.restart()
        }}

        function openQuickLink(urlStr) {{
            var target = String(urlStr || "").trim()
            if (!/^https?:\\/\\/\\S+$/i.test(target)) return
            Qt.openUrlExternally(target)
            if (cfgCloseOnLaunch) closeHub()
        }}

        function launchKRunner(query) {{
            var q = String(query || "").trim()
            if (q.length > 0) {{
                var cmd = "(command -v qdbus6 >/dev/null 2>&1 && qdbus6 org.kde.krunner /App org.kde.krunner.App.query " + shellQuote(q) + ") || (command -v qdbus-qt6 >/dev/null 2>&1 && qdbus-qt6 org.kde.krunner /App org.kde.krunner.App.query " + shellQuote(q) + ") || (command -v qdbus >/dev/null 2>&1 && qdbus org.kde.krunner /App org.kde.krunner.App.query " + shellQuote(q) + ") || (nohup krunner >/dev/null 2>&1 &)"
                if (hubRoot) hubRoot.launchDetached(cmd)
            }} else {{
                if (hubRoot) hubRoot.launchDetached("nohup krunner >/dev/null 2>&1 &")
            }}
            if (cfgCloseOnLaunch) closeHub()
        }}

        function loadQuickNote() {{
            var code = "import json,os\\nd=os.path.join(os.environ.get('XDG_DATA_HOME',os.path.expanduser('~/.local/share')),'slab-light')\\np=os.path.join(d,'scratch_note.txt')\\nt=open(p,'r',encoding='utf-8',errors='replace').read() if os.path.isfile(p) else ''\\nprint(json.dumps({{'note':t}}))"
            noteLoadDs.connectSource("python3 -c " + shellQuote(code))
        }}

        function saveQuickNote() {{
            var b64 = ""
            try {{ b64 = encodeUtf8Base64(quickNoteDraft) }} catch (e) {{ return }}
            if (b64.length > 120000) return
            var code = "import base64,os,sys,tempfile\\nd=os.path.join(os.environ.get('XDG_DATA_HOME',os.path.expanduser('~/.local/share')),'slab-light')\\nos.makedirs(d,exist_ok=True)\\np=os.path.join(d,'scratch_note.txt')\\ndata=base64.b64decode(sys.stdin.buffer.read().strip(),validate=True)\\nfd,t=tempfile.mkstemp(dir=d,prefix='.scratch_note.',suffix='.tmp')\\ntry:\\n with os.fdopen(fd,'wb') as fh:\\n  fd=-1\\n  fh.write(data)\\n  fh.flush()\\n  os.fsync(fh.fileno())\\n os.replace(t,p)\\nexcept BaseException:\\n if fd>=0:\\n  os.close(fd)\\n try:\\n  os.unlink(t)\\n except OSError:\\n  pass\\n raise\\n"
            noteSaveDs.connectSource("printf '%s' " + shellQuote(b64) + " | python3 -c " + shellQuote(code))
        }}

        function toggleTask(tid) {{
            plannerDs.connectSource("python3 " + shellQuote(plannerScript) + " toggle-task " + shellQuote(tid))
        }}

        function deleteTask(tid) {{
            plannerDs.connectSource("python3 " + shellQuote(plannerScript) + " delete-task " + shellQuote(tid))
        }}

        function addTask(txt) {{
            var clean = String(txt || "").trim()
            if (!clean) return
            plannerDs.connectSource("python3 " + shellQuote(plannerScript) + " add-task " + shellQuote(clean))
        }}

        function clearCompletedTasks() {{
            plannerDs.connectSource("python3 " + shellQuote(plannerScript) + " clear-done")
        }}

        function saveWeatherCity(cityStr) {{
            var clean = String(cityStr || "").trim()
            weatherDs.connectSource("python3 " + shellQuote(weatherScript) + " --set-city " + shellQuote(clean) + " --force")
            weatherCityDirty = false
            configSavedStamp = "Saved"
            savedBadgeTimer.restart()
        }}

        function toggleAutoWeatherIp() {{
            if (wIsAuto) {{
                var fallbackCity = wCity && wCity !== "Local" && wCity !== "Set City" ? wCity : ""
                if (fallbackCity.length > 0) {{
                    saveWeatherCity(fallbackCity)
                }} else {{
                    wIsAuto = false
                    if (typeof settingsCityInput !== "undefined") settingsCityInput.forceActiveFocus()
                }}
            }} else {{
                saveWeatherCity("")
            }}
        }}

        function focusWeatherCitySettings() {{
            activeTab = 2
            Qt.callLater(function() {{
                if (typeof settingsCityInput !== "undefined") settingsCityInput.forceActiveFocus()
            }})
        }}

        function launchAppCmd(cmdStr) {{
            if (hubRoot) hubRoot.launchDetached(cmdStr)
            if (cfgCloseOnLaunch) closeHub()
        }}

        function themeModeCmd() {{
            var base = "python3 " + shellQuote(themeModeScript) + " toggle"
            var lightPath = "${{XDG_DATA_HOME:-$HOME/.local/share}}/slab-light/scripts/slab_theme_mode.py"
            var darkPath = "${{XDG_DATA_HOME:-$HOME/.local/share}}/slab-dark/scripts/slab_theme_mode.py"
            return "(test -f " + shellQuote(themeModeScript) + " && " + base + ") || (test -f \\\"" + lightPath + "\\\" && python3 \\\"" + lightPath + "\\\" toggle) || (test -f \\\"" + darkPath + "\\\" && python3 \\\"" + darkPath + "\\\" toggle)"
        }}

        function widgetsMgrCmd(rest) {{
            var base = "python3 " + shellQuote(widgetsMgrScript) + " " + rest
            var lightPath = "${{XDG_DATA_HOME:-$HOME/.local/share}}/slab-light/scripts/slab_widgets_mgr.py"
            var darkPath = "${{XDG_DATA_HOME:-$HOME/.local/share}}/slab-dark/scripts/slab_widgets_mgr.py"
            return "(test -f " + shellQuote(widgetsMgrScript) + " && " + base + ") || (test -f \\\"" + lightPath + "\\\" && python3 \\\"" + lightPath + "\\\" " + rest + ") || (test -f \\\"" + darkPath + "\\\" && python3 \\\"" + darkPath + "\\\" " + rest + ")"
        }}

        function loadManifest() {{
            manifestDs.connectSource("python3 " + shellQuote(sysinfoScript) + " --manifest " + shellQuote(manifestPath))
        }}

        function refreshWidgetState() {{
            widgetsMgrDs.connectSource(widgetsMgrCmd("list"))
        }}

        function placeAllWidgets() {{
            widgetsMgrDs.connectSource(widgetsMgrCmd("place-default"))
        }}

        function removeAllWidgets() {{
            widgetsMgrDs.connectSource(widgetsMgrCmd("remove-all"))
        }}

        function widgetIsActive(pid) {{
            return activeWidgetIds.indexOf(String(pid || "")) >= 0
        }}

        function blueprintW(pid) {{
            var id = String(pid || "")
            if (id.indexOf("clock") >= 0) return 104
            if (id.indexOf("notes") >= 0) return 28
            if (id.indexOf("media") >= 0) return 98
            if (id.indexOf("timer") >= 0) return 37
            return 64
        }}

        function blueprintH(pid) {{
            var id = String(pid || "")
            if (id.indexOf("clock") >= 0) return 30
            if (id.indexOf("notes") >= 0) return 42
            if (id.indexOf("media") >= 0) return 42
            if (id.indexOf("timer") >= 0) return 42
            return 32
        }}

        onActiveTabChanged: {{
            Plasmoid.configuration.lastTab = activeTab
            if (activeTab === 1) {{
                refreshWidgetState()
            }} else if (activeTab === 0) {{
                plannerDs.connectSource("python3 " + shellQuote(plannerScript) + " load")
                timerDs.connectSource("python3 " + shellQuote(timerScript) + " get")
            }}
        }}

        onActiveChanged: {{
            if (overlayWin.active) {{
                if (overlayWin.isOpen) wasActivated = true
            }} else if (wasActivated && overlayWin.isOpen) {{
                closeHub()
            }}
        }}

        Timer {{
            id: openRefreshTimer
            interval: 230
            repeat: false
            onTriggered: {{
                if (!overlayWin.isOpen) return
                metersDs.connectSource("python3 " + overlayWin.shellQuote(overlayWin.sysinfoScript) + " --meters")
                updatesDs.connectSource("python3 " + overlayWin.shellQuote(overlayWin.updatesScript))
                weatherDs.connectSource("python3 " + overlayWin.shellQuote(overlayWin.weatherScript))
                plannerDs.connectSource("python3 " + overlayWin.shellQuote(overlayWin.plannerScript) + " load")
                timerDs.connectSource("python3 " + overlayWin.shellQuote(overlayWin.timerScript) + " get")
                if (overlayWin.activeTab === 1) {{
                    overlayWin.refreshWidgetState()
                }}
            }}
        }}

        Component.onCompleted: {{
            refreshClock()
            loadManifest()
            runHubConfig("get")
            specsDs.connectSource("python3 " + shellQuote(sysinfoScript) + " --specs")
            metersDs.connectSource("python3 " + shellQuote(sysinfoScript) + " --meters")
            updatesDs.connectSource("python3 " + shellQuote(updatesScript))
            weatherDs.connectSource("python3 " + shellQuote(weatherScript))
            plannerDs.connectSource("python3 " + shellQuote(plannerScript) + " load")
            loadQuickNote()
            timerDs.connectSource("python3 " + shellQuote(timerScript) + " get")
            refreshWidgetState()
            if (overlayRoot.startOpen) {{
                openOverlay()
            }}
        }}

        Loader {{
            id: mprisLoader
            source: "MprisBridge.qml"
        }}
        Loader {{
            id: volLoader
            source: "VolumeBridge.qml"
        }}
        Loader {{
            id: dispLoader
            source: "DisplayBridge.qml"
        }}
        Loader {{
            id: dndLoader
            source: "DndBridge.qml"
        }}

        Plasma5Support.DataSource {{
            id: hubConfigDs
            engine: "executable"
            connectedSources: []
            onNewData: function(sourceName, data) {{
                var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
                if (raw.length > 0) {{
                    try {{
                        overlayWin.applyHubConfig(JSON.parse(raw))
                    }} catch (e) {{}}
                }}
                disconnectSource(sourceName)
            }}
        }}

        Plasma5Support.DataSource {{
            id: specsDs
            engine: "executable"
            connectedSources: []
            onNewData: function(sourceName, data) {{
                var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
                if (raw.length > 0) {{
                    try {{
                        var obj = JSON.parse(raw)
                        overlayWin.specUser = String(obj.user || "")
                        overlayWin.specFullName = String(obj.full_name || obj.user || "User")
                        overlayWin.specHost = String(obj.host || "localhost")
                        overlayWin.specOs = String(obj.os || "Linux")
                        overlayWin.specDesktop = String(obj.desktop || "Plasma 6")
                        overlayWin.specShell = String(obj.shell || "bash")
                        overlayWin.specUptime = String(obj.uptime || "0m")
                        overlayWin.specPackages = String(obj.packages || "0")
                        overlayWin.specAvatar = String(obj.avatar || "")
                    }} catch (e) {{}}
                }}
                disconnectSource(sourceName)
            }}
        }}

        Plasma5Support.DataSource {{
            id: metersDs
            engine: "executable"
            connectedSources: []
            onNewData: function(sourceName, data) {{
                var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
                if (raw.length > 0) {{
                    try {{
                        var obj = JSON.parse(raw)
                        overlayWin.cpuPct = Math.round(Number(obj.cpu || 0))
                        overlayWin.cpuTempC = (obj.temp_c !== null && obj.temp_c !== undefined) ? Math.round(Number(obj.temp_c)) : null
                        overlayWin.ramPct = Math.round(Number(obj.ram || 0))
                        overlayWin.ramUsedGb = Number(obj.ram_gb || 0)
                        overlayWin.ramTotalGb = Number(obj.ram_total_gb || 0)
                        overlayWin.diskPct = Math.round(Number(obj.disk || 0))
                        overlayWin.diskFreeGb = Number(obj.disk_free_gb || 0)
                        overlayWin.batPresent = Boolean(obj.battery_present)
                        overlayWin.batPct = (obj.battery_pct !== null && obj.battery_pct !== undefined) ? Math.round(Number(obj.battery_pct)) : null
                        overlayWin.batCharging = Boolean(obj.battery_charging)
                    }} catch (e) {{}}
                }}
                disconnectSource(sourceName)
            }}
        }}

        Plasma5Support.DataSource {{
            id: updatesDs
            engine: "executable"
            connectedSources: []
            onNewData: function(sourceName, data) {{
                var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
                if (raw.length > 0) {{
                    try {{
                        var obj = JSON.parse(raw)
                        overlayWin.updatesState = String(obj.state || "idle")
                        overlayWin.updatesCount = Math.max(0, Number(obj.count || 0))
                    }} catch (e) {{}}
                }}
                disconnectSource(sourceName)
            }}
        }}

        Plasma5Support.DataSource {{
            id: weatherDs
            engine: "executable"
            connectedSources: []
            onNewData: function(sourceName, data) {{
                var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
                if (raw.length > 0) {{
                    try {{
                        var obj = JSON.parse(raw)
                        overlayWin.wTempValid = (obj.temp !== null && obj.temp !== undefined)
                        var curT = overlayWin.wTempValid ? Math.round(Number(obj.temp)) : 0
                        overlayWin.wTemp = curT
                        overlayWin.wHigh = (obj.temp_max !== null && obj.temp_max !== undefined) ? Math.round(Number(obj.temp_max)) : curT
                        overlayWin.wLow = (obj.temp_min !== null && obj.temp_min !== undefined) ? Math.round(Number(obj.temp_min)) : curT
                        overlayWin.wFeels = (obj.feels_like !== null && obj.feels_like !== undefined) ? Math.round(Number(obj.feels_like)) : curT
                        overlayWin.wCond = String(obj.condition || "Clear Sky")
                        overlayWin.wIcon = String(obj.icon || "clear-day")
                        overlayWin.wNeedsCity = Boolean(obj.needs_city)
                        overlayWin.wIsAuto = obj.is_auto === undefined ? (String(obj.city_query || "").trim().length === 0) : Boolean(obj.is_auto)
                        overlayWin.wCityQuery = String(obj.city_query || "")
                        overlayWin.wCity = String(obj.city || (obj.needs_city ? "Set City" : "Local"))
                        overlayWin.wHum = Math.round(Number(obj.humidity || 0))
                        overlayWin.wWind = Math.round(Number(obj.wind_kmh || 0))
                        var hrList = []
                        if (overlayWin.wTempValid) {{
                            hrList.push({{ label: "NOW", temp: curT, icon: overlayWin.wIcon, rain_pct: null, isNow: true }})
                        }}
                        var srcH = Array.isArray(obj.hourly) ? obj.hourly : []
                        for (var i = 0; i < srcH.length && hrList.length < 4; i++) {{
                            var slot = srcH[i]
                            hrList.push({{
                                label: String(slot.label || slot.time || "").toUpperCase(),
                                temp: Math.round(Number(slot.temp || curT)),
                                icon: String(slot.icon || "clear-day"),
                                rain_pct: (slot.rain_pct !== null && slot.rain_pct !== undefined) ? Math.round(Number(slot.rain_pct)) : null,
                                isNow: false
                            }})
                        }}
                        overlayWin.wHourly = hrList
                        if (!overlayWin.weatherCityDirty && typeof settingsCityInput !== "undefined") {{
                            settingsCityInput.text = overlayWin.wIsAuto ? "" : overlayWin.wCityQuery
                        }}
                    }} catch (e) {{}}
                }}
                disconnectSource(sourceName)
            }}
        }}

        Plasma5Support.DataSource {{
            id: manifestDs
            engine: "executable"
            connectedSources: []
            onNewData: function(sourceName, data) {{
                var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
                if (raw.length > 0) {{
                    try {{
                        var obj = JSON.parse(raw)
                        if (obj && obj.widgets) overlayWin.widgetManifestItems = obj.widgets
                    }} catch (e) {{}}
                }}
                disconnectSource(sourceName)
            }}
        }}

        Plasma5Support.DataSource {{
            id: plannerDs
            engine: "executable"
            connectedSources: []
            onNewData: function(sourceName, data) {{
                var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
                if (raw.length > 0) {{
                    try {{
                        overlayWin.applyPlannerData(JSON.parse(raw))
                    }} catch (e) {{}}
                }}
                disconnectSource(sourceName)
            }}
        }}

        Plasma5Support.DataSource {{
            id: noteLoadDs
            engine: "executable"
            connectedSources: []
            onNewData: function(sourceName, data) {{
                var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
                if (raw.length > 0) {{
                    try {{
                        var obj = JSON.parse(raw)
                        overlayWin.quickNoteLoading = true
                        overlayWin.quickNoteDraft = String(obj.note || "")
                        if (typeof quickNoteArea !== "undefined") quickNoteArea.text = overlayWin.quickNoteDraft
                        overlayWin.quickNoteLoading = false
                    }} catch (e) {{
                        overlayWin.quickNoteLoading = false
                    }}
                }}
                disconnectSource(sourceName)
            }}
        }}

        Plasma5Support.DataSource {{
            id: noteSaveDs
            engine: "executable"
            connectedSources: []
            onNewData: function(sourceName, data) {{
                overlayWin.quickNoteSavedLabel = "Saved"
                noteSavedClearTimer.restart()
                disconnectSource(sourceName)
            }}
        }}

        Plasma5Support.DataSource {{
            id: timerDs
            engine: "executable"
            connectedSources: []
            onNewData: function(sourceName, data) {{
                var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
                if (raw.length > 0) {{
                    try {{
                        overlayWin.applyTimerData(JSON.parse(raw))
                    }} catch (e) {{}}
                }}
                disconnectSource(sourceName)
            }}
        }}

        Plasma5Support.DataSource {{
            id: themeModeDs
            engine: "executable"
            connectedSources: []
            onNewData: function(sourceName, data) {{
                overlayWin.themeSwitching = false
                themeSwitchResetTimer.stop()
                disconnectSource(sourceName)
            }}
        }}

        Plasma5Support.DataSource {{
            id: widgetsMgrDs
            engine: "executable"
            connectedSources: []
            onNewData: function(sourceName, data) {{
                var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
                if (raw.length > 0) {{
                    try {{
                        var obj = JSON.parse(raw)
                        if (obj && obj.active) overlayWin.activeWidgetIds = obj.active
                        if (obj && obj.installed) overlayWin.installedWidgetIds = obj.installed
                    }} catch (e) {{}}
                }}
                disconnectSource(sourceName)
            }}
        }}

        Timer {{
            id: noteSaveTimer
            interval: 450
            repeat: false
            onTriggered: overlayWin.saveQuickNote()
        }}

        Timer {{
            id: noteSavedClearTimer
            interval: 1800
            repeat: false
            onTriggered: overlayWin.quickNoteSavedLabel = ""
        }}

        Timer {{
            id: savedBadgeTimer
            interval: 2200
            repeat: false
            onTriggered: overlayWin.configSavedStamp = ""
        }}

        Timer {{
            id: themeSwitchResetTimer
            interval: 4000
            running: false
            repeat: false
            onTriggered: overlayWin.themeSwitching = false
        }}

        Timer {{
            id: timerTick
            interval: 500
            running: overlayWin.isOpen && overlayWin.timerRunning
            repeat: true
            onTriggered: overlayWin.syncTimerDisplay()
        }}

        Timer {{
            interval: 2500
            running: overlayWin.isOpen
            repeat: true
            onTriggered: {{
                overlayWin.refreshClock()
                metersDs.connectSource("python3 " + overlayWin.shellQuote(overlayWin.sysinfoScript) + " --meters")
            }}
        }}

        FocusScope {{
            id: keyScope
            anchors.fill: parent
            focus: true

            Keys.onEscapePressed: overlayWin.closeHub()

            MouseArea {{
                anchors.fill: parent
                onClicked: overlayWin.closeHub()
            }}

            Item {{
                id: hubAnchorBox
                readonly property int outerX: overlayRoot.offsetXFor(overlayWin.availW, overlayWin.hubScale)
                readonly property int outerY: overlayRoot.offsetYFor(overlayWin.availH, overlayWin.hubScale)
                x: outerX
                y: outerY
                width: overlayRoot.hubW + 4
                height: overlayRoot.hubH + 4
                opacity: overlayWin.openProgress
                scale: overlayWin.hubScale
                transformOrigin: Item.TopLeft
                transform: [
                    Scale {{
                        origin.x: hubAnchorBox.width / 2
                        origin.y: hubAnchorBox.height / 2
                        xScale: 0.96 + 0.04 * overlayWin.openProgress
                        yScale: 0.96 + 0.04 * overlayWin.openProgress
                    }},
                    Translate {{
                        y: Math.round((1.0 - overlayWin.openProgress) * -18)
                    }}
                ]
                layer.enabled: hubAnim.running
                layer.smooth: true
                layer.textureSize: Qt.size(Math.max(1, Math.round(hubAnchorBox.width * overlayWin.hubScale * (Screen.devicePixelRatio || 1))), Math.max(1, Math.round(hubAnchorBox.height * overlayWin.hubScale * (Screen.devicePixelRatio || 1))))

                MouseArea {{
                    anchors.fill: parent
                    onClicked: function(mouse) {{ mouse.accepted = true }}
                }}

                SlabBox {{
                    id: outerShell
                    anchors.fill: parent
                    radius: overlayWin.rPopup
                    shadowOffset: 4
                    borderWidth: 2
                    fillColor: overlayWin.canvasColor
                    borderColor: overlayWin.frameColor
                    shadowColor: overlayWin.shadowHardColor
                }}

                Canvas {{
                    id: dotGridCanvas
                    x: 12
                    y: 12
                    width: overlayRoot.hubW - 24
                    height: overlayRoot.hubH - 24
                    enabled: false
                    onPaint: {{
                        var ctx = getContext("2d")
                        ctx.reset()
                        ctx.fillStyle = overlayWin.isDark ? "rgba(244,239,230,0.045)" : "rgba(28,27,25,0.045)"
                        for (var gy = 4; gy < height; gy += 16) {{
                            for (var gx = 4; gx < width; gx += 16) {{
                                ctx.fillRect(gx, gy, 1, 1)
                            }}
                        }}
                    }}
                    Connections {{
                        target: overlayWin
                        function onIsDarkChanged() {{ dotGridCanvas.requestPaint() }}
                    }}
                }}

                Item {{
                    id: hubContent
                    x: 18
                    y: 16
                    width: 1004
                    height: 522
                    clip: false

                    Item {{
                        id: headerBar
                        x: 0
                        y: 0
                        width: 1004
                        height: 36
                        clip: false

                        Row {{
                            x: 0
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 10
                            clip: false

                            Item {{
                                width: 30
                                height: 30
                                anchors.verticalCenter: parent.verticalCenter
                                SlabIcon {{
                                    anchors.fill: parent
                                    source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/hub-logo-emblem-dark.svg" : "../icons/hub-logo-emblem-light.svg")
                                }}
                            }}

                            Text {{
                                text: "Slab Hub"
                                color: overlayWin.inkColor
                                font.family: overlayWin.uiFont
                                font.pixelSize: 15
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                                anchors.verticalCenter: parent.verticalCenter
                            }}

                            Item {{ width: 2; height: 1 }}

                            Row {{
                                id: hubSplitTabs
                                spacing: -4
                                anchors.verticalCenter: parent.verticalCenter
                                clip: false

                                DeckBtn {{
                                    width: 98
                                    height: 32
                                    radius: overlayWin.rCtrl
                                    topRightRadius: 0
                                    bottomRightRadius: 0
                                    shadowOffset: 2
                                    hoverLift: 1
                                    borderWidth: 2
                                    z: ovSegMouse.containsMouse ? 10 : (overlayWin.activeTab === 0 ? 3 : 1)
                                    fillColor: overlayWin.activeTab === 0 ? (ovSegMouse.containsMouse ? overlayWin.yellowHoverTint : overlayWin.marigoldColor) : (ovSegMouse.containsMouse ? overlayWin.tabHoverBg : overlayWin.surfaceColor)
                                    borderColor: overlayWin.activeTab === 0 ? "#1C1B19" : overlayWin.frameColor
                                    shadowColor: overlayWin.shadowHardColor
                                    pressed: ovSegMouse.pressed
                                    hovered: ovSegMouse.containsMouse

                                    Row {{
                                        anchors.centerIn: parent
                                        spacing: 6
                                        SlabIcon {{
                                            width: 13
                                            height: 13
                                            anchors.verticalCenter: parent.verticalCenter
                                            source: Qt.resolvedUrl((overlayWin.activeTab === 0 || !overlayWin.isDark) ? "../icons/tab-overview.svg" : "../icons/tab-overview-chalk.svg")
                                        }}
                                        Text {{
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: "Overview"
                                            color: overlayWin.activeTab === 0 ? overlayWin.cInkOnAccent : overlayWin.inkColor
                                            font.family: overlayWin.uiFont
                                            font.pixelSize: 11
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}
                                    }}
                                    MouseArea {{
                                        id: ovSegMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: overlayWin.activeTab = 0
                                    }}
                                }}

                                DeckBtn {{
                                    width: 90
                                    height: 32
                                    radius: 0
                                    shadowOffset: 2
                                    hoverLift: 1
                                    borderWidth: 2
                                    z: wgSegMouse.containsMouse ? 10 : (overlayWin.activeTab === 1 ? 3 : 1)
                                    fillColor: overlayWin.activeTab === 1 ? (wgSegMouse.containsMouse ? overlayWin.yellowHoverTint : overlayWin.marigoldColor) : (wgSegMouse.containsMouse ? overlayWin.tabHoverBg : overlayWin.surfaceColor)
                                    borderColor: overlayWin.activeTab === 1 ? "#1C1B19" : overlayWin.frameColor
                                    shadowColor: overlayWin.shadowHardColor
                                    pressed: wgSegMouse.pressed
                                    hovered: wgSegMouse.containsMouse

                                    Row {{
                                        anchors.centerIn: parent
                                        spacing: 6
                                        SlabIcon {{
                                            width: 13
                                            height: 13
                                            anchors.verticalCenter: parent.verticalCenter
                                            source: Qt.resolvedUrl((overlayWin.activeTab === 1 || !overlayWin.isDark) ? "../icons/tab-widgets.svg" : "../icons/tab-widgets-chalk.svg")
                                        }}
                                        Text {{
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: "Widgets"
                                            color: overlayWin.activeTab === 1 ? overlayWin.cInkOnAccent : overlayWin.inkColor
                                            font.family: overlayWin.uiFont
                                            font.pixelSize: 11
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}
                                    }}
                                    MouseArea {{
                                        id: wgSegMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: overlayWin.activeTab = 1
                                    }}
                                }}

                                DeckBtn {{
                                    width: 118
                                    height: 32
                                    radius: overlayWin.rCtrl
                                    topLeftRadius: 0
                                    bottomLeftRadius: 0
                                    shadowOffset: 2
                                    hoverLift: 1
                                    borderWidth: 2
                                    z: stSegMouse.containsMouse ? 10 : (overlayWin.activeTab === 2 ? 3 : 1)
                                    fillColor: overlayWin.activeTab === 2 ? (stSegMouse.containsMouse ? overlayWin.yellowHoverTint : overlayWin.marigoldColor) : (stSegMouse.containsMouse ? overlayWin.tabHoverBg : overlayWin.surfaceColor)
                                    borderColor: overlayWin.activeTab === 2 ? "#1C1B19" : overlayWin.frameColor
                                    shadowColor: overlayWin.shadowHardColor
                                    pressed: stSegMouse.pressed
                                    hovered: stSegMouse.containsMouse

                                    Row {{
                                        anchors.centerIn: parent
                                        spacing: 6
                                        SlabIcon {{
                                            width: 13
                                            height: 13
                                            anchors.verticalCenter: parent.verticalCenter
                                            source: Qt.resolvedUrl((overlayWin.activeTab === 2 || !overlayWin.isDark) ? "../icons/tab-settings.svg" : "../icons/tab-settings-chalk.svg")
                                        }}
                                        Text {{
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: "Slab Settings"
                                            color: overlayWin.activeTab === 2 ? overlayWin.cInkOnAccent : overlayWin.inkColor
                                            font.family: overlayWin.uiFont
                                            font.pixelSize: 11
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}
                                    }}
                                    MouseArea {{
                                        id: stSegMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: overlayWin.activeTab = 2
                                    }}
                                }}
                            }}
                        }}

                        Row {{
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 8
                            clip: false

                            Item {{
                                id: headerSearchBox
                                visible: overlayWin.modSearch
                                width: 242
                                height: 30
                                anchors.verticalCenter: parent.verticalCenter

                                QQC2.TextField {{
                                    id: searchInput
                                    anchors.fill: parent
                                    placeholderText: "Search apps or web..."
                                    color: overlayWin.inkColor
                                    placeholderTextColor: overlayWin.inputPlaceholder
                                    selectionColor: overlayWin.marigoldColor
                                    selectedTextColor: overlayWin.cInkOnAccent
                                    verticalAlignment: TextInput.AlignVCenter
                                    leftPadding: 28
                                    rightPadding: 24
                                    topPadding: 2
                                    bottomPadding: 2
                                    font.family: overlayWin.uiFont
                                    font.pixelSize: 11
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                    background: Kirigami.ShadowedRectangle {{
                                        radius: overlayWin.rCtrl
                                        shadow.size: 0
                                        color: overlayWin.inputBg
                                        border.width: 2
                                        border.color: searchInput.activeFocus ? overlayWin.inputFocusBorder : overlayWin.inputBorder
                                    }}
                                    onAccepted: overlayWin.launchKRunner(text)
                                }}
                                SlabIcon {{
                                    x: 9
                                    anchors.verticalCenter: parent.verticalCenter
                                    width: 13
                                    height: 13
                                    source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/search-chalk.svg" : "../icons/search.svg")
                                }}
                                Text {{
                                    anchors.right: parent.right
                                    anchors.rightMargin: 8
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: "↵"
                                    color: overlayWin.mutedInk
                                    font.family: overlayWin.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                    MouseArea {{
                                        anchors.fill: parent
                                        anchors.margins: -4
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: overlayWin.launchKRunner(searchInput.text)
                                    }}
                                }}
                            }}

                            Text {{
                                text: "Esc"
                                color: overlayWin.mutedInk
                                font.family: overlayWin.monoFont
                                font.pixelSize: 10
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                                anchors.verticalCenter: parent.verticalCenter
                            }}

                            DeckBtn {{
                                width: 32
                                height: 32
                                radius: overlayWin.rCtrl
                                hoverLift: 1
                                shadowOffset: 2
                                borderWidth: 2
                                fillColor: closeMouse.pressed ? overlayWin.dangerPressColor : (closeMouse.containsMouse ? overlayWin.dangerLightTint : overlayWin.surfaceColor)
                                borderColor: closeMouse.containsMouse ? "#1C1B19" : overlayWin.frameColor
                                shadowColor: overlayWin.shadowHardColor
                                pressed: closeMouse.pressed
                                hovered: closeMouse.containsMouse
                                anchors.verticalCenter: parent.verticalCenter

                                SlabIcon {{
                                    anchors.centerIn: parent
                                    width: 14
                                    height: 14
                                    source: Qt.resolvedUrl((overlayWin.isDark && !closeMouse.containsMouse && !closeMouse.pressed) ? "../icons/close-chalk.svg" : "../icons/close.svg")
                                }}

                                MouseArea {{
                                    id: closeMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: overlayWin.closeHub()
                                }}
                            }}
                        }}
                    }}

                    Item {{
                        id: overviewCanvas
                        visible: overlayWin.activeTab === 0
                        opacity: overlayWin.activeTab === 0 ? 1.0 : 0.0
                        enabled: overlayWin.activeTab === 0
                        Behavior on opacity {{ NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                        x: 0
                        y: 48
                        width: 1004
                        height: 474
                        clip: false

                        ColumnLayout {{
                            id: leftDeckCol
                            x: 0
                            y: 0
                            width: 576
                            height: 474
                            spacing: 12
                            clip: false

                            RowLayout {{
                                id: topLeftRow
                                Layout.fillWidth: true
                                Layout.preferredHeight: 190
                                Layout.minimumHeight: 190
                                Layout.fillHeight: !overlayWin.modMedia
                                spacing: 12
                                clip: false

                                BentoCard {{
                                    id: clockCard
                                    Layout.preferredWidth: 214
                                    Layout.fillWidth: !overlayWin.modWeather
                                    Layout.fillHeight: true
                                    cardRadius: overlayWin.rCard
                                    cardShadow: overlayWin.cardShadow
                                    borderWidth: overlayWin.cardBorderW
                                    fillColor: overlayWin.surfaceColor
                                    borderColor: overlayWin.frameColor
                                    shadowColor: overlayWin.shadowHardColor
                                    coloredRibbon: true
                                    ribbonHeight: 30
                                    ribbonColor: overlayWin.marigoldColor
                                    hairlineColor: overlayWin.subtleRule

                                    ribbonContent: [
                                        RowLayout {{
                                            anchors.fill: parent
                                            spacing: 6
                                            Text {{
                                                Layout.fillWidth: true
                                                Layout.alignment: Qt.AlignVCenter
                                                elide: Text.ElideRight
                                                text: overlayWin.dateRibbon
                                                color: overlayWin.cInkOnAccent
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            Rectangle {{
                                                Layout.alignment: Qt.AlignVCenter
                                                Layout.preferredHeight: 20
                                                Layout.preferredWidth: Math.min(76, userBadgeTxt.implicitWidth + 12)
                                                radius: 5
                                                color: "#1C1B19"
                                                Text {{
                                                    id: userBadgeTxt
                                                    anchors.centerIn: parent
                                                    width: parent.width - 8
                                                    horizontalAlignment: Text.AlignHCenter
                                                    elide: Text.ElideRight
                                                    text: overlayWin.firstName(overlayWin.specFullName)
                                                    color: "#F4EFE6"
                                                    font.family: overlayWin.monoFont
                                                    font.pixelSize: 10
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                            }}
                                        }}
                                    ]

                                    bodyContent: [
                                        ColumnLayout {{
                                            anchors.fill: parent
                                            spacing: 0
                                            clip: false

                                            Item {{
                                                Layout.fillWidth: true
                                                Layout.fillHeight: true

                                                Row {{
                                                    anchors.centerIn: parent
                                                    spacing: 7

                                                    HubFlipTile {{
                                                        width: 82
                                                        height: 88
                                                        targetDigit: overlayWin.clockHH
                                                        tileBg: overlayWin.flipWellBg
                                                        tileBorder: overlayWin.flipWellBorder
                                                        tileInk: overlayWin.flipWellInk
                                                        tileShadow: overlayWin.shadowHardColor
                                                        tileFont: overlayWin.monoFont
                                                        tilePixelSize: 42
                                                        tileRadius: 14
                                                    }}

                                                    Column {{
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        spacing: 13
                                                        opacity: 1.0
                                                        SequentialAnimation on opacity {{
                                                            running: overlayWin.visible && overlayWin.activeTab === 0
                                                            loops: Animation.Infinite
                                                            NumberAnimation {{ from: 1.0; to: 0.32; duration: 1000; easing.type: Easing.InOutSine }}
                                                            NumberAnimation {{ from: 0.32; to: 1.0; duration: 1000; easing.type: Easing.InOutSine }}
                                                        }}
                                                        Rectangle {{ width: 8; height: 8; radius: 4; color: overlayWin.marigoldColor; border.width: 2; border.color: "#1C1B19" }}
                                                        Rectangle {{ width: 8; height: 8; radius: 4; color: overlayWin.marigoldColor; border.width: 2; border.color: "#1C1B19" }}
                                                    }}

                                                    HubFlipTile {{
                                                        width: 82
                                                        height: 88
                                                        targetDigit: overlayWin.clockMM
                                                        tileBg: overlayWin.flipWellBg
                                                        tileBorder: overlayWin.flipWellBorder
                                                        tileInk: overlayWin.flipWellInk
                                                        tileShadow: overlayWin.shadowHardColor
                                                        tileFont: overlayWin.monoFont
                                                        tilePixelSize: 42
                                                        tileRadius: 14
                                                    }}
                                                }}
                                            }}

                                            Rectangle {{
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 1
                                                color: overlayWin.subtleRule
                                            }}

                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 31
                                                Layout.leftMargin: 12
                                                Layout.rightMargin: 12
                                                spacing: 6

                                                Text {{
                                                    Layout.fillWidth: true
                                                    Layout.alignment: Qt.AlignVCenter
                                                    elide: Text.ElideRight
                                                    text: overlayWin.greetingText
                                                    color: overlayWin.inkColor
                                                    font.family: overlayWin.uiFont
                                                    font.pixelSize: 12
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                                Rectangle {{
                                                    Layout.alignment: Qt.AlignVCenter
                                                    Layout.preferredHeight: 19
                                                    Layout.preferredWidth: clkFmtTxt.implicitWidth + 12
                                                    radius: 4
                                                    color: overlayWin.wellBg
                                                    border.width: 1
                                                    border.color: overlayWin.wellBorder
                                                    Text {{
                                                        id: clkFmtTxt
                                                        anchors.centerIn: parent
                                                        text: overlayWin.cfgClock24 ? "24H" : ("12H " + overlayWin.clockAmPm)
                                                        color: overlayWin.mutedInk
                                                        font.family: overlayWin.monoFont
                                                        font.pixelSize: 9
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                }}
                                            }}
                                        }}
                                    ]
                                }}

                                BentoCard {{
                                    id: weatherCard
                                    visible: overlayWin.modWeather
                                    Layout.preferredWidth: 350
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    cardRadius: overlayWin.rCard
                                    cardShadow: overlayWin.cardShadow
                                    borderWidth: overlayWin.cardBorderW
                                    fillColor: overlayWin.surfaceColor
                                    borderColor: overlayWin.frameColor
                                    shadowColor: overlayWin.shadowHardColor
                                    coloredRibbon: true
                                    ribbonHeight: 30
                                    ribbonColor: overlayWin.skyColor
                                    hairlineColor: overlayWin.subtleRule

                                    ribbonContent: [
                                        RowLayout {{
                                            anchors.fill: parent
                                            spacing: 6
                                            clip: false

                                            Rectangle {{
                                                Layout.alignment: Qt.AlignVCenter
                                                Layout.preferredHeight: 20
                                                Layout.fillWidth: true
                                                radius: 4
                                                color: cityRibbonMouse.containsMouse ? Qt.rgba(0.11, 0.106, 0.098, 0.12) : "transparent"
                                                Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                                Row {{
                                                    anchors.left: parent.left
                                                    anchors.leftMargin: 3
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    spacing: 4
                                                    SlabIcon {{
                                                        width: 11
                                                        height: 11
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        source: Qt.resolvedUrl("../icons/pin.svg")
                                                    }}
                                                    Text {{
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        width: Math.min(implicitWidth, 230)
                                                        elide: Text.ElideRight
                                                        text: (overlayWin.wNeedsCity ? "SET CITY" : overlayWin.wCity).toUpperCase()
                                                        color: overlayWin.cInkOnAccent
                                                        font.family: overlayWin.monoFont
                                                        font.pixelSize: 10
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                }}
                                                MouseArea {{
                                                    id: cityRibbonMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: overlayWin.focusWeatherCitySettings()
                                                }}
                                            }}

                                            DeckBtn {{
                                                Layout.alignment: Qt.AlignVCenter
                                                Layout.preferredWidth: 34
                                                Layout.preferredHeight: 21
                                                radius: 5
                                                shadowOffset: 0
                                                hoverLift: 0
                                                borderWidth: 2
                                                fillColor: wUnitMouse.containsMouse ? "#33302B" : "#1C1B19"
                                                borderColor: "#1C1B19"
                                                shadowColor: "#1C1B19"
                                                pressed: wUnitMouse.pressed
                                                hovered: wUnitMouse.containsMouse
                                                Text {{
                                                    anchors.centerIn: parent
                                                    text: "°" + overlayWin.cfgTempUnit
                                                    color: "#F4EFE6"
                                                    font.family: overlayWin.monoFont
                                                    font.pixelSize: 10
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                                MouseArea {{
                                                    id: wUnitMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: overlayWin.setCfg("temp_unit", overlayWin.cfgTempUnit === "C" ? "F" : "C")
                                                }}
                                            }}
                                        }}
                                    ]

                                    bodyContent: [
                                        ColumnLayout {{
                                            anchors.fill: parent
                                            spacing: 0
                                            clip: false

                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 62
                                                Layout.leftMargin: 12
                                                Layout.rightMargin: 12
                                                Layout.topMargin: 6
                                                spacing: 10

                                                Rectangle {{
                                                    Layout.preferredWidth: Math.min(266, wHeroInner.implicitWidth + 12)
                                                    Layout.fillHeight: true
                                                    radius: 8
                                                    color: wTempMouse.containsMouse ? overlayWin.wellMidBg : "transparent"
                                                    Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                                    Row {{
                                                        id: wHeroInner
                                                        anchors.left: parent.left
                                                        anchors.leftMargin: 6
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        spacing: 10
                                                        Row {{
                                                            spacing: 2
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            Text {{
                                                                text: overlayWin.wTempValid ? overlayWin.formatTemp(overlayWin.wTemp).replace("°", "") : "--"
                                                                color: overlayWin.inkColor
                                                                font.family: overlayWin.monoFont
                                                                font.pixelSize: 34
                                                                font.weight: Font.Bold
                                                                font.hintingPreference: Font.PreferDefaultHinting
                                                                renderType: Text.NativeRendering
                                                            }}
                                                            Text {{
                                                                text: "°" + overlayWin.cfgTempUnit
                                                                color: overlayWin.mutedInk
                                                                font.family: overlayWin.monoFont
                                                                font.pixelSize: 13
                                                                font.weight: Font.Bold
                                                                font.hintingPreference: Font.PreferDefaultHinting
                                                                renderType: Text.NativeRendering
                                                                anchors.top: parent.top
                                                                anchors.topMargin: 6
                                                            }}
                                                        }}
                                                        Column {{
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            spacing: 2
                                                            Text {{
                                                                width: Math.min(implicitWidth, 148)
                                                                elide: Text.ElideRight
                                                                text: overlayWin.wCond
                                                                color: overlayWin.inkColor
                                                                font.family: overlayWin.uiFont
                                                                font.pixelSize: 12
                                                                font.weight: Font.DemiBold
                                                                font.hintingPreference: Font.PreferDefaultHinting
                                                                renderType: Text.NativeRendering
                                                            }}
                                                            Row {{
                                                                spacing: 4
                                                                SlabIcon {{
                                                                    width: 11
                                                                    height: 11
                                                                    anchors.verticalCenter: parent.verticalCenter
                                                                    opacity: 0.72
                                                                    source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/droplet-chalk.svg" : "../icons/droplet.svg")
                                                                }}
                                                                Text {{
                                                                    anchors.verticalCenter: parent.verticalCenter
                                                                    text: (overlayWin.wTempValid && overlayWin.wHum > 0) ? (overlayWin.wHum + "% humidity") : "--% humidity"
                                                                    color: overlayWin.mutedInk
                                                                    font.family: overlayWin.monoFont
                                                                    font.pixelSize: 10
                                                                    font.weight: Font.DemiBold
                                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                                    renderType: Text.NativeRendering
                                                                }}
                                                            }}
                                                        }}
                                                    }}
                                                    MouseArea {{
                                                        id: wTempMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: overlayWin.setCfg("temp_unit", overlayWin.cfgTempUnit === "C" ? "F" : "C")
                                                    }}
                                                }}

                                                Item {{ Layout.fillWidth: true }}

                                                Rectangle {{
                                                    Layout.preferredWidth: 46
                                                    Layout.preferredHeight: 46
                                                    radius: 12
                                                    color: overlayWin.skyColor
                                                    border.width: 2
                                                    border.color: "#1C1B19"
                                                    SlabIcon {{
                                                        anchors.centerIn: parent
                                                        width: 32
                                                        height: 32
                                                        source: Qt.resolvedUrl("../icons/weather-" + overlayWin.wIcon + ".svg")
                                                    }}
                                                }}
                                            }}

                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Layout.fillHeight: true
                                                Layout.preferredHeight: 68
                                                Layout.minimumHeight: 64
                                                Layout.leftMargin: 12
                                                Layout.rightMargin: 12
                                                Layout.topMargin: 4
                                                Layout.bottomMargin: 12
                                                spacing: 7
                                                clip: false

                                                Repeater {{
                                                    model: overlayWin.wHourly.slice(0, 4)
                                                    Rectangle {{
                                                        id: hrSlot
                                                        required property var modelData
                                                        readonly property bool isNow: Boolean(modelData.isNow)
                                                        Layout.fillWidth: true
                                                        Layout.fillHeight: true
                                                        radius: 9
                                                        color: isNow ? (overlayWin.isDark ? "#232B39" : "#E8F0FF") : (hrHover.hovered ? overlayWin.wellMidBg : overlayWin.wellBg)
                                                        border.width: isNow ? 2 : 1
                                                        border.color: isNow ? (overlayWin.isDark ? overlayWin.skyColor : "#1C1B19") : (hrHover.hovered ? overlayWin.frameColor : overlayWin.wellBorder)
                                                        Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                                        Behavior on border.color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                                        HoverHandler {{ id: hrHover }}
                                                        Column {{
                                                            anchors.centerIn: parent
                                                            spacing: 4
                                                            Text {{
                                                                anchors.horizontalCenter: parent.horizontalCenter
                                                                text: String(modelData.label || "")
                                                                color: isNow ? overlayWin.inkColor : overlayWin.mutedInk
                                                                font.family: overlayWin.monoFont
                                                                font.pixelSize: 9
                                                                font.weight: Font.Bold
                                                                font.hintingPreference: Font.PreferDefaultHinting
                                                                renderType: Text.NativeRendering
                                                            }}
                                                            SlabIcon {{
                                                                anchors.horizontalCenter: parent.horizontalCenter
                                                                width: 18
                                                                height: 18
                                                                source: Qt.resolvedUrl("../icons/weather-" + String(modelData.icon || "clear-day") + ".svg")
                                                            }}
                                                            Text {{
                                                                anchors.horizontalCenter: parent.horizontalCenter
                                                                text: overlayWin.formatTemp(modelData.temp)
                                                                color: (isNow || hrHover.hovered) ? overlayWin.inkColor : overlayWin.darkRibbonInk
                                                                font.family: overlayWin.monoFont
                                                                font.pixelSize: 12
                                                                font.weight: Font.Bold
                                                                font.hintingPreference: Font.PreferDefaultHinting
                                                                renderType: Text.NativeRendering
                                                            }}
                                                        }}
                                                        QQC2.ToolTip.visible: hrHover.hovered
                                                        QQC2.ToolTip.text: String(modelData.label || "") + " · " + overlayWin.formatTemp(modelData.temp) + (modelData.rain_pct !== null && modelData.rain_pct !== undefined ? (" · " + modelData.rain_pct + "% rain") : "")
                                                        QQC2.ToolTip.delay: 250
                                                    }}
                                                }}
                                            }}
                                        }}
                                    ]
                                }}
                            }}

                            Item {{
                                id: mediaCard
                                visible: overlayWin.modMedia
                                Layout.fillWidth: true
                                Layout.preferredHeight: 114
                                Layout.minimumHeight: 114
                                clip: false

                                Kirigami.ShadowedRectangle {{
                                    x: Math.round(overlayWin.cardShadow)
                                    y: Math.round(overlayWin.cardShadow)
                                    width: Math.round(parent.width - overlayWin.cardShadow)
                                    height: Math.round(parent.height - overlayWin.cardShadow)
                                    radius: overlayWin.rCard
                                    shadow.size: 0
                                    color: overlayWin.shadowHardColor
                                }}
                                Kirigami.ShadowedRectangle {{
                                    x: 0
                                    y: 0
                                    width: Math.round(parent.width - overlayWin.cardShadow)
                                    height: Math.round(parent.height - overlayWin.cardShadow)
                                    radius: overlayWin.rCard
                                    shadow.size: 0
                                    color: overlayWin.surfaceColor
                                    border.width: 0
                                    clip: false

                                    Kirigami.ShadowedRectangle {{
                                        id: obiSpine
                                        x: overlayWin.cardBorderW
                                        y: overlayWin.cardBorderW
                                        width: 24
                                        height: Math.max(0, parent.height - overlayWin.cardBorderW * 2)
                                        radius: 0
                                        corners.topLeftRadius: Math.max(0, overlayWin.rCard - overlayWin.cardBorderW)
                                        corners.bottomLeftRadius: Math.max(0, overlayWin.rCard - overlayWin.cardBorderW)
                                        corners.topRightRadius: 0
                                        corners.bottomRightRadius: 0
                                        shadow.size: 0
                                        color: overlayWin.mediaPlaying ? (obiHover.hovered ? overlayWin.lilacHoverTint : overlayWin.lilacColor) : (obiHover.hovered ? overlayWin.wellMidBg : overlayWin.wellBg)
                                        Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                        Rectangle {{
                                            anchors.right: parent.right
                                            anchors.top: parent.top
                                            anchors.bottom: parent.bottom
                                            width: overlayWin.mediaPlaying ? 2 : 1
                                            color: overlayWin.mediaPlaying ? "#1C1B19" : overlayWin.subtleRule
                                        }}
                                        Text {{
                                            anchors.centerIn: parent
                                            rotation: -90
                                            text: overlayWin.mediaPlaying ? "PLAYING" : "PAUSED"
                                            color: overlayWin.mediaPlaying ? "#1C1B19" : overlayWin.darkRibbonInk
                                            font.family: overlayWin.monoFont
                                            font.pixelSize: 9
                                            font.weight: Font.Bold
                                            font.letterSpacing: 1.2
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}
                                        HoverHandler {{ id: obiHover }}
                                        MouseArea {{
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: if (mprisLoader.item) mprisLoader.item.playPause()
                                        }}
                                    }}

                                    RowLayout {{
                                        anchors.fill: parent
                                        anchors.leftMargin: 37
                                        anchors.rightMargin: 15
                                        anchors.topMargin: 13
                                        anchors.bottomMargin: 13
                                        spacing: 15
                                        clip: false

                                        Item {{
                                            Layout.preferredWidth: 85
                                            Layout.preferredHeight: 85
                                            Layout.alignment: Qt.AlignVCenter

                                            Kirigami.ShadowedRectangle {{
                                                x: 2
                                                y: 2
                                                width: 82
                                                height: 82
                                                radius: 10
                                                shadow.size: 0
                                                color: overlayWin.shadowHardColor
                                            }}
                                            Kirigami.ShadowedRectangle {{
                                                x: 0
                                                y: 0
                                                width: 82
                                                height: 82
                                                radius: 10
                                                shadow.size: 0
                                                color: overlayWin.wellBg
                                                border.width: 2
                                                border.color: overlayWin.frameColor
                                                clip: true

                                                Item {{
                                                    id: vinylDisc
                                                    anchors.centerIn: parent
                                                    width: 70
                                                    height: 70
                                                    RotationAnimation on rotation {{
                                                        from: 0
                                                        to: 360
                                                        duration: 4500
                                                        loops: Animation.Infinite
                                                        running: overlayWin.isOpen && overlayWin.activeTab === 0 && overlayWin.mediaPlaying
                                                    }}
                                                    Rectangle {{
                                                        anchors.fill: parent
                                                        radius: 35
                                                        color: "#1C1B19"
                                                        border.width: 2
                                                        border.color: overlayWin.isDark ? "#46413A" : "#1C1B19"
                                                    }}
                                                    Rectangle {{ anchors.centerIn: parent; width: 60; height: 60; radius: 30; color: "transparent"; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.14) }}
                                                    Rectangle {{ anchors.centerIn: parent; width: 48; height: 48; radius: 24; color: "transparent"; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.14) }}
                                                    Rectangle {{
                                                        anchors.centerIn: parent
                                                        width: 28
                                                        height: 28
                                                        radius: 14
                                                        color: overlayWin.lilacColor
                                                        border.width: 2
                                                        border.color: "#1C1B19"
                                                        Image {{
                                                            id: hubArtImg
                                                            anchors.fill: parent
                                                            anchors.margins: 1
                                                            visible: false
                                                            source: overlayWin.mediaArtUrl
                                                            fillMode: Image.PreserveAspectCrop
                                                            smooth: true
                                                            layer.enabled: true
                                                            layer.smooth: true
                                                            layer.textureSize: Qt.size(Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))), Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))))
                                                        }}
                                                        Rectangle {{
                                                            id: hubArtMask
                                                            anchors.fill: parent
                                                            anchors.margins: 1
                                                            radius: 13
                                                            color: "#000000"
                                                            visible: false
                                                            layer.enabled: true
                                                            layer.smooth: true
                                                            layer.textureSize: Qt.size(Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))), Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))))
                                                        }}
                                                        MultiEffect {{
                                                            anchors.fill: parent
                                                            anchors.margins: 1
                                                            visible: overlayWin.mediaArtUrl.length > 0 && hubArtImg.status === Image.Ready
                                                            source: hubArtImg
                                                            maskSource: hubArtMask
                                                            maskEnabled: true
                                                            maskThresholdMin: 0.5
                                                            maskSpreadAtMin: 1.0
                                                        }}
                                                        Rectangle {{
                                                            anchors.centerIn: parent
                                                            width: 6
                                                            height: 6
                                                            radius: 3
                                                            color: overlayWin.wellBg
                                                            border.width: 1
                                                            border.color: "#1C1B19"
                                                        }}
                                                    }}
                                                }}

                                                SlabIcon {{
                                                    x: 50
                                                    y: 3
                                                    width: 28
                                                    height: 44
                                                    source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/tonearm-chalk.svg" : "../icons/tonearm.svg")
                                                    transform: Rotation {{
                                                        origin.x: 20
                                                        origin.y: 8
                                                        angle: overlayWin.mediaPlaying ? 7 : -22
                                                        Behavior on angle {{ NumberAnimation {{ duration: 320; easing.type: Easing.OutCubic }} }}
                                                    }}
                                                }}
                                            }}
                                        }}

                                        ColumnLayout {{
                                            Layout.fillWidth: true
                                            Layout.preferredHeight: 84
                                            Layout.alignment: Qt.AlignVCenter
                                            spacing: 0
                                            clip: false

                                            Column {{
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 34
                                                spacing: 1
                                                Text {{
                                                    width: parent.width
                                                    elide: Text.ElideRight
                                                    text: overlayWin.mediaTitle
                                                    color: overlayWin.inkColor
                                                    font.family: overlayWin.uiFont
                                                    font.pixelSize: 13
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                                Text {{
                                                    width: parent.width
                                                    elide: Text.ElideRight
                                                    text: overlayWin.mediaSubtitle
                                                    color: overlayWin.mutedInk
                                                    font.family: overlayWin.uiFont
                                                    font.pixelSize: 11
                                                    font.weight: Font.Medium
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                            }}

                                            Item {{
                                                id: waveScrubber
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 18
                                                HoverHandler {{ id: waveHover }}
                                                Canvas {{
                                                    id: hubWaveCanvas
                                                    anchors.fill: parent
                                                    property real wavePhase: 0.0
                                                    readonly property real displayProg: Math.max(0, Math.min(1, overlayWin.mediaProgress))
                                                    onDisplayProgChanged: requestPaint()
                                                    onWavePhaseChanged: requestPaint()
                                                    onWidthChanged: requestPaint()
                                                    onHeightChanged: requestPaint()
                                                    Timer {{
                                                        interval: 33
                                                        running: overlayWin.isOpen && overlayWin.activeTab === 0 && overlayWin.mediaPlaying
                                                        repeat: true
                                                        onTriggered: hubWaveCanvas.wavePhase = (hubWaveCanvas.wavePhase + 0.18) % (Math.PI * 2)
                                                    }}
                                                    onPaint: {{
                                                        var ctx = getContext("2d")
                                                        ctx.clearRect(0, 0, width, height)
                                                        var cy = height / 2
                                                        var pad = 2
                                                        var trackW = Math.max(10, width - pad * 2)
                                                        var splitX = pad + trackW * displayProg
                                                        ctx.strokeStyle = waveHover.hovered ? (overlayWin.isDark ? "rgba(244,239,230,0.42)" : "rgba(28,27,25,0.32)") : (overlayWin.isDark ? "rgba(244,239,230,0.22)" : "rgba(28,27,25,0.18)")
                                                        ctx.lineWidth = 2.5
                                                        ctx.lineCap = "round"
                                                        ctx.beginPath()
                                                        ctx.moveTo(splitX, cy)
                                                        ctx.lineTo(pad + trackW, cy)
                                                        ctx.stroke()
                                                        if (splitX > pad + 1) {{
                                                            ctx.strokeStyle = overlayWin.mediaPlaying ? overlayWin.marigoldColor : (overlayWin.isDark ? "#DDD5C6" : "#1C1B19")
                                                            ctx.lineWidth = 2.6
                                                            ctx.lineCap = "round"
                                                            ctx.lineJoin = "round"
                                                            ctx.beginPath()
                                                            var amp = overlayWin.mediaPlaying ? 3.0 : 2.0
                                                            var freq = 0.25
                                                            for (var px = pad; px <= splitX; px += 2) {{
                                                                var py = cy + Math.sin((px - pad) * freq - wavePhase) * amp
                                                                if (px === pad) ctx.moveTo(px, py)
                                                                else ctx.lineTo(px, py)
                                                            }}
                                                            ctx.stroke()
                                                        }}
                                                    }}
                                                    Connections {{
                                                        target: overlayWin
                                                        function onIsDarkChanged() {{ hubWaveCanvas.requestPaint() }}
                                                        function onMediaPlayingChanged() {{ hubWaveCanvas.requestPaint() }}
                                                    }}
                                                    Connections {{
                                                        target: waveHover
                                                        function onHoveredChanged() {{ hubWaveCanvas.requestPaint() }}
                                                    }}
                                                }}
                                                MouseArea {{
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onPressed: function(mouse) {{
                                                        if (mprisLoader.item && mprisLoader.item.seekRatio && width > 0) {{
                                                            mprisLoader.item.seekRatio(Math.max(0, Math.min(1, mouse.x / width)))
                                                        }}
                                                    }}
                                                    onPositionChanged: function(mouse) {{
                                                        if (pressed && mprisLoader.item && mprisLoader.item.seekRatio && width > 0) {{
                                                            mprisLoader.item.seekRatio(Math.max(0, Math.min(1, mouse.x / width)))
                                                        }}
                                                    }}
                                                }}
                                            }}

                                            Item {{ Layout.fillHeight: true }}

                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 30
                                                Layout.minimumHeight: 30
                                                spacing: 8
                                                clip: false

                                                Text {{
                                                    text: overlayWin.formatMicros(overlayWin.mediaPosMicros) + " / " + overlayWin.formatMicros(overlayWin.mediaLenMicros)
                                                    color: overlayWin.mutedInk
                                                    font.family: overlayWin.monoFont
                                                    font.pixelSize: 11
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                    Layout.alignment: Qt.AlignVCenter
                                                }}

                                                Item {{ Layout.fillWidth: true }}

                                                Row {{
                                                    Layout.alignment: Qt.AlignVCenter
                                                    Layout.rightMargin: -2
                                                    spacing: 6
                                                    clip: false

                                                    DeckBtn {{
                                                        width: 32
                                                        height: 30
                                                        radius: 7
                                                        shadowOffset: 2
                                                        hoverLift: 1
                                                        borderWidth: 2
                                                        fillColor: prevMouse.containsMouse ? overlayWin.tabHoverBg : overlayWin.wellBg
                                                        borderColor: overlayWin.frameColor
                                                        shadowColor: overlayWin.shadowHardColor
                                                        pressed: prevMouse.pressed
                                                        hovered: prevMouse.containsMouse
                                                        SlabIcon {{
                                                            anchors.centerIn: parent
                                                            width: 13
                                                            height: 13
                                                            source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/media-prev-chalk.svg" : "../icons/media-prev.svg")
                                                        }}
                                                        MouseArea {{
                                                            id: prevMouse
                                                            anchors.fill: parent
                                                            hoverEnabled: true
                                                            cursorShape: Qt.PointingHandCursor
                                                            onClicked: if (mprisLoader.item) mprisLoader.item.previous()
                                                        }}
                                                    }}

                                                    DeckBtn {{
                                                        width: 44
                                                        height: 30
                                                        radius: 7
                                                        shadowOffset: 2
                                                        hoverLift: 1
                                                        borderWidth: 2
                                                        fillColor: playMouse.containsMouse ? overlayWin.yellowHoverTint : overlayWin.marigoldColor
                                                        borderColor: "#1C1B19"
                                                        shadowColor: overlayWin.shadowHardColor
                                                        pressed: playMouse.pressed
                                                        hovered: playMouse.containsMouse
                                                        SlabIcon {{
                                                            anchors.centerIn: parent
                                                            width: 14
                                                            height: 14
                                                            source: Qt.resolvedUrl(overlayWin.mediaPlaying ? "../icons/media-pause.svg" : "../icons/media-play.svg")
                                                        }}
                                                        MouseArea {{
                                                            id: playMouse
                                                            anchors.fill: parent
                                                            hoverEnabled: true
                                                            cursorShape: Qt.PointingHandCursor
                                                            onClicked: if (mprisLoader.item) mprisLoader.item.playPause()
                                                        }}
                                                    }}

                                                    DeckBtn {{
                                                        width: 32
                                                        height: 30
                                                        radius: 7
                                                        shadowOffset: 2
                                                        hoverLift: 1
                                                        borderWidth: 2
                                                        fillColor: nextMouse.containsMouse ? overlayWin.tabHoverBg : overlayWin.wellBg
                                                        borderColor: overlayWin.frameColor
                                                        shadowColor: overlayWin.shadowHardColor
                                                        pressed: nextMouse.pressed
                                                        hovered: nextMouse.containsMouse
                                                        SlabIcon {{
                                                            anchors.centerIn: parent
                                                            width: 13
                                                            height: 13
                                                            source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/media-next-chalk.svg" : "../icons/media-next.svg")
                                                        }}
                                                        MouseArea {{
                                                            id: nextMouse
                                                            anchors.fill: parent
                                                            hoverEnabled: true
                                                            cursorShape: Qt.PointingHandCursor
                                                            onClicked: if (mprisLoader.item) mprisLoader.item.next()
                                                        }}
                                                    }}
                                                }}
                                            }}
                                        }}
                                    }}

                                    Kirigami.ShadowedRectangle {{
                                        anchors.fill: parent
                                        radius: overlayWin.rCard
                                        shadow.size: 0
                                        color: "transparent"
                                        border.width: overlayWin.cardBorderW
                                        border.color: overlayWin.frameColor
                                        z: 10
                                    }}
                                }}
                            }}

                            RowLayout {{
                                Layout.fillWidth: true
                                Layout.preferredHeight: 146
                                Layout.minimumHeight: 146
                                spacing: 12
                                clip: false

                                BentoCard {{
                                    id: focusTimerCard
                                    visible: overlayWin.modTimer
                                    Layout.preferredWidth: 282
                                    Layout.fillHeight: true
                                    cardRadius: overlayWin.rCard
                                    cardShadow: overlayWin.cardShadow
                                    borderWidth: overlayWin.cardBorderW
                                    fillColor: overlayWin.surfaceColor
                                    borderColor: overlayWin.frameColor
                                    shadowColor: overlayWin.shadowHardColor
                                    coloredRibbon: true
                                    ribbonHeight: 30
                                    ribbonColor: overlayWin.apricotColor
                                    hairlineColor: overlayWin.subtleRule

                                    ribbonContent: [
                                        RowLayout {{
                                            anchors.fill: parent
                                            spacing: 5
                                            clip: false
                                            Text {{
                                                Layout.alignment: Qt.AlignVCenter
                                                text: "FOCUS"
                                                color: overlayWin.cInkOnAccent
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.letterSpacing: 0.6
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            Item {{ Layout.fillWidth: true }}
                                            Row {{
                                                Layout.alignment: Qt.AlignVCenter
                                                spacing: -2
                                                clip: false
                                                Repeater {{
                                                    model: [5, 25, 45]
                                                    DeckBtn {{
                                                        required property int modelData
                                                        required property int index
                                                        width: 36
                                                        height: 21
                                                        radius: 4
                                                        topLeftRadius: index === 0 ? 4 : 0
                                                        bottomLeftRadius: index === 0 ? 4 : 0
                                                        topRightRadius: index === 2 ? 4 : 0
                                                        bottomRightRadius: index === 2 ? 4 : 0
                                                        shadowOffset: 0
                                                        hoverLift: 0
                                                        borderWidth: 2
                                                        z: tmPresetMouse.containsMouse ? 5 : (overlayWin.timerPresetMin === modelData ? 3 : 1)
                                                        fillColor: overlayWin.timerPresetMin === modelData ? "#1C1B19" : (tmPresetMouse.containsMouse ? overlayWin.yellowHoverTint : overlayWin.ribbonPillIdleBg)
                                                        borderColor: "#1C1B19"
                                                        shadowColor: "#1C1B19"
                                                        pressed: tmPresetMouse.pressed
                                                        hovered: tmPresetMouse.containsMouse
                                                        Text {{
                                                            anchors.centerIn: parent
                                                            text: modelData + "m"
                                                            color: overlayWin.timerPresetMin === modelData ? "#F4EFE6" : (tmPresetMouse.containsMouse ? "#1C1B19" : overlayWin.ribbonPillIdleInk)
                                                            font.family: overlayWin.monoFont
                                                            font.pixelSize: 9
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                        }}
                                                        MouseArea {{
                                                            id: tmPresetMouse
                                                            anchors.fill: parent
                                                            hoverEnabled: true
                                                            cursorShape: Qt.PointingHandCursor
                                                            onClicked: timerDs.connectSource("python3 " + overlayWin.shellQuote(overlayWin.timerScript) + " set-preset " + modelData)
                                                        }}
                                                    }}
                                                }}
                                            }}
                                        }}
                                    ]

                                    bodyContent: [
                                        ColumnLayout {{
                                            anchors.fill: parent
                                            anchors.leftMargin: 12
                                            anchors.rightMargin: 12
                                            anchors.topMargin: 8
                                            anchors.bottomMargin: 8
                                            spacing: 6
                                            clip: false

                                            Rectangle {{
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 46
                                                radius: 8
                                                color: overlayWin.wellBg
                                                border.width: 1
                                                border.color: overlayWin.wellBorder

                                                Canvas {{
                                                    id: lcdDotsCanvas
                                                    anchors.fill: parent
                                                    anchors.margins: 4
                                                    enabled: false
                                                    onPaint: {{
                                                        var ctx = getContext("2d")
                                                        ctx.reset()
                                                        ctx.fillStyle = overlayWin.isDark ? "rgba(244,239,230,0.05)" : "rgba(28,27,25,0.04)"
                                                        for (var dy = 2; dy < height; dy += 8) {{
                                                            for (var dx = 2; dx < width; dx += 8) {{
                                                                ctx.fillRect(dx, dy, 1, 1)
                                                            }}
                                                        }}
                                                    }}
                                                    Connections {{
                                                        target: overlayWin
                                                        function onIsDarkChanged() {{ lcdDotsCanvas.requestPaint() }}
                                                    }}
                                                }}

                                                Row {{
                                                    anchors.right: parent.right
                                                    anchors.rightMargin: 8
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    spacing: 4
                                                    Rectangle {{
                                                        width: 5
                                                        height: 5
                                                        radius: 2.5
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        color: overlayWin.timerRunning ? overlayWin.mintColor : overlayWin.apricotColor
                                                        SequentialAnimation on opacity {{
                                                            running: overlayWin.visible && overlayWin.timerRunning
                                                            loops: Animation.Infinite
                                                            NumberAnimation {{ from: 1.0; to: 0.25; duration: 650 }}
                                                            NumberAnimation {{ from: 0.25; to: 1.0; duration: 650 }}
                                                        }}
                                                    }}
                                                    Text {{
                                                        text: overlayWin.timerRunning ? "ACTIVE" : "READY"
                                                        color: overlayWin.mutedInk
                                                        font.family: overlayWin.monoFont
                                                        font.pixelSize: 9
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                }}

                                                Text {{
                                                    anchors.left: parent.left
                                                    anchors.leftMargin: 12
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    text: overlayWin.formatTimerSec(overlayWin.timerDisplaySec)
                                                    color: overlayWin.inkColor
                                                    font.family: overlayWin.monoFont
                                                    font.pixelSize: 32
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                            }}

                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 7
                                                spacing: 4
                                                Repeater {{
                                                    model: 8
                                                    Rectangle {{
                                                        required property int index
                                                        readonly property real prog: overlayWin.timerTotalSec > 0 ? Math.max(0, Math.min(1, overlayWin.timerDisplaySec / overlayWin.timerTotalSec)) : 0
                                                        readonly property int litCount: Math.ceil(prog * 8)
                                                        Layout.fillWidth: true
                                                        Layout.preferredHeight: 7
                                                        radius: 3.5
                                                        color: index < litCount ? (overlayWin.timerRunning ? overlayWin.mintColor : overlayWin.apricotColor) : overlayWin.trackBg
                                                        Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                                    }}
                                                }}
                                            }}

                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 31
                                                spacing: 7
                                                clip: false

                                                DeckBtn {{
                                                    Layout.fillWidth: true
                                                    Layout.preferredHeight: 31
                                                    radius: 8
                                                    shadowOffset: 2
                                                    hoverLift: 0
                                                    borderWidth: 2
                                                    fillColor: overlayWin.timerRunning ? (tmStartMouse.containsMouse ? overlayWin.coralHoverTint : overlayWin.coralColor) : (tmStartMouse.containsMouse ? overlayWin.mintHoverTint : overlayWin.mintColor)
                                                    borderColor: "#1C1B19"
                                                    shadowColor: overlayWin.shadowHardColor
                                                    pressed: tmStartMouse.pressed
                                                    hovered: tmStartMouse.containsMouse
                                                    Text {{
                                                        anchors.centerIn: parent
                                                        text: overlayWin.timerRunning ? "Pause" : "Start Focus"
                                                        color: overlayWin.cInkOnAccent
                                                        font.family: overlayWin.uiFont
                                                        font.pixelSize: 12
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                    MouseArea {{
                                                        id: tmStartMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: {{
                                                            var cmd = overlayWin.timerRunning ? "pause-tmr" : "start-tmr"
                                                            timerDs.connectSource("python3 " + overlayWin.shellQuote(overlayWin.timerScript) + " " + cmd)
                                                        }}
                                                    }}
                                                }}

                                                DeckBtn {{
                                                    Layout.preferredWidth: 34
                                                    Layout.preferredHeight: 31
                                                    radius: 8
                                                    shadowOffset: 2
                                                    hoverLift: 0
                                                    borderWidth: 2
                                                    fillColor: tmResetMouse.containsMouse ? overlayWin.tabHoverBg : overlayWin.wellBg
                                                    borderColor: overlayWin.frameColor
                                                    shadowColor: overlayWin.shadowHardColor
                                                    pressed: tmResetMouse.pressed
                                                    hovered: tmResetMouse.containsMouse
                                                    SlabIcon {{
                                                        anchors.centerIn: parent
                                                        width: 14
                                                        height: 14
                                                        source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/refresh-chalk.svg" : "../icons/refresh.svg")
                                                    }}
                                                    MouseArea {{
                                                        id: tmResetMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: timerDs.connectSource("python3 " + overlayWin.shellQuote(overlayWin.timerScript) + " reset-tmr")
                                                    }}
                                                }}
                                            }}
                                        }}
                                    ]
                                }}

                                BentoCard {{
                                    id: controlsCard
                                    Layout.preferredWidth: 282
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    cardRadius: overlayWin.rCard
                                    cardShadow: overlayWin.cardShadow
                                    borderWidth: overlayWin.cardBorderW
                                    fillColor: overlayWin.surfaceColor
                                    borderColor: overlayWin.frameColor
                                    shadowColor: overlayWin.shadowHardColor
                                    coloredRibbon: false
                                    ribbonHeight: 28
                                    ribbonColor: overlayWin.ribbonNeutralBg
                                    hairlineColor: overlayWin.subtleRule

                                    ribbonContent: [
                                        RowLayout {{
                                            anchors.fill: parent
                                            spacing: 5
                                            SlabIcon {{
                                                Layout.alignment: Qt.AlignVCenter
                                                width: 12
                                                height: 12
                                                source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/tab-settings-chalk.svg" : "../icons/tab-settings.svg")
                                            }}
                                            Text {{
                                                Layout.alignment: Qt.AlignVCenter
                                                text: "CONTROLS"
                                                color: overlayWin.darkRibbonInk
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.letterSpacing: 0.6
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            Item {{ Layout.fillWidth: true }}
                                            Rectangle {{
                                                Layout.alignment: Qt.AlignVCenter
                                                Layout.preferredHeight: 19
                                                Layout.preferredWidth: ctrlStatusTxt.implicitWidth + 12
                                                radius: 4
                                                color: overlayWin.dndOn ? overlayWin.coralColor : overlayWin.wellBg
                                                border.width: overlayWin.dndOn ? 2 : 1
                                                border.color: overlayWin.dndOn ? "#1C1B19" : overlayWin.wellBorder
                                                Text {{
                                                    id: ctrlStatusTxt
                                                    anchors.centerIn: parent
                                                    text: overlayWin.dndOn ? "QUIET" : "READY"
                                                    color: overlayWin.dndOn ? "#1C1B19" : overlayWin.darkRibbonInk
                                                    font.family: overlayWin.monoFont
                                                    font.pixelSize: 9
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                            }}
                                        }}
                                    ]

                                    bodyContent: [
                                        ColumnLayout {{
                                            anchors.fill: parent
                                            anchors.leftMargin: 10
                                            anchors.rightMargin: 10
                                            anchors.topMargin: 7
                                            anchors.bottomMargin: 7
                                            spacing: 6
                                            clip: false

                                            GridLayout {{
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 54
                                                columns: 2
                                                rowSpacing: 5
                                                columnSpacing: 6
                                                clip: false

                                                DeckBtn {{
                                                    Layout.fillWidth: true
                                                    Layout.fillHeight: true
                                                    radius: 7
                                                    shadowOffset: 0
                                                    hoverLift: 0
                                                    borderWidth: 2
                                                    fillColor: overlayWin.isDark ? (actThemeMouse.containsMouse ? overlayWin.lilacHoverTint : overlayWin.lilacColor) : (actThemeMouse.containsMouse ? overlayWin.yellowHoverTint : overlayWin.marigoldColor)
                                                    borderColor: "#1C1B19"
                                                    shadowColor: overlayWin.shadowHardColor
                                                    pressed: actThemeMouse.pressed
                                                    hovered: actThemeMouse.containsMouse
                                                    Row {{
                                                        anchors.centerIn: parent
                                                        spacing: 5
                                                        SlabIcon {{
                                                            width: 13
                                                            height: 13
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/theme-moon-toggle.svg" : "../icons/theme-sun-toggle.svg")
                                                        }}
                                                        Text {{
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            text: overlayWin.isDark ? "Dark" : "Light"
                                                            color: overlayWin.cInkOnAccent
                                                            font.family: overlayWin.uiFont
                                                            font.pixelSize: 11
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                        }}
                                                    }}
                                                    MouseArea {{
                                                        id: actThemeMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: {{
                                                            if (!overlayWin.themeSwitching) {{
                                                                overlayWin.themeSwitching = true
                                                                themeModeDs.connectSource(overlayWin.themeModeCmd())
                                                                themeSwitchResetTimer.restart()
                                                            }}
                                                        }}
                                                    }}
                                                }}

                                                DeckBtn {{
                                                    Layout.fillWidth: true
                                                    Layout.fillHeight: true
                                                    radius: 7
                                                    shadowOffset: 0
                                                    hoverLift: 0
                                                    borderWidth: 2
                                                    fillColor: overlayWin.dndOn ? (actDndMouse.containsMouse ? overlayWin.coralHoverTint : overlayWin.coralColor) : (actDndMouse.containsMouse ? overlayWin.tabHoverBg : overlayWin.wellBg)
                                                    borderColor: overlayWin.dndOn ? "#1C1B19" : overlayWin.frameColor
                                                    shadowColor: overlayWin.shadowHardColor
                                                    pressed: actDndMouse.pressed
                                                    hovered: actDndMouse.containsMouse
                                                    Row {{
                                                        anchors.centerIn: parent
                                                        spacing: 5
                                                        SlabIcon {{
                                                            width: 13
                                                            height: 13
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            source: Qt.resolvedUrl(overlayWin.dndOn ? "../icons/dnd-on.svg" : (overlayWin.isDark ? "../icons/dnd-off-chalk.svg" : "../icons/dnd-off.svg"))
                                                        }}
                                                        Text {{
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            text: overlayWin.dndOn ? "DND On" : "DND"
                                                            color: overlayWin.dndOn ? overlayWin.cInkOnAccent : overlayWin.inkColor
                                                            font.family: overlayWin.uiFont
                                                            font.pixelSize: 11
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                        }}
                                                    }}
                                                    MouseArea {{
                                                        id: actDndMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: if (dndLoader.item) dndLoader.item.toggleDnd()
                                                    }}
                                                }}

                                                DeckBtn {{
                                                    Layout.fillWidth: true
                                                    Layout.fillHeight: true
                                                    radius: 7
                                                    shadowOffset: 0
                                                    hoverLift: 0
                                                    borderWidth: 2
                                                    fillColor: actShotMouse.containsMouse ? overlayWin.tabHoverBg : overlayWin.wellBg
                                                    borderColor: overlayWin.frameColor
                                                    shadowColor: overlayWin.shadowHardColor
                                                    pressed: actShotMouse.pressed
                                                    hovered: actShotMouse.containsMouse
                                                    Row {{
                                                        anchors.centerIn: parent
                                                        spacing: 5
                                                        SlabIcon {{
                                                            width: 13
                                                            height: 13
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/screenshot-chalk.svg" : "../icons/screenshot.svg")
                                                        }}
                                                        Text {{
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            text: "Shot"
                                                            color: overlayWin.inkColor
                                                            font.family: overlayWin.uiFont
                                                            font.pixelSize: 11
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                        }}
                                                    }}
                                                    MouseArea {{
                                                        id: actShotMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: if (overlayWin.hubRoot) overlayWin.hubRoot.triggerScreenshot()
                                                    }}
                                                }}

                                                DeckBtn {{
                                                    Layout.fillWidth: true
                                                    Layout.fillHeight: true
                                                    radius: 7
                                                    shadowOffset: 0
                                                    hoverLift: 0
                                                    borderWidth: 2
                                                    fillColor: actLockMouse.containsMouse ? overlayWin.coralHoverTint : overlayWin.wellBg
                                                    borderColor: actLockMouse.containsMouse ? "#1C1B19" : overlayWin.frameColor
                                                    shadowColor: overlayWin.shadowHardColor
                                                    pressed: actLockMouse.pressed
                                                    hovered: actLockMouse.containsMouse
                                                    Row {{
                                                        anchors.centerIn: parent
                                                        spacing: 5
                                                        SlabIcon {{
                                                            width: 13
                                                            height: 13
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            source: Qt.resolvedUrl((overlayWin.isDark && !actLockMouse.containsMouse) ? "../icons/lock-chalk.svg" : "../icons/lock.svg")
                                                        }}
                                                        Text {{
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            text: "Lock"
                                                            color: actLockMouse.containsMouse ? overlayWin.cInkOnAccent : overlayWin.inkColor
                                                            font.family: overlayWin.uiFont
                                                            font.pixelSize: 11
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                        }}
                                                    }}
                                                    MouseArea {{
                                                        id: actLockMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: if (overlayWin.hubRoot) overlayWin.hubRoot.triggerLockScreen()
                                                    }}
                                                }}
                                            }}

                                            Rectangle {{
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 1
                                                color: overlayWin.subtleRule
                                            }}

                                            ColumnLayout {{
                                                Layout.fillWidth: true
                                                Layout.fillHeight: true
                                                spacing: 3
                                                clip: false

                                                RowLayout {{
                                                    Layout.fillWidth: true
                                                    Layout.preferredHeight: 16
                                                    spacing: 6
                                                    Text {{
                                                        Layout.preferredWidth: 28
                                                        Layout.alignment: Qt.AlignVCenter
                                                        text: "VOL"
                                                        color: overlayWin.darkRibbonInk
                                                        font.family: overlayWin.monoFont
                                                        font.pixelSize: 10
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                        MouseArea {{
                                                            anchors.fill: parent
                                                            hoverEnabled: true
                                                            cursorShape: Qt.PointingHandCursor
                                                            onClicked: if (volLoader.item) volLoader.item.toggleMute()
                                                        }}
                                                    }}
                                                    Item {{
                                                        id: volTrackItem
                                                        Layout.fillWidth: true
                                                        Layout.preferredHeight: 16
                                                        opacity: overlayWin.volAvailable ? 1.0 : 0.45
                                                        HoverHandler {{ id: volHover }}
                                                        Rectangle {{
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            width: parent.width
                                                            height: 11
                                                            radius: 5.5
                                                            color: overlayWin.isDark ? "#171614" : "#EAE2D3"
                                                            border.width: 2
                                                            border.color: overlayWin.frameColor
                                                            Rectangle {{
                                                                x: 2
                                                                y: 2
                                                                width: overlayWin.volMuted ? 0 : Math.max(6, Math.round((parent.width - 4) * Math.min(1, overlayWin.volPct / 100.0)))
                                                                height: 7
                                                                radius: 3.5
                                                                color: overlayWin.volMuted ? overlayWin.mutedInk : (volHover.hovered ? overlayWin.skyHoverTint : overlayWin.skyColor)
                                                                Behavior on width {{
                                                                    enabled: !volSliderMouse.dragging
                                                                    NumberAnimation {{ duration: 120; easing.type: Easing.OutCubic }}
                                                                }}
                                                                Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                                            }}
                                                        }}
                                                        MouseArea {{
                                                            id: volSliderMouse
                                                            readonly property bool dragging: pressed
                                                            anchors.fill: parent
                                                            enabled: overlayWin.volAvailable
                                                            hoverEnabled: true
                                                            cursorShape: Qt.PointingHandCursor
                                                            function applyVol(mx) {{
                                                                if (volLoader.item && width > 0) {{
                                                                    volLoader.item.setVolumePercent(Math.max(0, Math.min(100, Math.round((mx / width) * 100))))
                                                                }}
                                                            }}
                                                            onPressed: function(mouse) {{ applyVol(mouse.x) }}
                                                            onPositionChanged: function(mouse) {{ if (pressed) applyVol(mouse.x) }}
                                                        }}
                                                    }}
                                                    Text {{
                                                        Layout.preferredWidth: 32
                                                        Layout.alignment: Qt.AlignVCenter
                                                        horizontalAlignment: Text.AlignRight
                                                        text: overlayWin.volAvailable ? (overlayWin.volMuted ? "M" : (overlayWin.volPct + "%")) : "--"
                                                        color: overlayWin.inkColor
                                                        font.family: overlayWin.monoFont
                                                        font.pixelSize: 10
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                }}

                                                RowLayout {{
                                                    Layout.fillWidth: true
                                                    Layout.preferredHeight: 16
                                                    spacing: 6
                                                    opacity: overlayWin.briAvailable ? 1.0 : 0.42
                                                    Text {{
                                                        Layout.preferredWidth: 28
                                                        Layout.alignment: Qt.AlignVCenter
                                                        text: "BRI"
                                                        color: overlayWin.darkRibbonInk
                                                        font.family: overlayWin.monoFont
                                                        font.pixelSize: 10
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                    Item {{
                                                        id: briTrackItem
                                                        Layout.fillWidth: true
                                                        Layout.preferredHeight: 16
                                                        HoverHandler {{ id: briHover }}
                                                        Rectangle {{
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            width: parent.width
                                                            height: 11
                                                            radius: 5.5
                                                            color: overlayWin.isDark ? "#171614" : "#EAE2D3"
                                                            border.width: 2
                                                            border.color: overlayWin.frameColor
                                                            Rectangle {{
                                                                x: 2
                                                                y: 2
                                                                width: overlayWin.briAvailable ? Math.max(6, Math.round((parent.width - 4) * Math.min(1, overlayWin.briPct / 100.0))) : 0
                                                                height: 7
                                                                radius: 3.5
                                                                color: briHover.hovered ? overlayWin.yellowHoverTint : overlayWin.marigoldColor
                                                                Behavior on width {{
                                                                    enabled: !briSliderMouse.dragging
                                                                    NumberAnimation {{ duration: 120; easing.type: Easing.OutCubic }}
                                                                }}
                                                                Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                                            }}
                                                        }}
                                                        MouseArea {{
                                                            id: briSliderMouse
                                                            readonly property bool dragging: pressed
                                                            anchors.fill: parent
                                                            enabled: overlayWin.briAvailable
                                                            hoverEnabled: true
                                                            cursorShape: overlayWin.briAvailable ? Qt.PointingHandCursor : Qt.ArrowCursor
                                                            function applyBri(mx) {{
                                                                if (dispLoader.item && overlayWin.briAvailable && width > 0) {{
                                                                    dispLoader.item.setBrightnessPercent(Math.max(5, Math.min(100, Math.round((mx / width) * 100))))
                                                                }}
                                                            }}
                                                            onPressed: function(mouse) {{ applyBri(mouse.x) }}
                                                            onPositionChanged: function(mouse) {{ if (pressed) applyBri(mouse.x) }}
                                                        }}
                                                        QQC2.ToolTip.visible: !overlayWin.briAvailable && briHover.hovered
                                                        QQC2.ToolTip.text: "No controllable backlight detected"
                                                        QQC2.ToolTip.delay: 250
                                                    }}
                                                    Text {{
                                                        Layout.preferredWidth: 32
                                                        Layout.alignment: Qt.AlignVCenter
                                                        horizontalAlignment: Text.AlignRight
                                                        text: overlayWin.briAvailable ? (overlayWin.briPct + "%") : "N/A"
                                                        color: overlayWin.inkColor
                                                        font.family: overlayWin.monoFont
                                                        font.pixelSize: 10
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                }}
                                            }}
                                        }}
                                    ]
                                }}
                            }}
                        }}

                        ColumnLayout {{
                            id: rightDeckCol
                            x: 588
                            y: 0
                            width: 416
                            height: 474
                            spacing: 12
                            clip: false

                            RowLayout {{
                                id: topRightRow
                                visible: overlayWin.modLinks || overlayWin.modSystem
                                Layout.fillWidth: true
                                Layout.preferredHeight: 146
                                Layout.minimumHeight: 146
                                Layout.fillHeight: !overlayWin.modToday
                                spacing: 12
                                clip: false

                                BentoCard {{
                                    id: linksCard
                                    visible: overlayWin.modLinks
                                    Layout.preferredWidth: 158
                                    Layout.fillWidth: !overlayWin.modSystem
                                    Layout.fillHeight: true
                                    cardRadius: overlayWin.rCard
                                    cardShadow: overlayWin.cardShadow
                                    borderWidth: overlayWin.cardBorderW
                                    fillColor: overlayWin.surfaceColor
                                    borderColor: overlayWin.frameColor
                                    shadowColor: overlayWin.shadowHardColor
                                    coloredRibbon: false
                                    ribbonHeight: 28
                                    ribbonColor: overlayWin.ribbonNeutralBg
                                    hairlineColor: overlayWin.subtleRule

                                    ribbonContent: [
                                        RowLayout {{
                                            anchors.fill: parent
                                            spacing: 5
                                            SlabIcon {{
                                                Layout.alignment: Qt.AlignVCenter
                                                width: 12
                                                height: 12
                                                source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/link-fedora-chalk.svg" : "../icons/link-fedora.svg")
                                            }}
                                            Text {{
                                                Layout.alignment: Qt.AlignVCenter
                                                text: "LINKS"
                                                color: overlayWin.darkRibbonInk
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.letterSpacing: 0.6
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            Item {{ Layout.fillWidth: true }}
                                            Text {{
                                                Layout.alignment: Qt.AlignVCenter
                                                text: "Edit →"
                                                color: editLinksMouse.containsMouse ? (overlayWin.isDark ? overlayWin.marigoldColor : "#1C1B19") : overlayWin.darkRibbonInk
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                                Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                                MouseArea {{
                                                    id: editLinksMouse
                                                    anchors.fill: parent
                                                    anchors.margins: -5
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: overlayWin.activeTab = 2
                                                }}
                                            }}
                                        }}
                                    ]

                                    bodyContent: [
                                        Item {{
                                            anchors.fill: parent
                                            Grid {{
                                                readonly property bool manyLinks: overlayWin.quickLinks.length >= 7
                                                readonly property int cols: manyLinks ? 4 : 3
                                                readonly property int tileW: manyLinks ? 32 : 42
                                                readonly property int tileH: manyLinks ? 36 : 42
                                                anchors.centerIn: parent
                                                columns: cols
                                                rowSpacing: manyLinks ? 8 : 8
                                                columnSpacing: manyLinks ? 4 : 6

                                                Repeater {{
                                                    model: overlayWin.quickLinks
                                                    DeckBtn {{
                                                        id: linkBtn
                                                        required property var modelData
                                                        readonly property bool manyLinks: overlayWin.quickLinks.length >= 7
                                                        width: parent.tileW
                                                        height: parent.tileH
                                                        radius: manyLinks ? 8 : 10
                                                        shadowOffset: 0
                                                        hoverLift: 0
                                                        borderWidth: 2
                                                        fillColor: linkMouse.containsMouse ? overlayWin.accentHoverHex(modelData.color) : overlayWin.accentHex(modelData.color)
                                                        borderColor: "#1C1B19"
                                                        shadowColor: overlayWin.shadowHardColor
                                                        pressed: linkMouse.pressed
                                                        hovered: linkMouse.containsMouse

                                                        SlabIcon {{
                                                            anchors.centerIn: parent
                                                            width: linkBtn.manyLinks ? 16 : 20
                                                            height: linkBtn.manyLinks ? 16 : 20
                                                            source: Qt.resolvedUrl(overlayWin.linkIconFile(modelData.icon))
                                                        }}
                                                        QQC2.ToolTip.visible: linkMouse.containsMouse
                                                        QQC2.ToolTip.text: String(modelData.label || "")
                                                        QQC2.ToolTip.delay: 200
                                                        MouseArea {{
                                                            id: linkMouse
                                                            anchors.fill: parent
                                                            hoverEnabled: true
                                                            cursorShape: Qt.PointingHandCursor
                                                            onClicked: overlayWin.openQuickLink(String(modelData.url || ""))
                                                        }}
                                                    }}
                                                }}
                                            }}
                                        }}
                                    ]
                                }}

                                BentoCard {{
                                    id: systemCard
                                    visible: overlayWin.modSystem
                                    Layout.preferredWidth: 246
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    cardRadius: overlayWin.rCard
                                    cardShadow: overlayWin.cardShadow
                                    borderWidth: overlayWin.cardBorderW
                                    fillColor: overlayWin.surfaceColor
                                    borderColor: overlayWin.frameColor
                                    shadowColor: overlayWin.shadowHardColor
                                    coloredRibbon: false
                                    ribbonHeight: 28
                                    ribbonColor: overlayWin.ribbonNeutralBg
                                    hairlineColor: overlayWin.subtleRule

                                    ribbonContent: [
                                        RowLayout {{
                                            anchors.fill: parent
                                            spacing: 5
                                            SlabIcon {{
                                                Layout.alignment: Qt.AlignVCenter
                                                width: 12
                                                height: 12
                                                source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/meter-cpu-chalk.svg" : "../icons/meter-cpu.svg")
                                            }}
                                            Text {{
                                                Layout.alignment: Qt.AlignVCenter
                                                text: "SYSTEM"
                                                color: overlayWin.darkRibbonInk
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.letterSpacing: 0.6
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            Item {{ Layout.fillWidth: true }}
                                            DeckBtn {{
                                                Layout.alignment: Qt.AlignVCenter
                                                Layout.preferredWidth: Math.max(66, updChipTxt.implicitWidth + 14)
                                                Layout.preferredHeight: 20
                                                radius: 5
                                                shadowOffset: 0
                                                hoverLift: 0
                                                borderWidth: 2
                                                fillColor: overlayWin.updatesCount > 0 ? (updChipMouse.containsMouse ? overlayWin.yellowHoverTint : overlayWin.marigoldColor) : (updChipMouse.containsMouse ? overlayWin.tabHoverBg : overlayWin.wellBg)
                                                borderColor: overlayWin.updatesCount > 0 ? "#1C1B19" : overlayWin.frameColor
                                                shadowColor: overlayWin.shadowHardColor
                                                pressed: updChipMouse.pressed
                                                hovered: updChipMouse.containsMouse
                                                Text {{
                                                    id: updChipTxt
                                                    anchors.centerIn: parent
                                                    text: overlayWin.updatesCount > 0 ? (overlayWin.updatesCount + " upd") : "0 upd"
                                                    color: overlayWin.updatesCount > 0 ? overlayWin.cInkOnAccent : overlayWin.inkColor
                                                    font.family: overlayWin.monoFont
                                                    font.pixelSize: 9
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                                MouseArea {{
                                                    id: updChipMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: overlayWin.launchAppCmd("nohup plasma-discover --mode update >/dev/null 2>&1 &")
                                                }}
                                            }}
                                        }}
                                    ]

                                    bodyContent: [
                                        ColumnLayout {{
                                            anchors.fill: parent
                                            anchors.leftMargin: 10
                                            anchors.rightMargin: 10
                                            anchors.topMargin: 9
                                            anchors.bottomMargin: 9
                                            spacing: 8

                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Layout.fillHeight: true
                                                spacing: 7
                                                HoverHandler {{ id: cpuTileHover }}
                                                Rectangle {{
                                                    Layout.preferredWidth: 24
                                                    Layout.preferredHeight: 24
                                                    radius: 6
                                                    color: overlayWin.coralColor
                                                    border.width: 2
                                                    border.color: "#1C1B19"
                                                    SlabIcon {{ anchors.centerIn: parent; width: 13; height: 13; source: Qt.resolvedUrl("../icons/meter-cpu.svg") }}
                                                }}
                                                ColumnLayout {{
                                                    Layout.fillWidth: true
                                                    spacing: 3
                                                    RowLayout {{
                                                        Layout.fillWidth: true
                                                        spacing: 4
                                                        Text {{
                                                            text: "CPU"
                                                            color: overlayWin.darkRibbonInk
                                                            font.family: overlayWin.monoFont
                                                            font.pixelSize: 10
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                        }}
                                                        Text {{
                                                            Layout.fillWidth: true
                                                            elide: Text.ElideRight
                                                            text: overlayWin.cpuTempC !== null ? (overlayWin.cpuTempC + "°C") : ""
                                                            color: overlayWin.mutedInk
                                                            font.family: overlayWin.monoFont
                                                            font.pixelSize: 9
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                        }}
                                                        Text {{
                                                            text: overlayWin.cpuPct + "%"
                                                            color: overlayWin.inkColor
                                                            font.family: overlayWin.monoFont
                                                            font.pixelSize: 11
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                        }}
                                                    }}
                                                    Rectangle {{
                                                        Layout.fillWidth: true
                                                        Layout.preferredHeight: 7
                                                        radius: 3.5
                                                        color: overlayWin.trackBg
                                                        border.width: 1
                                                        border.color: cpuTileHover.hovered ? overlayWin.frameColor : overlayWin.wellBorder
                                                        Rectangle {{
                                                            x: 1
                                                            y: 1
                                                            width: Math.max(4, (parent.width - 2) * Math.min(1, overlayWin.cpuPct / 100.0))
                                                            height: 5
                                                            radius: 2.5
                                                            color: overlayWin.coralColor
                                                        }}
                                                    }}
                                                }}
                                            }}

                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Layout.fillHeight: true
                                                spacing: 7
                                                HoverHandler {{ id: ramTileHover }}
                                                Rectangle {{
                                                    Layout.preferredWidth: 24
                                                    Layout.preferredHeight: 24
                                                    radius: 6
                                                    color: overlayWin.skyColor
                                                    border.width: 2
                                                    border.color: "#1C1B19"
                                                    SlabIcon {{ anchors.centerIn: parent; width: 13; height: 13; source: Qt.resolvedUrl("../icons/meter-ram.svg") }}
                                                }}
                                                ColumnLayout {{
                                                    Layout.fillWidth: true
                                                    spacing: 3
                                                    RowLayout {{
                                                        Layout.fillWidth: true
                                                        spacing: 4
                                                        Text {{
                                                            text: "RAM"
                                                            color: overlayWin.darkRibbonInk
                                                            font.family: overlayWin.monoFont
                                                            font.pixelSize: 10
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                        }}
                                                        Text {{
                                                            Layout.fillWidth: true
                                                            elide: Text.ElideRight
                                                            text: overlayWin.ramUsedGb.toFixed(1) + "G"
                                                            color: overlayWin.mutedInk
                                                            font.family: overlayWin.monoFont
                                                            font.pixelSize: 9
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                        }}
                                                        Text {{
                                                            text: overlayWin.ramPct + "%"
                                                            color: overlayWin.inkColor
                                                            font.family: overlayWin.monoFont
                                                            font.pixelSize: 11
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                        }}
                                                    }}
                                                    Rectangle {{
                                                        Layout.fillWidth: true
                                                        Layout.preferredHeight: 7
                                                        radius: 3.5
                                                        color: overlayWin.trackBg
                                                        border.width: 1
                                                        border.color: ramTileHover.hovered ? overlayWin.frameColor : overlayWin.wellBorder
                                                        Rectangle {{
                                                            x: 1
                                                            y: 1
                                                            width: Math.max(4, (parent.width - 2) * Math.min(1, overlayWin.ramPct / 100.0))
                                                            height: 5
                                                            radius: 2.5
                                                            color: overlayWin.skyColor
                                                        }}
                                                    }}
                                                }}
                                            }}

                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Layout.fillHeight: true
                                                spacing: 7
                                                HoverHandler {{ id: dskTileHover }}
                                                Rectangle {{
                                                    Layout.preferredWidth: 24
                                                    Layout.preferredHeight: 24
                                                    radius: 6
                                                    color: overlayWin.mintColor
                                                    border.width: 2
                                                    border.color: "#1C1B19"
                                                    SlabIcon {{ anchors.centerIn: parent; width: 13; height: 13; source: Qt.resolvedUrl("../icons/meter-disk.svg") }}
                                                }}
                                                ColumnLayout {{
                                                    Layout.fillWidth: true
                                                    spacing: 3
                                                    RowLayout {{
                                                        Layout.fillWidth: true
                                                        spacing: 4
                                                        Text {{
                                                            text: "DSK"
                                                            color: overlayWin.darkRibbonInk
                                                            font.family: overlayWin.monoFont
                                                            font.pixelSize: 10
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                        }}
                                                        Text {{
                                                            Layout.fillWidth: true
                                                            elide: Text.ElideRight
                                                            text: overlayWin.diskFreeGb.toFixed(0) + "G free"
                                                            color: overlayWin.mutedInk
                                                            font.family: overlayWin.monoFont
                                                            font.pixelSize: 9
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                        }}
                                                        Text {{
                                                            text: overlayWin.diskPct + "%"
                                                            color: overlayWin.inkColor
                                                            font.family: overlayWin.monoFont
                                                            font.pixelSize: 11
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                        }}
                                                    }}
                                                    Rectangle {{
                                                        Layout.fillWidth: true
                                                        Layout.preferredHeight: 7
                                                        radius: 3.5
                                                        color: overlayWin.trackBg
                                                        border.width: 1
                                                        border.color: dskTileHover.hovered ? overlayWin.frameColor : overlayWin.wellBorder
                                                        Rectangle {{
                                                            x: 1
                                                            y: 1
                                                            width: Math.max(4, (parent.width - 2) * Math.min(1, overlayWin.diskPct / 100.0))
                                                            height: 5
                                                            radius: 2.5
                                                            color: overlayWin.mintColor
                                                        }}
                                                    }}
                                                }}
                                                QQC2.ToolTip.visible: overlayWin.hasRealBattery && dskTileHover.hovered
                                                QQC2.ToolTip.text: "Battery: " + overlayWin.batPct + "%" + (overlayWin.batCharging ? " (charging)" : "")
                                                QQC2.ToolTip.delay: 250
                                            }}
                                        }}
                                    ]
                                }}
                            }}

                            BentoCard {{
                                id: todayCard
                                visible: overlayWin.modToday
                                Layout.fillWidth: true
                                Layout.preferredHeight: 316
                                Layout.minimumHeight: 220
                                Layout.fillHeight: true
                                cardRadius: overlayWin.rCard
                                cardShadow: overlayWin.cardShadow
                                borderWidth: overlayWin.cardBorderW
                                fillColor: overlayWin.surfaceColor
                                borderColor: overlayWin.frameColor
                                shadowColor: overlayWin.shadowHardColor
                                coloredRibbon: true
                                ribbonHeight: 30
                                ribbonColor: overlayWin.mintColor
                                hairlineColor: overlayWin.subtleRule

                                ribbonContent: [
                                    RowLayout {{
                                        anchors.fill: parent
                                        spacing: 6
                                        clip: false

                                        Row {{
                                            Layout.alignment: Qt.AlignVCenter
                                            spacing: -2
                                            clip: false
                                            DeckBtn {{
                                                width: 88
                                                height: 21
                                                radius: 4
                                                topRightRadius: 0
                                                bottomRightRadius: 0
                                                shadowOffset: 0
                                                hoverLift: 0
                                                borderWidth: 2
                                                z: subTasksMouse.containsMouse ? 5 : (overlayWin.todaySubTab === 0 ? 3 : 1)
                                                fillColor: overlayWin.todaySubTab === 0 ? "#1C1B19" : (subTasksMouse.containsMouse ? overlayWin.yellowHoverTint : overlayWin.ribbonPillIdleBg)
                                                borderColor: "#1C1B19"
                                                shadowColor: "#1C1B19"
                                                pressed: subTasksMouse.pressed
                                                hovered: subTasksMouse.containsMouse
                                                Text {{
                                                    anchors.centerIn: parent
                                                    text: "TASKS (" + overlayWin.openTaskCount + ")"
                                                    color: overlayWin.todaySubTab === 0 ? "#F4EFE6" : (subTasksMouse.containsMouse ? "#1C1B19" : overlayWin.ribbonPillIdleInk)
                                                    font.family: overlayWin.monoFont
                                                    font.pixelSize: 9
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                                MouseArea {{
                                                    id: subTasksMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: overlayWin.todaySubTab = 0
                                                }}
                                            }}
                                            DeckBtn {{
                                                width: 60
                                                height: 21
                                                radius: 4
                                                topLeftRadius: 0
                                                bottomLeftRadius: 0
                                                shadowOffset: 0
                                                hoverLift: 0
                                                borderWidth: 2
                                                z: subNoteMouse.containsMouse ? 5 : (overlayWin.todaySubTab === 1 ? 3 : 1)
                                                fillColor: overlayWin.todaySubTab === 1 ? "#1C1B19" : (subNoteMouse.containsMouse ? overlayWin.yellowHoverTint : overlayWin.ribbonPillIdleBg)
                                                borderColor: "#1C1B19"
                                                shadowColor: "#1C1B19"
                                                pressed: subNoteMouse.pressed
                                                hovered: subNoteMouse.containsMouse
                                                Text {{
                                                    anchors.centerIn: parent
                                                    text: "NOTE"
                                                    color: overlayWin.todaySubTab === 1 ? "#F4EFE6" : (subNoteMouse.containsMouse ? "#1C1B19" : overlayWin.ribbonPillIdleInk)
                                                    font.family: overlayWin.monoFont
                                                    font.pixelSize: 9
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                                MouseArea {{
                                                    id: subNoteMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: {{
                                                        overlayWin.todaySubTab = 1
                                                        overlayWin.loadQuickNote()
                                                    }}
                                                }}
                                            }}
                                        }}

                                        Item {{ Layout.fillWidth: true }}

                                        Rectangle {{
                                            Layout.alignment: Qt.AlignVCenter
                                            Layout.preferredHeight: 20
                                            Layout.preferredWidth: doneBadgeTxt.implicitWidth + 14
                                            radius: 4
                                            color: overlayWin.ribbonPillIdleBg
                                            border.width: 2
                                            border.color: "#1C1B19"
                                            Text {{
                                                id: doneBadgeTxt
                                                anchors.centerIn: parent
                                                text: overlayWin.todaySubTab === 0 ? (overlayWin.doneTaskCount + "/" + overlayWin.totalTaskCount + " DONE") : (overlayWin.quickNoteSavedLabel.length > 0 ? overlayWin.quickNoteSavedLabel.toUpperCase() : "SCRATCH.TXT")
                                                color: overlayWin.ribbonPillIdleInk
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 9
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                        }}
                                    }}
                                ]

                                bodyContent: [
                                    ColumnLayout {{
                                        anchors.fill: parent
                                        anchors.leftMargin: 12
                                        anchors.rightMargin: 12
                                        anchors.topMargin: 10
                                        anchors.bottomMargin: 10
                                        spacing: 8
                                        clip: false

                                        ColumnLayout {{
                                            visible: overlayWin.todaySubTab === 0
                                            Layout.fillWidth: true
                                            Layout.fillHeight: true
                                            spacing: 7
                                            clip: false

                                            ListView {{
                                                id: hubTasksList
                                                Layout.fillWidth: true
                                                Layout.fillHeight: true
                                                clip: true
                                                spacing: 5
                                                model: overlayWin.taskItems

                                                delegate: Rectangle {{
                                                    required property var modelData
                                                    width: hubTasksList.width
                                                    height: 31
                                                    radius: 6
                                                    color: taskRowMouse.containsMouse ? overlayWin.tabHoverBg : overlayWin.wellBg
                                                    border.width: 1
                                                    border.color: taskRowMouse.containsMouse ? overlayWin.frameColor : overlayWin.wellBorder
                                                    Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}

                                                    RowLayout {{
                                                        anchors.fill: parent
                                                        anchors.leftMargin: 8
                                                        anchors.rightMargin: 6
                                                        spacing: 8

                                                        Rectangle {{
                                                            width: 17
                                                            height: 17
                                                            radius: 4.5
                                                            color: Boolean(modelData.done) ? overlayWin.mintColor : overlayWin.inputBg
                                                            border.width: 2
                                                            border.color: Boolean(modelData.done) ? "#1C1B19" : overlayWin.frameColor
                                                            SlabIcon {{
                                                                visible: Boolean(modelData.done)
                                                                anchors.centerIn: parent
                                                                width: 11
                                                                height: 11
                                                                source: Qt.resolvedUrl("../icons/check.svg")
                                                            }}
                                                        }}
                                                        Text {{
                                                            Layout.fillWidth: true
                                                            elide: Text.ElideRight
                                                            text: String(modelData.text || "")
                                                            color: Boolean(modelData.done) ? overlayWin.mutedInk : overlayWin.inkColor
                                                            opacity: Boolean(modelData.done) ? 0.55 : 1.0
                                                            font.strikeout: Boolean(modelData.done)
                                                            font.family: overlayWin.uiFont
                                                            font.pixelSize: 12
                                                            font.weight: Font.DemiBold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                        }}
                                                        Rectangle {{
                                                            width: 21
                                                            height: 21
                                                            radius: 5
                                                            z: 2
                                                            color: delTaskMouse.containsMouse ? overlayWin.coralColor : "transparent"
                                                            border.width: delTaskMouse.containsMouse ? 1 : 0
                                                            border.color: "#1C1B19"
                                                            Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                                            SlabIcon {{
                                                                anchors.centerIn: parent
                                                                width: 11
                                                                height: 11
                                                                source: Qt.resolvedUrl((overlayWin.isDark && !delTaskMouse.containsMouse) ? "../icons/close-chalk.svg" : "../icons/close.svg")
                                                                opacity: delTaskMouse.containsMouse ? 1.0 : 0.6
                                                            }}
                                                            MouseArea {{
                                                                id: delTaskMouse
                                                                anchors.fill: parent
                                                                hoverEnabled: true
                                                                cursorShape: Qt.PointingHandCursor
                                                                onClicked: overlayWin.deleteTask(String(modelData.id || ""))
                                                            }}
                                                        }}
                                                    }}
                                                    MouseArea {{
                                                        id: taskRowMouse
                                                        anchors.fill: parent
                                                        anchors.rightMargin: 28
                                                        hoverEnabled: true
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: overlayWin.toggleTask(String(modelData.id || ""))
                                                    }}
                                                }}
                                                Text {{
                                                    visible: hubTasksList.count === 0
                                                    anchors.centerIn: parent
                                                    text: "No tasks yet. Add one below."
                                                    color: overlayWin.mutedInk
                                                    font.family: overlayWin.uiFont
                                                    font.pixelSize: 11
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                            }}

                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 24
                                                spacing: 8

                                                Text {{
                                                    text: overlayWin.totalTaskCount === 0 ? "All caught up" : (overlayWin.openTaskCount === 0 ? "All caught up" : (overlayWin.doneTaskCount + " of " + overlayWin.totalTaskCount + " done"))
                                                    color: overlayWin.mutedInk
                                                    font.family: overlayWin.monoFont
                                                    font.pixelSize: 10
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                                Rectangle {{
                                                    Layout.fillWidth: true
                                                    Layout.preferredHeight: 5
                                                    radius: 2.5
                                                    color: overlayWin.trackBg
                                                    Rectangle {{
                                                        width: parent.width * Math.min(1, overlayWin.taskDonePct / 100.0)
                                                        height: parent.height
                                                        radius: 2.5
                                                        color: overlayWin.mintColor
                                                    }}
                                                }}
                                                Text {{
                                                    text: overlayWin.taskDonePct + "%"
                                                    color: overlayWin.mutedInk
                                                    font.family: overlayWin.monoFont
                                                    font.pixelSize: 10
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                                Rectangle {{
                                                    visible: overlayWin.doneTaskCount > 0
                                                    Layout.preferredWidth: 1
                                                    Layout.preferredHeight: 11
                                                    Layout.leftMargin: 3
                                                    Layout.rightMargin: 3
                                                    color: overlayWin.subtleRule
                                                }}
                                                Text {{
                                                    visible: overlayWin.doneTaskCount > 0
                                                    text: "Clear"
                                                    color: clearDoneMouse.containsMouse ? overlayWin.highTempColor : overlayWin.darkRibbonInk
                                                    font.family: overlayWin.monoFont
                                                    font.pixelSize: 10
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                    Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                                    MouseArea {{
                                                        id: clearDoneMouse
                                                        anchors.fill: parent
                                                        anchors.margins: -3
                                                        hoverEnabled: true
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: overlayWin.clearCompletedTasks()
                                                    }}
                                                }}
                                            }}

                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 32
                                                spacing: 7
                                                clip: false
                                                QQC2.TextField {{
                                                    id: hubTaskInput
                                                    Layout.fillWidth: true
                                                    Layout.preferredHeight: 31
                                                    placeholderText: "Add a task..."
                                                    color: overlayWin.inkColor
                                                    placeholderTextColor: overlayWin.inputPlaceholder
                                                    selectionColor: overlayWin.marigoldColor
                                                    selectedTextColor: overlayWin.cInkOnAccent
                                                    verticalAlignment: TextInput.AlignVCenter
                                                    leftPadding: 10
                                                    rightPadding: 10
                                                    topPadding: 2
                                                    bottomPadding: 2
                                                    font.family: overlayWin.uiFont
                                                    font.pixelSize: 11
                                                    font.weight: Font.Medium
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                    background: Kirigami.ShadowedRectangle {{
                                                        radius: 7
                                                        shadow.size: 0
                                                        color: overlayWin.inputBg
                                                        border.width: 2
                                                        border.color: hubTaskInput.activeFocus ? overlayWin.inputFocusBorder : overlayWin.inputBorder
                                                    }}
                                                    onAccepted: {{
                                                        overlayWin.addTask(text)
                                                        text = ""
                                                    }}
                                                }}
                                                DeckBtn {{
                                                    Layout.preferredWidth: 34
                                                    Layout.preferredHeight: 31
                                                    radius: 7
                                                    shadowOffset: 0
                                                    hoverLift: 0
                                                    borderWidth: 2
                                                    fillColor: addTaskMouse.containsMouse ? overlayWin.mintHoverTint : overlayWin.mintColor
                                                    borderColor: "#1C1B19"
                                                    shadowColor: overlayWin.shadowHardColor
                                                    pressed: addTaskMouse.pressed
                                                    hovered: addTaskMouse.containsMouse
                                                    SlabIcon {{
                                                        anchors.centerIn: parent
                                                        width: 14
                                                        height: 14
                                                        source: Qt.resolvedUrl("../icons/plus.svg")
                                                    }}
                                                    MouseArea {{
                                                        id: addTaskMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: {{
                                                            overlayWin.addTask(hubTaskInput.text)
                                                            hubTaskInput.text = ""
                                                        }}
                                                    }}
                                                }}
                                            }}
                                        }}

                                        QQC2.ScrollView {{
                                            visible: overlayWin.todaySubTab === 1
                                            Layout.fillWidth: true
                                            Layout.fillHeight: true
                                            clip: true
                                            QQC2.TextArea {{
                                                id: quickNoteArea
                                                wrapMode: TextEdit.Wrap
                                                placeholderText: "Jot a quick note (synced with Desk Pad)..."
                                                color: overlayWin.inkColor
                                                placeholderTextColor: overlayWin.inputPlaceholder
                                                selectionColor: overlayWin.marigoldColor
                                                selectedTextColor: overlayWin.cInkOnAccent
                                                leftPadding: 10
                                                rightPadding: 10
                                                topPadding: 8
                                                bottomPadding: 8
                                                font.family: overlayWin.uiFont
                                                font.pixelSize: 12
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                                background: Kirigami.ShadowedRectangle {{
                                                    radius: 7
                                                    shadow.size: 0
                                                    color: overlayWin.inputBg
                                                    border.width: 2
                                                    border.color: quickNoteArea.activeFocus ? overlayWin.inputFocusBorder : overlayWin.inputBorder
                                                }}
                                                onTextChanged: {{
                                                    if (overlayWin.quickNoteLoading) return
                                                    overlayWin.quickNoteDraft = text
                                                    overlayWin.quickNoteSavedLabel = "Saving..."
                                                    noteSaveTimer.restart()
                                                }}
                                            }}
                                        }}
                                    }}
                                ]
                            }}
                        }}
                    }}

    property Component clockMiniComp: Component {{
        Item {{
            width: 467
            height: 104
            Row {{
                anchors.centerIn: parent
                spacing: 10
                Item {{
                    width: 62
                    height: 66
                    anchors.verticalCenter: parent.verticalCenter
                    Rectangle {{ x: 3; y: 3; width: 62; height: 66; radius: 10; color: overlayWin.shadowHardColor }}
                    Rectangle {{
                        width: 62
                        height: 66
                        radius: 10
                        color: "#FFF3BF"
                        border.width: 2
                        border.color: overlayWin.isDark ? "#6E675C" : "#1C1B19"
                        clip: true
                        Rectangle {{ x: 2; y: 2; width: 58; height: 30; topLeftRadius: 8; topRightRadius: 8; bottomLeftRadius: 0; bottomRightRadius: 0; color: Qt.rgba(1, 1, 1, 0.36) }}
                        Rectangle {{ x: 0; y: 32; width: 62; height: 2; color: Qt.rgba(0.11, 0.106, 0.098, 0.28) }}
                        Text {{ anchors.centerIn: parent; text: "10"; color: "#1C1B19"; font.family: overlayWin.monoFont; font.pixelSize: 28; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                }}
                Column {{
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 14
                    Rectangle {{ width: 9; height: 9; radius: 5; color: "#FFE066"; border.width: 2; border.color: "#1C1B19" }}
                    Rectangle {{ width: 9; height: 9; radius: 5; color: "#FFE066"; border.width: 2; border.color: "#1C1B19" }}
                }}
                Item {{
                    width: 62
                    height: 66
                    anchors.verticalCenter: parent.verticalCenter
                    Rectangle {{ x: 3; y: 3; width: 62; height: 66; radius: 10; color: overlayWin.shadowHardColor }}
                    Rectangle {{
                        width: 62
                        height: 66
                        radius: 10
                        color: "#FFF3BF"
                        border.width: 2
                        border.color: overlayWin.isDark ? "#6E675C" : "#1C1B19"
                        clip: true
                        Rectangle {{ x: 2; y: 2; width: 58; height: 30; topLeftRadius: 8; topRightRadius: 8; bottomLeftRadius: 0; bottomRightRadius: 0; color: Qt.rgba(1, 1, 1, 0.36) }}
                        Rectangle {{ x: 0; y: 32; width: 62; height: 2; color: Qt.rgba(0.11, 0.106, 0.098, 0.28) }}
                        Text {{ anchors.centerIn: parent; text: "32"; color: "#1C1B19"; font.family: overlayWin.monoFont; font.pixelSize: 28; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                }}
                Item {{
                    width: 58
                    height: 66
                    anchors.verticalCenter: parent.verticalCenter
                    Rectangle {{ x: 3; y: 3; width: 58; height: 66; radius: 10; color: overlayWin.shadowHardColor }}
                    Rectangle {{
                        width: 58
                        height: 66
                        radius: 10
                        color: overlayWin.isDark ? "#24221F" : "#FBF7F0"
                        border.width: 2
                        border.color: overlayWin.isDark ? "#6E675C" : "#1C1B19"
                        clip: true
                        Rectangle {{ x: 2; y: 2; width: 54; height: 21; topLeftRadius: 8; topRightRadius: 8; bottomLeftRadius: 0; bottomRightRadius: 0; color: "#FF9E8A" }}
                        Text {{ x: 2; y: 6; width: 54; horizontalAlignment: Text.AlignHCenter; text: "FRI"; color: "#1C1B19"; font.family: overlayWin.monoFont; font.pixelSize: 9; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                        Text {{ x: 2; y: 26; width: 54; horizontalAlignment: Text.AlignHCenter; text: "18"; color: overlayWin.isDark ? "#F4EFE6" : "#1C1B19"; font.family: overlayWin.monoFont; font.pixelSize: 20; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                        Text {{ x: 2; y: 49; width: 54; horizontalAlignment: Text.AlignHCenter; text: "DEC"; color: overlayWin.mutedInk; font.family: overlayWin.monoFont; font.pixelSize: 8; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                }}
            }}
        }}
    }}

    property Component notesMiniComp: Component {{
        Item {{
            width: 467
            height: 104
            Item {{
                anchors.centerIn: parent
                width: 172
                height: 88
                Rectangle {{ x: 3; y: 3; width: 169; height: 85; radius: 9; color: overlayWin.shadowHardColor }}
                Rectangle {{
                    x: 0
                    y: 0
                    width: 169
                    height: 85
                    radius: 9
                    color: overlayWin.isDark ? "#24221F" : "#FBF7F0"
                    border.width: 2
                    border.color: overlayWin.isDark ? "#6E675C" : "#1C1B19"
                    clip: true
                    Rectangle {{ x: 2; y: 2; width: 165; height: 28; topLeftRadius: 7; topRightRadius: 7; bottomLeftRadius: 0; bottomRightRadius: 0; color: "#63E6BE" }}
                    Rectangle {{ x: 2; y: 29; width: 165; height: 1; color: "#1C1B19" }}
                    Row {{
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 3
                        spacing: 26
                        Repeater {{
                            model: 5
                            Item {{
                                width: 6
                                height: 8
                                Rectangle {{ x: 0; y: 3; width: 6; height: 5; radius: 2.5; color: overlayWin.isDark ? "#181715" : "#2E2A25" }}
                                Rectangle {{ x: 1.5; y: 0; width: 3; height: 5; radius: 1.5; color: "#FBF7F0"; border.width: 1; border.color: "#1C1B19" }}
                            }}
                        }}
                    }}
                    Text {{ x: 10; y: 15; text: "DESK PAD"; color: "#1C1B19"; font.family: overlayWin.monoFont; font.pixelSize: 8; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    Rectangle {{
                        x: 118
                        y: 13
                        width: 42
                        height: 13
                        radius: 4
                        color: "#FBF7F0"
                        border.width: 1
                        border.color: "#1C1B19"
                        Text {{ anchors.centerIn: parent; text: "2 OPEN"; color: "#1C1B19"; font.family: overlayWin.monoFont; font.pixelSize: 7; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                    Row {{
                        x: 10
                        y: 35
                        spacing: 7
                        Rectangle {{
                            width: 12
                            height: 12
                            radius: 3
                            color: "#63E6BE"
                            border.width: 2
                            border.color: "#1C1B19"
                            SlabIcon {{ anchors.centerIn: parent; width: 8; height: 8; source: Qt.resolvedUrl("../icons/check-done.svg") }}
                        }}
                        Rectangle {{ width: 126; height: 5; radius: 2; anchors.verticalCenter: parent.verticalCenter; color: overlayWin.cInnerBorder }}
                    }}
                    Row {{
                        x: 10
                        y: 50
                        spacing: 7
                        Rectangle {{ width: 12; height: 12; radius: 3; color: overlayWin.isDark ? "#181715" : "#FFFFFF"; border.width: 2; border.color: overlayWin.isDark ? "#6E675C" : "#1C1B19" }}
                        Rectangle {{ width: 96; height: 5; radius: 2; anchors.verticalCenter: parent.verticalCenter; color: overlayWin.cInnerBorder }}
                    }}
                    Rectangle {{
                        x: 10
                        y: 66
                        width: 149
                        height: 13
                        radius: 4
                        color: overlayWin.isDark ? "#181715" : "#EAE3D2"
                        border.width: 1
                        border.color: overlayWin.isDark ? "#6E675C" : "#1C1B19"
                        Text {{ anchors.verticalCenter: parent.verticalCenter; x: 6; text: "SCRATCH NOTE"; color: overlayWin.mutedInk; font.family: overlayWin.monoFont; font.pixelSize: 6; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                }}
            }}
        }}
    }}

    property Component vinylMiniComp: Component {{
        Item {{
            width: 467
            height: 104
            Item {{
                anchors.centerIn: parent
                width: 262
                height: 92
                Rectangle {{ x: 3; y: 3; width: 259; height: 89; radius: 10; color: overlayWin.shadowHardColor }}
                Rectangle {{
                    x: 0
                    y: 0
                    width: 259
                    height: 89
                    radius: 10
                    color: overlayWin.isDark ? "#24221F" : "#FBF7F0"
                    border.width: 2
                    border.color: overlayWin.isDark ? "#6E675C" : "#1C1B19"
                    clip: true
                    Item {{
                        x: 12
                        y: 12
                        width: 65
                        height: 65
                        Rectangle {{ anchors.fill: parent; radius: 33; color: "#1C1B19"; border.width: 2; border.color: "#1C1B19" }}
                        Rectangle {{ anchors.centerIn: parent; width: 49; height: 49; radius: 25; color: Qt.rgba(0, 0, 0, 0); border.width: 1; border.color: "#433E38" }}
                        Rectangle {{ anchors.centerIn: parent; width: 35; height: 35; radius: 18; color: Qt.rgba(0, 0, 0, 0); border.width: 1; border.color: "#36322D" }}
                        Rectangle {{ anchors.centerIn: parent; width: 24; height: 24; radius: 12; color: "#CFA8F5"; border.width: 2; border.color: "#1C1B19" }}
                        Rectangle {{ anchors.centerIn: parent; width: 6; height: 6; radius: 3; color: "#FBF7F0"; border.width: 1; border.color: "#1C1B19" }}
                    }}
                    Image {{ x: 70; y: 10; width: 28; height: 40; source: Qt.resolvedUrl("../icons/tonearm.svg"); sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))); sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))); fillMode: Image.PreserveAspectFit; smooth: true }}
                    Rectangle {{
                        x: 104
                        y: 10
                        width: 100
                        height: 15
                        radius: 4
                        color: "#CFA8F5"
                        border.width: 1
                        border.color: "#1C1B19"
                        Text {{ anchors.centerIn: parent; text: "NOW PLAYING"; color: "#1C1B19"; font.family: overlayWin.monoFont; font.pixelSize: 7; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                    Rectangle {{ x: 104; y: 31; width: 141; height: 5; radius: 2; color: overlayWin.cInnerBorder }}
                    Row {{
                        x: 104
                        y: 41
                        height: 18
                        spacing: 4
                        Repeater {{
                            model: 10
                            Rectangle {{
                                required property int index
                                width: 10
                                height: [9, 15, 11, 18, 12, 16, 8, 14, 10, 13][index]
                                radius: 2
                                color: index % 3 === 0 ? "#FF9E8A" : overlayWin.cInnerBorder
                                border.width: 1
                                border.color: "#1C1B19"
                                y: 18 - height
                            }}
                        }}
                    }}
                    Row {{
                        x: 132
                        y: 63
                        spacing: 7
                        Item {{
                            width: 24
                            height: 17
                            Rectangle {{ anchors.fill: parent; radius: 5; color: overlayWin.isDark ? "#181715" : "#FFFFFF"; border.width: 2; border.color: overlayWin.isDark ? "#6E675C" : "#1C1B19" }}
                            SlabIcon {{ anchors.centerIn: parent; width: 10; height: 10; source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/media-prev-chalk.svg" : "../icons/media-prev.svg") }}
                        }}
                        Item {{
                            width: 30
                            height: 17
                            Rectangle {{ anchors.fill: parent; radius: 5; color: "#FFE066"; border.width: 2; border.color: "#1C1B19" }}
                            SlabIcon {{ anchors.centerIn: parent; width: 10; height: 10; source: Qt.resolvedUrl("../icons/media-play.svg") }}
                        }}
                        Item {{
                            width: 24
                            height: 17
                            Rectangle {{ anchors.fill: parent; radius: 5; color: overlayWin.isDark ? "#181715" : "#FFFFFF"; border.width: 2; border.color: overlayWin.isDark ? "#6E675C" : "#1C1B19" }}
                            SlabIcon {{ anchors.centerIn: parent; width: 10; height: 10; source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/media-next-chalk.svg" : "../icons/media-next.svg") }}
                        }}
                    }}
                }}
            }}
        }}
    }}

    property Component timerMiniComp: Component {{
        Item {{
            width: 467
            height: 104
            Item {{
                anchors.centerIn: parent
                width: 184
                height: 92
                Rectangle {{ x: 3; y: 3; width: 181; height: 89; radius: 10; color: overlayWin.shadowHardColor }}
                Rectangle {{
                    x: 0
                    y: 0
                    width: 181
                    height: 89
                    radius: 10
                    color: overlayWin.isDark ? "#24221F" : "#FBF7F0"
                    border.width: 2
                    border.color: overlayWin.isDark ? "#6E675C" : "#1C1B19"
                    clip: true
                    Rectangle {{ x: 2; y: 2; width: 177; height: 19; topLeftRadius: 8; topRightRadius: 8; bottomLeftRadius: 0; bottomRightRadius: 0; color: "#FFC078" }}
                    Rectangle {{ x: 2; y: 20; width: 177; height: 1; color: "#1C1B19" }}
                    Text {{ x: 9; y: 5; text: "STOPWATCH"; color: "#1C1B19"; font.family: overlayWin.monoFont; font.pixelSize: 8; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    Rectangle {{
                        x: 147
                        y: 4
                        width: 24
                        height: 13
                        radius: 4
                        color: "#1C1B19"
                        Text {{ anchors.centerIn: parent; text: "SW"; color: "#FFE066"; font.family: overlayWin.monoFont; font.pixelSize: 7; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                    Rectangle {{
                        x: 10
                        y: 26
                        width: 161
                        height: 28
                        radius: 6
                        color: overlayWin.isDark ? "#181715" : "#EAE3D2"
                        border.width: 2
                        border.color: overlayWin.isDark ? "#6E675C" : "#1C1B19"
                        Text {{ anchors.centerIn: parent; text: "00:42.6"; color: overlayWin.isDark ? "#F4EFE6" : "#1C1B19"; font.family: overlayWin.monoFont; font.pixelSize: 15; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                    Row {{
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 59
                        spacing: 3
                        Repeater {{
                            model: 8
                            Rectangle {{ required property int index; width: 17; height: 5; radius: 2; color: index < 3 ? "#63E6BE" : overlayWin.cInnerBorder; border.width: 1; border.color: "#1C1B19" }}
                        }}
                    }}
                    Rectangle {{
                        x: 10
                        y: 68
                        width: 102
                        height: 15
                        radius: 4
                        color: "#63E6BE"
                        border.width: 2
                        border.color: "#1C1B19"
                        Text {{ anchors.centerIn: parent; text: "START"; color: "#1C1B19"; font.family: overlayWin.monoFont; font.pixelSize: 8; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                    Rectangle {{
                        x: 118
                        y: 68
                        width: 53
                        height: 15
                        radius: 4
                        color: "#1C1B19"
                        border.width: 2
                        border.color: overlayWin.isDark ? "#6E675C" : "#1C1B19"
                        Text {{ anchors.centerIn: parent; text: "RST"; color: "#F4EFE6"; font.family: overlayWin.monoFont; font.pixelSize: 8; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                }}
            }}
        }}
    }}

                Item {{
                    id: widgetsCanvas
                    opacity: overlayWin.activeTab === 1 ? 1.0 : 0.0
                    enabled: overlayWin.activeTab === 1
                    Behavior on opacity {{
                        NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                    }}
                    x: -4
                    y: 44
                    width: 1012
                    height: 488

                    Kirigami.ShadowedRectangle {{
                        x: 0
                        y: 0
                        width: 1012
                        height: 44
                        radius: overlayWin.rCard
                        shadow.size: 0
                        color: overlayWin.surfaceColor
                        border.width: 2
                        border.color: overlayWin.frameColor

                        Text {{
                            x: 14
                            y: 5
                            text: "Desktop Widgets"
                            color: overlayWin.inkColor
                            font.family: overlayWin.uiFont
                            font.pixelSize: 12
                            font.weight: Font.Bold
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                        }}
                        Text {{
                            x: 14
                            y: 25
                            width: 580
                            elide: Text.ElideRight
                            text: "Add widgets to your desktop."
                            color: overlayWin.mutedInk
                            font.family: overlayWin.uiFont
                            font.pixelSize: 9
                            font.weight: Font.Medium
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                        }}

                        Item {{
                            anchors.right: parent.right
                            anchors.rightMargin: 10
                            anchors.verticalCenter: parent.verticalCenter
                            width: 236
                            height: 30

                            Kirigami.ShadowedRectangle {{
                                x: 2
                                y: 2
                                width: 130
                                height: 26
                                radius: 6
                                shadow.size: 0
                                color: overlayWin.shadowHardColor
                            }}
                            Kirigami.ShadowedRectangle {{
                                id: placeAllFace
                                width: 130
                                height: 26
                                radius: 6
                                shadow.size: 0
                                color: placeAllMouse.containsMouse ? "#FFE885" : "#FFE066"
                                border.width: 2
                                border.color: "#1C1B19"

                                Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                Row {{
                                    anchors.centerIn: parent
                                    spacing: 6
                                    SlabIcon {{
                                        width: 14
                                        height: 14
                                        anchors.verticalCenter: parent.verticalCenter
                                        source: Qt.resolvedUrl("../icons/hub-grid.svg")
                                    }}
                                    Text {{
                                        anchors.verticalCenter: parent.verticalCenter
                                        text: "Place by Default"
                                        color: overlayWin.cInkOnAccent
                                        font.family: overlayWin.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                }}
                                MouseArea {{
                                    id: placeAllMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: overlayWin.placeAllWidgets()
                                }}
                            }}

                            Kirigami.ShadowedRectangle {{
                                x: 140
                                y: 2
                                width: 96
                                height: 26
                                radius: 6
                                shadow.size: 0
                                color: overlayWin.shadowHardColor
                                opacity: (overlayWin.activeWidgetIds.length > 0) ? 1.0 : 0.35
                            }}
                            Kirigami.ShadowedRectangle {{
                                id: removeAllFace
                                x: 138
                                y: 0
                                width: 96
                                height: 26
                                radius: 6
                                shadow.size: 0
                                enabled: (overlayWin.activeWidgetIds.length > 0)
                                opacity: (overlayWin.activeWidgetIds.length > 0) ? 1.0 : 0.55
                                color: removeAllMouse.containsMouse ? "#FF9E8A" : overlayWin.surfaceColor
                                border.width: 2
                                border.color: removeAllMouse.containsMouse ? "#1C1B19" : overlayWin.frameColor

                                Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                Text {{
                                    anchors.centerIn: parent
                                    text: "Remove All"
                                    color: removeAllMouse.containsMouse ? overlayWin.cInkOnAccent : overlayWin.inkColor
                                    font.family: overlayWin.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                                MouseArea {{
                                    id: removeAllMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    enabled: (overlayWin.activeWidgetIds.length > 0)
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: overlayWin.removeAllWidgets()
                                }}
                            }}
                        }}
                    }}

                    Grid {{
                        x: 0
                        y: 56
                        width: widgetsCanvas.width
                        columns: 2
                        rowSpacing: 14
                        columnSpacing: 16

                        readonly property int cardW: Math.floor((widgetsCanvas.width - 16) / 2)
                        readonly property int cardH: Math.min(286, Math.floor((widgetsCanvas.height - 56 - 14) / 2))

                        Repeater {{
                            model: overlayWin.widgetManifestItems

                            Item {{
                                id: widgetCard
                                required property var modelData
                                width: parent.cardW
                                height: parent.cardH

                                readonly property int faceW: width - 2
                                readonly property int faceH: height - 2
                                readonly property int innerW: faceW - 28

                                Kirigami.ShadowedRectangle {{
                                    x: 2
                                    y: 2
                                    width: widgetCard.faceW
                                    height: widgetCard.faceH
                                    radius: 14
                                    shadow.size: 0
                                    color: overlayWin.shadowHardColor
                                }}

                                Kirigami.ShadowedRectangle {{
                                    id: widgetCardFace
                                    x: 0
                                    y: 0
                                    width: widgetCard.faceW
                                    height: widgetCard.faceH
                                    radius: 14
                                    shadow.size: 0
                                    color: overlayWin.surfaceColor
                                    border.width: overlayWin.cardBorderW
                                    border.color: overlayWin.frameColor

                                    Kirigami.ShadowedRectangle {{
                                        x: 14
                                        y: 10
                                        width: widgetCard.innerW
                                        height: 104
                                        radius: 10
                                        shadow.size: 0
                                        color: overlayWin.isDark ? "#1E1C19" : "#EAE3D2"
                                        border.width: 2
                                        border.color: overlayWin.cInnerBorder
                                        clip: true

                                        Loader {{
                                            anchors.centerIn: parent
                                            sourceComponent: String(modelData.pluginId || "").indexOf("clock") >= 0 ? hubContent.clockMiniComp : (String(modelData.pluginId || "").indexOf("notes") >= 0 ? hubContent.notesMiniComp : (String(modelData.pluginId || "").indexOf("media") >= 0 ? hubContent.vinylMiniComp : hubContent.timerMiniComp))
                                        }}
                                    }}

                                    Item {{
                                        x: 14
                                        y: 120
                                        width: widgetCard.innerW
                                        height: 20

                                        Text {{
                                            anchors.left: parent.left
                                            anchors.right: sizePillBox.left
                                            anchors.rightMargin: 10
                                            anchors.verticalCenter: parent.verticalCenter
                                            elide: Text.ElideRight
                                            text: String(modelData.title || "")
                                            color: overlayWin.inkColor
                                            font.family: overlayWin.uiFont
                                            font.pixelSize: 15
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}

                                        Kirigami.ShadowedRectangle {{
                                            id: sizePillBox
                                            anchors.right: parent.right
                                            anchors.verticalCenter: parent.verticalCenter
                                            width: Math.max(66, sizeTagText.implicitWidth + 14)
                                            height: 20
                                            radius: 6
                                            shadow.size: 0
                                            color: overlayWin.isDark ? "#2F2C27" : "#FBF7F0"
                                            border.width: 2
                                            border.color: overlayWin.frameColor

                                            Text {{
                                                id: sizeTagText
                                                anchors.centerIn: parent
                                                text: String(modelData.sizeLabel || "")
                                                color: overlayWin.isDark ? "#F4EFE6" : "#1C1B19"
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                        }}
                                    }}

                                    Text {{
                                        x: 14
                                        y: 142
                                        width: widgetCard.innerW
                                        elide: Text.ElideRight
                                        maximumLineCount: 1
                                        text: String(modelData.description || "")
                                        color: overlayWin.mutedInk
                                        font.family: overlayWin.uiFont
                                        font.pixelSize: 11
                                        font.weight: Font.Medium
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}

                                    Item {{
                                        x: 14
                                        y: widgetCard.faceH - 40
                                        width: widgetCard.innerW
                                        height: 31

                                        Kirigami.ShadowedRectangle {{
                                            x: 2
                                            y: 2
                                            width: parent.width - 2
                                            height: 29
                                            radius: 7
                                            shadow.size: 0
                                            color: overlayWin.shadowHardColor
                                        }}

                                        Kirigami.ShadowedRectangle {{
                                            id: widgetBtnFace
                                            width: parent.width - 2
                                            height: 29
                                            radius: 7
                                            shadow.size: 0
                                            color: overlayWin.widgetIsActive(String(modelData.pluginId || "")) ? (widgetBtnMouse.containsMouse ? "#FF8080" : "#63E6BE") : (widgetBtnMouse.containsMouse ? "#FFE885" : "#FFE066")
                                            border.width: 2
                                            border.color: "#1C1B19"

                                            Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}

                                            Text {{
                                                anchors.centerIn: parent
                                                text: overlayWin.widgetIsActive(String(modelData.pluginId || "")) ? "Added ✓ · Remove" : "+ Add to Desktop"
                                                color: overlayWin.cInkOnAccent
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}

                                            MouseArea {{
                                                id: widgetBtnMouse
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: {{
                                                    var pid = String(modelData.pluginId || "")
                                                    var wasActive = overlayWin.widgetIsActive(pid)
                                                    var copy = overlayWin.activeWidgetIds.slice()
                                                    if (wasActive) {{
                                                        var kept = []
                                                        for (var i = 0; i < copy.length; i++) {{ if (copy[i] !== pid) kept.push(copy[i]) }}
                                                        overlayWin.activeWidgetIds = kept
                                                        widgetsMgrDs.connectSource(overlayWin.widgetsMgrCmd("remove " + overlayWin.shellQuote(pid)))
                                                    }} else {{
                                                        copy.push(pid)
                                                        overlayWin.activeWidgetIds = copy
                                                        widgetsMgrDs.connectSource(overlayWin.widgetsMgrCmd("add " + overlayWin.shellQuote(pid)))
                                                    }}
                                                }}
                                            }}
                                        }}
                                    }}

                                    MouseArea {{
                                        id: widgetCardMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        acceptedButtons: Qt.NoButton
                                    }}
                                }}
                            }}
                        }}
                    }}

                }}
                    Item {{
                        id: settingsCanvas
                        visible: overlayWin.activeTab === 2
                        opacity: overlayWin.activeTab === 2 ? 1.0 : 0.0
                        enabled: overlayWin.activeTab === 2
                        Behavior on opacity {{ NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                        x: -4
                        y: 48
                        width: 1012
                        height: 476

                        Item {{
                            x: 0
                            y: 0
                            width: 544
                            height: 476

                            Kirigami.ShadowedRectangle {{
                                x: overlayWin.cardShadow
                                y: overlayWin.cardShadow
                                width: parent.width - overlayWin.cardShadow
                                height: parent.height - overlayWin.cardShadow
                                radius: overlayWin.rCard
                                shadow.size: 0
                                color: overlayWin.shadowHardColor
                            }}
                            Kirigami.ShadowedRectangle {{
                                x: 0
                                y: 0
                                width: parent.width - overlayWin.cardShadow
                                height: parent.height - overlayWin.cardShadow
                                radius: overlayWin.rCard
                                shadow.size: 0
                                color: overlayWin.surfaceColor
                                border.width: overlayWin.cardBorderW
                                border.color: overlayWin.frameColor

                                ColumnLayout {{
                                    anchors.fill: parent
                                    anchors.margins: 12
                                    spacing: 8

                                    RowLayout {{
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 34
                                        Column {{
                                            Layout.fillWidth: true
                                            spacing: 1
                                            Text {{
                                                text: "Quick Links"
                                                color: overlayWin.inkColor
                                                font.family: overlayWin.uiFont
                                                font.pixelSize: 13
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            Text {{
                                                text: "Changes appear immediately on Overview (max 8)"
                                                color: overlayWin.mutedInk
                                                font.family: overlayWin.uiFont
                                                font.pixelSize: 10
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                        }}
                                        SlabBox {{
                                            width: 104
                                            height: 26
                                            radius: overlayWin.rMicro
                                            shadowOffset: 2
                                            hoverLift: 0
                                            borderWidth: 2
                                            fillColor: resetLinksMouse.containsMouse ? overlayWin.cHoverNeutral : overlayWin.wellBg
                                            borderColor: overlayWin.frameColor
                                            pressed: resetLinksMouse.pressed
                                            hovered: resetLinksMouse.containsMouse
                                            Text {{
                                                anchors.centerIn: parent.surfaceItem
                                                text: "Reset Defaults"
                                                color: overlayWin.inkColor
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 9
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            MouseArea {{
                                                id: resetLinksMouse
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: overlayWin.runHubConfig("reset-links")
                                            }}
                                        }}
                                    }}

                                    ListView {{
                                        id: settingsLinksList
                                        Layout.fillWidth: true
                                        Layout.fillHeight: true
                                        clip: true
                                        spacing: 6
                                        model: overlayWin.quickLinks

                                        delegate: Kirigami.ShadowedRectangle {{
                                            id: editLinkRow
                                            required property var modelData
                                            width: settingsLinksList.width
                                            height: 36
                                            radius: 8
                                            shadow.size: 0
                                            color: overlayWin.wellBg
                                            border.width: 2
                                            border.color: overlayWin.wellBorder

                                            RowLayout {{
                                                anchors.fill: parent
                                                anchors.leftMargin: 6
                                                anchors.rightMargin: 6
                                                spacing: 6

                                                SlabBox {{
                                                    width: 26
                                                    height: 26
                                                    radius: 6
                                                    shadowOffset: 1
                                                    hoverLift: 0
                                                    borderWidth: 2
                                                    fillColor: overlayWin.accentHex(modelData.color)
                                                    borderColor: "#1C1B19"
                                                    pressed: iconCycMouse.pressed
                                                    hovered: iconCycMouse.containsMouse
                                                    SlabIcon {{
                                                        anchors.centerIn: parent.surfaceItem
                                                        width: 14
                                                        height: 14
                                                        source: Qt.resolvedUrl(overlayWin.linkIconFile(modelData.icon))
                                                    }}
                                                    MouseArea {{
                                                        id: iconCycMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: overlayWin.updateQuickLink(modelData.id, rowLabelInput.text, rowUrlInput.text, overlayWin.nextCycle(overlayWin.iconCycle, modelData.icon), modelData.color)
                                                    }}
                                                }}

                                                QQC2.TextField {{
                                                    id: rowLabelInput
                                                    Layout.preferredWidth: 108
                                                    Layout.preferredHeight: 26
                                                    text: String(modelData.label || "")
                                                    placeholderText: "Label"
                                                    maximumLength: 24
                                                    color: overlayWin.inkColor
                                                    placeholderTextColor: overlayWin.inputPlaceholder
                                                    selectionColor: overlayWin.marigoldColor
                                                    selectedTextColor: overlayWin.cInkOnAccent
                                                    verticalAlignment: TextInput.AlignVCenter
                                                    leftPadding: 6
                                                    rightPadding: 6
                                                    topPadding: 2
                                                    bottomPadding: 2
                                                    font.family: overlayWin.uiFont
                                                    font.pixelSize: 10
                                                    font.weight: Font.DemiBold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                    background: Kirigami.ShadowedRectangle {{
                                                        radius: 6
                                                        shadow.size: 0
                                                        color: overlayWin.inputBg
                                                        border.width: 2
                                                        border.color: rowLabelInput.activeFocus ? overlayWin.inputFocusBorder : overlayWin.inputBorder
                                                    }}
                                                    onAccepted: overlayWin.updateQuickLink(modelData.id, text, rowUrlInput.text, modelData.icon, modelData.color)
                                                    onEditingFinished: if (text !== String(modelData.label || "")) overlayWin.updateQuickLink(modelData.id, text, rowUrlInput.text, modelData.icon, modelData.color)
                                                }}

                                                QQC2.TextField {{
                                                    id: rowUrlInput
                                                    Layout.fillWidth: true
                                                    Layout.preferredHeight: 26
                                                    text: String(modelData.url || "")
                                                    placeholderText: "https://..."
                                                    maximumLength: 512
                                                    color: overlayWin.inkColor
                                                    placeholderTextColor: overlayWin.inputPlaceholder
                                                    selectionColor: overlayWin.marigoldColor
                                                    selectedTextColor: overlayWin.cInkOnAccent
                                                    verticalAlignment: TextInput.AlignVCenter
                                                    leftPadding: 6
                                                    rightPadding: 6
                                                    topPadding: 2
                                                    bottomPadding: 2
                                                    font.family: overlayWin.monoFont
                                                    font.pixelSize: 10
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                    background: Kirigami.ShadowedRectangle {{
                                                        radius: 6
                                                        shadow.size: 0
                                                        color: overlayWin.inputBg
                                                        border.width: 2
                                                        border.color: rowUrlInput.activeFocus ? overlayWin.inputFocusBorder : overlayWin.inputBorder
                                                    }}
                                                    onAccepted: overlayWin.updateQuickLink(modelData.id, rowLabelInput.text, text, modelData.icon, modelData.color)
                                                    onEditingFinished: if (text !== String(modelData.url || "")) overlayWin.updateQuickLink(modelData.id, rowLabelInput.text, text, modelData.icon, modelData.color)
                                                }}

                                                Rectangle {{
                                                    width: 18
                                                    height: 18
                                                    radius: 9
                                                    color: overlayWin.accentHex(modelData.color)
                                                    border.width: 2
                                                    border.color: "#1C1B19"
                                                    MouseArea {{
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: overlayWin.updateQuickLink(modelData.id, rowLabelInput.text, rowUrlInput.text, modelData.icon, overlayWin.nextCycle(overlayWin.colorCycle, modelData.color))
                                                    }}
                                                }}

                                                SlabBox {{
                                                    width: 26
                                                    height: 26
                                                    radius: 6
                                                    shadowOffset: 1
                                                    hoverLift: 0
                                                    borderWidth: 2
                                                    enabled: overlayWin.quickLinks.length > 1
                                                    opacity: overlayWin.quickLinks.length > 1 ? 1.0 : 0.4
                                                    fillColor: delLinkMouse.containsMouse ? overlayWin.dangerLightTint : overlayWin.surfaceColor
                                                    borderColor: overlayWin.frameColor
                                                    pressed: delLinkMouse.pressed
                                                    hovered: delLinkMouse.containsMouse
                                                    SlabIcon {{
                                                        anchors.centerIn: parent.surfaceItem
                                                        width: 13
                                                        height: 13
                                                        source: Qt.resolvedUrl((overlayWin.isDark && !delLinkMouse.containsMouse) ? "../icons/trash-chalk.svg" : "../icons/trash.svg")
                                                    }}
                                                    MouseArea {{
                                                        id: delLinkMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        enabled: overlayWin.quickLinks.length > 1
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: overlayWin.deleteQuickLink(modelData.id)
                                                    }}
                                                }}
                                            }}
                                        }}
                                    }}

                                    Text {{
                                        visible: overlayWin.linkError.length > 0
                                        text: overlayWin.linkError
                                        color: overlayWin.highTempColor
                                        font.family: overlayWin.uiFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}

                                    RowLayout {{
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 32
                                        spacing: 6

                                        SlabBox {{
                                            width: 28
                                            height: 28
                                            radius: 6
                                            shadowOffset: 1
                                            hoverLift: 0
                                            borderWidth: 2
                                            fillColor: overlayWin.accentHex(overlayWin.addLinkColor)
                                            borderColor: "#1C1B19"
                                            pressed: addIconMouse.pressed
                                            hovered: addIconMouse.containsMouse
                                            SlabIcon {{
                                                anchors.centerIn: parent.surfaceItem
                                                width: 14
                                                height: 14
                                                source: Qt.resolvedUrl(overlayWin.linkIconFile(overlayWin.addLinkIcon))
                                            }}
                                            MouseArea {{
                                                id: addIconMouse
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: overlayWin.addLinkIcon = overlayWin.nextCycle(overlayWin.iconCycle, overlayWin.addLinkIcon)
                                            }}
                                        }}

                                        QQC2.TextField {{
                                            id: addLinkLabelInput
                                            Layout.preferredWidth: 102
                                            Layout.preferredHeight: 28
                                            placeholderText: "Label"
                                            maximumLength: 24
                                            color: overlayWin.inkColor
                                            placeholderTextColor: overlayWin.inputPlaceholder
                                            selectionColor: overlayWin.marigoldColor
                                            selectedTextColor: overlayWin.cInkOnAccent
                                            verticalAlignment: TextInput.AlignVCenter
                                            leftPadding: 6
                                            rightPadding: 6
                                            topPadding: 2
                                            bottomPadding: 2
                                            font.family: overlayWin.uiFont
                                            font.pixelSize: 10
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            background: Kirigami.ShadowedRectangle {{
                                                radius: 6
                                                shadow.size: 0
                                                color: overlayWin.inputBg
                                                border.width: 2
                                                border.color: addLinkLabelInput.activeFocus ? overlayWin.inputFocusBorder : overlayWin.inputBorder
                                            }}
                                        }}

                                        QQC2.TextField {{
                                            id: addLinkUrlInput
                                            Layout.fillWidth: true
                                            Layout.preferredHeight: 28
                                            placeholderText: "https://..."
                                            maximumLength: 512
                                            color: overlayWin.inkColor
                                            placeholderTextColor: overlayWin.inputPlaceholder
                                            selectionColor: overlayWin.marigoldColor
                                            selectedTextColor: overlayWin.cInkOnAccent
                                            verticalAlignment: TextInput.AlignVCenter
                                            leftPadding: 6
                                            rightPadding: 6
                                            topPadding: 2
                                            bottomPadding: 2
                                            font.family: overlayWin.monoFont
                                            font.pixelSize: 10
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            background: Kirigami.ShadowedRectangle {{
                                                radius: 6
                                                shadow.size: 0
                                                color: overlayWin.inputBg
                                                border.width: 2
                                                border.color: addLinkUrlInput.activeFocus ? overlayWin.inputFocusBorder : overlayWin.inputBorder
                                            }}
                                            onAccepted: {{
                                                if (overlayWin.quickLinks.length < 8 && overlayWin.addQuickLink(addLinkLabelInput.text, addLinkUrlInput.text, overlayWin.addLinkIcon, overlayWin.addLinkColor)) {{
                                                    addLinkLabelInput.text = ""
                                                    addLinkUrlInput.text = ""
                                                }}
                                            }}
                                        }}

                                        Rectangle {{
                                            width: 18
                                            height: 18
                                            radius: 9
                                            color: overlayWin.accentHex(overlayWin.addLinkColor)
                                            border.width: 2
                                            border.color: "#1C1B19"
                                            MouseArea {{
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: overlayWin.addLinkColor = overlayWin.nextCycle(overlayWin.colorCycle, overlayWin.addLinkColor)
                                            }}
                                        }}

                                        SlabBox {{
                                            width: 68
                                            height: 28
                                            radius: overlayWin.rMicro
                                            shadowOffset: 2
                                            hoverLift: 0
                                            borderWidth: 2
                                            enabled: overlayWin.quickLinks.length < 8
                                            opacity: overlayWin.quickLinks.length < 8 ? 1.0 : 0.45
                                            fillColor: addLinkBtnMouse.containsMouse ? overlayWin.mintHoverTint : overlayWin.mintColor
                                            borderColor: "#1C1B19"
                                            pressed: addLinkBtnMouse.pressed
                                            hovered: addLinkBtnMouse.containsMouse
                                            Text {{
                                                anchors.centerIn: parent.surfaceItem
                                                text: "+ Add"
                                                color: overlayWin.cInkOnAccent
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            MouseArea {{
                                                id: addLinkBtnMouse
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                enabled: overlayWin.quickLinks.length < 8
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: {{
                                                    if (overlayWin.addQuickLink(addLinkLabelInput.text, addLinkUrlInput.text, overlayWin.addLinkIcon, overlayWin.addLinkColor)) {{
                                                        addLinkLabelInput.text = ""
                                                        addLinkUrlInput.text = ""
                                                    }}
                                                }}
                                            }}
                                        }}
                                    }}
                                }}
                            }}
                        }}

                        ColumnLayout {{
                            x: 556
                            y: 0
                            width: 456
                            height: 476
                            spacing: 10

                            Item {{
                                Layout.fillWidth: true
                                Layout.preferredHeight: 158
                                Kirigami.ShadowedRectangle {{
                                    x: overlayWin.cardShadow
                                    y: overlayWin.cardShadow
                                    width: parent.width - overlayWin.cardShadow
                                    height: parent.height - overlayWin.cardShadow
                                    radius: overlayWin.rCard
                                    shadow.size: 0
                                    color: overlayWin.shadowHardColor
                                }}
                                Kirigami.ShadowedRectangle {{
                                    x: 0
                                    y: 0
                                    width: parent.width - overlayWin.cardShadow
                                    height: parent.height - overlayWin.cardShadow
                                    radius: overlayWin.rCard
                                    shadow.size: 0
                                    color: overlayWin.surfaceColor
                                    border.width: overlayWin.cardBorderW
                                    border.color: overlayWin.frameColor

                                    ColumnLayout {{
                                        anchors.fill: parent
                                        anchors.margins: 12
                                        spacing: 8

                                        RowLayout {{
                                            Layout.fillWidth: true
                                            Text {{
                                                text: "Weather Location"
                                                color: overlayWin.inkColor
                                                font.family: overlayWin.uiFont
                                                font.pixelSize: 13
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            Item {{ Layout.fillWidth: true }}
                                            Row {{
                                                spacing: -2
                                                SlabBox {{
                                                    width: 34
                                                    height: 24
                                                    radius: 6
                                                    topRightRadius: 0
                                                    bottomRightRadius: 0
                                                    shadowOffset: 1
                                                    hoverLift: 0
                                                    borderWidth: 2
                                                    z: (sUnitCMouse.containsMouse || overlayWin.cfgTempUnit === "C") ? 2 : 0
                                                    fillColor: overlayWin.cfgTempUnit === "C" ? overlayWin.marigoldColor : (sUnitCMouse.containsMouse ? overlayWin.cHoverNeutral : overlayWin.wellBg)
                                                    borderColor: overlayWin.cfgTempUnit === "C" ? "#1C1B19" : overlayWin.frameColor
                                                    pressed: sUnitCMouse.pressed
                                                    hovered: sUnitCMouse.containsMouse
                                                    Text {{
                                                        x: parent.surfaceItem.x
                                                        y: parent.surfaceItem.y
                                                        width: parent.surfaceItem.width
                                                        height: parent.surfaceItem.height
                                                        horizontalAlignment: Text.AlignHCenter
                                                        verticalAlignment: Text.AlignVCenter
                                                        text: "°C"
                                                        color: overlayWin.cfgTempUnit === "C" ? overlayWin.cInkOnAccent : overlayWin.inkColor
                                                        font.family: overlayWin.monoFont
                                                        font.pixelSize: 10
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                    MouseArea {{
                                                        id: sUnitCMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: overlayWin.setCfg("temp_unit", "C")
                                                    }}
                                                }}
                                                SlabBox {{
                                                    width: 34
                                                    height: 24
                                                    radius: 6
                                                    topLeftRadius: 0
                                                    bottomLeftRadius: 0
                                                    shadowOffset: 1
                                                    hoverLift: 0
                                                    borderWidth: 2
                                                    z: (sUnitFMouse.containsMouse || overlayWin.cfgTempUnit === "F") ? 2 : 0
                                                    fillColor: overlayWin.cfgTempUnit === "F" ? overlayWin.marigoldColor : (sUnitFMouse.containsMouse ? overlayWin.cHoverNeutral : overlayWin.wellBg)
                                                    borderColor: overlayWin.cfgTempUnit === "F" ? "#1C1B19" : overlayWin.frameColor
                                                    pressed: sUnitFMouse.pressed
                                                    hovered: sUnitFMouse.containsMouse
                                                    Text {{
                                                        x: parent.surfaceItem.x
                                                        y: parent.surfaceItem.y
                                                        width: parent.surfaceItem.width
                                                        height: parent.surfaceItem.height
                                                        horizontalAlignment: Text.AlignHCenter
                                                        verticalAlignment: Text.AlignVCenter
                                                        text: "°F"
                                                        color: overlayWin.cfgTempUnit === "F" ? overlayWin.cInkOnAccent : overlayWin.inkColor
                                                        font.family: overlayWin.monoFont
                                                        font.pixelSize: 10
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                    MouseArea {{
                                                        id: sUnitFMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        cursorShape: Qt.PointingHandCursor
                                                        onClicked: overlayWin.setCfg("temp_unit", "F")
                                                    }}
                                                }}
                                            }}
                                        }}

                                        RowLayout {{
                                            Layout.fillWidth: true
                                            Text {{
                                                text: "Auto-detect city via IP"
                                                color: overlayWin.inkColor
                                                font.family: overlayWin.uiFont
                                                font.pixelSize: 11
                                                font.weight: Font.DemiBold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            Item {{ Layout.fillWidth: true }}
                                            SlabToggle {{
                                                checked: overlayWin.wIsAuto
                                                isDark: overlayWin.isDark
                                                accentColor: overlayWin.mintColor
                                                frameColor: overlayWin.frameColor
                                                offBg: overlayWin.wellBg
                                                onToggled: overlayWin.toggleAutoWeatherIp()
                                            }}
                                        }}

                                        RowLayout {{
                                            Layout.fillWidth: true
                                            spacing: 7
                                            QQC2.TextField {{
                                                id: settingsCityInput
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 30
                                                placeholderText: "City name (e.g. Pune, Tokyo, London)"
                                                color: overlayWin.inkColor
                                                placeholderTextColor: overlayWin.inputPlaceholder
                                                selectionColor: overlayWin.marigoldColor
                                                selectedTextColor: overlayWin.cInkOnAccent
                                                verticalAlignment: TextInput.AlignVCenter
                                                leftPadding: 8
                                                rightPadding: 8
                                                topPadding: 2
                                                bottomPadding: 2
                                                font.family: overlayWin.uiFont
                                                font.pixelSize: 11
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                                background: Kirigami.ShadowedRectangle {{
                                                    radius: overlayWin.rCtrl
                                                    shadow.size: 0
                                                    color: overlayWin.inputBg
                                                    border.width: 2
                                                    border.color: settingsCityInput.activeFocus ? overlayWin.inputFocusBorder : overlayWin.inputBorder
                                                }}
                                                onTextEdited: overlayWin.weatherCityDirty = true
                                                onAccepted: overlayWin.saveWeatherCity(text)
                                            }}
                                            SlabBox {{
                                                width: 82
                                                height: 30
                                                radius: overlayWin.rCtrl
                                                shadowOffset: 2
                                                hoverLift: 0
                                                borderWidth: 2
                                                fillColor: saveCityMouse.containsMouse ? overlayWin.skyHoverTint : overlayWin.skyColor
                                                borderColor: "#1C1B19"
                                                pressed: saveCityMouse.pressed
                                                hovered: saveCityMouse.containsMouse
                                                Text {{
                                                    anchors.centerIn: parent.surfaceItem
                                                    text: "Save City"
                                                    color: overlayWin.cInkOnAccent
                                                    font.family: overlayWin.monoFont
                                                    font.pixelSize: 10
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                                MouseArea {{
                                                    id: saveCityMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: overlayWin.saveWeatherCity(settingsCityInput.text)
                                                }}
                                            }}
                                        }}

                                        Text {{
                                            Layout.fillWidth: true
                                            wrapMode: Text.WordWrap
                                            text: "Auto uses IP lookup (geojs.io / ipwho.is) + Open-Meteo; saving a manual city disables IP lookup."
                                            color: overlayWin.mutedInk
                                            font.family: overlayWin.uiFont
                                            font.pixelSize: 10
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}
                                    }}
                                }}
                            }}

                            Item {{
                                Layout.fillWidth: true
                                Layout.preferredHeight: 150
                                Kirigami.ShadowedRectangle {{
                                    x: overlayWin.cardShadow
                                    y: overlayWin.cardShadow
                                    width: parent.width - overlayWin.cardShadow
                                    height: parent.height - overlayWin.cardShadow
                                    radius: overlayWin.rCard
                                    shadow.size: 0
                                    color: overlayWin.shadowHardColor
                                }}
                                Kirigami.ShadowedRectangle {{
                                    x: 0
                                    y: 0
                                    width: parent.width - overlayWin.cardShadow
                                    height: parent.height - overlayWin.cardShadow
                                    radius: overlayWin.rCard
                                    shadow.size: 0
                                    color: overlayWin.surfaceColor
                                    border.width: overlayWin.cardBorderW
                                    border.color: overlayWin.frameColor

                                    ColumnLayout {{
                                        anchors.fill: parent
                                        anchors.margins: 12
                                        spacing: 8

                                        Text {{
                                            text: "Overview Sections"
                                            color: overlayWin.inkColor
                                            font.family: overlayWin.uiFont
                                            font.pixelSize: 13
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}

                                        GridLayout {{
                                            Layout.fillWidth: true
                                            Layout.fillHeight: true
                                            columns: 2
                                            rowSpacing: 8
                                            columnSpacing: 16

                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Text {{ text: "Search Bar"; color: overlayWin.inkColor; font.family: overlayWin.uiFont; font.pixelSize: 11; font.weight: Font.DemiBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                                                Item {{ Layout.fillWidth: true }}
                                                SlabToggle {{ checked: overlayWin.modSearch; isDark: overlayWin.isDark; accentColor: overlayWin.marigoldColor; frameColor: overlayWin.frameColor; offBg: overlayWin.wellBg; onToggled: overlayWin.setCfg("modules.search", !overlayWin.modSearch) }}
                                            }}
                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Text {{ text: "Weather"; color: overlayWin.inkColor; font.family: overlayWin.uiFont; font.pixelSize: 11; font.weight: Font.DemiBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                                                Item {{ Layout.fillWidth: true }}
                                                SlabToggle {{ checked: overlayWin.modWeather; isDark: overlayWin.isDark; accentColor: overlayWin.skyColor; frameColor: overlayWin.frameColor; offBg: overlayWin.wellBg; onToggled: overlayWin.setCfg("modules.weather", !overlayWin.modWeather) }}
                                            }}
                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Text {{ text: "Now Playing"; color: overlayWin.inkColor; font.family: overlayWin.uiFont; font.pixelSize: 11; font.weight: Font.DemiBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                                                Item {{ Layout.fillWidth: true }}
                                                SlabToggle {{ checked: overlayWin.modMedia; isDark: overlayWin.isDark; accentColor: overlayWin.lilacColor; frameColor: overlayWin.frameColor; offBg: overlayWin.wellBg; onToggled: overlayWin.setCfg("modules.media", !overlayWin.modMedia) }}
                                            }}
                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Text {{ text: "Today / Tasks"; color: overlayWin.inkColor; font.family: overlayWin.uiFont; font.pixelSize: 11; font.weight: Font.DemiBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                                                Item {{ Layout.fillWidth: true }}
                                                SlabToggle {{ checked: overlayWin.modToday; isDark: overlayWin.isDark; accentColor: overlayWin.mintColor; frameColor: overlayWin.frameColor; offBg: overlayWin.wellBg; onToggled: overlayWin.setCfg("modules.today", !overlayWin.modToday) }}
                                            }}
                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Text {{ text: "Focus Timer"; color: overlayWin.inkColor; font.family: overlayWin.uiFont; font.pixelSize: 11; font.weight: Font.DemiBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                                                Item {{ Layout.fillWidth: true }}
                                                SlabToggle {{ checked: overlayWin.modTimer; isDark: overlayWin.isDark; accentColor: overlayWin.apricotColor; frameColor: overlayWin.frameColor; offBg: overlayWin.wellBg; onToggled: overlayWin.setCfg("modules.timer", !overlayWin.modTimer) }}
                                            }}
                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Text {{ text: "Quick Links"; color: overlayWin.inkColor; font.family: overlayWin.uiFont; font.pixelSize: 11; font.weight: Font.DemiBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                                                Item {{ Layout.fillWidth: true }}
                                                SlabToggle {{ checked: overlayWin.modLinks; isDark: overlayWin.isDark; accentColor: overlayWin.coralColor; frameColor: overlayWin.frameColor; offBg: overlayWin.wellBg; onToggled: overlayWin.setCfg("modules.links", !overlayWin.modLinks) }}
                                            }}
                                        }}
                                    }}
                                }}
                            }}

                            Item {{
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                Kirigami.ShadowedRectangle {{
                                    x: overlayWin.cardShadow
                                    y: overlayWin.cardShadow
                                    width: parent.width - overlayWin.cardShadow
                                    height: parent.height - overlayWin.cardShadow
                                    radius: overlayWin.rCard
                                    shadow.size: 0
                                    color: overlayWin.shadowHardColor
                                }}
                                Kirigami.ShadowedRectangle {{
                                    x: 0
                                    y: 0
                                    width: parent.width - overlayWin.cardShadow
                                    height: parent.height - overlayWin.cardShadow
                                    radius: overlayWin.rCard
                                    shadow.size: 0
                                    color: overlayWin.surfaceColor
                                    border.width: overlayWin.cardBorderW
                                    border.color: overlayWin.frameColor

                                    ColumnLayout {{
                                        anchors.fill: parent
                                        anchors.margins: 12
                                        spacing: 7

                                        RowLayout {{
                                            Layout.fillWidth: true
                                            Text {{
                                                text: "Hub Behavior & Style"
                                                color: overlayWin.inkColor
                                                font.family: overlayWin.uiFont
                                                font.pixelSize: 13
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            Item {{ Layout.fillWidth: true }}
                                            SlabBox {{
                                                width: 78
                                                height: 24
                                                radius: 6
                                                shadowOffset: 1
                                                hoverLift: 0
                                                borderWidth: 2
                                                fillColor: overlayWin.isDark ? (sThemeMouse.containsMouse ? overlayWin.lilacHoverTint : overlayWin.lilacColor) : (sThemeMouse.containsMouse ? overlayWin.yellowHoverTint : overlayWin.marigoldColor)
                                                borderColor: "#1C1B19"
                                                pressed: sThemeMouse.pressed
                                                hovered: sThemeMouse.containsMouse
                                                Row {{
                                                    anchors.centerIn: parent.surfaceItem
                                                    spacing: 5
                                                    SlabIcon {{
                                                        width: 12
                                                        height: 12
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/theme-moon-toggle.svg" : "../icons/theme-sun-toggle.svg")
                                                    }}
                                                    Text {{
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        text: overlayWin.isDark ? "Dark" : "Light"
                                                        color: overlayWin.cInkOnAccent
                                                        font.family: overlayWin.monoFont
                                                        font.pixelSize: 9
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                }}
                                                MouseArea {{
                                                    id: sThemeMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: {{
                                                        if (!overlayWin.themeSwitching) {{
                                                            overlayWin.themeSwitching = true
                                                            themeModeDs.connectSource(overlayWin.themeModeCmd())
                                                            themeSwitchResetTimer.restart()
                                                        }}
                                                    }}
                                                }}
                                            }}
                                        }}

                                        ColumnLayout {{
                                            Layout.fillWidth: true
                                            spacing: 10
                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Text {{ text: "24-hour clock"; color: overlayWin.inkColor; font.family: overlayWin.uiFont; font.pixelSize: 11; font.weight: Font.DemiBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                                                Item {{ Layout.fillWidth: true }}
                                                SlabToggle {{ checked: overlayWin.cfgClock24; isDark: overlayWin.isDark; accentColor: overlayWin.mintColor; frameColor: overlayWin.frameColor; offBg: overlayWin.wellBg; onToggled: overlayWin.setCfg("clock_24", !overlayWin.cfgClock24) }}
                                            }}
                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Text {{ text: "Close on launch"; color: overlayWin.inkColor; font.family: overlayWin.uiFont; font.pixelSize: 11; font.weight: Font.DemiBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                                                Item {{ Layout.fillWidth: true }}
                                                SlabToggle {{ checked: overlayWin.cfgCloseOnLaunch; isDark: overlayWin.isDark; accentColor: overlayWin.mintColor; frameColor: overlayWin.frameColor; offBg: overlayWin.wellBg; onToggled: overlayWin.setCfg("close_on_launch", !overlayWin.cfgCloseOnLaunch) }}
                                            }}
                                            RowLayout {{
                                                Layout.fillWidth: true
                                                Text {{ text: "Compact cards"; color: overlayWin.inkColor; font.family: overlayWin.uiFont; font.pixelSize: 11; font.weight: Font.DemiBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                                                Item {{ Layout.fillWidth: true }}
                                                SlabToggle {{ checked: overlayWin.cfgCompactCards; isDark: overlayWin.isDark; accentColor: overlayWin.skyColor; frameColor: overlayWin.frameColor; offBg: overlayWin.wellBg; onToggled: overlayWin.setCfg("compact_cards", !overlayWin.cfgCompactCards) }}
                                            }}

                                        }}

                                        Item {{ Layout.fillHeight: true }}

                                        Rectangle {{
                                            Layout.fillWidth: true
                                            Layout.preferredHeight: 1
                                            color: overlayWin.subtleRule
                                        }}

                                        RowLayout {{
                                            Layout.fillWidth: true
                                            Layout.preferredHeight: 20
                                            Text {{
                                                text: "Shortcut: Meta+Shift+D"
                                                color: overlayWin.mutedInk
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 9
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            Item {{ Layout.fillWidth: true }}
                                            Text {{
                                                visible: overlayWin.configSavedStamp.length > 0
                                                text: "Saved to hub_config.json"
                                                color: overlayWin.isDark ? "#63E6BE" : "#0D6440"
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 9
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            Item {{ Layout.fillWidth: true }}
                                            Text {{
                                                text: "Full Plasma Settings →"
                                                color: sysSetMouse.containsMouse ? overlayWin.inkColor : overlayWin.mutedInk
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 9
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                                MouseArea {{
                                                    id: sysSetMouse
                                                    anchors.fill: parent
                                                    anchors.margins: -3
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: overlayWin.launchAppCmd("nohup systemsettings >/dev/null 2>&1 &")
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
        }}
    }}
}}
"""

def build_main_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    dk = tokens.get("dark", {})
    rad = tokens["radii"]
    hb = tokens["hub"]
    return f"""import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.kirigami as Kirigami

PlasmoidItem {{
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    activationTogglesExpanded: false
    toolTipMainText: ""
    toolTipSubText: ""

    property bool hubOpen: false
    readonly property int chipSize: {hb['chip_size']}
    readonly property int rCtrl: {rad['radius_control']}
    readonly property int rCard: {rad['radius_card']}
    readonly property bool isDark: (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5
    readonly property color cInkOnAccent: "#1C1B19"
    readonly property color cHoverNeutral: isDark ? "{dk['hover_neutral']}" : "{c['tint_yellow']}"
    readonly property color cBorder: isDark ? "{dk['border_primary']}" : "{c['ink']}"
    readonly property string inkColor: isDark ? "{dk['ink_primary']}" : "{c['ink']}"
    readonly property string frameColor: isDark ? "{dk['border_primary']}" : "{c['ink']}"
    readonly property string shadowHardColor: isDark ? "{dk['shadow_hard']}" : "{c['ink']}"
    readonly property string surfaceColor: isDark ? "{dk['surface_topbar']}" : "{c['surface_topbar']}"
    readonly property string hoverTint: isDark ? "{dk['hover_neutral']}" : "{c['tint_yellow']}"
    readonly property string activeTint: "{c['accent_secondary']}"
    readonly property string tileYellow: "{c['accent_primary']}"
    readonly property string tileSky: "{c['pastel_sky']}"
    readonly property string tileCoral: "{c['pastel_coral']}"
    readonly property string tileMint: "{c['pastel_mint']}"

    implicitWidth: chipSize + 4
    implicitHeight: parent ? parent.height : 36
    Layout.minimumWidth: chipSize + 4
    Layout.preferredWidth: chipSize + 4
    Layout.maximumWidth: chipSize + 4
    Layout.minimumHeight: 36
    Layout.preferredHeight: 36
    Layout.maximumHeight: 36

    function toggleHub() {{
        hubOpen = !hubOpen
    }}

    function closeHub() {{
        hubOpen = false
    }}

    function launchDetached(cmd) {{
        cmdRunner.connectSource("sh -c " + shellQuote(cmd))
    }}

    function triggerScreenshot() {{
        hubOpen = false
        shotDelayTimer.restart()
    }}

    function triggerLockScreen() {{
        hubOpen = false
        lockDelayTimer.restart()
    }}

    function shellQuote(s) {{
        return "'" + String(s).replace(/'/g, "'\\\\''") + "'"
    }}

    Connections {{
        target: Plasmoid
        function onActivated() {{
            root.toggleHub()
        }}
    }}

    Timer {{
        id: shotDelayTimer
        interval: 220
        repeat: false
        onTriggered: root.launchDetached("nohup spectacle -r >/dev/null 2>&1 &")
    }}

    Timer {{
        id: lockDelayTimer
        interval: 120
        repeat: false
        onTriggered: root.launchDetached("loginctl lock-session")
    }}

    Plasma5Support.DataSource {{
        id: cmdRunner
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            disconnectSource(sourceName)
        }}
    }}

    Timer {{
        id: prewarmTimer
        interval: 300
        running: true
        repeat: false
        onTriggered: {{
            if (!hubLoader.item) {{
                hubLoader.setSource("HubOverlay.qml", {{ hubRoot: root, startOpen: root.hubOpen }})
                hubLoader.active = true
            }}
        }}
    }}

    Loader {{
        id: hubLoader
        active: false
        onStatusChanged: {{
            if (status === Loader.Error) {{
                console.warn("Slab Hub failed to load HubOverlay.qml; ensure qml6-module-org-kde-layershell is installed.")
                Qt.callLater(function() {{ root.hubOpen = false }})
            }}
        }}
    }}

    onHubOpenChanged: {{
        if (root.hubOpen) {{
            if (hubLoader.item) {{
                hubLoader.item.openOverlay()
            }} else {{
                hubLoader.setSource("HubOverlay.qml", {{ hubRoot: root, startOpen: true }})
                hubLoader.active = true
            }}
        }} else {{
            if (hubLoader.item) {{
                hubLoader.item.closeOverlay()
            }}
        }}
    }}

    onExpandedChanged: {{
        if (root.expanded) {{
            root.expanded = false
        }}
    }}

    fullRepresentation: Item {{
        visible: Plasmoid.configuration.showTopBarButton !== false
        implicitWidth: root.chipSize + 4
        implicitHeight: parent ? parent.height : 36
        Layout.minimumWidth: root.chipSize + 4
        Layout.preferredWidth: root.chipSize + 4
        Layout.maximumWidth: root.chipSize + 4
        Layout.minimumHeight: 36
        Layout.preferredHeight: 36
        Layout.maximumHeight: 36

        Kirigami.ShadowedRectangle {{
            visible: false
        }}

        SlabBox {{
            id: chipBox
            width: root.chipSize + 2
            height: root.chipSize + 2
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.verticalCenter: parent.verticalCenter
            anchors.verticalCenterOffset: 1
            radius: root.rCard
            shadowOffset: 2
            borderWidth: 2
            borderColor: root.frameColor
            shadowColor: root.shadowHardColor
            pressed: chipMouse.pressed
            hovered: chipMouse.containsMouse
            fillColor: root.hubOpen ? root.activeTint : (chipMouse.containsMouse ? root.hoverTint : root.surfaceColor)

            Item {{
                x: parent.surfaceItem.x + 4
                y: parent.surfaceItem.y + 4
                width: 22
                height: 22

                SlabIcon {{
                    anchors.fill: parent
                    source: Qt.resolvedUrl(root.hubOpen ? "../icons/hub-logo-light.svg" : (root.isDark ? "../icons/hub-logo-dark.svg" : "../icons/hub-logo-light.svg"))
                }}
            }}

            MouseArea {{
                id: chipMouse
                anchors.fill: parent
                hoverEnabled: true
                onClicked: root.toggleHub()
            }}
        }}
    }}
}}
"""


def _droplet_icon_bytes(ink: str = "#1C1B19") -> bytes:
    svg = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="16" height="16" viewBox="0 0 24 24" shape-rendering="geometricPrecision">\n'
        f'  <path d="M12 2.5C12 2.5 5 10.2 5 15C5 18.9 8.1 22 12 22C15.9 22 19 18.9 19 15C19 10.2 12 2.5 12 2.5Z" fill="none" stroke="{ink}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>\n'
        "</svg>\n"
    )
    return svg.encode("utf-8")


def _theme_toggle_icon_bytes(kind: str, ink: str = "#1C1B19") -> bytes:
    if kind == "moon":
        body = (
            f'<path d="M19.5 13.5C18.6 14.6 17.2 15.2 15.7 15.2C12.4 15.2 9.8 12.6 9.8 9.3C9.8 7.8 10.4 6.4 11.5 5.5C6.9 6 3.5 9.4 3.5 13.5C3.5 18 7 21.5 11.5 21.5C15.6 21.5 19 18.1 19.5 13.5Z" fill="none" stroke="{ink}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M18.5 2.5L19.1 4.4L21 5L19.1 5.6L18.5 7.5L17.9 5.6L16 5L17.9 4.4Z" fill="{ink}" stroke="none"/>'
            f'<path d="M21 9L21.4 10.1L22.5 10.5L21.4 10.9L21 12L20.6 10.9L19.5 10.5L20.6 10.1Z" fill="{ink}" stroke="none"/>'
        )
    else:
        body = f'<path d="M12 2.2V4.6M12 19.4V21.8M2.2 12H4.6M19.4 12H21.8M5.1 5.1L6.8 6.8M17.2 17.2L18.9 18.9M18.9 5.1L17.2 6.8M6.8 17.2L5.1 18.9" stroke="{ink}" stroke-width="1.8" stroke-linecap="round"/><circle cx="12" cy="12" r="4.2" fill="none" stroke="{ink}" stroke-width="1.8"/>'
    svg = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg version="1.1" width="24" height="24" viewBox="0 0 24 24" shape-rendering="geometricPrecision">\n'
        f"  {body}\n"
        "</svg>\n"
    )
    return svg.encode("utf-8")


def build_all_dashboard(tokens: dict[str, Any], root: Path) -> list[Path]:
    c = tokens["colors"]
    hb = tokens["hub"]
    base = root / "dist" / "plasmoids" / hb["applet_id"]
    files = {
        base / "metadata.json": build_metadata_json(tokens),
        base / "contents" / "config" / "main.xml": build_main_xml(tokens),
        base / "contents" / "config" / "config.qml": build_config_qml(),
        base / "contents" / "config" / "slab_widgets_manifest.json": build_widgets_manifest(tokens),
        base / "contents" / "ui" / "configGeneral.qml": build_config_general_qml(tokens),
        base / "contents" / "ui" / "SlabIcon.qml": build_slab_icon_qml(),
        base / "contents" / "ui" / "SlabBox.qml": build_slab_box_qml(tokens),
        base / "contents" / "ui" / "MprisBridge.qml": build_mpris_bridge_qml(),
        base / "contents" / "ui" / "VolumeBridge.qml": build_volume_bridge_qml(),
        base / "contents" / "ui" / "DisplayBridge.qml": build_display_bridge_qml(),
        base / "contents" / "ui" / "DndBridge.qml": build_dnd_bridge_qml(),
        base / "contents" / "ui" / "HubOverlay.qml": build_hub_overlay_qml(tokens),
        base / "contents" / "ui" / "main.qml": build_main_qml(tokens),
    }

    written: list[Path] = []
    for path, content in files.items():
        write_text(path, content)
        written.append(path)

    for helper_name in ("slab_sysinfo.py", "slab_weather.py", "slab_planner.py", "slab_widgets_mgr.py", "slab_theme_mode.py", "slab_timer_state.py", "slab_updates.py", "slab_hub_config.py"):
        h_src = root / "scripts" / helper_name
        h_dst = base / "contents" / "scripts" / helper_name
        h_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(h_src, h_dst)
        h_dst.chmod(0o755)
        written.append(h_dst)

    ink = c["ink"]
    icons_dir = base / "contents" / "icons"
    icons_dir.mkdir(parents=True, exist_ok=True)
    icon_specs = {
        "close.svg": ("Cancel01Icon", ink, 16),
        "settings.svg": ("Settings01Icon", ink, 16),
        "screenshot.svg": ("Camera01Icon", ink, 16),
        "lock.svg": ("SquareLock02Icon", ink, 16),
        "app-chrome.svg": ("ChromeIcon", ink, 18),
        "app-konsole.svg": ("ComputerTerminal01Icon", ink, 18),
        "app-dolphin.svg": ("Folder01Icon", ink, 18),
        "app-discover.svg": ("ShoppingBag01Icon", ink, 18),
        "app-settings.svg": ("Settings02Icon", ink, 18),
        "app-monitor.svg": ("Activity01Icon", ink, 18),
        "spec-header.svg": ("LaptopIcon", ink, 14),
        "spec-os.svg": ("LaptopIcon", ink, 14),
        "spec-de.svg": ("Layers01Icon", ink, 14),
        "spec-shell.svg": ("ComputerTerminal01Icon", ink, 14),
        "spec-host.svg": ("ComputerIcon", ink, 14),
        "spec-uptime.svg": ("Clock01Icon", ink, 14),
        "spec-pkg.svg": ("PackageIcon", ink, 14),
        "pin.svg": ("Location01Icon", ink, 12),
        "vol-high.svg": ("VolumeHighIcon", ink, 18),
        "vol-mute.svg": ("VolumeMute01Icon", ink, 18),
        "sun.svg": ("Sun03Icon", ink, 18),
        "media-prev.svg": ("PreviousIcon", ink, 16),
        "media-play.svg": ("PlayIcon", ink, 18),
        "media-pause.svg": ("PauseIcon", ink, 18),
        "media-next.svg": ("NextIcon", ink, 16),
        "media-disc.svg": ("DiscIcon", ink, 44),
        "media-note.svg": ("MusicNote01Icon", ink, 44),
        "meter-cpu.svg": ("CpuIcon", ink, 13),
        "meter-ram.svg": ("Database01Icon", ink, 13),
        "meter-disk.svg": ("HardDriveIcon", ink, 13),
        "link-github.svg": ("GithubIcon", ink, 20),
        "link-youtube.svg": ("YoutubeIcon", ink, 20),
        "link-reddit.svg": ("RedditIcon", ink, 20),
        "link-gmail.svg": ("Mail01Icon", ink, 20),
        "link-gemini.svg": ("SparklesIcon", ink, 20),
        "link-fedora.svg": ("Globe02Icon", ink, 20),
        "check-done.svg": ("CheckmarkCircle02Icon", ink, 16),
        "cal-event.svg": ("Calendar03Icon", ink, 11),
        "w-clock.svg": ("Clock01Icon", ink, 20),
        "w-media.svg": ("DiscIcon", ink, 20),
        "w-notes.svg": ("Note01Icon", ink, 20),
        "w-timer.svg": ("Timer01Icon", ink, 20),
        "upload.svg": ("Upload01Icon", ink, 18),
        "sparkle.svg": ("SparklesIcon", ink, 16),
        "tab-overview.svg": ("LayoutGridIcon", ink, 14),
        "tab-widgets.svg": ("Layers01Icon", ink, 14),
        "tab-settings.svg": ("SlidersHorizontalIcon", ink, 14),
        "search.svg": ("Search01Icon", ink, 16),
        "plus.svg": ("PlusSignIcon", ink, 14),
        "trash.svg": ("Delete02Icon", ink, 13),
        "edit.svg": ("Edit02Icon", ink, 14),
        "refresh.svg": ("RefreshIcon", ink, 14),
        "dnd-off.svg": ("Notification01Icon", ink, 14),
        "dnd-on.svg": ("NotificationOff01Icon", ink, 14),
        "bat-full.svg": ("BatteryFullIcon", ink, 14),
        "bat-chg.svg": ("BatteryCharging01Icon", ink, 14),
        "updates.svg": ("Download04Icon", ink, 14),
        "link-code.svg": ("CodeIcon", ink, 20),
        "link-music.svg": ("MusicNote01Icon", ink, 20),
        "arrow-right.svg": ("ArrowRight01Icon", ink, 14),
        "check.svg": ("Tick02Icon", ink, 11),
    }
    for stale_name in ("w-meters.svg", "w-meters-chalk.svg", "w-weather.svg", "w-weather-chalk.svg", "w-sticker.svg", "w-sticker-chalk.svg", "sticker-demo-cat.png"):
        stale_path = icons_dir / stale_name
        if stale_path.is_file():
            stale_path.unlink()
    for fname, (icon_name, stroke_col, px_sz) in icon_specs.items():
        ip = icons_dir / fname
        ip.write_bytes(render_hugeicon_svg(icon_name, size=px_sz, stroke=stroke_col, stroke_width=2.0))
        written.append(ip)
    for toggle_name, toggle_kind in (("theme-moon-toggle.svg", "moon"), ("theme-sun-toggle.svg", "sun")):
        tp = icons_dir / toggle_name
        tp.write_bytes(_theme_toggle_icon_bytes(toggle_kind))
        written.append(tp)
    dp = icons_dir / "droplet.svg"
    dp.write_bytes(_droplet_icon_bytes(ink))
    written.append(dp)

    from build_widgets import tonearm_svg as _tonearm_bytes

    tonearm_path = icons_dir / "tonearm.svg"
    tonearm_path.write_bytes(_tonearm_bytes())
    written.append(tonearm_path)
    hp = icons_dir / "hub-grid.svg"
    hp.write_bytes(slab_brand.hub_grid_bytes(tokens))
    written.append(hp)
    for logo_name, logo_dark in (("hub-logo-light.svg", False), ("hub-logo-dark.svg", True)):
        lp = icons_dir / logo_name
        lp.write_bytes(slab_brand.logo_glyph_bytes(logo_dark))
        written.append(lp)
    for emblem_name, emblem_dark in (("hub-logo-emblem-light.svg", False), ("hub-logo-emblem-dark.svg", True)):
        ep = icons_dir / emblem_name
        ep.write_bytes(slab_brand.logo_emblem_bytes(tokens, emblem_dark))
        written.append(ep)


    weather_kinds = (
        "clear-day",
        "clear-night",
        "partly-cloudy-day",
        "partly-cloudy-night",
        "overcast",
        "fog",
        "drizzle",
        "rain",
        "heavy-rain",
        "thunderstorm",
        "snow",
    )
    for wk in weather_kinds:
        wp = icons_dir / f"weather-{wk}.svg"
        wp.write_bytes(_render_weather_icon(wk, c))
        written.append(wp)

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
    return written


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    tokens_data = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    out = build_all_dashboard(tokens_data, root_dir)
    print(f"Built {len(out)} Slab Hub dashboard applet files.")
