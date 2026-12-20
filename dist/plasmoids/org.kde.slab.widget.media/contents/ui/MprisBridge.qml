import QtQuick
import org.kde.plasma.private.mpris as Mpris

Item {
    id: bridge
    visible: false
    property bool hasPlayer: model.currentPlayer !== null && model.currentPlayer !== undefined
    property bool playing: hasPlayer && model.currentPlayer.playbackStatus === Mpris.PlaybackStatus.Playing
    property string track: hasPlayer ? (model.currentPlayer.track || "") : ""
    property string playerName: hasPlayer ? String(model.currentPlayer.name || model.currentPlayer.serviceName || "") : ""
    property string artist: hasPlayer ? (model.currentPlayer.artist || "") : ""
    property string album: hasPlayer ? (model.currentPlayer.album || "") : ""
    property string artUrl: hasPlayer ? (model.currentPlayer.artUrl ? model.currentPlayer.artUrl.toString() : "") : ""
    property bool canGoNext: hasPlayer && Boolean(model.currentPlayer.canGoNext)
    property bool canGoPrevious: hasPlayer && Boolean(model.currentPlayer.canGoPrevious)
    property bool canPlayPause: hasPlayer && Boolean(model.currentPlayer.canPlay || model.currentPlayer.canPause)
    property bool canSeek: hasPlayer && Boolean(model.currentPlayer.canSeek)
    property real positionMicros: hasPlayer && model.currentPlayer.position !== undefined ? Number(model.currentPlayer.position) : 0
    property real lengthMicros: hasPlayer && model.currentPlayer.length !== undefined ? Number(model.currentPlayer.length) : 0
    property real progress: lengthMicros > 0 ? Math.max(0, Math.min(1, positionMicros / lengthMicros)) : 0

    function selectBestPlayer() {
        if (bridge.hasPlayer && String(model.currentPlayer.track || "").length > 0 && model.currentPlayer.playbackStatus === Mpris.PlaybackStatus.Playing) {
            return
        }
        var bestPlaying = -1
        var bestTrack = -1
        for (var i = 0; i < playerScan.count; i++) {
            var it = playerScan.itemAt(i)
            if (!it) continue
            if (it.isPlaying && it.hasTrack) {
                bestPlaying = i
                break
            }
            if (bestTrack < 0 && it.hasTrack) {
                bestTrack = i
            }
        }
        var target = bestPlaying >= 0 ? bestPlaying : bestTrack
        if (target >= 0 && Number(model.currentIndex) !== target) {
            model.currentIndex = target
        }
    }

    Mpris.Mpris2Model {
        id: model
        onCurrentIndexChanged: Qt.callLater(bridge.selectBestPlayer)
    }

    Repeater {
        id: playerScan
        model: model
        delegate: Item {
            visible: false
            readonly property bool isPlaying: model.playbackStatus === Mpris.PlaybackStatus.Playing
            readonly property bool hasTrack: String(model.track || "").length > 0
            onIsPlayingChanged: Qt.callLater(bridge.selectBestPlayer)
            onHasTrackChanged: Qt.callLater(bridge.selectBestPlayer)
            Component.onCompleted: Qt.callLater(bridge.selectBestPlayer)
        }
        onCountChanged: Qt.callLater(bridge.selectBestPlayer)
    }

    Timer {
        id: posPoll
        interval: 1000
        running: bridge.playing
        repeat: true
        onTriggered: {
            if (model.currentPlayer && model.currentPlayer.updatePosition) {
                model.currentPlayer.updatePosition()
            }
        }
    }

    function playPause() {
        if (model.currentPlayer && canPlayPause) {
            model.currentPlayer.PlayPause()
        }
    }

    function next() {
        if (model.currentPlayer && canGoNext) {
            model.currentPlayer.Next()
        }
    }

    function previous() {
        if (model.currentPlayer && canGoPrevious) {
            model.currentPlayer.Previous()
        }
    }

    function seekRatio(ratio) {
        if (!model.currentPlayer || !canSeek || lengthMicros <= 0) return
        var clamped = Math.max(0, Math.min(1, ratio))
        var targetUs = Math.round(clamped * lengthMicros)
        if (model.currentPlayer.position !== undefined && model.currentPlayer.SetPosition) {
            model.currentPlayer.position = targetUs
        } else if (model.currentPlayer.Seek) {
            model.currentPlayer.Seek(targetUs - positionMicros)
        }
    }
}
