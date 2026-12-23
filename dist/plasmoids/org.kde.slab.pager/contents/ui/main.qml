import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import QtCore
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.taskmanager as TaskManager
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    toolTipMainText: ""
    toolTipSubText: ""

    readonly property int tileW: 54
    readonly property int tileH: 30
    readonly property bool isDark: (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5
    readonly property color cInkOnAccent: "#1C1B19"
    readonly property color cHoverNeutral: isDark ? "#33302B" : "#FFF3BF"
    readonly property color cBorder: isDark ? "#6E675C" : "#1C1B19"
    readonly property string inkColor: isDark ? "#F4EFE6" : "#1C1B19"
    readonly property string frameColor: isDark ? "#6E675C" : "#1C1B19"
    readonly property string shadowHardColor: isDark ? "#090908" : "#1C1B19"
    readonly property string mutedInk: isDark ? "#B3AA9C" : "#4E4942"
    readonly property string sandColor: isDark ? "#211F1C" : "#FBF6F0"
    readonly property string surfaceColor: isDark ? "#2F2C27" : "#FFFFFF"
    readonly property string yellowColor: "#FFE066"
    readonly property string selectionSoft: isDark ? "#33302B" : "#FFF3BF"
    readonly property string monoFont: "JetBrains Mono"
    readonly property string uiFont: "Plus Jakarta Sans"
    readonly property int rCtrl: 8
    readonly property int rCard: 10
    readonly property int rMicro: 5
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

    function shellQuote(s) {
        return "'" + String(s || "").replace(/'/g, "'\\''") + "'"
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

    function toFileUrl(rawPath) {
        var s = String(rawPath || "").trim()
        if (s.length === 0) return ""
        if (s.indexOf("://") !== -1) {
            if (s.substring(0, 7) !== "file://") return s
            s = localPathFromUrl(s)
        }
        var parts = s.split("/")
        for (var i = 0; i < parts.length; i++) {
            parts[i] = encodeURIComponent(parts[i])
        }
        var joined = parts.join("/")
        if (joined.charAt(0) !== "/") joined = "/" + joined
        return "file://" + joined
    }

    function customWallpaperAt(idx) {
        var raw = String(customWallpapersJson || "").trim()
        if (raw.length === 0) return ""
        var items = []
        try {
            var parsed = JSON.parse(raw)
            if (parsed !== null && typeof parsed !== "string" && parsed.length !== undefined) {
                items = parsed
            }
        } catch (e) {
            items = raw.split(",")
        }
        if (items.length === 0) items = raw.split(",")
        if (idx < 0 || idx >= items.length) return ""
        return String(items[idx] || "").trim()
    }

    function wallpaperForDesktop(idx) {
        var custom = customWallpaperAt(idx)
        if (custom.length > 0) return toFileUrl(custom)
        if (liveWallpaperUrl.length > 0) return liveWallpaperUrl
        return fallbackWallpaperUrl
    }

    function refreshLiveWallpaper() {
        var cmd = "python3 " + shellQuote(resolverScriptPath) + " --thumb 110 62 10"
        wpResolver.connectSource(cmd)
    }

    function switchDesktopIdx(idx) {
        var target = idx + 1
        desktopSwitch.connectSource("sh -c 'qdbus6 org.kde.KWin /KWin setCurrentDesktop " + target + " 2>/dev/null || qdbus-qt6 org.kde.KWin /KWin setCurrentDesktop " + target + " 2>/dev/null || qdbus org.kde.KWin /KWin setCurrentDesktop " + target + "'")
        refreshLiveWallpaper()
    }

    Component.onCompleted: {
        Plasmoid.toolTipMainText = ""
        Plasmoid.toolTipSubText = ""
        refreshLiveWallpaper()
    }

    onIsDarkChanged: pagerDarkTimer.restart()

    TaskManager.VirtualDesktopInfo {
        id: desktopInfo
        onCurrentDesktopChanged: root.refreshLiveWallpaper()
    }

    Plasma5Support.DataSource {
        id: wpResolver
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (out.length > 0 && out !== root.liveWallpaperUrl) {
                root.liveWallpaperUrl = out
            }
            disconnectSource(sourceName)
        }
    }

    Timer {
        id: pagerDarkTimer
        interval: 400
        repeat: false
        onTriggered: root.refreshLiveWallpaper()
    }

    Timer {
        interval: 300000
        running: true
        repeat: true
        onTriggered: root.refreshLiveWallpaper()
    }

    Plasma5Support.DataSource {
        id: desktopSwitch
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            disconnectSource(sourceName)
        }
    }

    component PagerBody: Item {
        implicitWidth: root.totalW
        implicitHeight: parent ? parent.height : root.totalH
        Layout.minimumWidth: root.totalW
        Layout.preferredWidth: root.totalW
        Layout.maximumWidth: root.totalW
        Layout.minimumHeight: root.totalH
        Layout.preferredHeight: root.totalH
        Layout.maximumHeight: root.totalH

        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.NoButton
            onWheel: function(wheel) {
                var ids = root.desktopList
                if (ids.length <= 1) return
                var cur = ids.indexOf(desktopInfo.currentDesktop)
                if (cur < 0) cur = 0
                var nextIdx = (wheel.angleDelta.y > 0) ? (cur - 1 + ids.length) % ids.length : (cur + 1) % ids.length
                root.switchDesktopIdx(nextIdx)
            }
        }

        Row {
            x: 1
            anchors.verticalCenter: parent.verticalCenter
            anchors.verticalCenterOffset: -1
            spacing: 8

            Repeater {
                model: root.desktopList

                Item {
                    id: tileWrap
                    readonly property bool isCurrent: desktopInfo.currentDesktop === modelData || (desktopInfo.desktopIds.length === 0 && index === 0)
                    readonly property bool isHovered: tileMouse.containsMouse
                    readonly property bool isPressed: tileMouse.pressed
                    width: root.tileW
                    height: root.tileH

                    Kirigami.ShadowedRectangle {
                        x: 2
                        y: 2
                        width: root.tileW
                        height: root.tileH
                        radius: root.rCtrl
                        color: root.shadowHardColor
                        shadow.size: 0
                    }

                    Item {
                        id: tileCard
                        x: tileWrap.isPressed ? 2 : (tileWrap.isHovered ? -1 : 0)
                        y: tileWrap.isPressed ? 2 : (tileWrap.isHovered ? -1 : 0)
                        width: root.tileW
                        height: root.tileH

                        Behavior on x {
                            NumberAnimation {
                                duration: tileWrap.isPressed ? 55 : 130
                                easing.type: tileWrap.isPressed ? Easing.OutQuad : (tileWrap.isHovered ? Easing.OutCubic : Easing.OutBack)
                            }
                        }
                        Behavior on y {
                            NumberAnimation {
                                duration: tileWrap.isPressed ? 55 : 130
                                easing.type: tileWrap.isPressed ? Easing.OutQuad : (tileWrap.isHovered ? Easing.OutCubic : Easing.OutBack)
                            }
                        }

                        Kirigami.ShadowedRectangle {
                            anchors.fill: parent
                            radius: root.rCtrl
                            color: tileWrap.isHovered ? root.surfaceColor : root.sandColor
                            shadow.size: 0
                            border.color: root.frameColor
                            border.width: 1.5
                            Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                        }

                        Item {
                            id: wpClipWrap
                            anchors.fill: parent
                            anchors.margins: 1

                            Image {
                                id: wpImg
                                anchors.fill: parent
                                visible: false
                                property bool usingFallback: false
                                property string requestedSource: root.wallpaperForDesktop(index)
                                source: (usingFallback && root.fallbackWallpaperUrl.length > 0) ? root.fallbackWallpaperUrl : requestedSource
                                onRequestedSourceChanged: usingFallback = false
                                onStatusChanged: function(status) {
                                    if (status === Image.Error && !usingFallback && root.fallbackWallpaperUrl.length > 0) {
                                        usingFallback = true
                                    }
                                }
                                fillMode: Image.Stretch
                                smooth: true
                                asynchronous: true
                            }

                            Kirigami.ShadowedTexture {
                                anchors.fill: parent
                                radius: Math.max(2, root.rCtrl - 1)
                                shadow.size: 0
                                border.width: 0
                                source: wpImg
                                visible: wpImg.status === Image.Ready
                                opacity: tileWrap.isCurrent ? 1.0 : 0.78
                            }
                        }

                        Kirigami.ShadowedRectangle {
                            anchors.fill: parent
                            radius: root.rCtrl
                            color: "transparent"
                            shadow.size: 0
                            border.color: tileWrap.isCurrent ? root.frameColor : (tileWrap.isHovered ? root.yellowColor : root.mutedInk)
                            border.width: 1.5
                            Behavior on border.color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                        }

                        Kirigami.ShadowedRectangle {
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
                            Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                            Behavior on border.color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                            Text {
                                anchors.centerIn: parent
                                text: String(index + 1)
                                color: tileWrap.isCurrent ? root.cInkOnAccent : root.inkColor
                                font.family: root.monoFont
                                font.pixelSize: 10
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                        }
                    }

                    MouseArea {
                        id: tileMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: root.switchDesktopIdx(index)
                    }
                }
            }
        }
    }

    compactRepresentation: PagerBody {}
    fullRepresentation: PagerBody {}
}
