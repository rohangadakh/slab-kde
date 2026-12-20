import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as Plasma5Support
import QtQuick.Controls as QQC2

PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    toolTipMainText: ""
    toolTipSubText: ""
    implicitWidth: 274
    implicitHeight: 412
    Layout.minimumWidth: 274
    Layout.preferredWidth: 274
    Layout.maximumWidth: 274
    Layout.minimumHeight: 412
    Layout.preferredHeight: 412
    Layout.maximumHeight: 412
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
    readonly property string plannerScript: Qt.resolvedUrl("../scripts/slab_planner.py").toString().replace("file://", "")
    function shellQuote(s) {
        return "'" + String(s).replace(/'/g, "'\\''") + "'"
    }
    property var taskItems: []
    property int openCount: 0
    property bool scratchUpdating: false
    property string scratchDraft: ""
    property bool scratchSavedVisible: false
    function plannerCmd(rest) {
        var base = "python3 " + shellQuote(plannerScript)
        var xdg = "python3 \"$HOME/.local/share/slab-light/scripts/slab_planner.py\""
        var cmd = "(test -f \"$HOME/.local/share/slab-light/scripts/slab_planner.py\" && " + xdg + ") || " + base
        return cmd + " " + rest
    }
    function saveScratchFile() {
        var code = "import os,sys,tempfile; d=os.path.join(os.environ.get('XDG_DATA_HOME', os.path.expanduser('~/.local/share')), 'slab-light'); os.makedirs(d,exist_ok=True); p=os.path.join(d,'scratch_note.txt'); fd,t=tempfile.mkstemp(dir=d); os.write(fd,sys.argv[1].encode()); os.close(fd); os.replace(t,p)"
        scratchDs.connectSource("python3 -c " + shellQuote(code) + " " + shellQuote(root.scratchDraft))
    }
    function plannerRun(rest) { plannerDs.connectSource(plannerCmd(rest)) }
    function applyPlanner(obj) {
        if (!obj) return
        var tasks = obj.tasks || []
        taskItems = tasks
        var n = 0
        for (var i = 0; i < tasks.length; i++) { if (!tasks[i].done) n++ }
        openCount = n
    }
    Component.onCompleted: plannerRun("load")
    Timer {
        interval: 60000
        running: true
        repeat: true
        onTriggered: plannerRun("load")
    }
    Timer {
        id: scratchDebounce
        interval: 600
        running: false
        repeat: false
        onTriggered: {
            Plasmoid.configuration.scratchNote = root.scratchDraft
            saveScratchFile()
            scratchSavedVisible = true
            savedHideTimer.restart()
        }
    }
    Timer {
        id: savedHideTimer
        interval: 1600
        running: false
        repeat: false
        onTriggered: scratchSavedVisible = false
    }
    Plasma5Support.DataSource {
        id: plannerDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (out.length > 0) { try { applyPlanner(JSON.parse(out)) } catch (e) {} }
            disconnectSource(sourceName)
        }
    }
    Plasma5Support.DataSource {
        id: scratchDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) { disconnectSource(sourceName) }
    }

    fullRepresentation: Item {
        implicitWidth: 274
        implicitHeight: 412
        Repeater {
            model: 6
            Rectangle {
                required property int index
                x: 36 + index * 40
                y: 2
                width: 11
                height: 18
                radius: 6
                color: Qt.rgba(0, 0, 0, 0)
                border.width: 2
                border.color: root.isDark ? "#D8D1C4" : "#1C1B19"
                z: 20
            }
        }
        Rectangle {
            x: 9
            y: 23
            width: 257
            height: 380
            radius: 20
            color: root.cShadow
            border.width: 0
        }
        Rectangle {
            x: 6
            y: 20
            width: 257
            height: 380
            radius: 20
            color: root.cCanvas
            border.width: 2
            border.color: root.cBorder
            clip: true
            Rectangle {
                x: 2
                y: 2
                width: parent.width - 4
                height: 50
                topLeftRadius: 18
                topRightRadius: 18
                bottomLeftRadius: 0
                bottomRightRadius: 0
                color: "#63E6BE"
            }
            Rectangle {
                x: 2
                y: 52
                width: parent.width - 4
                height: 2
                color: "#1C1B19"
            }
            Repeater {
                model: 6
                Rectangle {
                    required property int index
                    x: 30 + index * 40
                    y: 6
                    width: 11
                    height: 11
                    radius: 5
                    color: "#1C1B19"
                    z: 5
                }
            }
            Text {
                x: 16
                y: 30
                text: "DESK PAD"
                color: root.cInkOnAccent
                font.family: root.monoFont
                font.pixelSize: 11
                font.weight: Font.ExtraBold
                font.hintingPreference: Font.PreferDefaultHinting
                renderType: Text.NativeRendering
            }
            Rectangle {
                x: 178
                y: 26
                width: 66
                height: 20
                radius: 8
                color: "#FBF7F0"
                border.width: 1
                border.color: "#1C1B19"
                Text {
                    anchors.centerIn: parent
                    text: root.openCount + " OPEN"
                    color: root.cInkOnAccent
                    font.family: root.monoFont
                    font.pixelSize: 9
                    font.weight: Font.ExtraBold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
            }
            Flickable {
                x: 12
                y: 64
                width: 233
                height: 168
                contentHeight: taskColumn.height
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: taskColumn
                    width: 233
                    Repeater {
                        model: root.taskItems
                        Item {
                            id: taskRow
                            required property var modelData
                            width: 233
                            height: 34
                            property bool rowHover: taskRowMouse.containsMouse
                            Rectangle {
                                id: checkBox
                                x: 2
                                y: 9
                                width: 16
                                height: 16
                                radius: 4
                                color: modelData.done ? "#63E6BE" : root.cCard
                                border.width: modelData.done ? 1.5 : 1.5
                                border.color: modelData.done ? "#1C1B19" : root.cBorder
                                Image {
                                    anchors.centerIn: parent
                                    width: 11
                                    height: 11
                                    visible: modelData.done
                                    source: Qt.resolvedUrl("../icons/check.svg")
                                    smooth: true
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: root.plannerRun("toggle-task " + root.shellQuote(String(modelData.id || "")))
                                }
                            }
                            Text {
                                x: 26
                                anchors.verticalCenter: parent.verticalCenter
                                width: 172
                                elide: Text.ElideRight
                                text: String(modelData.text || "")
                                color: modelData.done ? root.cInkMuted : root.cInk
                                font.family: root.uiFont
                                font.pixelSize: 12
                                font.weight: Font.DemiBold
                                font.strikeout: Boolean(modelData.done)
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                            Rectangle {
                                x: 201
                                y: 6
                                width: 22
                                height: 22
                                radius: 6
                                color: delMouse.containsMouse ? "#FF8080" : Qt.rgba(0, 0, 0, 0)
                                border.width: 0
                                Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                                Image {
                                    anchors.centerIn: parent
                                    width: 12
                                    height: 12
                                    opacity: delMouse.containsMouse ? 1.0 : 0.55
                                    source: Qt.resolvedUrl(root.isDark ? "../icons/close-chalk.svg" : "../icons/close.svg")
                                    smooth: true
                                }
                                MouseArea {
                                    id: delMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: root.plannerRun("delete-task " + root.shellQuote(String(modelData.id || "")))
                                }
                            }
                            Row {
                                x: 2
                                y: 33
                                spacing: 4
                                Repeater {
                                    model: 26
                                    Rectangle { width: 5; height: 1; color: root.cInnerBorder; opacity: 0.7 }
                                }
                            }
                            MouseArea {
                                id: taskRowMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                acceptedButtons: Qt.NoButton
                            }
                        }
                    }
                    Text {
                        visible: root.taskItems.length === 0
                        text: "No open tasks"
                        color: root.cInkMuted
                        font.family: root.uiFont
                        font.pixelSize: 12
                        font.weight: Font.Medium
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }
                }
            }
            Rectangle {
                x: 12
                y: 238
                width: 233
                height: 84
                radius: 12
                color: root.cTrack
                border.width: 1
                border.color: root.cBorder
                Text {
                    x: 12
                    y: 8
                    text: "SCRATCH NOTE"
                    color: root.cInkMuted
                    font.family: root.monoFont
                    font.pixelSize: 9
                    font.weight: Font.ExtraBold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Text {
                    anchors.right: parent.right
                    anchors.rightMargin: 12
                    y: 8
                    visible: root.scratchSavedVisible
                    text: "SAVED"
                    color: root.cInkMuted
                    font.family: root.monoFont
                    font.pixelSize: 9
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                QQC2.TextArea {
                    id: scratchArea
                    x: 8
                    y: 24
                    width: 217
                    height: 52
                    color: root.cInk
                    font.family: root.uiFont
                    font.pixelSize: 12
                    wrapMode: TextEdit.Wrap
                    background: Rectangle { color: Qt.rgba(0, 0, 0, 0) }
                    Component.onCompleted: {
                        var savedNote = String(Plasmoid.configuration.scratchNote || "")
                        if (savedNote.length > 0) { root.scratchUpdating = true; text = savedNote; root.scratchUpdating = false }
                    }
                    onTextChanged: {
                        root.scratchDraft = text
                        if (!root.scratchUpdating) scratchDebounce.restart()
                    }
                }
            }
            Item {
                x: 12
                y: 332
                width: 233
                height: 36
                Rectangle {
                    y: 2
                    width: 197
                    height: 32
                    radius: 10
                    color: root.cTrack
                    border.width: 1
                    border.color: root.cBorder
                    QQC2.TextField {
                        id: addField
                        anchors.fill: parent
                        anchors.margins: 3
                        color: root.cInk
                        font.family: root.uiFont
                        font.pixelSize: 12
                        placeholderText: "Add task..."
                        background: Rectangle { color: Qt.rgba(0, 0, 0, 0) }
                        onAccepted: {
                            var t = text.trim()
                            if (t.length > 0) { root.plannerRun("add-task " + root.shellQuote(t)); text = "" }
                        }
                    }
                }
                Item {
                    x: 203
                    y: 2
                    width: 32
                    height: 32
                    Rectangle {
                        x: 2
                        y: 2
                        width: 30
                        height: 30
                        radius: 8
                        color: root.cShadow
                        border.width: 0
                    }
                    Rectangle {
                        id: addBtnFace
                        width: 30
                        height: 30
                        radius: 8
                        x: addBtnMouse.pressed ? 2 : (addBtnMouse.containsMouse ? -1 : 0)
                        y: addBtnMouse.pressed ? 2 : (addBtnMouse.containsMouse ? -1 : 0)
                        color: addBtnMouse.containsMouse ? "#FFE066" : "#FFE066"
                        border.width: 2
                        border.color: "#1C1B19"
                        Behavior on x { NumberAnimation { duration: addBtnMouse.pressed ? 55 : 130; easing.type: addBtnMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on y { NumberAnimation { duration: addBtnMouse.pressed ? 55 : 130; easing.type: addBtnMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Image {
                            anchors.centerIn: parent
                            width: 16
                            height: 16
                            source: Qt.resolvedUrl("../icons/plus.svg")
                            smooth: true
                        }
                        MouseArea {
                            id: addBtnMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                var t = addField.text.trim()
                                if (t.length > 0) { root.plannerRun("add-task " + root.shellQuote(t)); addField.text = "" }
                            }
                        }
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
