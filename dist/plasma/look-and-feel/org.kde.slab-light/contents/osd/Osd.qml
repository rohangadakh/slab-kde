import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.workspace.osd

OsdWindow {
    id: osdWin

    LayoutMirroring.enabled: Application.layoutDirection === Qt.RightToLeft
    LayoutMirroring.childrenInherit: true

    property alias timeout: osdRoot.timeout
    property alias osdValue: osdRoot.osdValue
    property alias osdMaxValue: osdRoot.osdMaxValue
    property alias osdAdditionalText: osdRoot.osdAdditionalText
    property alias icon: osdRoot.icon
    property alias showingProgress: osdRoot.showingProgress

    width: Math.max(Math.min(Screen.desktopAvailableWidth / 2, mainItem.implicitWidth), 260) + leftPadding + rightPadding
    height: mainItem.implicitHeight + topPadding + bottomPadding

    mainItem: Item {
        id: osdRoot
        property int timeout: 1800
        property var osdValue: 0
        property int osdMaxValue: 100
        property string osdAdditionalText: ""
        property string icon: ""
        property bool showingProgress: false

        implicitWidth: Math.max(248, osdLayout.implicitWidth + 16)
        implicitHeight: osdLayout.implicitHeight + 12

        RowLayout {
            id: osdLayout
            anchors.fill: parent
            anchors.margins: 6
            spacing: 12

            Kirigami.Icon {
                id: osdKirigamiIcon
                Layout.preferredWidth: 22
                Layout.preferredHeight: 22
                Layout.alignment: Qt.AlignVCenter
                source: osdRoot.icon
                visible: valid
            }

            Image {
                Layout.preferredWidth: 22
                Layout.preferredHeight: 22
                Layout.alignment: Qt.AlignVCenter
                visible: !osdKirigamiIcon.valid
                source: {
                    var ic = String(osdRoot.icon).toLowerCase()
                    if (ic.indexOf("mute") !== -1) return Qt.resolvedUrl("../images/icons/volume-muted.svg")
                    if (ic.indexOf("microphone") !== -1 || ic.indexOf("mic") !== -1) return Qt.resolvedUrl("../images/icons/microphone.svg")
                    if (ic.indexOf("brightness") !== -1 || ic.indexOf("sun") !== -1) return Qt.resolvedUrl("../images/icons/sun.svg")
                    if (ic.indexOf("volume") !== -1 || ic.indexOf("audio") !== -1) return Qt.resolvedUrl("../images/icons/volume.svg")
                    return Qt.resolvedUrl("../images/slab-logo-emblem.svg")
                }
                sourceSize.width: 22
                sourceSize.height: 22
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignVCenter
                spacing: 4

                Text {
                    Layout.fillWidth: true
                    visible: text.length > 0
                    text: osdRoot.showingProgress ? osdRoot.osdAdditionalText : String(osdRoot.osdValue ?? "")
                    color: "#1C1B19"
                    font.family: "Plus Jakarta Sans"
                    font.pixelSize: 12
                    font.bold: true
                    elide: Text.ElideRight
                    renderType: Text.NativeRendering
                }

                RowLayout {
                    visible: osdRoot.showingProgress
                    Layout.fillWidth: true
                    spacing: 10

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.minimumWidth: 140
                        Layout.preferredHeight: 14
                        radius: 7
                        color: "#F2ECE1"
                        border.width: 2
                        border.color: "#1C1B19"
                        clip: true

                        Rectangle {
                            x: 2
                            y: 2
                            height: 10
                            radius: 5
                            property real ratio: osdRoot.osdMaxValue > 0
                                ? Math.min(1, Math.max(0, Number(osdRoot.osdValue) / osdRoot.osdMaxValue))
                                : 0
                            width: Math.max(0, Math.round((parent.width - 4) * ratio))
                            color: { var ic = String(osdRoot.icon).toLowerCase(); if (ic.indexOf("brightness") !== -1 || ic.indexOf("sun") !== -1) return "#FFE066"; if (ic.indexOf("volume") !== -1 || ic.indexOf("audio") !== -1 || ic.indexOf("speaker") !== -1 || ic.indexOf("mute") !== -1 || ic.indexOf("mic") !== -1) return "#8DB4FF"; return Number(osdRoot.osdValue) > 100 ? "#FFE066" : "#FFE066" }
                        }
                    }

                    Text {
                        Layout.preferredWidth: 44
                        horizontalAlignment: Text.AlignRight
                        text: Math.round(Number(osdRoot.osdValue || 0)) + "%"
                        color: "#1C1B19"
                        font.family: "JetBrains Mono"
                        font.pixelSize: 12
                        font.bold: true
                        renderType: Text.NativeRendering
                    }
                }
            }
        }
    }
}
