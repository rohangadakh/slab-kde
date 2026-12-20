import QtQuick
import org.kde.plasma.plasma5support as Plasma5Support

Item {
    id: nb
    visible: false
    property string scriptPath: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_net_bt.py"))
    property bool wifiAvailable: false
    property bool wifiEnabled: false
    property bool wifiConnected: false
    property string wifiSsid: ""
    property int wifiSignal: 0
    property bool btAvailable: false
    property bool btEnabled: false
    property int btConnectedCount: 0
    property string btConnectedName: ""
    property var wifiNetworks: []
    property var btDevices: []
    property bool wifiBusy: false
    property bool btBusy: false
    property var pendingTransitions: ({})
    property string wifiPowerPending: ""
    property string btPowerPending: ""
    property real powerPendingExpiresAt: 0
    property bool btScanning: false
    readonly property bool wifiOn: wifiPowerPending === "on" ? true : (wifiPowerPending === "off" ? false : wifiEnabled)
    readonly property bool btOn: btPowerPending === "on" ? true : (btPowerPending === "off" ? false : btEnabled)
    property string powerProfile: "balanced"
    property string actionError: ""
    property int nextJobId: 0
    property var pendingJobs: ({})
    property bool pollExpanded: false

    function shellQuote(s) {
        return "'" + String(s || "").replace(/'/g, "'\\''") + "'"
    }

    function localPathFromUrl(rawUrl) {
        var s = String(rawUrl || "")
        if (s.indexOf("file://") === 0) s = s.substring(7)
        try {
            return decodeURIComponent(s)
        } catch (e) {
            return s
        }
    }

    function startJob(kind, ssid, subcommand) {
        var jobId = ++nextJobId
        pendingJobs[jobId] = { kind: kind, ssid: String(ssid || "") }
        ds.connectSource("job:" + jobId + "|python3 " + shellQuote(scriptPath) + " " + subcommand)
    }

    function refreshStatus() {
        ds.connectSource("status|python3 " + shellQuote(scriptPath) + " status")
    }

    function loadWifi(rescan) {
        if (!wifiAvailable) {
            wifiNetworks = []
            return
        }
        wifiBusy = true
        actionError = ""
        ds.connectSource((rescan ? "wifi-rescan" : "wifi-list") + "|python3 " + shellQuote(scriptPath) + (rescan ? " wifi-rescan" : " wifi-list"))
    }

    function markTransition(kind, key) {
        var next = {}
        for (var k in pendingTransitions) next[k] = pendingTransitions[k]
        next[key] = { kind: kind, expiresAt: Date.now() + 11000 }
        pendingTransitions = next
    }

    function clearTransition(key) {
        if (!pendingTransitions[key]) return
        var next = {}
        for (var k in pendingTransitions) {
            if (k !== key) next[k] = pendingTransitions[k]
        }
        pendingTransitions = next
    }

    function transitionKind(key) {
        var t = pendingTransitions[key]
        return t ? String(t.kind || "") : ""
    }

    function markPowerPending(which, target) {
        if (which === "wifi") wifiPowerPending = target
        else btPowerPending = target
        powerPendingExpiresAt = Date.now() + 11000
    }

    function stopBtScan() {
        if (!btScanning) return
        btScanning = false
        ds.connectSource("bt-scan-stop|python3 " + shellQuote(scriptPath) + " bt-scan-stop")
    }

    function toggleWifi() {
        if (!wifiAvailable) return
        markPowerPending("wifi", wifiEnabled ? "off" : "on")
        wifiBusy = true
        ds.connectSource("wifi-toggle|python3 " + shellQuote(scriptPath) + " wifi-toggle")
    }

    function connectWifi(ssid, secured) {
        if (!wifiAvailable) return
        wifiBusy = true
        actionError = ""
        markTransition("connecting", "wifi:" + String(ssid))
        if (secured) startJob("wifi-connect", ssid, "wifi-connect-prompt " + shellQuote(ssid))
        else startJob("wifi-connect", ssid, "wifi-connect " + shellQuote(ssid))
    }

    function disconnectWifi(ssid) {
        if (!wifiAvailable) return
        markTransition("disconnecting", "wifi:" + String(ssid))
        wifiBusy = true
        actionError = ""
        startJob("wifi-disconnect", ssid, "wifi-disconnect " + shellQuote(ssid))
    }

    function loadBt(doScan) {
        if (!btAvailable) {
            btDevices = []
            return
        }
        if (doScan) btScanning = true
        btBusy = true
        actionError = ""
        ds.connectSource((doScan ? "bt-scan" : "bt-list") + "|python3 " + shellQuote(scriptPath) + (doScan ? " bt-scan" : " bt-list"))
    }

    function toggleBt() {
        if (!btAvailable) return
        markPowerPending("bt", btEnabled ? "off" : "on")
        btBusy = true
        ds.connectSource("bt-toggle|python3 " + shellQuote(scriptPath) + " bt-toggle")
    }

    function connectBt(mac) {
        if (!btAvailable) return
        markTransition("connecting", "bt:" + String(mac))
        btBusy = true
        actionError = ""
        ds.connectSource("bt-connect|python3 " + shellQuote(scriptPath) + " bt-connect " + shellQuote(mac))
    }

    function disconnectBt(mac) {
        if (!btAvailable) return
        markTransition("disconnecting", "bt:" + String(mac))
        btBusy = true
        actionError = ""
        ds.connectSource("bt-disconnect|python3 " + shellQuote(scriptPath) + " bt-disconnect " + shellQuote(mac))
    }

    function cyclePowerMode() {
        ds.connectSource("power-cycle|python3 " + shellQuote(scriptPath) + " power-cycle")
    }

    Component.onCompleted: refreshStatus()

    onPollExpandedChanged: {
        if (nb.pollExpanded) refreshStatus()
    }

    Timer {
        interval: nb.pollExpanded ? 8000 : 60000
        running: true
        repeat: true
        onTriggered: nb.refreshStatus()
    }

    Timer {
        interval: 500
        running: true
        repeat: true
        onTriggered: {
            var now = Date.now()
            var changed = false
            var next = {}
            for (var k in nb.pendingTransitions) {
                if (nb.pendingTransitions[k] && now < nb.pendingTransitions[k].expiresAt) next[k] = nb.pendingTransitions[k]
                else changed = true
            }
            if (changed) nb.pendingTransitions = next
            if (nb.powerPendingExpiresAt > 0 && now > nb.powerPendingExpiresAt) {
                nb.wifiPowerPending = ""
                nb.btPowerPending = ""
                nb.powerPendingExpiresAt = 0
            }
        }
    }

    Plasma5Support.DataSource {
        id: ds
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            var pipeIdx = sourceName.indexOf("|")
            var tag = pipeIdx !== -1 ? sourceName.substring(0, pipeIdx) : sourceName
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (tag.indexOf("job:") === 0) {
                var jobId = Number(tag.substring(4))
                var job = pendingJobs[jobId] || null
                delete pendingJobs[jobId]
                handleResult(job ? String(job.kind) : "", job ? String(job.ssid) : "", out)
            } else {
                handleResult(tag, "", out)
            }
            disconnectSource(sourceName)
        }
    }

    function handleResult(tag, ssid, out) {
        if (tag.indexOf("wifi-") === 0) wifiBusy = false
        if (tag.indexOf("bt-") === 0) btBusy = false
        if (!out || out.length === 0) {
            if (tag === "status") {
                wifiAvailable = false
                btAvailable = false
            } else if (tag.length > 0) {
                actionError = "Helper did not return a result"
            }
            return
        }
        var res
        try {
            res = JSON.parse(out)
        } catch (e) {
            actionError = "Invalid helper response"
            return
        }
        if (tag === "status") {
            nb.wifiAvailable = Boolean(res.wifi_available)
            nb.wifiEnabled = Boolean(res.wifi_enabled)
            nb.wifiSsid = String(res.wifi_ssid || "")
            nb.wifiConnected = res.wifi_connected === undefined ? (nb.wifiEnabled && nb.wifiSsid.length > 0) : Boolean(res.wifi_connected)
            nb.wifiSignal = Number(res.wifi_signal || 0)
            nb.btAvailable = Boolean(res.bt_available)
            nb.btEnabled = Boolean(res.bt_enabled)
            nb.btConnectedCount = Number(res.bt_connected_count || 0)
            nb.btConnectedName = String(res.bt_connected_name || "")
            nb.powerProfile = String(res.power_profile || "balanced")
        } else if (tag === "power-cycle") {
            if (res.power_profile) nb.powerProfile = String(res.power_profile)
            nb.refreshStatus()
        } else if (tag === "wifi-list" || tag === "wifi-rescan") {
            nb.wifiAvailable = res.wifi_available === undefined ? nb.wifiAvailable : Boolean(res.wifi_available)
            nb.wifiEnabled = Boolean(res.wifi_enabled)
            nb.wifiNetworks = res.networks || []
        } else if (tag === "wifi-toggle") {
            nb.wifiAvailable = res.wifi_available === undefined ? nb.wifiAvailable : Boolean(res.wifi_available)
            nb.wifiEnabled = Boolean(res.wifi_enabled)
            nb.wifiPowerPending = ""
            if (!nb.wifiEnabled) {
                nb.wifiConnected = false
                nb.wifiSsid = ""
                nb.wifiSignal = 0
            }
            nb.refreshStatus()
            if (nb.wifiEnabled) nb.loadWifi(true)
            else nb.wifiNetworks = []
        } else if (tag === "wifi-connect") {
            nb.clearTransition("wifi:" + ssid)
            if (res.ok) {
                nb.actionError = ""
                nb.refreshStatus()
                nb.loadWifi(false)
            } else if (!res.cancelled) {
                nb.actionError = String(res.error || "Connection failed")
            }
        } else if (tag === "wifi-disconnect") {
            nb.clearTransition("wifi:" + ssid)
            if (res.ok) {
                nb.wifiConnected = false
                nb.wifiSsid = ""
                nb.wifiSignal = 0
            }
            nb.refreshStatus()
            nb.loadWifi(false)
        } else if (tag === "bt-list" || tag === "bt-scan") {
            nb.btScanning = false
            nb.btAvailable = Boolean(res.bt_available)
            nb.btEnabled = Boolean(res.bt_enabled)
            nb.btDevices = res.devices || []
        } else if (tag === "bt-toggle") {
            nb.btEnabled = Boolean(res.bt_enabled)
            nb.btPowerPending = ""
            nb.btScanning = false
            nb.refreshStatus()
            if (nb.btEnabled) nb.loadBt(true)
            else nb.btDevices = []
        } else if (tag === "bt-connect" || tag === "bt-disconnect") {
            nb.clearTransition("bt:" + ssid)
            if (!res.ok && res.error) nb.actionError = String(res.error)
            nb.refreshStatus()
            nb.loadBt(false)
        }
    }
}
