import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import QtQuick.Effects
import QtQuick.Controls as QQC2
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.plasma.private.keyboardindicator as KeyIndicator
import org.kde.plasma.networkmanagement as PlasmaNM
import org.kde.bluezqt as BluezQt
import org.kde.taskmanager as TaskManager
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.constraintHints: Plasmoid.CanFillArea
    toolTipMainText: ""
    toolTipSubText: ""

    property string accentColor: Plasmoid.configuration.accentColor || "#FFE066"
    property int idleWidth: Plasmoid.configuration.compactWidth || 176
    property bool mediaEnabled: Plasmoid.configuration.enableMedia !== false
    property bool timerEnabled: Plasmoid.configuration.enableTimer !== false
    property bool volumeHudEnabled: Plasmoid.configuration.enableVolumeHud !== false
    property bool privacyEnabled: Plasmoid.configuration.enablePrivacy !== false
    property string weatherCityCfg: Plasmoid.configuration.weatherCity || ""
    property int autoReturnSeconds: Plasmoid.configuration.autoReturnSeconds !== undefined ? Plasmoid.configuration.autoReturnSeconds : 15

    readonly property bool isDark: (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5
    readonly property color cInkOnAccent: "#1C1B19"
    readonly property color cHoverNeutral: isDark ? "#33302B" : "#FFF3BF"
    readonly property string inkColor: isDark ? "#F4EFE6" : "#1C1B19"
    readonly property string frameColor: isDark ? "#6E675C" : "#1C1B19"
    readonly property string shadowHardColor: isDark ? "#090908" : "#1C1B19"
    readonly property string barBgColor: isDark ? "#211F1C" : "#FBF6F0"
    readonly property string barHoverColor: isDark ? "#33302B" : "#F2ECE1"
    readonly property string barMutedColor: isDark ? "#2F2C27" : "#E6DFD3"
    readonly property string seaTealText: isDark ? "#8DB4FF" : "#1A5E7A"
    readonly property string creamColor: isDark ? "#181715" : "#FBF7F0"
    readonly property string altPaperColor: isDark ? "#141311" : "#F2ECE1"
    readonly property string surfaceColor: isDark ? "#24221F" : "#FFFFFF"
    readonly property string signalYellow: "#FFE066"
    readonly property string selectionSoft: isDark ? "#33302B" : "#FFF3BF"
    readonly property string coralAccent: "#FF9E8A"
    readonly property string skyAccent: "#8DB4FF"
    readonly property string cyanAccent: "#8DB4FF"
    readonly property string mintAccent: "#63E6BE"
    readonly property string lilacAccent: "#CFA8F5"
    readonly property string mintHoverTint: "#9EF0D6"
    readonly property string mintWashTint: isDark ? "#18362C" : "#D0F9EB"
    readonly property string skyHoverTint: "#B8D2FF"
    readonly property string lilacHoverTint: "#DFC4FA"
    readonly property string yellowHoverTint: "#FFEB99"
    readonly property string coralHoverTint: "#FFBCAE"
    readonly property string dangerPressColor: "#FF5252"
    readonly property string tintYellow: "#FFF3BF"
    readonly property string subtleDivider: isDark ? "#3E3A34" : "#C9C0B3"
    readonly property string mutedInk: isDark ? "#B3AA9C" : "#4E4942"
    readonly property string overflowInk: isDark ? "#B3AA9C" : "#666057"
    readonly property string dateColor: isDark ? "#B3AA9C" : "#4E4942"
    readonly property string errorText: isDark ? "#FF8080" : "#A82424"
    readonly property string mediaBaseColor: "#1C1B19"
    readonly property string mediaDiscColor: isDark ? "#2F2C27" : "#2A2825"
    readonly property string mediaArtistColor: "#D6CEC2"
    readonly property string uiFont: "Plus Jakarta Sans"
    readonly property string monoFont: "JetBrains Mono"
    readonly property int rPopup: 14
    readonly property int rInner: 12
    readonly property int rCard: 10
    readonly property int rCtrl: 8
    readonly property int rMicro: 5

    property string clockText: Qt.formatTime(new Date(), "HH:mm")
    property int clockHour24: new Date().getHours()
    property bool locale12Hour: false
    property bool clockFormatKnown: false
    property bool clockFormatUse24: true
    property bool clockFmtReady: false
    readonly property string clockFormatPref: String(Plasmoid.configuration.clockFormat || "auto")
    readonly property bool use24HourClock: clockFormatPref === "24h" ? true : (clockFormatPref === "12h" ? false : (clockFormatKnown ? clockFormatUse24 : !locale12Hour))
    readonly property bool is12Hour: !use24HourClock
    readonly property string ampmText: clockHour24 < 12 ? "AM" : "PM"
    onClockFormatPrefChanged: {
        if (clockFormatPref === "24h" || clockFormatPref === "12h") {
            var nextUse24 = (clockFormatPref === "24h")
            root.clockFormatKnown = true
            root.clockFormatUse24 = nextUse24
            if (root.clockFmtReady) {
                root.saveClockFormat(nextUse24)
            }
        }
        root.syncClockDisplay(new Date())
    }
    property string dateShortText: Qt.formatDate(new Date(), "MMM dd").toUpperCase()
    property string focusedMode: "calendar"
    property string activeTab: "calendar"
    property int tabDirection: 1
    readonly property var tabOrder: ["media", "weather", "calendar", "timer"]
    property bool cityEditing: false
    property bool leftSatHovered: false
    property bool centerPillHovered: false
    property bool rightSatHovered: false
    readonly property bool pillHovered: leftSatHovered || centerPillHovered || rightSatHovered
    readonly property bool isNonDefaultView: focusedMode !== "calendar" || activeTab !== "calendar" || calSubView !== 0

    property int calYear: new Date().getFullYear()
    property int calMonth: new Date().getMonth()
    property int lastCalYear: -1
    property int lastCalMonth: -1
    property int lastCalDay: -1
    property var calendarCells: []
    readonly property var monthNames: ["JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER"]

    property bool hudVisible: false
    property string toastText: ""
    property string toastIcon: (root.isDark ? "../icons/bat-full-ink-chalk.svg" : "../icons/bat-full-ink.svg")
    property string toastBgColor: signalYellow
    property string toastFgColor: inkColor
    property bool toastVisible: false
    property string reminderToastDateKey: ""
    property string lastCheckedMinute: ""
    property bool reminderBootDone: false
    property bool alertVisible: false
    property string alertTitle: ""
    property string alertBody: ""
    property string alertIcon: ""
    property bool hasFullscreenWindow: false
    property bool camActive: false
    property bool camInitialized: false
    property string updateState: "idle"
    property int updateCount: 0
    property bool updatesInitialized: false
    property var plannerTasks: []
    property var plannerEvents: ({})
    property int calSubView: 0
    property int calSubDir: 1
    property string selectedDateKey: ""
    property string cachedArtUrl: ""
    property string cachedTrackKey: ""
    property bool keysInitialized: false
    property bool batInitialized: false
    property bool connInitialized: false
    property int prevBatteryPct: -1
    property bool lastNetConnected: false
    property bool lastWifiEnabled: true
    property bool lastBtOperational: false
    property string lastBtConnectedNames: ""

    function localPathFromUrl(rawUrl) {
        var s = String(rawUrl || "")
        if (s.indexOf("file://") === 0) s = s.substring(7)
        try {
            return decodeURIComponent(s)
        } catch (e) {
            return s
        }
    }

    readonly property string privacyScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_privacy.py"))
    readonly property string updatesScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_updates.py"))
    readonly property string plannerScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_planner.py"))
    readonly property int openTaskCount: {
        var n = 0
        for (var i = 0; i < plannerTasks.length; i++) {
            if (!Boolean(plannerTasks[i].done)) n += 1
        }
        return n
    }

    property int timerSeconds: 0
    property int timerInitialSeconds: 1500
    property bool timerRunning: false
    property bool stopwatchMode: false
    property double timerEndEpochMs: 0
    property double stopwatchStartEpochMs: 0
    property int stopwatchBaseSeconds: 0

    property real timerPendingUntil: 0
    property real timerLastClaimMs: 0
    readonly property string timerStateScript: localPathFromUrl(Qt.resolvedUrl("../scripts/slab_timer_state.py"))
    function timerStateCmd(rest) {
        var base = "python3 " + shellQuote(timerStateScript) + " " + rest
        var xdgPath = "${XDG_DATA_HOME:-$HOME/.local/share}/slab-light/scripts/slab_timer_state.py"
        var xdg = "python3 \"" + xdgPath + "\" " + rest
        return "(test -f \"" + xdgPath + "\" && " + xdg + ") || " + base
    }
    function pushTimerState(rest) {
        timerPendingUntil = Date.now() + 1200
        timerStateDs.connectSource(timerStateCmd(rest))
    }
    function pollTimerState() { timerStateDs.connectSource(timerStateCmd("get")) }
    function claimTimerEnd(endMs) {
        if (endMs <= 0 || endMs === timerLastClaimMs) return
        timerLastClaimMs = endMs
        timerClaimDs.connectSource(timerStateCmd("mark-notified " + endMs))
    }
    function applyTimerState(obj) {
        if (!obj || obj.ok === false) return
        if (Date.now() < timerPendingUntil) { if (Number(obj.due_end_ms || 0) > 0) claimTimerEnd(Number(obj.due_end_ms)); return }
        var wasRunning = timerRunning
        var mode = String(obj.mode || "stopwatch")
        stopwatchMode = mode === "stopwatch"
        var running = Boolean(obj.running)
        if (stopwatchMode) {
            var elapsedMs = Number(obj.sw_elapsed_ms || 0)
            stopwatchBaseSeconds = Math.floor(elapsedMs / 1000)
            if (running) stopwatchStartEpochMs = Date.now() - (elapsedMs % 1000)
            timerSeconds = stopwatchBaseSeconds
            timerRunning = running
        } else {
            var totalSec = Number(obj.timer_total_sec || 1500)
            if (totalSec > 0) timerInitialSeconds = totalSec
            timerSeconds = Number(obj.timer_live_remaining_sec || 0)
            timerEndEpochMs = running ? Number(obj.timer_end_ms || 0) : 0
            timerRunning = running
        }
        if (Number(obj.due_end_ms || 0) > 0) claimTimerEnd(Number(obj.due_end_ms))
        if (running && !wasRunning && !expanded && timerEnabled) focusedMode = "timer"
    }
    Timer {
        interval: (timerRunning || expanded) ? 2000 : 30000
        running: timerEnabled
        repeat: true
        triggeredOnStart: true
        onTriggered: pollTimerState()
    }
    Plasma5Support.DataSource {
        id: clockFormatDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            disconnectSource(sourceName)
            if (out.length === 0) return
            try {
                var obj = JSON.parse(out)
                if (obj && obj.use24Hour !== undefined) {
                    root.clockFormatKnown = true
                    root.clockFormatUse24 = Boolean(obj.use24Hour)
                }
            } catch (e) {}
        }
    }
    Plasma5Support.DataSource {
        id: tempUnitDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            disconnectSource(sourceName)
            if (out.length === 0) return
            try {
                var obj = JSON.parse(out)
                var u = (obj && typeof obj.temp_unit === "string") ? obj.temp_unit.trim().toUpperCase() : "C"
                root.tempUnit = (u === "F") ? "F" : "C"
            } catch (e) {
                root.tempUnit = "C"
            }
        }
    }
    Plasma5Support.DataSource {
        id: timerStateDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            disconnectSource(sourceName)
            if (out.length === 0) return
            try { applyTimerState(JSON.parse(out)) } catch (e) {}
        }
    }
    Plasma5Support.DataSource {
        id: timerClaimDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            disconnectSource(sourceName)
            if (out.length === 0) return
            try {
                var obj = JSON.parse(out)
                if (obj && obj.claimed) triggerToast("TIMER DONE", "../icons/timer-ink.svg", root.signalYellow, root.inkColor, 2500)
            } catch (e) {}
        }
    }

    readonly property bool hasMediaPlaying: mediaEnabled && mprisLoader.item !== null && Boolean(mprisLoader.item.playing)
    readonly property bool hasMediaPlayer: mediaEnabled && mprisLoader.item !== null && Boolean(mprisLoader.item.hasPlayer)
    readonly property bool hasActiveTrack: hasMediaPlayer && String(mprisLoader.item.track || "").length > 0
    readonly property string mediaTitle: hasActiveTrack ? mprisLoader.item.track : "Ready for Playback"
    readonly property string mediaArtist: (hasActiveTrack && mprisLoader.item.artist) ? mprisLoader.item.artist : "Slab Studio Audio"
    readonly property string rawTrackKey: hasActiveTrack ? (mediaTitle + "::" + mediaArtist) : ""
    readonly property string rawArtUrl: (hasActiveTrack && mprisLoader.item && mprisLoader.item.artUrl) ? String(mprisLoader.item.artUrl) : ""
    readonly property string mediaArtUrl: cachedArtUrl
    onRawTrackKeyChanged: syncMediaCache()
    onRawArtUrlChanged: syncMediaCache()
    onHasActiveTrackChanged: syncMediaCache()
    readonly property real mediaProgress: (mprisLoader.item && mprisLoader.item.lengthMicros > 0) ? mprisLoader.item.progress : 0.0
    readonly property real mediaPosMicros: (mprisLoader.item && mprisLoader.item.positionMicros !== undefined) ? mprisLoader.item.positionMicros : 0
    readonly property real mediaLenMicros: (mprisLoader.item && mprisLoader.item.lengthMicros !== undefined) ? mprisLoader.item.lengthMicros : 0
    readonly property int volPercent: (volumeLoader.item && volumeLoader.item.available) ? volumeLoader.item.volumePercent : 60
    readonly property bool volMuted: (volumeLoader.item && volumeLoader.item.muted) ? true : false
    readonly property string audioSinkName: (volumeLoader.item && volumeLoader.item.sinkLabel) ? volumeLoader.item.sinkLabel : "Speaker"
    readonly property bool hasBattery: batteryLoader.item !== null && Boolean(batteryLoader.item.hasBattery)
    readonly property bool pluggedIn: hasBattery && Boolean(batteryLoader.item.pluggedIn)
    readonly property int batteryPercent: (batteryLoader.item && batteryLoader.item.percent !== undefined) ? batteryLoader.item.percent : 100
    readonly property bool micActive: volumeLoader.item !== null && Boolean(volumeLoader.item.micActive)
    readonly property bool effectivePrivacy: privacyEnabled && (micActive || camActive)
    readonly property bool hasActiveTimer: timerEnabled && (timerRunning || timerSeconds > 0)

    property string tempUnit: "C"
    readonly property int weatherTemp: weatherLoader.item ? weatherLoader.item.temp : 24
    readonly property bool weatherTempValid: weatherLoader.item ? Boolean(weatherLoader.item.tempValid) : false
    readonly property int weatherFeels: weatherLoader.item ? weatherLoader.item.feelsLike : 24
    readonly property int weatherHum: weatherLoader.item ? weatherLoader.item.humidity : 50
    readonly property int weatherWind: weatherLoader.item ? weatherLoader.item.windKmh : 8
    readonly property string weatherCity: weatherLoader.item ? weatherLoader.item.city : "Local"
    readonly property string weatherCondition: weatherLoader.item ? weatherLoader.item.condition : "Clear Sky"
    readonly property string weatherIconName: weatherLoader.item ? weatherLoader.item.iconName : "clear-day"
    readonly property string weatherUpdated: weatherLoader.item ? weatherLoader.item.updatedAt : "--:--"
    readonly property bool weatherLoading: weatherLoader.item ? weatherLoader.item.loading : false
    readonly property bool weatherNeedsCity: weatherLoader.item ? weatherLoader.item.needsCity : false
    readonly property var weatherHourly: weatherLoader.item ? weatherLoader.item.hourly : []

    readonly property string leftSatMode: focusedMode === "media" ? "weather" : "media"
    readonly property string rightSatMode: focusedMode === "timer" ? "calendar" : "timer"

    function syncMediaCache() {
        if (!hasActiveTrack) {
            if (cachedArtUrl !== "") cachedArtUrl = ""
            if (cachedTrackKey !== "") cachedTrackKey = ""
            return
        }
        if (rawTrackKey !== cachedTrackKey) {
            cachedTrackKey = rawTrackKey
        }
        if (rawArtUrl !== "" && cachedArtUrl !== rawArtUrl) {
            cachedArtUrl = rawArtUrl
        }
    }

    function detect12Hour(now) {
        try {
            var s = Qt.formatTime(now, Locale.ShortFormat)
            return s.indexOf("AP") >= 0 || s.indexOf("ap") >= 0
        } catch (e) {
            return false
        }
    }
    function formatTemp(cVal) {
        if (cVal === null || cVal === undefined || isNaN(Number(cVal))) return "--°"
        var num = Number(cVal)
        var v = tempUnit === "F" ? Math.round(num * 9 / 5 + 32) : Math.round(num)
        return v + "°"
    }
    function formatWind(kmhVal) {
        if (!weatherTempValid && kmhVal === 0) return "--"
        if (tempUnit === "F") return Math.round(Number(kmhVal) * 0.621371) + " mph"
        return Math.round(Number(kmhVal)) + " km/h"
    }
    function refreshTempUnit() {
        var code = "import os,json\np=os.path.join(os.environ.get('XDG_STATE_HOME',os.path.expanduser('~/.local/state')),'slab-light','hub_config.json')\nu='C'\ntry:\n with open(p,'r',encoding='utf-8') as f:\n  d=json.load(f)\n if isinstance(d,dict):\n  v=str(d.get('temp_unit','C')).strip().upper()\n  if v in ('C','F'):\n   u=v\nexcept Exception:\n pass\nprint(json.dumps({'temp_unit':u}))"
        tempUnitDs.connectSource("python3 -c " + shellQuote(code))
    }
    function refreshClockFormat() {
        var code = "import os,json,sys; p=os.path.join(os.environ.get('XDG_STATE_HOME', os.path.expanduser('~/.local/state')), 'slab-light', 'clock_format.json'); print(json.dumps({'use24Hour': json.load(open(p)).get('use24Hour', True)}) if os.path.isfile(p) else '')"
        clockFormatDs.connectSource("python3 -c " + shellQuote(code))
    }
    function saveClockFormat(nextUse24) {
        var code = "import json,os,sys,tempfile
d=os.path.join(os.environ.get('XDG_STATE_HOME',os.path.expanduser('~/.local/state')),'slab-light')
os.makedirs(d,exist_ok=True)
p=os.path.join(d,'clock_format.json')
data=json.dumps({'use24Hour':sys.stdin.read().strip()=='true'}).encode('utf-8')
fd,t=tempfile.mkstemp(dir=d,prefix='.clock_format.',suffix='.tmp')
try:
 with os.fdopen(fd,'wb') as fh:
  fd=-1
  fh.write(data)
  fh.flush()
  os.fsync(fh.fileno())
 os.replace(t,p)
except BaseException:
 if fd>=0:
  os.close(fd)
 try:
  os.unlink(t)
 except OSError:
  pass
 raise
"
        clockFormatDs.connectSource("printf '%s' " + (nextUse24 ? "true" : "false") + " | python3 -c " + shellQuote(code))
    }
    function syncClockDisplay(now) {
        root.clockHour24 = now.getHours()
        root.locale12Hour = root.detect12Hour(now)
        if (root.is12Hour) {
            var h12 = now.getHours() % 12
            if (h12 === 0) h12 = 12
            root.clockText = h12 + ":" + Qt.formatTime(now, "mm")
        } else {
            root.clockText = Qt.formatTime(now, "HH:mm")
        }
        root.dateShortText = Qt.formatDate(now, "MMM dd").toUpperCase()
    }
    function pad2(v) {
        return v < 10 ? ("0" + v) : String(v)
    }

    function makeDateKey(y, m, d) {
        return y + "-" + pad2(m + 1) + "-" + pad2(d)
    }

    function formatDateHeader(dkey) {
        var parts = String(dkey || "").split("-")
        if (parts.length !== 3) return String(dkey || "")
        var mIdx = parseInt(parts[1], 10) - 1
        var mShort = (mIdx >= 0 && mIdx < 12) ? monthNames[mIdx].slice(0, 3) : parts[1]
        return mShort + " " + parseInt(parts[2], 10)
    }

    function shellQuote(s) {
        return "'" + String(s || "").replace(/'/g, "'\\''") + "'"
    }

    function runPlanner(argsStr) {
        plannerProbe.connectSource("python3 " + shellQuote(root.plannerScript) + " " + argsStr)
    }

    function addPlannerTask(txt) {
        var clean = String(txt || "").trim()
        if (clean.length === 0) return
        runPlanner("add-task " + shellQuote(clean))
    }

    function togglePlannerTask(tid) {
        runPlanner("toggle-task " + shellQuote(tid))
    }

    function deletePlannerTask(tid) {
        runPlanner("delete-task " + shellQuote(tid))
    }

    function addPlannerEvent(dkey, tm, title) {
        var clean = String(title || "").trim()
        if (clean.length === 0 || !dkey) return
        runPlanner("add-event " + shellQuote(dkey) + " " + shellQuote(String(tm || "").trim()) + " " + shellQuote(clean))
    }

    function deletePlannerEvent(dkey, eid) {
        runPlanner("delete-event " + shellQuote(dkey) + " " + shellQuote(eid))
    }

    function rebuildCalendar(force) {
        var today = new Date()
        var ty = today.getFullYear()
        var tm = today.getMonth()
        var td = today.getDate()
        if (!force && lastCalYear === calYear && lastCalMonth === calMonth && lastCalDay === td && calendarCells.length === 42) {
            return
        }
        var first = new Date(calYear, calMonth, 1)
        var startOffset = (first.getDay() + 6) % 7
        var daysInMonth = new Date(calYear, calMonth + 1, 0).getDate()
        var prevMonthDays = new Date(calYear, calMonth, 0).getDate()
        var prevY = calMonth === 0 ? (calYear - 1) : calYear
        var prevM = calMonth === 0 ? 11 : (calMonth - 1)
        var nextY = calMonth === 11 ? (calYear + 1) : calYear
        var nextM = calMonth === 11 ? 0 : (calMonth + 1)
        var cells = []
        for (var i = 0; i < 42; i++) {
            var dNum = 0
            var curM = false
            var isToday = false
            var dk = ""
            if (i < startOffset) {
                dNum = prevMonthDays - startOffset + i + 1
                dk = makeDateKey(prevY, prevM, dNum)
            } else if (i < startOffset + daysInMonth) {
                dNum = i - startOffset + 1
                curM = true
                isToday = (calYear === ty && calMonth === tm && dNum === td)
                dk = makeDateKey(calYear, calMonth, dNum)
            } else {
                dNum = i - startOffset - daysInMonth + 1
                dk = makeDateKey(nextY, nextM, dNum)
            }
            cells.push({ day: dNum, currentMonth: curM, isToday: isToday, dateKey: dk })
        }
        lastCalYear = calYear
        lastCalMonth = calMonth
        lastCalDay = td
        if (selectedDateKey === "") {
            selectedDateKey = makeDateKey(ty, tm, td)
        }
        calendarCells = cells
    }

    function stepMonth(delta) {
        var m = calMonth + delta
        var y = calYear
        if (m < 0) { m = 11; y -= 1 }
        else if (m > 11) { m = 0; y += 1 }
        calMonth = m
        calYear = y
        rebuildCalendar(true)
    }

    function jumpToday() {
        var today = new Date()
        calYear = today.getFullYear()
        calMonth = today.getMonth()
        rebuildCalendar(true)
    }

    function fmtTimer(sec) {
        var total = Math.max(0, Math.floor(sec))
        var h = Math.floor(total / 3600)
        var m = Math.floor((total % 3600) / 60)
        var s = total % 60
        if (h > 0) return h + ":" + pad2(m) + ":" + pad2(s)
        return pad2(m) + ":" + pad2(s)
    }
    function fmtMediaTime(micros) {
        var total = Math.max(0, Math.floor(micros / 1000000))
        var m = Math.floor(total / 60)
        var s = total % 60
        return m + ":" + (s < 10 ? "0" + s : s)
    }
    function syncTimerFromClock() {
        if (!timerRunning) return
        var nowMs = Date.now()
        if (stopwatchMode) {
            timerSeconds = stopwatchBaseSeconds + Math.floor((nowMs - stopwatchStartEpochMs) / 1000)
            return
        }
        var remaining = Math.ceil((timerEndEpochMs - nowMs) / 1000)
        if (remaining <= 0) {
            timerSeconds = 0
            timerRunning = false
            triggerToast("TIMER DONE", "../icons/timer-ink.svg", root.signalYellow, root.inkColor, 2500)
        } else {
            timerSeconds = remaining
        }
    }
    function startCountdown(secs) {
        pushTimerState("set-preset " + Math.max(1, Math.round(secs / 60)))
        pushTimerState("start-tmr")
        stopwatchMode = false
        timerInitialSeconds = secs
        timerSeconds = secs
        timerEndEpochMs = Date.now() + secs * 1000
        timerRunning = true
    }
    function startStopwatch() {
        pushTimerState("start-sw")
        stopwatchMode = true
        timerSeconds = 0
        stopwatchBaseSeconds = 0
        stopwatchStartEpochMs = Date.now()
        timerRunning = true
    }
    function pauseTimer() {
        pushTimerState(stopwatchMode ? "pause-sw" : "pause-tmr")
        syncTimerFromClock()
        timerRunning = false
        if (stopwatchMode) stopwatchBaseSeconds = timerSeconds
    }
    function resumeTimer() {
        pushTimerState(stopwatchMode ? "start-sw" : "start-tmr")
        if (stopwatchMode) {
            stopwatchStartEpochMs = Date.now() - timerSeconds * 1000
        } else {
            timerEndEpochMs = Date.now() + timerSeconds * 1000
        }
        timerRunning = true
    }
    function toggleTimerRunning() {
        if (timerRunning) pauseTimer()
        else resumeTimer()
    }
    function resetTimer() {
        pushTimerState("reset-sw")
        pushTimerState("reset-tmr")
        timerRunning = false
        timerSeconds = 0
        stopwatchMode = false
        timerEndEpochMs = 0
        stopwatchStartEpochMs = 0
        stopwatchBaseSeconds = 0
    }
    function btConnectedNames() {
        var names = []
        try {
            var devs = BluezQt.Manager.connectedDevices || []
            for (var i = 0; i < devs.length; i++) {
                var d = devs[i]
                names.push(String(d ? (d.name || d.alias || "") : ""))
            }
        } catch (e) {
        }
        return names
    }
    function syncBtConnectedToast() {
        var names = root.btConnectedNames()
        var joined = names.join("|")
        if (!root.connInitialized) {
            root.lastBtConnectedNames = joined
            return
        }
        if (joined === root.lastBtConnectedNames) return
        var prev = root.lastBtConnectedNames.length > 0 ? root.lastBtConnectedNames.split("|") : []
        root.lastBtConnectedNames = joined
        if (!BluezQt.Manager.bluetoothOperational) return
        for (var i = 0; i < names.length; i++) {
            if (prev.indexOf(names[i]) === -1) {
                root.triggerToast("BT CONNECTED" + (names[i].length > 0 ? " · " + names[i] : ""), "../icons/bt-ink.svg", root.skyAccent, root.inkColor, 2200)
                return
            }
        }
        for (var j = 0; j < prev.length; j++) {
            if (names.indexOf(prev[j]) === -1) {
                root.triggerToast("BT DISCONNECTED" + (prev[j].length > 0 ? " · " + prev[j] : ""), (root.isDark ? "../icons/bt-ink-chalk.svg" : "../icons/bt-ink.svg"), root.barMutedColor, root.inkColor, 2200)
                return
            }
        }
    }
    function triggerToast(label, iconPath, bgHex, fgHex, durMs, dateKey) {
        root.toastText = label
        root.toastIcon = iconPath || (root.isDark ? "../icons/bat-full-ink-chalk.svg" : "../icons/bat-full-ink.svg")
        root.toastBgColor = bgHex || root.signalYellow
        root.toastFgColor = fgHex || root.inkColor
        root.reminderToastDateKey = String(dateKey || "")
        root.toastVisible = true
        toastHideTimer.interval = durMs || 2200
        toastHideTimer.restart()
    }
    function runDueCheck() {
        reminderProbe.connectSource("python3 " + shellQuote(root.plannerScript) + " check-due --notify")
    }
    function activateSatellite(mode) {
        if (mode === "calendar") {
            root.calSubView = 0
        }
        root.focusedMode = mode
        root.selectTab(mode)
        if (!root.expanded) {
            root.expanded = true
        }
    }
    function selectTab(nextTab) {
        var oldIdx = root.tabOrder.indexOf(root.activeTab)
        var newIdx = root.tabOrder.indexOf(nextTab)
        if (oldIdx >= 0 && newIdx >= 0) {
            root.tabDirection = newIdx >= oldIdx ? 1 : -1
        } else {
            root.tabDirection = 1
        }
        if (root.activeTab !== nextTab) {
            root.activeTab = nextTab
        }
        if (nextTab === "media" || nextTab === "timer" || nextTab === "calendar" || nextTab === "weather") {
            root.focusedMode = nextTab
        }
        if (nextTab !== "weather") {
            root.cityEditing = false
        }
        root.syncAutoReturn()
    }
    function submitCityEdit(rawText) {
        var clean = String(rawText || "").trim()
        if (weatherLoader.item) {
            weatherLoader.item._updatingCity = true
            try {
                Plasmoid.configuration.weatherCity = clean
                root.weatherCityCfg = clean
            } finally {
                weatherLoader.item._updatingCity = false
            }
            weatherLoader.item.saveCity(clean)
        } else {
            Plasmoid.configuration.weatherCity = clean
            root.weatherCityCfg = clean
        }
        root.cityEditing = false
    }
    function syncAutoReturn() {
        if (root.autoReturnSeconds > 0 && !root.expanded && !root.pillHovered && !root.hudVisible && !root.toastVisible && !root.alertVisible && root.isNonDefaultView) {
            autoReturnTimer.restart()
        } else {
            autoReturnTimer.stop()
        }
    }
    function modeHasAlert(mode) {
        if (mode === "media") return hasMediaPlaying
        if (mode === "timer") return hasActiveTimer
        return false
    }
    function satIconFile(mode, useInk) {
        if (mode === "media") return useInk ? "../icons/music-ink.svg" : "../icons/music-ink-chalk.svg"
        if (mode === "timer") return useInk ? "../icons/timer-ink.svg" : "../icons/timer-ink-chalk.svg"
        if (mode === "weather") return "../icons/weather-" + root.weatherIconName + (useInk ? ".svg" : "-dark.svg")
        return useInk ? "../icons/calendar-ink.svg" : "../icons/calendar-ink-chalk.svg"
    }
    function volumeIconFile(percent, muted) {
        if (muted) return root.isDark ? "../icons/mute-ink-chalk.svg" : "../icons/mute-red.svg"
        if (percent < 35) return root.isDark ? "../icons/vol-low-chalk.svg" : "../icons/vol-low.svg"
        return root.isDark ? "../icons/vol-ink-chalk.svg" : "../icons/vol-ink.svg"
    }
    function weatherIconUrl(key) {
        return Qt.resolvedUrl("../icons/weather-" + (key || "clear-day") + ".svg")
    }

    preferredRepresentation: (Plasmoid.location === PlasmaCore.Types.Floating) ? fullRepresentation : compactRepresentation

    Component.onCompleted: {
        Plasmoid.toolTipMainText = ""
        Plasmoid.toolTipSubText = ""
        rebuildCalendar(true)
        root.locale12Hour = root.detect12Hour(new Date())
        root.refreshClockFormat()
        root.refreshTempUnit()
        root.clockFmtReady = true
        root.syncClockDisplay(new Date())
        syncMediaCache()
        if (Plasmoid.location === PlasmaCore.Types.Floating) {
            root.expanded = true
        }
    }

    Timer {
        id: weatherDeferredTimer
        interval: 260
        repeat: false
        onTriggered: {
            if (root.expanded && weatherLoader.item) {
                weatherLoader.item.refreshIfStale()
            }
        }
    }

    Timer {
        id: plannerDeferredTimer
        interval: 240
        repeat: false
        onTriggered: {
            if (root.expanded) {
                root.runPlanner("load")
            }
        }
    }

    Timer {
        id: clockFmtPollTimer
        interval: 2000
        running: true
        repeat: true
        onTriggered: {
            root.refreshClockFormat()
            root.refreshTempUnit()
        }
    }

    onExpandedChanged: {
        if (root.expanded) {
            weatherDeferredTimer.restart()
            plannerDeferredTimer.restart()
            root.refreshClockFormat()
            root.refreshTempUnit()
        } else {
            weatherDeferredTimer.stop()
            plannerDeferredTimer.stop()
            root.cityEditing = false
        }
        root.syncAutoReturn()
    }
    onFocusedModeChanged: root.syncAutoReturn()
    onActiveTabChanged: root.syncAutoReturn()
    onCalSubViewChanged: root.syncAutoReturn()
    onPillHoveredChanged: root.syncAutoReturn()
    onHudVisibleChanged: root.syncAutoReturn()
    onToastVisibleChanged: root.syncAutoReturn()
    onAlertVisibleChanged: root.syncAutoReturn()
    onAutoReturnSecondsChanged: root.syncAutoReturn()

    Timer {
        id: autoReturnTimer
        interval: Math.max(1, root.autoReturnSeconds) * 1000
        repeat: false
        onTriggered: {
            if (!root.expanded && !root.pillHovered && !root.hudVisible && !root.toastVisible && !root.alertVisible) {
                root.focusedMode = "calendar"
                root.activeTab = "calendar"
                root.calSubView = 0
            }
        }
    }

    function updateFullscreenState() {
        var anyFs = false
        for (var i = 0; i < fsRep.count; i++) {
            var it = fsRep.itemAt(i)
            if (it && it.isFs) {
                anyFs = true
                break
            }
        }
        root.hasFullscreenWindow = anyFs
    }

    Item {
        id: fsProbeRoot
        visible: false
        Repeater {
            id: fsRep
            model: TaskManager.TasksModel {
                filterByVirtualDesktop: false
                filterByScreen: true
                groupMode: TaskManager.TasksModel.GroupDisabled
            }
            Item {
                readonly property bool isFs: Boolean(model.IsFullScreen)
                onIsFsChanged: root.updateFullscreenState()
                Component.onCompleted: root.updateFullscreenState()
                Component.onDestruction: Qt.callLater(root.updateFullscreenState)
            }
            onCountChanged: root.updateFullscreenState()
        }
    }

    Plasma5Support.DataSource {
        id: osdRunner
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            disconnectSource(sourceName)
        }
    }

    Loader {
        id: mprisLoader
        active: root.mediaEnabled
        asynchronous: false
        source: Qt.resolvedUrl("MprisBridge.qml")
    }
    Loader {
        id: volumeLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("VolumeBridge.qml")
    }
    Connections {
        target: volumeLoader.item
        ignoreUnknownSignals: true
        function onHudPulse() {
            if (root.hasFullscreenWindow) {
                var pct = root.volMuted ? 0 : root.volPercent
                osdRunner.connectSource("sh -c 'qdbus6 org.kde.plasmashell /org/kde/osdService org.kde.osdService.volumeChanged " + pct + " 100 2>/dev/null || qdbus-qt6 org.kde.plasmashell /org/kde/osdService org.kde.osdService.volumeChanged " + pct + " 100 2>/dev/null || qdbus org.kde.plasmashell /org/kde/osdService org.kde.osdService.volumeChanged " + pct + " 100'")
            } else if (root.volumeHudEnabled) {
                root.hudVisible = true
                hudHideTimer.restart()
            }
        }
    }
    Loader {
        id: notifLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("NotificationBridge.qml")
    }
    Connections {
        target: notifLoader.item
        ignoreUnknownSignals: true
        function onAlertArrived(nid, summary, body, iconName) {
            root.alertTitle = summary
            root.alertBody = body
            root.alertIcon = iconName
            root.alertVisible = true
            alertHideTimer.restart()
        }
    }
    Timer {
        id: alertHideTimer
        interval: 4500
        running: false
        repeat: false
        onTriggered: root.alertVisible = false
    }
    Loader {
        id: batteryLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("BatteryBridge.qml")
    }
    Loader {
        id: weatherLoader
        active: true
        asynchronous: false
        source: Qt.resolvedUrl("WeatherBridge.qml")
        onLoaded: item.cityQuery = Qt.binding(function() { return root.weatherCityCfg })
    }

    function textFieldHasFocus() {
        if (typeof cityEditField !== "undefined" && cityEditField.activeFocus) return true
        if (typeof evTitleInput !== "undefined" && evTitleInput.activeFocus) return true
        if (typeof evTimeInput !== "undefined" && evTimeInput.activeFocus) return true
        if (typeof taskTextInput !== "undefined" && taskTextInput.activeFocus) return true
        return false
    }

    onHasMediaPlayingChanged: {
        if (hasMediaPlaying && !root.expanded && !root.textFieldHasFocus()) {
            focusedMode = "media"
            activeTab = "media"
        } else if (!hasMediaPlaying && focusedMode === "media") {
            focusedMode = "calendar"
        }
    }

    onPluggedInChanged: {
        if (hasBattery && batInitialized) {
            if (pluggedIn) {
                triggerToast("CHARGING " + batteryPercent + "%", "../icons/bat-chg-ink.svg", root.mintAccent, root.inkColor, 2400)
            } else if (batteryPercent <= 15) {
                triggerToast("LOW BATTERY " + batteryPercent + "%", "../icons/bat-low-ink.svg", root.coralAccent, root.inkColor, 2400)
            } else {
                triggerToast("ON BATTERY " + batteryPercent + "%", (root.isDark ? "../icons/bat-full-ink-chalk.svg" : "../icons/bat-full-ink.svg"), root.barMutedColor, root.inkColor, 2400)
            }
        }
    }

    onBatteryPercentChanged: {
        if (hasBattery && batInitialized) {
            if (!pluggedIn && batteryPercent <= 15 && (prevBatteryPct > 15 || prevBatteryPct < 0)) {
                triggerToast("LOW BATTERY " + batteryPercent + "%", "../icons/bat-low-ink.svg", root.coralAccent, root.inkColor, 2400)
            }
            prevBatteryPct = batteryPercent
        }
    }

    KeyIndicator.KeyState {
        id: capsKeyState
        key: Qt.Key_CapsLock
        onLockedChanged: {
            if (root.keysInitialized) {
                if (capsKeyState.locked) root.triggerToast("CAPS ON", "../icons/key-caps-ink.svg", root.signalYellow, root.inkColor, 2000)
                else root.triggerToast("CAPS OFF", (root.isDark ? "../icons/key-caps-ink-chalk.svg" : "../icons/key-caps-ink.svg"), root.barMutedColor, root.inkColor, 2000)
            }
        }
    }

    KeyIndicator.KeyState {
        id: numKeyState
        key: Qt.Key_NumLock
        onLockedChanged: {
            if (root.keysInitialized) {
                if (numKeyState.locked) root.triggerToast("NUM ON", "../icons/key-num-ink.svg", root.signalYellow, root.inkColor, 2000)
                else root.triggerToast("NUM OFF", (root.isDark ? "../icons/key-num-ink-chalk.svg" : "../icons/key-num-ink.svg"), root.barMutedColor, root.inkColor, 2000)
            }
        }
    }

    PlasmaNM.EnabledConnections {
        id: nmEnabledConn
        onWirelessEnabledChanged: {
            if (root.connInitialized && nmEnabledConn.wirelessEnabled !== root.lastWifiEnabled) {
                root.lastWifiEnabled = nmEnabledConn.wirelessEnabled
                if (!nmEnabledConn.wirelessEnabled) {
                    root.triggerToast("WI-FI OFF", (root.isDark ? "../icons/wifi-ink-chalk.svg" : "../icons/wifi-ink.svg"), root.barMutedColor, root.inkColor, 2200)
                }
            }
        }
    }

    PlasmaNM.NetworkStatus {
        id: nmNetStatus
        onActiveConnectionsChanged: {
            var isConn = String(nmNetStatus.activeConnections || "").indexOf("Connected") !== -1
            if (root.connInitialized && isConn && !root.lastNetConnected) {
                root.triggerToast("WI-FI CONNECTED", "../icons/wifi-ink.svg", root.signalYellow, root.inkColor, 2200)
            }
            root.lastNetConnected = isConn
        }
    }

    Connections {
        target: BluezQt.Manager
        ignoreUnknownSignals: true
        function onBluetoothOperationalChanged(op) {
            var nowOp = Boolean(BluezQt.Manager.bluetoothOperational)
            if (root.connInitialized && nowOp !== root.lastBtOperational) {
                root.lastBtOperational = nowOp
                if (nowOp) root.triggerToast("BT ON", "../icons/bt-ink.svg", root.skyAccent, root.inkColor, 2200)
                else root.triggerToast("BT OFF", (root.isDark ? "../icons/bt-ink-chalk.svg" : "../icons/bt-ink.svg"), root.barMutedColor, root.inkColor, 2200)
            }
        }
        function onConnectedDevicesChanged() {
            root.syncBtConnectedToast()
        }
    }

    Plasma5Support.DataSource {
        id: camProbe
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (raw.length > 0) {
                try {
                    var obj = JSON.parse(raw)
                    var nxt = Boolean(obj.camera_active)
                    if (root.camInitialized && nxt !== root.camActive) {
                        root.camActive = nxt
                        root.triggerToast(nxt ? "CAMERA ACTIVE" : "CAMERA OFF", nxt ? "../icons/cam-ink.svg" : (root.isDark ? "../icons/cam-ink-chalk.svg" : "../icons/cam-ink.svg"), nxt ? root.signalYellow : root.barMutedColor, root.inkColor, 2200)
                    } else {
                        root.camActive = nxt
                    }
                    root.camInitialized = true
                } catch (e) {
                }
            }
            disconnectSource(sourceName)
        }
    }

    Timer {
        interval: 12000
        running: root.privacyEnabled
        repeat: true
        triggeredOnStart: true
        onTriggered: camProbe.connectSource("python3 " + root.shellQuote(root.privacyScript))
    }

    Plasma5Support.DataSource {
        id: updatesProbe
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (raw.length > 0) {
                try {
                    var obj = JSON.parse(raw)
                    var nxtState = String(obj.state || "idle")
                    var nxtCount = Number(obj.count || 0)
                    var prevState = root.updateState
                    root.updateState = nxtState
                    root.updateCount = nxtCount
                    if (root.updatesInitialized && nxtState !== "unsupported") {
                        if (nxtState === "done" && prevState !== "done") {
                            root.triggerToast("SYSTEM UPDATED", "../icons/check-ink.svg", root.mintAccent, root.inkColor, 3000)
                        } else if (nxtState === "error" && prevState !== "error") {
                            root.triggerToast("UPDATE CHECK ERR", "../icons/update-ink.svg", root.coralAccent, root.inkColor, 3000)
                        }
                    }
                    root.updatesInitialized = true
                } catch (e) {
                }
            }
            disconnectSource(sourceName)
        }
    }

    Timer {
        id: updatesBootTimer
        interval: 15000
        running: true
        repeat: false
        onTriggered: updatesProbe.connectSource("python3 " + root.shellQuote(root.updatesScript))
    }

    Timer {
        interval: 3600000
        running: true
        repeat: true
        onTriggered: updatesProbe.connectSource("python3 " + root.shellQuote(root.updatesScript) + " --force")
    }

    Plasma5Support.DataSource {
        id: plannerProbe
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (raw.length > 0) {
                try {
                    var obj = JSON.parse(raw)
                    if (obj.tasks !== undefined) root.plannerTasks = obj.tasks
                    if (obj.events !== undefined) root.plannerEvents = obj.events
                } catch (e) {
                }
            }
            disconnectSource(sourceName)
        }
    }

    Timer {
        interval: 350
        running: true
        repeat: false
        onTriggered: root.runPlanner("load")
    }

    Plasma5Support.DataSource {
        id: reminderProbe
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            var raw = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (raw.length > 0) {
                try {
                    var obj = JSON.parse(raw)
                    if (obj.due && obj.due.length > 0) {
                        root.runPlanner("load")
                        var first = obj.due[0]
                        var tStr = String(first.time || "")
                        var ttl = String(first.title || "Reminder")
                        var lbl = (tStr.length > 0 ? (tStr + " · ") : "") + ttl
                        if (obj.due.length > 1) {
                            lbl = lbl + " (+" + (obj.due.length - 1) + ")"
                        }
                        var dKey = String(first.date || root.makeDateKey(new Date().getFullYear(), new Date().getMonth(), new Date().getDate()))
                        root.triggerToast(lbl, "../icons/bell-ink.svg", root.signalYellow, root.inkColor, 4000, dKey)
                    }
                } catch (e) {
                }
            }
            disconnectSource(sourceName)
        }
    }

    Timer {
        id: reminderBootTimer
        interval: 10000
        running: true
        repeat: false
        onTriggered: {
            root.reminderBootDone = true
            root.lastCheckedMinute = Qt.formatDateTime(new Date(), "yyyy-MM-dd HH:mm")
            root.runDueCheck()
        }
    }

    Timer {
        interval: 900
        running: true
        repeat: false
        onTriggered: {
            root.prevBatteryPct = root.batteryPercent
            root.lastWifiEnabled = nmEnabledConn.wirelessEnabled
            root.lastNetConnected = String(nmNetStatus.activeConnections || "").indexOf("Connected") !== -1
            root.lastBtOperational = Boolean(BluezQt.Manager.bluetoothOperational)
            root.lastBtConnectedNames = root.btConnectedNames().join("|")
            root.keysInitialized = true
            root.batInitialized = true
            root.connInitialized = true
        }
    }

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: {
            var now = new Date()
            root.syncClockDisplay(now)
            var minKey = Qt.formatDateTime(now, "yyyy-MM-dd HH:mm")
            if (root.reminderBootDone && minKey !== root.lastCheckedMinute) {
                root.lastCheckedMinute = minKey
                root.runDueCheck()
                root.refreshClockFormat()
            }
            if (now.getDate() !== root.lastCalDay && root.calYear === now.getFullYear() && root.calMonth === now.getMonth()) {
                root.rebuildCalendar(true)
            }
            if (root.timerRunning) {
                root.syncTimerFromClock()
            }
        }
    }

    Timer {
        id: hudHideTimer
        interval: 2200
        onTriggered: root.hudVisible = false
    }

    Timer {
        id: toastHideTimer
        interval: 2500
        onTriggered: {
            root.toastVisible = false
            root.reminderToastDateKey = ""
        }
    }

    component SatChip: SlabBox {
        id: chip
        property string mode: "media"
        width: 32
        height: 32
        radius: root.rCard
        shadowOffset: 2
        borderWidth: 2
        borderColor: chip.chipColored ? root.cInkOnAccent : root.frameColor
        pressed: chipMouse.pressed
        hovered: chipMouse.containsMouse
        hoverLiftX: 1
        readonly property bool activeAlert: root.modeHasAlert(mode)
        readonly property bool chipColored: chip.activeAlert || (chip.mode === "media" && root.focusedMode === "media") || (chip.mode === "timer" && root.focusedMode === "timer")
        readonly property color activeFill: chip.mode === "timer" ? root.mintAccent : root.coralAccent
        readonly property color activeHoverFill: chip.mode === "timer" ? root.mintHoverTint : root.coralHoverTint
        readonly property bool useDarkIcon: !root.isDark || chip.chipColored
        fillColor: chip.chipColored ? (chipMouse.containsMouse ? chip.activeHoverFill : chip.activeFill) : (chipMouse.containsMouse ? root.barHoverColor : root.barBgColor)

        SlabIcon {
            width: 18
            height: 18
            sourceSize.width: Math.round(18 * (Screen.devicePixelRatio || 1))
            sourceSize.height: Math.round(18 * (Screen.devicePixelRatio || 1))
            anchors.centerIn: parent
            source: Qt.resolvedUrl(root.satIconFile(chip.mode, chip.useDarkIcon))
        }

        MouseArea {
            id: chipMouse
            anchors.fill: parent
            hoverEnabled: true
            onClicked: root.activateSatellite(chip.mode)
        }
    }

    compactRepresentation: Item {
        id: compactBox
        readonly property int pillH: root.alertVisible ? 34 : 30
        readonly property bool idleSplitActive: !root.alertVisible && !root.hudVisible && !root.toastVisible && root.focusedMode !== "media" && root.focusedMode !== "timer"
        readonly property int splitBoundX: Math.max(1, Math.min(mainPill.width - 1, Math.round(mainContentRow.x + idleCompactRow.x + idleMidDiv.x)))
        function syncPillHover() {
            root.centerPillHovered = centerMouse.containsMouse || (idleSplitActive && (clockDateZone.containsMouse || weatherZone.containsMouse))
        }
        readonly property int chipPad: 6
        readonly property int textPad: 12
        readonly property int groupGap: 8
        readonly property bool hasLeadingBadge: !root.alertVisible && (root.effectivePrivacy || root.updateState === "updating")
        readonly property int pillLeftPad: root.alertVisible ? chipPad : ((hasLeadingBadge || root.hudVisible === false && (root.toastVisible || root.focusedMode === "media")) ? chipPad : textPad)
        readonly property int pillRightPad: root.alertVisible ? chipPad : textPad
        readonly property int privBlockW: (!root.alertVisible && root.effectivePrivacy) ? Math.round(privBadge.width + groupGap) : 0
        readonly property int updBlockW: (!root.alertVisible && root.updateState === "updating") ? Math.round(updBadge.width + groupGap) : 0
        readonly property int activeContentW: root.alertVisible ? 328 : (root.hudVisible ? 204 : (root.toastVisible ? Math.round(eventToastRow.implicitWidth) : (root.focusedMode === "media" ? Math.round(mediaCompactRow.implicitWidth) : (root.focusedMode === "timer" ? Math.round(timerCompactRow.implicitWidth) : Math.round(idleCompactRow.implicitWidth)))))
        readonly property int targetPillW: Math.round(activeContentW + pillLeftPad + pillRightPad + privBlockW + updBlockW)
        property int centerPillW: targetPillW
        readonly property int targetRowW: root.alertVisible ? 348 : Math.round(34 + 8 + targetPillW + 8 + 32 + 8)
        property int slotW: targetRowW

        onTargetRowWChanged: {
            if (targetRowW >= slotW) {
                slotShrinkTimer.stop()
                slotW = targetRowW
            } else {
                slotShrinkTimer.restart()
            }
        }

        Timer {
            id: slotShrinkTimer
            interval: 200
            repeat: false
            onTriggered: compactBox.slotW = compactBox.targetRowW
        }

        Component.onCompleted: compactBox.slotW = compactBox.targetRowW

        Text {
            id: mediaTitleMeasure
            visible: false
            text: root.mediaTitle
            font.family: root.uiFont
            font.pixelSize: 12
            font.weight: Font.DemiBold
            font.hintingPreference: Font.PreferDefaultHinting
            renderType: Text.NativeRendering
        }

        implicitWidth: slotW
        implicitHeight: parent ? parent.height : 36
        Layout.minimumWidth: slotW
        Layout.preferredWidth: slotW
        Layout.maximumWidth: slotW
        Layout.minimumHeight: 36
        Layout.preferredHeight: 36
        Layout.maximumHeight: 36

        Behavior on centerPillW {
            NumberAnimation {
                duration: 180
                easing.type: Easing.OutQuint
            }
        }

        Row {
            anchors.centerIn: parent
            anchors.verticalCenterOffset: 0
            spacing: root.alertVisible ? 0 : 8

            Item {
                width: 34
                height: 32
                visible: !root.alertVisible
                anchors.verticalCenter: parent.verticalCenter

                SatChip {
                    x: 2
                    y: 1
                    mode: root.leftSatMode
                    onHoveredChanged: root.leftSatHovered = hovered
                }
            }

            Item {
                id: centerSlot
                width: compactBox.centerPillW
                height: compactBox.pillH
                anchors.verticalCenter: parent.verticalCenter

                Kirigami.ShadowedRectangle {
                    x: root.alertVisible ? 3 : 2
                    y: root.alertVisible ? 3 : 2
                    width: parent.width
                    height: parent.height
                    radius: root.rCard
                    shadow.size: 0
                    color: root.shadowHardColor
                }

                Kirigami.ShadowedRectangle {
                    id: mainPill
                    x: centerMouse.pressed ? 2 : (centerMouse.containsMouse ? -1 : 0)
                    y: centerMouse.pressed ? 2 : (centerMouse.containsMouse ? -1 : 0)
                    width: parent.width
                    height: parent.height
                    radius: root.rCard
                    shadow.size: 0
                    color: (!compactBox.idleSplitActive && centerMouse.containsMouse) ? root.barHoverColor : root.barBgColor
                    border.color: root.frameColor
                    border.width: 2
                    clip: true
                    Behavior on x {
                        NumberAnimation {
                            duration: centerMouse.pressed ? 55 : 130
                            easing.type: centerMouse.pressed ? Easing.OutQuad : (centerMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                        }
                    }
                    Behavior on y {
                        NumberAnimation {
                            duration: centerMouse.pressed ? 55 : 130
                            easing.type: centerMouse.pressed ? Easing.OutQuad : (centerMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                        }
                    }
                    Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }

                    Kirigami.ShadowedRectangle {
                        visible: compactBox.idleSplitActive
                        opacity: clockDateZone.containsMouse ? 1.0 : 0.0
                        x: 3
                        y: 3
                        width: Math.max(8, compactBox.splitBoundX - 5)
                        height: Math.max(8, mainPill.height - 6)
                        radius: 6
                        shadow.size: 0
                        border.width: 0
                        color: root.barHoverColor
                        Behavior on opacity { NumberAnimation { duration: 110; easing.type: Easing.OutCubic } }
                    }

                    Kirigami.ShadowedRectangle {
                        visible: compactBox.idleSplitActive
                        opacity: weatherZone.containsMouse ? 1.0 : 0.0
                        x: compactBox.splitBoundX + 2
                        y: 3
                        width: Math.max(8, mainPill.width - x - 3)
                        height: Math.max(8, mainPill.height - 6)
                        radius: 6
                        shadow.size: 0
                        border.width: 0
                        color: root.barHoverColor
                        Behavior on opacity { NumberAnimation { duration: 110; easing.type: Easing.OutCubic } }
                    }

                    RowLayout {
                        id: mainContentRow
                        anchors.fill: parent
                        anchors.leftMargin: compactBox.pillLeftPad
                        anchors.rightMargin: compactBox.pillRightPad
                        spacing: compactBox.groupGap

                        RowLayout {
                            id: notifToastRow
                            visible: root.alertVisible
                            Layout.fillWidth: true
                            spacing: 8

                            Kirigami.ShadowedRectangle {
                                width: 24
                                height: 24
                                radius: root.rCtrl
                                shadow.size: 0
                                color: root.signalYellow
                                border.color: root.frameColor
                                border.width: 1
                                Kirigami.Icon {
                                    width: 16
                                    height: 16
                                    anchors.centerIn: parent
                                    source: root.alertIcon.length > 0 ? root.alertIcon : "notifications"
                                    fallback: "notifications"
                                }
                            }

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 0
                                Text {
                                    Layout.fillWidth: true
                                    text: root.alertTitle
                                    color: root.inkColor
                                    font.family: root.uiFont
                                    font.pixelSize: 12
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                    elide: Text.ElideRight
                                }
                                Text {
                                    visible: root.alertBody.length > 0
                                    Layout.fillWidth: true
                                    text: root.alertBody
                                    color: root.mutedInk
                                    font.family: root.uiFont
                                    font.pixelSize: 11
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                    elide: Text.ElideRight
                                }
                            }

                            SlabBox {
                                width: 20
                                height: 20
                                radius: root.rMicro
                                borderWidth: 1
                                borderColor: root.frameColor
                                shadowOffset: 2
                                fillColor: alertCloseMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                pressed: alertCloseMouse.pressed
                                hovered: alertCloseMouse.containsMouse
                                z: 5
                                SlabIcon {
                                    width: 12
                                    height: 12
                                    anchors.centerIn: parent
                                    source: Qt.resolvedUrl((root.isDark ? "../icons/close-ink-chalk.svg" : "../icons/close-ink.svg"))
                                }
                                MouseArea {
                                    id: alertCloseMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: {
                                        root.alertVisible = false
                                        if (notifLoader.item) notifLoader.item.dismissLatest()
                                    }
                                }
                            }
                        }

                        Kirigami.ShadowedRectangle {
                            id: privBadge
                            visible: root.effectivePrivacy && !root.alertVisible
                            width: Math.round(privInnerRow.implicitWidth + 12)
                            height: 20
                            radius: 6
                            border.width: 0
                            shadow.size: 0
                            color: (root.camActive && !root.micActive) ? root.signalYellow : root.coralAccent
                            Row {
                                id: privInnerRow
                                anchors.centerIn: parent
                                spacing: 4
                                SlabIcon {
                                    visible: root.camActive
                                    width: 13
                                    height: 13
                                    sourceSize.width: Math.round(13 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(13 * (Screen.devicePixelRatio || 1))
                                    anchors.verticalCenter: parent.verticalCenter
                                    source: Qt.resolvedUrl("../icons/cam-ink.svg")
                                }
                                SlabIcon {
                                    visible: root.micActive
                                    width: 13
                                    height: 13
                                    sourceSize.width: Math.round(13 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(13 * (Screen.devicePixelRatio || 1))
                                    anchors.verticalCenter: parent.verticalCenter
                                    source: Qt.resolvedUrl("../icons/mic-ink.svg")
                                }
                                Text {
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: (root.camActive && root.micActive) ? "LIVE" : (root.camActive ? "CAM" : "MIC")
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }
                            }
                        }

                        Kirigami.ShadowedRectangle {
                            id: updBadge
                            visible: !root.alertVisible && root.updateState === "updating"
                            width: Math.round(updInnerRow.implicitWidth + 12)
                            height: 20
                            radius: 6
                            border.width: 0
                            shadow.size: 0
                            color: root.cyanAccent
                            Row {
                                id: updInnerRow
                                anchors.centerIn: parent
                                spacing: 4
                                SlabIcon {
                                    width: 12
                                    height: 12
                                    sourceSize.width: Math.round(12 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(12 * (Screen.devicePixelRatio || 1))
                                    anchors.verticalCenter: parent.verticalCenter
                                    source: Qt.resolvedUrl("../icons/update-ink.svg")
                                }
                                Text {
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: "UPDATING"
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }
                            }
                        }

                        RowLayout {
                            id: volumeCompactRow
                            visible: !root.alertVisible && root.hudVisible
                            Layout.fillWidth: true
                            spacing: 8

                            Row {
                                Layout.alignment: Qt.AlignVCenter
                                spacing: 6
                                SlabIcon {
                                    width: 16
                                    height: 16
                                    sourceSize.width: Math.round(16 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(16 * (Screen.devicePixelRatio || 1))
                                    anchors.verticalCenter: parent.verticalCenter
                                    source: Qt.resolvedUrl(root.volumeIconFile(root.volPercent, root.volMuted))
                                }
                                Text {
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: root.volMuted ? "MUTE" : "VOL"
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }
                            }

                            Item {
                                id: hudSegTrack
                                Layout.fillWidth: true
                                Layout.alignment: Qt.AlignVCenter
                                height: 12

                                Row {
                                    anchors.fill: parent
                                    spacing: 3
                                    Repeater {
                                        model: 10
                                        Kirigami.ShadowedRectangle {
                                            width: Math.max(4, Math.floor((hudSegTrack.width - 27) / 10))
                                            height: 12
                                            radius: 3
                                            shadow.size: 0
                                            color: (!root.volMuted && Math.ceil(root.volPercent / 10) > index) ? (index >= 7 ? root.coralAccent : root.inkColor) : root.barMutedColor
                                            Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                                        }
                                    }
                                }
                            }

                            Text {
                                Layout.alignment: Qt.AlignVCenter
                                horizontalAlignment: Text.AlignRight
                                text: root.volPercent + "%"
                                color: root.inkColor
                                font.family: root.monoFont
                                font.pixelSize: 12
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                        }

                        Row {
                            id: eventToastRow
                            visible: !root.alertVisible && !root.hudVisible && root.toastVisible
                            Layout.alignment: Qt.AlignVCenter
                            spacing: 8

                            Kirigami.ShadowedRectangle {
                                width: 20
                                height: 20
                                radius: 6
                                border.width: 0
                                shadow.size: 0
                                anchors.verticalCenter: parent.verticalCenter
                                color: root.toastBgColor
                                SlabIcon {
                                    width: 14
                                    height: 14
                                    sourceSize.width: Math.round(14 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(14 * (Screen.devicePixelRatio || 1))
                                    anchors.centerIn: parent
                                    source: Qt.resolvedUrl(root.toastIcon)
                                }
                            }

                            Text {
                                id: toastTextRef
                                anchors.verticalCenter: parent.verticalCenter
                                text: root.toastText
                                color: root.inkColor
                                font.family: root.monoFont
                                font.pixelSize: 12
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }

                            Rectangle {
                                width: 1
                                height: 12
                                anchors.verticalCenter: parent.verticalCenter
                                color: root.subtleDivider
                            }

                            Text {
                                anchors.verticalCenter: parent.verticalCenter
                                text: root.clockText
                                color: root.inkColor
                                font.family: root.monoFont
                                font.pixelSize: 12
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                        }

                        Row {
                            id: mediaCompactRow
                            visible: !root.alertVisible && !root.hudVisible && !root.toastVisible && root.focusedMode === "media"
                            Layout.alignment: Qt.AlignVCenter
                            spacing: 8
                            Kirigami.ShadowedRectangle {
                                width: 20
                                height: 20
                                radius: root.rCtrl
                                border.width: 0
                                shadow.size: 0
                                anchors.verticalCenter: parent.verticalCenter
                                color: root.accentColor
                                Image {
                                    id: pillArtImg
                                    anchors.fill: parent
                                    visible: false
                                    cache: true
                                    asynchronous: true
                                    sourceSize.width: Math.round(20 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(20 * (Screen.devicePixelRatio || 1))
                                    source: root.cachedArtUrl
                                    fillMode: Image.PreserveAspectCrop
                                    smooth: true
                                    layer.enabled: true
                                    layer.smooth: true
                                    layer.textureSize: Qt.size(Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))), Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))))
                                }
                                Rectangle {
                                    id: pillArtMask
                                    anchors.fill: parent
                                    radius: root.rCtrl
                                    color: "#000000"
                                    visible: false
                                    layer.enabled: true
                                    layer.smooth: true
                                    layer.textureSize: Qt.size(Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))), Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))))
                                }
                                MultiEffect {
                                    anchors.fill: parent
                                    visible: pillArtImg.status === Image.Ready
                                    source: pillArtImg
                                    maskSource: pillArtMask
                                    maskEnabled: true
                                    maskThresholdMin: 0.5
                                    maskSpreadAtMin: 1.0
                                }
                                SlabIcon {
                                    width: 12
                                    height: 12
                                    anchors.centerIn: parent
                                    source: Qt.resolvedUrl("../icons/music-ink.svg")
                                    visible: pillArtImg.status !== Image.Ready
                                }
                                Rectangle {
                                    anchors.fill: parent
                                    radius: root.rCtrl
                                    color: "transparent"
                                    border.width: 1
                                    border.color: root.frameColor
                                    z: 50
                                }
                            }
                            Text {
                                id: mediaTitleRef
                                width: Math.min(140, Math.ceil(mediaTitleMeasure.implicitWidth))
                                anchors.verticalCenter: parent.verticalCenter
                                text: root.mediaTitle
                                color: root.inkColor
                                font.family: root.uiFont
                                font.pixelSize: 12
                                font.weight: Font.DemiBold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                                elide: Text.ElideRight
                            }
                            Row {
                                id: eqRow
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 2
                                property int tick: 0
                                Timer {
                                    interval: 220
                                    running: root.hasMediaPlaying
                                    repeat: true
                                    onTriggered: eqRow.tick = (eqRow.tick + 1) % 6
                                }
                                Repeater {
                                    model: 4
                                    Rectangle {
                                        width: 2
                                        height: root.hasMediaPlaying ? [7, 13, 10, 14][(eqRow.tick + index) % 4] : 5
                                        anchors.verticalCenter: parent.verticalCenter
                                        color: [root.coralAccent, root.inkColor, root.seaTealText, root.inkColor][index]
                                    }
                                }
                            }
                        }

                        Row {
                            id: timerCompactRow
                            visible: !root.alertVisible && !root.hudVisible && !root.toastVisible && root.focusedMode === "timer"
                            Layout.alignment: Qt.AlignVCenter
                            spacing: 8
                            Row {
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 6
                                Kirigami.ShadowedRectangle {
                                    width: 20
                                    height: 20
                                    radius: root.rCtrl
                                    shadow.size: 0
                                    border.width: 1
                                    border.color: root.frameColor
                                    anchors.verticalCenter: parent.verticalCenter
                                    color: (root.timerRunning && root.timerSeconds <= 60) ? root.coralAccent : root.signalYellow
                                    SlabIcon {
                                        width: 13
                                        height: 13
                                        sourceSize.width: Math.round(13 * (Screen.devicePixelRatio || 1))
                                        sourceSize.height: Math.round(13 * (Screen.devicePixelRatio || 1))
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl("../icons/timer-ink.svg")
                                    }
                                }
                                Kirigami.ShadowedRectangle {
                                    height: 22
                                    width: Math.round(timerCompactText.implicitWidth + 12)
                                    radius: root.rMicro
                                    shadow.size: 0
                                    border.width: 0
                                    anchors.verticalCenter: parent.verticalCenter
                                    color: (root.timerRunning && root.timerSeconds <= 60) ? root.coralAccent : root.signalYellow
                                    Text {
                                        id: timerCompactText
                                        anchors.centerIn: parent
                                        text: root.fmtTimer(root.timerSeconds > 0 ? root.timerSeconds : root.timerInitialSeconds)
                                        color: root.cInkOnAccent
                                        font.family: root.monoFont
                                        font.pixelSize: 12
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }
                                }
                            }
                            Rectangle {
                                width: 1
                                height: 12
                                anchors.verticalCenter: parent.verticalCenter
                                color: root.subtleDivider
                            }
                            Row {
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 3
                                Text {
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: root.clockText
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 12
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }
                                Text {
                                    visible: root.is12Hour
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: root.ampmText
                                    color: root.mutedInk
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }
                            }
                        }

                        Row {
                            id: idleCompactRow
                            visible: !root.alertVisible && !root.hudVisible && !root.toastVisible && root.focusedMode !== "media" && root.focusedMode !== "timer"
                            Layout.alignment: Qt.AlignVCenter
                            spacing: 8
                            Row {
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 3
                                Text {
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: root.clockText
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 12
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }
                                Text {
                                    visible: root.is12Hour
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: root.ampmText
                                    color: root.mutedInk
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }
                            }
                            Rectangle {
                                width: 1
                                height: 12
                                anchors.verticalCenter: parent.verticalCenter
                                color: root.subtleDivider
                            }
                            Text {
                                anchors.verticalCenter: parent.verticalCenter
                                text: root.dateShortText
                                color: (root.hasBattery && root.batteryPercent <= 15 && !root.pluggedIn) ? root.errorText : root.dateColor
                                font.family: root.monoFont
                                font.pixelSize: 11
                                font.weight: Font.DemiBold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                            Rectangle {
                                id: idleMidDiv
                                width: 1
                                height: 12
                                anchors.verticalCenter: parent.verticalCenter
                                color: root.subtleDivider
                            }
                            Row {
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 6
                                SlabIcon {
                                    width: 18
                                    height: 18
                                    anchors.verticalCenter: parent.verticalCenter
                                    sourceSize.width: Math.round(18 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(18 * (Screen.devicePixelRatio || 1))
                                    source: root.isDark ? Qt.resolvedUrl("../icons/weather-" + root.weatherIconName + "-dark.svg") : root.weatherIconUrl(root.weatherIconName)
                                }
                                Text {
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: (root.weatherNeedsCity || !root.weatherTempValid) ? "--°" : root.formatTemp(root.weatherTemp)
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 12
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }
                            }
                        }
                    }

                    MouseArea {
                        id: centerMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                        onContainsMouseChanged: {
                            compactBox.syncPillHover()
                            if (root.alertVisible) {
                                if (containsMouse) alertHideTimer.stop()
                                else alertHideTimer.restart()
                            }
                        }
                        onClicked: function(mouse) {
                            if (root.alertVisible) {
                                root.alertVisible = false
                                if (notifLoader.item) notifLoader.item.activateLatestToast()
                                return
                            }
                            if (root.toastVisible && root.reminderToastDateKey.length > 0) {
                                root.selectedDateKey = root.reminderToastDateKey
                                root.calSubView = 1
                                root.selectTab("calendar")
                                root.toastVisible = false
                                root.reminderToastDateKey = ""
                                if (!root.expanded) root.expanded = true
                                return
                            }
                            if (mouse.button === Qt.MiddleButton && mprisLoader.item) {
                                mprisLoader.item.playPause()
                            } else {
                                root.expanded = !root.expanded
                            }
                        }
                        onWheel: function(wheel) {
                            if (volumeLoader.item) {
                                if (wheel.angleDelta.y > 0) volumeLoader.item.stepUp()
                                else volumeLoader.item.stepDown()
                            }
                        }
                    }

                    MouseArea {
                        id: clockDateZone
                        visible: compactBox.idleSplitActive
                        x: 0
                        y: 0
                        width: compactBox.splitBoundX
                        height: mainPill.height
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                        onContainsMouseChanged: compactBox.syncPillHover()
                        onClicked: function(mouse) {
                            if (mouse.button === Qt.MiddleButton && mprisLoader.item) {
                                mprisLoader.item.playPause()
                                return
                            }
                            if (root.expanded && root.activeTab === "calendar") {
                                root.expanded = false
                            } else {
                                root.calSubView = 0
                                root.selectTab("calendar")
                                if (!root.expanded) root.expanded = true
                            }
                        }
                        onWheel: function(wheel) {
                            if (volumeLoader.item) {
                                if (wheel.angleDelta.y > 0) volumeLoader.item.stepUp()
                                else volumeLoader.item.stepDown()
                            }
                        }
                    }

                    MouseArea {
                        id: weatherZone
                        visible: compactBox.idleSplitActive
                        x: compactBox.splitBoundX
                        y: 0
                        width: Math.max(1, mainPill.width - compactBox.splitBoundX)
                        height: mainPill.height
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                        onContainsMouseChanged: compactBox.syncPillHover()
                        onClicked: function(mouse) {
                            if (mouse.button === Qt.MiddleButton && mprisLoader.item) {
                                mprisLoader.item.playPause()
                                return
                            }
                            if (root.expanded && root.activeTab === "weather") {
                                root.expanded = false
                            } else {
                                root.selectTab("weather")
                                if (!root.expanded) root.expanded = true
                            }
                        }
                        onWheel: function(wheel) {
                            if (volumeLoader.item) {
                                if (wheel.angleDelta.y > 0) volumeLoader.item.stepUp()
                                else volumeLoader.item.stepDown()
                            }
                        }
                    }
                }
            }

            SatChip {
                mode: root.rightSatMode
                visible: !root.alertVisible
                anchors.verticalCenter: parent.verticalCenter
                anchors.verticalCenterOffset: 1
                onHoveredChanged: root.rightSatHovered = hovered
            }
        }
    }

    fullRepresentation: Item {
        id: popupBody
        readonly property int targetW: 384
        readonly property int targetH: 282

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

        function popupNeedsSync(win) {
            if (!win) return false
            var wantFloating = Plasmoid.location === PlasmaCore.Types.Floating
            if (win.removeBorderStrategy !== undefined && win.removeBorderStrategy !== 0) return true
            if (win.floating !== undefined && Boolean(win.floating) !== wantFloating) return true
            if (win.animated !== undefined && !win.animated) return true
            return false
        }

        function enforceRoundedPopup() {
            var w = popupBody.Window.window
            if (!w) return
            var wantFloating = Plasmoid.location === PlasmaCore.Types.Floating
            if (w.removeBorderStrategy !== undefined && w.removeBorderStrategy !== 0) {
                w.removeBorderStrategy = 0
            }
            if (w.floating !== undefined && Boolean(w.floating) !== wantFloating) {
                w.floating = wantFloating
            }
            if (w.animated !== undefined && !w.animated) {
                w.animated = true
            }
        }

        Component.onCompleted: {
            enforceRoundedPopup()
        }
        Window.onWindowChanged: enforceRoundedPopup()
        Connections {
            target: root
            function onExpandedChanged() {
                if (root.expanded) {
                    if (popupBody.popupNeedsSync(popupBody.Window.window)) {
                        popupBody.enforceRoundedPopup()
                    }
                }
            }
            function onActiveTabChanged() {
                if (root.expanded) {
                    tabSwitchAnim.restart()
                } else {
                    tabSlideTx.x = 0
                    tabViewportInner.opacity = 1.0
                }
            }
        }
        Rectangle {
            anchors.fill: parent
            color: root.creamColor
            visible: Plasmoid.location === PlasmaCore.Types.Floating
        }

        Item {
            id: islandAnimWrap
            anchors.fill: parent
            opacity: 1.0

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: Plasmoid.location === PlasmaCore.Types.Floating ? 12 : 0
            spacing: 10

            RowLayout {
                Layout.fillWidth: true
                Layout.preferredHeight: 32
                spacing: 6

                Item {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 32

                    readonly property int tabW: Math.floor((width - 24 - 32) / 4)
                    readonly property int activeIdx: root.tabOrder.indexOf(root.activeTab)

                    Kirigami.ShadowedRectangle {
                        id: islandTabPill
                        x: parent.activeIdx * (parent.tabW + 6)
                        y: 0
                        width: parent.tabW
                        height: 32
                        radius: root.rCtrl
                        shadow.size: 0
                        color: root.signalYellow
                        border.color: root.frameColor
                        border.width: 2
                        Behavior on x { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
                        Behavior on width { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
                    }

                    Row {
                        spacing: 6
                        Repeater {
                            model: [
                                { id: "media", label: "MEDIA", icon: "../icons/music-ink.svg" },
                                { id: "weather", label: "WEATHER", icon: "../icons/weather-clear-day-ink.svg" },
                                { id: "calendar", label: "CALENDAR", icon: "../icons/calendar-ink.svg" },
                                { id: "timer", label: "TIMER", icon: "../icons/timer-ink.svg" }
                            ]
                            Kirigami.ShadowedRectangle {
                                width: parent.parent.tabW
                                height: 32
                                radius: root.rCtrl
                                shadow.size: 0
                                color: statTabMouse.containsMouse && root.activeTab !== modelData.id ? root.selectionSoft : Qt.alpha(root.selectionSoft, 0)
                                border.color: "transparent"
                                border.width: 0
                                Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                                Row {
                                    anchors.centerIn: parent
                                    spacing: 3
                                    SlabIcon {
                                        width: 14
                                        height: 14
                                        anchors.verticalCenter: parent.verticalCenter
                                        source: Qt.resolvedUrl(modelData.id === "weather" ? (root.activeTab === "weather" ? "../icons/weather-" + root.weatherIconName + ".svg" : (root.isDark ? "../icons/weather-" + root.weatherIconName + "-dark.svg" : "../icons/weather-" + root.weatherIconName + ".svg")) : (root.activeTab === modelData.id ? modelData.icon : (root.isDark ? String(modelData.icon).replace("-ink.svg", "-ink-chalk.svg") : modelData.icon)))
                                    }
                                    Text {
                                        anchors.verticalCenter: parent.verticalCenter
                                        text: modelData.label
                                        color: root.activeTab === modelData.id ? root.cInkOnAccent : root.inkColor
                                        font.family: root.uiFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }
                                }
                                MouseArea {
                                    id: statTabMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: root.selectTab(modelData.id)
                                }
                            }
                        }
                    }

                    SlabBox {
                        x: parent.width - 32
                        y: 0
                        width: 32
                        height: 32
                        radius: root.rCtrl
                        shadowOffset: 2
                        borderWidth: 2
                        borderColor: root.frameColor
                        fillColor: closeChipMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                        pressed: closeChipMouse.pressed
                        hovered: closeChipMouse.containsMouse
                        SlabIcon {
                            width: 15
                            height: 15
                            anchors.centerIn: parent
                            source: Qt.resolvedUrl((root.isDark ? "../icons/close-ink-chalk.svg" : "../icons/close-ink.svg"))
                        }
                        MouseArea {
                            id: closeChipMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            onClicked: root.expanded = false
                        }
                    }
                }
            }

            Item {
                id: tabViewport
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true

                ParallelAnimation {
                    id: tabSwitchAnim
                    NumberAnimation {
                        target: tabSlideTx
                        property: "x"
                        from: root.tabDirection * 12
                        to: 0
                        duration: 110
                        easing.type: Easing.OutCubic
                    }
                    NumberAnimation {
                        target: tabViewportInner
                        property: "opacity"
                        from: 0.2
                        to: 1.0
                        duration: 110
                        easing.type: Easing.OutCubic
                    }
                }

                Item {
                    id: tabViewportInner
                    anchors.fill: parent
                    anchors.margins: 2
                    transform: Translate {
                        id: tabSlideTx
                        x: 0
                    }

                ColumnLayout {
                    anchors.fill: parent
                    visible: root.activeTab === "media"
                    spacing: 8

                    Item {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.minimumHeight: 164

                        Kirigami.ShadowedRectangle {
                            x: 3
                            y: 3
                            width: parent.width - 3
                            height: parent.height - 3
                            radius: root.rInner
                            shadow.size: 0
                            color: root.shadowHardColor
                        }

                        Item {
                            id: heroCard
                            x: 0
                            y: 0
                            width: parent.width - 3
                            height: parent.height - 3

                            Kirigami.ShadowedRectangle {
                                anchors.fill: parent
                                radius: root.rInner
                                shadow.size: 0
                                color: root.mediaBaseColor
                            }

                            Item {
                                id: artClipContainer
                                anchors.fill: parent
                                anchors.margins: 2
                                clip: true

                                Kirigami.ShadowedRectangle {
                                    anchors.fill: parent
                                    radius: Math.max(2, root.rInner - 2)
                                    shadow.size: 0
                                    color: root.mediaBaseColor
                                    visible: heroArtImg.status !== Image.Ready

                                    Kirigami.ShadowedRectangle {
                                        x: -24
                                        y: -28
                                        width: 168
                                        height: 168
                                        radius: 84
                                        shadow.size: 0
                                        color: root.mediaDiscColor
                                        border.color: root.signalYellow
                                        border.width: 3
                                    }
                                    Kirigami.ShadowedRectangle {
                                        x: parent.width - 134
                                        y: -18
                                        width: 112
                                        height: 112
                                        radius: 56
                                        shadow.size: 0
                                        color: root.lilacAccent
                                        border.color: root.frameColor
                                        border.width: 2
                                        Kirigami.ShadowedRectangle {
                                            width: 42
                                            height: 42
                                            radius: 21
                                            shadow.size: 0
                                            anchors.centerIn: parent
                                            color: root.signalYellow
                                            border.color: root.frameColor
                                            border.width: 2
                                        }
                                    }
                                    Kirigami.ShadowedRectangle {
                                        x: 18
                                        y: 26
                                        width: 90
                                        height: 8
                                        radius: 4
                                        shadow.size: 0
                                        color: root.cyanAccent
                                        opacity: 0.75
                                    }
                                    Kirigami.ShadowedRectangle {
                                        x: 18
                                        y: 42
                                        width: 58
                                        height: 6
                                        radius: 3
                                        shadow.size: 0
                                        color: root.creamColor
                                        opacity: 0.4
                                    }
                                }

                                Image {
                                    id: heroArtImg
                                    anchors.fill: parent
                                    visible: false
                                    cache: true
                                    asynchronous: true
                                    sourceSize.width: Math.round(360 * (Screen.devicePixelRatio || 1))
                                    sourceSize.height: Math.round(360 * (Screen.devicePixelRatio || 1))
                                    source: root.cachedArtUrl
                                    fillMode: Image.PreserveAspectCrop
                                    smooth: true
                                    layer.enabled: true
                                    layer.smooth: true
                                    layer.textureSize: Qt.size(Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))), Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))))
                                }

                                Rectangle {
                                    id: heroArtMask
                                    anchors.fill: parent
                                    radius: Math.max(2, root.rInner - 2)
                                    color: "#000000"
                                    visible: false
                                    layer.enabled: true
                                    layer.smooth: true
                                    layer.textureSize: Qt.size(Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))), Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))))
                                }

                                MultiEffect {
                                    anchors.fill: parent
                                    visible: heroArtImg.status === Image.Ready
                                    source: heroArtImg
                                    maskSource: heroArtMask
                                    maskEnabled: true
                                    maskThresholdMin: 0.5
                                    maskSpreadAtMin: 1.0
                                }

                                Rectangle {
                                    anchors.fill: parent
                                    radius: Math.max(2, root.rInner - 2)
                                    gradient: Gradient {
                                        GradientStop { position: 0.0; color: Qt.rgba(28 / 255, 27 / 255, 25 / 255, 0.20) }
                                        GradientStop { position: 0.5; color: Qt.rgba(28 / 255, 27 / 255, 25 / 255, 0.62) }
                                        GradientStop { position: 1.0; color: Qt.rgba(28 / 255, 27 / 255, 25 / 255, 0.92) }
                                    }
                                }
                            }

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 12
                                spacing: 6
                                z: 5

                                RowLayout {
                                    Layout.fillWidth: true
                                    Kirigami.ShadowedRectangle {
                                        width: 26
                                        height: 26
                                        radius: 13
                                        shadow.size: 0
                                        color: root.signalYellow
                                        border.color: root.frameColor
                                        border.width: 2
                                        SlabIcon {
                                            width: 16
                                            height: 16
                                            anchors.centerIn: parent
                                            source: Qt.resolvedUrl("../icons/music-ink.svg")
                                        }
                                    }
                                    Item { Layout.fillWidth: true }
                                    SlabBox {
                                        height: 24
                                        width: outRow.implicitWidth + 14
                                        radius: root.rCtrl
                                        shadowOffset: 2
                                        fillColor: outMuteMouse.containsMouse ? root.selectionSoft : root.creamColor
                                        borderColor: root.frameColor
                                        borderWidth: 2
                                        pressed: outMuteMouse.pressed
                                        hovered: outMuteMouse.containsMouse
                                        Row {
                                            id: outRow
                                            anchors.centerIn: parent
                                            spacing: 5
                                            SlabIcon {
                                                width: 15
                                                height: 15
                                                anchors.verticalCenter: parent.verticalCenter
                                                source: Qt.resolvedUrl(root.volumeIconFile(root.volPercent, root.volMuted))
                                            }
                                            Text {
                                                anchors.verticalCenter: parent.verticalCenter
                                                width: Math.min(implicitWidth, 170)
                                                elide: Text.ElideRight
                                                text: root.volMuted ? "Muted" : root.audioSinkName
                                                color: root.inkColor
                                                font.family: root.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }
                                        }
                                        MouseArea {
                                            id: outMuteMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: {
                                                if (volumeLoader.item) volumeLoader.item.toggleMute()
                                            }
                                        }
                                    }
                                }

                                Item { Layout.fillHeight: true }

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 10

                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 2
                                        Text {
                                            Layout.fillWidth: true
                                            text: root.mediaTitle
                                            color: root.isDark ? root.inkColor : root.creamColor
                                            font.family: root.uiFont
                                            font.pixelSize: 15
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            elide: Text.ElideRight
                                        }
                                        Text {
                                            Layout.fillWidth: true
                                            text: root.mediaArtist
                                            color: root.mediaArtistColor
                                            font.family: root.uiFont
                                            font.pixelSize: 13
                                            font.weight: Font.DemiBold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            elide: Text.ElideRight
                                        }
                                    }

                                    SlabBox {
                                        width: 44
                                        height: 44
                                        radius: root.rCard
                                        shadowOffset: 2
                                        borderWidth: 2
                                        borderColor: root.frameColor
                                        pressed: heroPlayMouse.pressed
                                        hovered: heroPlayMouse.containsMouse
                                        fillColor: heroPlayMouse.containsMouse ? root.yellowHoverTint : root.signalYellow
                                        SlabIcon {
                                            width: 20
                                            height: 20
                                            anchors.centerIn: parent
                                            source: Qt.resolvedUrl(root.hasMediaPlaying ? "../icons/pause-ink.svg" : "../icons/play-ink.svg")
                                        }
                                        MouseArea {
                                            id: heroPlayMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: {
                                                if (mprisLoader.item) mprisLoader.item.playPause()
                                            }
                                        }
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 28
                                    spacing: 6

                                    SlabBox {
                                        width: 30
                                        height: 28
                                        radius: root.rCard
                                        shadowOffset: 2
                                        borderWidth: 1
                                        borderColor: root.frameColor
                                        fillColor: prevMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                        pressed: prevMouse.pressed
                                        hovered: prevMouse.containsMouse
                                        SlabIcon {
                                            width: 17
                                            height: 17
                                            anchors.centerIn: parent
                                            source: Qt.resolvedUrl((root.isDark ? "../icons/prev-ink-chalk.svg" : "../icons/prev-ink.svg"))
                                        }
                                        MouseArea {
                                            id: prevMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: {
                                                if (mprisLoader.item) mprisLoader.item.previous()
                                            }
                                        }
                                    }

                                    Item {
                                        Layout.fillWidth: true
                                        height: 22

                                        Canvas {
                                            id: waveCanvas
                                            anchors.fill: parent
                                            property real wavePhase: 0.0
                                            readonly property real displayProgress: root.hasMediaPlayer && root.mediaLenMicros > 0 ? root.mediaProgress : 0.36

                                            onDisplayProgressChanged: requestPaint()
                                            onWavePhaseChanged: requestPaint()
                                            onWidthChanged: requestPaint()
                                            onHeightChanged: requestPaint()

                                            Timer {
                                                id: waveTimer
                                                interval: 33
                                                running: root.hasMediaPlaying && root.expanded && root.activeTab === "media"
                                                repeat: true
                                                onTriggered: waveCanvas.wavePhase = (waveCanvas.wavePhase + 0.18) % (Math.PI * 2)
                                            }

                                            onPaint: {
                                                var ctx = getContext("2d")
                                                ctx.clearRect(0, 0, width, height)
                                                var cy = height / 2
                                                var pad = 6
                                                var trackW = Math.max(10, width - pad * 2)
                                                var splitX = pad + trackW * Math.max(0, Math.min(1, displayProgress))

                                                ctx.strokeStyle = "rgba(251, 247, 240, 0.35)"
                                                ctx.lineWidth = 2.0
                                                ctx.lineCap = "round"
                                                ctx.beginPath()
                                                ctx.moveTo(splitX, cy)
                                                ctx.lineTo(pad + trackW, cy)
                                                ctx.stroke()

                                                ctx.strokeStyle = root.hasMediaPlaying ? root.coralAccent : (root.isDark ? "#F4EFE6" : root.creamColor)
                                                ctx.lineWidth = 2.5
                                                ctx.lineCap = "round"
                                                ctx.lineJoin = "round"
                                                ctx.beginPath()
                                                var amp = root.hasMediaPlaying ? 3.2 : 2.2
                                                var freq = 0.26
                                                for (var px = pad; px <= splitX; px += 2) {
                                                    var py = cy + Math.sin((px - pad) * freq - wavePhase) * amp
                                                    if (px === pad) ctx.moveTo(px, py)
                                                    else ctx.lineTo(px, py)
                                                }
                                                ctx.stroke()
                                            }
                                        }

                                        Kirigami.ShadowedRectangle {
                                            width: 10
                                            height: 16
                                            radius: 5
                                            shadow.size: 0
                                            anchors.verticalCenter: parent.verticalCenter
                                            x: Math.max(1, Math.min(parent.width - width - 1, Math.round(6 + (parent.width - 12) * waveCanvas.displayProgress - width / 2)))
                                            color: root.isDark ? "#F4EFE6" : root.creamColor
                                            border.color: root.frameColor
                                            border.width: 2
                                            Behavior on x {
                                                enabled: !seekMouse.dragging
                                                NumberAnimation { duration: 130; easing.type: Easing.OutCubic }
                                            }
                                        }

                                        MouseArea {
                                            id: seekMouse
                                            readonly property bool dragging: pressed
                                            anchors.fill: parent
                                            onPressed: function(mouse) {
                                                if (mprisLoader.item) mprisLoader.item.seekToFraction((mouse.x - 6) / Math.max(1, width - 12))
                                            }
                                            onPositionChanged: function(mouse) {
                                                if (pressed && mprisLoader.item) mprisLoader.item.seekToFraction((mouse.x - 6) / Math.max(1, width - 12))
                                            }
                                        }
                                    }

                                    SlabBox {
                                        width: 30
                                        height: 28
                                        radius: root.rCard
                                        shadowOffset: 2
                                        borderWidth: 1
                                        borderColor: root.frameColor
                                        fillColor: nextMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                        pressed: nextMouse.pressed
                                        hovered: nextMouse.containsMouse
                                        SlabIcon {
                                            width: 17
                                            height: 17
                                            anchors.centerIn: parent
                                            source: Qt.resolvedUrl((root.isDark ? "../icons/next-ink-chalk.svg" : "../icons/next-ink.svg"))
                                        }
                                        MouseArea {
                                            id: nextMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: {
                                                if (mprisLoader.item) mprisLoader.item.next()
                                            }
                                        }
                                    }
                                }
                            }

                            Kirigami.ShadowedRectangle {
                                anchors.fill: parent
                                radius: root.rInner
                                shadow.size: 0
                                color: "transparent"
                                border.color: root.frameColor
                                border.width: 2
                                z: 20
                            }
                        }
                    }

                    Kirigami.ShadowedRectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 34
                        radius: root.rCtrl
                        shadow.size: 0
                        color: root.surfaceColor
                        border.color: root.frameColor
                        border.width: 2

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 8
                            anchors.rightMargin: 10
                            spacing: 8

                            Item {
                                width: 22
                                height: 22
                                SlabIcon {
                                    width: 18
                                    height: 18
                                    anchors.centerIn: parent
                                    source: Qt.resolvedUrl(root.volumeIconFile(root.volPercent, root.volMuted))
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: {
                                        if (volumeLoader.item) volumeLoader.item.toggleMute()
                                    }
                                }
                            }

                            Item {
                                Layout.fillWidth: true
                                height: 20
                                Kirigami.ShadowedRectangle {
                                    anchors.verticalCenter: parent.verticalCenter
                                    width: parent.width
                                    height: 10
                                    radius: root.rMicro
                                    shadow.size: 0
                                    color: root.isDark ? root.barMutedColor : root.creamColor
                                    border.color: root.frameColor
                                    border.width: 1
                                    Kirigami.ShadowedRectangle {
                                        id: islandVolFill
                                        x: 2
                                        y: 2
                                        width: Math.max(4, (parent.width - 4) * (root.volPercent / 100.0))
                                        height: parent.height - 4
                                        radius: 2
                                        shadow.size: 0
                                        color: root.volMuted ? root.mutedInk : root.skyAccent
                                        Behavior on width {
                                            enabled: !islandVolMouse.pressed
                                            NumberAnimation { duration: 130; easing.type: Easing.OutCubic }
                                        }
                                    }
                                }
                                Kirigami.ShadowedRectangle {
                                    id: islandVolKnob
                                    width: 14
                                    height: 16
                                    radius: root.rMicro
                                    shadow.size: 0
                                    anchors.verticalCenter: parent.verticalCenter
                                    x: Math.max(0, Math.min(parent.width - width, Math.round((parent.width - width) * (root.volPercent / 100.0))))
                                    color: root.surfaceColor
                                    border.color: root.frameColor
                                    border.width: 2
                                    Behavior on x {
                                        enabled: !islandVolMouse.pressed
                                        NumberAnimation { duration: 130; easing.type: Easing.OutCubic }
                                    }
                                }
                                MouseArea {
                                    id: islandVolMouse
                                    anchors.fill: parent
                                    onPressed: function(mouse) {
                                        if (volumeLoader.item) volumeLoader.item.setVolumePercent(Math.round((mouse.x / width) * 100))
                                    }
                                    onPositionChanged: function(mouse) {
                                        if (pressed && volumeLoader.item) volumeLoader.item.setVolumePercent(Math.round((mouse.x / width) * 100))
                                    }
                                }
                            }

                            Text {
                                width: 34
                                horizontalAlignment: Text.AlignRight
                                text: root.volPercent + "%"
                                color: root.inkColor
                                font.family: root.monoFont
                                font.pixelSize: 11
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                        }
                    }
                }

                ColumnLayout {
                    anchors.fill: parent
                    visible: root.activeTab === "weather"
                    spacing: 6

                    Item {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.minimumHeight: 118

                        Kirigami.ShadowedRectangle {
                            x: 2
                            y: 2
                            width: parent.width - 2
                            height: parent.height - 2
                            radius: root.rCard
                            shadow.size: 0
                            color: root.shadowHardColor
                        }

                        Kirigami.ShadowedRectangle {
                            x: 0
                            y: 0
                            width: parent.width - 2
                            height: parent.height - 2
                            radius: root.rCard
                            shadow.size: 0
                            color: root.surfaceColor
                            border.color: root.frameColor
                            border.width: 2

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 10
                                anchors.rightMargin: 10
                                anchors.topMargin: root.cityEditing ? 8 : 10
                                anchors.bottomMargin: root.cityEditing ? 8 : 10
                                spacing: root.cityEditing ? 4 : 6

                              RowLayout {
                                Layout.fillWidth: true
                                spacing: 12

                                Item {
                                    width: 58
                                    height: 58
                                    Kirigami.ShadowedRectangle {
                                        x: 2
                                        y: 2
                                        width: 56
                                        height: 56
                                        radius: 12
                                        shadow.size: 0
                                        color: root.shadowHardColor
                                    }
                                    Kirigami.ShadowedRectangle {
                                        x: 0
                                        y: 0
                                        width: 56
                                        height: 56
                                        radius: 12
                                        shadow.size: 0
                                        color: root.skyAccent
                                        border.color: root.frameColor
                                        border.width: 2
                                        SlabIcon {
                                            anchors.centerIn: parent
                                            width: 42
                                            height: 42
                                            sourceSize.width: Math.round(42 * Screen.devicePixelRatio)
                                            sourceSize.height: Math.round(42 * Screen.devicePixelRatio)
                                            source: root.weatherIconUrl(root.weatherIconName)
                                        }
                                    }
                                }

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 0
                                    Text {
                                        text: (root.weatherNeedsCity || !root.weatherTempValid) ? ("--°" + root.tempUnit) : (root.formatTemp(root.weatherTemp) + root.tempUnit)
                                        color: root.inkColor
                                        font.family: root.uiFont
                                        font.pixelSize: 26
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }
                                    Text {
                                        text: root.weatherCondition
                                        color: root.inkColor
                                        font.family: root.uiFont
                                        font.pixelSize: 13
                                        font.weight: Font.DemiBold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                        elide: Text.ElideRight
                                        Layout.fillWidth: true
                                    }
                                    Item {
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 24

                                        Row {
                                            visible: !root.cityEditing
                                            anchors.verticalCenter: parent.verticalCenter
                                            width: parent.width
                                            spacing: 5
                                            Text {
                                                width: Math.min(implicitWidth, parent.width - 18)
                                                anchors.verticalCenter: parent.verticalCenter
                                                text: (root.weatherNeedsCity ? "Set City" : root.weatherCity) + " · " + root.weatherUpdated
                                                color: root.mutedInk
                                                font.family: root.monoFont
                                                font.pixelSize: 11
                                                font.weight: Font.Medium
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                                elide: Text.ElideRight
                                            }
                                            SlabIcon {
                                                width: 12
                                                height: 12
                                                anchors.verticalCenter: parent.verticalCenter
                                                source: Qt.resolvedUrl((root.isDark ? "../icons/edit-ink-chalk.svg" : "../icons/edit-ink.svg"))
                                            }
                                        }
                                        MouseArea {
                                            visible: !root.cityEditing
                                            anchors.fill: parent
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: {
                                                cityEditField.text = root.weatherCityCfg
                                                root.cityEditing = true
                                                cityEditField.forceActiveFocus()
                                            }
                                        }

                                        RowLayout {
                                            visible: root.cityEditing
                                            anchors.fill: parent
                                            spacing: 4
                                            QQC2.TextField {
                                                id: cityEditField
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: 24
                                                Layout.minimumHeight: 24
                                                topPadding: 2
                                                bottomPadding: 2
                                                leftPadding: 7
                                                rightPadding: 7
                                                placeholderText: "Enter city..."
                                                color: root.inkColor
                                                placeholderTextColor: root.isDark ? "#B3AA9C" : "#5B554C"
                                                selectionColor: root.signalYellow
                                                selectedTextColor: root.cInkOnAccent
                                                verticalAlignment: TextInput.AlignVCenter
                                                font.family: root.uiFont
                                                font.pixelSize: 11
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                                background: Kirigami.ShadowedRectangle {
                                                    radius: root.rMicro
                                                    shadow.size: 0
                                                    color: root.isDark ? "#181715" : root.surfaceColor
                                                    border.color: cityEditField.activeFocus ? (root.isDark ? root.inkColor : root.frameColor) : root.frameColor
                                                    border.width: 1
                                                }
                                                onAccepted: root.submitCityEdit(text)
                                            }
                                            SlabBox {
                                                width: 24
                                                height: 24
                                                radius: root.rMicro
                                                shadowOffset: 2
                                                fillColor: cityOkMouse.containsMouse ? root.yellowHoverTint : root.signalYellow
                                                borderColor: root.frameColor
                                                borderWidth: 1
                                                pressed: cityOkMouse.pressed
                                                hovered: cityOkMouse.containsMouse
                                                SlabIcon {
                                                    width: 13
                                                    height: 13
                                                    anchors.centerIn: parent
                                                    source: Qt.resolvedUrl("../icons/check-ink.svg")
                                                }
                                                MouseArea {
                                                    id: cityOkMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    onClicked: root.submitCityEdit(cityEditField.text)
                                                }
                                            }
                                            SlabBox {
                                                width: 24
                                                height: 24
                                                radius: root.rMicro
                                                shadowOffset: 2
                                                fillColor: cityCancelMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                                borderColor: root.frameColor
                                                borderWidth: 1
                                                pressed: cityCancelMouse.pressed
                                                hovered: cityCancelMouse.containsMouse
                                                SlabIcon {
                                                    width: 12
                                                    height: 12
                                                    anchors.centerIn: parent
                                                    source: Qt.resolvedUrl((root.isDark ? "../icons/close-ink-chalk.svg" : "../icons/close-ink.svg"))
                                                }
                                                MouseArea {
                                                    id: cityCancelMouse
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    onClicked: root.cityEditing = false
                                                }
                                            }
                                        }
                                    }
                                }

                                SlabBox {
                                    Layout.alignment: Qt.AlignTop
                                    width: 24
                                    height: 24
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: wRefMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: wRefMouse.pressed
                                    hovered: wRefMouse.containsMouse
                                    SlabIcon {
                                        width: 15
                                        height: 15
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl((root.isDark ? "../icons/refresh-ink-chalk.svg" : "../icons/refresh-ink.svg"))
                                    }
                                    MouseArea {
                                        id: wRefMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: {
                                            if (weatherLoader.item) weatherLoader.item.refresh(true)
                                        }
                                    }
                                }
                              }

                              Text {
                                visible: root.cityEditing
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                text: "Auto uses IP lookup (geojs.io / ipwho.is) + Open-Meteo; manual city disables IP lookup."
                                color: root.mutedInk
                                font.family: root.uiFont
                                font.pixelSize: 9
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                              }

                              RowLayout {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 24
                                Layout.minimumHeight: 24
                                Layout.maximumHeight: 24
                                implicitHeight: 24
                                spacing: 6

                                Kirigami.ShadowedRectangle {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    Layout.preferredHeight: 24
                                    Layout.minimumHeight: 24
                                    implicitHeight: 24
                                    radius: root.rMicro
                                    shadow.size: 0
                                    color: root.tintYellow
                                    border.color: root.frameColor
                                    border.width: 1
                                    Text {
                                        id: feelsTxt
                                        anchors.centerIn: parent
                                        text: (root.weatherNeedsCity || !root.weatherTempValid) ? "FEELS --°" : ("FEELS " + root.formatTemp(root.weatherFeels))
                                        color: root.cInkOnAccent
                                        font.family: root.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }
                                }
                                Kirigami.ShadowedRectangle {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    Layout.preferredHeight: 24
                                    Layout.minimumHeight: 24
                                    implicitHeight: 24
                                    radius: root.rMicro
                                    shadow.size: 0
                                    color: root.surfaceColor
                                    border.color: root.frameColor
                                    border.width: 1
                                    Text {
                                        id: humTxt
                                        anchors.centerIn: parent
                                        text: "HUM " + root.weatherHum + "%"
                                        color: root.inkColor
                                        font.family: root.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }
                                }
                                Kirigami.ShadowedRectangle {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    Layout.preferredHeight: 24
                                    Layout.minimumHeight: 24
                                    implicitHeight: 24
                                    radius: root.rMicro
                                    shadow.size: 0
                                    color: root.surfaceColor
                                    border.color: root.frameColor
                                    border.width: 1
                                    Text {
                                        id: windTxt
                                        anchors.centerIn: parent
                                        text: "WIND " + root.formatWind(root.weatherWind)
                                        color: root.inkColor
                                        font.family: root.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }
                                }
                              }
                            }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Layout.preferredHeight: root.cityEditing ? 72 : 84
                        spacing: 6

                        Repeater {
                            model: root.weatherHourly
                            SlabBox {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                radius: root.rCtrl
                                shadowOffset: 2
                                fillColor: (hqMouse.containsMouse || hqMouse.pressed) ? root.cHoverNeutral : root.surfaceColor
                                borderColor: root.frameColor
                                borderWidth: 1
                                pressed: hqMouse.pressed
                                hovered: hqMouse.containsMouse

                                Kirigami.ShadowedRectangle {
                                    id: hourTimePill
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    anchors.top: parent.top
                                    anchors.topMargin: root.cityEditing ? 4 : 7
                                    height: 18
                                    width: hourTimeTxt.implicitWidth + 14
                                    radius: root.rMicro
                                    shadow.size: 0
                                    color: index === 0 ? root.signalYellow : root.altPaperColor
                                    border.color: root.frameColor
                                    border.width: 1
                                    Text {
                                        id: hourTimeTxt
                                        anchors.centerIn: parent
                                        text: String(modelData.time || modelData.label || "")
                                        color: index === 0 ? root.cInkOnAccent : root.inkColor
                                        font.family: root.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }
                                }
                                SlabIcon {
                                    id: hourIcon
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    anchors.top: hourTimePill.bottom
                                    anchors.topMargin: root.cityEditing ? 2 : 6
                                    width: root.cityEditing ? 24 : 28
                                    height: root.cityEditing ? 24 : 28
                                    sourceSize.width: Math.round((root.cityEditing ? 24 : 28) * Screen.devicePixelRatio)
                                    sourceSize.height: Math.round((root.cityEditing ? 24 : 28) * Screen.devicePixelRatio)
                                    source: root.isDark ? Qt.resolvedUrl("../icons/weather-" + String(modelData.icon).replace("-chalk", "").replace("-dark", "") + "-dark.svg") : root.weatherIconUrl(modelData.icon)
                                }
                                Text {
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    anchors.top: hourIcon.bottom
                                    anchors.topMargin: root.cityEditing ? 1 : 3
                                    text: root.formatTemp(modelData.temp)
                                    color: root.inkColor
                                    font.family: root.uiFont
                                    font.pixelSize: 12
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }
                                MouseArea {
                                    id: hqMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                }
                            }
                        }
                    }
                }

                Item {
                    id: calTabRoot
                    anchors.fill: parent
                    visible: root.activeTab === "calendar"
                    clip: true

                    function switchCalSubView(nxt) {
                        root.calSubDir = nxt >= root.calSubView ? 1 : -1
                        root.calSubView = nxt
                        calSubAnim.restart()
                    }

                    ParallelAnimation {
                        id: calSubAnim
                        NumberAnimation {
                            target: calSubSlideTx
                            property: "x"
                            from: root.calSubDir * 12
                            to: 0
                            duration: 110
                            easing.type: Easing.OutCubic
                        }
                        NumberAnimation {
                            target: calSubWrap
                            property: "opacity"
                            from: 0.2
                            to: 1.0
                            duration: 110
                            easing.type: Easing.OutCubic
                        }
                    }

                    Item {
                        id: calSubWrap
                        anchors.fill: parent
                        anchors.margins: 2
                        transform: Translate {
                            id: calSubSlideTx
                            x: 0
                        }

                        ColumnLayout {
                            anchors.fill: parent
                            visible: root.calSubView === 0
                            spacing: 4

                            RowLayout {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 28
                                spacing: 5
                                Text {
                                    text: root.monthNames[root.calMonth] + " " + root.calYear
                                    color: root.inkColor
                                    font.family: root.uiFont
                                    font.pixelSize: 13
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }
                                Item { Layout.fillWidth: true }
                                SlabBox {
                                    height: 24
                                    width: Math.max(100, Math.ceil(tasksBtnTxt.implicitWidth) + 22)
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: tasksBtnMouse.pressed ? root.mintWashTint : (tasksBtnMouse.containsMouse ? root.mintHoverTint : root.mintAccent)
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: tasksBtnMouse.pressed
                                    hovered: tasksBtnMouse.containsMouse
                                    Text {
                                        id: tasksBtnTxt
                                        anchors.centerIn: parent
                                        text: "Tasks (" + root.openTaskCount + ")"
                                        color: tasksBtnMouse.pressed && root.isDark ? root.inkColor : root.cInkOnAccent
                                        font.family: root.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }
                                    MouseArea {
                                        id: tasksBtnMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: calTabRoot.switchCalSubView(2)
                                    }
                                }
                                SlabBox {
                                    visible: root.calYear !== new Date().getFullYear() || root.calMonth !== new Date().getMonth()
                                    height: 24
                                    width: todayTxt.implicitWidth + 10
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: todayMouse.containsMouse ? root.yellowHoverTint : root.signalYellow
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: todayMouse.pressed
                                    hovered: todayMouse.containsMouse
                                    Text {
                                        id: todayTxt
                                        anchors.centerIn: parent
                                        text: "TODAY"
                                        color: root.cInkOnAccent
                                        font.family: root.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }
                                    MouseArea {
                                        id: todayMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: root.jumpToday()
                                    }
                                }
                                SlabBox {
                                    width: 24
                                    height: 24
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: calPrevMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: calPrevMouse.pressed
                                    hovered: calPrevMouse.containsMouse
                                    SlabIcon {
                                        width: 14
                                        height: 14
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl((root.isDark ? "../icons/cal-prev-ink-chalk.svg" : "../icons/cal-prev-ink.svg"))
                                    }
                                    MouseArea {
                                        id: calPrevMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: root.stepMonth(-1)
                                    }
                                }
                                SlabBox {
                                    width: 24
                                    height: 24
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: calNextMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: calNextMouse.pressed
                                    hovered: calNextMouse.containsMouse
                                    SlabIcon {
                                        width: 14
                                        height: 14
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl((root.isDark ? "../icons/cal-next-ink-chalk.svg" : "../icons/cal-next-ink.svg"))
                                    }
                                    MouseArea {
                                        id: calNextMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: root.stepMonth(1)
                                    }
                                }
                            }

                            Item {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 20

                                Row {
                                    width: parent.width
                                    height: 18
                                    spacing: 4
                                    Repeater {
                                        model: ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
                                        Item {
                                            width: Math.floor((parent.width - 24) / 7)
                                            height: 18
                                            Text {
                                                anchors.centerIn: parent
                                                text: modelData
                                                color: root.mutedInk
                                                font.family: root.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }
                                        }
                                    }
                                }
                                Rectangle {
                                    anchors.left: parent.left
                                    anchors.right: parent.right
                                    anchors.bottom: parent.bottom
                                    height: 1
                                    color: root.subtleDivider
                                }
                            }
                            Grid {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                columns: 7
                                rows: 6
                                columnSpacing: 4
                                rowSpacing: 4
                                Repeater {
                                    model: root.calendarCells
                                    Item {
                                        readonly property bool hov: dayMouse.containsMouse
                                        readonly property bool hasEv: (root.plannerEvents[modelData.dateKey] || []).length > 0
                                        width: Math.floor((parent.width - 24) / 7)
                                        height: Math.floor((parent.height - 20) / 6)

                                        Kirigami.ShadowedRectangle {
                                            visible: Boolean(modelData.isToday)
                                            x: 1
                                            y: 1
                                            width: parent.width - 1
                                            height: parent.height - 1
                                            radius: root.rCtrl
                                            shadow.size: 0
                                            color: root.shadowHardColor
                                        }

                                        Kirigami.ShadowedRectangle {
                                            x: dayMouse.pressed ? 1 : ((hov && modelData.currentMonth) ? -1 : 0)
                                            y: dayMouse.pressed ? 1 : ((hov && modelData.currentMonth) ? -1 : 0)
                                            width: parent.width - (modelData.isToday ? 1 : 0)
                                            height: parent.height - (modelData.isToday ? 1 : 0)
                                            radius: root.rCtrl
                                            shadow.size: 0
                                            color: modelData.isToday ? (dayMouse.pressed ? root.signalYellow : (hov ? root.yellowHoverTint : root.signalYellow)) : (parent.parent.hasEv && modelData.currentMonth ? root.lilacAccent : ((hov || dayMouse.pressed) && modelData.currentMonth ? root.selectionSoft : Qt.alpha(root.selectionSoft, 0)))
                                            border.color: modelData.isToday ? root.inkColor : (parent.parent.hasEv && modelData.currentMonth ? root.inkColor : (hov && modelData.currentMonth ? root.mutedInk : Qt.alpha(root.mutedInk, 0)))
                                            border.width: modelData.isToday ? 2 : (parent.parent.hasEv && modelData.currentMonth ? 2 : 1)
                                            Behavior on x {
                                                NumberAnimation {
                                                    duration: dayMouse.pressed ? 55 : 130
                                                    easing.type: dayMouse.pressed ? Easing.OutQuad : (dayMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                                                }
                                            }
                                            Behavior on y {
                                                NumberAnimation {
                                                    duration: dayMouse.pressed ? 55 : 130
                                                    easing.type: dayMouse.pressed ? Easing.OutQuad : (dayMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                                                }
                                            }
                                            Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                                            Text {
                                                anchors.centerIn: parent
                                                anchors.verticalCenterOffset: parent.parent.hasEv ? -2 : 0
                                                text: String(modelData.day)
                                                color: modelData.isToday && modelData.currentMonth ? root.cInkOnAccent : (modelData.currentMonth ? root.inkColor : root.overflowInk)
                                                font.family: root.monoFont
                                                font.pixelSize: 11
                                                font.weight: (Boolean(modelData.isToday) || Boolean(modelData.currentMonth)) ? Font.Bold : Font.Medium
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }
                                            Kirigami.ShadowedRectangle {
                                                visible: parent.parent.hasEv
                                                width: 4
                                                height: 4
                                                radius: 2
                                                shadow.size: 0
                                                anchors.horizontalCenter: parent.horizontalCenter
                                                anchors.bottom: parent.bottom
                                                anchors.bottomMargin: 2
                                                color: root.mintAccent
                                                border.color: root.frameColor
                                                border.width: 1
                                            }
                                        }

                                        MouseArea {
                                            id: dayMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            onClicked: {
                                                root.selectedDateKey = modelData.dateKey
                                                calTabRoot.switchCalSubView(1)
                                            }
                                        }
                                    }
                                }
                            }
                        }

                        ColumnLayout {
                            anchors.fill: parent
                            visible: root.calSubView === 1
                            spacing: 6

                            RowLayout {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 28
                                spacing: 6

                                SlabBox {
                                    height: 24
                                    width: evBackRow.implicitWidth + 12
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: evBackMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: evBackMouse.pressed
                                    hovered: evBackMouse.containsMouse
                                    Row {
                                        id: evBackRow
                                        anchors.centerIn: parent
                                        spacing: 4
                                        SlabIcon {
                                            width: 13
                                            height: 13
                                            anchors.verticalCenter: parent.verticalCenter
                                            source: Qt.resolvedUrl((root.isDark ? "../icons/cal-prev-ink-chalk.svg" : "../icons/cal-prev-ink.svg"))
                                        }
                                        Text {
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: "Back"
                                            color: root.inkColor
                                            font.family: root.monoFont
                                            font.pixelSize: 10
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }
                                    }
                                    MouseArea {
                                        id: evBackMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: calTabRoot.switchCalSubView(0)
                                    }
                                }

                                Text {
                                    Layout.fillWidth: true
                                    text: root.formatDateHeader(root.selectedDateKey) + " · " + ((root.plannerEvents[root.selectedDateKey] || []).length) + " EVENTS"
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 11
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                    elide: Text.ElideRight
                                }
                            }

                            RowLayout {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 30
                                spacing: 6

                                QQC2.TextField {
                                    id: evTitleInput
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 30
                                    placeholderText: "Add reminder..."
                                    color: root.inkColor
                                    placeholderTextColor: root.mutedInk
                                    font.family: root.uiFont
                                    font.pixelSize: 12
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                    verticalAlignment: TextInput.AlignVCenter
                                    leftPadding: 8
                                    rightPadding: 8
                                    background: Kirigami.ShadowedRectangle {
                                        radius: root.rCtrl
                                        shadow.size: 0
                                        color: root.surfaceColor
                                        border.color: evTitleInput.activeFocus ? root.seaTealText : root.inkColor
                                        border.width: 1
                                    }
                                    Keys.onReturnPressed: {
                                        root.addPlannerEvent(root.selectedDateKey, evTimeInput.text, evTitleInput.text)
                                        evTimeInput.text = ""
                                        evTitleInput.text = ""
                                    }
                                }

                                QQC2.TextField {
                                    id: evTimeInput
                                    Layout.preferredWidth: 58
                                    Layout.preferredHeight: 30
                                    placeholderText: "HH:MM"
                                    color: root.inkColor
                                    placeholderTextColor: root.mutedInk
                                    font.family: root.monoFont
                                    font.pixelSize: 11
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                    verticalAlignment: TextInput.AlignVCenter
                                    leftPadding: 6
                                    rightPadding: 6
                                    background: Kirigami.ShadowedRectangle {
                                        radius: root.rCtrl
                                        shadow.size: 0
                                        color: root.surfaceColor
                                        border.color: evTimeInput.activeFocus ? root.seaTealText : root.inkColor
                                        border.width: 1
                                    }
                                    Keys.onReturnPressed: {
                                        root.addPlannerEvent(root.selectedDateKey, evTimeInput.text, evTitleInput.text)
                                        evTimeInput.text = ""
                                        evTitleInput.text = ""
                                    }
                                }

                                SlabBox {
                                    width: 30
                                    height: 30
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: evAddMouse.containsMouse ? root.yellowHoverTint : root.signalYellow
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: evAddMouse.pressed
                                    hovered: evAddMouse.containsMouse
                                    SlabIcon {
                                        width: 15
                                        height: 15
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl("../icons/plus-ink.svg")
                                    }
                                    MouseArea {
                                        id: evAddMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: {
                                            root.addPlannerEvent(root.selectedDateKey, evTimeInput.text, evTitleInput.text)
                                            evTimeInput.text = ""
                                            evTitleInput.text = ""
                                        }
                                    }
                                }
                            }

                            ListView {
                                id: dayEventsList
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                clip: true
                                spacing: 5
                                model: root.plannerEvents[root.selectedDateKey] || []

                                delegate: Kirigami.ShadowedRectangle {
                                    width: dayEventsList.width
                                    height: 32
                                    radius: root.rCtrl
                                    shadow.size: 0
                                    color: root.surfaceColor
                                    border.color: root.frameColor
                                    border.width: 1

                                    RowLayout {
                                        anchors.fill: parent
                                        anchors.leftMargin: 8
                                        anchors.rightMargin: 6
                                        spacing: 6

                                        Kirigami.ShadowedRectangle {
                                            readonly property bool hasTm: String(modelData.time || "").length > 0
                                            height: 20
                                            width: evTmTxt.implicitWidth + 10
                                            radius: root.rMicro
                                            shadow.size: 0
                                            color: hasTm ? root.lilacAccent : root.altPaperColor
                                            border.color: root.frameColor
                                            border.width: 1
                                            Text {
                                                id: evTmTxt
                                                anchors.centerIn: parent
                                                text: parent.hasTm ? String(modelData.time || "") : "ALL DAY"
                                                color: parent.hasTm ? root.cInkOnAccent : root.mutedInk
                                                font.family: root.monoFont
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                                font.hintingPreference: Font.PreferDefaultHinting
                                                renderType: Text.NativeRendering
                                            }
                                        }

                                        SlabIcon {
                                            width: 13
                                            height: 13
                                            Layout.alignment: Qt.AlignVCenter
                                            source: Qt.resolvedUrl(Boolean(modelData.notified) ? (root.isDark ? "../icons/check-ink-chalk.svg" : "../icons/check-ink.svg") : (root.isDark ? "../icons/bell-ink-chalk.svg" : "../icons/bell-ink.svg"))
                                        }

                                        Text {
                                            Layout.fillWidth: true
                                            text: String(modelData.title || "")
                                            color: root.inkColor
                                            font.family: root.uiFont
                                            font.pixelSize: 12
                                            font.weight: Font.DemiBold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            elide: Text.ElideRight
                                        }

                                        SlabBox {
                                            width: 22
                                            height: 22
                                            radius: root.rMicro
                                            shadowOffset: 2
                                            fillColor: evDelMouse.containsMouse ? root.coralAccent : root.altPaperColor
                                            borderColor: root.frameColor
                                            borderWidth: 1
                                            pressed: evDelMouse.pressed
                                            hovered: evDelMouse.containsMouse
                                            SlabIcon {
                                                width: 12
                                                height: 12
                                                anchors.centerIn: parent
                                                source: Qt.resolvedUrl((!root.isDark || evDelMouse.containsMouse || evDelMouse.pressed) ? "../icons/close-ink.svg" : "../icons/close-ink-chalk.svg")
                                            }
                                            MouseArea {
                                                id: evDelMouse
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                onClicked: root.deletePlannerEvent(root.selectedDateKey, String(modelData.id))
                                            }
                                        }
                                    }
                                }

                                Text {
                                    visible: dayEventsList.count === 0
                                    anchors.centerIn: parent
                                    text: "No events scheduled for this day"
                                    color: root.mutedInk
                                    font.family: root.uiFont
                                    font.pixelSize: 11
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }
                            }
                        }

                        ColumnLayout {
                            anchors.fill: parent
                            visible: root.calSubView === 2
                            spacing: 6

                            RowLayout {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 28
                                spacing: 6

                                SlabBox {
                                    height: 24
                                    width: tBackRow.implicitWidth + 12
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: tBackMouse.containsMouse ? root.selectionSoft : root.surfaceColor
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: tBackMouse.pressed
                                    hovered: tBackMouse.containsMouse
                                    Row {
                                        id: tBackRow
                                        anchors.centerIn: parent
                                        spacing: 4
                                        SlabIcon {
                                            width: 13
                                            height: 13
                                            anchors.verticalCenter: parent.verticalCenter
                                            source: Qt.resolvedUrl((root.isDark ? "../icons/cal-prev-ink-chalk.svg" : "../icons/cal-prev-ink.svg"))
                                        }
                                        Text {
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: "Month"
                                            color: root.inkColor
                                            font.family: root.monoFont
                                            font.pixelSize: 10
                                            font.weight: Font.Bold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                        }
                                    }
                                    MouseArea {
                                        id: tBackMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: calTabRoot.switchCalSubView(0)
                                    }
                                }

                                Text {
                                    Layout.fillWidth: true
                                    text: "TASKS"
                                    color: root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 12
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }

                                Text {
                                    text: (root.plannerTasks.length - root.openTaskCount) + "/" + root.plannerTasks.length + " done"
                                    color: root.mutedInk
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }
                            }

                            RowLayout {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 30
                                spacing: 6

                                QQC2.TextField {
                                    id: taskTextInput
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 30
                                    placeholderText: "Add a task..."
                                    color: root.inkColor
                                    placeholderTextColor: root.mutedInk
                                    font.family: root.uiFont
                                    font.pixelSize: 12
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                    verticalAlignment: TextInput.AlignVCenter
                                    leftPadding: 8
                                    rightPadding: 8
                                    background: Kirigami.ShadowedRectangle {
                                        radius: root.rCtrl
                                        shadow.size: 0
                                        color: root.surfaceColor
                                        border.color: taskTextInput.activeFocus ? root.seaTealText : root.inkColor
                                        border.width: 1
                                    }
                                    Keys.onReturnPressed: {
                                        root.addPlannerTask(taskTextInput.text)
                                        taskTextInput.text = ""
                                    }
                                }

                                SlabBox {
                                    width: 30
                                    height: 30
                                    radius: root.rCtrl
                                    shadowOffset: 2
                                    fillColor: taskAddMouse.containsMouse ? root.yellowHoverTint : root.signalYellow
                                    borderColor: root.frameColor
                                    borderWidth: 1
                                    pressed: taskAddMouse.pressed
                                    hovered: taskAddMouse.containsMouse
                                    SlabIcon {
                                        width: 15
                                        height: 15
                                        anchors.centerIn: parent
                                        source: Qt.resolvedUrl("../icons/plus-ink.svg")
                                    }
                                    MouseArea {
                                        id: taskAddMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: {
                                            root.addPlannerTask(taskTextInput.text)
                                            taskTextInput.text = ""
                                        }
                                    }
                                }
                            }

                            ListView {
                                id: tasksList
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                clip: true
                                spacing: 5
                                model: root.plannerTasks

                                delegate: Kirigami.ShadowedRectangle {
                                    readonly property bool isDone: Boolean(modelData.done)
                                    width: tasksList.width
                                    height: 32
                                    radius: root.rCtrl
                                    shadow.size: 0
                                    color: isDone ? root.altPaperColor : root.surfaceColor
                                    border.color: root.frameColor
                                    border.width: 1

                                    RowLayout {
                                        anchors.fill: parent
                                        anchors.leftMargin: 8
                                        anchors.rightMargin: 6
                                        spacing: 8

                                        Kirigami.ShadowedRectangle {
                                            width: 18
                                            height: 18
                                            radius: root.rMicro
                                            shadow.size: 0
                                            color: parent.parent.isDone ? root.mintAccent : root.surfaceColor
                                            border.color: root.frameColor
                                            border.width: 1
                                            Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                                            SlabIcon {
                                                visible: parent.parent.parent.isDone
                                                width: 12
                                                height: 12
                                                anchors.centerIn: parent
                                                source: Qt.resolvedUrl("../icons/check-ink.svg")
                                            }
                                            MouseArea {
                                                anchors.fill: parent
                                                onClicked: root.togglePlannerTask(String(modelData.id))
                                            }
                                        }

                                        Text {
                                            Layout.fillWidth: true
                                            text: String(modelData.text || "")
                                            color: parent.parent.isDone ? root.mutedInk : root.inkColor
                                            font.family: root.uiFont
                                            font.pixelSize: 12
                                            font.weight: Font.Medium
                                            font.strikeout: parent.parent.isDone
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            elide: Text.ElideRight
                                            MouseArea {
                                                anchors.fill: parent
                                                onClicked: root.togglePlannerTask(String(modelData.id))
                                            }
                                        }

                                        SlabBox {
                                            width: 22
                                            height: 22
                                            radius: root.rMicro
                                            shadowOffset: 2
                                            fillColor: taskDelMouse.containsMouse ? root.coralAccent : root.surfaceColor
                                            borderColor: root.frameColor
                                            borderWidth: 1
                                            pressed: taskDelMouse.pressed
                                            hovered: taskDelMouse.containsMouse
                                            SlabIcon {
                                                width: 12
                                                height: 12
                                                anchors.centerIn: parent
                                                source: Qt.resolvedUrl((!root.isDark || taskDelMouse.containsMouse || taskDelMouse.pressed) ? "../icons/close-ink.svg" : "../icons/close-ink-chalk.svg")
                                            }
                                            MouseArea {
                                                id: taskDelMouse
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                onClicked: root.deletePlannerTask(String(modelData.id))
                                            }
                                        }
                                    }
                                }

                                Text {
                                    visible: tasksList.count === 0
                                    anchors.centerIn: parent
                                    text: "No tasks yet — add one above"
                                    color: root.mutedInk
                                    font.family: root.uiFont
                                    font.pixelSize: 11
                                    font.weight: Font.Medium
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }
                            }
                        }
                    }
                }

                ColumnLayout {
                    anchors.fill: parent
                    visible: root.activeTab === "timer"
                    spacing: 10

                    Item {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.minimumHeight: 106

                        Kirigami.ShadowedRectangle {
                            x: 2
                            y: 2
                            width: parent.width - 2
                            height: parent.height - 2
                            radius: root.rCard
                            shadow.size: 0
                            color: root.shadowHardColor
                        }

                        Kirigami.ShadowedRectangle {
                            x: 0
                            y: 0
                            width: parent.width - 2
                            height: parent.height - 2
                            radius: root.rCard
                            shadow.size: 0
                            color: root.timerRunning ? (root.isDark ? "#2F2C27" : root.tintYellow) : root.surfaceColor
                            border.color: (root.timerRunning && root.isDark) ? "#FFE066" : root.frameColor
                            border.width: 2
                            Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }

                            ColumnLayout {
                                anchors.centerIn: parent
                                spacing: 6

                                Kirigami.ShadowedRectangle {
                                    Layout.alignment: Qt.AlignHCenter
                                    height: 22
                                    width: Math.max(112, Math.ceil(timerBadgeTxt.implicitWidth) + 22)
                                    radius: root.rMicro
                                    shadow.size: 0
                                    color: root.lilacAccent
                                    border.color: root.frameColor
                                    border.width: 1
                                    Text {
                                        id: timerBadgeTxt
                                        anchors.centerIn: parent
                                        text: root.stopwatchMode ? (root.timerRunning ? "STOPWATCH RUNNING" : "STOPWATCH PAUSED") : (root.timerRunning ? "FOCUS COUNTDOWN" : "QUICK FOCUS TIMER")
                                        color: root.cInkOnAccent
                                        font.family: root.monoFont
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.hintingPreference: Font.PreferDefaultHinting
                                        renderType: Text.NativeRendering
                                    }
                                }

                                Text {
                                    Layout.alignment: Qt.AlignHCenter
                                    text: root.fmtTimer(root.timerSeconds)
                                    color: (root.timerRunning && !root.isDark) ? root.cInkOnAccent : root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 32
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 36
                        spacing: 6
                        Repeater {
                            model: [
                                { label: "5m", sec: 300, sw: false },
                                { label: "15m", sec: 900, sw: false },
                                { label: "25m", sec: 1500, sw: false },
                                { label: "45m", sec: 2700, sw: false },
                                { label: "Stopwatch", sec: 0, sw: true }
                            ]
                            SlabBox {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                radius: root.rCtrl
                                shadowOffset: 2
                                fillColor: (modelData.sw && root.stopwatchMode) ? (presetMouse.containsMouse ? root.lilacHoverTint : root.lilacAccent) : ((!modelData.sw && !root.stopwatchMode && root.timerInitialSeconds === modelData.sec && root.timerSeconds > 0) ? (presetMouse.containsMouse ? root.skyHoverTint : root.skyAccent) : (presetMouse.containsMouse ? root.selectionSoft : root.surfaceColor))
                                borderColor: root.frameColor
                                borderWidth: 1
                                pressed: presetMouse.pressed
                                hovered: presetMouse.containsMouse
                                Text {
                                    anchors.centerIn: parent
                                    text: modelData.label
                                    color: ((modelData.sw && root.stopwatchMode) || (!modelData.sw && !root.stopwatchMode && root.timerInitialSeconds === modelData.sec && root.timerSeconds > 0)) ? root.cInkOnAccent : root.inkColor
                                    font.family: root.monoFont
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.hintingPreference: Font.PreferDefaultHinting
                                    renderType: Text.NativeRendering
                                }
                                MouseArea {
                                    id: presetMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: {
                                        if (modelData.sw) root.startStopwatch()
                                        else root.startCountdown(modelData.sec)
                                    }
                                }
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 46
                        spacing: 8

                        SlabBox {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            radius: root.rCtrl
                            shadowOffset: 2
                            fillColor: root.timerRunning ? (tStartMouse.containsMouse ? root.yellowHoverTint : root.signalYellow) : (tStartMouse.pressed ? root.mintWashTint : (tStartMouse.containsMouse ? root.mintHoverTint : root.mintAccent))
                            borderColor: root.frameColor
                            borderWidth: 2
                            pressed: tStartMouse.pressed
                            hovered: tStartMouse.containsMouse
                            Text {
                                anchors.centerIn: parent
                                text: root.timerRunning ? "PAUSE" : "START"
                                color: root.cInkOnAccent
                                font.family: root.monoFont
                                font.pixelSize: 12
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                            MouseArea {
                                id: tStartMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                onClicked: {
                                    if (root.timerSeconds === 0 && !root.stopwatchMode) {
                                        root.startCountdown(root.timerInitialSeconds)
                                    } else {
                                        root.toggleTimerRunning()
                                    }
                                }
                            }
                        }

                        SlabBox {
                            Layout.preferredWidth: 112
                            Layout.fillHeight: true
                            radius: root.rCtrl
                            shadowOffset: 2
                            fillColor: tResetMouse.pressed ? root.dangerPressColor : (tResetMouse.containsMouse ? root.coralHoverTint : root.coralAccent)
                            borderColor: root.frameColor
                            borderWidth: 2
                            pressed: tResetMouse.pressed
                            hovered: tResetMouse.containsMouse
                            Text {
                                anchors.centerIn: parent
                                text: "RESET"
                                color: root.cInkOnAccent
                                font.family: root.monoFont
                                font.pixelSize: 12
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                            MouseArea {
                                id: tResetMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                onClicked: root.resetTimer()
                            }
                        }
                    }
                }
                }
            }
        }
        }
    }
}
