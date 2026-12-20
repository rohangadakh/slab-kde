import QtQuick
import org.kde.plasma.private.battery as BatteryPlugin

Item {
    id: batbridge
    visible: false
    property bool hasBattery: batModel.hasBatteries && (batModel.percent > 0 || batModel.state === BatteryPlugin.BatteryControlModel.Charging)
    property bool pluggedIn: batModel.pluggedIn
    property bool charging: batModel.state === BatteryPlugin.BatteryControlModel.Charging
    property int percent: hasBattery ? Math.max(0, Math.min(100, Math.round(batModel.percent))) : 0

    BatteryPlugin.BatteryControlModel {
        id: batModel
    }
}
