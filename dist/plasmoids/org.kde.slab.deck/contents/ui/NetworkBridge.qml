import QtQuick
import org.kde.plasma.networkmanagement as PlasmaNM

Item {
    id: nbridge
    visible: false
    property bool wifiEnabled: Boolean(enabledConns.wirelessEnabled)
    property bool connected: Boolean(enabledConns.networkingEnabled)
    property string activeConnections: ""

    PlasmaNM.EnabledConnections {
        id: enabledConns
    }

    PlasmaNM.NetworkStatus {
        id: nmStatus
        onActiveConnectionsChanged: {
            nbridge.activeConnections = String(nmStatus.activeConnections || "")
        }
    }

    PlasmaNM.Handler {
        id: nmHandler
    }

    function toggleWifi() {
        nmHandler.enableWireless(!wifiEnabled)
    }
}
