#!/usr/bin/env python3
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def build_metadata_json(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    pg = tokens["pager"]
    payload = {
        "KPackageStructure": "Plasma/Applet",
        "KPlugin": {
            "Authors": [{"Email": m["author_email"], "Name": m["author_name"]}],
            "Category": "Windows and Tasks",
            "Description": "Slab Pager wallpaper-preview virtual desktop switcher for KDE Plasma 6",
            "Icon": "preferences-desktop-virtual",
            "Id": pg["applet_id"],
            "License": m["license_code"],
            "Name": pg["name"],
            "Version": m["version"],
            "Website": m["repo_url"],
        },
        "X-Plasma-API-Minimum-Version": "6.0",
    }
    return json.dumps(payload, indent=2) + "\n"


def build_main_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<kcfg xmlns="http://www.kde.org/standards/kcfg/1.0"
      xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      xsi:schemaLocation="http://www.kde.org/standards/kcfg/1.0 http://www.kde.org/standards/kcfg/1.0/kcfg.xsd">
  <kcfgfile name=""/>
  <group name="General">
    <entry name="customWallpapers" type="String">
      <default></default>
    </entry>
  </group>
</kcfg>
"""


def build_config_qml() -> str:
    return """import QtQuick
import org.kde.plasma.configuration

ConfigModel {
    ConfigCategory {
        name: "Slab Pager"
        icon: "preferences-desktop-virtual"
        source: "configGeneral.qml"
    }
}
"""


def build_config_general_qml() -> str:
    return """import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    property alias cfg_customWallpapers: wpField.text

    Kirigami.FormLayout {
        QQC2.TextField {
            id: wpField
            Kirigami.FormData.label: "Per-desktop wallpapers (JSON array):"
            placeholderText: 'JSON array of absolute paths: ["/one.png","/two.png"]'
        }
    }
}
"""


def build_main_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    dk = tokens.get("dark", {})
    t = tokens["typography"]
    rad = tokens["radii"]
    pg = tokens["pager"]
    return f"""import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import QtCore
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.taskmanager as TaskManager
import org.kde.kirigami as Kirigami

PlasmoidItem {{
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    toolTipMainText: ""
    toolTipSubText: ""

    readonly property int tileW: {pg['tile_width']}
    readonly property int tileH: {pg['tile_height']}
    readonly property bool isDark: (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5
    readonly property color cInkOnAccent: "#1C1B19"
    readonly property color cHoverNeutral: isDark ? "{dk['hover_neutral']}" : "{c['tint_yellow']}"
    readonly property color cBorder: isDark ? "{dk['border_primary']}" : "{c['ink']}"
    readonly property string inkColor: isDark ? "{dk['ink_primary']}" : "{c['ink']}"
    readonly property string frameColor: isDark ? "{dk['border_primary']}" : "{c['ink']}"
    readonly property string shadowHardColor: isDark ? "{dk['shadow_hard']}" : "{c['ink']}"
    readonly property string mutedInk: isDark ? "{dk['ink_muted']}" : "{c['ink_inactive']}"
    readonly property string sandColor: isDark ? "{dk['surface_topbar']}" : "{c['surface_topbar']}"
    readonly property string surfaceColor: isDark ? "{dk['surface_muted']}" : "{c['surface']}"
    readonly property string yellowColor: "{c['accent_primary']}"
    readonly property string selectionSoft: isDark ? "{dk['hover_neutral']}" : "{c['accent_selection_soft']}"
    readonly property string monoFont: "{t['mono_font']}"
    readonly property string uiFont: "{t['ui_font']}"
    readonly property int rCtrl: {rad['radius_control']}
    readonly property int rCard: {rad['radius_card']}
    readonly property int rMicro: {rad['radius_micro']}
    readonly property string customWallpapersJson: Plasmoid.configuration.customWallpapers || ""
    readonly property string resolverScriptPath: localPathFromUrl(Qt.resolvedUrl("../scripts/resolve_live_wallpaper.py"))
    readonly property string dataLocStr: StandardPaths.writableLocation(StandardPaths.GenericDataLocation).toString()
    readonly property string fallbackWallpaperUrl: toFileUrl(dataLocStr + "/wallpapers/SlabLight/slab-light-editorial-4k.png")
    property string liveWallpaperUrl: ""

    readonly property var desktopList: desktopInfo.desktopIds.length > 0 ? desktopInfo.desktopIds : [1]
    readonly property int deskCount: desktopList.length
    readonly property int totalW: deskCount * tileW + (deskCount - 1) * 8 + 4
    readonly property int totalH: 36

    implicitWidth: totalW
    implicitHeight: parent ? parent.height : totalH
    Layout.minimumWidth: totalW
    Layout.preferredWidth: totalW
    Layout.maximumWidth: totalW
    Layout.minimumHeight: totalH
    Layout.preferredHeight: totalH
    Layout.maximumHeight: totalH

    function shellQuote(s) {{
        return "'" + String(s || "").replace(/'/g, "'\\\\''") + "'"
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

    function toFileUrl(rawPath) {{
        var s = String(rawPath || "").trim()
        if (s.length === 0) return ""
        if (s.indexOf("://") !== -1) {{
            if (s.substring(0, 7) !== "file://") return s
            s = localPathFromUrl(s)
        }}
        var parts = s.split("/")
        for (var i = 0; i < parts.length; i++) {{
            parts[i] = encodeURIComponent(parts[i])
        }}
        var joined = parts.join("/")
        if (joined.charAt(0) !== "/") joined = "/" + joined
        return "file://" + joined
    }}

    function customWallpaperAt(idx) {{
        var raw = String(customWallpapersJson || "").trim()
        if (raw.length === 0) return ""
        var items = []
        try {{
            var parsed = JSON.parse(raw)
            if (parsed !== null && typeof parsed !== "string" && parsed.length !== undefined) {{
                items = parsed
            }}
        }} catch (e) {{
            items = raw.split(",")
        }}
        if (items.length === 0) items = raw.split(",")
        if (idx < 0 || idx >= items.length) return ""
        return String(items[idx] || "").trim()
    }}

    function wallpaperForDesktop(idx) {{
        var custom = customWallpaperAt(idx)
        if (custom.length > 0) return toFileUrl(custom)
        if (liveWallpaperUrl.length > 0) return liveWallpaperUrl
        return fallbackWallpaperUrl
    }}

    function refreshLiveWallpaper() {{
        var cmd = "python3 " + shellQuote(resolverScriptPath) + " --thumb 110 62 10"
        wpResolver.connectSource(cmd)
    }}

    function switchDesktopIdx(idx) {{
        var target = idx + 1
        desktopSwitch.connectSource("sh -c 'qdbus6 org.kde.KWin /KWin setCurrentDesktop " + target + " 2>/dev/null || qdbus-qt6 org.kde.KWin /KWin setCurrentDesktop " + target + " 2>/dev/null || qdbus org.kde.KWin /KWin setCurrentDesktop " + target + "'")
        refreshLiveWallpaper()
    }}

    Component.onCompleted: {{
        Plasmoid.toolTipMainText = ""
        Plasmoid.toolTipSubText = ""
        refreshLiveWallpaper()
    }}

    onIsDarkChanged: pagerDarkTimer.restart()

    TaskManager.VirtualDesktopInfo {{
        id: desktopInfo
        onCurrentDesktopChanged: root.refreshLiveWallpaper()
    }}

    Plasma5Support.DataSource {{
        id: wpResolver
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (out.length > 0 && out !== root.liveWallpaperUrl) {{
                root.liveWallpaperUrl = out
            }}
            disconnectSource(sourceName)
        }}
    }}

    Timer {{
        id: pagerDarkTimer
        interval: 400
        repeat: false
        onTriggered: root.refreshLiveWallpaper()
    }}

    Timer {{
        interval: 300000
        running: true
        repeat: true
        onTriggered: root.refreshLiveWallpaper()
    }}

    Plasma5Support.DataSource {{
        id: desktopSwitch
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            disconnectSource(sourceName)
        }}
    }}

    component PagerBody: Item {{
        implicitWidth: root.totalW
        implicitHeight: parent ? parent.height : root.totalH
        Layout.minimumWidth: root.totalW
        Layout.preferredWidth: root.totalW
        Layout.maximumWidth: root.totalW
        Layout.minimumHeight: root.totalH
        Layout.preferredHeight: root.totalH
        Layout.maximumHeight: root.totalH

        MouseArea {{
            anchors.fill: parent
            acceptedButtons: Qt.NoButton
            onWheel: function(wheel) {{
                var ids = root.desktopList
                if (ids.length <= 1) return
                var cur = ids.indexOf(desktopInfo.currentDesktop)
                if (cur < 0) cur = 0
                var nextIdx = (wheel.angleDelta.y > 0) ? (cur - 1 + ids.length) % ids.length : (cur + 1) % ids.length
                root.switchDesktopIdx(nextIdx)
            }}
        }}

        Row {{
            x: 1
            anchors.verticalCenter: parent.verticalCenter
            anchors.verticalCenterOffset: -1
            spacing: 8

            Repeater {{
                model: root.desktopList

                Item {{
                    id: tileWrap
                    readonly property bool isCurrent: desktopInfo.currentDesktop === modelData || (desktopInfo.desktopIds.length === 0 && index === 0)
                    readonly property bool isHovered: tileMouse.containsMouse
                    readonly property bool isPressed: tileMouse.pressed
                    width: root.tileW
                    height: root.tileH

                    Kirigami.ShadowedRectangle {{
                        x: 2
                        y: 2
                        width: root.tileW
                        height: root.tileH
                        radius: root.rCtrl
                        color: root.shadowHardColor
                        shadow.size: 0
                    }}

                    Item {{
                        id: tileCard
                        x: tileWrap.isPressed ? 2 : (tileWrap.isHovered ? -1 : 0)
                        y: tileWrap.isPressed ? 2 : (tileWrap.isHovered ? -1 : 0)
                        width: root.tileW
                        height: root.tileH

                        Behavior on x {{
                            NumberAnimation {{
                                duration: tileWrap.isPressed ? 55 : 130
                                easing.type: tileWrap.isPressed ? Easing.OutQuad : (tileWrap.isHovered ? Easing.OutCubic : Easing.OutBack)
                            }}
                        }}
                        Behavior on y {{
                            NumberAnimation {{
                                duration: tileWrap.isPressed ? 55 : 130
                                easing.type: tileWrap.isPressed ? Easing.OutQuad : (tileWrap.isHovered ? Easing.OutCubic : Easing.OutBack)
                            }}
                        }}

                        Kirigami.ShadowedRectangle {{
                            anchors.fill: parent
                            radius: root.rCtrl
                            color: tileWrap.isHovered ? root.surfaceColor : root.sandColor
                            shadow.size: 0
                            border.color: root.frameColor
                            border.width: 1.5
                            Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                        }}

                        Item {{
                            id: wpClipWrap
                            anchors.fill: parent
                            anchors.margins: 1

                            Image {{
                                id: wpImg
                                anchors.fill: parent
                                visible: false
                                property bool usingFallback: false
                                property string requestedSource: root.wallpaperForDesktop(index)
                                source: (usingFallback && root.fallbackWallpaperUrl.length > 0) ? root.fallbackWallpaperUrl : requestedSource
                                onRequestedSourceChanged: usingFallback = false
                                onStatusChanged: function(status) {{
                                    if (status === Image.Error && !usingFallback && root.fallbackWallpaperUrl.length > 0) {{
                                        usingFallback = true
                                    }}
                                }}
                                fillMode: Image.Stretch
                                smooth: true
                                asynchronous: true
                            }}

                            Kirigami.ShadowedTexture {{
                                anchors.fill: parent
                                radius: Math.max(2, root.rCtrl - 1)
                                shadow.size: 0
                                border.width: 0
                                source: wpImg
                                visible: wpImg.status === Image.Ready
                                opacity: tileWrap.isCurrent ? 1.0 : 0.78
                            }}
                        }}

                        Kirigami.ShadowedRectangle {{
                            anchors.fill: parent
                            radius: root.rCtrl
                            color: "transparent"
                            shadow.size: 0
                            border.color: tileWrap.isCurrent ? root.frameColor : (tileWrap.isHovered ? root.yellowColor : root.mutedInk)
                            border.width: 1.5
                            Behavior on border.color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                        }}

                        Kirigami.ShadowedRectangle {{
                            width: 16
                            height: 16
                            radius: 6
                            shadow.size: 0
                            anchors.right: parent.right
                            anchors.bottom: parent.bottom
                            anchors.rightMargin: 4
                            anchors.bottomMargin: 4
                            color: tileWrap.isCurrent ? root.yellowColor : (tileWrap.isHovered ? root.selectionSoft : root.surfaceColor)
                            border.color: tileWrap.isCurrent ? root.frameColor : (root.isDark ? root.cBorder : root.mutedInk)
                            border.width: 1.5
                            Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                            Behavior on border.color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                            Text {{
                                anchors.centerIn: parent
                                text: String(index + 1)
                                color: tileWrap.isCurrent ? root.cInkOnAccent : root.inkColor
                                font.family: root.monoFont
                                font.pixelSize: 10
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}
                        }}
                    }}

                    MouseArea {{
                        id: tileMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: root.switchDesktopIdx(index)
                    }}
                }}
            }}
        }}
    }}

    compactRepresentation: PagerBody {{}}
    fullRepresentation: PagerBody {{}}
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
    readonly property int faceX: (boxRoot.pressed && boxRoot.shadowOffset > 0) ? boxRoot.shadowOffset : ((boxRoot.hovered && boxRoot.shadowOffset > 0) ? -boxRoot.hoverLift : 0)
    readonly property int faceY: (boxRoot.pressed && boxRoot.shadowOffset > 0) ? boxRoot.shadowOffset : ((boxRoot.hovered && boxRoot.shadowOffset > 0) ? -boxRoot.hoverLift : 0)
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


def build_all_pager(tokens: dict[str, Any], root: Path) -> list[Path]:
    pg = tokens["pager"]
    base = root / "dist" / "plasmoids" / pg["applet_id"]
    files = {
        base / "metadata.json": build_metadata_json(tokens),
        base / "contents" / "config" / "main.xml": build_main_xml(),
        base / "contents" / "config" / "config.qml": build_config_qml(),
        base / "contents" / "ui" / "configGeneral.qml": build_config_general_qml(),
        base / "contents" / "ui" / "SlabIcon.qml": build_slab_icon_qml(),
        base / "contents" / "ui" / "SlabBox.qml": build_slab_box_qml(tokens),
        base / "contents" / "ui" / "main.qml": build_main_qml(tokens),
    }
    written: list[Path] = []
    for path, content in files.items():
        write_text(path, content)
        written.append(path)
    resolver_src = root / "scripts" / "resolve_live_wallpaper.py"
    resolver_dst = base / "contents" / "scripts" / "resolve_live_wallpaper.py"
    resolver_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(resolver_src, resolver_dst)
    resolver_dst.chmod(0o755)
    written.append(resolver_dst)
    return written


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    tokens_data = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    out = build_all_pager(tokens_data, root_dir)
    print(f"Built {len(out)} Slab Pager plasmoid files.")
