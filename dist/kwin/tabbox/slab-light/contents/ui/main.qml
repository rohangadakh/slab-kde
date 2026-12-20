import QtQuick
import QtQuick.Layouts
import org.kde.plasma.core as PlasmaCore
import org.kde.kwin as KWin
import org.kde.kirigami as Kirigami

KWin.TabBoxSwitcher {
    id: tabBox

    Instantiator {
        active: tabBox.visible
        delegate: PlasmaCore.Dialog {
            location: PlasmaCore.Types.Floating
            backgroundHints: PlasmaCore.Dialog.NoBackground
            visible: true
            flags: Qt.ToolTip | Qt.X11BypassWindowManagerHint
            x: tabBox.screenGeometry.x + Math.round((tabBox.screenGeometry.width - dialogMainItem.width) * 0.5)
            y: tabBox.screenGeometry.y + Math.round((tabBox.screenGeometry.height - dialogMainItem.height) * 0.5)

            mainItem: FocusScope {
                id: dialogMainItem
                focus: true

                readonly property int cardW: 224
                readonly property int cardH: 186
                readonly property int cols: Math.max(1, Math.min(grid.count, 4))
                readonly property int rows: Math.max(1, Math.ceil(grid.count / cols))
                readonly property int innerW: cols * cardW + 24
                readonly property int innerH: rows * cardH + 56

                width: innerW + 10
                height: innerH + 10

                Kirigami.ShadowedRectangle {
                    x: 5
                    y: 5
                    width: dialogMainItem.innerW
                    height: dialogMainItem.innerH
                    radius: 14
                    color: "#1C1B19"
                    shadow.size: 0
                }

                Kirigami.ShadowedRectangle {
                    x: 0
                    y: 0
                    width: dialogMainItem.innerW
                    height: dialogMainItem.innerH
                    radius: 14
                    color: "#FBF7F0"
                    border.color: "#1C1B19"
                    border.width: 2
                    shadow.size: 0

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 8

                        RowLayout {
                            Layout.fillWidth: true
                            Text {
                                text: "SWITCH WINDOW"
                                color: "#1C1B19"
                                font.family: "JetBrains Mono"
                                font.pixelSize: 10
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                            Item { Layout.fillWidth: true }
                            Text {
                                text: (grid.currentIndex + 1) + " / " + grid.count
                                color: "#4E4942"
                                font.family: "JetBrains Mono"
                                font.pixelSize: 10
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                        }

                        GridView {
                            id: grid
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            model: tabBox.model
                            currentIndex: tabBox.currentIndex
                            cellWidth: dialogMainItem.cardW
                            cellHeight: dialogMainItem.cardH
                            interactive: false
                            keyNavigationWraps: true
                            highlightMoveDuration: 0

                            Connections {
                                target: tabBox
                                function onCurrentIndexChanged() {
                                    grid.currentIndex = tabBox.currentIndex
                                }
                            }

                            delegate: MouseArea {
                                id: cardSlot
                                readonly property bool selected: GridView.isCurrentItem
                                width: grid.cellWidth
                                height: grid.cellHeight
                                hoverEnabled: true
                                onClicked: tabBox.model.activate(index)

                                Kirigami.ShadowedRectangle {
                                    visible: cardSlot.selected
                                    x: 7
                                    y: 7
                                    width: cardSlot.width - 10
                                    height: cardSlot.height - 10
                                    radius: 10
                                    color: "#1C1B19"
                                    shadow.size: 0
                                }

                                Kirigami.ShadowedRectangle {
                                    x: 4
                                    y: 4
                                    width: cardSlot.width - 10
                                    height: cardSlot.height - 10
                                    radius: 10
                                    color: cardSlot.selected ? "#FFE066" : "#FFFFFF"
                                    border.color: cardSlot.selected ? "#1C1B19" : (cardSlot.containsMouse ? "#1C1B19" : "#4E4942")
                                    border.width: cardSlot.selected ? 2 : 1.5
                                    shadow.size: 0

                                    ColumnLayout {
                                        anchors.fill: parent
                                        anchors.margins: 8
                                        spacing: 6

                                        Item {
                                            Layout.fillWidth: true
                                            Layout.fillHeight: true

                                            Kirigami.ShadowedRectangle {
                                                anchors.fill: parent
                                                radius: 8
                                                color: "#F2ECE1"
                                                shadow.size: 0
                                            }

                                            KWin.WindowThumbnail {
                                                anchors.fill: parent
                                                anchors.margins: 2
                                                wId: windowId
                                            }

                                            Kirigami.Icon {
                                                anchors.right: parent.right
                                                anchors.bottom: parent.bottom
                                                anchors.margins: 6
                                                width: 64
                                                height: 64
                                                source: model.icon
                                            }

                                            Kirigami.ShadowedRectangle {
                                                anchors.fill: parent
                                                radius: 8
                                                color: "transparent"
                                                border.color: "#1C1B19"
                                                border.width: 2
                                                shadow.size: 0
                                            }
                                        }

                                        Text {
                                            Layout.fillWidth: true
                                            text: model.caption || "Window"
                                            color: "#1C1B19"
                                            font.family: "Plus Jakarta Sans"
                                            font.pixelSize: 12
                                            font.weight: cardSlot.selected ? Font.Bold : Font.DemiBold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            elide: Text.ElideRight
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
