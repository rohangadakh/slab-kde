import QtQuick
import org.kde.plasma.private.volume as PlasmaVolume

Item {
    id: vbridge
    visible: false
    property var sink: PlasmaVolume.PreferredDevice.sink
    property bool available: sink !== null && sink !== undefined
    property int volumePercent: available ? Math.min(100, Math.max(0, Math.round((sink.volume / 65536.0) * 100))) : 55
    property bool muted: available ? Boolean(sink.muted) : false
    property bool isHeadphones: {
        if (!available) return false
        var raw = String(sink.description || sink.name || "").toLowerCase()
        return raw.indexOf("headphone") !== -1 || raw.indexOf("headset") !== -1 || raw.indexOf("buds") !== -1
    }
    property string sinkLabel: {
        if (!available) return "Built-in Audio"
        var desc = String(sink.description || "").trim()
        if (desc.length > 0) return desc
        var low = String(sink.name || "Speaker").toLowerCase()
        if (low.indexOf("headphone") !== -1 || low.indexOf("headset") !== -1 || low.indexOf("buds") !== -1) return "Headphones"
        if (low.indexOf("hdmi") !== -1 || low.indexOf("displayport") !== -1) return "HDMI Audio"
        if (low.indexOf("bluetooth") !== -1) return "Bluetooth Audio"
        return "Built-in Audio"
    }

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

    function setVolumePercent(pct) {
        if (!available) return
        var clamped = Math.max(0, Math.min(100, pct))
        if (sink.volumeWritable === undefined || sink.volumeWritable) {
            sink.volume = Math.round((clamped / 100.0) * 65536.0)
            if (clamped > 0 && sink.muted) sink.muted = false
        }
    }

    function toggleMute() {
        if (PlasmaVolume.GlobalService && PlasmaVolume.GlobalService.globalMuteSinks) {
            PlasmaVolume.GlobalService.globalMuteSinks()
        } else if (available) {
            sink.muted = !sink.muted
        }
    }
}
