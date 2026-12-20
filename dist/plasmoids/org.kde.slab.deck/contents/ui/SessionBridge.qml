import QtQuick
import org.kde.plasma.private.sessions as Sessions

Item {
    id: sbridge
    visible: false

    Sessions.SessionManagement {
        id: sm
    }

    function lockScreen() {
        sm.lock()
    }
    function suspendSystem() {
        sm.suspend()
    }
    function rebootSystem() {
        sm.requestReboot()
    }
    function shutdownSystem() {
        sm.requestShutdown()
    }
}
