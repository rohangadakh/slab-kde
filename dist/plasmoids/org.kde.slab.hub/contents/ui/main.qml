import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    activationTogglesExpanded: false
    toolTipMainText: ""
    toolTipSubText: ""

    property bool hubOpen: false
    readonly property int chipSize: 30
    readonly property int rCtrl: 8
    readonly property int rCard: 10
    readonly property bool isDark: (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5
    readonly property color cInkOnAccent: "#1C1B19"
    readonly property color cHoverNeutral: isDark ? "#33302B" : "#FFF3BF"
    readonly property color cBorder: isDark ? "#6E675C" : "#1C1B19"
    readonly property string inkColor: isDark ? "#F4EFE6" : "#1C1B19"
    readonly property string frameColor: isDark ? "#6E675C" : "#1C1B19"
    readonly property string shadowHardColor: isDark ? "#090908" : "#1C1B19"
    readonly property string surfaceColor: isDark ? "#211F1C" : "#FBF6F0"
    readonly property string hoverTint: isDark ? "#33302B" : "#FFF3BF"
    readonly property string activeTint: "#FFE066"
    readonly property string tileYellow: "#FFE066"
    readonly property string tileSky: "#8DB4FF"
    readonly property string tileCoral: "#FF9E8A"
    readonly property string tileMint: "#63E6BE"

    implicitWidth: chipSize + 4
    implicitHeight: parent ? parent.height : 36
    Layout.minimumWidth: chipSize + 4
    Layout.preferredWidth: chipSize + 4
    Layout.maximumWidth: chipSize + 4
    Layout.minimumHeight: 36
    Layout.preferredHeight: 36
    Layout.maximumHeight: 36

    function toggleHub() {
        hubOpen = !hubOpen
    }

    function closeHub() {
        hubOpen = false
    }

    function launchDetached(cmd) {
        cmdRunner.connectSource("sh -c " + shellQuote(cmd))
    }

    function triggerScreenshot() {
        hubOpen = false
        shotDelayTimer.restart()
    }

    function triggerLockScreen() {
        hubOpen = false
        lockDelayTimer.restart()
    }

    function shellQuote(s) {
        return "'" + String(s).replace(/'/g, "'\\''") + "'"
    }

    Connections {
        target: Plasmoid
        function onActivated() {
            root.toggleHub()
        }
    }

    Timer {
        id: shotDelayTimer
        interval: 220
        repeat: false
        onTriggered: root.launchDetached("nohup spectacle -r >/dev/null 2>&1 &")
    }

    Timer {
        id: lockDelayTimer
        interval: 120
        repeat: false
        onTriggered: root.launchDetached("loginctl lock-session")
    }

    Plasma5Support.DataSource {
        id: cmdRunner
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            disconnectSource(sourceName)
        }
    }

    Loader {
        id: hubLoader
        active: false
        onStatusChanged: {
            if (status === Loader.Error) {
                console.warn("Slab Hub failed to load HubOverlay.qml; ensure qml6-module-org-kde-layershell is installed.")
                Qt.callLater(function() { root.hubOpen = false })
            }
        }
    }

    onHubOpenChanged: {
        if (root.hubOpen) {
            hubLoader.setSource("HubOverlay.qml", { hubRoot: root })
            hubLoader.active = true
        } else {
            hubLoader.active = false
            hubLoader.source = ""
        }
    }

    onExpandedChanged: {
        if (root.expanded) {
            root.expanded = false
        }
    }

    fullRepresentation: Item {
        visible: Plasmoid.configuration.showTopBarButton !== false
        implicitWidth: root.chipSize + 4
        implicitHeight: parent ? parent.height : 36
        Layout.minimumWidth: root.chipSize + 4
        Layout.preferredWidth: root.chipSize + 4
        Layout.maximumWidth: root.chipSize + 4
        Layout.minimumHeight: 36
        Layout.preferredHeight: 36
        Layout.maximumHeight: 36

        Kirigami.ShadowedRectangle {
            visible: false
        }

        SlabBox {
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

            Item {
                x: parent.surfaceItem.x + 4
                y: parent.surfaceItem.y + 4
                width: 22
                height: 22

                SlabIcon {
                    anchors.fill: parent
                    source: Qt.resolvedUrl(root.hubOpen ? "../icons/hub-logo-light.svg" : (root.isDark ? "../icons/hub-logo-dark.svg" : "../icons/hub-logo-light.svg"))
                }
            }

            MouseArea {
                id: chipMouse
                anchors.fill: parent
                hoverEnabled: true
                onClicked: root.toggleHub()
            }
        }
    }
}
