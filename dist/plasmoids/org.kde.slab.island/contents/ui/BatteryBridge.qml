import QtQuick
import org.kde.plasma.private.battery as BatteryPlugin

Item {
    id: bbridge
    visible: false
    property bool hasBattery: batModel.hasBatteries && batModel.percent > 0
    property bool pluggedIn: batModel.pluggedIn
    property int percent: hasBattery ? Math.round(batModel.percent) : 100

    BatteryPlugin.BatteryControlModel {
        id: batModel
    }
}
