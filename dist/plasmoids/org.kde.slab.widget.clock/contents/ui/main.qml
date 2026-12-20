import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as Plasma5Support

PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    toolTipMainText: ""
    toolTipSubText: ""
    implicitWidth: 400
    implicitHeight: 128
    Layout.minimumWidth: 400
    Layout.preferredWidth: 400
    Layout.maximumWidth: 400
    Layout.minimumHeight: 128
    Layout.preferredHeight: 128
    Layout.maximumHeight: 128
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
    function shellQuote(s) {
        return "'" + String(s).replace(/'/g, "'\\''") + "'"
    }
    property date nowDate: new Date()
    property bool colonOn: true
    readonly property bool use24Hour: Plasmoid.configuration.use24Hour !== false
    readonly property int hourRaw: nowDate.getHours()
    readonly property int hour12: hourRaw % 12 === 0 ? 12 : hourRaw % 12
    readonly property string hourText: (use24Hour ? hourRaw : hour12) < 10 ? "0" + (use24Hour ? hourRaw : hour12) : "" + (use24Hour ? hourRaw : hour12)
    readonly property string minText: nowDate.getMinutes() < 10 ? "0" + nowDate.getMinutes() : "" + nowDate.getMinutes()
    readonly property string ampmText: hourRaw < 12 ? "AM" : "PM"
    readonly property string weekdayText: Qt.formatDate(nowDate, "ddd").toUpperCase()
    readonly property string monthText: Qt.formatDate(nowDate, "MMM").toUpperCase()
    function saveClockFormat(nextUse24) {
        var code = "import os,sys,tempfile,json; d=os.path.join(os.environ.get('XDG_STATE_HOME', os.path.expanduser('~/.local/state')), 'slab-light'); os.makedirs(d,exist_ok=True); p=os.path.join(d,'clock_format.json'); fd,t=tempfile.mkstemp(dir=d); os.write(fd,json.dumps({'use24Hour': sys.argv[1]=='true'}).encode()); os.close(fd); os.replace(t,p)"
        clockFmtDs.connectSource("python3 -c " + shellQuote(code) + " " + (nextUse24 ? "true" : "false"))
    }
    Plasma5Support.DataSource {
        id: clockFmtDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) { disconnectSource(sourceName) }
    }
    Timer {
        interval: 1000
        running: true
        repeat: true
        triggeredOnStart: true
        onTriggered: { root.nowDate = new Date(); root.colonOn = !root.colonOn }
    }

    fullRepresentation: Item {
        implicitWidth: 400
        implicitHeight: 128
        Item {
            x: 6
            y: 1
            width: 100
            height: 100
            Rectangle {
                x: 3
                y: 3
                width: 96
                height: 96
                radius: 18
                color: root.cShadow
                border.width: 0
            }
            Rectangle {
                width: 96
                height: 96
                radius: 18
                color: "#FFF3BF"
                border.width: 2
                border.color: "#1C1B19"
                clip: true
                Rectangle {
                    x: 2
                    y: 2
                    width: parent.width - 4
                    height: 45
                    topLeftRadius: 16
                    topRightRadius: 16
                    bottomLeftRadius: 0
                    bottomRightRadius: 0
                    color: Qt.rgba(1, 1, 1, 0.38)
                }
                Rectangle {
                    y: 47
                    width: parent.width
                    height: 2
                    color: Qt.rgba(0.11, 0.106, 0.098, 0.24)
                }
                Rectangle {
                    x: 2
                    y: 47
                    width: 5
                    height: 5
                    radius: 2
                    color: "#1C1B19"
                }
                Rectangle {
                    x: 89
                    y: 47
                    width: 5
                    height: 5
                    radius: 2
                    color: "#1C1B19"
                }
                Text {
                    anchors.centerIn: parent
                    text: root.hourText
                    color: "#1C1B19"
                    font.family: root.monoFont
                    font.pixelSize: 50
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Rectangle {
                    anchors.fill: parent
                    radius: 18
                    color: "transparent"
                    border.width: 2
                    border.color: "#1C1B19"
                    z: 50
                }
            }
        }
        Column {
            x: 108
            y: 34
            spacing: 16
            Rectangle {
                width: 10
                height: 10
                radius: 5
                color: "#FFE066"
                border.width: 1.8
                border.color: "#1C1B19"
                opacity: root.colonOn ? 1.0 : 0.28
                Behavior on opacity { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
            }
            Rectangle {
                width: 10
                height: 10
                radius: 5
                color: "#FFE066"
                border.width: 1.8
                border.color: "#1C1B19"
                opacity: root.colonOn ? 1.0 : 0.28
                Behavior on opacity { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
            }
        }
        Item {
            x: 124
            y: 1
            width: 100
            height: 100
            Rectangle {
                x: 3
                y: 3
                width: 96
                height: 96
                radius: 18
                color: root.cShadow
                border.width: 0
            }
            Rectangle {
                width: 96
                height: 96
                radius: 18
                color: "#FFF3BF"
                border.width: 2
                border.color: "#1C1B19"
                clip: true
                Rectangle {
                    x: 2
                    y: 2
                    width: parent.width - 4
                    height: 45
                    topLeftRadius: 16
                    topRightRadius: 16
                    bottomLeftRadius: 0
                    bottomRightRadius: 0
                    color: Qt.rgba(1, 1, 1, 0.38)
                }
                Rectangle {
                    y: 47
                    width: parent.width
                    height: 2
                    color: Qt.rgba(0.11, 0.106, 0.098, 0.24)
                }
                Rectangle {
                    x: 2
                    y: 47
                    width: 5
                    height: 5
                    radius: 2
                    color: "#1C1B19"
                }
                Rectangle {
                    x: 89
                    y: 47
                    width: 5
                    height: 5
                    radius: 2
                    color: "#1C1B19"
                }
                Text {
                    anchors.centerIn: parent
                    text: root.minText
                    color: "#1C1B19"
                    font.family: root.monoFont
                    font.pixelSize: 50
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Rectangle {
                    anchors.fill: parent
                    radius: 18
                    color: "transparent"
                    border.width: 2
                    border.color: "#1C1B19"
                    z: 50
                }
            }
        }
        Item {
            x: 238
            y: 1
            width: 86
            height: 100
            Rectangle {
                x: 3
                y: 3
                width: 82
                height: 96
                radius: 18
                color: root.cShadow
                border.width: 0
            }
            Rectangle {
                width: 82
                height: 96
                radius: 18
                color: root.cCard
                border.width: 2
                border.color: "#1C1B19"
                clip: true
                Rectangle {
                    x: 2
                    y: 2
                    width: parent.width - 4
                    height: 26
                    topLeftRadius: 16
                    topRightRadius: 16
                    bottomLeftRadius: 0
                    bottomRightRadius: 0
                    color: "#FF9E8A"
                }
                Rectangle {
                    x: 2
                    y: 28
                    width: parent.width - 4
                    height: 2
                    color: "#1C1B19"
                }
                Rectangle {
                    x: 7
                    y: 11
                    width: 5
                    height: 5
                    radius: 2
                    color: root.cInkOnAccent
                    border.width: 1
                    border.color: "#1C1B19"
                }
                Rectangle {
                    x: 70
                    y: 11
                    width: 5
                    height: 5
                    radius: 2
                    color: root.cInkOnAccent
                    border.width: 1
                    border.color: "#1C1B19"
                }
                Text {
                    x: 2
                    y: 9
                    width: parent.width - 4
                    horizontalAlignment: Text.AlignHCenter
                    text: root.weekdayText
                    color: root.cInkOnAccent
                    font.family: root.monoFont
                    font.pixelSize: 10
                    font.weight: Font.ExtraBold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Text {
                    anchors.centerIn: parent
                    anchors.verticalCenterOffset: 6
                    text: "" + root.nowDate.getDate()
                    color: root.cInk
                    font.family: root.monoFont
                    font.pixelSize: 26
                    font.weight: Font.ExtraBold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Text {
                    anchors.centerIn: parent
                    anchors.verticalCenterOffset: 26
                    text: root.monthText
                    color: root.cInkMuted
                    font.family: root.monoFont
                    font.pixelSize: 10
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Rectangle {
                    anchors.fill: parent
                    radius: 18
                    color: "transparent"
                    border.width: 2
                    border.color: "#1C1B19"
                    z: 50
                }
            }
        }
        Item {
            x: 257
            y: 106
            width: 44
            height: 20
            Rectangle {
                x: 2
                y: 2
                width: 42
                height: 16
                radius: 8
                color: root.cShadow
                border.width: 0
            }
            Rectangle {
                id: fmtFace
                width: 42
                height: 16
                radius: 8
                color: fmtMouse.containsMouse ? root.cHoverNeutral : root.cCard
                border.width: 2
                border.color: root.cBorder
                Behavior on x { NumberAnimation { duration: fmtMouse.pressed ? 55 : 130; easing.type: fmtMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                Behavior on y { NumberAnimation { duration: fmtMouse.pressed ? 55 : 130; easing.type: fmtMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                x: fmtMouse.pressed ? 2 : (fmtMouse.containsMouse ? -1 : 0)
                y: fmtMouse.pressed ? 2 : (fmtMouse.containsMouse ? -1 : 0)
                Text {
                    anchors.centerIn: parent
                    text: root.use24Hour ? "24H" : root.ampmText
                    color: root.cInk
                    font.family: root.monoFont
                    font.pixelSize: 9
                    font.weight: Font.ExtraBold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                MouseArea {
                    id: fmtMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: { var nextUse24 = !root.use24Hour; Plasmoid.configuration.use24Hour = nextUse24; root.saveClockFormat(nextUse24) }
                }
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
