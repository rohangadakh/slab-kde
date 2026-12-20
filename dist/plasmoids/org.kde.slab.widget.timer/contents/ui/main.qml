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
    implicitWidth: 262
    implicitHeight: 238
    Layout.minimumWidth: 262
    Layout.preferredWidth: 262
    Layout.maximumWidth: 262
    Layout.minimumHeight: 238
    Layout.preferredHeight: 238
    Layout.maximumHeight: 238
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
    property string benchMode: "SW"
    property bool swRunning: false
    property bool timerRunning: false
    property real swBaseMs: 0
    property real swStartMs: 0
    property real timerBaseMs: 1500000
    property real timerStartMs: 0
    property real nowMs: Date.now()
    property var lapItems: []
    property int statePresetMin: 25
    property real pendingUntil: 0
    property real lastClaimMs: 0
    readonly property bool isSw: benchMode === "SW"
    readonly property real swElapsedMs: swRunning ? (swBaseMs + Math.max(0, nowMs - swStartMs)) : swBaseMs
    readonly property real timerRemainingMs: timerRunning ? Math.max(0, timerBaseMs - (nowMs - timerStartMs)) : timerBaseMs
    readonly property string timerStateScript: Qt.resolvedUrl("../scripts/slab_timer_state.py").toString().replace("file://", "")
    function stateCmd(rest) {
        var base = "python3 " + shellQuote2(timerStateScript) + " " + rest
        var xdg = "python3 \"$HOME/.local/share/slab-light/scripts/slab_timer_state.py\" " + rest
        return "(test -f \"$HOME/.local/share/slab-light/scripts/slab_timer_state.py\" && " + xdg + ") || " + base
    }
    function pushCmd(rest) {
        pendingUntil = Date.now() + 1200
        timerStateDs.connectSource(stateCmd(rest))
    }
    function pollState() { timerStateDs.connectSource(stateCmd("get")) }
    function claimTimerEnd(endMs) {
        if (endMs <= 0 || endMs === lastClaimMs) return
        lastClaimMs = endMs
        claimDs.connectSource(stateCmd("mark-notified " + endMs))
    }
    function applyState(obj) {
        if (!obj || obj.ok === false) return
        if (Date.now() < pendingUntil) { if (Number(obj.due_end_ms || 0) > 0) claimTimerEnd(Number(obj.due_end_ms)); return }
        var mode = String(obj.mode || "stopwatch")
        benchMode = mode === "timer" ? "TMR" : "SW"
        statePresetMin = Number(obj.timer_preset_min || 25)
        var running = Boolean(obj.running)
        if (mode === "stopwatch") {
            swBaseMs = Number(obj.sw_elapsed_ms || 0)
            swRunning = running
            swStartMs = running ? Date.now() : 0
            timerRunning = false
            timerBaseMs = Number(obj.timer_live_remaining_sec || 0) * 1000
            var laps = []
            var raw = obj.sw_laps || []
            for (var i = 0; i < raw.length; i++) laps.push({ timeMs: Number(raw[i].total || 0), deltaMs: Number(raw[i].split || 0) })
            lapItems = laps
        } else {
            swRunning = false
            timerBaseMs = Number(obj.timer_live_remaining_sec || 0) * 1000
            timerRunning = running
            timerStartMs = running ? Date.now() : 0
        }
        if (Number(obj.due_end_ms || 0) > 0) claimTimerEnd(Number(obj.due_end_ms))
        nowMs = Date.now()
    }
    function pad2(v) { return v < 10 ? "0" + v : "" + v }
    function fmtMain(ms) {
        var totalSec = Math.floor(ms / 1000)
        var h = Math.floor(totalSec / 3600)
        var m = Math.floor((totalSec % 3600) / 60)
        var s = totalSec % 60
        if (h >= 1) return h + ":" + pad2(m) + ":" + pad2(s)
        return pad2(m) + ":" + pad2(s)
    }
    function fmtTenths(ms) { return "." + Math.floor((ms % 1000) / 100) }
    function fmtLap(ms) { return fmtMain(ms) + fmtTenths(ms) }
    function segFilled() {
        if (isSw) { if (swElapsedMs <= 0) return 0; return Math.min(12, Math.floor((swElapsedMs % 60000) / 5000) + 1) }
        if (timerBaseMs <= 0) return 0
        return Math.round((timerRemainingMs / timerBaseMs) * 12)
    }
    function toggleRun() {
        if (isSw) {
            if (swRunning) { pushCmd("pause-sw"); swBaseMs = swElapsedMs; swRunning = false } else { pushCmd("start-sw"); swStartMs = Date.now(); swRunning = true }
        } else {
            if (timerRunning) { pushCmd("pause-tmr"); timerBaseMs = timerRemainingMs; timerRunning = false } else { if (timerBaseMs <= 0) timerBaseMs = Number(statePresetMin || 25) * 60000; pushCmd("start-tmr"); timerStartMs = Date.now(); timerRunning = true }
        }
        nowMs = Date.now()
    }
    function resetBench() {
        if (isSw) { pushCmd("reset-sw"); swRunning = false; swBaseMs = 0; lapItems = [] } else { pushCmd("reset-tmr"); timerRunning = false; timerBaseMs = Number(statePresetMin || 25) * 60000 }
        nowMs = Date.now()
    }
    function addLap() {
        if (!swRunning) return
        var elapsed = swElapsedMs
        var prev = lapItems.length > 0 ? Number(lapItems[lapItems.length - 1].timeMs) : 0
        var copy = lapItems.slice()
        copy.push({ timeMs: elapsed, deltaMs: elapsed - prev })
        lapItems = copy
        pushCmd("lap-sw")
    }
    function setPreset(mins) {
        statePresetMin = mins
        pushCmd("set-preset " + mins)
        timerRunning = false
        timerBaseMs = mins * 60000
        nowMs = Date.now()
    }
    Component.onCompleted: pollState()
    Timer {
        interval: (swRunning || timerRunning) ? 2000 : 15000
        running: true
        repeat: true
        onTriggered: pollState()
    }
    Timer {
        id: benchTick
        interval: swRunning ? 100 : 500
        running: swRunning || timerRunning
        repeat: true
        onTriggered: {
            nowMs = Date.now()
            if (!isSw && timerRunning && timerRemainingMs <= 0) pollState()
        }
    }
    function shellQuote2(s) {
        return "'" + String(s).replace(/'/g, "'\\''") + "'"
    }
    Plasma5Support.DataSource {
        id: timerStateDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            disconnectSource(sourceName)
            if (out.length === 0) return
            try { applyState(JSON.parse(out)) } catch (e) {}
        }
    }
    Plasma5Support.DataSource {
        id: claimDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            disconnectSource(sourceName)
            if (out.length === 0) return
            try {
                var obj = JSON.parse(out)
                if (obj && obj.claimed) cmdRunner.connectSource("notify-send " + shellQuote2("Slab Focus Timer") + " " + shellQuote2("Focus session complete"))
            } catch (e) {}
        }
    }
    Plasma5Support.DataSource {
        id: cmdRunner
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) { disconnectSource(sourceName) }
    }

    fullRepresentation: Item {
        implicitWidth: 262
        implicitHeight: 238
        Rectangle {
            x: 9
            y: 9
            width: 250
            height: 226
            radius: 20
            color: root.cShadow
            border.width: 0
        }
        Rectangle {
            x: 6
            y: 6
            width: 250
            height: 226
            radius: 20
            color: root.cCanvas
            border.width: 2
            border.color: root.cBorder
            clip: true
            Rectangle {
                x: 2
                y: 2
                width: parent.width - 4
                height: 40
                topLeftRadius: 18
                topRightRadius: 18
                bottomLeftRadius: 0
                bottomRightRadius: 0
                color: "#FFC078"
            }
            Rectangle {
                x: 2
                y: 42
                width: parent.width - 4
                height: 2
                color: "#1C1B19"
            }
            Image {
                x: 14
                y: 13
                width: 16
                height: 16
                source: Qt.resolvedUrl("../icons/timer.svg")
                smooth: true
            }
            Text {
                x: 36
                y: 14
                text: root.isSw ? "STOPWATCH" : "FOCUS TIMER"
                color: root.cInkOnAccent
                font.family: root.monoFont
                font.pixelSize: 10
                font.weight: Font.ExtraBold
                font.hintingPreference: Font.PreferDefaultHinting
                renderType: Text.NativeRendering
            }
            Row {
                anchors.right: parent.right
                anchors.rightMargin: 12
                y: 10
                Rectangle {
                    width: 62
                    height: 22
                    radius: 7
                    color: Qt.rgba(0, 0, 0, 0)
                    border.width: 1
                    border.color: "#1C1B19"
                    Row {
                        anchors.fill: parent
                        anchors.margins: 2
                        Rectangle {
                            width: 29
                            height: 18
                            radius: 5
                            color: root.isSw ? "#1C1B19" : Qt.rgba(0, 0, 0, 0)
                            Text {
                                anchors.centerIn: parent
                                text: "SW"
                                color: root.isSw ? "#FFE066" : root.cInkOnAccent
                                font.family: root.monoFont
                                font.pixelSize: 9
                                font.weight: Font.ExtraBold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { root.benchMode = "SW"; root.pushCmd("set-mode stopwatch"); root.nowMs = Date.now() } }
                        }
                        Rectangle {
                            width: 29
                            height: 18
                            radius: 5
                            color: root.isSw ? Qt.rgba(0, 0, 0, 0) : "#1C1B19"
                            Text {
                                anchors.centerIn: parent
                                text: "TMR"
                                color: root.isSw ? root.cInkOnAccent : "#FFE066"
                                font.family: root.monoFont
                                font.pixelSize: 9
                                font.weight: Font.ExtraBold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { root.benchMode = "TMR"; root.pushCmd("set-mode timer"); root.nowMs = Date.now() } }
                        }
                    }
                }
            }
            Rectangle {
                x: 14
                y: 54
                width: 222
                height: 86
                radius: 12
                color: root.cCard
                border.width: 2
                border.color: lcdMouse.containsMouse ? "#FFC078" : root.cBorder
                Rectangle {
                    width: parent.width
                    height: 10
                    color: Qt.rgba(1, 1, 1, 0.06)
                }
                Rectangle {
                    x: 12
                    y: 10
                    width: 8
                    height: 8
                    radius: 4
                    color: (root.swRunning || root.timerRunning) ? "#63E6BE" : root.cInkMuted
                    border.width: 1
                    border.color: "#1C1B19"
                    opacity: (root.swRunning || root.timerRunning) ? 1.0 : 0.7
                    Behavior on opacity { NumberAnimation { duration: 480; easing.type: Easing.OutCubic } }
                }
                Text {
                    x: 26
                    y: 8
                    text: root.isSw ? (root.swRunning ? "RUNNING" : (root.swElapsedMs > 0 ? "PAUSED" : "READY")) : (root.timerRunning ? "FOCUS" : (root.timerRemainingMs <= 0 ? "DONE" : "READY"))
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
                    text: root.isSw ? "60S SWEEP" : (root.timerRunning ? ("" + Math.round(root.timerRemainingMs / 60000) + "M SESSION") : "TAP DISPLAY")
                    color: root.cInkMuted
                    font.family: root.monoFont
                    font.pixelSize: 9
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Row {
                    x: 12
                    y: 24
                    spacing: 2
                    Text {
                        text: root.isSw ? root.fmtMain(root.swElapsedMs) : root.fmtMain(root.timerRemainingMs)
                        color: root.cInk
                        font.family: root.monoFont
                        font.pixelSize: 36
                        font.weight: Font.ExtraBold
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }
                    Text {
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: 5
                        visible: root.isSw
                        text: root.fmtTenths(root.swElapsedMs)
                        color: root.isDark ? "#FFC078" : "#C94C18"
                        font.family: root.monoFont
                        font.pixelSize: 19
                        font.weight: Font.ExtraBold
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }
                }
                RowLayout {
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.leftMargin: 10
                    anchors.rightMargin: 10
                    y: 68
                    spacing: 3
                    Repeater {
                        model: 12
                        Rectangle {
                            required property int index
                            Layout.fillWidth: true
                            Layout.preferredHeight: 7
                            radius: 2
                            color: index < root.segFilled() ? (root.isSw ? (root.swRunning ? "#63E6BE" : "#FFC078") : (root.timerRunning ? "#FFE066" : "#8DB4FF")) : root.cTrack
                            border.width: 1
                            border.color: root.cInnerBorder
                        }
                    }
                }
                MouseArea {
                    id: lcdMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.toggleRun()
                }
            }
            Item {
                x: 14
                y: 148
                width: 222
                height: 28
                Rectangle {
                    anchors.fill: parent
                    visible: root.isSw
                    radius: 8
                    color: root.cTrack
                    border.width: 1
                    border.color: root.cBorder
                    Row {
                        anchors.fill: parent
                        anchors.margins: 4
                        spacing: 8
                        Rectangle {
                            width: 34
                            height: 18
                            radius: 6
                            color: root.lapItems.length > 0 ? "#FFE066" : root.cCard
                            border.width: 1
                            border.color: "#1C1B19"
                            Text {
                                anchors.centerIn: parent
                                text: root.lapItems.length > 0 ? ("L" + root.lapItems.length) : "L0"
                                color: root.lapItems.length > 0 ? root.cInkOnAccent : root.cInkMuted
                                font.family: root.monoFont
                                font.pixelSize: 9
                                font.weight: Font.ExtraBold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                        }
                        Text {
                            anchors.verticalCenter: parent.verticalCenter
                            text: root.lapItems.length > 0 ? root.fmtLap(Number(root.lapItems[root.lapItems.length - 1].timeMs)) : (root.swRunning ? "PRESS LAP" : "NO LAPS YET")
                            color: root.cInk
                            font.family: root.monoFont
                            font.pixelSize: 11
                            font.weight: Font.Bold
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                        }
                    }
                    Text {
                        anchors.right: parent.right
                        anchors.rightMargin: 10
                        anchors.verticalCenter: parent.verticalCenter
                        text: root.lapItems.length > 0 ? ("+" + (Number(root.lapItems[root.lapItems.length - 1].deltaMs) / 1000).toFixed(1) + "s") : "--"
                        color: root.cInkMuted
                        font.family: root.monoFont
                        font.pixelSize: 10
                        font.weight: Font.Bold
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }
                }
                Row {
                    anchors.fill: parent
                    visible: !root.isSw
                    spacing: 8
                    Repeater {
                        model: [5, 15, 25]
                        Rectangle {
                            required property int modelData
                            width: 68
                            height: 28
                            radius: 8
                            color: root.statePresetMin === modelData ? "#8DB4FF" : root.cCard
                            border.width: 1
                            border.color: root.statePresetMin === modelData ? "#1C1B19" : root.cBorder
                            Text {
                                anchors.centerIn: parent
                                text: modelData + "m"
                                color: root.statePresetMin === modelData ? root.cInkOnAccent : root.cInk
                                font.family: root.monoFont
                                font.pixelSize: 11
                                font.weight: Font.ExtraBold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.setPreset(modelData) }
                        }
                    }
                }
            }
            Item {
                x: 14
                y: 184
                width: 222
                height: 36
                Rectangle {
                    x: 2
                    y: 2
                    width: 142
                    height: 34
                    radius: 9
                    color: root.cShadow
                    border.width: 0
                }
                Rectangle {
                    id: mainBtn
                    width: 142
                    height: 34
                    radius: 9
                    x: mainMouse.pressed ? 2 : (mainMouse.containsMouse ? -1 : 0)
                    y: mainMouse.pressed ? 2 : (mainMouse.containsMouse ? -1 : 0)
                    color: (root.swRunning || root.timerRunning) ? (mainMouse.containsMouse ? "#FFEB99" : "#FFE066") : (mainMouse.containsMouse ? "#9EF0D6" : "#63E6BE")
                    border.width: 2
                    border.color: "#1C1B19"
                    Behavior on x { NumberAnimation { duration: mainMouse.pressed ? 55 : 130; easing.type: mainMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                    Behavior on y { NumberAnimation { duration: mainMouse.pressed ? 55 : 130; easing.type: mainMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                    Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                    Text {
                        anchors.centerIn: parent
                        text: (root.swRunning || root.timerRunning) ? "PAUSE" : "START"
                        color: root.cInkOnAccent
                        font.family: root.monoFont
                        font.pixelSize: 12
                        font.weight: Font.ExtraBold
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }
                    MouseArea {
                        id: mainMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.toggleRun()
                    }
                }
                Item {
                    x: 154
                    width: 68
                    height: 36
                    Rectangle {
                        x: 2
                        y: 2
                        width: 64
                        height: 34
                        radius: 9
                        color: root.cShadow
                        border.width: 0
                    }
                    Rectangle {
                        id: subBtn
                        width: 64
                        height: 34
                        radius: 9
                        x: subMouse.pressed ? 2 : (subMouse.containsMouse ? -1 : 0)
                        y: subMouse.pressed ? 2 : (subMouse.containsMouse ? -1 : 0)
                        color: root.isSw && root.swRunning ? (subMouse.containsMouse ? "#B8D4FF" : "#8DB4FF") : (subMouse.containsMouse ? root.cHoverNeutral : root.cCard)
                        border.width: 2
                        border.color: root.isSw && root.swRunning ? "#1C1B19" : root.cBorder
                        Behavior on x { NumberAnimation { duration: subMouse.pressed ? 55 : 130; easing.type: subMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on y { NumberAnimation { duration: subMouse.pressed ? 55 : 130; easing.type: subMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                        Text {
                            anchors.centerIn: parent
                            text: root.isSw && root.swRunning ? "LAP" : "RST"
                            color: root.isSw && root.swRunning ? root.cInkOnAccent : root.cInk
                            font.family: root.monoFont
                            font.pixelSize: 12
                            font.weight: Font.ExtraBold
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                        }
                        MouseArea {
                            id: subMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: { if (root.isSw && root.swRunning) root.addLap(); else root.resetBench() }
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
