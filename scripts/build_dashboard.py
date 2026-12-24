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
            "sizeLabel": "248\u00d7224",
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
        interval: 1000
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
        if (model.currentPlayer.position !== undefined && model.currentPlayer.SetPosition) {
            model.currentPlayer.position = targetUs
        } else if (model.currentPlayer.Seek) {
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


def build_hub_overlay_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    dk = tokens.get("dark", {})
    t = tokens["typography"]
    rad = tokens["radii"]
    hb = tokens["hub"]
    return f"""import QtQuick
import QtQuick.Layouts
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

    function scaleFor(w, h) {{
        if (!isFinite(w) || !isFinite(h) || w < 320 || h < 240) {{
            return 1.0
        }}
        return Math.max(0.5, Math.min(1.0, (w - 24) / hubW, (h - 24) / hubH))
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

    Window {{
        id: overlayWin
        property var hubRoot: overlayRoot.hubRoot
        visible: true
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
        LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityOnDemand
        LayerShell.Window.scope: "slab-hub"
        readonly property bool isDark: hubRoot ? hubRoot.isDark : (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5
    readonly property color cInkOnAccent: "#1C1B19"
    readonly property color cHoverNeutral: isDark ? "{dk['hover_neutral']}" : "{c['tint_yellow']}"
    readonly property color cBorder: isDark ? "{dk['border_primary']}" : "{c['ink']}"

        readonly property int availW: (screen && screen.width > 0) ? screen.width : 1366
        readonly property int availH: (screen && screen.height > 0) ? screen.height : 768
        readonly property real hubScale: overlayRoot.scaleFor(availW, availH)
    readonly property int rPopup: {rad['radius_popup']}
    readonly property int rInner: {rad['radius_popup_inner']}
    readonly property int rCard: {rad['radius_card']}
    readonly property int rCtrl: {rad['radius_control']}
    readonly property int rMicro: {rad['radius_micro']}

    readonly property string canvasColor: isDark ? "{dk['surface_canvas']}" : "{c['canvas']}"
    readonly property string canvasAltColor: isDark ? "{dk['surface_sidebar_recessed']}" : "{c['canvas_alt']}"
    readonly property string surfaceColor: isDark ? "{dk['surface_card']}" : "{c['surface']}"
    readonly property string inkColor: isDark ? "{dk['ink_primary']}" : "{c['ink']}"
    readonly property string frameColor: isDark ? "{dk['border_primary']}" : "{c['ink']}"
    readonly property string shadowHardColor: isDark ? "{dk['shadow_hard']}" : "{c['ink']}"
    readonly property string mutedInk: isDark ? "{dk['ink_muted']}" : "{c['ink_inactive']}"
    readonly property string subtleRule: isDark ? "{dk['border_subtle']}" : "{c['divider_subtle']}"
    readonly property string coralColor: "{c['pastel_coral']}"
    readonly property string marigoldColor: "{c['accent_primary']}"
    readonly property string yellowHoverTint: "#FFEB99"
    readonly property string dangerLightTint: "#FFA8A8"
    readonly property string mintColor: "{c['pastel_mint']}"
    readonly property string skyColor: "{c['pastel_sky']}"
    readonly property string lilacColor: "{c['pastel_lilac']}"
    readonly property string apricotColor: "{c['pastel_apricot']}"
    readonly property string dangerPressColor: "{c['accent_danger_pressed']}"
    readonly property string selectionSoft: isDark ? "{dk['hover_neutral']}" : "{c['accent_selection_soft']}"
    readonly property string tintYellow: "{c['tint_yellow']}"
    readonly property string tintCoral: "{c['tint_coral']}"
    readonly property string tintMint: "{c['tint_mint']}"
    readonly property string tintPeriwinkle: "{c['tint_periwinkle']}"
    readonly property string brightFillColor: "{c['accent_primary']}"
    readonly property string meterDiskFill: "{c['pastel_sky']}"
    readonly property string unfilledSeg: isDark ? "{dk['surface_muted']}" : "{c['surface_topbar_muted']}"
    readonly property string uiFont: "{t['ui_font']}"
    readonly property string monoFont: "{t['mono_font']}"

    property int activeTab: Plasmoid.configuration.lastTab !== undefined ? Number(Plasmoid.configuration.lastTab) : 0
    property bool wasActivated: false

    property string specUser: ""
    property string specFullName: "Slab User"
    property string specHost: "localhost"
    property string specOs: "Loading..."
    property string specDesktop: "Plasma 6"
    property string specShell: "bash"
    property string specUptime: "0m"
    property string specPackages: "..."
    property string specAvatar: ""

    property int cpuPct: 12
    property int ramPct: 45
    property int diskPct: 32

    property int wTemp: 24
    property bool wTempValid: false
    property int wHigh: 27
    property int wLow: 18
    property string wCond: "Clear Sky"
    property string wIcon: "clear-day"
    property string wCity: "Local"
    property bool wNeedsCity: false
    property int wHum: 50
    property int wWind: 8

    property var upNextItems: []
    property int upNextOpenCount: 0
    property string hoveredLinkCaption: "Click any shortcut to open in browser"
    property var widgetManifestItems: []
    property var activeWidgetIds: []
    property var installedWidgetIds: []
    readonly property var widgetDisplayItems: widgetManifestItems
    readonly property var coreRowItems: widgetManifestItems.slice(0, 3)
    readonly property var timerCardItem: widgetManifestItems.length > 3 ? widgetManifestItems[3] : ({{}})
    readonly property string cPreviewWell: isDark ? "#141311" : "#E6DEC9"
    readonly property string cInnerBorder: isDark ? "#3E3A34" : "#DDD4C5"
    property bool themeSwitching: false
    readonly property string themeModeScript: Qt.resolvedUrl("../scripts/slab_theme_mode.py").toString().replace("file://", "")

    property string clockHour: Qt.formatTime(new Date(), "HH")
    property string clockMin: Qt.formatTime(new Date(), "mm")
    property string dateWeekday: Qt.formatDate(new Date(), "dddd").toUpperCase()
    property string dateShort: Qt.formatDate(new Date(), "MMM d").toUpperCase()

    readonly property string sysinfoScript: Qt.resolvedUrl("../scripts/slab_sysinfo.py").toString().replace("file://", "")
    readonly property string weatherScript: Qt.resolvedUrl("../scripts/slab_weather.py").toString().replace("file://", "")
    readonly property string plannerScript: Qt.resolvedUrl("../scripts/slab_planner.py").toString().replace("file://", "")
    readonly property string manifestPath: Qt.resolvedUrl("../config/slab_widgets_manifest.json").toString().replace("file://", "")
    readonly property string widgetsMgrScript: Qt.resolvedUrl("../scripts/slab_widgets_mgr.py").toString().replace("file://", "")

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

    readonly property int volPct: (volLoader.item && volLoader.item.available) ? volLoader.item.volumePercent : 50
    readonly property bool volMuted: (volLoader.item && volLoader.item.muted) ? true : false
    readonly property bool brightAvail: dispLoader.item !== null && Boolean(dispLoader.item.brightnessAvailable)
    readonly property int brightPct: dispLoader.item ? dispLoader.item.brightnessLevel : 50

    function shellQuote(s) {{
        return "'" + String(s).replace(/'/g, "'\\\\''") + "'"
    }}

    function closeHub() {{
        if (hubRoot) hubRoot.closeHub()
    }}

    function formatMicros(us) {{
        if (!us || us <= 0) return "0:00"
        var sec = Math.floor(us / 1000000)
        var m = Math.floor(sec / 60)
        var s = sec % 60
        return m + ":" + (s < 10 ? "0" + s : s)
    }}

    function initialsFromName(name) {{
        var parts = String(name || "SL").trim().split(/\\s+/)
        if (parts.length >= 2) {{
            return (parts[0].charAt(0) + parts[parts.length - 1].charAt(0)).toUpperCase()
        }}
        return String(name || "SL").slice(0, 2).toUpperCase()
    }}

    function formatEventDateTag(dateKey, evTime) {{
        var now = new Date()
        var todayKey = Qt.formatDate(now, "yyyy-MM-dd")
        var tmr = new Date(now.getTime() + 86400000)
        var tmrKey = Qt.formatDate(tmr, "yyyy-MM-dd")
        var prefix = ""
        if (dateKey === todayKey) {{
            prefix = "Today"
        }} else if (dateKey === tmrKey) {{
            prefix = "Tomorrow"
        }} else {{
            var p = dateKey.split("-")
            var dt = new Date(Number(p[0]), Number(p[1]) - 1, Number(p[2]))
            prefix = Qt.formatDate(dt, "MMM d")
        }}
        return evTime && evTime.length > 0 ? (prefix + " " + evTime) : prefix
    }}

    function applyPlannerData(obj) {{
        if (!obj) return
        var items = []
        var todayKey = Qt.formatDate(new Date(), "yyyy-MM-dd")
        var evMap = obj.events || {{}}
        var dateKeys = Object.keys(evMap).sort()
        for (var i = 0; i < dateKeys.length; i++) {{
            var dk = dateKeys[i]
            if (dk < todayKey) continue
            var dayList = evMap[dk] || []
            for (var j = 0; j < dayList.length; j++) {{
                var ev = dayList[j]
                items.push({{
                    kind: "event",
                    itemId: String(ev.id || ""),
                    title: String(ev.title || "Reminder"),
                    tag: formatEventDateTag(dk, String(ev.time || "")),
                    done: false
                }})
            }}
        }}
        var tasks = obj.tasks || []
        for (var k = 0; k < tasks.length; k++) {{
            var tk = tasks[k]
            if (!tk.done) {{
                items.push({{
                    kind: "task",
                    itemId: String(tk.id || ""),
                    title: String(tk.text || "Task"),
                    tag: "Task",
                    done: false
                }})
            }}
        }}
        overlayWin.upNextItems = items
        overlayWin.upNextOpenCount = items.length
    }}

    function refreshClock() {{
        var now = new Date()
        overlayWin.clockHour = Qt.formatTime(now, "HH")
        overlayWin.clockMin = Qt.formatTime(now, "mm")
        overlayWin.dateWeekday = Qt.formatDate(now, "dddd").toUpperCase()
        overlayWin.dateShort = Qt.formatDate(now, "MMM d").toUpperCase()
    }}

    function loadManifest() {{
        manifestDs.connectSource("python3 " + shellQuote(sysinfoScript) + " --manifest " + shellQuote(manifestPath))
    }}

    function launchAppCmd(cmdStr) {{
        if (hubRoot) hubRoot.launchDetached(cmdStr)
        closeHub()
    }}

    function launchBrowser() {{
        var script = "def=$(xdg-settings get default-web-browser 2>/dev/null); if command -v google-chrome >/dev/null 2>&1; then nohup google-chrome >/dev/null 2>&1 & elif command -v google-chrome-stable >/dev/null 2>&1; then nohup google-chrome-stable >/dev/null 2>&1 & elif [ -n \\"$def\\" ]; then nohup gtk-launch \\"$def\\" >/dev/null 2>&1 & else nohup xdg-open https:// >/dev/null 2>&1 & fi"
        if (hubRoot) hubRoot.launchDetached(script)
        closeHub()
    }}

    function openUrl(urlStr) {{
        if (hubRoot) hubRoot.launchDetached("nohup xdg-open " + shellQuote(urlStr) + " >/dev/null 2>&1 &")
        closeHub()
    }}

    function toggleTask(tid) {{
        plannerDs.connectSource("python3 " + shellQuote(plannerScript) + " toggle-task " + shellQuote(tid))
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
        if (id.indexOf("weather") >= 0) return 42
        if (id.indexOf("notes") >= 0) return 42
        if (id.indexOf("media") >= 0) return 42
        if (id.indexOf("timer") >= 0) return 42
        return 32
    }}

    onActiveTabChanged: {{ Plasmoid.configuration.lastTab = activeTab; if (activeTab === 1) {{ refreshWidgetState() }} }}

    onActiveChanged: {{
        if (overlayWin.active) {{
            wasActivated = true
        }} else if (wasActivated) {{
            closeHub()
        }}
    }}

    Component.onCompleted: {{
        refreshClock()
        loadManifest()
        specsDs.connectSource("python3 " + shellQuote(sysinfoScript) + " --specs")
        metersDs.connectSource("python3 " + shellQuote(sysinfoScript) + " --meters")
        weatherDs.connectSource("python3 " + shellQuote(weatherScript))
        plannerDs.connectSource("python3 " + shellQuote(plannerScript) + " load")
        refreshWidgetState()
        keyScope.forceActiveFocus()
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
                }} catch (e) {{
                }}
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
                    overlayWin.cpuPct = Number(obj.cpu || 0)
                    overlayWin.ramPct = Number(obj.ram || 0)
                    overlayWin.diskPct = Number(obj.disk || 0)
                }} catch (e) {{
                }}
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
                    var hi = (obj.temp_max !== null && obj.temp_max !== undefined) ? Math.round(Number(obj.temp_max)) : curT
                    var lo = (obj.temp_min !== null && obj.temp_min !== undefined) ? Math.round(Number(obj.temp_min)) : curT
                    if (obj.temp_max === undefined && obj.hourly && obj.hourly.length > 0) {{
                        for (var i = 0; i < obj.hourly.length; i++) {{
                            var ht = Math.round(Number(obj.hourly[i].temp || curT))
                            if (ht > hi) hi = ht
                            if (ht < lo) lo = ht
                        }}
                    }}
                    overlayWin.wHigh = hi
                    overlayWin.wLow = lo
                    overlayWin.wCond = String(obj.condition || "Clear Sky")
                    overlayWin.wIcon = String(obj.icon || "clear-day")
                    overlayWin.wNeedsCity = Boolean(obj.needs_city)
                    overlayWin.wCity = String(obj.city || (obj.needs_city ? "Set City" : "Local"))
                    overlayWin.wHum = Math.round(Number(obj.humidity || 0))
                    overlayWin.wWind = Math.round(Number(obj.wind_kmh || 0))
                }} catch (e) {{
                }}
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
                    if (obj && obj.widgets) {{
                        overlayWin.widgetManifestItems = obj.widgets
                    }}
                }} catch (e) {{
                }}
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
                    var obj = JSON.parse(raw)
                    overlayWin.applyPlannerData(obj)
                }} catch (e) {{
                }}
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

    Timer {{
        id: themeSwitchResetTimer
        interval: 4000
        running: false
        repeat: false
        onTriggered: overlayWin.themeSwitching = false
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
                }} catch (e) {{
                }}
            }}
            disconnectSource(sourceName)
        }}
    }}

    Timer {{
        interval: 2500
        running: overlayWin.visible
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
            scale: overlayWin.hubScale
            transformOrigin: Item.TopLeft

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

            Item {{
                id: hubContent
                x: 14
                y: 12
                width: 1012
                height: 532

                Item {{
                    id: headerBar
                    x: 0
                    y: 0
                    width: 1012
                    height: 36

                    Row {{
                        x: 0
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 10

                        Item {{
                            width: 26
                            height: 26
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

                        Kirigami.ShadowedRectangle {{
                            width: 176
                            height: 32
                            radius: 10
                            shadow.size: 0
                            color: overlayWin.isDark ? "#2F2C27" : "#F2ECE1"
                            border.width: 2
                            border.color: overlayWin.cBorder
                            anchors.verticalCenter: parent.verticalCenter

                            Kirigami.ShadowedRectangle {{
                                id: hubTabPill
                                x: overlayWin.activeTab === 0 ? 3 : 89
                                y: 3
                                width: 84
                                height: 26
                                radius: 7
                                shadow.size: 0
                                color: overlayWin.marigoldColor
                                border.width: 1.5
                                border.color: "#1C1B19"
                                Behavior on x {{
                                    NumberAnimation {{ duration: 160; easing.type: Easing.OutCubic }}
                                }}
                                Behavior on width {{
                                    NumberAnimation {{ duration: 160; easing.type: Easing.OutCubic }}
                                }}
                            }}

                            Row {{
                                x: 3
                                y: 3
                                spacing: 2

                                Item {{
                                    width: 84
                                    height: 26

                                    Rectangle {{
                                        anchors.fill: parent
                                        radius: 7
                                        color: overlayWin.activeTab === 0 ? overlayWin.marigoldColor : (ovSegMouse.containsMouse ? (overlayWin.isDark ? "#3A3630" : "#E8E0D2") : overlayWin.canvasAltColor)
                                        Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                    }}
                                    Text {{
                                        anchors.centerIn: parent
                                        text: "Overview"
                                        color: overlayWin.activeTab === 0 ? overlayWin.cInkOnAccent : overlayWin.inkColor
                                        font.family: overlayWin.uiFont
                                        font.pixelSize: 11
                                        font.weight: overlayWin.activeTab === 0 || ovSegMouse.containsMouse ? Font.Bold : Font.DemiBold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                    MouseArea {{
                                        id: ovSegMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: overlayWin.activeTab = 0
                                    }}
                                }}

                                Item {{
                                    width: 84
                                    height: 26

                                    Rectangle {{
                                        anchors.fill: parent
                                        radius: 7
                                        color: overlayWin.activeTab === 1 ? overlayWin.marigoldColor : (wgSegMouse.containsMouse ? (overlayWin.isDark ? "#3A3630" : "#E8E0D2") : overlayWin.canvasAltColor)
                                        Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                    }}
                                    Text {{
                                        anchors.centerIn: parent
                                        text: "Widgets"
                                        color: overlayWin.activeTab === 1 ? overlayWin.cInkOnAccent : overlayWin.inkColor
                                        font.family: overlayWin.uiFont
                                        font.pixelSize: 11
                                        font.weight: overlayWin.activeTab === 1 || wgSegMouse.containsMouse ? Font.Bold : Font.DemiBold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                    MouseArea {{
                                        id: wgSegMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: overlayWin.activeTab = 1
                                    }}
                                }}
                            }}
                        }}
                    }}

                    Row {{
                        anchors.right: parent.right
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 10

                        Text {{
                            text: "Meta+Shift+D · Esc"
                            color: overlayWin.mutedInk
                            font.family: overlayWin.monoFont
                            font.pixelSize: 10
                            font.weight: Font.Medium
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                            anchors.verticalCenter: parent.verticalCenter
                        }}

                        SlabBox {{
                            width: 30
                            height: 30
                            radius: overlayWin.rCtrl
                            hoverLift: 1
                            shadowOffset: 2
                            borderWidth: 2
                            fillColor: closeMouse.pressed ? overlayWin.dangerPressColor : (closeMouse.containsMouse ? overlayWin.dangerLightTint : overlayWin.surfaceColor)
                            borderColor: overlayWin.frameColor
                            pressed: closeMouse.pressed
                            hovered: closeMouse.containsMouse
                            anchors.verticalCenter: parent.verticalCenter

                            SlabIcon {{
                                x: parent.surfaceItem.x + 6
                                y: parent.surfaceItem.y + 6
                                width: 16
                                height: 16
                                source: Qt.resolvedUrl((overlayWin.isDark && !closeMouse.containsMouse && !closeMouse.pressed) ? "../icons/close-chalk.svg" : "../icons/close.svg")
                            }}

                            MouseArea {{
                                id: closeMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                onClicked: overlayWin.closeHub()
                            }}
                        }}
                    }}
                }}

                Item {{
                    id: overviewCanvas
                    opacity: overlayWin.activeTab === 0 ? 1.0 : 0.0
                    enabled: overlayWin.activeTab === 0
                    Behavior on opacity {{
                        NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                    }}
                    x: 0
                    y: 44
                    width: 1012
                    height: 488

                    Item {{
                        id: leftRail
                        x: 0
                        y: 0
                        width: 206
                        height: 488

                        Kirigami.ShadowedRectangle {{
                            id: profileCard
                            x: 0
                            y: 0
                            width: 206
                            height: 166
                            radius: overlayWin.rCard
                            shadow.size: 0
                            color: overlayWin.surfaceColor
                            border.width: 1.5
                            border.color: overlayWin.frameColor

                            Item {{
                                x: 75
                                y: 12
                                width: 56
                                height: 56

                                Kirigami.ShadowedRectangle {{
                                    anchors.fill: parent
                                    radius: overlayWin.rInner
                                    shadow.size: 0
                                    color: overlayWin.tintYellow
                                    border.width: 2
                                    border.color: overlayWin.frameColor

                                    Image {{
                                        id: hubAvatarImg
                                        anchors.fill: parent
                                        anchors.margins: 4
                                        visible: false
                                        source: overlayWin.specAvatar.length > 0 ? ("file://" + overlayWin.specAvatar) : ""
                                        fillMode: Image.PreserveAspectCrop
                                        smooth: true
                                        asynchronous: false
                                        layer.enabled: true
                                    }}

                                    Rectangle {{
                                        id: hubAvatarMask
                                        anchors.fill: parent
                                        anchors.margins: 4
                                        radius: Math.max(2, overlayWin.rInner - 4)
                                        color: "#000000"
                                        visible: false
                                        layer.enabled: true
                                    }}

                                    MultiEffect {{
                                        anchors.fill: parent
                                        anchors.margins: 4
                                        visible: overlayWin.specAvatar.length > 0 && hubAvatarImg.status === Image.Ready
                                        source: hubAvatarImg
                                        maskSource: hubAvatarMask
                                        maskEnabled: true
                                        maskThresholdMin: 0.5
                                        maskSpreadAtMin: 1.0
                                    }}

                                    Text {{
                                        visible: overlayWin.specAvatar.length === 0
                                        anchors.centerIn: parent
                                        text: overlayWin.initialsFromName(overlayWin.specFullName)
                                        color: overlayWin.cInkOnAccent
                                        font.family: overlayWin.uiFont
                                        font.pixelSize: 20
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}

                                    Rectangle {{
                                        anchors.fill: parent
                                        radius: overlayWin.rInner
                                        color: "transparent"
                                        border.width: 2
                                        border.color: overlayWin.frameColor
                                        z: 50
                                    }}
                                }}
                            }}

                            Text {{
                                x: 12
                                y: 74
                                width: 182
                                horizontalAlignment: Text.AlignHCenter
                                elide: Text.ElideRight
                                text: overlayWin.specFullName
                                color: overlayWin.inkColor
                                font.family: overlayWin.uiFont
                                font.pixelSize: 13
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}

                            Text {{
                                x: 12
                                y: 94
                                width: 182
                                horizontalAlignment: Text.AlignHCenter
                                elide: Text.ElideRight
                                text: overlayWin.specUser + "@" + overlayWin.specHost
                                color: overlayWin.mutedInk
                                font.family: overlayWin.monoFont
                                font.pixelSize: 10
                                font.weight: Font.Medium
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}

                            Row {{
                                x: 24
                                y: 120
                                spacing: 10

                                Repeater {{
                                    model: [
                                        {{ act: "theme", icon: "../icons/theme-moon-toggle.svg" }},
                                        {{ act: "shot", icon: (overlayWin.isDark ? "../icons/screenshot-chalk.svg" : "../icons/screenshot.svg") }},
                                        {{ act: "lock", icon: (overlayWin.isDark ? "../icons/lock-chalk.svg" : "../icons/lock.svg") }}
                                    ]

                                    SlabBox {{
                                        required property var modelData
                                        width: 46
                                        height: 32
                                        radius: overlayWin.rCtrl
                                        hoverLift: 0
                                        shadowOffset: 2
                                        borderWidth: 2
                                        fillColor: modelData.act === "theme" ? (overlayWin.isDark ? (profBtnMouse.containsMouse ? "#DFC4FA" : "#CFA8F5") : (profBtnMouse.containsMouse ? "#FFE066" : "#FFF3BF")) : (profBtnMouse.containsMouse ? overlayWin.cHoverNeutral : overlayWin.surfaceColor)
                                        borderColor: modelData.act === "theme" ? "#1C1B19" : overlayWin.frameColor
                                        pressed: profBtnMouse.pressed
                                        hovered: profBtnMouse.containsMouse

                                        SlabIcon {{
                                            x: parent.surfaceItem.x + 14
                                            y: parent.surfaceItem.y + 7
                                            width: 16
                                            height: 16
                                            source: Qt.resolvedUrl(modelData.act === "theme" ? (overlayWin.isDark ? "../icons/theme-moon-toggle.svg" : "../icons/theme-sun-toggle.svg") : modelData.icon)
                                        }}

                                        MouseArea {{
                                            id: profBtnMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: {{
                                                if (modelData.act === "theme") {{
                                                    if (!overlayWin.themeSwitching) {{
                                                        overlayWin.themeSwitching = true
                                                        themeModeDs.connectSource(overlayWin.themeModeCmd())
                                                        themeSwitchResetTimer.restart()
                                                    }}
                                                }} else if (modelData.act === "shot") {{
                                                    if (overlayWin.hubRoot) overlayWin.hubRoot.triggerScreenshot()
                                                }} else if (modelData.act === "lock") {{
                                                    if (overlayWin.hubRoot) overlayWin.hubRoot.triggerLockScreen()
                                                }}
                                            }}
                                        }}
                                    }}
                                }}
                            }}
                        }}

                        Kirigami.ShadowedRectangle {{
                            id: appStackCard
                            x: 0
                            y: 176
                            width: 206
                            height: 312
                            radius: overlayWin.rCard
                            shadow.size: 0
                            color: overlayWin.surfaceColor
                            border.width: 1.5
                            border.color: overlayWin.frameColor

                            Column {{
                                x: 11
                                y: 10
                                spacing: 8

                                Repeater {{
                                    model: [
                                        {{ label: "Chrome", icon: (overlayWin.isDark ? "../icons/app-chrome-chalk.svg" : "../icons/app-chrome.svg"), appIcon: "google-chrome", cmd: "__browser__" }},
                                        {{ label: "Konsole", icon: (overlayWin.isDark ? "../icons/app-konsole-chalk.svg" : "../icons/app-konsole.svg"), appIcon: "utilities-terminal", cmd: "nohup konsole >/dev/null 2>&1 &" }},
                                        {{ label: "Dolphin", icon: (overlayWin.isDark ? "../icons/app-dolphin-chalk.svg" : "../icons/app-dolphin.svg"), appIcon: "system-file-manager", cmd: "nohup dolphin >/dev/null 2>&1 &" }},
                                        {{ label: "Discover", icon: (overlayWin.isDark ? "../icons/app-discover-chalk.svg" : "../icons/app-discover.svg"), appIcon: "plasmadiscover", cmd: "nohup plasma-discover >/dev/null 2>&1 &" }},
                                        {{ label: "Settings", icon: (overlayWin.isDark ? "../icons/app-settings-chalk.svg" : "../icons/app-settings.svg"), appIcon: "preferences-system", cmd: "nohup systemsettings >/dev/null 2>&1 &" }},
                                        {{ label: "Monitor", icon: (overlayWin.isDark ? "../icons/app-monitor-chalk.svg" : "../icons/app-monitor.svg"), appIcon: "utilities-system-monitor", cmd: "nohup plasma-systemmonitor >/dev/null 2>&1 &" }}
                                    ]

                                    SlabBox {{
                                        required property var modelData
                                        width: 184
                                        height: 42
                                        radius: overlayWin.rCtrl
                                        hoverLift: 0
                                        shadowOffset: 2
                                        borderWidth: 2
                                        fillColor: appPillMouse.containsMouse ? overlayWin.cHoverNeutral : overlayWin.surfaceColor
                                        borderColor: overlayWin.frameColor
                                        pressed: appPillMouse.pressed
                                        hovered: appPillMouse.containsMouse

                                        Row {{
                                            x: parent.surfaceItem.x + 10
                                            y: parent.surfaceItem.y + 7
                                            spacing: 10

                                            SlabIcon {{
                                                width: 26
                                                height: 26
                                                source: Qt.resolvedUrl(modelData.icon)
                                                anchors.verticalCenter: parent.verticalCenter
                                                visible: !appRealIcon.valid
                                            }}

                                            Kirigami.Icon {{
                                                id: appRealIcon
                                                width: 26
                                                height: 26
                                                source: modelData.appIcon
                                                anchors.verticalCenter: parent.verticalCenter
                                                visible: valid
                                            }}

                                            Text {{
                                                text: modelData.label
                                                color: overlayWin.inkColor
                                                font.family: overlayWin.uiFont
                                                font.pixelSize: 13
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                                anchors.verticalCenter: parent.verticalCenter
                                            }}
                                        }}

                                        MouseArea {{
                                            id: appPillMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: {{
                                                if (modelData.cmd === "__browser__") {{
                                                    overlayWin.launchBrowser()
                                                }} else {{
                                                    overlayWin.launchAppCmd(modelData.cmd)
                                                }}
                                            }}
                                        }}
                                    }}
                                }}
                            }}
                        }}
                    }}

                    Item {{
                        id: rightCanvas
                        x: 216
                        y: 0
                        width: 796
                        height: 488

                        Item {{
                            id: row1
                            x: 0
                            y: 0
                            width: 796
                            height: 172

                            Item {{
                                id: col1
                                x: 0
                                y: 0
                                width: 286
                                height: 172

                                Kirigami.ShadowedRectangle {{
                                    id: clockCard
                                    x: 0
                                    y: 0
                                    width: 286
                                    height: 68
                                    radius: overlayWin.rCard
                                    shadow.size: 0
                                    color: overlayWin.surfaceColor
                                    border.width: 1.5
                                    border.color: overlayWin.frameColor

                                    Row {{
                                        anchors.centerIn: parent
                                        spacing: 6

                                        Kirigami.ShadowedRectangle {{
                                            width: 56
                                            height: 48
                                            radius: overlayWin.rCtrl
                                            shadow.size: 0
                                            color: overlayWin.tintYellow
                                            border.width: 2
                                            border.color: overlayWin.frameColor
                                            anchors.verticalCenter: parent.verticalCenter

                                            Text {{
                                                anchors.centerIn: parent
                                                text: overlayWin.clockHour
                                                color: "#1C1B19"
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 24
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                        }}

                                        Text {{
                                            text: ":"
                                            color: overlayWin.inkColor
                                            font.family: overlayWin.monoFont
                                            font.pixelSize: 22
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            anchors.verticalCenter: parent.verticalCenter
                                        }}

                                        Kirigami.ShadowedRectangle {{
                                            width: 56
                                            height: 48
                                            radius: overlayWin.rCtrl
                                            shadow.size: 0
                                            color: overlayWin.tintYellow
                                            border.width: 2
                                            border.color: overlayWin.frameColor
                                            anchors.verticalCenter: parent.verticalCenter

                                            Text {{
                                                anchors.centerIn: parent
                                                text: overlayWin.clockMin
                                                color: "#1C1B19"
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 24
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                        }}

                                        Item {{
                                            width: 4
                                            height: 1
                                        }}

                                        Item {{
                                            width: 102
                                            height: 48
                                            anchors.verticalCenter: parent.verticalCenter

                                            Kirigami.ShadowedRectangle {{
                                                x: 0
                                                y: 0
                                                width: 102
                                                height: 18
                                                radius: 0
                                                corners.topLeftRadius: overlayWin.rCtrl
                                                corners.topRightRadius: overlayWin.rCtrl
                                                shadow.size: 0
                                                color: overlayWin.coralColor
                                                border.width: 2
                                                border.color: overlayWin.frameColor

                                                Text {{
                                                    anchors.centerIn: parent
                                                    text: overlayWin.dateWeekday
                                                    color: overlayWin.cInkOnAccent
                                                    font.family: overlayWin.uiFont
                                                    font.pixelSize: 9
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                            }}

                                            Kirigami.ShadowedRectangle {{
                                                x: 0
                                                y: 16
                                                width: 102
                                                height: 32
                                                radius: 0
                                                corners.bottomLeftRadius: overlayWin.rCtrl
                                                corners.bottomRightRadius: overlayWin.rCtrl
                                                shadow.size: 0
                                                color: overlayWin.surfaceColor
                                                border.width: 2
                                                border.color: overlayWin.frameColor

                                                Text {{
                                                    anchors.centerIn: parent
                                                    text: overlayWin.dateShort
                                                    color: overlayWin.inkColor
                                                    font.family: overlayWin.monoFont
                                                    font.pixelSize: 14
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                            }}
                                        }}
                                    }}
                                }}

                                Kirigami.ShadowedRectangle {{
                                    id: weatherCard
                                    x: 0
                                    y: 76
                                    width: 286
                                    height: 96
                                    radius: overlayWin.rCard
                                    shadow.size: 0
                                    color: overlayWin.surfaceColor
                                    border.width: 1.5
                                    border.color: overlayWin.frameColor

                                    Kirigami.ShadowedRectangle {{
                                        x: 12
                                        y: 12
                                        width: 44
                                        height: 44
                                        radius: overlayWin.rCtrl
                                        shadow.size: 0
                                        color: overlayWin.skyColor
                                        border.width: 1.5
                                        border.color: overlayWin.frameColor

                                        SlabIcon {{
                                            width: 28
                                            height: 28
                                            anchors.centerIn: parent
                                            source: Qt.resolvedUrl("../icons/weather-" + overlayWin.wIcon + ".svg")
                                        }}
                                    }}

                                    Text {{
                                        x: 66
                                        y: 12
                                        width: 132
                                        text: (overlayWin.wNeedsCity || !overlayWin.wTempValid) ? "--°C" : (overlayWin.wTemp + "°C")
                                        color: overlayWin.inkColor
                                        font.family: overlayWin.monoFont
                                        font.pixelSize: 22
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}

                                    Text {{
                                        x: 66
                                        y: 39
                                        width: 132
                                        elide: Text.ElideRight
                                        text: overlayWin.wCond
                                        color: overlayWin.mutedInk
                                        font.family: overlayWin.uiFont
                                        font.pixelSize: 11
                                        font.weight: Font.DemiBold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}

                                    Column {{
                                        anchors.right: parent.right
                                        anchors.rightMargin: 12
                                        y: 16
                                        spacing: 3

                                        Text {{
                                            anchors.right: parent.right
                                            text: (!overlayWin.wTempValid ? "HIGH --°" : ("HIGH " + overlayWin.wHigh + "°"))
                                            color: overlayWin.inkColor
                                            font.family: overlayWin.monoFont
                                            font.pixelSize: 10
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}

                                        Text {{
                                            anchors.right: parent.right
                                            text: (!overlayWin.wTempValid ? "LOW --°" : ("LOW " + overlayWin.wLow + "°"))
                                            color: overlayWin.mutedInk
                                            font.family: overlayWin.monoFont
                                            font.pixelSize: 10
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}
                                    }}

                                    Kirigami.ShadowedRectangle {{
                                        x: 12
                                        y: 64
                                        width: 262
                                        height: 22
                                        radius: 6
                                        shadow.size: 0
                                        color: overlayWin.canvasColor
                                        border.width: 1
                                        border.color: overlayWin.subtleRule

                                        Row {{
                                            x: 8
                                            anchors.verticalCenter: parent.verticalCenter
                                            spacing: 4

                                            SlabIcon {{
                                                width: 12
                                                height: 12
                                                source: Qt.resolvedUrl((overlayWin.isDark ? "../icons/pin-chalk.svg" : "../icons/pin.svg"))
                                                anchors.verticalCenter: parent.verticalCenter
                                            }}

                                            Text {{
                                                width: 118
                                                elide: Text.ElideRight
                                                text: overlayWin.wNeedsCity ? "Set City" : overlayWin.wCity
                                                color: overlayWin.inkColor
                                                font.family: overlayWin.uiFont
                                                font.pixelSize: 10
                                                font.weight: Font.DemiBold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                                anchors.verticalCenter: parent.verticalCenter
                                            }}
                                        }}

                                        Text {{
                                            anchors.right: parent.right
                                            anchors.rightMargin: 8
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: overlayWin.wNeedsCity ? "--% · -- km/h" : (overlayWin.wHum + "% · " + overlayWin.wWind + " km/h")
                                            color: overlayWin.mutedInk
                                            font.family: overlayWin.monoFont
                                            font.pixelSize: 10
                                            font.weight: Font.Medium
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}
                                    }}
                                }}
                            }}

                            Kirigami.ShadowedRectangle {{
                                id: slidersCol
                                x: 296
                                y: 0
                                width: 82
                                height: 172
                                radius: overlayWin.rCard
                                shadow.size: 0
                                color: overlayWin.surfaceColor
                                border.width: 1.5
                                border.color: overlayWin.frameColor

                                Kirigami.ShadowedRectangle {{
                                    id: volSliderPill
                                    x: 8
                                    y: 6
                                    width: 66
                                    height: 76
                                    radius: overlayWin.rCard
                                    shadow.size: 0
                                    color: overlayWin.canvasColor
                                    border.width: 2
                                    border.color: overlayWin.frameColor

                                    readonly property int clampedPct: overlayWin.volMuted ? 0 : Math.max(0, Math.min(100, overlayWin.volPct))
                                    readonly property int fillH: clampedPct <= 0 ? 0 : Math.max(10, Math.round(72 * clampedPct / 100.0))

                                    Kirigami.ShadowedRectangle {{
                                        id: volFillRect
                                        visible: volSliderPill.fillH > 0
                                        x: 2
                                        y: 2 + (72 - volSliderPill.fillH)
                                        width: 62
                                        height: volSliderPill.fillH
                                        radius: 0
                                        corners.bottomLeftRadius: 8
                                        corners.bottomRightRadius: 8
                                        corners.topLeftRadius: volSliderPill.clampedPct >= 95 ? 8 : 0
                                        corners.topRightRadius: volSliderPill.clampedPct >= 95 ? 8 : 0
                                        shadow.size: 0
                                        color: overlayWin.skyColor
                                        border.width: 0
                                        Behavior on height {{
                                            enabled: !volMouse.dragging
                                            NumberAnimation {{ duration: 130; easing.type: Easing.OutCubic }}
                                        }}
                                        Behavior on y {{
                                            enabled: !volMouse.dragging
                                            NumberAnimation {{ duration: 130; easing.type: Easing.OutCubic }}
                                        }}
                                    }}

                                    SlabIcon {{
                                        width: 18
                                        height: 18
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        y: 12
                                        source: Qt.resolvedUrl(overlayWin.isDark ? (overlayWin.volMuted ? "../icons/vol-mute-chalk.svg" : "../icons/vol-high-chalk.svg") : (overlayWin.volMuted ? "../icons/vol-mute.svg" : "../icons/vol-high.svg"))
                                    }}

                                    Text {{
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        y: 50
                                        text: overlayWin.volMuted ? "MUTE" : (overlayWin.volPct + "%")
                                        color: overlayWin.cInkOnAccent
                                        font.family: overlayWin.monoFont
                                        font.pixelSize: 11
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}

                                    MouseArea {{
                                        id: volMouse
                                        anchors.fill: parent
                                        property bool dragging: false
                                        function updateVol(my) {{
                                            if (!volLoader.item) return
                                            var ratio = 1.0 - Math.max(0.0, Math.min(1.0, my / height))
                                            volLoader.item.setVolumePercent(Math.round(ratio * 100))
                                        }}
                                        onPressed: function(mouse) {{ dragging = true; updateVol(mouse.y) }}
                                        onReleased: dragging = false
                                        onCanceled: dragging = false
                                        onPositionChanged: function(mouse) {{ if (pressed) updateVol(mouse.y) }}
                                        onWheel: function(wheel) {{
                                            if (!volLoader.item) return
                                            var delta = wheel.angleDelta.y > 0 ? 5 : -5
                                            volLoader.item.setVolumePercent(overlayWin.volPct + delta)
                                        }}
                                    }}
                                }}

                                Kirigami.ShadowedRectangle {{
                                    id: brightSliderPill
                                    x: 8
                                    y: 90
                                    width: 66
                                    height: 76
                                    radius: overlayWin.rCard
                                    shadow.size: 0
                                    opacity: overlayWin.brightAvail ? 1.0 : 0.45
                                    color: overlayWin.canvasColor
                                    border.width: 2
                                    border.color: overlayWin.frameColor

                                    readonly property int clampedPct: Math.max(0, Math.min(100, overlayWin.brightPct))
                                    readonly property int fillH: clampedPct <= 0 ? 0 : Math.max(10, Math.round(72 * clampedPct / 100.0))

                                    Kirigami.ShadowedRectangle {{
                                        id: brightFillRect
                                        visible: brightSliderPill.fillH > 0
                                        x: 2
                                        y: 2 + (72 - brightSliderPill.fillH)
                                        width: 62
                                        height: brightSliderPill.fillH
                                        radius: 0
                                        corners.bottomLeftRadius: 8
                                        corners.bottomRightRadius: 8
                                        corners.topLeftRadius: brightSliderPill.clampedPct >= 95 ? 8 : 0
                                        corners.topRightRadius: brightSliderPill.clampedPct >= 95 ? 8 : 0
                                        shadow.size: 0
                                        color: overlayWin.brightFillColor
                                        border.width: 0
                                        Behavior on height {{
                                            enabled: !brightMouse.dragging
                                            NumberAnimation {{ duration: 130; easing.type: Easing.OutCubic }}
                                        }}
                                        Behavior on y {{
                                            enabled: !brightMouse.dragging
                                            NumberAnimation {{ duration: 130; easing.type: Easing.OutCubic }}
                                        }}
                                    }}

                                    SlabIcon {{
                                        width: 18
                                        height: 18
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        y: 12
                                        source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/sun-chalk.svg" : "../icons/sun.svg")
                                    }}

                                    Text {{
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        y: 50
                                        text: overlayWin.brightAvail ? (overlayWin.brightPct + "%") : "N/A"
                                        color: overlayWin.cInkOnAccent
                                        font.family: overlayWin.monoFont
                                        font.pixelSize: 11
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}

                                    MouseArea {{
                                        id: brightMouse
                                        anchors.fill: parent
                                        enabled: overlayWin.brightAvail
                                        property bool dragging: false
                                        function updateBright(my) {{
                                            if (!dispLoader.item) return
                                            var ratio = 1.0 - Math.max(0.0, Math.min(1.0, my / height))
                                            dispLoader.item.setBrightnessPercent(Math.round(5 + ratio * 95))
                                        }}
                                        onPressed: function(mouse) {{ dragging = true; updateBright(mouse.y) }}
                                        onReleased: dragging = false
                                        onCanceled: dragging = false
                                        onPositionChanged: function(mouse) {{ if (pressed) updateBright(mouse.y) }}
                                        onWheel: function(wheel) {{
                                            if (!dispLoader.item) return
                                            var delta = wheel.angleDelta.y > 0 ? 5 : -5
                                            dispLoader.item.setBrightnessPercent(overlayWin.brightPct + delta)
                                        }}
                                    }}
                                }}
                            }}

                            Kirigami.ShadowedRectangle {{
                                id: specsCard
                                x: 388
                                y: 0
                                width: 408
                                height: 172
                                radius: overlayWin.rCard
                                shadow.size: 0
                                color: overlayWin.surfaceColor
                                border.width: 1.5
                                border.color: overlayWin.frameColor

                                Row {{
                                    x: 13
                                    y: 10
                                    spacing: 6

                                    SlabIcon {{
                                        width: 14
                                        height: 14
                                        source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/spec-header-chalk.svg" : "../icons/spec-header.svg")
                                        anchors.verticalCenter: parent.verticalCenter
                                    }}

                                    Text {{
                                        text: "System Specs"
                                        color: overlayWin.inkColor
                                        font.family: overlayWin.uiFont
                                        font.pixelSize: 12
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                        anchors.verticalCenter: parent.verticalCenter
                                    }}
                                }}

                                Rectangle {{
                                    x: 13
                                    y: 30
                                    width: 382
                                    height: 1
                                    color: overlayWin.subtleRule
                                }}

                                Grid {{
                                    x: 13
                                    y: 38
                                    columns: 3
                                    rowSpacing: 8
                                    columnSpacing: 8

                                    Repeater {{
                                        model: [
                                            {{ label: "OS", val: overlayWin.specOs, icon: "../icons/spec-os.svg", chipBg: overlayWin.tintCoral }},
                                            {{ label: "DESKTOP", val: overlayWin.specDesktop, icon: "../icons/spec-de.svg", chipBg: overlayWin.tintYellow }},
                                            {{ label: "SHELL", val: overlayWin.specShell, icon: "../icons/spec-shell.svg", chipBg: overlayWin.tintMint }},
                                            {{ label: "HOST", val: overlayWin.specHost, icon: "../icons/spec-host.svg", chipBg: overlayWin.tintPeriwinkle }},
                                            {{ label: "UPTIME", val: overlayWin.specUptime, icon: "../icons/spec-uptime.svg", chipBg: overlayWin.apricotColor }},
                                            {{ label: "PACKAGES", val: overlayWin.specPackages, icon: (overlayWin.isDark ? "../icons/spec-pkg-chalk.svg" : "../icons/spec-pkg.svg"), chipBg: overlayWin.canvasAltColor }}
                                        ]

                                        Kirigami.ShadowedRectangle {{
                                            required property var modelData
                                            width: 122
                                            height: 56
                                            radius: overlayWin.rCtrl
                                            shadow.size: 0
                                            color: overlayWin.canvasColor
                                            border.width: 1.5
                                            border.color: overlayWin.frameColor

                                            Kirigami.ShadowedRectangle {{
                                                x: 8
                                                y: 8
                                                width: 24
                                                height: 24
                                                radius: 6
                                                shadow.size: 0
                                                color: modelData.chipBg
                                                border.width: 1
                                                border.color: overlayWin.frameColor

                                                SlabIcon {{
                                                    width: 14
                                                    height: 14
                                                    anchors.centerIn: parent
                                                    source: Qt.resolvedUrl(modelData.icon)
                                                }}
                                            }}

                                            Text {{
                                                x: 38
                                                y: 14
                                                width: 76
                                                elide: Text.ElideRight
                                                text: modelData.label
                                                color: overlayWin.mutedInk
                                                font.family: overlayWin.uiFont
                                                font.pixelSize: 9
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}

                                            Text {{
                                                x: 8
                                                y: 36
                                                width: 106
                                                elide: Text.ElideRight
                                                text: modelData.val
                                                color: overlayWin.inkColor
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 11
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                        }}
                                    }}
                                }}
                            }}
                        }}

                        Item {{
                            id: row2
                            x: 0
                            y: 182
                            width: 796
                            height: 172

                            Kirigami.ShadowedRectangle {{
                                id: mediaCard
                                x: 0
                                y: 0
                                width: 378
                                height: 172
                                radius: overlayWin.rCard
                                shadow.size: 0
                                color: overlayWin.mediaPlaying ? overlayWin.selectionSoft : overlayWin.surfaceColor
                                border.width: 1.5
                                border.color: overlayWin.frameColor

                                Kirigami.ShadowedRectangle {{
                                    x: 14
                                    y: 32
                                    width: 108
                                    height: 108
                                    radius: overlayWin.rCard
                                    shadow.size: 0
                                    color: overlayWin.lilacColor
                                    border.width: 0

                                    Image {{
                                        id: hubArtImg
                                        anchors.fill: parent
                                        anchors.margins: 2
                                        visible: false
                                        source: overlayWin.mediaArtUrl
                                        fillMode: Image.PreserveAspectCrop
                                        smooth: true
                                        asynchronous: true
                                        layer.enabled: true
                                    }}

                                    Rectangle {{
                                        id: hubArtMask
                                        anchors.fill: parent
                                        anchors.margins: 2
                                        radius: Math.max(2, overlayWin.rCard - 2)
                                        color: "#000000"
                                        visible: false
                                        layer.enabled: true
                                    }}

                                    MultiEffect {{
                                        anchors.fill: parent
                                        anchors.margins: 2
                                        visible: overlayWin.mediaArtUrl.length > 0 && hubArtImg.status === Image.Ready
                                        source: hubArtImg
                                        maskSource: hubArtMask
                                        maskEnabled: true
                                        maskThresholdMin: 0.5
                                        maskSpreadAtMin: 1.0
                                    }}

                                    SlabIcon {{
                                        visible: overlayWin.mediaArtUrl.length === 0
                                        width: 44
                                        height: 44
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl(overlayWin.hasActiveTrack ? "../icons/media-note.svg" : "../icons/media-disc.svg")
                                    }}

                                    Rectangle {{
                                        anchors.fill: parent
                                        radius: overlayWin.rCard
                                        color: "transparent"
                                        border.width: 2
                                        border.color: overlayWin.frameColor
                                        z: 50
                                    }}
                                }}

                                Text {{
                                    x: 136
                                    y: 30
                                    width: 228
                                    elide: Text.ElideRight
                                    text: overlayWin.mediaTitle
                                    color: overlayWin.inkColor
                                    font.family: overlayWin.uiFont
                                    font.pixelSize: 15
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}

                                Text {{
                                    x: 136
                                    y: 52
                                    width: 228
                                    elide: Text.ElideRight
                                    text: overlayWin.mediaSubtitle
                                    color: overlayWin.mutedInk
                                    font.family: overlayWin.uiFont
                                    font.pixelSize: 11
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}

                                Item {{
                                    id: seekRow
                                    x: 136
                                    y: 78
                                    width: 228
                                    height: 16

                                    Text {{
                                        x: 0
                                        width: 36
                                        anchors.verticalCenter: parent.verticalCenter
                                        text: overlayWin.formatMicros(overlayWin.mediaPosMicros)
                                        color: overlayWin.mutedInk
                                        font.family: overlayWin.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Medium
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}

                                    Item {{
                                        id: seekDotsWrap
                                        x: 40
                                        width: 140
                                        height: 14
                                        anchors.verticalCenter: parent.verticalCenter

                                        Row {{
                                            anchors.centerIn: parent
                                            spacing: 3

                                            Repeater {{
                                                model: 14
                                                Rectangle {{
                                                    required property int index
                                                    readonly property bool filled: overlayWin.hasActiveTrack && ((index + 0.5) / 14.0) <= overlayWin.mediaProgress
                                                    width: 8
                                                    height: 6
                                                    radius: 3
                                                    color: filled ? overlayWin.coralColor : overlayWin.unfilledSeg
                                                    Behavior on color {{ ColorAnimation {{ duration: 130; easing.type: Easing.OutCubic }} }}
                                                }}
                                            }}
                                        }}

                                        MouseArea {{
                                            anchors.fill: parent
                                            onClicked: function(mouse) {{
                                                if (mprisLoader.item) {{
                                                    mprisLoader.item.seekRatio(mouse.x / width)
                                                }}
                                            }}
                                        }}
                                    }}

                                    Text {{
                                        anchors.right: parent.right
                                        width: 36
                                        horizontalAlignment: Text.AlignRight
                                        anchors.verticalCenter: parent.verticalCenter
                                        text: overlayWin.formatMicros(overlayWin.mediaLenMicros)
                                        color: overlayWin.mutedInk
                                        font.family: overlayWin.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Medium
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                }}

                                Row {{
                                    x: 190
                                    y: 112
                                    spacing: 10

                                    SlabBox {{
                                        width: 32
                                        height: 32
                                        radius: overlayWin.rCard
                                        hoverLift: 0
                                        shadowOffset: 2
                                        borderWidth: 2
                                        fillColor: prevMouse.containsMouse ? overlayWin.cHoverNeutral : overlayWin.surfaceColor
                                        borderColor: overlayWin.frameColor
                                        pressed: prevMouse.pressed
                                        hovered: prevMouse.containsMouse
                                        anchors.verticalCenter: parent.verticalCenter

                                        SlabIcon {{
                                            x: parent.surfaceItem.x + 7
                                            y: parent.surfaceItem.y + 7
                                            width: 16
                                            height: 16
                                            source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/media-prev-chalk.svg" : "../icons/media-prev.svg")
                                        }}

                                        MouseArea {{
                                            id: prevMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: if (mprisLoader.item) mprisLoader.item.previous()
                                        }}
                                    }}

                                    SlabBox {{
                                        width: 36
                                        height: 36
                                        radius: overlayWin.rCard
                                        hoverLift: 0
                                        shadowOffset: 2
                                        borderWidth: 2
                                        fillColor: playMouse.containsMouse && !playMouse.pressed ? overlayWin.yellowHoverTint : overlayWin.marigoldColor
                                        borderColor: overlayWin.frameColor
                                        pressed: playMouse.pressed
                                        hovered: playMouse.containsMouse
                                        anchors.verticalCenter: parent.verticalCenter

                                        SlabIcon {{
                                            x: parent.surfaceItem.x + 8
                                            y: parent.surfaceItem.y + 8
                                            width: 18
                                            height: 18
                                            source: Qt.resolvedUrl(overlayWin.mediaPlaying ? "../icons/media-pause.svg" : "../icons/media-play.svg")
                                        }}

                                        MouseArea {{
                                            id: playMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: if (mprisLoader.item) mprisLoader.item.playPause()
                                        }}
                                    }}

                                    SlabBox {{
                                        width: 32
                                        height: 32
                                        radius: overlayWin.rCard
                                        hoverLift: 0
                                        shadowOffset: 2
                                        borderWidth: 2
                                        fillColor: nextMouse.containsMouse ? overlayWin.cHoverNeutral : overlayWin.surfaceColor
                                        borderColor: overlayWin.frameColor
                                        pressed: nextMouse.pressed
                                        hovered: nextMouse.containsMouse
                                        anchors.verticalCenter: parent.verticalCenter

                                        SlabIcon {{
                                            x: parent.surfaceItem.x + 7
                                            y: parent.surfaceItem.y + 7
                                            width: 16
                                            height: 16
                                            source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/media-next-chalk.svg" : "../icons/media-next.svg")
                                        }}

                                        MouseArea {{
                                            id: nextMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: if (mprisLoader.item) mprisLoader.item.next()
                                        }}
                                    }}
                                }}
                            }}

                            Kirigami.ShadowedRectangle {{
                                id: metersCard
                                x: 388
                                y: 0
                                width: 408
                                height: 172
                                radius: overlayWin.rCard
                                shadow.size: 0
                                color: overlayWin.surfaceColor
                                border.width: 1.5
                                border.color: overlayWin.frameColor

                                Row {{
                                    x: 14
                                    y: 12
                                    spacing: 6

                                    SlabIcon {{
                                        width: 14
                                        height: 14
                                        source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/spec-header-chalk.svg" : "../icons/spec-header.svg")
                                        anchors.verticalCenter: parent.verticalCenter
                                    }}

                                    Text {{
                                        text: "System Usage"
                                        color: overlayWin.inkColor
                                        font.family: overlayWin.uiFont
                                        font.pixelSize: 12
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                        anchors.verticalCenter: parent.verticalCenter
                                    }}
                                }}

                                Rectangle {{
                                    x: 14
                                    y: 34
                                    width: 380
                                    height: 1
                                    color: overlayWin.subtleRule
                                }}

                                Column {{
                                    x: 14
                                    y: 42
                                    spacing: 6

                                    Repeater {{
                                        model: [
                                            {{ label: "CPU", pct: overlayWin.cpuPct, fill: overlayWin.coralColor, chipBg: overlayWin.tintCoral, icon: "../icons/meter-cpu.svg" }},
                                            {{ label: "RAM", pct: overlayWin.ramPct, fill: overlayWin.marigoldColor, chipBg: overlayWin.tintYellow, icon: "../icons/meter-ram.svg" }},
                                            {{ label: "DSK", pct: overlayWin.diskPct, fill: overlayWin.meterDiskFill, chipBg: overlayWin.tintPeriwinkle, icon: "../icons/meter-disk.svg" }}
                                        ]

                                        Kirigami.ShadowedRectangle {{
                                            required property var modelData
                                            width: 380
                                            height: 36
                                            radius: overlayWin.rCtrl
                                            shadow.size: 0
                                            color: overlayWin.canvasColor
                                            border.width: 1.5
                                            border.color: overlayWin.frameColor

                                            Kirigami.ShadowedRectangle {{
                                                x: 8
                                                y: 6
                                                width: 24
                                                height: 24
                                                radius: 6
                                                shadow.size: 0
                                                color: modelData.chipBg
                                                border.width: 1
                                                border.color: overlayWin.frameColor

                                                SlabIcon {{
                                                    width: 14
                                                    height: 14
                                                    anchors.centerIn: parent
                                                    source: Qt.resolvedUrl(modelData.icon)
                                                }}
                                            }}

                                            Text {{
                                                x: 36
                                                width: 28
                                                anchors.verticalCenter: parent.verticalCenter
                                                text: modelData.label
                                                color: overlayWin.mutedInk
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}

                                            Row {{
                                                x: 86
                                                anchors.verticalCenter: parent.verticalCenter
                                                spacing: 3

                                                Repeater {{
                                                    model: 18
                                                    Rectangle {{
                                                        required property int index
                                                        readonly property int activeSegs: Math.round(Math.max(0, Math.min(100, modelData.pct)) * 18 / 100.0)
                                                        width: 8
                                                        height: 14
                                                        radius: 2
                                                        color: index < activeSegs ? modelData.fill : overlayWin.unfilledSeg
                                                        Behavior on color {{ ColorAnimation {{ duration: 130; easing.type: Easing.OutCubic }} }}
                                                    }}
                                                }}
                                            }}

                                            Text {{
                                                anchors.right: parent.right
                                                anchors.rightMargin: 10
                                                anchors.verticalCenter: parent.verticalCenter
                                                text: modelData.pct + "%"
                                                color: overlayWin.inkColor
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 11
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                        }}
                                    }}
                                }}
                            }}
                        }}

                        Item {{
                            id: row3
                            x: 0
                            y: 364
                            width: 796
                            height: 124

                            Kirigami.ShadowedRectangle {{
                                id: linksCard
                                x: 0
                                y: 0
                                width: 378
                                height: 124
                                radius: overlayWin.rCard
                                shadow.size: 0
                                color: overlayWin.surfaceColor
                                border.width: 1.5
                                border.color: overlayWin.frameColor

                                Text {{
                                    x: 14
                                    y: 12
                                    text: "LINKS"
                                    color: overlayWin.mutedInk
                                    font.family: overlayWin.uiFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}

                                Row {{
                                    x: 20
                                    y: 32
                                    spacing: 10

                                    Repeater {{
                                        model: [
                                            {{ name: "GitHub", host: "github.com", url: "https://github.com", bg: overlayWin.marigoldColor, icon: "../icons/link-github.svg", hbg: "#FFF0A6" }},
                                            {{ name: "YouTube", host: "youtube.com", url: "https://youtube.com", bg: overlayWin.coralColor, icon: "../icons/link-youtube.svg", hbg: "#FFC4B8" }},
                                            {{ name: "Gemini", host: "gemini.google.com", url: "https://gemini.google.com", bg: overlayWin.skyColor, icon: "../icons/link-gemini.svg", hbg: "#BDD5FF" }},
                                            {{ name: "Gmail", host: "mail.google.com", url: "https://mail.google.com", bg: overlayWin.lilacColor, icon: "../icons/link-gmail.svg", hbg: "#E2CCFA" }},
                                            {{ name: "Reddit", host: "reddit.com", url: "https://reddit.com", bg: overlayWin.apricotColor, icon: "../icons/link-reddit.svg", hbg: "#FFD8AD" }},
                                            {{ name: "Fedora", host: "docs.fedoraproject.org", url: "https://docs.fedoraproject.org", bg: overlayWin.mintColor, icon: "../icons/link-fedora.svg", hbg: "#A6F2DA" }}
                                        ]

                                        SlabBox {{
                                            required property var modelData
                                            width: 48
                                            height: 48
                                            radius: overlayWin.rCtrl
                                            hoverLift: 0
                                            shadowOffset: 2
                                            borderWidth: 2
                                            fillColor: linkMouse.containsMouse && !linkMouse.pressed ? modelData.hbg : modelData.bg
                                            borderColor: overlayWin.frameColor
                                            pressed: linkMouse.pressed
                                            hovered: linkMouse.containsMouse

                                            SlabIcon {{
                                                x: parent.surfaceItem.x + 13
                                                y: parent.surfaceItem.y + 13
                                                width: 20
                                                height: 20
                                                source: Qt.resolvedUrl(modelData.icon)
                                            }}

                                            MouseArea {{
                                                id: linkMouse
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                onEntered: overlayWin.hoveredLinkCaption = modelData.name + " · " + modelData.host
                                                onExited: overlayWin.hoveredLinkCaption = "Click any shortcut to open in browser"
                                                onClicked: overlayWin.openUrl(modelData.url)
                                            }}
                                        }}
                                    }}
                                }}

                                Text {{
                                    x: 14
                                    y: 92
                                    width: 350
                                    elide: Text.ElideRight
                                    text: overlayWin.hoveredLinkCaption
                                    color: overlayWin.mutedInk
                                    font.family: overlayWin.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                            }}

                            Kirigami.ShadowedRectangle {{
                                id: upNextCard
                                x: 388
                                y: 0
                                width: 408
                                height: 124
                                radius: overlayWin.rCard
                                shadow.size: 0
                                color: overlayWin.surfaceColor
                                border.width: 1.5
                                border.color: overlayWin.frameColor

                                Item {{
                                    x: 14
                                    y: 8
                                    width: 380
                                    height: 24

                                    Text {{
                                        x: 0
                                        anchors.verticalCenter: parent.verticalCenter
                                        text: "UP NEXT"
                                        color: overlayWin.mutedInk
                                        font.family: overlayWin.uiFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}

                                    Kirigami.ShadowedRectangle {{
                                        anchors.right: parent.right
                                        anchors.verticalCenter: parent.verticalCenter
                                        width: Math.max(76, Math.round(upNextBadgeText.implicitWidth + 16))
                                        height: 22
                                        radius: 6
                                        shadow.size: 0
                                        color: overlayWin.upNextOpenCount > 0 ? overlayWin.tintYellow : overlayWin.tintMint
                                        border.width: 1.5
                                        border.color: overlayWin.frameColor

                                        Text {{
                                            id: upNextBadgeText
                                            anchors.centerIn: parent
                                            text: overlayWin.upNextOpenCount > 0 ? (overlayWin.upNextOpenCount + " open") : "All caught up"
                                            color: overlayWin.cInkOnAccent
                                            font.family: overlayWin.monoFont
                                            font.pixelSize: 10
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}
                                    }}
                                }}

                                Item {{
                                    visible: overlayWin.upNextOpenCount === 0
                                    x: 14
                                    y: 38
                                    width: 380
                                    height: 80

                                    Row {{
                                        anchors.centerIn: parent
                                        spacing: 8

                                        Kirigami.ShadowedRectangle {{
                                            width: 28
                                            height: 28
                                            radius: 8
                                            shadow.size: 0
                                            color: overlayWin.tintMint
                                            border.width: 1.5
                                            border.color: overlayWin.frameColor
                                            anchors.verticalCenter: parent.verticalCenter

                                            SlabIcon {{
                                                width: 16
                                                height: 16
                                                anchors.centerIn: parent
                                                source: Qt.resolvedUrl("../icons/check-done.svg")
                                            }}
                                        }}

                                        Text {{
                                            text: "All caught up"
                                            color: overlayWin.inkColor
                                            font.family: overlayWin.uiFont
                                            font.pixelSize: 12
                                            font.weight: Font.DemiBold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            anchors.verticalCenter: parent.verticalCenter
                                        }}
                                    }}
                                }}

                                ListView {{
                                    visible: overlayWin.upNextOpenCount > 0
                                    x: 14
                                    y: 38
                                    width: 380
                                    height: 82
                                    clip: true
                                    spacing: 4
                                    model: overlayWin.upNextItems

                                    delegate: Kirigami.ShadowedRectangle {{
                                        id: taskRow
                                        required property var modelData
                                        width: 380
                                        height: 25
                                        radius: 6
                                        shadow.size: 0
                                        color: taskHoverMouse.containsMouse && modelData.kind === "task" ? overlayWin.selectionSoft : overlayWin.canvasColor
                                        border.width: 1
                                        border.color: taskHoverMouse.containsMouse && modelData.kind === "task" ? overlayWin.inkColor : overlayWin.subtleRule
                                        Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}

                                        Item {{
                                            x: taskHoverMouse.pressed ? 8 : 7
                                            y: taskHoverMouse.pressed ? 6 : 5
                                            width: 15
                                            height: 15
                                            Behavior on x {{ NumberAnimation {{ duration: taskHoverMouse.pressed ? 55 : 130; easing.type: taskHoverMouse.pressed ? Easing.OutQuad : Easing.OutCubic }} }}
                                            Behavior on y {{ NumberAnimation {{ duration: taskHoverMouse.pressed ? 55 : 130; easing.type: taskHoverMouse.pressed ? Easing.OutQuad : Easing.OutCubic }} }}

                                            Kirigami.ShadowedRectangle {{
                                                visible: modelData.kind === "task"
                                                anchors.fill: parent
                                                radius: 4
                                                shadow.size: 0
                                                color: Boolean(modelData.done) ? overlayWin.mintColor : (taskHoverMouse.containsMouse ? overlayWin.selectionSoft : overlayWin.surfaceColor)
                                                border.width: 1.5
                                                border.color: overlayWin.frameColor
                                                Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}

                                                SlabIcon {{
                                                    visible: Boolean(modelData.done)
                                                    width: 11
                                                    height: 11
                                                    anchors.centerIn: parent
                                                    source: Qt.resolvedUrl("../icons/check-done.svg")
                                                }}
                                            }}

                                            Kirigami.ShadowedRectangle {{
                                                visible: modelData.kind === "event"
                                                anchors.fill: parent
                                                radius: 4
                                                shadow.size: 0
                                                color: overlayWin.tintYellow
                                                border.width: 1
                                                border.color: overlayWin.frameColor

                                                SlabIcon {{
                                                    width: 11
                                                    height: 11
                                                    anchors.centerIn: parent
                                                    source: Qt.resolvedUrl("../icons/cal-event.svg")
                                                }}
                                            }}
                                        }}

                                        MouseArea {{
                                            id: taskHoverMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            enabled: modelData.kind === "task"
                                            onClicked: overlayWin.toggleTask(modelData.itemId)
                                        }}

                                        Text {{
                                            x: 28
                                            y: 5
                                            width: 280
                                            elide: Text.ElideRight
                                            text: modelData.title
                                            color: Boolean(modelData.done) ? overlayWin.mutedInk : overlayWin.inkColor
                                            font.strikeout: Boolean(modelData.done)
                                            font.family: overlayWin.uiFont
                                            font.pixelSize: 11
                                            font.weight: Font.DemiBold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}

                                        Text {{
                                            anchors.right: parent.right
                                            anchors.rightMargin: 8
                                            y: 6
                                            width: 96
                                            horizontalAlignment: Text.AlignRight
                                            elide: Text.ElideRight
                                            text: modelData.tag
                                            color: overlayWin.mutedInk
                                            font.family: overlayWin.monoFont
                                            font.pixelSize: 10
                                            font.weight: Font.Medium
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}
                                    }}
                                }}
                            }}
                        }}
                    }}
                }}

    property Component clockMiniComp: Component {{
        Item {{
            width: 300
            height: 112
            Row {{
                anchors.centerIn: parent
                spacing: 7
                Item {{
                    width: 42
                    height: 46
                    anchors.verticalCenter: parent.verticalCenter
                    Rectangle {{ x: 2; y: 2; width: 42; height: 46; radius: 9; color: overlayWin.shadowHardColor }}
                    Rectangle {{
                        width: 42
                        height: 46
                        radius: 9
                        color: "#FFF3BF"
                        border.width: 1.5
                        border.color: "#1C1B19"
                        clip: true
                        Rectangle {{ x: 2; y: 2; width: 38; height: 20; topLeftRadius: 7; topRightRadius: 7; bottomLeftRadius: 0; bottomRightRadius: 0; color: Qt.rgba(1, 1, 1, 0.38) }}
                        Rectangle {{ y: 22; width: 42; height: 2; color: Qt.rgba(0.11, 0.106, 0.098, 0.24) }}
                        Text {{ anchors.centerIn: parent; text: "10"; color: "#1C1B19"; font.family: overlayWin.monoFont; font.pixelSize: 20; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                }}
                Column {{
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 13
                    Rectangle {{ width: 7; height: 7; radius: 4; color: "#FFE066"; border.width: 1.5; border.color: "#1C1B19" }}
                    Rectangle {{ width: 7; height: 7; radius: 4; color: "#FFE066"; border.width: 1.5; border.color: "#1C1B19" }}
                }}
                Item {{
                    width: 42
                    height: 46
                    anchors.verticalCenter: parent.verticalCenter
                    Rectangle {{ x: 2; y: 2; width: 42; height: 46; radius: 9; color: overlayWin.shadowHardColor }}
                    Rectangle {{
                        width: 42
                        height: 46
                        radius: 9
                        color: "#FFF3BF"
                        border.width: 1.5
                        border.color: "#1C1B19"
                        clip: true
                        Rectangle {{ x: 2; y: 2; width: 38; height: 20; topLeftRadius: 7; topRightRadius: 7; bottomLeftRadius: 0; bottomRightRadius: 0; color: Qt.rgba(1, 1, 1, 0.38) }}
                        Rectangle {{ y: 22; width: 42; height: 2; color: Qt.rgba(0.11, 0.106, 0.098, 0.24) }}
                        Text {{ anchors.centerIn: parent; text: "32"; color: "#1C1B19"; font.family: overlayWin.monoFont; font.pixelSize: 20; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                }}
                Item {{
                    width: 38
                    height: 46
                    anchors.verticalCenter: parent.verticalCenter
                    Rectangle {{ x: 2; y: 2; width: 38; height: 46; radius: 9; color: overlayWin.shadowHardColor }}
                    Rectangle {{
                        width: 38
                        height: 46
                        radius: 9
                        color: overlayWin.surfaceColor
                        border.width: 1.5
                        border.color: "#1C1B19"
                        clip: true
                        Rectangle {{ x: 2; y: 2; width: 34; height: 15; topLeftRadius: 7; topRightRadius: 7; bottomLeftRadius: 0; bottomRightRadius: 0; color: "#FF9E8A" }}
                        Text {{ x: 2; y: 5; width: 34; horizontalAlignment: Text.AlignHCenter; text: "FRI"; color: overlayWin.cInkOnAccent; font.family: overlayWin.monoFont; font.pixelSize: 7; font.weight: Font.ExtraBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                        Text {{ x: 2; y: 19; width: 34; horizontalAlignment: Text.AlignHCenter; text: "18"; color: overlayWin.inkColor; font.family: overlayWin.monoFont; font.pixelSize: 13; font.weight: Font.ExtraBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                        Text {{ x: 2; y: 35; width: 34; horizontalAlignment: Text.AlignHCenter; text: "DEC"; color: overlayWin.mutedInk; font.family: overlayWin.monoFont; font.pixelSize: 6; font.weight: Font.Bold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                }}
            }}
        }}
    }}

    property Component notesMiniComp: Component {{
        Item {{
            width: 300
            height: 112
            Item {{
                anchors.centerIn: parent
                width: 96
                height: 92
                Row {{
                    x: 8
                    y: 0
                    spacing: 13
                    Repeater {{
                        model: 5
                        Rectangle {{ width: 6; height: 11; radius: 3; color: Qt.rgba(0, 0, 0, 0); border.width: 1.5; border.color: overlayWin.isDark ? "#D8D1C4" : "#1C1B19" }}
                    }}
                }}
                Rectangle {{ x: 11; y: 11; width: 96; height: 81; radius: 8; color: overlayWin.shadowHardColor }}
                Rectangle {{
                    x: 9
                    y: 9
                    width: 96
                    height: 81
                    radius: 8
                    color: overlayWin.canvasColor
                    border.width: 1.5
                    border.color: overlayWin.cBorder
                    clip: true
                    Rectangle {{ x: 2; y: 2; width: 92; height: 20; topLeftRadius: 6; topRightRadius: 6; bottomLeftRadius: 0; bottomRightRadius: 0; color: "#63E6BE" }}
                    Text {{ x: 6; y: 6; text: "DESK PAD"; color: overlayWin.cInkOnAccent; font.family: overlayWin.monoFont; font.pixelSize: 7; font.weight: Font.ExtraBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    Rectangle {{
                        x: 60
                        y: 4
                        width: 32
                        height: 12
                        radius: 4
                        color: "#FBF7F0"
                        border.width: 1
                        border.color: "#1C1B19"
                        Text {{ anchors.centerIn: parent; text: "2 OPEN"; color: overlayWin.cInkOnAccent; font.family: overlayWin.monoFont; font.pixelSize: 6; font.weight: Font.ExtraBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                    Row {{
                        x: 8
                        y: 29
                        spacing: 5
                        Rectangle {{
                            width: 11
                            height: 11
                            radius: 3
                            color: "#63E6BE"
                            border.width: 1.5
                            border.color: "#1C1B19"
                            SlabIcon {{ anchors.centerIn: parent; width: 8; height: 8; source: Qt.resolvedUrl("../icons/check-done.svg") }}
                        }}
                        Rectangle {{ width: 62; height: 5; radius: 2; color: overlayWin.cInnerBorder }}
                    }}
                    Row {{
                        x: 8
                        y: 45
                        spacing: 5
                        Rectangle {{ width: 11; height: 11; radius: 3; color: overlayWin.surfaceColor; border.width: 1.5; border.color: overlayWin.cBorder }}
                        Rectangle {{ width: 62; height: 5; radius: 2; color: overlayWin.cInnerBorder }}
                    }}
                    Rectangle {{
                        x: 8
                        y: 63
                        width: 80
                        height: 13
                        radius: 4
                        color: overlayWin.cPreviewWell
                        border.width: 1
                        border.color: overlayWin.cBorder
                        Text {{ x: 5; y: 3; text: "SCRATCH NOTE"; color: overlayWin.mutedInk; font.family: overlayWin.monoFont; font.pixelSize: 5; font.weight: Font.ExtraBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                }}
            }}
        }}
    }}

    property Component vinylMiniComp: Component {{
        Item {{
            width: 300
            height: 112
            Item {{
                anchors.centerIn: parent
                width: 196
                height: 80
                Rectangle {{ x: 11; y: 11; width: 196; height: 80; radius: 10; color: overlayWin.shadowHardColor }}
                Rectangle {{
                    x: 9
                    y: 9
                    width: 196
                    height: 80
                    radius: 10
                    color: overlayWin.canvasColor
                    border.width: 1.5
                    border.color: overlayWin.cBorder
                    clip: true
                    Rectangle {{ x: 12; y: 23; width: 52; height: 52; radius: 26; color: "#1C1B19"; border.width: 1.5; border.color: "#1C1B19" }}
                    Rectangle {{ x: 19; y: 30; width: 38; height: 38; radius: 19; color: Qt.rgba(0, 0, 0, 0); border.width: 1; border.color: "#3E3A34" }}
                    Rectangle {{ x: 28; y: 39; width: 20; height: 20; radius: 10; color: "#CFA8F5"; border.width: 1.5; border.color: "#1C1B19" }}
                    Rectangle {{ x: 35; y: 46; width: 5; height: 5; radius: 3; color: "#FBF7F0"; border.width: 1; border.color: "#1C1B19"; z: 5 }}
                    Image {{ x: 60; y: 12; width: 24; height: 35; source: Qt.resolvedUrl("../icons/tonearm.svg"); fillMode: Image.PreserveAspectFit; smooth: true }}
                    Rectangle {{
                        x: 92
                        y: 14
                        width: 84
                        height: 13
                        radius: 4
                        color: "#CFA8F5"
                        border.width: 1
                        border.color: "#1C1B19"
                        Text {{ anchors.centerIn: parent; text: "NOW PLAYING"; color: overlayWin.cInkOnAccent; font.family: overlayWin.monoFont; font.pixelSize: 6; font.weight: Font.ExtraBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                    Rectangle {{ x: 92; y: 32; width: 96; height: 5; radius: 2; color: overlayWin.cInnerBorder }}
                    Row {{
                        x: 92
                        y: 42
                        height: 18
                        spacing: 3
                        Repeater {{
                            model: 8
                            Rectangle {{
                                required property int index
                                width: 9
                                height: [10, 16, 12, 18, 11, 15, 9, 13][index]
                                radius: 2
                                color: index % 3 === 0 ? "#FF9E8A" : overlayWin.cInnerBorder
                                border.width: 1
                                border.color: "#1C1B19"
                                y: 18 - height
                            }}
                        }}
                    }}
                    Row {{
                        x: 92
                        y: 64
                        spacing: 5
                        Item {{
                            width: 20
                            height: 16
                            Rectangle {{ width: 20; height: 16; radius: 4; color: overlayWin.surfaceColor; border.width: 1; border.color: overlayWin.frameColor }}
                            SlabIcon {{ anchors.centerIn: parent; width: 10; height: 10; source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/media-prev-chalk.svg" : "../icons/media-prev.svg") }}
                        }}
                        Item {{
                            width: 24
                            height: 16
                            Rectangle {{ width: 24; height: 16; radius: 4; color: "#FFE066"; border.width: 1; border.color: "#1C1B19" }}
                            SlabIcon {{ anchors.centerIn: parent; width: 10; height: 10; source: Qt.resolvedUrl("../icons/media-play.svg") }}
                        }}
                        Item {{
                            width: 20
                            height: 16
                            Rectangle {{ width: 20; height: 16; radius: 4; color: overlayWin.surfaceColor; border.width: 1; border.color: overlayWin.frameColor }}
                            SlabIcon {{ anchors.centerIn: parent; width: 10; height: 10; source: Qt.resolvedUrl(overlayWin.isDark ? "../icons/media-next-chalk.svg" : "../icons/media-next.svg") }}
                        }}
                    }}
                }}
            }}
        }}
    }}

    property Component timerMiniComp: Component {{
        Item {{
            width: 300
            height: 112
            Item {{
                anchors.centerIn: parent
                width: 124
                height: 88
                Rectangle {{ x: 11; y: 11; width: 124; height: 88; radius: 10; color: overlayWin.shadowHardColor }}
                Rectangle {{
                    x: 9
                    y: 9
                    width: 124
                    height: 88
                    radius: 10
                    color: overlayWin.canvasColor
                    border.width: 1.5
                    border.color: overlayWin.cBorder
                    clip: true
                    Rectangle {{ x: 2; y: 2; width: 120; height: 18; topLeftRadius: 8; topRightRadius: 8; bottomLeftRadius: 0; bottomRightRadius: 0; color: "#FFC078" }}
                    Text {{ x: 8; y: 5; text: "STOPWATCH"; color: overlayWin.cInkOnAccent; font.family: overlayWin.monoFont; font.pixelSize: 7; font.weight: Font.ExtraBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    Rectangle {{
                        x: 96
                        y: 4
                        width: 20
                        height: 11
                        radius: 3
                        color: "#1C1B19"
                        Text {{ anchors.centerIn: parent; text: "SW"; color: "#FFE066"; font.family: overlayWin.monoFont; font.pixelSize: 6; font.weight: Font.ExtraBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                    Rectangle {{
                        x: 10
                        y: 26
                        width: 104
                        height: 28
                        radius: 6
                        color: overlayWin.cPreviewWell
                        border.width: 1
                        border.color: overlayWin.cInnerBorder
                        Text {{ anchors.centerIn: parent; text: "00:42.6"; color: overlayWin.inkColor; font.family: overlayWin.monoFont; font.pixelSize: 13; font.weight: Font.ExtraBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                    Row {{
                        x: 10
                        y: 59
                        spacing: 3
                        Repeater {{
                            model: 8
                            Rectangle {{ required property int index; width: 11; height: 5; radius: 2; color: index < 3 ? "#63E6BE" : overlayWin.cInnerBorder; border.width: 1; border.color: "#1C1B19" }}
                        }}
                    }}
                    Rectangle {{
                        x: 10
                        y: 68
                        width: 64
                        height: 14
                        radius: 4
                        color: "#63E6BE"
                        border.width: 1
                        border.color: "#1C1B19"
                        Text {{ anchors.centerIn: parent; text: "START"; color: overlayWin.cInkOnAccent; font.family: overlayWin.monoFont; font.pixelSize: 7; font.weight: Font.ExtraBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
                    }}
                    Rectangle {{
                        x: 80
                        y: 68
                        width: 34
                        height: 14
                        radius: 4
                        color: "#1C1B19"
                        border.width: 1
                        border.color: "#1C1B19"
                        Text {{ anchors.centerIn: parent; text: "RST"; color: "#F4EFE6"; font.family: overlayWin.monoFont; font.pixelSize: 7; font.weight: Font.ExtraBold; font.hintingPreference: Font.PreferDefaultHinting; renderType: Text.NativeRendering }}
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
                    x: 0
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
                        border.width: 1.5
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
                                x: placeAllMouse.pressed ? 2 : 0
                                y: placeAllMouse.pressed ? 2 : 0
                                color: placeAllMouse.containsMouse ? "#FFEB99" : "#FFE066"
                                border.width: 1.5
                                border.color: "#1C1B19"
                                Behavior on x {{ NumberAnimation {{ duration: placeAllMouse.pressed ? 55 : 130; easing.type: placeAllMouse.pressed ? Easing.OutQuad : Easing.OutCubic }} }}
                                Behavior on y {{ NumberAnimation {{ duration: placeAllMouse.pressed ? 55 : 130; easing.type: placeAllMouse.pressed ? Easing.OutQuad : Easing.OutCubic }} }}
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
                                        font.weight: Font.ExtraBold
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
                                color: removeAllMouse.containsMouse ? "#FF8080" : overlayWin.surfaceColor
                                border.width: 1.5
                                border.color: overlayWin.frameColor
                                Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                Text {{
                                    anchors.centerIn: parent
                                    text: "Remove All"
                                    color: removeAllMouse.containsMouse ? overlayWin.cInkOnAccent : overlayWin.inkColor
                                    font.family: overlayWin.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.ExtraBold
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
                        x: 3
                        y: 58
                        columns: 2
                        rowSpacing: 14
                        columnSpacing: 14

                        Repeater {{
                            model: overlayWin.coreRowItems

                            Item {{
                                id: widgetCard
                                required property var modelData
                                width: 326
                                height: 205

                                Kirigami.ShadowedRectangle {{
                                    x: 4
                                    y: 4
                                    width: 322
                                    height: 201
                                    radius: overlayWin.rCard
                                    shadow.size: 0
                                    color: overlayWin.shadowHardColor
                                }}

                                Kirigami.ShadowedRectangle {{
                                    id: widgetCardFace
                                    x: 2
                                    y: 2
                                    width: 322
                                    height: 201
                                    radius: overlayWin.rCard
                                    shadow.size: 0
                                    color: overlayWin.surfaceColor
                                    border.width: 1.5
                                    border.color: overlayWin.frameColor

                                    Kirigami.ShadowedRectangle {{
                                        x: 12
                                        y: 12
                                        width: 298
                                        height: 112
                                        radius: 10
                                        shadow.size: 0
                                        color: overlayWin.cPreviewWell
                                        border.width: 1
                                        border.color: overlayWin.cInnerBorder
                                        clip: true

                                        Loader {{
                                            anchors.centerIn: parent
                                            sourceComponent: String(modelData.pluginId || "").indexOf("clock") >= 0 ? hubContent.clockMiniComp : (String(modelData.pluginId || "").indexOf("notes") >= 0 ? hubContent.notesMiniComp : (String(modelData.pluginId || "").indexOf("media") >= 0 ? hubContent.vinylMiniComp : hubContent.timerMiniComp))
                                        }}

                                        Kirigami.ShadowedRectangle {{
                                            anchors.right: parent.right
                                            anchors.rightMargin: 8
                                            anchors.top: parent.top
                                            anchors.topMargin: 8
                                            width: Math.max(56, sizeTagText.implicitWidth + 14)
                                            height: 18
                                            radius: 5
                                            shadow.size: 0
                                            color: overlayWin.surfaceColor
                                            border.width: 1
                                            border.color: overlayWin.cInnerBorder
                                            z: 10
                                            Text {{
                                                id: sizeTagText
                                                anchors.centerIn: parent
                                                text: String(modelData.sizeLabel || "")
                                                color: overlayWin.mutedInk
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 8
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                        }}
                                    }}

                                    Text {{
                                        x: 16
                                        y: 132
                                        width: 290
                                        elide: Text.ElideRight
                                        text: String(modelData.title || "")
                                        color: overlayWin.inkColor
                                        font.family: overlayWin.uiFont
                                        font.pixelSize: 14
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}

                                    Text {{
                                        x: 16
                                        y: 152
                                        width: 290
                                        wrapMode: Text.WordWrap
                                        maximumLineCount: 2
                                        elide: Text.ElideRight
                                        text: String(modelData.description || "")
                                        color: overlayWin.mutedInk
                                        font.family: overlayWin.uiFont
                                        font.pixelSize: 11
                                        font.weight: Font.Medium
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}

                                    Item {{
                                        x: 16
                                        y: 168
                                        width: 290
                                        height: 28

                                        Kirigami.ShadowedRectangle {{
                                            x: 2
                                            y: 2
                                            width: 286
                                            height: 26
                                            radius: 6
                                            shadow.size: 0
                                            color: overlayWin.shadowHardColor
                                        }}

                                        Kirigami.ShadowedRectangle {{
                                            id: widgetBtnFace
                                            width: 286
                                            height: 26
                                            radius: 6
                                            shadow.size: 0
                                            x: widgetBtnMouse.pressed ? 2 : 0
                                            y: widgetBtnMouse.pressed ? 2 : 0
                                            color: overlayWin.widgetIsActive(String(modelData.pluginId || "")) ? (widgetBtnMouse.containsMouse ? "#FF8080" : "#63E6BE") : (widgetBtnMouse.containsMouse ? "#FFEB99" : "#FFE066")
                                            border.width: 1.5
                                            border.color: "#1C1B19"
                                            Behavior on x {{ NumberAnimation {{ duration: widgetBtnMouse.pressed ? 55 : 130; easing.type: widgetBtnMouse.pressed ? Easing.OutQuad : Easing.OutCubic }} }}
                                            Behavior on y {{ NumberAnimation {{ duration: widgetBtnMouse.pressed ? 55 : 130; easing.type: widgetBtnMouse.pressed ? Easing.OutQuad : Easing.OutCubic }} }}
                                            Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}

                                            Text {{
                                                anchors.centerIn: parent
                                                text: overlayWin.widgetIsActive(String(modelData.pluginId || "")) ? "Added ✓ · Remove" : "+ Add to Desktop"
                                                color: overlayWin.cInkOnAccent
                                                font.family: overlayWin.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.ExtraBold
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

                    Item {{
                        x: 343
                        y: 277
                        width: 326
                        height: 205

                        Item {{
                            id: timerWidgetCard
                            property var cardData: overlayWin.timerCardItem
                            width: 326
                            height: 205

                            Kirigami.ShadowedRectangle {{
                                x: 4
                                y: 4
                                width: 322
                                height: 201
                                radius: overlayWin.rCard
                                shadow.size: 0
                                color: overlayWin.shadowHardColor
                            }}

                            Kirigami.ShadowedRectangle {{
                                id: timerCardFace
                                x: 2
                                y: 2
                                width: 322
                                height: 201
                                radius: overlayWin.rCard
                                shadow.size: 0
                                color: overlayWin.surfaceColor
                                border.width: 1.5
                                border.color: overlayWin.frameColor

                                Kirigami.ShadowedRectangle {{
                                    x: 12
                                    y: 12
                                    width: 298
                                    height: 112
                                    radius: 10
                                    shadow.size: 0
                                    color: overlayWin.cPreviewWell
                                    border.width: 1
                                    border.color: overlayWin.cInnerBorder
                                    clip: true

                                    Loader {{
                                        anchors.centerIn: parent
                                        sourceComponent: hubContent.timerMiniComp
                                    }}

                                    Kirigami.ShadowedRectangle {{
                                        anchors.right: parent.right
                                        anchors.rightMargin: 8
                                        anchors.top: parent.top
                                        anchors.topMargin: 8
                                        width: Math.max(56, timerSizeText.implicitWidth + 14)
                                        height: 18
                                        radius: 5
                                        shadow.size: 0
                                        color: overlayWin.surfaceColor
                                        border.width: 1
                                        border.color: overlayWin.cInnerBorder
                                        z: 10
                                        Text {{
                                            id: timerSizeText
                                            anchors.centerIn: parent
                                            text: String(timerWidgetCard.cardData.sizeLabel || "")
                                            color: overlayWin.mutedInk
                                            font.family: overlayWin.monoFont
                                            font.pixelSize: 8
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}
                                    }}
                                }}

                                Text {{
                                    x: 16
                                    y: 132
                                    width: 290
                                    elide: Text.ElideRight
                                    text: String(timerWidgetCard.cardData.title || "")
                                    color: overlayWin.inkColor
                                    font.family: overlayWin.uiFont
                                    font.pixelSize: 14
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}

                                Text {{
                                    x: 16
                                    y: 152
                                    width: 290
                                    wrapMode: Text.WordWrap
                                    maximumLineCount: 2
                                    elide: Text.ElideRight
                                    text: String(timerWidgetCard.cardData.description || "")
                                    color: overlayWin.mutedInk
                                    font.family: overlayWin.uiFont
                                    font.pixelSize: 11
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}

                                Item {{
                                    x: 16
                                    y: 168
                                    width: 290
                                    height: 28

                                    Kirigami.ShadowedRectangle {{
                                        x: 2
                                        y: 2
                                        width: 286
                                        height: 26
                                        radius: 6
                                        shadow.size: 0
                                        color: overlayWin.shadowHardColor
                                    }}

                                    Kirigami.ShadowedRectangle {{
                                        id: timerBtnFace
                                        width: 286
                                        height: 26
                                        radius: 6
                                        shadow.size: 0
                                        x: timerBtnMouse.pressed ? 2 : 0
                                        y: timerBtnMouse.pressed ? 2 : 0
                                        color: overlayWin.widgetIsActive(String(timerWidgetCard.cardData.pluginId || "")) ? (timerBtnMouse.containsMouse ? "#FF8080" : "#63E6BE") : (timerBtnMouse.containsMouse ? "#FFEB99" : "#FFE066")
                                        border.width: 1.5
                                        border.color: "#1C1B19"
                                        Behavior on x {{ NumberAnimation {{ duration: timerBtnMouse.pressed ? 55 : 130; easing.type: timerBtnMouse.pressed ? Easing.OutQuad : Easing.OutCubic }} }}
                                        Behavior on y {{ NumberAnimation {{ duration: timerBtnMouse.pressed ? 55 : 130; easing.type: timerBtnMouse.pressed ? Easing.OutQuad : Easing.OutCubic }} }}
                                        Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}

                                        Text {{
                                            anchors.centerIn: parent
                                            text: overlayWin.widgetIsActive(String(timerWidgetCard.cardData.pluginId || "")) ? "Added ✓ · Remove" : "+ Add to Desktop"
                                            color: overlayWin.cInkOnAccent
                                            font.family: overlayWin.monoFont
                                            font.pixelSize: 10
                                            font.weight: Font.ExtraBold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}

                                        MouseArea {{
                                            id: timerBtnMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: {{
                                                var pid = String(timerWidgetCard.cardData.pluginId || "")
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
                                    id: timerCardMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    acceptedButtons: Qt.NoButton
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
            hubLoader.setSource("HubOverlay.qml", {{ hubRoot: root }})
            hubLoader.active = true
        }} else {{
            hubLoader.active = false
            hubLoader.source = ""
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
        base / "contents" / "ui" / "HubOverlay.qml": build_hub_overlay_qml(tokens),
        base / "contents" / "ui" / "main.qml": build_main_qml(tokens),
    }

    written: list[Path] = []
    for path, content in files.items():
        write_text(path, content)
        written.append(path)

    for helper_name in ("slab_sysinfo.py", "slab_weather.py", "slab_planner.py", "slab_widgets_mgr.py", "slab_theme_mode.py"):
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
    }
    for stale_name in ("w-meters.svg", "w-meters-chalk.svg", "w-weather.svg", "w-weather-chalk.svg", "w-sticker.svg", "w-sticker-chalk.svg", "sticker-demo-cat.png"):
        stale_path = icons_dir / stale_name
        if stale_path.is_file():
            stale_path.unlink()
    for fname, (icon_name, stroke_col, px_sz) in icon_specs.items():
        ip = icons_dir / fname
        ip.write_bytes(render_hugeicon_svg(icon_name, size=px_sz, stroke=stroke_col, stroke_width=1.5))
        written.append(ip)
    for toggle_name, toggle_kind in (("theme-moon-toggle.svg", "moon"), ("theme-sun-toggle.svg", "sun")):
        tp = icons_dir / toggle_name
        tp.write_bytes(_theme_toggle_icon_bytes(toggle_kind))
        written.append(tp)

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
