import QtQuick
import org.kde.plasma.plasma5support as Plasma5Support

Item {
    id: wbridge
    visible: false
    property string cityQuery: ""
    property string scriptPath: Qt.resolvedUrl("../scripts/slab_weather.py").toString().replace("file://", "")
    property bool loading: false
    property bool ok: false
    property bool needsCity: false
    property string city: "Local"
    property int temp: 24
    property bool tempValid: false
    property int feelsLike: 24
    property int humidity: 50
    property int windKmh: 8
    property string condition: "Clear Sky"
    property string iconName: "clear-day"
    property string updatedAt: "--:--"
    property real lastRefreshMs: 0
    property var hourly: [
        { label: "+3h", time: "+3h", temp: 25, icon: "clear-day", condition: "Clear Sky" },
        { label: "+6h", time: "+6h", temp: 23, icon: "partly-cloudy-day", condition: "Partly Cloudy" },
        { label: "+9h", time: "+9h", temp: 20, icon: "clear-night", condition: "Clear Sky" },
        { label: "+12h", time: "+12h", temp: 18, icon: "clear-night", condition: "Clear Sky" }
    ]

    function shellQuote(s) {
        return "'" + String(s).replace(/'/g, "'\\''") + "'"
    }

    function refresh(force) {
        loading = true
        var cmd = "python3 " + shellQuote(scriptPath)
        if (cityQuery.length > 0) {
            cmd += " --city " + shellQuote(cityQuery)
        }
        if (force) {
            cmd += " --force"
        }
        weatherDs.connectSource(cmd)
    }

    function saveCity(q) {
        cityQuery = String(q || "").trim()
        loading = true
        var cmd = "python3 " + shellQuote(scriptPath) + " --set-city " + shellQuote(cityQuery) + " --force"
        weatherDs.connectSource(cmd)
    }

    function refreshIfStale() {
        if ((Date.now() - lastRefreshMs) > 900000) {
            refresh(false)
        }
    }

    Component.onCompleted: refresh(false)
    onCityQueryChanged: refresh(false)

    Timer {
        interval: 1200000
        running: true
        repeat: true
        onTriggered: wbridge.refresh(false)
    }

    Plasma5Support.DataSource {
        id: weatherDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            wbridge.loading = false
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (out.length > 0) {
                try {
                    var parsed = JSON.parse(out)
                    wbridge.ok = Boolean(parsed.ok)
                    wbridge.needsCity = Boolean(parsed.needs_city)
                    wbridge.city = String(parsed.city || (parsed.needs_city ? "Set City" : "Local"))
                    wbridge.tempValid = (parsed.temp !== null && parsed.temp !== undefined)
                    wbridge.temp = wbridge.tempValid ? Math.round(Number(parsed.temp)) : 0
                    wbridge.feelsLike = (parsed.feels_like !== null && parsed.feels_like !== undefined) ? Math.round(Number(parsed.feels_like)) : wbridge.temp
                    wbridge.humidity = Math.round(Number(parsed.humidity || 0))
                    wbridge.windKmh = Math.round(Number(parsed.wind_kmh || 0))
                    wbridge.condition = String(parsed.condition || "Clear Sky")
                    wbridge.iconName = String(parsed.icon || "clear-day")
                    wbridge.updatedAt = String(parsed.updated || "--:--")
                    wbridge.lastRefreshMs = Date.now()
                    if (parsed.hourly && parsed.hourly.length > 0) {
                        wbridge.hourly = parsed.hourly
                    }
                } catch (e) {
                }
            }
            disconnectSource(sourceName)
        }
    }
}
