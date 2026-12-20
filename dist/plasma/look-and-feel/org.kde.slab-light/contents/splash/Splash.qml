import QtQuick

Rectangle {
    id: root
    color: "#FBF7F0"

    property int stage: 0

    readonly property string uiFont: "Plus Jakarta Sans"
    readonly property string monoFont: "JetBrains Mono"
    readonly property string inkColor: "#1C1B19"
    readonly property string mutedColor: "#4E4942"
    readonly property string surfaceColor: "#FFFFFF"
    readonly property string marigoldColor: "#FFE066"
    readonly property string coralColor: "#FF9E8A"
    readonly property string skyColor: "#8DB4FF"
    readonly property string mintColor: "#63E6BE"
    readonly property string trackColor: "#F2ECE1"
    readonly property string shadowColor: "#1C1B19"

    Image {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: -28
        width: 64
        height: 64
        source: Qt.resolvedUrl("../images/slab-logo-emblem.svg")
        fillMode: Image.PreserveAspectFit
        smooth: true
    }

    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: 34
        width: 220
        height: 10
        radius: 5
        color: root.surfaceColor
        border.width: 2
        border.color: root.inkColor
        clip: true

        Rectangle {
            x: 2
            y: 2
            height: 6
            radius: 3
            width: Math.max(8, Math.round(216 * Math.min(1, Math.max(0.04, root.stage / 6))))
            color: root.marigoldColor
            Behavior on width {
                NumberAnimation {
                    duration: 130
                    easing.type: Easing.OutCubic
                }
            }
        }
    }
}
