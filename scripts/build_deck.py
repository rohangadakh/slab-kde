#!/usr/bin/env python3
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from hugeicons_loader import load_hugeicon_primitives, render_hugeicon_svg


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def build_metadata_json(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    dk = tokens["deck"]
    payload = {
        "KPackageStructure": "Plasma/Applet",
        "KPlugin": {
            "Authors": [{"Email": m["author_email"], "Name": m["author_name"]}],
            "Category": "System Information",
            "Description": "Slab Deck Asymmetric Swiss-Bento control center, notification inbox, and split Wi-Fi/Bluetooth sub-pages",
            "Icon": "configure",
            "Id": dk["applet_id"],
            "License": m["license_code"],
            "Name": dk["name"],
            "Version": m["version"],
            "Website": m["repo_url"],
        },
        "X-Plasma-API-Minimum-Version": "6.0",
    }
    return json.dumps(payload, indent=2) + "\n"


def build_main_xml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<kcfg xmlns="http://www.kde.org/standards/kcfg/1.0"
      xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      xsi:schemaLocation="http://www.kde.org/standards/kcfg/1.0 http://www.kde.org/standards/kcfg/1.0/kcfg.xsd">
  <kcfgfile name=""/>
  <group name="General">
    <entry name="accentColor" type="String">
      <default>{c['accent_secondary']}</default>
    </entry>
  </group>
</kcfg>
"""


def build_config_qml() -> str:
    return """import QtQuick
import org.kde.plasma.configuration

ConfigModel {
    ConfigCategory {
        name: "Slab Deck"
        icon: "configure"
        source: "configGeneral.qml"
    }
}
"""


def build_config_general_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    return f"""import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {{
    property alias cfg_accentColor: accentCombo.currentValue

    Kirigami.FormLayout {{
        QQC2.ComboBox {{
            id: accentCombo
            Kirigami.FormData.label: "Active accent:"
            textRole: "text"
            valueRole: "value"
            model: [
                {{ text: "Studio Marigold ({c['accent_secondary']})", value: "{c['accent_secondary']}" }},
                {{ text: "Coral-Vermilion ({c['accent_brand_punch']})", value: "{c['accent_brand_punch']}" }},
                {{ text: "Studio Sage-Mint ({c['accent_mint']})", value: "{c['accent_mint']}" }}
            ]
        }}
    }}
}}
"""


def build_slab_icon_qml() -> str:
    return """import QtQuick
import QtQuick.Window

Item {
    id: iconRoot
    width: 16
    height: 16
    implicitWidth: 16
    implicitHeight: 16
    anchors.alignWhenCentered: true

    property alias source: img.source
    property alias fillMode: img.fillMode
    property alias smooth: img.smooth
    property alias mipmap: img.mipmap
    property alias asynchronous: img.asynchronous
    property alias status: img.status
    property alias sourceSize: img.sourceSize

    Image {
        id: img
        anchors.fill: parent
        sourceSize.width: Math.max(1, Math.round(iconRoot.width * (Screen.devicePixelRatio || 1)))
        sourceSize.height: Math.max(1, Math.round(iconRoot.height * (Screen.devicePixelRatio || 1)))
        fillMode: Image.PreserveAspectFit
        smooth: true
        mipmap: false
        asynchronous: false
        anchors.alignWhenCentered: true
    }
}
"""


def build_net_bt_bridge_qml() -> str:
    return """import QtQuick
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
        return "'" + String(s || "").replace(/'/g, "'\\\\''") + "'"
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
"""


def build_network_bridge_qml() -> str:
    return """import QtQuick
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
"""


def build_bluetooth_bridge_qml() -> str:
    return """import QtQuick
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
"""


def build_display_bridge_qml() -> str:
    return """import QtQuick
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
        return "'" + String(s || "").replace(/'/g, "'\\\\''") + "'"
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
"""

def build_dnd_bridge_qml() -> str:
    return """import QtQuick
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
"""


def build_volume_bridge_qml() -> str:
    return """import QtQuick
import org.kde.plasma.private.volume as PlasmaVolume

Item {
    id: vbridge
    visible: false
    property var sink: PlasmaVolume.PreferredDevice.sink
    property bool available: sink !== null && sink !== undefined
    property int volumePercent: available ? Math.min(100, Math.max(0, Math.round((sink.volume / 65536.0) * 100))) : 55
    property bool muted: available ? Boolean(sink.muted) : false
    property bool isHeadphones: {
        if (!available) return false
        var raw = String(sink.description || sink.name || "").toLowerCase()
        return raw.indexOf("headphone") !== -1 || raw.indexOf("headset") !== -1 || raw.indexOf("buds") !== -1
    }
    property string sinkLabel: {
        if (!available) return "Built-in Audio"
        var desc = String(sink.description || "").trim()
        if (desc.length > 0) return desc
        var low = String(sink.name || "Speaker").toLowerCase()
        if (low.indexOf("headphone") !== -1 || low.indexOf("headset") !== -1 || low.indexOf("buds") !== -1) return "Headphones"
        if (low.indexOf("hdmi") !== -1 || low.indexOf("displayport") !== -1) return "HDMI Audio"
        if (low.indexOf("bluetooth") !== -1) return "Bluetooth Audio"
        return "Built-in Audio"
    }

    PlasmaVolume.GlobalConfig {
        id: paConfig
        Component.onCompleted: {
            if (paConfig.volumeOsd || paConfig.muteOsd) {
                paConfig.volumeOsd = false
                paConfig.muteOsd = false
                if (typeof paConfig.saveChanges === "function") {
                    paConfig.saveChanges()
                } else if (typeof paConfig.save === "function") {
                    paConfig.save()
                }
            }
        }
    }

    function setVolumePercent(pct) {
        if (!available) return
        var clamped = Math.max(0, Math.min(100, pct))
        if (sink.volumeWritable === undefined || sink.volumeWritable) {
            sink.volume = Math.round((clamped / 100.0) * 65536.0)
            if (clamped > 0 && sink.muted) sink.muted = false
        }
    }

    function toggleMute() {
        if (PlasmaVolume.GlobalService && PlasmaVolume.GlobalService.globalMuteSinks) {
            PlasmaVolume.GlobalService.globalMuteSinks()
        } else if (available) {
            sink.muted = !sink.muted
        }
    }
}
"""


def build_battery_bridge_qml() -> str:
    return """import QtQuick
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
"""


def build_session_bridge_qml() -> str:
    return """import QtQuick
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
"""


def build_main_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    dkt = tokens.get("dark", {})
    t = tokens["typography"]
    rad = tokens["radii"]
    dk = tokens["deck"]
    return f"""import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import QtQuick.Effects
import QtQuick.Controls as QQC2
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.notificationmanager as NotifManager
import org.kde.kirigami as Kirigami

PlasmoidItem {{
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    toolTipMainText: ""
    toolTipSubText: ""
    property bool themeSwitching: false

    property string accentColor: Plasmoid.configuration.accentColor || "{c['accent_primary']}"

    readonly property int rPopup: {rad['radius_popup']}
    readonly property int rInner: {rad['radius_popup_inner']}
    readonly property int rCard: {rad['radius_card']}
    readonly property int rCtrl: {rad['radius_control']}
    readonly property int rMicro: {rad['radius_micro']}

    readonly property bool isDark: (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5
    readonly property color cInkOnAccent: "#1C1B19"
    readonly property color cHoverNeutral: isDark ? "{dkt['hover_neutral']}" : "{c['tint_yellow']}"
    readonly property string inkColor: isDark ? "{dkt['ink_primary']}" : "{c['ink']}"
    readonly property string frameColor: isDark ? "{dkt['border_primary']}" : "{c['ink']}"
    readonly property string shadowHardColor: isDark ? "{dkt['shadow_hard']}" : "{c['ink']}"
    readonly property string wifiOffHoverTint: "{dkt['wifi_off_hover']}"
    readonly property string paperColor: isDark ? "{dkt['surface_canvas']}" : "{c['canvas']}"
    readonly property string recessedColor: isDark ? "{dkt['surface_sidebar_recessed']}" : "{c['canvas_alt']}"
    readonly property string surfaceColor: isDark ? "{dkt['surface_card']}" : "{c['surface']}"
    readonly property string peachBg: isDark ? "{dkt['surface_topbar']}" : "{c['surface_topbar']}"
    readonly property string peachHover: isDark ? "{dkt['hover_neutral']}" : "{c['surface_topbar_hover']}"
    readonly property string mutedInk: isDark ? "{dkt['ink_muted']}" : "{c['ink_inactive']}"
    readonly property string disabledInk: isDark ? "{dkt['ink_muted']}" : "{c['ink_disabled']}"
    readonly property string yellowColor: "{c['accent_primary']}"
    readonly property string dangerColor: "{c['accent_danger']}"
    readonly property string dangerHoverColor: "{c['accent_danger_hover']}"
    readonly property string dangerPressColor: "{c['accent_danger_pressed']}"
    readonly property string mintColor: "{c['pastel_mint']}"
    readonly property string skyColor: "{c['pastel_sky']}"
    readonly property string coralColor: "{c['pastel_coral']}"
    readonly property string lilacColor: "{c['pastel_lilac']}"
    readonly property string yellowHoverTint: "#FFEB99"
    readonly property string btOnHoverTint: "#B8D2FF"
    readonly property string btOffHoverTint: isDark ? "{dkt['bluetooth_off_hover']}" : "#DCEAFF"
    readonly property string lilacOnHoverTint: "#DFC4FA"
    readonly property string lilacOffHoverTint: isDark ? "{dkt['night_light_off_hover']}" : "#EFE2FD"
    readonly property string mintOnHoverTint: "#9EF0D6"
    readonly property string mintOffHoverTint: isDark ? "{dkt['focus_dnd_off_hover']}" : "#D0F9EB"
    readonly property string coralOnHoverTint: "#FFBCAE"
    readonly property string coralOffHoverTint: isDark ? "{dkt['power_mode_off_hover']}" : "#FFDCD4"
    readonly property string dangerLightTint: "#FFA8A8"
    readonly property string selectionSoft: isDark ? "{dkt['hover_neutral']}" : "{c['accent_selection_soft']}"
    readonly property string errorColor: isDark ? "{dkt['danger']}" : "{c['negative_text']}"
    readonly property string tintYellow: "{c['tint_yellow']}"
    readonly property string tintCoral: "{c['tint_coral']}"
    readonly property string tintMint: "{c['tint_mint']}"
    readonly property string dividerColor: isDark ? "{dkt['border_subtle']}" : "{c['divider_subtle']}"
    readonly property string uiFont: "{t['ui_font']}"
    readonly property string monoFont: "{t['mono_font']}"

    readonly property string powerMode: nbLoader.item ? nbLoader.item.powerProfile : "balanced"
    property int subPage: 0
    property bool powerDrawerOpen: false
    property bool opening: false
    property int inboxTick: 0
    property int updateCount: 0

    property string wallpaperErr: ""
    property bool wpLoading: false
    property var wallpaperList: []
    property bool wpShuffleEnabled: false
    property string wpCurrentId: ""
    property int pendingDeckPage: 0
    property bool hasPendingDeckPage: false
    readonly property string wpScript: Qt.resolvedUrl("../scripts/slab_wallpapers.py").toString().replace("file://", "")
    readonly property string themeModeScript: Qt.resolvedUrl("../scripts/slab_theme_mode.py").toString().replace("file://", "")
    readonly property string updatesScript: Qt.resolvedUrl("../scripts/slab_updates.py").toString().replace("file://", "")

    readonly property bool wifiAvailable: nbLoader.item ? Boolean(nbLoader.item.wifiAvailable) : false
    readonly property bool wifiOn: (wifiAvailable && nbLoader.item !== null) ? Boolean(nbLoader.item.wifiOn) : false
    readonly property bool wifiConnected: (wifiOn && nbLoader.item !== null) ? Boolean(nbLoader.item.wifiConnected) : false
    readonly property string wifiSsid: nbLoader.item ? nbLoader.item.wifiSsid : ""
    readonly property string wifiStateIcon: !wifiOn ? (isDark ? "../icons/wifi-off-chalk.svg" : "../icons/wifi-off.svg") : (wifiConnected ? "../icons/wifi-ink.svg" : (isDark ? "../icons/wifi-disconnected-chalk.svg" : "../icons/wifi-disconnected.svg"))
    readonly property string wifiCompactIcon: !wifiOn ? (isDark ? "../icons/wifi-off-chalk.svg" : "../icons/wifi-off.svg") : (wifiConnected ? (isDark ? "../icons/wifi-ink-chalk.svg" : "../icons/wifi-ink.svg") : (isDark ? "../icons/wifi-disconnected-chalk.svg" : "../icons/wifi-disconnected.svg"))
    readonly property string wifiStateLabel: !wifiAvailable ? "Unavailable" : (!wifiOn ? "Off" : (wifiConnected ? (wifiSsid.length > 0 ? wifiSsid : "Connected") : "Not Connected"))
    readonly property bool btAvailable: nbLoader.item ? Boolean(nbLoader.item.btAvailable) : false
    readonly property bool btOn: (btAvailable && nbLoader.item !== null) ? Boolean(nbLoader.item.btOn) : false
    readonly property string btConnName: nbLoader.item ? nbLoader.item.btConnectedName : ""
    readonly property int btConnCount: nbLoader.item ? Number(nbLoader.item.btConnectedCount) : 0
    readonly property bool btPillConnected: btLoader.item !== null ? (Boolean(btLoader.item.btEnabled) && Number(btLoader.item.connectedCount) > 0) : (btOn && btConnCount > 0)
    readonly property bool nightLightOn: dispLoader.item !== null && Boolean(dispLoader.item.nightLightActive)
    readonly property bool brightAvail: dispLoader.item !== null && Boolean(dispLoader.item.brightnessAvailable)
    readonly property int brightVal: dispLoader.item ? dispLoader.item.brightnessLevel : 80
    readonly property bool dndOn: dndLoader.item !== null && Boolean(dndLoader.item.dndActive)
    readonly property int volVal: volLoader.item ? volLoader.item.volumePercent : 60
    readonly property bool volMuted: volLoader.item !== null && Boolean(volLoader.item.muted)
    readonly property bool volHeadphones: volLoader.item !== null && Boolean(volLoader.item.isHeadphones)
    readonly property string audioSinkLabel: volLoader.item ? volLoader.item.sinkLabel : "Built-in Audio"
    readonly property bool hasBat: batLoader.item !== null && Boolean(batLoader.item.hasBattery)
    readonly property int batVal: batLoader.item ? batLoader.item.percent : 0
    readonly property bool batCharging: batLoader.item !== null && Boolean(batLoader.item.charging)
    readonly property bool batPlugged: batLoader.item !== null && Boolean(batLoader.item.pluggedIn)

    readonly property int historyCount: notifHistoryModel.count
    readonly property string latestAlertSummary: {{
        if (notifHistoryModel.count <= 0) return ""
        var idx = notifHistoryModel.index(0, 0)
        var s = String(notifHistoryModel.data(idx, NotifManager.Notifications.SummaryRole) || "")
        if (s.length === 0) s = String(notifHistoryModel.data(idx, NotifManager.Notifications.ApplicationNameRole) || "Notification")
        return s
    }}

    preferredRepresentation: (Plasmoid.location === PlasmaCore.Types.Floating) ? fullRepresentation : compactRepresentation

    NotifManager.Notifications {{
        id: notifHistoryModel
        showExpired: true
        showDismissed: false
        showJobs: true
        urgencies: NotifManager.Notifications.LowUrgency | NotifManager.Notifications.NormalUrgency | NotifManager.Notifications.CriticalUrgency
        sortMode: NotifManager.Notifications.SortByDate
        groupMode: NotifManager.Notifications.GroupDisabled
    }}

    Timer {{
        id: inboxTimeTicker
        interval: 30000
        running: root.expanded && root.subPage === 1 && root.historyCount > 0
        repeat: true
        onTriggered: root.inboxTick = root.inboxTick + 1
    }}

    Timer {{
        id: openRefreshTimer
        interval: 200
        repeat: false
        onTriggered: {{
            if (root.expanded && nbLoader.item) {{
                nbLoader.item.refreshStatus()
            }}
        }}
    }}

    Timer {{
        id: openTickTimer
        interval: 120
        repeat: false
        onTriggered: {{
            if (root.expanded) {{
                root.inboxTick = root.inboxTick + 1
            }}
        }}
    }}

    Timer {{
        id: openSettleTimer
        interval: 180
        repeat: false
        onTriggered: root.opening = false
    }}

    onExpandedChanged: {{
        if (root.expanded) {{
            root.opening = true
            root.subPage = root.hasPendingDeckPage ? root.pendingDeckPage : 0
            root.hasPendingDeckPage = false
            root.powerDrawerOpen = false
            openTickTimer.restart()
            openSettleTimer.restart()
            openRefreshTimer.restart()
        }} else {{
            root.opening = false
            openTickTimer.stop()
            openSettleTimer.stop()
            openRefreshTimer.stop()
            if (nbLoader.item) nbLoader.item.stopBtScan()
        }}
    }}

    Component.onCompleted: {{
        Plasmoid.toolTipMainText = ""
        Plasmoid.toolTipSubText = ""
        if (Plasmoid.location === PlasmaCore.Types.Floating) {{
            root.expanded = true
        }}
    }}

    Loader {{
        id: nbLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("NetBtBridge.qml")
        onLoaded: {{
            if (item) {{
                item.pollExpanded = Qt.binding(function() {{ return root.expanded }})
            }}
        }}
    }}
    Loader {{
        id: netLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("NetworkBridge.qml")
    }}
    Connections {{
        target: netLoader.item
        function onActiveConnectionsChanged() {{
            if (nbLoader.item) nbLoader.item.refreshStatus()
        }}
    }}
    Loader {{
        id: btLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("BluetoothBridge.qml")
    }}
    Loader {{
        id: dispLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("DisplayBridge.qml")
        onLoaded: {{
            if (item) {{
                item.pollExpanded = Qt.binding(function() {{ return root.expanded }})
            }}
        }}
    }}
    Loader {{
        id: dndLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("DndBridge.qml")
    }}
    Loader {{
        id: volLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("VolumeBridge.qml")
    }}
    Loader {{
        id: batLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("BatteryBridge.qml")
    }}
    Loader {{
        id: sessLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("SessionBridge.qml")
    }}

    Plasma5Support.DataSource {{
        id: execRunner
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            disconnectSource(sourceName)
        }}
    }}

    function toggleThemeMode() {{
        if (root.themeSwitching) return
        root.themeSwitching = true
        root.launchCommand("python3 " + root.shellQuote(root.themeModeScript) + " toggle")
        themeToggleTimer.restart()
    }}

    Timer {{
        id: themeToggleTimer
        interval: 2500
        repeat: false
        onTriggered: root.themeSwitching = false
    }}

    function launchCommand(cmd) {{
        execRunner.connectSource(cmd)
    }}

    function shellQuote(s) {{
        return "'" + String(s || "").replace(/'/g, "'\\\\''") + "'"
    }}

    Plasma5Support.DataSource {{
        id: wpProbe
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            root.wpLoading = false
            if (raw.length > 0) {{
                try {{
                    var obj = JSON.parse(raw)
                    if (obj.wallpapers !== undefined) {{
                        root.wallpaperList = obj.wallpapers
                    }}
                    if (obj.shuffle_enabled !== undefined) root.wpShuffleEnabled = Boolean(obj.shuffle_enabled)
                    if (obj.current_wallpaper_id !== undefined) root.wpCurrentId = String(obj.current_wallpaper_id || "")
                    if (obj.ok === true) root.wallpaperErr = ""
                    else if (obj.ok === false && !obj.cancelled) root.wallpaperErr = String(obj.error || "Wallpaper action failed")
                }} catch (e) {{
                }}
            }}
            disconnectSource(sourceName)
        }}
    }}

    Plasma5Support.DataSource {{
        id: wpApplyProbe
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (raw.length > 0) {{
                try {{
                    var obj = JSON.parse(raw)
                    if (obj.ok === true) root.wallpaperErr = ""
                    else if (obj.ok === false) root.wallpaperErr = String(obj.error || "Wallpaper apply failed")
                }} catch (e) {{
                }}
            }}
            root.loadWallpapers()
            disconnectSource(sourceName)
        }}
    }}

    function loadWallpapers() {{
        root.wpLoading = true
        wpProbe.connectSource("python3 " + root.shellQuote(root.wpScript) + " list")
    }}

    function applyWallpaper(wpPath) {{
        wpApplyProbe.connectSource("python3 " + root.shellQuote(root.wpScript) + " apply " + root.shellQuote(wpPath))
    }}

    Plasma5Support.DataSource {{
        id: wpStateProbe
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (raw.length > 0) {{
                try {{
                    var obj = JSON.parse(raw)
                    if (obj.shuffle_enabled !== undefined) root.wpShuffleEnabled = Boolean(obj.shuffle_enabled)
                    if (obj.current_wallpaper_id !== undefined) root.wpCurrentId = String(obj.current_wallpaper_id || "")
                    if (obj.ok === true) root.wallpaperErr = ""
                    else if (obj.ok === false && !obj.cancelled) root.wallpaperErr = String(obj.error || "Wallpaper action failed")
                }} catch (e) {{
                }}
            }}
            root.loadWallpapers()
            disconnectSource(sourceName)
        }}
    }}

    function runWpCommand(extraArgs) {{
        wpStateProbe.connectSource("python3 " + root.shellQuote(root.wpScript) + " " + extraArgs)
    }}

    function setWallpaperShuffle(onState) {{
        runWpCommand("set-shuffle " + (onState ? "on" : "off"))
    }}

    function shuffleWallpaperNow() {{
        runWpCommand("shuffle-now")
    }}

    function addCustomWallpaper() {{
        runWpCommand("add-dialog")
    }}

    function removeCustomWallpaper(wpId) {{
        wpStateProbe.connectSource("python3 " + root.shellQuote(root.wpScript) + " remove " + root.shellQuote(String(wpId || "")))
    }}

    Timer {{
        interval: 5000
        running: true
        repeat: false
        onTriggered: root.runWpCommand("check-daily")
    }}

    Timer {{
        interval: 3600000
        running: true
        repeat: true
        onTriggered: root.runWpCommand("check-daily")
    }}

    function activateCompactZone(toInbox) {{
        var targetPage = toInbox ? 1 : 0
        if (root.expanded && root.subPage === targetPage) {{
            root.expanded = false
        }} else {{
            root.pendingDeckPage = targetPage
            root.hasPendingDeckPage = true
            root.subPage = targetPage
            root.powerDrawerOpen = false
            if (!root.expanded) root.expanded = true
            else root.hasPendingDeckPage = false
        }}
    }}

    Plasma5Support.DataSource {{
        id: deckUpdatesProbe
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {{
            var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (raw.length > 0) {{
                try {{
                    var obj = JSON.parse(raw)
                    root.updateCount = Number(obj.count || 0)
                }} catch (e) {{
                }}
            }}
            disconnectSource(sourceName)
        }}
    }}

    Timer {{
        interval: 15000
        running: true
        repeat: false
        onTriggered: deckUpdatesProbe.connectSource("python3 " + root.shellQuote(root.updatesScript))
    }}

    Timer {{
        interval: 3600000
        running: true
        repeat: true
        onTriggered: deckUpdatesProbe.connectSource("python3 " + root.shellQuote(root.updatesScript))
    }}

    function openWifiSubPage() {{
        root.subPage = 2
        if (nbLoader.item) nbLoader.item.loadWifi(true)
    }}

    function openBtSubPage() {{
        root.subPage = 3
        if (nbLoader.item) nbLoader.item.loadBt(Boolean(root.btOn))
    }}

    function openWallpaperSubPage() {{
        root.subPage = 4
        root.loadWallpapers()
    }}

    function openShortcutsSubPage() {{
        root.subPage = 5
    }}

    function stripHtml(raw) {{
        var s = String(raw || "")
        s = s.replace(/<br\\s*\\/?>/gi, " ")
        s = s.replace(/<[^>]*>/g, "")
        s = s.replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, "\\"").replace(/&#39;/g, "'")
        return s.replace(/\\s+/g, " ").trim()
    }}

    function formatTimeAgo(dt, _tick) {{
        if (!dt) return "Now"
        var d = new Date(dt)
        if (isNaN(d.getTime())) return "Now"
        var diffSec = Math.max(0, Math.floor((Date.now() - d.getTime()) / 1000))
        if (diffSec < 60) return "Just now"
        if (diffSec < 3600) return Math.floor(diffSec / 60) + "m ago"
        if (diffSec < 86400) return Qt.formatTime(d, "HH:mm")
        return Qt.formatDate(d, "MMM d")
    }}

    function dismissNotifAt(rowIdx) {{
        if (rowIdx < 0 || rowIdx >= notifHistoryModel.count) return
        notifHistoryModel.close(notifHistoryModel.index(rowIdx, 0))
    }}

    function invokeNotifDefaultAt(rowIdx) {{
        if (rowIdx < 0 || rowIdx >= notifHistoryModel.count) return
        notifHistoryModel.invokeDefaultAction(notifHistoryModel.index(rowIdx, 0), NotifManager.Notifications.None)
    }}

    function invokeNotifActionAt(rowIdx, actionId) {{
        if (rowIdx < 0 || rowIdx >= notifHistoryModel.count) return
        notifHistoryModel.invokeAction(notifHistoryModel.index(rowIdx, 0), actionId, NotifManager.Notifications.None)
    }}

    function clearAllHistory() {{
        notifHistoryModel.clear(NotifManager.Notifications.ClearExpired)
        for (var i = notifHistoryModel.count - 1; i >= 0; i--) {{
            notifHistoryModel.close(notifHistoryModel.index(i, 0))
        }}
    }}

    function wifiSignalIcon(sig, inUse) {{
        if (sig >= 70) return root.isDark && !inUse ? "../icons/wifi-full-chalk.svg" : "../icons/wifi-full.svg"
        if (sig >= 40) return root.isDark && !inUse ? "../icons/wifi-med-chalk.svg" : "../icons/wifi-med.svg"
        return root.isDark && !inUse ? "../icons/wifi-low-chalk.svg" : "../icons/wifi-low.svg"
    }}

    function btKindIcon(kind) {{
        if (kind === "audio-headphones") return root.isDark ? "../icons/bt-headphones-chalk.svg" : "../icons/bt-headphones.svg"
        if (kind === "phone") return root.isDark ? "../icons/bt-phone-chalk.svg" : "../icons/bt-phone.svg"
        if (kind === "input-mouse") return root.isDark ? "../icons/bt-mouse-chalk.svg" : "../icons/bt-mouse.svg"
        if (kind === "input-keyboard") return root.isDark ? "../icons/bt-keyboard-chalk.svg" : "../icons/bt-keyboard.svg"
        return root.isDark ? "../icons/bt-ink-chalk.svg" : (root.isDark ? "../icons/bt-ink-chalk.svg" : (root.isDark ? "../icons/bt-ink-chalk.svg" : "../icons/bt-ink.svg"))
    }}

    function volumeIconFile() {{
        if (root.volMuted || root.volVal <= 0) return "../icons/vol-muted.svg"
        if (root.volVal <= 50) return root.isDark ? "../icons/vol-low-chalk.svg" : "../icons/vol-low.svg"
        return root.isDark ? "../icons/vol-ink-chalk.svg" : (root.isDark ? "../icons/vol-ink-chalk.svg" : "../icons/vol-ink.svg")
    }}

    function batteryIconFile() {{
        var step = Math.max(0, Math.min(100, Math.round(root.batVal / 20) * 20))
        if (!root.hasBat) step = 100
        return root.batCharging ? ("../icons/bat-chg-" + step + (root.isDark ? "-chalk.svg" : ".svg")) : ("../icons/bat-pct-" + step + (root.isDark ? "-chalk.svg" : ".svg"))
    }}

    function compactBatteryIconFile() {{
        if (root.batCharging || root.batPlugged || !root.hasBat) return root.isDark ? "../icons/bat-chg-chalk.svg" : "../icons/bat-chg.svg"
        if (root.batVal <= 20) return root.isDark ? "../icons/bat-low-chalk.svg" : "../icons/bat-low.svg"
        if (root.batVal <= 65) return root.isDark ? "../icons/bat-med-chalk.svg" : "../icons/bat-med.svg"
        return root.isDark ? "../icons/bat-full-chalk.svg" : "../icons/bat-full.svg"
    }}

    compactRepresentation: Item {{
        id: compactPillRoot
        readonly property bool showNotifSlot: true
        readonly property bool showBatPct: root.hasBat && root.batVal > 0
        readonly property int padH: 12
        readonly property int pillW: Math.max(showNotifSlot ? 116 : 104, Math.round(compactInnerRow.implicitWidth + padH * 2))
        readonly property int outerW: pillW + 4
        readonly property int splitBoundX: Math.max(1, Math.min(pillW - 1, Math.round(compactInnerRow.x + bellSlot.x - 4)))
        implicitWidth: outerW
        implicitHeight: parent ? parent.height : 36
        Layout.minimumWidth: outerW
        Layout.preferredWidth: outerW
        Layout.maximumWidth: outerW
        Layout.minimumHeight: 36
        Layout.preferredHeight: 36
        Layout.maximumHeight: 36

        readonly property bool pillHovered: statusZone.containsMouse || bellZone.containsMouse
        readonly property bool pillPressed: statusZone.pressed || bellZone.pressed

        Item {{
            width: parent.width
            height: 30
            anchors.verticalCenter: parent.verticalCenter
            anchors.verticalCenterOffset: -1

            Kirigami.ShadowedRectangle {{
                x: 4
                y: 2
                width: compactPillRoot.pillW
                height: 30
                radius: root.rCard
                shadow.size: 0
                color: root.shadowHardColor
            }}

            Kirigami.ShadowedRectangle {{
                x: compactPillRoot.pillPressed ? 4 : (compactPillRoot.pillHovered ? 1 : 2)
                y: compactPillRoot.pillPressed ? 2 : (compactPillRoot.pillHovered ? -1 : 0)
                width: compactPillRoot.pillW
                height: 30
                radius: root.rCard
                shadow.size: 0
                color: root.peachBg
                border.color: root.frameColor
                border.width: 2
                clip: true

                Behavior on x {{
                    NumberAnimation {{
                        duration: compactPillRoot.pillPressed ? 55 : 130
                        easing.type: compactPillRoot.pillPressed ? Easing.OutQuad : (compactPillRoot.pillHovered ? Easing.OutCubic : Easing.OutBack)
                    }}
                }}
                Behavior on y {{
                    NumberAnimation {{
                        duration: compactPillRoot.pillPressed ? 55 : 130
                        easing.type: compactPillRoot.pillPressed ? Easing.OutQuad : (compactPillRoot.pillHovered ? Easing.OutCubic : Easing.OutBack)
                    }}
                }}
                Behavior on color {{
                    ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                }}

                Kirigami.ShadowedRectangle {{
                    visible: opacity > 0.01
                    opacity: statusZone.containsMouse ? 1.0 : 0.0
                    x: 3
                    y: 3
                    width: Math.max(8, compactPillRoot.splitBoundX - 5)
                    height: Math.max(8, parent.height - 6)
                    radius: 6
                    shadow.size: 0
                    border.width: 0
                    color: root.peachHover
                    Behavior on opacity {{ NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                }}

                Kirigami.ShadowedRectangle {{
                    visible: opacity > 0.01
                    opacity: bellZone.containsMouse ? 1.0 : 0.0
                    x: compactPillRoot.splitBoundX + 2
                    y: 3
                    width: Math.max(8, parent.width - x - 3)
                    height: Math.max(8, parent.height - 6)
                    radius: 6
                    shadow.size: 0
                    border.width: 0
                    color: root.peachHover
                    Behavior on opacity {{ NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                }}

                RowLayout {{
                    id: compactInnerRow
                    anchors.centerIn: parent
                    spacing: compactPillRoot.showNotifSlot ? 8 : 10

                    Item {{
                        width: 18
                        height: 18
                        Layout.preferredWidth: 18
                        Layout.preferredHeight: 18
                        Layout.alignment: Qt.AlignVCenter

                        SlabIcon {{
                            anchors.fill: parent
                            source: Qt.resolvedUrl(root.wifiCompactIcon)
                        }}
                    }}

                    SlabIcon {{
                        visible: root.btPillConnected
                        width: 18
                        height: 18
                        Layout.preferredWidth: 18
                        Layout.preferredHeight: 18
                        Layout.alignment: Qt.AlignVCenter
                        source: Qt.resolvedUrl((root.isDark ? "../icons/bt-ink-chalk.svg" : (root.isDark ? "../icons/bt-ink-chalk.svg" : "../icons/bt-ink.svg")))
                    }}

                    SlabIcon {{
                        width: 18
                        height: 18
                        Layout.preferredWidth: 18
                        Layout.preferredHeight: 18
                        Layout.alignment: Qt.AlignVCenter
                        source: Qt.resolvedUrl(root.volumeIconFile())
                    }}

                    Row {{
                        id: batCompactRow
                        Layout.preferredWidth: batCompactRow.implicitWidth
                        Layout.preferredHeight: 18
                        Layout.alignment: Qt.AlignVCenter
                        spacing: 4

                        SlabIcon {{
                            width: 18
                            height: 18
                            anchors.verticalCenter: parent.verticalCenter
                            source: Qt.resolvedUrl(root.compactBatteryIconFile())
                        }}

                        Text {{
                            visible: compactPillRoot.showBatPct
                            anchors.verticalCenter: parent.verticalCenter
                            text: root.batVal + "%"
                            color: root.inkColor
                            font.family: root.monoFont
                            font.pixelSize: 11
                            font.weight: Font.Bold
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                        }}
                    }}

                    Item {{
                        id: bellSlot
                        visible: compactPillRoot.showNotifSlot
                        width: 18
                        height: 18
                        Layout.preferredWidth: 18
                        Layout.preferredHeight: 18
                        Layout.alignment: Qt.AlignVCenter

                        SlabIcon {{
                            anchors.fill: parent
                            source: Qt.resolvedUrl(root.dndOn ? (root.isDark ? "../icons/dnd-ink-chalk.svg" : (root.isDark ? "../icons/dnd-ink-chalk.svg" : "../icons/dnd-ink.svg")) : (root.isDark ? "../icons/notif-ink-chalk.svg" : (root.isDark ? "../icons/notif-ink-chalk.svg" : "../icons/notif-ink.svg")))
                        }}

                        Kirigami.ShadowedRectangle {{
                            visible: !root.dndOn && root.historyCount > 0
                            width: 7
                            height: 7
                            radius: 4
                            shadow.size: 0
                            anchors.right: parent.right
                            anchors.top: parent.top
                            anchors.rightMargin: -1
                            anchors.topMargin: -1
                            color: root.dangerColor
                            border.color: bellZone.containsMouse ? root.peachHover : root.peachBg
                            border.width: 1.5
                        }}
                    }}
                }}

                MouseArea {{
                    id: statusZone
                    x: 0
                    y: 0
                    width: compactPillRoot.splitBoundX
                    height: parent.height
                    hoverEnabled: true
                    onClicked: root.activateCompactZone(false)
                }}

                MouseArea {{
                    id: bellZone
                    x: compactPillRoot.splitBoundX
                    y: 0
                    width: Math.max(1, parent.width - compactPillRoot.splitBoundX)
                    height: parent.height
                    hoverEnabled: true
                    onClicked: root.activateCompactZone(true)
                }}
            }}
        }}
    }}

    fullRepresentation: Item {{
        id: deckBody
        readonly property int targetW: {dk['popup_width']}
        readonly property int targetH: {dk['popup_height']}

        width: targetW
        height: targetH
        implicitWidth: targetW
        implicitHeight: targetH
        Layout.minimumWidth: targetW
        Layout.preferredWidth: targetW
        Layout.maximumWidth: targetW
        Layout.minimumHeight: targetH
        Layout.preferredHeight: targetH
        Layout.maximumHeight: targetH
        clip: true

        function popupNeedsSync(win) {{
            if (!win) return false
            if (win.removeBorderStrategy !== undefined && win.removeBorderStrategy !== 0) return true
            if (win.floating !== undefined && !win.floating) return true
            if (win.margin !== undefined && Number(win.margin) !== 8) return true
            if (win.animated !== undefined && !win.animated) return true
            return false
        }}

        function enforceRoundedPopup() {{
            var w = deckBody.Window.window
            if (!w) return
            if (w.removeBorderStrategy !== undefined && w.removeBorderStrategy !== 0) {{
                w.removeBorderStrategy = 0
            }}
            if (w.floating !== undefined && !w.floating) {{
                w.floating = true
            }}
            if (w.margin !== undefined && Number(w.margin) !== 8) {{
                w.margin = 8
            }}
            if (w.animated !== undefined && !w.animated) {{
                w.animated = true
            }}
        }}

        Component.onCompleted: {{
            enforceRoundedPopup()
        }}
        Window.onWindowChanged: enforceRoundedPopup()
        Connections {{
            target: root
            function onExpandedChanged() {{
                if (root.expanded) {{
                    if (deckBody.popupNeedsSync(deckBody.Window.window)) {{
                        deckBody.enforceRoundedPopup()
                    }}
                }}
            }}
        }}
        Rectangle {{
            anchors.fill: parent
            color: root.paperColor
            visible: Plasmoid.location === PlasmaCore.Types.Floating
        }}

        Item {{
            id: deckAnimWrap
            anchors.fill: parent
            anchors.margins: 12
            opacity: 1.0

            Row {{
                id: mainPager
                readonly property int pageIndex: root.subPage <= 1 ? 0 : (root.subPage - 1)
                width: deckAnimWrap.width * 5
                height: deckAnimWrap.height
                transform: Translate {{
                    x: -mainPager.pageIndex * deckAnimWrap.width
                    Behavior on x {{
                        enabled: root.expanded && !root.opening
                        NumberAnimation {{
                            duration: 160
                            easing.type: Easing.OutQuint
                        }}
                    }}
                }}

                Item {{
                    width: deckAnimWrap.width
                    height: deckAnimWrap.height
                    opacity: root.subPage <= 1 ? 1.0 : 0.0
                    Behavior on opacity {{
                        enabled: root.expanded && !root.opening
                        NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                    }}

                    Column {{
                        anchors.fill: parent
                        spacing: 0

                        RowLayout {{
                            width: 352
                            height: 32
                            spacing: 0

                            Kirigami.ShadowedRectangle {{
                                Layout.preferredWidth: 174
                                Layout.preferredHeight: 32
                                width: 174
                                height: 32
                                radius: root.rCard
                                shadow.size: 0
                                color: root.recessedColor
                                border.color: root.frameColor
                                border.width: 1.5

                                Item {{
                                    anchors.fill: parent
                                    readonly property int activeIndex: root.subPage === 1 ? 1 : 0
                                    readonly property int firstW: 82
                                    readonly property int secondW: 84

                                    Kirigami.ShadowedRectangle {{
                                        id: deckTabPill
                                        x: parent.activeIndex === 1 ? 87 : 3
                                        y: 3
                                        width: parent.activeIndex === 1 ? parent.secondW : parent.firstW
                                        height: 26
                                        radius: root.rCard - 3
                                        shadow.size: 0
                                        color: root.yellowColor
                                        border.color: root.frameColor
                                        border.width: 1.5
                                        Behavior on x {{ NumberAnimation {{ duration: 160; easing.type: Easing.OutCubic }} }}
                                        Behavior on width {{ NumberAnimation {{ duration: 160; easing.type: Easing.OutCubic }} }}
                                    }}

                                    Kirigami.ShadowedRectangle {{
                                        x: 3
                                        y: 3
                                        width: 82
                                        height: 26
                                        radius: root.rCard - 3
                                        shadow.size: 0
                                        color: (root.subPage !== 0 && deckTabMouse.containsMouse) ? root.selectionSoft : Qt.alpha(root.selectionSoft, 0)
                                        border.width: 0
                                        Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                        Row {{
                                            anchors.centerIn: parent
                                            spacing: 4
                                            SlabIcon {{
                                                width: 14
                                                height: 14
                                                anchors.verticalCenter: parent.verticalCenter
                                                source: Qt.resolvedUrl(root.subPage === 0 ? "../icons/deck-ink.svg" : (root.isDark ? "../icons/deck-ink-chalk.svg" : "../icons/deck-ink.svg"))
                                            }}
                                            Text {{
                                                anchors.verticalCenter: parent.verticalCenter
                                                text: "Deck"
                                                color: root.subPage === 0 ? root.cInkOnAccent : root.inkColor
                                                font.family: root.uiFont
                                                font.pixelSize: 11
                                                font.weight: root.subPage === 0 ? Font.Bold : Font.DemiBold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                        }}
                                        MouseArea {{
                                            id: deckTabMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: root.subPage = 0
                                        }}
                                    }}

                                    Kirigami.ShadowedRectangle {{
                                        x: 87
                                        y: 3
                                        width: 84
                                        height: 26
                                        radius: root.rCard - 3
                                        shadow.size: 0
                                        color: (root.subPage !== 1 && inboxTabMouse.containsMouse) ? root.selectionSoft : Qt.alpha(root.selectionSoft, 0)
                                        border.width: 0
                                        Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                        Row {{
                                            anchors.centerIn: parent
                                            spacing: 4
                                            SlabIcon {{
                                                width: 14
                                                height: 14
                                                anchors.verticalCenter: parent.verticalCenter
                                                source: Qt.resolvedUrl(root.subPage === 1 ? "../icons/notif-ink.svg" : (root.isDark ? "../icons/notif-ink-chalk.svg" : "../icons/notif-ink.svg"))
                                            }}
                                            Text {{
                                                anchors.verticalCenter: parent.verticalCenter
                                                text: "Inbox"
                                                color: root.subPage === 1 ? root.cInkOnAccent : root.inkColor
                                                font.family: root.uiFont
                                                font.pixelSize: 11
                                                font.weight: root.subPage === 1 ? Font.Bold : Font.DemiBold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            Kirigami.ShadowedRectangle {{
                                                visible: root.historyCount > 0
                                                width: Math.max(16, inboxBadgeTxt.implicitWidth + 6)
                                                height: 15
                                                radius: root.rMicro
                                                shadow.size: 0
                                                anchors.verticalCenter: parent.verticalCenter
                                                color: root.coralColor
                                                border.color: root.frameColor
                                                border.width: 1
                                                Text {{
                                                    id: inboxBadgeTxt
                                                    anchors.centerIn: parent
                                                    text: String(root.historyCount)
                                                    color: root.cInkOnAccent
                                                    font.family: root.monoFont
                                                    font.pixelSize: 10
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                            }}
                                        }}
                                        MouseArea {{
                                            id: inboxTabMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: root.subPage = 1
                                        }}
                                    }}
                                }}
                            }}

                            Item {{
                                Layout.fillWidth: true
                                height: 1
                            }}

                            Row {{
                                Layout.alignment: Qt.AlignVCenter
                                height: 32
                                spacing: 0

                                SlabBox {{
                                    width: 32
                                    height: 32
                                    radius: root.rCard
                                    shadowOffset: 2
                                    fillColor: root.isDark ? (themeToggleMouse.containsMouse ? "{dkt['cc_toggle_dark_hover']}" : "{dkt['cc_toggle_dark_bg']}") : (themeToggleMouse.containsMouse ? "{dkt['cc_toggle_light_hover']}" : "{dkt['cc_toggle_light_bg']}")
                                    borderColor: "#1C1B19"
                                    borderWidth: 2
                                    pressed: themeToggleMouse.pressed
                                    hovered: themeToggleMouse.containsMouse
                                    SlabIcon {{
                                        width: 16
                                        height: 16
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl(root.isDark ? "../icons/moon-toggle-ink.svg" : "../icons/sun-toggle-ink.svg")
                                    }}
                                    MouseArea {{
                                        id: themeToggleMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: root.toggleThemeMode()
                                    }}
                                }}

                                Item {{ width: 6; height: 1 }}

                                SlabBox {{
                                    width: 32
                                    height: 32
                                    radius: root.rCard
                                    shadowOffset: 2
                                    fillColor: root.subPage === 4 ? root.yellowColor : (hdrWpMouse.containsMouse ? root.cHoverNeutral : root.surfaceColor)
                                    borderColor: root.frameColor
                                    borderWidth: 2
                                    pressed: hdrWpMouse.pressed
                                    hovered: hdrWpMouse.containsMouse
                                    SlabIcon {{
                                        width: 16
                                        height: 16
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl(root.subPage === 4 ? "../icons/wallpaper-ink.svg" : (root.isDark ? "../icons/wallpaper-ink-chalk.svg" : "../icons/wallpaper-ink.svg"))
                                    }}
                                    MouseArea {{
                                        id: hdrWpMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: root.openWallpaperSubPage()
                                    }}
                                }}

                                Item {{ width: 6; height: 1 }}

                                SlabBox {{
                                    width: 32
                                    height: 32
                                    radius: root.rCard
                                    shadowOffset: 2
                                    fillColor: root.subPage === 5 ? root.yellowColor : (hdrKeyMouse.containsMouse ? root.cHoverNeutral : root.surfaceColor)
                                    borderColor: root.frameColor
                                    borderWidth: 2
                                    pressed: hdrKeyMouse.pressed
                                    hovered: hdrKeyMouse.containsMouse
                                    SlabIcon {{
                                        width: 16
                                        height: 16
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl(root.subPage === 5 ? "../icons/shortcuts-ink.svg" : (root.isDark ? "../icons/shortcuts-ink-chalk.svg" : "../icons/shortcuts-ink.svg"))
                                    }}
                                    MouseArea {{
                                        id: hdrKeyMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: root.openShortcutsSubPage()
                                    }}
                                }}

                                Item {{ visible: root.hasBat; width: 6; height: 1 }}

                                SlabBox {{
                                    visible: root.hasBat
                                    width: 64
                                    height: 32
                                    radius: root.rCard
                                    shadowOffset: 0
                                    fillColor: root.batCharging ? root.tintMint : root.surfaceColor
                                    borderColor: root.frameColor
                                    borderWidth: 1.5

                                    Row {{
                                        anchors.centerIn: parent
                                        spacing: 5
                                        SlabIcon {{
                                            width: 15
                                            height: 15
                                            anchors.verticalCenter: parent.verticalCenter
                                            source: Qt.resolvedUrl(root.batteryIconFile())
                                        }}
                                        Text {{
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: root.batVal + "%"
                                            color: root.inkColor
                                            font.family: root.monoFont
                                            font.pixelSize: 10
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}
                                    }}
                                }}
                            }}
                        }}

                        Item {{ width: 352; height: 10 }}

                        Item {{
                            width: 356
                            height: 312
                            clip: true

                            Item {{
                                x: 2
                                y: 2
                                width: 352
                                height: 308

                                Row {{
                                    x: 0
                                    y: 0
                                    width: 704
                                    height: 308
                                transform: Translate {{
                                    x: root.subPage === 1 ? -352 : 0
                                    Behavior on x {{
                                        enabled: root.expanded && !root.opening
                                        NumberAnimation {{
                                            duration: 160
                                            easing.type: Easing.OutQuint
                                        }}
                                    }}
                                }}

                                Item {{
                                    width: 352
                                    height: 308
                                    opacity: root.subPage === 0 ? 1.0 : 0.0
                                    Behavior on opacity {{
                                        enabled: root.expanded && !root.opening
                                        NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                                    }}

                                    Column {{
                                        width: 352
                                        height: 308
                                        spacing: 0

                                        Row {{
                                            width: 352
                                            height: 52
                                            spacing: 8

                                            Row {{
                                                width: 172
                                                height: 52
                                                spacing: -4

                                                SlabBox {{
                                                    width: 132
                                                    height: 52
                                                    radius: root.rCard
                                                    topRightRadius: 0
                                                    bottomRightRadius: 0
                                                    shadowOffset: 2
                                                    fillColor: root.wifiOn ? (wifiMainMouse.containsMouse ? root.yellowHoverTint : root.yellowColor) : (wifiMainMouse.containsMouse ? root.wifiOffHoverTint : root.surfaceColor)
                                                    borderColor: root.frameColor
                                                    borderWidth: root.wifiOn ? 2 : 1.5
                                                    pressed: wifiMainMouse.pressed
                                                    hovered: wifiMainMouse.containsMouse
                                                    z: (wifiMainMouse.containsMouse || wifiMainMouse.pressed) ? 2 : 0

                                                    SlabIcon {{
                                                        x: 10
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        width: 18
                                                        height: 18
                                                        anchors.alignWhenCentered: true
                                                        source: Qt.resolvedUrl(root.wifiStateIcon)
                                                    }}
                                                    Column {{
                                                        x: 34
                                                        width: 84
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        spacing: 0
                                                        Text {{
                                                            width: 84
                                                            text: "Wi-Fi"
                                                            color: root.wifiOn ? "#1C1B19" : root.inkColor
                                                            font.family: root.uiFont
                                                            font.pixelSize: 12
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                            elide: Text.ElideRight
                                                        }}
                                                        Text {{
                                                            width: 84
                                                            text: root.wifiStateLabel
                                                            color: root.wifiOn ? "#1C1B19" : root.mutedInk
                                                            font.family: root.uiFont
                                                            font.pixelSize: 11
                                                            font.weight: Font.Medium
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                            elide: Text.ElideRight
                                                        }}
                                                    }}
                                                    MouseArea {{
                                                        id: wifiMainMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        enabled: root.wifiAvailable
                                                        onClicked: {{
                                                            if (nbLoader.item) nbLoader.item.toggleWifi()
                                                            else if (netLoader.item) netLoader.item.toggleWifi()
                                                        }}
                                                    }}
                                                }}

                                                SlabBox {{
                                                    width: 44
                                                    height: 52
                                                    radius: root.rCard
                                                    topLeftRadius: 0
                                                    bottomLeftRadius: 0
                                                    shadowOffset: 2
                                                    fillColor: wifiArrMouse.containsMouse ? (root.wifiOn ? root.yellowHoverTint : root.wifiOffHoverTint) : (root.wifiOn ? root.yellowColor : root.surfaceColor)
                                                    borderColor: root.frameColor
                                                    borderWidth: root.wifiOn ? 2 : 1.5
                                                    pressed: wifiArrMouse.pressed
                                                    hovered: wifiArrMouse.containsMouse
                                                    z: (wifiArrMouse.containsMouse || wifiArrMouse.pressed) ? 2 : 0

                                                    SlabIcon {{
                                                        width: 15
                                                        height: 15
                                                        anchors.centerIn: parent
                                                        source: Qt.resolvedUrl(root.wifiOn ? "../icons/arrow-right-ink.svg" : (root.isDark ? "../icons/arrow-right-ink-chalk.svg" : "../icons/arrow-right-ink.svg"))
                                                    }}
                                                    MouseArea {{
                                                        id: wifiArrMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        onClicked: root.openWifiSubPage()
                                                    }}
                                                }}
                                            }}

                                            Row {{
                                                width: 172
                                                height: 52
                                                spacing: -4

                                                SlabBox {{
                                                    width: 132
                                                    height: 52
                                                    radius: root.rCard
                                                    topRightRadius: 0
                                                    bottomRightRadius: 0
                                                    shadowOffset: 2
                                                    fillColor: root.btOn ? (btMainMouse.containsMouse ? root.btOnHoverTint : root.skyColor) : (btMainMouse.containsMouse ? root.btOffHoverTint : root.surfaceColor)
                                                    borderColor: root.frameColor
                                                    borderWidth: root.btOn ? 2 : 1.5
                                                    pressed: btMainMouse.pressed
                                                    hovered: btMainMouse.containsMouse
                                                    z: (btMainMouse.containsMouse || btMainMouse.pressed) ? 2 : 0

                                                    SlabIcon {{
                                                        x: 10
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        width: 18
                                                        height: 18
                                                        anchors.alignWhenCentered: true
                                                        source: Qt.resolvedUrl(root.btOn ? "../icons/bt-ink.svg" : (root.isDark ? "../icons/bt-off-chalk.svg" : "../icons/bt-off.svg"))
                                                    }}
                                                    Column {{
                                                        x: 34
                                                        width: 80
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        spacing: 0
                                                        Text {{
                                                            width: 80
                                                            text: "Bluetooth"
                                                            color: root.btOn ? "#1C1B19" : root.inkColor
                                                            font.family: root.uiFont
                                                            font.pixelSize: 12
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                            elide: Text.ElideRight
                                                        }}
                                                        Text {{
                                                            width: 80
                                                            text: !root.btAvailable ? "No adapter" : (root.btOn ? (root.btConnName.length > 0 ? root.btConnName : "On") : "Off")
                                                            color: root.btOn ? "#1C1B19" : root.mutedInk
                                                            font.family: root.uiFont
                                                            font.pixelSize: 11
                                                            font.weight: Font.Medium
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                            elide: Text.ElideRight
                                                        }}
                                                    }}
                                                    MouseArea {{
                                                        id: btMainMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        enabled: root.btAvailable
                                                        onClicked: {{
                                                            if (nbLoader.item) nbLoader.item.toggleBt()
                                                            else if (btLoader.item) btLoader.item.toggleBluetooth()
                                                        }}
                                                    }}
                                                }}

                                                SlabBox {{
                                                    width: 44
                                                    height: 52
                                                    radius: root.rCard
                                                    topLeftRadius: 0
                                                    bottomLeftRadius: 0
                                                    shadowOffset: 2
                                                    fillColor: btArrMouse.containsMouse ? (root.btOn ? root.btOnHoverTint : root.btOffHoverTint) : (root.btOn ? root.skyColor : root.surfaceColor)
                                                    borderColor: root.frameColor
                                                    borderWidth: root.btOn ? 2 : 1.5
                                                    pressed: btArrMouse.pressed
                                                    hovered: btArrMouse.containsMouse
                                                    z: (btArrMouse.containsMouse || btArrMouse.pressed) ? 2 : 0

                                                    SlabIcon {{
                                                        width: 15
                                                        height: 15
                                                        anchors.centerIn: parent
                                                        source: Qt.resolvedUrl(root.btOn ? "../icons/arrow-right-ink.svg" : (root.isDark ? "../icons/arrow-right-ink-chalk.svg" : "../icons/arrow-right-ink.svg"))
                                                    }}
                                                    MouseArea {{
                                                        id: btArrMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        onClicked: root.openBtSubPage()
                                                    }}
                                                }}
                                            }}
                                        }}

                                        Item {{ width: 352; height: 8 }}

                                        Row {{
                                            width: 352
                                            height: 50
                                            spacing: 8

                                            SlabBox {{
                                                width: 172
                                                height: 50
                                                radius: root.rCard
                                                shadowOffset: 2
                                                fillColor: root.nightLightOn ? (nightMouse.containsMouse ? root.lilacOnHoverTint : root.lilacColor) : (nightMouse.containsMouse ? root.lilacOffHoverTint : root.surfaceColor)
                                                borderColor: root.frameColor
                                                borderWidth: root.nightLightOn ? 2 : 1.5
                                                pressed: nightMouse.pressed
                                                hovered: nightMouse.containsMouse

                                                SlabIcon {{
                                                    x: 10
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    width: 18
                                                    height: 18
                                                    source: Qt.resolvedUrl(root.nightLightOn ? "../icons/night-ink.svg" : (root.isDark ? "../icons/night-ink-chalk.svg" : "../icons/night-ink.svg"))
                                                }}
                                                Column {{
                                                    x: 34
                                                    width: 126
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    spacing: 1
                                                    Text {{
                                                        width: 126
                                                        text: "Night Light"
                                                        color: root.nightLightOn ? "#1C1B19" : root.inkColor
                                                        font.family: root.uiFont
                                                        font.pixelSize: 12
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                    Text {{
                                                        width: 126
                                                        text: root.nightLightOn ? "WARM" : "OFF"
                                                        color: root.nightLightOn ? "#1C1B19" : root.mutedInk
                                                        font.family: root.monoFont
                                                        font.pixelSize: 10
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                }}
                                                MouseArea {{
                                                    id: nightMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    onClicked: {{
                                                        if (dispLoader.item) dispLoader.item.toggleNightLight()
                                                    }}
                                                }}
                                            }}

                                            SlabBox {{
                                                width: 172
                                                height: 50
                                                radius: root.rCard
                                                shadowOffset: 2
                                                fillColor: root.dndOn ? (dndMouse.containsMouse ? root.mintOnHoverTint : root.mintColor) : (dndMouse.containsMouse ? root.mintOffHoverTint : root.surfaceColor)
                                                borderColor: root.frameColor
                                                borderWidth: root.dndOn ? 2 : 1.5
                                                pressed: dndMouse.pressed
                                                hovered: dndMouse.containsMouse

                                                SlabIcon {{
                                                    x: 10
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    width: 18
                                                    height: 18
                                                    source: Qt.resolvedUrl(root.dndOn ? "../icons/dnd-ink.svg" : (root.isDark ? "../icons/notif-ink-chalk.svg" : "../icons/notif-ink.svg"))
                                                }}
                                                Column {{
                                                    x: 34
                                                    width: 120
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    spacing: 1
                                                    Text {{
                                                        width: 120
                                                        text: "Focus DND"
                                                        color: root.dndOn ? "#1C1B19" : root.inkColor
                                                        font.family: root.uiFont
                                                        font.pixelSize: 12
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                    Text {{
                                                        width: 120
                                                        text: root.dndOn ? "SILENCED" : "OFF"
                                                        color: root.dndOn ? "#1C1B19" : root.mutedInk
                                                        font.family: root.monoFont
                                                        font.pixelSize: 10
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                }}
                                                MouseArea {{
                                                    id: dndMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    onClicked: {{
                                                        if (dndLoader.item) dndLoader.item.toggleDnd()
                                                    }}
                                                }}
                                            }}
                                        }}

                                        Item {{ width: 352; height: 8 }}

                                        Row {{
                                            width: 352
                                            height: 50
                                            spacing: 8

                                            SlabBox {{
                                                width: 172
                                                height: 50
                                                radius: root.rCard
                                                shadowOffset: 2
                                                fillColor: root.powerMode === "power-saver" ? (pwrModeMouse.containsMouse ? root.mintOnHoverTint : root.mintColor) : (root.powerMode === "performance" ? (pwrModeMouse.containsMouse ? root.coralOnHoverTint : root.coralColor) : (pwrModeMouse.containsMouse ? root.coralOffHoverTint : root.surfaceColor))
                                                borderColor: root.frameColor
                                                borderWidth: (root.powerMode === "power-saver" || root.powerMode === "performance") ? 2 : 1.5
                                                pressed: pwrModeMouse.pressed
                                                hovered: pwrModeMouse.containsMouse

                                                SlabIcon {{
                                                    x: 10
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    width: 18
                                                    height: 18
                                                    source: Qt.resolvedUrl(root.powerMode !== "balanced" ? "../icons/power-mode-ink.svg" : (root.isDark ? "../icons/power-mode-ink-chalk.svg" : "../icons/power-mode-ink.svg"))
                                                }}
                                                Column {{
                                                    x: 34
                                                    width: 126
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    spacing: 1
                                                    Text {{
                                                        width: 126
                                                        text: "Power Mode"
                                                        color: root.powerMode !== "balanced" ? "#1C1B19" : root.inkColor
                                                        font.family: root.uiFont
                                                        font.pixelSize: 12
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                    Text {{
                                                        width: 126
                                                        text: root.powerMode === "power-saver" ? "SAVER" : (root.powerMode === "performance" ? "PERF" : "BALANCED")
                                                        color: (root.powerMode === "power-saver" || root.powerMode === "performance") ? "#1C1B19" : root.mutedInk
                                                        font.family: root.monoFont
                                                        font.pixelSize: 10
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                }}
                                                MouseArea {{
                                                    id: pwrModeMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    onClicked: {{
                                                        if (nbLoader.item) nbLoader.item.cyclePowerMode()
                                                    }}
                                                }}
                                            }}

                                            SlabBox {{
                                                width: 172
                                                height: 50
                                                radius: root.rCard
                                                shadowOffset: 2
                                                fillColor: shotMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                                borderColor: root.frameColor
                                                borderWidth: shotMouse.containsMouse ? 2 : 1.5
                                                pressed: shotMouse.pressed
                                                hovered: shotMouse.containsMouse

                                                SlabIcon {{
                                                    x: 10
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    width: 18
                                                    height: 18
                                                    source: Qt.resolvedUrl((root.isDark ? "../icons/camera-ink-chalk.svg" : "../icons/camera-ink.svg"))
                                                }}
                                                Column {{
                                                    x: 34
                                                    width: 126
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    spacing: 1
                                                    Text {{
                                                        width: 126
                                                        text: "Screenshot"
                                                        color: root.inkColor
                                                        font.family: root.uiFont
                                                        font.pixelSize: 12
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                    Text {{
                                                        width: 126
                                                        text: "Region"
                                                        color: root.mutedInk
                                                        font.family: root.monoFont
                                                        font.pixelSize: 10
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                }}
                                                MouseArea {{
                                                    id: shotMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    onClicked: {{
                                                        root.expanded = false
                                                        root.launchCommand("spectacle -r")
                                                    }}
                                                }}
                                            }}
                                        }}

                                        Item {{ width: 352; height: 10 }}

                                        SlabBox {{
                                            width: 352
                                            height: 76
                                            radius: root.rCard
                                            shadowOffset: 0
                                            fillColor: root.surfaceColor
                                            borderColor: root.frameColor
                                            borderWidth: 1.5

                                            Column {{
                                                x: 13
                                                y: 11
                                                width: 326
                                                height: 54
                                                spacing: 6

                                                Item {{
                                                    width: 326
                                                    height: 24

                                                    SlabIcon {{
                                                        x: 0
                                                        y: 3
                                                        width: 18
                                                        height: 18
                                                        source: Qt.resolvedUrl(root.volumeIconFile())
                                                        MouseArea {{
                                                            anchors.fill: parent
                                                            anchors.margins: -3
                                                            onClicked: {{
                                                                if (volLoader.item) volLoader.item.toggleMute()
                                                            }}
                                                        }}
                                                    }}

                                                    Item {{
                                                        x: 28
                                                        y: 0
                                                        width: 254
                                                        height: 24

                                                        Kirigami.ShadowedRectangle {{
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            width: parent.width
                                                            height: 10
                                                            radius: 5
                                                            shadow.size: 0
                                                            color: root.recessedColor
                                                            border.color: root.frameColor
                                                            border.width: 1.5

                                                            Kirigami.ShadowedRectangle {{
                                                                x: 2
                                                                y: 2
                                                                width: Math.max(4, Math.round((parent.width - 4) * (root.volVal / 100.0)))
                                                                height: 6
                                                                radius: 3
                                                                shadow.size: 0
                                                                color: root.volMuted ? root.disabledInk : root.skyColor
                                                                Behavior on width {{
                                                                    enabled: !volDragMouse.dragging
                                                                    NumberAnimation {{ duration: 130; easing.type: Easing.OutCubic }}
                                                                }}
                                                            }}
                                                        }}

                                                        Kirigami.ShadowedRectangle {{
                                                            width: 14
                                                            height: 18
                                                            radius: 7
                                                            shadow.size: 0
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            x: Math.max(0, Math.min(parent.width - width, Math.round((parent.width - width) * (root.volVal / 100.0))))
                                                            color: root.surfaceColor
                                                            border.color: root.frameColor
                                                            border.width: 2
                                                            Behavior on x {{
                                                                enabled: !volDragMouse.dragging
                                                                NumberAnimation {{ duration: 130; easing.type: Easing.OutCubic }}
                                                            }}
                                                        }}

                                                        MouseArea {{
                                                            id: volDragMouse
                                                            readonly property bool dragging: pressed
                                                            anchors.fill: parent
                                                            onPressed: function(mouse) {{
                                                                if (volLoader.item) volLoader.item.setVolumePercent(Math.round((mouse.x / width) * 100))
                                                            }}
                                                            onPositionChanged: function(mouse) {{
                                                                if (pressed && volLoader.item) volLoader.item.setVolumePercent(Math.round((mouse.x / width) * 100))
                                                            }}
                                                        }}
                                                    }}

                                                    Text {{
                                                        x: 288
                                                        y: 4
                                                        width: 38
                                                        horizontalAlignment: Text.AlignRight
                                                        text: root.volMuted ? "MUTE" : (root.volVal + "%")
                                                        color: root.inkColor
                                                        font.family: root.monoFont
                                                        font.pixelSize: 12
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                }}

                                                Item {{
                                                    width: 326
                                                    height: 24

                                                    SlabIcon {{
                                                        x: 0
                                                        y: 3
                                                        width: 18
                                                        height: 18
                                                        transformOrigin: Item.Center
                                                        source: Qt.resolvedUrl((root.isDark ? "../icons/sun-ink-chalk.svg" : "../icons/sun-ink.svg"))
                                                        rotation: root.brightVal * 1.8
                                                        Behavior on rotation {{
                                                            NumberAnimation {{ duration: 130; easing.type: Easing.OutCubic }}
                                                        }}
                                                    }}

                                                    Item {{
                                                        x: 28
                                                        y: 0
                                                        width: 254
                                                        height: 24

                                                        Kirigami.ShadowedRectangle {{
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            width: parent.width
                                                            height: 10
                                                            radius: 5
                                                            shadow.size: 0
                                                            color: root.recessedColor
                                                            border.color: root.frameColor
                                                            border.width: 1.5

                                                            Kirigami.ShadowedRectangle {{
                                                                x: 2
                                                                y: 2
                                                                width: Math.max(4, Math.round((parent.width - 4) * (root.brightVal / 100.0)))
                                                                height: 6
                                                                radius: 3
                                                                shadow.size: 0
                                                                color: root.brightAvail ? root.yellowColor : root.dividerColor
                                                                Behavior on width {{
                                                                    enabled: !brightDragMouse.dragging
                                                                    NumberAnimation {{ duration: 130; easing.type: Easing.OutCubic }}
                                                                }}
                                                            }}
                                                        }}

                                                        Kirigami.ShadowedRectangle {{
                                                            width: 14
                                                            height: 18
                                                            radius: 7
                                                            shadow.size: 0
                                                            anchors.verticalCenter: parent.verticalCenter
                                                            x: Math.max(0, Math.min(parent.width - width, Math.round((parent.width - width) * (root.brightVal / 100.0))))
                                                            color: root.surfaceColor
                                                            border.color: root.frameColor
                                                            border.width: 2
                                                            Behavior on x {{
                                                                enabled: !brightDragMouse.dragging
                                                                NumberAnimation {{ duration: 130; easing.type: Easing.OutCubic }}
                                                            }}
                                                        }}

                                                        MouseArea {{
                                                            id: brightDragMouse
                                                            readonly property bool dragging: pressed
                                                            anchors.fill: parent
                                                            enabled: root.brightAvail
                                                            onPressed: function(mouse) {{
                                                                if (dispLoader.item) dispLoader.item.setBrightnessPercent(Math.round((mouse.x / width) * 100))
                                                            }}
                                                            onPositionChanged: function(mouse) {{
                                                                if (pressed && dispLoader.item) dispLoader.item.setBrightnessPercent(Math.round((mouse.x / width) * 100))
                                                            }}
                                                        }}
                                                    }}

                                                    Text {{
                                                        x: 288
                                                        y: 4
                                                        width: 38
                                                        horizontalAlignment: Text.AlignRight
                                                        text: root.brightAvail ? (root.brightVal + "%") : "100%"
                                                        color: root.inkColor
                                                        font.family: root.monoFont
                                                        font.pixelSize: 12
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                }}
                                            }}
                                        }}

                                        Item {{ width: 352; height: 10 }}

                                        Item {{
                                            width: 352
                                            height: 36

                                            Row {{
                                                anchors.fill: parent
                                                spacing: 6
                                                opacity: root.powerDrawerOpen ? 0.0 : 1.0
                                                visible: opacity > 0.01
                                                Behavior on opacity {{ NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}

                                                SlabBox {{
                                                    width: 226
                                                    height: 34
                                                    radius: root.rCard
                                                    shadowOffset: 2
                                                    fillColor: root.historyCount > 0 ? root.tintYellow : (smartFootMouse.containsMouse ? root.surfaceColor : root.recessedColor)
                                                    borderColor: root.frameColor
                                                    borderWidth: 1.5
                                                    pressed: smartFootMouse.pressed
                                                    hovered: smartFootMouse.containsMouse

                                                    SlabIcon {{
                                                        x: 10
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        width: 16
                                                        height: 16
                                                        source: Qt.resolvedUrl(root.historyCount > 0 ? "../icons/notif-ink.svg" : (root.isDark ? (root.volHeadphones ? "../icons/headphones-ink-chalk.svg" : "../icons/speaker-ink-chalk.svg") : (root.volHeadphones ? "../icons/headphones-ink.svg" : "../icons/speaker-ink.svg")))
                                                    }}
                                                    Text {{
                                                        x: 32
                                                        width: 184
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        text: root.historyCount > 0 ? (root.historyCount + " unread · Open Inbox") : root.audioSinkLabel
                                                        color: root.historyCount > 0 ? root.cInkOnAccent : root.inkColor
                                                        font.family: root.uiFont
                                                        font.pixelSize: 12
                                                        font.weight: Font.DemiBold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                        elide: Text.ElideRight
                                                    }}
                                                    MouseArea {{
                                                        id: smartFootMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        onClicked: {{
                                                            if (root.historyCount > 0) {{
                                                                root.subPage = 1
                                                            }} else {{
                                                                root.launchCommand("systemsettings kcm_pulseaudio")
                                                                root.expanded = false
                                                            }}
                                                        }}
                                                    }}
                                                }}

                                                SlabBox {{
                                                    width: 36
                                                    height: 36
                                                    radius: root.rCard
                                                    shadowOffset: 2
                                                    fillColor: settingsBtnMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                                    borderColor: root.frameColor
                                                    borderWidth: 2
                                                    pressed: settingsBtnMouse.pressed
                                                    hovered: settingsBtnMouse.containsMouse

                                                    SlabIcon {{
                                                        width: 16
                                                        height: 16
                                                        anchors.centerIn: parent
                                                        source: Qt.resolvedUrl((root.isDark ? "../icons/settings-ink-chalk.svg" : "../icons/settings-ink.svg"))
                                                    }}
                                                    MouseArea {{
                                                        id: settingsBtnMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        onClicked: {{
                                                            root.launchCommand("systemsettings")
                                                            root.expanded = false
                                                        }}
                                                    }}
                                                }}

                                                SlabBox {{
                                                    width: 36
                                                    height: 36
                                                    radius: root.rCard
                                                    shadowOffset: 2
                                                    fillColor: footLockMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                                    borderColor: root.frameColor
                                                    borderWidth: 2
                                                    pressed: footLockMouse.pressed
                                                    hovered: footLockMouse.containsMouse

                                                    SlabIcon {{
                                                        width: 16
                                                        height: 16
                                                        anchors.centerIn: parent
                                                        source: Qt.resolvedUrl(root.isDark ? "../icons/lock-ink-chalk.svg" : "../icons/lock-ink.svg")
                                                    }}
                                                    MouseArea {{
                                                        id: footLockMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        onClicked: {{
                                                            if (sessLoader.item) sessLoader.item.lockScreen()
                                                            root.expanded = false
                                                        }}
                                                    }}
                                                }}

                                                SlabBox {{
                                                    width: 36
                                                    height: 36
                                                    radius: root.rCard
                                                    shadowOffset: 2
                                                    fillColor: footPowMouse.pressed ? root.dangerPressColor : (footPowMouse.containsMouse ? root.dangerLightTint : root.dangerColor)
                                                    borderColor: root.frameColor
                                                    borderWidth: 2
                                                    pressed: footPowMouse.pressed
                                                    hovered: footPowMouse.containsMouse

                                                    SlabIcon {{
                                                        width: 16
                                                        height: 16
                                                        anchors.centerIn: parent
                                                        source: Qt.resolvedUrl("../icons/power-ink.svg")
                                                    }}
                                                    MouseArea {{
                                                        id: footPowMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        onClicked: root.powerDrawerOpen = true
                                                    }}
                                                }}
                                            }}

                                            Row {{
                                                anchors.fill: parent
                                                spacing: 6
                                                opacity: root.powerDrawerOpen ? 1.0 : 0.0
                                                visible: opacity > 0.01
                                                Behavior on opacity {{ NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}

                                                Repeater {{
                                                    model: [
                                                        {{ key: "sleep", w: 96, icon: "../icons/night-ink.svg", label: "Sleep", danger: false }},
                                                        {{ key: "reboot", w: 100, icon: "../icons/reboot-ink.svg", label: "Restart", danger: false }},
                                                        {{ key: "off", w: 108, icon: "../icons/power-ink.svg", label: "Power Off", danger: true }}
                                                    ]
                                                    SlabBox {{
                                                        width: modelData.w
                                                        height: 36
                                                        radius: root.rCard
                                                        shadowOffset: 2
                                                        fillColor: modelData.danger ? (pwrActMouse.pressed ? root.dangerPressColor : (pwrActMouse.containsMouse ? root.dangerLightTint : root.dangerColor)) : (pwrActMouse.containsMouse ? root.selectionSoft : root.surfaceColor)
                                                        borderColor: root.frameColor
                                                        borderWidth: 2
                                                        pressed: pwrActMouse.pressed
                                                        hovered: pwrActMouse.containsMouse

                                                        Row {{
                                                            anchors.centerIn: parent
                                                            spacing: 4
                                                            SlabIcon {{
                                                                width: 13
                                                                height: 13
                                                                anchors.verticalCenter: parent.verticalCenter
                                                                source: Qt.resolvedUrl(modelData.danger ? modelData.icon : (root.isDark ? String(modelData.icon).replace("-ink.svg", "-ink-chalk.svg") : modelData.icon))
                                                            }}
                                                            Text {{
                                                                anchors.verticalCenter: parent.verticalCenter
                                                                text: modelData.label
                                                                color: modelData.danger ? root.cInkOnAccent : root.inkColor
                                                                font.family: root.uiFont
                                                                font.pixelSize: 11
                                                                font.weight: Font.Bold
                                                                font.hintingPreference: Font.PreferDefaultHinting
                                                                renderType: Text.NativeRendering
                                                            }}
                                                        }}
                                                        MouseArea {{
                                                            id: pwrActMouse
                                                            anchors.fill: parent
                                                            hoverEnabled: true
                                                            onClicked: {{
                                                                if (!sessLoader.item) return
                                                                if (modelData.key === "sleep") sessLoader.item.suspendSystem()
                                                                else if (modelData.key === "reboot") sessLoader.item.rebootSystem()
                                                                else if (modelData.key === "off") sessLoader.item.shutdownSystem()
                                                                root.expanded = false
                                                            }}
                                                        }}
                                                    }}
                                                }}

                                                SlabBox {{
                                                    width: 30
                                                    height: 36
                                                    radius: root.rCard
                                                    shadowOffset: 2
                                                    fillColor: pwrCloseMouse.containsMouse ? root.dangerColor : root.recessedColor
                                                    borderColor: root.frameColor
                                                    borderWidth: 2
                                                    pressed: pwrCloseMouse.pressed
                                                    hovered: pwrCloseMouse.containsMouse

                                                    SlabIcon {{
                                                        width: 14
                                                        height: 14
                                                        anchors.centerIn: parent
                                                        source: Qt.resolvedUrl((!root.isDark || pwrCloseMouse.containsMouse || pwrCloseMouse.pressed) ? "../icons/close-ink.svg" : "../icons/close-ink-chalk.svg")
                                                    }}
                                                    MouseArea {{
                                                        id: pwrCloseMouse
                                                        anchors.fill: parent
                                                        hoverEnabled: true
                                                        onClicked: root.powerDrawerOpen = false
                                                    }}
                                                }}
                                            }}
                                        }}
                                    }}
                                }}

                                Item {{
                                    width: 352
                                    height: 308
                                    opacity: root.subPage === 1 ? 1.0 : 0.0
                                    Behavior on opacity {{
                                        enabled: root.expanded && !root.opening
                                        NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                                    }}

                                    ColumnLayout {{
                                        anchors.fill: parent
                                        spacing: 10

                                        RowLayout {{
                                            Layout.fillWidth: true
                                            Layout.preferredHeight: 30
                                            spacing: 8

                                            Text {{
                                                Layout.fillWidth: true
                                                text: root.historyCount > 0 ? (root.historyCount === 1 ? "1 Alert" : (root.historyCount + " Alerts")) : "No Alerts"
                                                color: root.inkColor
                                                font.family: root.uiFont
                                                font.pixelSize: 12
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}

                                            SlabBox {{
                                                visible: root.updateCount > 0
                                                height: 28
                                                width: Math.max(80, Math.ceil(inboxUpdTxt.implicitWidth) + 22)
                                                radius: root.rCard
                                                shadowOffset: 2
                                                fillColor: inboxUpdMouse.containsMouse ? root.mintOnHoverTint : root.mintColor
                                                borderColor: root.frameColor
                                                borderWidth: 1.5
                                                pressed: inboxUpdMouse.pressed
                                                hovered: inboxUpdMouse.containsMouse
                                                Text {{
                                                    id: inboxUpdTxt
                                                    anchors.centerIn: parent
                                                    text: root.updateCount + " upd"
                                                    color: root.cInkOnAccent
                                                    font.family: root.monoFont
                                                    font.pixelSize: 10
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                                MouseArea {{
                                                    id: inboxUpdMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    onClicked: {{
                                                        root.launchCommand("sh -c 'plasma-discover --mode update >/dev/null 2>&1 &'")
                                                        root.expanded = false
                                                    }}
                                                }}
                                            }}

                                            SlabBox {{
                                                height: 28
                                                width: Math.max(88, Math.ceil(dndPillRow.implicitWidth) + 24)
                                                radius: root.rCard
                                                shadowOffset: 2
                                                fillColor: root.dndOn ? (inboxDndMouse.containsMouse ? root.mintOnHoverTint : root.mintColor) : (inboxDndMouse.containsMouse ? root.mintOffHoverTint : root.surfaceColor)
                                                borderColor: root.frameColor
                                                borderWidth: 1.5
                                                pressed: inboxDndMouse.pressed
                                                hovered: inboxDndMouse.containsMouse
                                                Row {{
                                                    id: dndPillRow
                                                    anchors.centerIn: parent
                                                    spacing: 5
                                                    SlabIcon {{
                                                        width: 14
                                                        height: 14
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        source: Qt.resolvedUrl(root.dndOn ? "../icons/dnd-ink.svg" : (root.isDark ? "../icons/notif-ink-chalk.svg" : "../icons/notif-ink.svg"))
                                                    }}
                                                    Text {{
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        text: root.dndOn ? "Paused" : "Pause"
                                                        color: root.dndOn ? root.cInkOnAccent : root.inkColor
                                                        font.family: root.monoFont
                                                        font.pixelSize: 10
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                }}
                                                MouseArea {{
                                                    id: inboxDndMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    onClicked: {{
                                                        if (dndLoader.item) dndLoader.item.toggleDnd()
                                                    }}
                                                }}
                                            }}

                                            SlabBox {{
                                                height: 28
                                                width: clearTxt.implicitWidth + 18
                                                radius: root.rCard
                                                shadowOffset: root.historyCount > 0 ? 2 : 0
                                                fillColor: root.historyCount > 0 ? (clearAllMouse.containsMouse ? root.coralColor : root.surfaceColor) : root.recessedColor
                                                borderColor: root.frameColor
                                                borderWidth: 1.5
                                                pressed: clearAllMouse.pressed
                                                hovered: clearAllMouse.containsMouse
                                                Text {{
                                                    id: clearTxt
                                                    anchors.centerIn: parent
                                                    text: "Clear All"
                                                    color: (root.historyCount > 0 && clearAllMouse.containsMouse) ? root.cInkOnAccent : (root.historyCount > 0 ? root.inkColor : root.mutedInk)
                                                    font.family: root.monoFont
                                                    font.pixelSize: 10
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                                MouseArea {{
                                                    id: clearAllMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    enabled: root.historyCount > 0
                                                    onClicked: root.clearAllHistory()
                                                }}
                                            }}
                                        }}

                                        ListView {{
                                            id: inboxListView
                                            Layout.fillWidth: true
                                            Layout.fillHeight: true
                                            clip: true
                                            cacheBuffer: 160
                                            spacing: 8
                                            model: notifHistoryModel

                                            delegate: Item {{
                                                id: notifCardWrap
                                                readonly property int notifRowIndex: index
                                                readonly property var actNames: model.actionNames || []
                                                readonly property var actLabels: model.actionLabels || []
                                                readonly property string cleanBody: root.stripHtml(model.body)
                                                readonly property string cleanSummary: root.stripHtml(model.summary) || String(model.applicationName || "Notification")
                                                width: inboxListView.width
                                                height: notifCol.implicitHeight + 22

                                                Kirigami.ShadowedRectangle {{
                                                    x: 4
                                                    y: 4
                                                    width: parent.width - 4
                                                    height: parent.height - 4
                                                    radius: root.rCard
                                                    shadow.size: 0
                                                    color: root.shadowHardColor
                                                }}

                                                Kirigami.ShadowedRectangle {{
                                                    x: 2
                                                    y: 2
                                                    width: parent.width - 4
                                                    height: parent.height - 4
                                                    radius: root.rCard
                                                    shadow.size: 0
                                                    color: root.surfaceColor
                                                    border.color: root.frameColor
                                                    border.width: 2

                                                    MouseArea {{
                                                        anchors.fill: parent
                                                        onClicked: {{
                                                            if (Boolean(model.hasDefaultAction)) {{
                                                                root.invokeNotifDefaultAt(notifCardWrap.notifRowIndex)
                                                            }}
                                                        }}
                                                    }}

                                                    ColumnLayout {{
                                                        id: notifCol
                                                        anchors.left: parent.left
                                                        anchors.right: parent.right
                                                        anchors.top: parent.top
                                                        anchors.margins: 10
                                                        spacing: 4

                                                        RowLayout {{
                                                            Layout.fillWidth: true
                                                            spacing: 6

                                                            Kirigami.Icon {{
                                                                width: 16
                                                                height: 16
                                                                smooth: true
                                                                source: model.applicationIconName || model.iconName || "preferences-desktop-notification"
                                                            }}

                                                            Text {{
                                                                Layout.fillWidth: true
                                                                text: String(model.applicationName || "System")
                                                                color: root.inkColor
                                                                font.family: root.uiFont
                                                                font.pixelSize: 12
                                                                font.weight: Font.Bold
                                                                font.hintingPreference: Font.PreferDefaultHinting
                                                                renderType: Text.NativeRendering
                                                                elide: Text.ElideRight
                                                            }}

                                                            Text {{
                                                                text: root.formatTimeAgo(model.updated || model.created, root.inboxTick)
                                                                color: root.mutedInk
                                                                font.family: root.monoFont
                                                                font.pixelSize: 10
                                                                font.weight: Font.Medium
                                                                font.hintingPreference: Font.PreferDefaultHinting
                                                                renderType: Text.NativeRendering
                                                            }}

                                                            SlabBox {{
                                                                width: 22
                                                                height: 22
                                                                radius: 6
                                                                shadowOffset: 2
                                                                fillColor: nCloseMouse.containsMouse ? root.coralColor : root.recessedColor
                                                                borderColor: root.frameColor
                                                                borderWidth: 1.5
                                                                pressed: nCloseMouse.pressed
                                                                hovered: nCloseMouse.containsMouse
                                                                SlabIcon {{
                                                                    width: 12
                                                                    height: 12
                                                                    anchors.centerIn: parent
                                                                    source: Qt.resolvedUrl((!root.isDark || nCloseMouse.containsMouse || nCloseMouse.pressed) ? "../icons/close-ink.svg" : "../icons/close-ink-chalk.svg")
                                                                }}
                                                                MouseArea {{
                                                                    id: nCloseMouse
                                                                    anchors.fill: parent
                                                                    hoverEnabled: true
                                                                    onClicked: root.dismissNotifAt(notifCardWrap.notifRowIndex)
                                                                }}
                                                            }}
                                                        }}

                                                        Text {{
                                                            Layout.fillWidth: true
                                                            text: notifCardWrap.cleanSummary
                                                            color: root.inkColor
                                                            font.family: root.uiFont
                                                            font.pixelSize: 12
                                                            font.weight: Font.Bold
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                            elide: Text.ElideRight
                                                        }}

                                                        Text {{
                                                            visible: notifCardWrap.cleanBody.length > 0
                                                            Layout.fillWidth: true
                                                            text: notifCardWrap.cleanBody
                                                            color: root.mutedInk
                                                            font.family: root.uiFont
                                                            font.pixelSize: 11
                                                            font.weight: Font.Medium
                                                            font.hintingPreference: Font.PreferDefaultHinting
                                                            renderType: Text.NativeRendering
                                                            wrapMode: Text.Wrap
                                                            maximumLineCount: 3
                                                            elide: Text.ElideRight
                                                            textFormat: Text.PlainText
                                                        }}

                                                        Flow {{
                                                            visible: notifCardWrap.actLabels.length > 0
                                                            Layout.fillWidth: true
                                                            spacing: 6
                                                            Repeater {{
                                                                model: notifCardWrap.actLabels.length
                                                                SlabBox {{
                                                                    height: 24
                                                                    width: actBtnTxt.implicitWidth + 14
                                                                    radius: root.rCard
                                                                    shadowOffset: 2
                                                                    fillColor: actBtnMouse.containsMouse ? root.selectionSoft : root.recessedColor
                                                                    borderColor: root.frameColor
                                                                    borderWidth: 1.5
                                                                    pressed: actBtnMouse.pressed
                                                                    hovered: actBtnMouse.containsMouse
                                                                    Text {{
                                                                        id: actBtnTxt
                                                                        anchors.centerIn: parent
                                                                        text: String(notifCardWrap.actLabels[index] || "")
                                                                        color: root.inkColor
                                                                        font.family: root.monoFont
                                                                        font.pixelSize: 10
                                                                        font.weight: Font.Bold
                                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                                        renderType: Text.NativeRendering
                                                                    }}
                                                                    MouseArea {{
                                                                        id: actBtnMouse
                                                                        anchors.fill: parent
                                                                        hoverEnabled: true
                                                                        onClicked: {{
                                                                            if (index < notifCardWrap.actNames.length) {{
                                                                                root.invokeNotifActionAt(notifCardWrap.notifRowIndex, String(notifCardWrap.actNames[index]))
                                                                            }}
                                                                        }}
                                                                    }}
                                                                }}
                                                            }}
                                                        }}
                                                    }}
                                                }}
                                            }}

                                            Kirigami.ShadowedRectangle {{
                                                visible: inboxListView.count === 0
                                                anchors.centerIn: parent
                                                width: parent.width
                                                height: 156
                                                radius: root.rCard
                                                shadow.size: 0
                                                color: root.recessedColor
                                                border.color: root.dividerColor
                                                border.width: 1.5

                                                Column {{
                                                    anchors.centerIn: parent
                                                    spacing: 6
                                                    SlabIcon {{
                                                        width: 28
                                                        height: 28
                                                        anchors.horizontalCenter: parent.horizontalCenter
                                                        source: Qt.resolvedUrl((root.isDark ? "../icons/inbox-ok-ink-chalk.svg" : "../icons/inbox-ok-ink.svg"))
                                                    }}
                                                    Text {{
                                                        anchors.horizontalCenter: parent.horizontalCenter
                                                        text: "All caught up"
                                                        color: root.inkColor
                                                        font.family: root.uiFont
                                                        font.pixelSize: 13
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                    Text {{
                                                        anchors.horizontalCenter: parent.horizontalCenter
                                                        text: "Notifications and missed alerts appear here"
                                                        color: root.mutedInk
                                                        font.family: root.uiFont
                                                        font.pixelSize: 11
                                                        font.weight: Font.Medium
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                }}
                                            }}
                                        }}
                                    }}
                                }}
                                }}
                            }}
                        }}
                    }}
                }}

                Item {{
                    width: deckAnimWrap.width
                    height: deckAnimWrap.height
                    opacity: root.subPage === 2 ? 1.0 : 0.0
                    Behavior on opacity {{
                        enabled: root.expanded && !root.opening
                        NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                    }}

                    ColumnLayout {{
                        anchors.fill: parent
                        spacing: 10

                        RowLayout {{
                            Layout.fillWidth: true
                            Layout.preferredHeight: 32
                            spacing: 8

                            SlabBox {{
                                width: 30
                                height: 30
                                radius: root.rCard
                                shadowOffset: 2
                                fillColor: wBackMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                borderColor: root.frameColor
                                borderWidth: 2
                                pressed: wBackMouse.pressed
                                hovered: wBackMouse.containsMouse
                                SlabIcon {{
                                    width: 16
                                    height: 16
                                    anchors.centerIn: parent
                                    source: Qt.resolvedUrl((root.isDark ? "../icons/arrow-left-ink-chalk.svg" : "../icons/arrow-left-ink.svg"))
                                }}
                                MouseArea {{
                                    id: wBackMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: root.subPage = 0
                                }}
                            }}

                            Text {{
                                Layout.fillWidth: true
                                text: "Wi-Fi Networks"
                                color: root.inkColor
                                font.family: root.uiFont
                                font.pixelSize: 14
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}

                            SlabBox {{
                                width: 30
                                height: 30
                                radius: root.rCard
                                shadowOffset: 2
                                fillColor: wScanMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                borderColor: root.frameColor
                                borderWidth: 2
                                pressed: wScanMouse.pressed
                                hovered: wScanMouse.containsMouse
                                SlabIcon {{
                                    width: 16
                                    height: 16
                                    anchors.centerIn: parent
                                    source: Qt.resolvedUrl((root.isDark ? "../icons/refresh-ink-chalk.svg" : "../icons/refresh-ink.svg"))
                                }}
                                MouseArea {{
                                    id: wScanMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: {{
                                        if (nbLoader.item) nbLoader.item.loadWifi(true)
                                    }}
                                }}
                            }}

                            Item {{
                                width: 52
                                height: 28
                                Layout.alignment: Qt.AlignVCenter

                                Kirigami.ShadowedRectangle {{
                                    x: (parent.width - width) / 2
                                    y: (parent.height - height) / 2 + (wToggleMouse.pressed ? 1 : (wToggleMouse.containsMouse ? -1 : 0))
                                    visible: root.wifiAvailable
                                    width: 52
                                    height: 24
                                    radius: 12
                                    shadow.size: 0
                                    color: root.wifiOn ? (wToggleMouse.containsMouse ? root.yellowHoverTint : root.yellowColor) : (wToggleMouse.containsMouse ? root.selectionSoft : "#E6DFD3")
                                    border.color: root.frameColor
                                    border.width: 2
                                    Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                    Behavior on y {{ NumberAnimation {{ duration: 130; easing.type: Easing.OutCubic }} }}
                                    Kirigami.ShadowedRectangle {{
                                        x: root.wifiOn ? 31 : 3
                                        y: 3
                                        width: 18
                                        height: 18
                                        radius: 9
                                        shadow.size: 0
                                        color: root.surfaceColor
                                        border.color: root.frameColor
                                        border.width: 1.5
                                        Behavior on x {{ NumberAnimation {{ duration: 140; easing.type: Easing.OutCubic }} }}
                                    }}
                                }}
                                Text {{
                                    visible: !root.wifiAvailable
                                    anchors.centerIn: parent
                                    text: "N/A"
                                    color: root.mutedInk
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                                MouseArea {{
                                    id: wToggleMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    enabled: root.wifiAvailable
                                    onClicked: {{
                                        if (nbLoader.item) nbLoader.item.toggleWifi()
                                    }}
                                }}
                            }}
                        }}

                        Text {{
                            Layout.fillWidth: true
                            Layout.preferredHeight: visible ? 15 : 0
                            visible: wifiListView.count > 0 && nbLoader.item !== null && nbLoader.item.wifiBusy
                            text: "Scanning Wi-Fi networks..."
                            color: root.mutedInk
                            font.family: root.monoFont
                            font.pixelSize: 10
                            font.weight: Font.Medium
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                            elide: Text.ElideRight
                        }}

                        Text {{
                            Layout.fillWidth: true
                            Layout.preferredHeight: visible ? 16 : 0
                            visible: nbLoader.item !== null && nbLoader.item.actionError.length > 0
                            text: nbLoader.item ? nbLoader.item.actionError : ""
                            color: root.errorColor
                            font.family: root.monoFont
                            font.pixelSize: 10
                            font.weight: Font.Bold
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                            elide: Text.ElideRight
                        }}

                        ListView {{
                            id: wifiListView
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            cacheBuffer: 120
                            spacing: 8
                            model: nbLoader.item ? nbLoader.item.wifiNetworks : []

                            delegate: Item {{
                                id: wifiRow
                                readonly property string transKind: nbLoader.item !== null ? nbLoader.item.transitionKind("wifi:" + String(modelData.ssid)) : ""
                                width: wifiListView.width
                                height: 52

                                Kirigami.ShadowedRectangle {{
                                    x: 2
                                    y: 2
                                    width: parent.width - 4
                                    height: 48
                                    radius: root.rCard
                                    shadow.size: 0
                                    color: modelData.in_use ? root.yellowColor : root.surfaceColor
                                    border.color: root.frameColor
                                    border.width: 2

                                ColumnLayout {{
                                    anchors.fill: parent
                                    anchors.margins: 8
                                    spacing: 6

                                    RowLayout {{
                                        Layout.fillWidth: true
                                        spacing: 8
                                        SlabIcon {{
                                            width: 18
                                            height: 18
                                            source: Qt.resolvedUrl(root.wifiSignalIcon(modelData.signal, modelData.in_use))
                                        }}
                                        ColumnLayout {{
                                            Layout.fillWidth: true
                                            Layout.minimumWidth: 0
                                            spacing: 0
                                            RowLayout {{
                                                spacing: 4
                                                Text {{
                                                    Layout.maximumWidth: 180
                                                    text: String(modelData.ssid)
                                                    color: modelData.in_use ? root.cInkOnAccent : root.inkColor
                                                    font.family: root.uiFont
                                                    font.pixelSize: 12
                                                    font.weight: Font.DemiBold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                    elide: Text.ElideRight
                                                }}
                                                SlabIcon {{
                                                    visible: Boolean(modelData.secured)
                                                    width: 14
                                                    height: 14
                                                    source: Qt.resolvedUrl((root.isDark ? "../icons/lock-ink-chalk.svg" : "../icons/lock-ink.svg"))
                                                }}
                                            }}
                                            Text {{
                                                text: wifiRow.transKind === "connecting" ? "Connecting..." : (wifiRow.transKind === "disconnecting" ? "Disconnecting..." : (modelData.in_use ? ("Connected · " + modelData.signal + "%") : (String(modelData.security) + " · " + modelData.signal + "%")))
                                                color: modelData.in_use ? root.cInkOnAccent : root.mutedInk
                                                font.family: root.monoFont
                                                font.pixelSize: 10
                                                font.weight: modelData.in_use ? Font.Bold : Font.Medium
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                        }}

                                        Item {{ Layout.fillWidth: true }}

                                        Item {{
                                            implicitWidth: Math.max(120, Math.ceil(wActLbl.implicitWidth) + 28)
                                            width: Math.max(120, Math.ceil(wActLbl.implicitWidth) + 28)
                                            Layout.minimumWidth: Math.max(120, Math.ceil(wActLbl.implicitWidth) + 28)
                                            Layout.preferredWidth: Math.max(120, Math.ceil(wActLbl.implicitWidth) + 28)
                                            height: 28
                                            SlabBox {{
                                                anchors.fill: parent
                                                radius: root.rCard
                                                shadowOffset: 2
                                                fillColor: wifiRow.transKind !== "" ? root.recessedColor : (modelData.in_use ? (wActMouse.containsMouse ? root.selectionSoft : root.surfaceColor) : (wActMouse.containsMouse ? root.yellowHoverTint : root.yellowColor))
                                                borderColor: root.frameColor
                                                borderWidth: 1.5
                                                pressed: wActMouse.pressed
                                                hovered: wActMouse.containsMouse
                                                Text {{
                                                    id: wActLbl
                                                    width: Math.ceil(implicitWidth)
                                                    horizontalAlignment: Text.AlignHCenter
                                                    anchors.centerIn: parent
                                                    text: wifiRow.transKind === "connecting" ? "Connecting..." : (wifiRow.transKind === "disconnecting" ? "Disconnecting..." : (modelData.in_use ? "Disconnect" : "Connect"))
                                                    color: wifiRow.transKind !== "" ? root.mutedInk : (modelData.in_use ? root.inkColor : root.cInkOnAccent)
                                                    font.family: root.monoFont
                                                    font.pixelSize: 10
                                                    font.weight: Font.Bold
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                }}
                                                MouseArea {{
                                                    id: wActMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    enabled: wifiRow.transKind === ""
                                                    onClicked: {{
                                                        if (!nbLoader.item) return
                                                        if (modelData.in_use) {{
                                                            nbLoader.item.disconnectWifi(modelData.ssid)
                                                        }} else {{
                                                            nbLoader.item.connectWifi(modelData.ssid, Boolean(modelData.secured))
                                                        }}
                                                    }}
                                                }}
                                            }}
                                        }}
                                    }}
                                }}
                                }}
                            }}

                            Kirigami.ShadowedRectangle {{
                                visible: wifiListView.count === 0
                                anchors.centerIn: parent
                                width: parent.width
                                height: 76
                                radius: root.rCard
                                shadow.size: 0
                                color: root.recessedColor
                                border.color: root.dividerColor
                                border.width: 1.5
                                Text {{
                                    anchors.centerIn: parent
                                    text: !root.wifiAvailable ? "No Wi-Fi adapter found" : (root.wifiOn ? (nbLoader.item && nbLoader.item.wifiBusy ? "Scanning Wi-Fi networks..." : "No Wi-Fi networks found") : "Wi-Fi is turned off")
                                    color: root.mutedInk
                                    font.family: root.monoFont
                                    font.pixelSize: 11
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                            }}
                        }}

                        SlabBox {{
                            Layout.fillWidth: true
                            Layout.preferredHeight: 34
                            radius: root.rCard
                            shadowOffset: 2
                            fillColor: moreWifiMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                            borderColor: root.frameColor
                            borderWidth: 2
                            pressed: moreWifiMouse.pressed
                            hovered: moreWifiMouse.containsMouse
                            Text {{
                                anchors.centerIn: parent
                                text: "More Wi-Fi Settings"
                                color: root.inkColor
                                font.family: root.uiFont
                                font.pixelSize: 11
                                font.weight: Font.DemiBold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}
                            MouseArea {{
                                id: moreWifiMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                onClicked: {{
                                    root.launchCommand("systemsettings kcm_networkmanagement")
                                    root.expanded = false
                                }}
                            }}
                        }}
                    }}
                }}

                Item {{
                    width: deckAnimWrap.width
                    height: deckAnimWrap.height
                    opacity: root.subPage === 3 ? 1.0 : 0.0
                    Behavior on opacity {{
                        enabled: root.expanded && !root.opening
                        NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                    }}

                    ColumnLayout {{
                        anchors.fill: parent
                        spacing: 10

                        RowLayout {{
                            Layout.fillWidth: true
                            Layout.preferredHeight: 32
                            spacing: 8

                            SlabBox {{
                                width: 30
                                height: 30
                                radius: root.rCard
                                shadowOffset: 2
                                fillColor: bBackMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                borderColor: root.frameColor
                                borderWidth: 2
                                pressed: bBackMouse.pressed
                                hovered: bBackMouse.containsMouse
                                SlabIcon {{
                                    width: 16
                                    height: 16
                                    anchors.centerIn: parent
                                    source: Qt.resolvedUrl((root.isDark ? "../icons/arrow-left-ink-chalk.svg" : "../icons/arrow-left-ink.svg"))
                                }}
                                MouseArea {{
                                    id: bBackMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: {{
                                        root.subPage = 0
                                        if (nbLoader.item) nbLoader.item.stopBtScan()
                                    }}
                                }}
                            }}

                            Text {{
                                Layout.fillWidth: true
                                text: "Bluetooth Devices"
                                color: root.inkColor
                                font.family: root.uiFont
                                font.pixelSize: 14
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}

                            SlabBox {{
                                width: 30
                                height: 30
                                radius: root.rCard
                                shadowOffset: 2
                                fillColor: bScanMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                borderColor: root.frameColor
                                borderWidth: 2
                                pressed: bScanMouse.pressed
                                hovered: bScanMouse.containsMouse
                                SlabIcon {{
                                    width: 16
                                    height: 16
                                    anchors.centerIn: parent
                                    source: Qt.resolvedUrl((root.isDark ? "../icons/refresh-ink-chalk.svg" : "../icons/refresh-ink.svg"))
                                }}
                                MouseArea {{
                                    id: bScanMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: {{
                                        if (nbLoader.item) nbLoader.item.loadBt(true)
                                    }}
                                }}
                            }}

                            Item {{
                                width: 52
                                height: 28
                                Layout.alignment: Qt.AlignVCenter

                                Kirigami.ShadowedRectangle {{
                                    x: (parent.width - width) / 2
                                    y: (parent.height - height) / 2 + (bToggleMouse.pressed ? 1 : (bToggleMouse.containsMouse ? -1 : 0))
                                    visible: root.btAvailable
                                    width: 52
                                    height: 24
                                    radius: 12
                                    shadow.size: 0
                                    color: root.btOn ? (bToggleMouse.containsMouse ? root.btOnHoverTint : root.skyColor) : (bToggleMouse.containsMouse ? root.btOffHoverTint : "#E6DFD3")
                                    border.color: root.frameColor
                                    border.width: 2
                                    Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}
                                    Behavior on y {{ NumberAnimation {{ duration: 130; easing.type: Easing.OutCubic }} }}
                                    Kirigami.ShadowedRectangle {{
                                        x: root.btOn ? 31 : 3
                                        y: 3
                                        width: 18
                                        height: 18
                                        radius: 9
                                        shadow.size: 0
                                        color: root.surfaceColor
                                        border.color: root.frameColor
                                        border.width: 1.5
                                        Behavior on x {{ NumberAnimation {{ duration: 140; easing.type: Easing.OutCubic }} }}
                                    }}
                                }}
                                Text {{
                                    visible: !root.btAvailable
                                    anchors.centerIn: parent
                                    text: "N/A"
                                    color: root.mutedInk
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                                MouseArea {{
                                    id: bToggleMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    enabled: root.btAvailable
                                    onClicked: {{
                                        if (nbLoader.item) nbLoader.item.toggleBt()
                                    }}
                                }}
                            }}
                        }}

                        Text {{
                            Layout.fillWidth: true
                            Layout.preferredHeight: visible ? 15 : 0
                            visible: btListView.count > 0 && nbLoader.item !== null && nbLoader.item.btBusy
                            text: "Scanning Bluetooth devices..."
                            color: root.mutedInk
                            font.family: root.monoFont
                            font.pixelSize: 10
                            font.weight: Font.Medium
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                            elide: Text.ElideRight
                        }}

                        Text {{
                            Layout.fillWidth: true
                            Layout.preferredHeight: visible ? 16 : 0
                            visible: nbLoader.item !== null && nbLoader.item.actionError.length > 0
                            text: nbLoader.item ? nbLoader.item.actionError : ""
                            color: root.errorColor
                            font.family: root.monoFont
                            font.pixelSize: 10
                            font.weight: Font.Bold
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                            elide: Text.ElideRight
                        }}

                        ListView {{
                            id: btListView
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            cacheBuffer: 120
                            spacing: 8
                            model: nbLoader.item ? nbLoader.item.btDevices : []

                            delegate: Item {{
                                id: btRow
                                readonly property string transKind: nbLoader.item !== null ? nbLoader.item.transitionKind("bt:" + String(modelData.mac)) : ""
                                width: btListView.width
                                height: 52

                                Kirigami.ShadowedRectangle {{
                                    x: 2
                                    y: 2
                                    width: parent.width - 4
                                    height: 48
                                    radius: root.rCard
                                    shadow.size: 0
                                    color: modelData.connected ? root.tintMint : root.surfaceColor
                                    border.color: root.frameColor
                                    border.width: 2

                                RowLayout {{
                                    anchors.fill: parent
                                    anchors.margins: 8
                                    spacing: 8
                                    SlabIcon {{
                                        width: 18
                                        height: 18
                                        source: Qt.resolvedUrl(modelData.connected ? String(root.btKindIcon(modelData.kind)).replace("-chalk", "") : root.btKindIcon(modelData.kind))
                                    }}
                                    ColumnLayout {{
                                        Layout.fillWidth: true
                                        Layout.minimumWidth: 0
                                        spacing: 0
                                        Text {{
                                            Layout.fillWidth: true
                                            text: String(modelData.name)
                                            color: modelData.connected ? root.cInkOnAccent : root.inkColor
                                            font.family: root.uiFont
                                            font.pixelSize: 12
                                            font.weight: Font.DemiBold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            elide: Text.ElideRight
                                        }}
                                        Text {{
                                            text: btRow.transKind === "connecting" ? "Connecting..." : (btRow.transKind === "disconnecting" ? "Disconnecting..." : (modelData.connected ? "Connected" : (modelData.paired ? "Paired" : "Available")))
                                            color: modelData.connected ? root.cInkOnAccent : root.mutedInk
                                            font.family: root.monoFont
                                            font.pixelSize: 10
                                            font.weight: modelData.connected ? Font.Bold : Font.Medium
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}
                                    }}
                                    Item {{ Layout.fillWidth: true }}
                                    Item {{
                                        implicitWidth: Math.max(120, Math.ceil(btActLbl.implicitWidth) + 28)
                                        width: Math.max(120, Math.ceil(btActLbl.implicitWidth) + 28)
                                        Layout.minimumWidth: Math.max(120, Math.ceil(btActLbl.implicitWidth) + 28)
                                        Layout.preferredWidth: Math.max(120, Math.ceil(btActLbl.implicitWidth) + 28)
                                        height: 28
                                        SlabBox {{
                                            anchors.fill: parent
                                            radius: root.rCard
                                            shadowOffset: 2
                                            fillColor: btRow.transKind !== "" ? root.recessedColor : (modelData.connected ? (btActMouse.containsMouse ? root.selectionSoft : root.surfaceColor) : (btActMouse.containsMouse ? root.btOffHoverTint : root.yellowColor))
                                            borderColor: root.frameColor
                                            borderWidth: 1.5
                                            pressed: btActMouse.pressed
                                            hovered: btActMouse.containsMouse
                                            Text {{
                                                id: btActLbl
                                                width: Math.ceil(implicitWidth)
                                                horizontalAlignment: Text.AlignHCenter
                                                anchors.centerIn: parent
                                                text: btRow.transKind === "connecting" ? "Connecting..." : (btRow.transKind === "disconnecting" ? "Disconnecting..." : (modelData.connected ? "Disconnect" : "Connect"))
                                                color: btRow.transKind !== "" ? root.mutedInk : (modelData.connected ? root.inkColor : (btActMouse.containsMouse && root.isDark ? root.inkColor : root.cInkOnAccent))
                                                font.family: root.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            MouseArea {{
                                                id: btActMouse
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                enabled: btRow.transKind === ""
                                                onClicked: {{
                                                    if (!nbLoader.item) return
                                                    if (modelData.connected) nbLoader.item.disconnectBt(modelData.mac)
                                                    else nbLoader.item.connectBt(modelData.mac)
                                                }}
                                            }}
                                        }}
                                    }}
                                }}
                                }}
                            }}

                            Kirigami.ShadowedRectangle {{
                                visible: btListView.count === 0
                                anchors.centerIn: parent
                                width: parent.width
                                height: 76
                                radius: root.rCard
                                shadow.size: 0
                                color: root.recessedColor
                                border.color: root.dividerColor
                                border.width: 1.5
                                Text {{
                                    anchors.centerIn: parent
                                    text: !root.btAvailable ? "No Bluetooth adapter found" : (root.btOn ? (nbLoader.item && nbLoader.item.btBusy ? "Scanning Bluetooth devices..." : "No Bluetooth devices found") : "Bluetooth is turned off")
                                    color: root.mutedInk
                                    font.family: root.monoFont
                                    font.pixelSize: 11
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                            }}
                        }}

                        SlabBox {{
                            Layout.fillWidth: true
                            Layout.preferredHeight: 34
                            radius: root.rCard
                            shadowOffset: 2
                            fillColor: moreBtMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                            borderColor: root.frameColor
                            borderWidth: 2
                            pressed: moreBtMouse.pressed
                            hovered: moreBtMouse.containsMouse
                            Text {{
                                anchors.centerIn: parent
                                text: "More Bluetooth Settings"
                                color: root.inkColor
                                font.family: root.uiFont
                                font.pixelSize: 11
                                font.weight: Font.DemiBold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}
                            MouseArea {{
                                id: moreBtMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                onClicked: {{
                                    root.launchCommand("systemsettings kcm_bluetooth")
                                    root.expanded = false
                                }}
                            }}
                        }}
                    }}
                }}

                Item {{
                    width: deckAnimWrap.width
                    height: deckAnimWrap.height
                    opacity: root.subPage === 4 ? 1.0 : 0.0
                    Behavior on opacity {{
                        enabled: root.expanded && !root.opening
                        NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                    }}

                    ColumnLayout {{
                        anchors.fill: parent
                        spacing: 8

                        RowLayout {{
                            Layout.fillWidth: true
                            Layout.preferredHeight: 32
                            spacing: 10

                            SlabBox {{
                                Layout.alignment: Qt.AlignVCenter
                                width: 30
                                height: 30
                                radius: root.rCard
                                shadowOffset: 2
                                fillColor: wpBackMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                borderColor: root.frameColor
                                borderWidth: 2
                                pressed: wpBackMouse.pressed
                                hovered: wpBackMouse.containsMouse
                                SlabIcon {{
                                    width: 16
                                    height: 16
                                    anchors.centerIn: parent
                                    source: Qt.resolvedUrl((root.isDark ? "../icons/arrow-left-ink-chalk.svg" : "../icons/arrow-left-ink.svg"))
                                }}
                                MouseArea {{
                                    id: wpBackMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: root.subPage = 0
                                }}
                            }}

                            Text {{
                                Layout.fillWidth: true
                                text: "Wallpapers"
                                color: root.inkColor
                                font.family: root.uiFont
                                font.pixelSize: 14
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}

                            SlabBox {{
                                Layout.alignment: Qt.AlignVCenter
                                Layout.preferredWidth: 74
                                Layout.preferredHeight: 30
                                radius: root.rCard
                                shadowOffset: 2
                                fillColor: wpAddMouse.containsMouse ? root.selectionSoft : root.yellowColor
                                borderColor: root.frameColor
                                borderWidth: 2
                                pressed: wpAddMouse.pressed
                                hovered: wpAddMouse.containsMouse

                                Row {{
                                    anchors.centerIn: parent
                                    spacing: 5

                                    SlabIcon {{
                                        width: 14
                                        height: 14
                                        anchors.verticalCenter: parent.verticalCenter
                                        source: Qt.resolvedUrl(wpAddMouse.containsMouse && root.isDark ? "../icons/plus-ink-chalk.svg" : "../icons/plus-ink.svg")
                                    }}

                                    Text {{
                                        anchors.verticalCenter: parent.verticalCenter
                                        text: "Add"
                                        color: wpAddMouse.containsMouse && root.isDark ? root.inkColor : root.cInkOnAccent
                                        font.family: root.uiFont
                                        font.pixelSize: 11
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                }}

                                MouseArea {{
                                    id: wpAddMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: root.addCustomWallpaper()
                                }}
                            }}
                        }}

                        Kirigami.ShadowedRectangle {{
                            visible: root.wallpaperErr.length > 0
                            Layout.fillWidth: true
                            Layout.preferredHeight: visible ? 34 : 0
                            radius: root.rCard
                            shadow.size: 0
                            color: root.tintCoral
                            border.color: root.coralColor
                            border.width: 1.5
                            Text {{
                                anchors.left: parent.left
                                anchors.right: wpErrDismiss.left
                                anchors.verticalCenter: parent.verticalCenter
                                anchors.leftMargin: 10
                                anchors.rightMargin: 6
                                text: root.wallpaperErr
                                color: root.inkColor
                                font.family: root.uiFont
                                font.pixelSize: 11
                                font.weight: Font.DemiBold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                                elide: Text.ElideRight
                            }}
                            SlabBox {{
                                id: wpErrDismiss
                                anchors.right: parent.right
                                anchors.rightMargin: 6
                                anchors.verticalCenter: parent.verticalCenter
                                width: 22
                                height: 22
                                radius: root.rMicro
                                shadowOffset: 2
                                borderWidth: 1.5
                                borderColor: root.coralColor
                                fillColor: wpErrDismissMouse.containsMouse ? root.coralColor : root.surfaceColor
                                pressed: wpErrDismissMouse.pressed
                                hovered: wpErrDismissMouse.containsMouse
                                Text {{
                                    anchors.centerIn: parent
                                    text: "×"
                                    color: wpErrDismissMouse.containsMouse ? root.cInkOnAccent : root.inkColor
                                    font.family: root.uiFont
                                    font.pixelSize: 14
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                                MouseArea {{
                                    id: wpErrDismissMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: root.wallpaperErr = ""
                                }}
                            }}
                        }}

                        RowLayout {{
                            Layout.fillWidth: true
                            Layout.preferredHeight: 32
                            spacing: 8

                            SlabBox {{
                                Layout.preferredWidth: 248
                                Layout.preferredHeight: 32
                                radius: root.rCard
                                shadowOffset: 2
                                fillColor: root.wpShuffleEnabled ? (wpShuffleMouse.containsMouse ? root.yellowHoverTint : root.tintYellow) : (wpShuffleMouse.containsMouse ? root.cHoverNeutral : root.surfaceColor)
                                borderColor: root.frameColor
                                borderWidth: 1.5
                                pressed: wpShuffleMouse.pressed
                                hovered: wpShuffleMouse.containsMouse

                                Row {{
                                    x: 10
                                    anchors.verticalCenter: parent.verticalCenter
                                    spacing: 8

                                    SlabIcon {{
                                        width: 14
                                        height: 14
                                        anchors.verticalCenter: parent.verticalCenter
                                        source: Qt.resolvedUrl(root.wpShuffleEnabled ? "../icons/calendar-ink.svg" : (root.isDark ? "../icons/calendar-ink-chalk.svg" : "../icons/calendar-ink.svg"))
                                    }}

                                    Text {{
                                        anchors.verticalCenter: parent.verticalCenter
                                        text: "Daily Shuffle"
                                        color: root.wpShuffleEnabled ? root.cInkOnAccent : root.inkColor
                                        font.family: root.uiFont
                                        font.pixelSize: 11
                                        font.weight: Font.DemiBold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                }}

                                Kirigami.ShadowedRectangle {{
                                    anchors.right: parent.right
                                    anchors.rightMargin: 10
                                    anchors.verticalCenter: parent.verticalCenter
                                    width: 34
                                    height: 18
                                    radius: 9
                                    shadow.size: 0
                                    color: root.wpShuffleEnabled ? root.yellowColor : "{c['surface_topbar_muted']}"
                                    border.color: root.frameColor
                                    border.width: 1.5
                                    Behavior on color {{ ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }} }}

                                    Kirigami.ShadowedRectangle {{
                                        x: root.wpShuffleEnabled ? 20 : 2
                                        y: 3
                                        width: 12
                                        height: 12
                                        radius: 6
                                        shadow.size: 0
                                        color: root.surfaceColor
                                        border.color: root.frameColor
                                        border.width: 1.5
                                        Behavior on x {{
                                            NumberAnimation {{ duration: 140; easing.type: Easing.OutCubic }}
                                        }}
                                    }}
                                }}

                                MouseArea {{
                                    id: wpShuffleMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: root.setWallpaperShuffle(!root.wpShuffleEnabled)
                                }}
                            }}

                            SlabBox {{
                                Layout.preferredWidth: 96
                                Layout.preferredHeight: 32
                                radius: root.rCard
                                shadowOffset: 2
                                fillColor: wpShuffleNowMouse.pressed ? root.yellowColor : (wpShuffleNowMouse.containsMouse ? root.cHoverNeutral : root.surfaceColor)
                                borderColor: root.frameColor
                                borderWidth: 2
                                pressed: wpShuffleNowMouse.pressed
                                hovered: wpShuffleNowMouse.containsMouse

                                Row {{
                                    anchors.centerIn: parent
                                    spacing: 6

                                    SlabIcon {{
                                        width: 14
                                        height: 14
                                        anchors.verticalCenter: parent.verticalCenter
                                        source: Qt.resolvedUrl("../icons/shuffle-ink.svg")
                                    }}

                                    Text {{
                                        anchors.verticalCenter: parent.verticalCenter
                                        text: "Shuffle"
                                        color: root.inkColor
                                        font.family: root.uiFont
                                        font.pixelSize: 11
                                        font.weight: Font.DemiBold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }}
                                }}
                                MouseArea {{
                                    id: wpShuffleNowMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: root.shuffleWallpaperNow()
                                }}
                            }}

                        }}

                        Item {{
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            Layout.preferredHeight: 224
                            Layout.topMargin: 2

                            Flickable {{
                                anchors.fill: parent
                                anchors.margins: -2
                                clip: true
                                contentWidth: 356
                                contentHeight: wpGrid.implicitHeight + 4
                                boundsBehavior: Flickable.StopAtBounds

                                Grid {{
                                    id: wpGrid
                                    x: 2
                                    y: 2
                                    width: 352
                                    columns: 2
                                    columnSpacing: 10
                                    rowSpacing: 10

                                    Repeater {{
                                        model: root.wallpaperList

                                        delegate: Item {{
                                            width: 171
                                            height: 106

                                    SlabBox {{
                                        x: 0
                                        y: 0
                                        width: 171
                                        height: 106
                                        radius: root.rCard
                                        shadowOffset: 2
                                        fillColor: Boolean(modelData.active) ? root.tintYellow : (wpCardMouse.containsMouse ? root.cHoverNeutral : root.surfaceColor)
                                        borderColor: root.frameColor
                                        borderWidth: Boolean(modelData.active) ? 2 : 1.5
                                        pressed: wpCardMouse.pressed
                                        hovered: wpCardMouse.containsMouse

                                        Item {{
                                            x: 6
                                            y: 6
                                            width: 157
                                            height: 68

                                            Image {{
                                                id: wpThumbImg
                                                anchors.fill: parent
                                                visible: false
                                                cache: true
                                                asynchronous: true
                                                sourceSize.width: 320
                                                sourceSize.height: 180
                                                source: String(modelData.preview_url || modelData.path_url || "")
                                                fillMode: Image.PreserveAspectCrop
                                                smooth: true
                                                layer.enabled: true
                                            }}

                                            Rectangle {{
                                                id: wpThumbMask
                                                anchors.fill: parent
                                                radius: root.rCard - 2
                                                color: "#000000"
                                                visible: false
                                                layer.enabled: true
                                            }}

                                            MultiEffect {{
                                                anchors.fill: parent
                                                visible: wpThumbImg.status === Image.Ready
                                                source: wpThumbImg
                                                maskSource: wpThumbMask
                                                maskEnabled: true
                                                maskThresholdMin: 0.5
                                                maskSpreadAtMin: 1.0
                                            }}

                                            Kirigami.ShadowedRectangle {{
                                                anchors.fill: parent
                                                radius: root.rCard - 2
                                                shadow.size: 0
                                                color: wpThumbImg.status === Image.Ready ? "transparent" : root.recessedColor
                                                border.color: root.frameColor
                                                border.width: 1.5
                                            }}

                                            Kirigami.ShadowedRectangle {{
                                                visible: Boolean(modelData.active)
                                                anchors.top: parent.top
                                                anchors.right: parent.right
                                                anchors.margins: 4
                                                width: 20
                                                height: 20
                                                radius: 6
                                                shadow.size: 0
                                                color: root.yellowColor
                                                border.color: root.frameColor
                                                border.width: 1.5
                                                SlabIcon {{
                                                    width: 12
                                                    height: 12
                                                    anchors.centerIn: parent
                                                    source: Qt.resolvedUrl("../icons/tick-ink.svg")
                                                }}
                                            }}
                                        }}

                                        Text {{
                                            x: 8
                                            y: 74
                                            width: 153
                                            height: 28
                                            verticalAlignment: Text.AlignVCenter
                                            text: String(modelData.name || "")
                                            color: Boolean(modelData.active) ? root.cInkOnAccent : root.inkColor
                                            font.family: root.uiFont
                                            font.pixelSize: 12
                                            font.weight: Boolean(modelData.active) ? Font.Bold : Font.DemiBold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            elide: Text.ElideRight
                                        }}

                                        MouseArea {{
                                            id: wpCardMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: root.applyWallpaper(String(modelData.path || ""))
                                        }}

                                        SlabBox {{
                                            visible: Boolean(modelData.custom)
                                            x: Boolean(modelData.active) ? 114 : 140
                                            y: 11
                                            width: 20
                                            height: 20
                                            radius: 6
                                            shadowOffset: 2
                                            fillColor: wpRemoveMouse.containsMouse ? root.coralColor : root.surfaceColor
                                            borderColor: root.frameColor
                                            borderWidth: 1.5
                                            pressed: wpRemoveMouse.pressed
                                            hovered: wpRemoveMouse.containsMouse
                                            z: 10
                                            Text {{
                                                anchors.centerIn: parent
                                                text: "×"
                                                color: wpRemoveMouse.containsMouse ? root.cInkOnAccent : root.inkColor
                                                font.family: root.uiFont
                                                font.pixelSize: 12
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }}
                                            MouseArea {{
                                                id: wpRemoveMouse
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                onClicked: root.removeCustomWallpaper(String(modelData.id || modelData.path || ""))
                                            }}
                                        }}
                                    }}
                                        }}
                                    }}
                                }}
                            }}

                            Kirigami.ShadowedRectangle {{
                                visible: root.wallpaperList.length === 0
                                anchors.centerIn: parent
                                width: parent.width
                                height: 76
                                radius: root.rCard
                                shadow.size: 0
                                color: root.recessedColor
                                border.color: root.dividerColor
                                border.width: 1.5
                                Text {{
                                    anchors.centerIn: parent
                                    text: root.wpLoading ? "Scanning wallpapers..." : "No wallpapers found"
                                    color: root.mutedInk
                                    font.family: root.monoFont
                                    font.pixelSize: 11
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                            }}
                        }}

                        SlabBox {{
                            Layout.fillWidth: true
                            Layout.preferredHeight: 30
                            Layout.topMargin: 2
                            radius: root.rCard
                            shadowOffset: 2
                            fillColor: moreWpMouse.containsMouse ? root.cHoverNeutral : root.peachHover
                            borderColor: root.frameColor
                            borderWidth: 1.5
                            pressed: moreWpMouse.pressed
                            hovered: moreWpMouse.containsMouse

                            Row {{
                                anchors.centerIn: parent
                                spacing: 6

                                SlabIcon {{
                                    width: 14
                                    height: 14
                                    anchors.verticalCenter: parent.verticalCenter
                                    source: Qt.resolvedUrl("../icons/settings-ink.svg")
                                }}

                                Text {{
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: "Open Wallpaper Settings"
                                    color: root.inkColor
                                    font.family: root.uiFont
                                    font.pixelSize: 11
                                    font.weight: Font.DemiBold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                            }}
                            MouseArea {{
                                id: moreWpMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                onClicked: {{
                                    root.launchCommand("systemsettings kcm_wallpaper")
                                    root.expanded = false
                                }}
                            }}
                        }}
                    }}
                }}

                Item {{
                    width: deckAnimWrap.width
                    height: deckAnimWrap.height
                    opacity: root.subPage === 5 ? 1.0 : 0.0
                    Behavior on opacity {{
                        enabled: root.expanded && !root.opening
                        NumberAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                    }}

                    ColumnLayout {{
                        anchors.fill: parent
                        spacing: 8

                        RowLayout {{
                            Layout.fillWidth: true
                            Layout.preferredHeight: 30
                            spacing: 8

                            SlabBox {{
                                width: 30
                                height: 30
                                radius: root.rCard
                                shadowOffset: 2
                                fillColor: keyBackMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                borderColor: root.frameColor
                                borderWidth: 2
                                pressed: keyBackMouse.pressed
                                hovered: keyBackMouse.containsMouse
                                SlabIcon {{
                                    width: 16
                                    height: 16
                                    anchors.centerIn: parent
                                    source: Qt.resolvedUrl((root.isDark ? "../icons/arrow-left-ink-chalk.svg" : "../icons/arrow-left-ink.svg"))
                                }}
                                MouseArea {{
                                    id: keyBackMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: root.subPage = 0
                                }}
                            }}

                            Text {{
                                Layout.fillWidth: true
                                text: "Shortcuts"
                                color: root.inkColor
                                font.family: root.uiFont
                                font.pixelSize: 14
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}

                            SlabBox {{
                                width: keyCustTxt.implicitWidth + 18
                                height: 30
                                radius: root.rCard
                                shadowOffset: 2
                                fillColor: keyCustMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                borderColor: root.frameColor
                                borderWidth: 2
                                pressed: keyCustMouse.pressed
                                hovered: keyCustMouse.containsMouse
                                Text {{
                                    id: keyCustTxt
                                    anchors.centerIn: parent
                                    text: "Customize"
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }}
                                MouseArea {{
                                    id: keyCustMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: {{
                                        root.launchCommand("systemsettings kcm_keys")
                                        root.expanded = false
                                    }}
                                }}
                            }}
                        }}

                        Flickable {{
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            contentWidth: width
                            contentHeight: scCol.implicitHeight + 16

                            ColumnLayout {{
                                id: scCol
                                x: 2
                                y: 2
                                width: parent.width - 4
                                spacing: 6

                                Repeater {{
                                    model: [
                                        {{ sec: "SHELL", keys: "Super", label: "Application Menu (Kickoff)", accent: true }},
                                        {{ sec: "", keys: "Alt + Space", label: "KRunner Spotlight", accent: false }},
                                        {{ sec: "", keys: "Alt + Tab", label: "Slab Window Switcher", accent: false }},
                                        {{ sec: "", keys: "Meta + W", label: "Desktop Overview", accent: false }},
                                        {{ sec: "", keys: "Print", label: "Spectacle Screenshot", accent: false }},
                                        {{ sec: "WINDOWS", keys: "Meta + L", label: "Lock Screen", accent: true }},
                                        {{ sec: "", keys: "Meta + Left / Right", label: "Quick Tile Window", accent: false }},
                                        {{ sec: "APPS", keys: "Ctrl + Alt + T", label: "Konsole Terminal", accent: true }},
                                        {{ sec: "", keys: "Meta + E", label: "Dolphin Files", accent: false }}
                                    ]

                                    ColumnLayout {{
                                        Layout.fillWidth: true
                                        spacing: 4

                                        Text {{
                                            visible: modelData.sec.length > 0
                                            Layout.topMargin: index === 0 ? 0 : 4
                                            text: modelData.sec
                                            color: root.mutedInk
                                            font.family: root.monoFont
                                            font.pixelSize: 10
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }}

                                        Kirigami.ShadowedRectangle {{
                                            Layout.fillWidth: true
                                            Layout.preferredHeight: 30
                                            radius: root.rCard
                                            shadow.size: 0
                                            color: root.surfaceColor
                                            border.color: root.frameColor
                                            border.width: 1.5

                                            RowLayout {{
                                                anchors.fill: parent
                                                anchors.leftMargin: 10
                                                anchors.rightMargin: 8
                                                spacing: 8

                                                Text {{
                                                    Layout.fillWidth: true
                                                    text: modelData.label
                                                    color: root.inkColor
                                                    font.family: root.uiFont
                                                    font.pixelSize: 12
                                                    font.weight: Font.Medium
                                                    font.hintingPreference: Font.PreferDefaultHinting
                                                    renderType: Text.NativeRendering
                                                    elide: Text.ElideRight
                                                }}

                                                Kirigami.ShadowedRectangle {{
                                                    height: 20
                                                    width: scKeyTxt.implicitWidth + 12
                                                    radius: 6
                                                    shadow.size: 0
                                                    color: modelData.accent ? root.tintYellow : root.recessedColor
                                                    border.color: root.frameColor
                                                    border.width: 1.5
                                                    Text {{
                                                        id: scKeyTxt
                                                        anchors.centerIn: parent
                                                        text: modelData.keys
                                                        color: modelData.accent ? root.cInkOnAccent : root.inkColor
                                                        font.family: root.monoFont
                                                        font.pixelSize: 10
                                                        font.weight: Font.Bold
                                                        font.hintingPreference: Font.PreferDefaultHinting
                                                        renderType: Text.NativeRendering
                                                    }}
                                                }}
                                            }}
                                        }}
                                    }}
                                }}
                            }}
                        }}
                    }}
                }}
            }}
        }}
    }}
}}
"""


def build_slab_box_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    dk = tokens.get("dark", {})
    rad = tokens["radii"]
    return f"""import QtQuick
import org.kde.kirigami as Kirigami

Item {{
    property bool isDark: (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5
    id: boxRoot
    default property alias content: surfaceRect.data
    property real radius: {rad['radius_card']}
    property color fillColor: isDark ? "{dk['surface_card']}" : "{c['surface']}"
    property color borderColor: isDark ? "{dk['border_primary']}" : "{c['ink']}"
    property real borderWidth: 2
    property color shadowColor: isDark ? "{dk['shadow_hard']}" : "{c['ink']}"
    property int shadowOffset: 0
    property bool pressed: false
    property bool hovered: false
    property real topLeftRadius: -1
    property real topRightRadius: -1
    property real bottomLeftRadius: -1
    property real bottomRightRadius: -1

    property int hoverLift: 1
    property int hoverLiftX: boxRoot.hoverLift
    property int hoverLiftY: boxRoot.hoverLift
    readonly property int faceX: (boxRoot.pressed && boxRoot.shadowOffset > 0) ? boxRoot.shadowOffset : ((boxRoot.hovered && boxRoot.shadowOffset > 0) ? -boxRoot.hoverLiftX : 0)
    readonly property int faceY: (boxRoot.pressed && boxRoot.shadowOffset > 0) ? boxRoot.shadowOffset : ((boxRoot.hovered && boxRoot.shadowOffset > 0) ? -boxRoot.hoverLiftY : 0)
    readonly property int boxW: Math.max(0, Math.round(width - shadowOffset))
    readonly property int boxH: Math.max(0, Math.round(height - shadowOffset))

    Kirigami.ShadowedRectangle {{
        visible: boxRoot.shadowOffset > 0
        x: boxRoot.shadowOffset
        y: boxRoot.shadowOffset
        width: boxRoot.boxW
        height: boxRoot.boxH
        radius: boxRoot.radius
        color: boxRoot.shadowColor
        border.width: 0
        shadow.size: 0
        corners.topLeftRadius: boxRoot.topLeftRadius >= 0 ? boxRoot.topLeftRadius : boxRoot.radius
        corners.topRightRadius: boxRoot.topRightRadius >= 0 ? boxRoot.topRightRadius : boxRoot.radius
        corners.bottomLeftRadius: boxRoot.bottomLeftRadius >= 0 ? boxRoot.bottomLeftRadius : boxRoot.radius
        corners.bottomRightRadius: boxRoot.bottomRightRadius >= 0 ? boxRoot.bottomRightRadius : boxRoot.radius
    }}

    Kirigami.ShadowedRectangle {{
        id: surfaceRect
        x: boxRoot.faceX
        y: boxRoot.faceY
        width: boxRoot.boxW
        height: boxRoot.boxH
        radius: boxRoot.radius
        color: boxRoot.fillColor
        border.width: boxRoot.borderWidth
        border.color: boxRoot.borderColor
        shadow.size: 0
        corners.topLeftRadius: boxRoot.topLeftRadius >= 0 ? boxRoot.topLeftRadius : boxRoot.radius
        corners.topRightRadius: boxRoot.topRightRadius >= 0 ? boxRoot.topRightRadius : boxRoot.radius
        corners.bottomLeftRadius: boxRoot.bottomLeftRadius >= 0 ? boxRoot.bottomLeftRadius : boxRoot.radius
        corners.bottomRightRadius: boxRoot.bottomRightRadius >= 0 ? boxRoot.bottomRightRadius : boxRoot.radius

        Behavior on x {{
            NumberAnimation {{
                duration: boxRoot.pressed ? 55 : 130
                easing.type: boxRoot.pressed ? Easing.OutQuad : (boxRoot.hovered ? Easing.OutCubic : Easing.OutBack)
            }}
        }}
        Behavior on y {{
            NumberAnimation {{
                duration: boxRoot.pressed ? 55 : 130
                easing.type: boxRoot.pressed ? Easing.OutQuad : (boxRoot.hovered ? Easing.OutCubic : Easing.OutBack)
            }}
        }}
        Behavior on color {{
            ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
        }}
    }}
}}
"""


def _build_charging_hugeicon_svg(c: dict[str, str]) -> bytes:
    primitives = load_hugeicon_primitives("BatteryCharging01Icon")
    path_tags: list[str] = []
    for idx, (_tag, raw_attrs) in enumerate(primitives):
        d = raw_attrs.get("d", "")
        fill_col = c["accent_mint"] if idx == 0 else "none"
        linejoin = ' stroke-linejoin="round"' if "strokeLinejoin" in raw_attrs else ""
        path_tags.append(
            f'<path d="{d}" fill="{fill_col}" stroke="{c["ink"]}" stroke-width="1.5" stroke-linecap="round"{linejoin}/>'
        )
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">'
        + "".join(path_tags)
        + "</svg>\n"
    )
    return svg.encode("utf-8")


def _build_battery_pill_svg(pct: int, charging: bool, c: dict[str, str]) -> bytes:
    fill_col = c["accent_mint"] if pct > 25 else (c["accent_secondary"] if pct > 10 else c["accent_primary"])
    inner_w = 0 if pct <= 0 else max(2, round(10 * min(100, pct) / 100.0))
    fill_rect = f'<rect x="3" y="6" width="{inner_w}" height="6" rx="1" ry="1" fill="{fill_col}" shape-rendering="geometricPrecision"/>' if inner_w > 0 else ""
    bolt = ""
    if charging:
        bolt = f'<path d="M 9 5 L 6 9.5 H 8.5 L 7.5 13 L 11 8.5 H 8.5 Z" fill="{c["ink"]}" stroke="{c["surface"]}" stroke-width="0.7" stroke-linejoin="round"/>'
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 18 18">'
        f'<rect x="1" y="4" width="14" height="10" rx="3" ry="3" fill="{c["surface"]}" stroke="{c["ink"]}" stroke-width="1.5" shape-rendering="geometricPrecision"/>'
        f'{fill_rect}'
        f'<path d="M 16 7 V 11" stroke="{c["ink"]}" stroke-width="1.5" stroke-linecap="round"/>'
        f'{bolt}'
        f'</svg>\n'
    )
    return svg.encode("utf-8")


def _build_wifi_state_svg(state: str, c: dict[str, str]) -> bytes:
    ink = c["ink"]
    paper = c["surface_topbar"]
    if state in ("connected", "sig-high"):
        arc_col = ink
        arc_count = 3
    elif state == "sig-med":
        arc_col = ink
        arc_count = 2
    elif state == "sig-low":
        arc_col = ink
        arc_count = 1
    elif state == "disconnected":
        arc_col = c["ink_deactivated"]
        arc_count = 3
    else:
        arc_col = c["ink_inactive"]
        arc_count = 3
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">']
    if arc_count >= 1:
        parts.append(f'<path d="M8 14 A6 6 0 0 1 16 14" fill="none" stroke="{arc_col}" stroke-width="1.8" stroke-linecap="round"/>')
    if arc_count >= 2:
        parts.append(f'<path d="M5 11 A10 10 0 0 1 19 11" fill="none" stroke="{arc_col}" stroke-width="1.8" stroke-linecap="round"/>')
    if arc_count >= 3:
        parts.append(f'<path d="M2 8 A14 14 0 0 1 22 8" fill="none" stroke="{arc_col}" stroke-width="1.8" stroke-linecap="round"/>')
    parts.append(f'<circle cx="12" cy="18" r="2" fill="{arc_col}"/>')
    if state == "disconnected":
        parts.append(f'<circle cx="18" cy="17" r="6" fill="{paper}"/>')
        parts.append(f'<circle cx="18" cy="17" r="5" fill="{c["accent_danger"]}" stroke="{ink}" stroke-width="1.5"/>')
        parts.append(f'<rect x="17" y="14" width="2" height="4" fill="{ink}"/>')
        parts.append(f'<rect x="17" y="19" width="2" height="2" fill="{ink}"/>')
    elif state == "off":
        parts.append(f'<path d="M5 5 L19 19" fill="none" stroke="{paper}" stroke-width="4.5" stroke-linecap="round"/>')
        parts.append(f'<path d="M5 5 L19 19" fill="none" stroke="{c["accent_danger_hover"]}" stroke-width="2.4" stroke-linecap="round"/>')
    parts.append("</svg>\n")
    return "".join(parts).encode("utf-8")


def _theme_toggle_icon_bytes(kind: str, ink: str = "#1C1B19") -> bytes:
    if kind == "moon":
        body = (
            f'<path d="M19.5 13.5C18.6 14.6 17.2 15.2 15.7 15.2C12.4 15.2 9.8 12.6 9.8 9.3C9.8 7.8 10.4 6.4 11.5 5.5C6.9 6 3.5 9.4 3.5 13.5C3.5 18 7 21.5 11.5 21.5C15.6 21.5 19 18.1 19.5 13.5Z" fill="none" stroke="{ink}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M18.5 2.5L19.1 4.4L21 5L19.1 5.6L18.5 7.5L17.9 5.6L16 5L17.9 4.4Z" fill="{ink}" stroke="none"/>'
            f'<path d="M21 9L21.4 10.1L22.5 10.5L21.4 10.9L21 12L20.6 10.9L19.5 10.5L20.6 10.1Z" fill="{ink}" stroke="none"/>'
        )
    else:
        body = f'<path d="M12 2.2V4.6M12 19.4V21.8M2.2 12H4.6M19.4 12H21.8M5.1 5.1L6.8 6.8M17.2 17.2L18.9 18.9M18.9 5.1L17.2 6.8M6.8 17.2L5.1 18.9" stroke="{ink}" stroke-width="1.8" stroke-linecap="round"/><circle cx="12" cy="12" r="4.2" fill="none" stroke="{ink}" stroke-width="1.8"/>'
    svg = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg version="1.1" width="24" height="24" viewBox="0 0 24 24" shape-rendering="geometricPrecision">\n'
        f"  {body}\n"
        "</svg>\n"
    )
    return svg.encode("utf-8")


def build_all_deck(tokens: dict[str, Any], root: Path) -> list[Path]:
    c = tokens["colors"]
    dk = tokens["deck"]
    base = root / "dist" / "plasmoids" / dk["applet_id"]
    files = {
        base / "metadata.json": build_metadata_json(tokens),
        base / "contents" / "config" / "main.xml": build_main_xml(tokens),
        base / "contents" / "config" / "config.qml": build_config_qml(),
        base / "contents" / "ui" / "configGeneral.qml": build_config_general_qml(tokens),
        base / "contents" / "ui" / "SlabIcon.qml": build_slab_icon_qml(),
        base / "contents" / "ui" / "SlabBox.qml": build_slab_box_qml(tokens),
        base / "contents" / "ui" / "NetBtBridge.qml": build_net_bt_bridge_qml(),
        base / "contents" / "ui" / "NetworkBridge.qml": build_network_bridge_qml(),
        base / "contents" / "ui" / "BluetoothBridge.qml": build_bluetooth_bridge_qml(),
        base / "contents" / "ui" / "DisplayBridge.qml": build_display_bridge_qml(),
        base / "contents" / "ui" / "DndBridge.qml": build_dnd_bridge_qml(),
        base / "contents" / "ui" / "VolumeBridge.qml": build_volume_bridge_qml(),
        base / "contents" / "ui" / "BatteryBridge.qml": build_battery_bridge_qml(),
        base / "contents" / "ui" / "SessionBridge.qml": build_session_bridge_qml(),
        base / "contents" / "ui" / "main.qml": build_main_qml(tokens),
    }
    written: list[Path] = []
    for path, content in files.items():
        write_text(path, content)
        written.append(path)

    for helper_name in ("slab_net_bt.py", "slab_wallpapers.py", "slab_updates.py", "slab_theme_mode.py"):
        h_src = root / "scripts" / helper_name
        h_dst = base / "contents" / "scripts" / helper_name
        h_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(h_src, h_dst)
        h_dst.chmod(0o755)
        written.append(h_dst)

    icon_specs = {
        "deck-ink.svg": ("SlidersHorizontalIcon", c["ink"], 1.5),
        "inbox-ok-ink.svg": ("TickDouble02Icon", c["ink_inactive"], 1.5),
        "wallpaper-ink.svg": ("Image01Icon", c["ink"], 1.5),
        "shortcuts-ink.svg": ("CommandIcon", c["ink"], 1.5),
        "speaker-ink.svg": ("Speaker01Icon", c["ink"], 1.5),
        "headphones-ink.svg": ("HeadphonesIcon", c["ink"], 1.5),
        "close-ink.svg": ("Cancel01Icon", c["ink"], 1.5),
        "vol-ink.svg": ("VolumeHighIcon", c["ink"], 1.5),
        "vol-low.svg": ("VolumeLowIcon", c["ink"], 1.5),
        "vol-muted.svg": ("VolumeMute02Icon", c["accent_primary"], 1.5),
        "power-mode-ink.svg": ("CpuChargeIcon", c["ink"], 1.5),
        "bat-full.svg": ("BatteryFullIcon", c["ink"], 1.5),
        "bat-med.svg": ("BatteryMedium01Icon", c["ink"], 1.5),
        "bat-low.svg": ("BatteryLowIcon", c["accent_primary"], 1.5),
        "bat-chg.svg": ("BatteryCharging01Icon", c["ink"], 1.5),
        "bt-ink.svg": ("BluetoothIcon", c["ink"], 1.5),
        "bt-off.svg": ("BluetoothOffIcon", c["ink_inactive"], 1.5),
        "bt-headphones.svg": ("HeadphonesIcon", c["ink"], 1.5),
        "bt-phone.svg": ("SmartPhone01Icon", c["ink"], 1.5),
        "bt-mouse.svg": ("Mouse01Icon", c["ink"], 1.5),
        "bt-keyboard.svg": ("KeyboardIcon", c["ink"], 1.35),
        "night-ink.svg": ("Moon02Icon", c["ink"], 1.5),
        "dnd-ink.svg": ("NotificationOff01Icon", c["ink"], 1.35),
        "dnd-coral.svg": ("NotificationOff01Icon", c["accent_primary"], 1.5),
        "notif-ink.svg": ("Notification01Icon", c["ink"], 1.35),
        "camera-ink.svg": ("Camera01Icon", c["ink"], 1.5),
        "settings-ink.svg": ("Settings01Icon", c["ink"], 1.35),
        "sun-ink.svg": ("Sun03Icon", c["ink"], 1.5),
        "sun-toggle-ink.svg": ("Sun03Icon", "#1C1B19", 1.8),
        "moon-toggle-ink.svg": ("Moon02Icon", "#1C1B19", 1.8),
        "lock-ink.svg": ("LockIcon", c["ink"], 1.5),
        "reboot-ink.svg": ("ReloadIcon", c["ink"], 1.5),
        "power-ink.svg": ("ShutDownIcon", c["ink"], 1.5),
        "arrow-right-ink.svg": ("ArrowRight01Icon", c["ink"], 1.5),
        "arrow-left-ink.svg": ("ArrowLeft01Icon", c["ink"], 1.5),
        "refresh-ink.svg": ("RefreshIcon", c["ink"], 1.5),
        "plus-ink.svg": ("PlusSignIcon", c["ink"], 1.5),
        "calendar-ink.svg": ("Calendar01Icon", c["ink"], 1.5),
        "shuffle-ink.svg": ("ShuffleIcon", c["ink"], 1.5),
        "tick-ink.svg": ("Tick01Icon", c["ink"], 1.5),
    }
    icons_dir = base / "contents" / "icons"
    icons_dir.mkdir(parents=True, exist_ok=True)
    for fname, (hname, scol, sw) in icon_specs.items():
        ip = icons_dir / fname
        ip.write_bytes(render_hugeicon_svg(hname, size=24, stroke=scol, stroke_width=sw))
        written.append(ip)
    for toggle_name, toggle_kind in (("moon-toggle-ink.svg", "moon"), ("sun-toggle-ink.svg", "sun")):
        tp = icons_dir / toggle_name
        tp.write_bytes(_theme_toggle_icon_bytes(toggle_kind))
        written.append(tp)
    for state, fname in (("connected", "wifi-ink.svg"), ("disconnected", "wifi-disconnected.svg"), ("off", "wifi-off.svg"), ("sig-high", "wifi-full.svg"), ("sig-med", "wifi-med.svg"), ("sig-low", "wifi-low.svg")):
        ip = icons_dir / fname
        ip.write_bytes(_build_wifi_state_svg(state, c))
        written.append(ip)
    for step in (0, 20, 40, 60, 80, 100):
        p_norm = icons_dir / f"bat-pct-{step}.svg"
        p_norm.write_bytes(_build_battery_pill_svg(step, False, c))
        written.append(p_norm)
        p_chg = icons_dir / f"bat-chg-{step}.svg"
        p_chg.write_bytes(_build_battery_pill_svg(step, True, c))
        written.append(p_chg)
    chg_compact = icons_dir / "bat-chg.svg"
    chg_compact.write_bytes(_build_charging_hugeicon_svg(c))
    written.append(chg_compact)
    dkd = tokens.get("dark", {})
    chalk_col = dkd.get("ink_primary", "#F4EFE6")
    muted_col = dkd.get("ink_muted", "#B3AA9C")
    for src_icon in list(icons_dir.glob("*.svg")):
        chalk_path = icons_dir / f"{src_icon.stem}-chalk.svg"
        chalk_text = src_icon.read_text(encoding="utf-8").replace(c["ink"], chalk_col).replace(c["ink_inactive"], muted_col)
        chalk_path.write_text(chalk_text, encoding="utf-8", newline="\n")
        written.append(chalk_path)
    return written


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    tokens_data = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    out = build_all_deck(tokens_data, root_dir)
    print(f"Built {len(out)} Slab Deck plasmoid files.")
