import QtQuick
import org.kde.notificationmanager as NotifManager

Item {
    id: dndbridge
    visible: false
    property bool untilInhibited: false
    property bool dndActive: Boolean(NotifManager.Server.inhibited || untilInhibited)

    NotifManager.Settings {
        id: notifSettings
        live: true
    }

    function reevaluateUntil() {
        var until = notifSettings.notificationsInhibitedUntil
        untilInhibited = Boolean(until && until.getTime && until.getTime() > Date.now())
    }

    Component.onCompleted: reevaluateUntil()

    Connections {
        target: notifSettings
        function onNotificationsInhibitedUntilChanged() { dndbridge.reevaluateUntil() }
    }

    Timer {
        interval: 60000
        running: dndbridge.untilInhibited
        repeat: true
        onTriggered: dndbridge.reevaluateUntil()
    }

    function toggleDnd() {
        if (dndActive) {
            notifSettings.notificationsInhibitedUntil = new Date(0)
        } else {
            notifSettings.notificationsInhibitedUntil = new Date(Date.now() + 3153600000000)
        }
        notifSettings.save()
        reevaluateUntil()
    }
}
