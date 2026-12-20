import QtQuick
import org.kde.plasma.private.brightnesscontrolplugin as BrightnessPlugin
import org.kde.plasma.plasma5support as Plasma5Support

Item {
    id: dbridge
    visible: false
    property bool nightLightActive: false
    property bool pollExpanded: false
    property bool brightnessAvailable: brightCtrl.isBrightnessAvailable
    property var primaryDisplay: dispInst.count > 0 ? dispInst.objectAt(0) : null
    property int brightnessLevel: (primaryDisplay && primaryDisplay.maxBrightness > 0) ? Math.round((primaryDisplay.brightness / primaryDisplay.maxBrightness) * 100) : 80
    readonly property string nightScript: (function() {
        var s = String(Qt.resolvedUrl("../scripts/slab_net_bt.py").toString())
        if (s.indexOf("file://") === 0) s = s.substring(7)
        try { return decodeURIComponent(s) } catch (e) { return s }
    })()

    BrightnessPlugin.ScreenBrightnessControl {
        id: brightCtrl
    }

    Instantiator {
        id: dispInst
        model: brightCtrl.displays
        delegate: QtObject {
            required property string displayName
            required property int brightness
            required property int maxBrightness
        }
    }

    function shellQuote(s) {
        return "'" + String(s || "").replace(/'/g, "'\\''") + "'"
    }

    function refreshNight() {
        nightDs.connectSource("night-status|python3 " + shellQuote(nightScript) + " night-status")
    }

    function toggleNightLight() {
        nightDs.connectSource("night-toggle|python3 " + shellQuote(nightScript) + " night-toggle")
    }

    Component.onCompleted: refreshNight()

    onPollExpandedChanged: {
        if (pollExpanded) refreshNight()
    }

    Timer {
        interval: 4000
        running: dbridge.pollExpanded
        repeat: true
        onTriggered: dbridge.refreshNight()
    }

    Timer {
        id: nightRecheck
        interval: 1600
        running: false
        repeat: false
        onTriggered: dbridge.refreshNight()
    }

    Plasma5Support.DataSource {
        id: nightDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (out.length > 0) {
                try {
                    var res = JSON.parse(out)
                    if (res.night_light !== undefined) dbridge.nightLightActive = Boolean(res.night_light)
                } catch (e) {
                }
            }
            if (sourceName.indexOf("night-toggle") === 0) nightRecheck.restart()
            disconnectSource(sourceName)
        }
    }

    function setBrightnessPercent(pct) {
        var clamped = Math.max(5, Math.min(100, Math.round(pct)))
        if (primaryDisplay && primaryDisplay.maxBrightness > 0) {
            brightCtrl.setBrightness(primaryDisplay.displayName, Math.round((clamped / 100.0) * primaryDisplay.maxBrightness))
        }
    }
}
