import QtQuick
import org.kde.notificationmanager as NotifManager

Item {
    id: nbridge
    visible: false
    property bool ready: false
    property int latestId: 0
    property string latestSummary: ""
    property string latestBody: ""
    property string latestIconName: ""
    signal alertArrived(int nid, string summary, string body, string iconName)

    Timer {
        interval: 600
        running: true
        repeat: false
        onTriggered: nbridge.ready = true
    }

    NotifManager.Notifications {
        id: notifModel
        showExpired: false
        showDismissed: false
        urgencies: NotifManager.Notifications.LowUrgency | NotifManager.Notifications.NormalUrgency | NotifManager.Notifications.CriticalUrgency
        limit: 5

        onRowsInserted: function(parent, first, last) {
            if (!nbridge.ready) return
            var suppressIds = []
            for (var r = first; r <= last; r++) {
                var idx = notifModel.index(r, 0, parent)
                var nid = Number(notifModel.data(idx, NotifManager.Notifications.IdRole) || 0)
                var sum = String(notifModel.data(idx, NotifManager.Notifications.SummaryRole) || "")
                var body = String(notifModel.data(idx, NotifManager.Notifications.BodyRole) || "")
                var appIcon = String(notifModel.data(idx, NotifManager.Notifications.ApplicationIconNameRole) || "")
                var ico = String(notifModel.data(idx, NotifManager.Notifications.IconNameRole) || "")
                var iconUse = ico.length > 0 ? ico : appIcon
                if (sum.length === 0) {
                    sum = String(notifModel.data(idx, NotifManager.Notifications.ApplicationNameRole) || "Notification")
                }
                if ((sum.length > 0 || body.length > 0) && !NotifManager.Server.inhibited) {
                    nbridge.latestId = nid
                    nbridge.latestSummary = sum
                    nbridge.latestBody = body
                    nbridge.latestIconName = iconUse
                    nbridge.alertArrived(nid, sum, body, iconUse)
                    var urg = Number(notifModel.data(idx, NotifManager.Notifications.UrgencyRole) || 1)
                    var act = notifModel.data(idx, NotifManager.Notifications.ActionNamesRole) || []
                    if (urg !== NotifManager.Notifications.CriticalUrgency && !(act && act.length > 0)) suppressIds.push(nid)
                }
            }
            for (var s = 0; s < suppressIds.length; s++) nbridge.expireById(suppressIds[s])
        }
    }

    NotifManager.Notifications {
        id: lookupModel
        showExpired: true
        showDismissed: false
        urgencies: NotifManager.Notifications.LowUrgency | NotifManager.Notifications.NormalUrgency | NotifManager.Notifications.CriticalUrgency
        limit: 15
    }

    function expireById(targetId) {
        var cnt = notifModel.rowCount()
        for (var i = 0; i < cnt; i++) {
            var idx = notifModel.index(i, 0)
            var nid = Number(notifModel.data(idx, NotifManager.Notifications.IdRole) || 0)
            if (nid === targetId) {
                notifModel.expire(idx)
                return
            }
        }
    }

    function activateLatestToast() {
        var models = [notifModel, lookupModel]
        for (var m = 0; m < models.length; m++) {
            var mod = models[m]
            var cnt = mod.rowCount()
            for (var i = 0; i < cnt; i++) {
                var idx = mod.index(i, 0)
                var nid = Number(mod.data(idx, NotifManager.Notifications.IdRole) || 0)
                if (nid === nbridge.latestId) {
                    if (Boolean(mod.data(idx, NotifManager.Notifications.HasDefaultActionRole))) {
                        mod.invokeDefaultAction(idx, NotifManager.Notifications.None)
                    }
                    if (m === 0) {
                        mod.expire(idx)
                    }
                    return
                }
            }
        }
    }

    function dismissLatest() {
        var cnt = notifModel.rowCount()
        if (cnt <= 0) return
        for (var i = 0; i < cnt; i++) {
            var idx = notifModel.index(i, 0)
            var nid = Number(notifModel.data(idx, NotifManager.Notifications.IdRole) || 0)
            if (nid === nbridge.latestId || i === 0) {
                notifModel.expire(idx)
                return
            }
        }
    }
}
