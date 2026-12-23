import QtQuick
import org.kde.plasma.private.volume as PlasmaVolume

Item {
    id: vbridge
    visible: false
    property var sink: PlasmaVolume.PreferredDevice.sink
    property var source: PlasmaVolume.PreferredDevice.source
    property bool available: sink !== null && sink !== undefined
    property int volumePercent: available ? Math.min(100, Math.max(0, Math.round((sink.volume / 65536.0) * 100))) : 60
    property bool muted: available ? Boolean(sink.muted) : false
    property bool micUnmuted: source !== null && source !== undefined ? !Boolean(source.muted) : false
    property string sinkLabel: {
        if (!available) return "Speaker"
        var raw = sink.description || sink.name || "Speaker"
        var low = String(raw).toLowerCase()
        if (low.indexOf("headphone") !== -1 || low.indexOf("headset") !== -1 || low.indexOf("buds") !== -1) return "Headphones"
        if (low.indexOf("hdmi") !== -1 || low.indexOf("displayport") !== -1) return "HDMI"
        if (low.indexOf("bluetooth") !== -1) return "Bluetooth"
        return "Speaker"
    }
    property bool initialized: false

    signal hudPulse()

    PlasmaVolume.GlobalConfig {
        id: paConfig
        Component.onCompleted: {
            if (paConfig.volumeOsd || paConfig.muteOsd) {
                paConfig.volumeOsd = false
                paConfig.muteOsd = false
                if (typeof paConfig.saveChanges === "function") {
                    paConfig.saveChanges()
                } else if (typeof paConfig.save === "function") {
                    paConfig.save()
                }
            }
        }
    }

    property bool micActive: false

    PlasmaVolume.SourceOutputModel {
        id: soModel
    }

    PlasmaVolume.PulseObjectFilterModel {
        id: filteredMicModel
        filters: [
            { role: "VirtualStream", value: false },
            { role: "Corked", value: false }
        ]
        sourceModel: soModel
    }

    function syncMicActive() {
        var next = filteredMicModel.rowCount() > 0
        if (micActive !== next) {
            micActive = next
        }
    }

    Connections {
        target: filteredMicModel
        function onRowsInserted() { vbridge.syncMicActive() }
        function onRowsRemoved() { vbridge.syncMicActive() }
        function onModelReset() { vbridge.syncMicActive() }
        function onLayoutChanged() { vbridge.syncMicActive() }
    }

    Timer {
        interval: 600
        running: true
        repeat: false
        onTriggered: {
            vbridge.initialized = true
            vbridge.syncMicActive()
        }
    }

    onVolumePercentChanged: {
        if (available && initialized) {
            hudPulse()
        }
    }
    onMutedChanged: {
        if (available && initialized) {
            hudPulse()
        }
    }

    function setVolumePercent(pct) {
        if (!available) {
            return
        }
        var clamped = Math.max(0, Math.min(100, pct))
        if (sink.volumeWritable === undefined || sink.volumeWritable) {
            sink.volume = Math.round((clamped / 100.0) * 65536.0)
            if (clamped > 0 && sink.muted) {
                sink.muted = false
            }
        }
    }

    function toggleMute() {
        if (PlasmaVolume.GlobalService && PlasmaVolume.GlobalService.globalMuteSinks) {
            PlasmaVolume.GlobalService.globalMuteSinks()
        } else if (available) {
            sink.muted = !sink.muted
        }
    }

    function stepUp() {
        if (PlasmaVolume.GlobalService && PlasmaVolume.GlobalService.volumeUp) {
            PlasmaVolume.GlobalService.volumeUp()
        } else {
            setVolumePercent(volumePercent + 5)
        }
    }

    function stepDown() {
        if (PlasmaVolume.GlobalService && PlasmaVolume.GlobalService.volumeDown) {
            PlasmaVolume.GlobalService.volumeDown()
        } else {
            setVolumePercent(volumePercent - 5)
        }
    }
}
