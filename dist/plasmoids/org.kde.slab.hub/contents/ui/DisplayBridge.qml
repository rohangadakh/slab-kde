import QtQuick
import org.kde.plasma.private.brightnesscontrolplugin as BrightnessPlugin

Item {
    id: dbridge
    visible: false
    property bool brightnessAvailable: brightCtrl.isBrightnessAvailable
    property var primaryDisplay: dispInst.count > 0 ? dispInst.objectAt(0) : null
    property int brightnessLevel: (primaryDisplay && primaryDisplay.maxBrightness > 0) ? Math.round((primaryDisplay.brightness / primaryDisplay.maxBrightness) * 100) : 80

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

    function setBrightnessPercent(pct) {
        var clamped = Math.max(5, Math.min(100, Math.round(pct)))
        if (primaryDisplay && primaryDisplay.maxBrightness > 0) {
            brightCtrl.setBrightness(primaryDisplay.displayName, Math.round((clamped / 100.0) * primaryDisplay.maxBrightness))
        }
    }
}
