import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import QtQuick.Effects

PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    toolTipMainText: ""
    toolTipSubText: ""
    implicitWidth: 498
    implicitHeight: 216
    Layout.minimumWidth: 498
    Layout.preferredWidth: 498
    Layout.maximumWidth: 498
    Layout.minimumHeight: 216
    Layout.preferredHeight: 216
    Layout.maximumHeight: 216
    readonly property bool isDark: (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5
    readonly property color cCanvas: isDark ? "#181715" : "#FBF7F0"
    readonly property color cCard: isDark ? "#24221F" : "#FFFFFF"
    readonly property color cTrack: isDark ? "#2F2C27" : "#F2ECE1"
    readonly property color cBorder: isDark ? "#6E675C" : "#1C1B19"
    readonly property color cInnerBorder: isDark ? "#3E3A34" : "#DDD4C5"
    readonly property color cShadow: isDark ? "#090908" : "#1C1B19"
    readonly property color cInk: isDark ? "#F4EFE6" : "#1C1B19"
    readonly property color cInkMuted: isDark ? "#B3AA9C" : "#4E4942"
    readonly property color cInkOnAccent: "#1C1B19"
    readonly property color cHoverNeutral: isDark ? "#33302B" : "#FFF3BF"
    readonly property string monoFont: "JetBrains Mono"
    readonly property string uiFont: "Plus Jakarta Sans"
    readonly property bool isPlaying: mprisLoader.item !== null && Boolean(mprisLoader.item.playing)
    readonly property bool hasPlayer: mprisLoader.item !== null && Boolean(mprisLoader.item.hasPlayer)
    readonly property bool hasTrack: hasPlayer && mprisLoader.item !== null && String(mprisLoader.item.track || "").length > 0
    readonly property string trackTitle: hasTrack ? String(mprisLoader.item.track) : "Nothing Playing"
    readonly property string trackArtist: hasTrack ? (String(mprisLoader.item.artist || "") || "Open Spotify, Chrome, or a media player") : "Open Spotify, Chrome, or a media player"
    readonly property string mediaArtUrl: hasTrack && mprisLoader.item.artUrl ? String(mprisLoader.item.artUrl) : ""
    readonly property string playerLabel: hasTrack && mprisLoader.item.playerName ? String(mprisLoader.item.playerName).toUpperCase() : "SIDE A"
    readonly property real trackLength: (mprisLoader.item && mprisLoader.item.lengthMicros > 0) ? Number(mprisLoader.item.lengthMicros) : 0
    readonly property real trackPosition: mprisLoader.item ? Number(mprisLoader.item.positionMicros || 0) : 0
    readonly property real playProgress: trackLength > 0 ? Math.max(0, Math.min(1, trackPosition / trackLength)) : 0
    property bool eqTick: false
    property var waveHeights: [16, 24, 32, 22, 36, 28, 18, 30, 38, 24, 34, 20, 28, 38, 26, 18, 32, 24, 30, 16]
    function fmtTime(us) {
        if (!us || us <= 0) return "0:00"
        var sec = Math.floor(us / 1000000)
        var mm = Math.floor(sec / 60)
        var ss = sec % 60
        return mm + ":" + (ss < 10 ? "0" + ss : ss)
    }
    function eqHeightFor(i) {
        if (!isPlaying) return 6
        if (i === 0) return eqTick ? 16 : 9
        if (i === 1) return eqTick ? 9 : 15
        return eqTick ? 13 : 8
    }
    Loader { id: mprisLoader; source: "MprisBridge.qml" }
    Timer {
        interval: 1000
        running: isPlaying && trackLength > 0
        repeat: true
        onTriggered: { if (mprisLoader.item && mprisLoader.item.updatePosition) mprisLoader.item.updatePosition() }
    }
    Timer {
        interval: 300
        running: isPlaying
        repeat: true
        onTriggered: eqTick = !eqTick
    }

    fullRepresentation: Item {
        implicitWidth: 498
        implicitHeight: 216
        Rectangle {
            x: 9
            y: 9
            width: 486
            height: 204
            radius: 20
            color: root.cShadow
            border.width: 0
        }
        Rectangle {
            x: 6
            y: 6
            width: 486
            height: 204
            radius: 20
            color: root.cCanvas
            border.width: 2
            border.color: root.cBorder
            clip: true
            Rectangle {
                x: 16
                y: 26
                width: 144
                height: 144
                radius: 72
                color: root.cTrack
                border.width: 1
                border.color: root.cBorder
            }
            Item {
                x: 22
                y: 32
                width: 132
                height: 132
                Rectangle {
                    x: 3
                    y: 3
                    width: 132
                    height: 132
                    radius: 66
                    color: root.cShadow
                    border.width: 0
                }
                Rectangle {
                    id: vinylDisc
                    width: 132
                    height: 132
                    radius: 66
                    color: "#1C1B19"
                    border.width: 2
                    border.color: "#1C1B19"
                    clip: true
                    NumberAnimation on rotation { from: 0; to: 360; duration: 7500; loops: Animation.Infinite; running: root.isPlaying; alwaysRunToEnd: false }
                    Rectangle { anchors.centerIn: parent; width: 114; height: 114; radius: 57; color: Qt.rgba(0, 0, 0, 0); border.width: 1; border.color: root.isDark ? "#36332D" : "#3E3A34" }
                    Rectangle { anchors.centerIn: parent; width: 92; height: 92; radius: 46; color: Qt.rgba(0, 0, 0, 0); border.width: 1; border.color: root.isDark ? "#36332D" : "#3E3A34" }
                    Rectangle { anchors.centerIn: parent; width: 70; height: 70; radius: 35; color: Qt.rgba(0, 0, 0, 0); border.width: 1; border.color: root.isDark ? "#36332D" : "#3E3A34" }
                    Canvas {
                        anchors.fill: parent
                        onPaint: {
                            var ctx = getContext("2d")
                            ctx.reset()
                            ctx.beginPath()
                            ctx.arc(width / 2, height / 2, width / 2 - 2, 0, Math.PI * 2)
                            ctx.clip()
                            ctx.fillStyle = "rgba(255, 255, 255, 0.08)"
                            ctx.save()
                            ctx.translate(width / 2, height / 2)
                            ctx.rotate(0.42)
                            ctx.fillRect(-width * 0.35, -width / 2, width * 0.22, width)
                            ctx.rotate(Math.PI)
                            ctx.fillStyle = "rgba(255, 255, 255, 0.05)"
                            ctx.fillRect(-width * 0.26, -width / 2, width * 0.14, width)
                            ctx.restore()
                        }
                        Component.onCompleted: requestPaint()
                    }
                    Rectangle {
                        anchors.centerIn: parent
                        width: 48
                        height: 48
                        radius: 24
                        color: "#CFA8F5"
                        border.width: 0
                    }
                    Item {
                        anchors.centerIn: parent
                        width: 46
                        height: 46
                        visible: root.mediaArtUrl.length > 0
                        Image {
                            id: albumArt
                            anchors.fill: parent
                            source: root.mediaArtUrl
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                            sourceSize.width: 96
                            sourceSize.height: 96
                            visible: false
                            layer.enabled: true
                        }
                        Rectangle {
                            id: albumMask
                            anchors.fill: parent
                            radius: width / 2
                            color: "#000000"
                            visible: false
                            layer.enabled: true
                        }
                        MultiEffect {
                            anchors.fill: parent
                            source: albumArt
                            maskSource: albumMask
                            maskEnabled: true
                            maskThresholdMin: 0.5
                            maskSpreadAtMin: 1.0
                        }
                    }
                    Rectangle {
                        anchors.centerIn: parent
                        width: 48
                        height: 48
                        radius: 24
                        color: "transparent"
                        border.width: 2
                        border.color: "#1C1B19"
                        z: 10
                    }
                    Rectangle {
                        anchors.centerIn: parent
                        width: 10
                        height: 10
                        radius: 5
                        color: "#FBF7F0"
                        border.width: 1
                        border.color: "#1C1B19"
                        z: 10
                    }
                }
            }
            Rectangle {
                x: 128
                y: 142
                width: 10
                height: 10
                radius: 5
                color: "#6E675C"
                border.width: 1
                border.color: "#1C1B19"
            }
            Item {
                id: tonearmItem
                x: 104
                y: 32
                width: 72
                height: 104
                property real tonearmAngle: root.isPlaying ? 24 : 0
                transform: Rotation { origin.x: 40; origin.y: 16; angle: tonearmItem.tonearmAngle; Behavior on angle { NumberAnimation { duration: 480; easing.type: Easing.OutCubic } } }
                Image {
                    anchors.fill: parent
                    source: Qt.resolvedUrl("../icons/tonearm.svg")
                    fillMode: Image.PreserveAspectFit
                    smooth: true
                }
            }
            Rectangle {
                x: 182
                y: 18
                width: 290
                height: 22
                color: Qt.rgba(0, 0, 0, 0)
                Rectangle {
                    width: 104
                    height: 20
                    radius: 6
                    color: "#CFA8F5"
                    border.width: 1
                    border.color: "#1C1B19"
                    Text {
                        anchors.centerIn: parent
                        text: root.isPlaying ? "NOW PLAYING" : (root.hasTrack ? "PAUSED" : "IDLE")
                        color: root.cInkOnAccent
                        font.family: root.monoFont
                        font.pixelSize: 9
                        font.weight: Font.ExtraBold
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }
                }
                Text {
                    x: 112
                    anchors.verticalCenter: parent.verticalCenter
                    text: root.playerLabel
                    color: root.cInkMuted
                    font.family: root.monoFont
                    font.pixelSize: 10
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Row {
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 3
                    Repeater {
                        model: 3
                        Rectangle {
                            required property int index
                            width: 5
                            property int barH: root.eqHeightFor(index)
                            height: root.isPlaying ? barH : Math.max(3, Math.round(20 * 0.28))
                            y: 20 - height
                            radius: 2
                            color: index === 0 ? "#63E6BE" : (index === 1 ? "#FFE066" : "#FF9E8A")
                            border.width: 1
                            border.color: "#1C1B19"
                            Behavior on height { NumberAnimation { duration: 280; easing.type: Easing.OutCubic } }
                        }
                    }
                }
            }
            Text {
                x: 182
                y: 46
                width: 290
                elide: Text.ElideRight
                text: root.trackTitle
                color: root.cInk
                font.family: root.uiFont
                font.pixelSize: 16
                font.weight: Font.ExtraBold
                font.hintingPreference: Font.PreferDefaultHinting
                renderType: Text.NativeRendering
            }
            Text {
                x: 182
                y: 68
                width: 290
                elide: Text.ElideRight
                text: root.trackArtist
                color: root.cInkMuted
                font.family: root.uiFont
                font.pixelSize: 12
                font.weight: Font.DemiBold
                font.hintingPreference: Font.PreferDefaultHinting
                renderType: Text.NativeRendering
            }
            Item {
                x: 182
                y: 92
                width: 290
                height: 44
                Row {
                    anchors.centerIn: parent
                    spacing: 3
                    Repeater {
                        model: 20
                        Rectangle {
                            required property int index
                            width: 11
                            height: root.waveHeights[index]
                            anchors.verticalCenter: parent.verticalCenter
                            radius: 3
                            color: (index + 1) / 20 <= root.playProgress + 0.001 && root.trackLength > 0 ? "#FF9E8A" : root.cTrack
                            border.width: 1
                            border.color: (index + 1) / 20 <= root.playProgress + 0.001 && root.trackLength > 0 ? "#1C1B19" : root.cBorder
                        }
                    }
                }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: { if (root.trackLength <= 0) return; if (mprisLoader.item && mprisLoader.item.seekToFraction) mprisLoader.item.seekToFraction(mouse.x / width) }
                }
            }
            Text {
                x: 182
                y: 138
                text: root.fmtTime(root.trackPosition)
                color: root.cInkMuted
                font.family: root.monoFont
                font.pixelSize: 10
                font.weight: Font.Bold
                font.hintingPreference: Font.PreferDefaultHinting
                renderType: Text.NativeRendering
            }
            Text {
                anchors.right: parent.right
                anchors.rightMargin: 14
                y: 138
                text: root.fmtTime(root.trackLength)
                color: root.cInkMuted
                font.family: root.monoFont
                font.pixelSize: 10
                font.weight: Font.Bold
                font.hintingPreference: Font.PreferDefaultHinting
                renderType: Text.NativeRendering
            }
            Row {
                x: 182
                y: 158
                spacing: 10
                Item {
                    width: 36
                    height: 36
                    Rectangle { x: 2; y: 2; width: 34; height: 34; radius: 8; color: root.cShadow; border.width: 0 }
                    Rectangle {
                        id: prevFace
                        width: 34
                        height: 34
                        radius: 8
                        x: prevMouse.pressed ? 2 : (prevMouse.containsMouse ? -1 : 0)
                        y: prevMouse.pressed ? 2 : (prevMouse.containsMouse ? -1 : 0)
                        color: prevMouse.containsMouse ? root.cHoverNeutral : root.cCard
                        border.width: 2
                        border.color: root.cBorder
                        Behavior on x { NumberAnimation { duration: prevMouse.pressed ? 55 : 130; easing.type: prevMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on y { NumberAnimation { duration: prevMouse.pressed ? 55 : 130; easing.type: prevMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                        Image { anchors.centerIn: parent; width: 18; height: 18; source: Qt.resolvedUrl(root.isDark ? "../icons/prev-chalk.svg" : "../icons/prev.svg"); smooth: true }
                        MouseArea { id: prevMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (mprisLoader.item && mprisLoader.item.previous) mprisLoader.item.previous() }
                    }
                }
                Item {
                    width: 72
                    height: 36
                    Rectangle { x: 2; y: 2; width: 66; height: 34; radius: 10; color: root.cShadow; border.width: 0 }
                    Rectangle {
                        id: playFace
                        width: 66
                        height: 34
                        radius: 10
                        x: playMouse.pressed ? 2 : (playMouse.containsMouse ? -1 : 0)
                        y: playMouse.pressed ? 2 : (playMouse.containsMouse ? -1 : 0)
                        color: playMouse.containsMouse ? "#FFEB99" : "#FFE066"
                        border.width: 2
                        border.color: "#1C1B19"
                        Behavior on x { NumberAnimation { duration: playMouse.pressed ? 55 : 130; easing.type: playMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on y { NumberAnimation { duration: playMouse.pressed ? 55 : 130; easing.type: playMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                        Image { anchors.centerIn: parent; width: 20; height: 20; source: Qt.resolvedUrl(root.isPlaying ? "../icons/pause.svg" : "../icons/play.svg"); smooth: true }
                        MouseArea { id: playMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (mprisLoader.item && mprisLoader.item.playPause) mprisLoader.item.playPause() }
                    }
                }
                Item {
                    width: 36
                    height: 36
                    Rectangle { x: 2; y: 2; width: 34; height: 34; radius: 8; color: root.cShadow; border.width: 0 }
                    Rectangle {
                        id: nextFace
                        width: 34
                        height: 34
                        radius: 8
                        x: nextMouse.pressed ? 2 : (nextMouse.containsMouse ? -1 : 0)
                        y: nextMouse.pressed ? 2 : (nextMouse.containsMouse ? -1 : 0)
                        color: nextMouse.containsMouse ? root.cHoverNeutral : root.cCard
                        border.width: 2
                        border.color: root.cBorder
                        Behavior on x { NumberAnimation { duration: nextMouse.pressed ? 55 : 130; easing.type: nextMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on y { NumberAnimation { duration: nextMouse.pressed ? 55 : 130; easing.type: nextMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                        Image { anchors.centerIn: parent; width: 18; height: 18; source: Qt.resolvedUrl(root.isDark ? "../icons/next-chalk.svg" : "../icons/next.svg"); smooth: true }
                        MouseArea { id: nextMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (mprisLoader.item && mprisLoader.item.next) mprisLoader.item.next() }
                    }
                }
            }
            Rectangle {
                anchors.fill: parent
                radius: 20
                color: "transparent"
                border.width: 2
                border.color: root.cBorder
                z: 50
            }
        }
    }
    compactRepresentation: Item {
        implicitWidth: 32
        implicitHeight: 32
        Image {
            anchors.centerIn: parent
            width: 28
            height: 28
            source: Qt.resolvedUrl("../icons/compact.svg")
            smooth: true
        }
    }
}
