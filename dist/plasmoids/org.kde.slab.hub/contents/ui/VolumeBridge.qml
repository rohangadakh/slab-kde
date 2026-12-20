import QtQuick
import org.kde.plasma.private.volume as PlasmaVolume

Item {
    id: vbridge
    visible: false
    property var sink: PlasmaVolume.PreferredDevice.sink
    property bool available: sink !== null && sink !== undefined
    property int volumePercent: available ? Math.min(100, Math.max(0, Math.round((sink.volume / 65536.0) * 100))) : 55
    property bool muted: available ? Boolean(sink.muted) : false

    function setVolumePercent(pct) {
        if (!available) return
        var clamped = Math.max(0, Math.min(100, Math.round(pct)))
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
