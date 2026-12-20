import QtQuick
import org.kde.bluezqt as BluezQt

Item {
    id: btbridge
    visible: false
    property bool available: BluezQt.Manager.usableAdapter !== null && BluezQt.Manager.usableAdapter !== undefined
    property bool btEnabled: !BluezQt.Manager.bluetoothBlocked
    property int connectedCount: BluezQt.Manager.connectedDevices ? BluezQt.Manager.connectedDevices.length : 0

    function toggleBluetooth() {
        BluezQt.Manager.bluetoothBlocked = !BluezQt.Manager.bluetoothBlocked
    }
}
