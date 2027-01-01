import QtQuick
import QtQuick.Window
import org.kde.plasma.private.sessions
import org.kde.plasma.private.keyboardindicator as KeyboardIndicator

Item {
    id: uiRoot
    implicitWidth: 1366
    implicitHeight: 768

    property Item lockRoot: null
    property bool uiVisible: true
    property bool showPassword: false
    property bool authenticating: false
    property string pendingPassword: ""
    property string errorMessageText: ""
    property string infoMessageText: ""
    property string pamPromptText: ""

    readonly property bool inPasswordDelay: Boolean(authObj && authObj.inPasswordDelay)
    readonly property bool authBusy: (authenticating || Boolean(authObj && authObj.busy)) && !inPasswordDelay
    readonly property string promptPlaceholder: pamPromptText.length > 0 ? pamPromptText : "Enter password..."
    readonly property real stackScale: Math.min(1.0, (height - 24) / Math.max(1, centerStack.implicitHeight))

    property string clockHour: "00"
    property string clockMinute: "00"
    property string clockAmPm: ""
    property string clockWeekday: "MONDAY"
    property string clockMonthDay: "DEC 14"

    readonly property string uiFont: "Plus Jakarta Sans"
    readonly property string monoFont: "JetBrains Mono"
    readonly property string inkColor: "#1C1B19"
    readonly property string frameColor: "#1C1B19"
    readonly property string shadowColor: "#1C1B19"
    readonly property string mutedColor: "#4E4942"
    readonly property string canvasColor: "#FBF7F0"
    readonly property string surfaceColor: "#FFFFFF"
    readonly property string marigoldColor: "#FFE066"
    readonly property string tintYellow: "#FFF3BF"
    readonly property string selectionSoft: "#FFF3BF"
    readonly property string unlockHoverColor: uiRoot.selectionSoft
    readonly property string dangerColor: "#FF8080"
    readonly property string dangerHoverColor: uiRoot.dangerColor
    readonly property string coralColor: "#FF9E8A"
    readonly property string tintCoral: "#FF9E8A"
    readonly property string errorTextCol: "#1C1B19"
    readonly property string placeholderColor: "#666057"

    readonly property var authObj: typeof authenticator !== "undefined" ? authenticator : null
    readonly property string activeUser: typeof kscreenlocker_userName !== "undefined" && kscreenlocker_userName ? kscreenlocker_userName : "User"
    readonly property string activeAvatar: typeof kscreenlocker_userImage !== "undefined" && kscreenlocker_userImage
        ? ("file://" + String(kscreenlocker_userImage).split("/").map(encodeURIComponent).join("/"))
        : ""

    function detect12Hour(now) {
        try {
            const s = Qt.formatTime(now, Locale.ShortFormat)
            return s.indexOf("AP") >= 0 || s.indexOf("ap") >= 0
        } catch (e) {
            return false
        }
    }

    function updateClock() {
        const now = new Date()
        const hr = now.getHours()
        if (detect12Hour(now)) {
            const h12 = hr % 12 === 0 ? 12 : hr % 12
            clockHour = String(h12).padStart(2, "0")
            clockAmPm = hr < 12 ? "AM" : "PM"
        } else {
            clockHour = String(hr).padStart(2, "0")
            clockAmPm = ""
        }
        clockMinute = String(now.getMinutes()).padStart(2, "0")
        const days = ["SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY"]
        const months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
        clockWeekday = days[now.getDay()]
        clockMonthDay = months[now.getMonth()] + " " + String(now.getDate()).padStart(2, "0")
    }

    function initialsFor(name) {
        const parts = String(name || "U").trim().split(/\s+/)
        if (parts.length >= 2) {
            return (parts[0].charAt(0) + parts[1].charAt(0)).toUpperCase()
        }
        return String(name || "U").slice(0, 2).toUpperCase()
    }

    function submitPassword() {
        if (!authObj) {
            return
        }
        const pw = passwordInput.text
        errorMessageText = ""
        authenticating = true
        if (authObj.inPasswordDelay) {
            pendingPassword = pw
            return
        }
        authObj.respond(pw)
    }
    SessionManagement {
        id: sessionManagement
    }

    KeyboardIndicator.KeyState {
        id: capsLockState
        key: Qt.Key_CapsLock
    }

    Timer {
        interval: 1000
        repeat: true
        running: true
        onTriggered: uiRoot.updateClock()
    }

    Timer {
        interval: 1000
        repeat: true
        running: uiRoot.authObj !== null && !uiRoot.authObj.unlocked && uiRoot.uiVisible
        onTriggered: {
            if (uiRoot.authObj) {
                uiRoot.authObj.startAuthenticating()
            }
        }
    }

    Connections {
        target: uiRoot.authObj
        ignoreUnknownSignals: true
        function onFailed(kind) {
            uiRoot.authenticating = false
            if (kind !== 0) {
                uiRoot.errorMessageText = (uiRoot.authObj && uiRoot.authObj.errorMessage)
                    ? uiRoot.authObj.errorMessage
                    : "Authentication failed. Try again."
                return
            }
            uiRoot.errorMessageText = (uiRoot.authObj && uiRoot.authObj.errorMessage)
                ? uiRoot.authObj.errorMessage
                : "Incorrect password. Please try again."
            uiRoot.pamPromptText = ""
            PasswordSync.password = ""
            passwordInput.forceActiveFocus()
            if (uiRoot.authObj) {
                uiRoot.authObj.startAuthenticating()
            }
        }
        function onSucceeded() {
            uiRoot.authenticating = false
            if (uiRoot.authObj) {
                uiRoot.authObj.stopAuthenticating()
            }
            Qt.quit()
        }
        function onBusyChanged() {
            if (uiRoot.authObj && !uiRoot.authObj.busy && !uiRoot.authObj.unlocked) {
                uiRoot.authenticating = false
            }
        }
        function onInPasswordDelayChanged() {
            if (uiRoot.authObj && !uiRoot.authObj.inPasswordDelay && uiRoot.pendingPassword.length > 0) {
                const pw = uiRoot.pendingPassword
                uiRoot.pendingPassword = ""
                uiRoot.authObj.respond(pw)
            }
        }
        function onErrorMessageChanged() {
            if (uiRoot.authObj && uiRoot.authObj.errorMessage) {
                uiRoot.errorMessageText = uiRoot.authObj.errorMessage
            }
        }
        function onInfoMessageChanged() {
            if (uiRoot.authObj && uiRoot.authObj.infoMessage) {
                uiRoot.infoMessageText = uiRoot.authObj.infoMessage
            }
        }
        function onPromptChanged() {
            uiRoot.pamPromptText = (uiRoot.authObj && uiRoot.authObj.prompt) ? uiRoot.authObj.prompt : ""
            passwordInput.forceActiveFocus()
        }
        function onPromptForSecretChanged() {
            uiRoot.showPassword = false
            uiRoot.pamPromptText = (uiRoot.authObj && uiRoot.authObj.promptForSecret) ? uiRoot.authObj.promptForSecret : ""
            passwordInput.forceActiveFocus()
        }
    }

    Connections {
        target: PasswordSync
        function onPasswordChanged() {
            if (passwordInput.text !== PasswordSync.password) {
                passwordInput.text = PasswordSync.password
            }
        }
    }

    Connections {
        target: uiRoot.lockRoot
        ignoreUnknownSignals: true
        function onViewVisibleChanged() {
            if (uiRoot.lockRoot && uiRoot.lockRoot.viewVisible) {
                uiRoot.uiVisible = true
                passwordInput.forceActiveFocus()
                if (uiRoot.authObj) {
                    uiRoot.authObj.startAuthenticating()
                }
            }
        }
        function onClearPassword() {
            PasswordSync.password = ""
            passwordInput.forceActiveFocus()
        }
    }

    Connections {
        target: sessionManagement
        function onAboutToSuspend() {
            PasswordSync.password = ""
        }
    }

    Component.onCompleted: {
        updateClock()
        passwordInput.forceActiveFocus()
        if (authObj) {
            authObj.startAuthenticating()
        }
    }

    Rectangle {
        anchors.fill: parent
        color: uiRoot.canvasColor
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/wallpaper.png")
        fillMode: Image.PreserveAspectCrop
        smooth: true
        asynchronous: true
    }

    MouseArea {
        anchors.fill: parent
        onClicked: {
            uiRoot.uiVisible = true
            passwordInput.forceActiveFocus()
            if (uiRoot.authObj) {
                uiRoot.authObj.startAuthenticating()
            }
        }
    }

    Keys.onEscapePressed: {
        PasswordSync.password = ""
        uiRoot.errorMessageText = ""
        uiRoot.pamPromptText = ""
    }

    Column {
        id: centerStack
        width: 380
        anchors.centerIn: parent
        spacing: 0
        scale: uiRoot.stackScale
        transformOrigin: Item.Center

        Row {
            id: bentoClockRow
            height: 64
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 8

            Item {
                width: 71
                height: 61
                Rectangle {
                    x: 3
                    y: 3
                    width: 68
                    height: 58
                    radius: 10
                    color: uiRoot.shadowColor
                }
                Rectangle {
                    width: 68
                    height: 58
                    radius: 10
                    color: uiRoot.marigoldColor
                    border.width: 2
                    border.color: uiRoot.frameColor
                    Text {
                        anchors.centerIn: parent
                        text: uiRoot.clockHour
                        color: "#1C1B19"
                        font.family: uiRoot.monoFont
                        font.pixelSize: 30
                        font.bold: true
                        renderType: Text.NativeRendering
                    }
                }
            }

            Text {
                height: 58
                verticalAlignment: Text.AlignVCenter
                text: ":"
                color: uiRoot.inkColor
                font.family: uiRoot.monoFont
                font.pixelSize: 28
                font.bold: true
                renderType: Text.NativeRendering
            }

            Item {
                width: 71
                height: 61
                Rectangle {
                    x: 3
                    y: 3
                    width: 68
                    height: 58
                    radius: 10
                    color: uiRoot.shadowColor
                }
                Rectangle {
                    width: 68
                    height: 58
                    radius: 10
                    color: uiRoot.marigoldColor
                    border.width: 2
                    border.color: uiRoot.frameColor
                    Text {
                        anchors.centerIn: parent
                        text: uiRoot.clockMinute
                        color: "#1C1B19"
                        font.family: uiRoot.monoFont
                        font.pixelSize: 30
                        font.bold: true
                        renderType: Text.NativeRendering
                    }
                }
            }

            Item {
                visible: uiRoot.clockAmPm.length > 0
                width: 35
                height: 61
                Rectangle {
                    x: 3
                    y: 3
                    width: 32
                    height: 58
                    radius: 10
                    color: uiRoot.shadowColor
                }
                Rectangle {
                    width: 32
                    height: 58
                    radius: 10
                    color: uiRoot.surfaceColor
                    border.width: 2
                    border.color: uiRoot.frameColor
                    Text {
                        anchors.centerIn: parent
                        text: uiRoot.clockAmPm
                        color: uiRoot.inkColor
                        font.family: uiRoot.monoFont
                        font.pixelSize: 12
                        font.bold: true
                        renderType: Text.NativeRendering
                    }
                }
            }

            Item {
                readonly property int calW: Math.max(96, Math.ceil(Math.max(lockWeekdayTxt.implicitWidth, lockMonthDayTxt.implicitWidth) + 24))
                width: calW + 3
                height: 61
                Rectangle {
                    x: 3
                    y: 3
                    width: parent.calW
                    height: 58
                    radius: 10
                    color: uiRoot.shadowColor
                }
                Rectangle {
                    width: parent.calW
                    height: 58
                    radius: 10
                    color: uiRoot.surfaceColor
                    clip: true

                    Rectangle {
                        x: 0
                        y: 0
                        width: parent.width
                        height: 22
                        radius: 10
                        color: uiRoot.coralColor
                    }

                    Rectangle {
                        x: 0
                        y: 12
                        width: parent.width
                        height: 10
                        color: uiRoot.coralColor
                    }

                    Rectangle {
                        x: 0
                        y: 22
                        width: parent.width
                        height: 2
                        color: uiRoot.frameColor
                    }

                    Text {
                        id: lockWeekdayTxt
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 2
                        height: 20
                        verticalAlignment: Text.AlignVCenter
                        text: uiRoot.clockWeekday
                        color: "#1C1B19"
                        font.family: uiRoot.monoFont
                        font.pixelSize: 10
                        font.bold: true
                        renderType: Text.NativeRendering
                    }

                    Text {
                        id: lockMonthDayTxt
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 24
                        height: 32
                        verticalAlignment: Text.AlignVCenter
                        text: uiRoot.clockMonthDay
                        color: uiRoot.inkColor
                        font.family: uiRoot.monoFont
                        font.pixelSize: 13
                        font.bold: true
                        renderType: Text.NativeRendering
                    }

                    Rectangle {
                        anchors.fill: parent
                        radius: 10
                        color: "transparent"
                        border.width: 2
                        border.color: uiRoot.frameColor
                        z: 2
                    }
                }
            }
        }

        Item {
            width: 1
            height: 14
        }

        Item {
            id: loginCardWrap
            width: 364
            height: loginCard.height + 4
            anchors.horizontalCenter: parent.horizontalCenter

            Rectangle {
                x: 4
                y: 4
                width: 360
                height: loginCard.height
                radius: 14
                color: uiRoot.shadowColor
            }

            Rectangle {
                id: loginCard
                width: 360
                height: cardCol.implicitHeight + 48
                radius: 14
                color: uiRoot.canvasColor
                border.width: 2
                border.color: uiRoot.frameColor

                Column {
                    id: cardCol
                    x: 24
                    y: 24
                    width: 312
                    spacing: 12

                    Rectangle {
                        width: 64
                        height: 64
                        anchors.horizontalCenter: parent.horizontalCenter
                        radius: 14
                        color: uiRoot.tintYellow
                        border.width: 2
                        border.color: uiRoot.frameColor
                        clip: true

                        Text {
                            anchors.centerIn: parent
                            visible: avatarImg.status !== Image.Ready
                            text: uiRoot.initialsFor(uiRoot.activeUser)
                            color: "#1C1B19"
                            font.family: uiRoot.uiFont
                            font.pixelSize: 22
                            font.bold: true
                            renderType: Text.NativeRendering
                        }

                        Image {
                            id: avatarImg
                            anchors.fill: parent
                            anchors.margins: 2
                            source: uiRoot.activeAvatar
                            fillMode: Image.PreserveAspectCrop
                            smooth: true
                            asynchronous: true
                            visible: status === Image.Ready
                        }
                    }

                    Column {
                        width: 312
                        spacing: 3

                        Text {
                            width: 312
                            horizontalAlignment: Text.AlignHCenter
                            text: uiRoot.activeUser
                            color: uiRoot.inkColor
                            font.family: uiRoot.uiFont
                            font.pixelSize: 16
                            font.bold: true
                            elide: Text.ElideRight
                            renderType: Text.NativeRendering
                        }

                    }

                    Rectangle {
                        visible: capsLockState.locked
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: capsRow.implicitWidth + 16
                        height: 24
                        radius: 6
                        color: uiRoot.marigoldColor
                        border.width: 1.5
                        border.color: "#1C1B19"

                        Row {
                            id: capsRow
                            anchors.centerIn: parent
                            spacing: 5
                            Image {
                                anchors.verticalCenter: parent.verticalCenter
                                source: Qt.resolvedUrl("../images/icons/warning.svg")
                                sourceSize.width: 13
                                sourceSize.height: 13
                            }
                            Text {
                                anchors.verticalCenter: parent.verticalCenter
                                text: "CAPS LOCK ON"
                                color: "#1C1B19"
                                font.family: uiRoot.monoFont
                                font.pixelSize: 10
                                font.bold: true
                                renderType: Text.NativeRendering
                            }
                        }
                    }

                    Rectangle {
                        id: passwordContainer
                        width: 312
                        height: 40
                        radius: 8
                        color: uiRoot.surfaceColor
                        border.width: 2
                        border.color: uiRoot.frameColor

                        Image {
                            id: lockIcon
                            x: 12
                            anchors.verticalCenter: parent.verticalCenter
                            source: Qt.resolvedUrl("../images/icons/lock.svg")
                            sourceSize.width: 16
                            sourceSize.height: 16
                        }

                        TextInput {
                            id: passwordInput
                            anchors.left: lockIcon.right
                            anchors.leftMargin: 8
                            anchors.right: eyeBtn.left
                            anchors.rightMargin: 6
                            anchors.top: parent.top
                            anchors.bottom: parent.bottom
                            verticalAlignment: TextInput.AlignVCenter
                            color: uiRoot.inkColor
                            selectionColor: uiRoot.marigoldColor
                            selectedTextColor: "#1C1B19"
                            font.family: uiRoot.uiFont
                            font.pixelSize: 13
                            echoMode: uiRoot.showPassword ? TextInput.Normal : TextInput.Password
                            focus: true
                            clip: true
                            renderType: Text.NativeRendering

                            onTextChanged: {
                                if (PasswordSync.password !== text) {
                                    PasswordSync.password = text
                                }
                            }

                            Keys.onReturnPressed: uiRoot.submitPassword()
                            Keys.onEnterPressed: uiRoot.submitPassword()

                            Text {
                                objectName: "promptPlaceholder"
                                anchors.fill: parent
                                verticalAlignment: Text.AlignVCenter
                                text: uiRoot.promptPlaceholder
                                color: uiRoot.placeholderColor
                                font.family: uiRoot.uiFont
                                font.pixelSize: 13
                                visible: passwordInput.text.length === 0
                                elide: Text.ElideRight
                                renderType: Text.NativeRendering
                            }
                        }

                        Item {
                            id: eyeBtn
                            width: 28
                            height: 28
                            anchors.right: parent.right
                            anchors.rightMargin: 6
                            anchors.verticalCenter: parent.verticalCenter

                            Rectangle {
                                anchors.fill: parent
                                radius: 6
                                color: eyeMouse.containsMouse ? "#F2ECE1" : "transparent"
                            }

                            Image {
                                anchors.centerIn: parent
                                source: uiRoot.showPassword
                                    ? Qt.resolvedUrl("../images/icons/eye-off.svg")
                                    : Qt.resolvedUrl("../images/icons/eye.svg")
                                sourceSize.width: 16
                                sourceSize.height: 16
                            }

                            MouseArea {
                                id: eyeMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: {
                                    uiRoot.showPassword = !uiRoot.showPassword
                                    passwordInput.forceActiveFocus()
                                }
                            }
                        }
                    }

                    Item {
                        width: 314
                        height: 42
                        anchors.horizontalCenter: parent.horizontalCenter

                        Rectangle {
                            x: 2
                            y: 2
                            width: 312
                            height: 40
                            radius: 8
                            color: uiRoot.shadowColor
                        }

                        Rectangle {
                            id: unlockBtn
                            x: unlockMouse.pressed ? 2 : (unlockMouse.containsMouse && !uiRoot.authBusy ? -1 : 0)
                            y: unlockMouse.pressed ? 2 : (unlockMouse.containsMouse && !uiRoot.authBusy ? -1 : 0)
                            width: 312
                            height: 40
                            radius: 8
                            color: unlockMouse.pressed ? uiRoot.marigoldColor : (unlockMouse.containsMouse && !uiRoot.authBusy ? uiRoot.unlockHoverColor : uiRoot.marigoldColor)
                            border.width: 2
                            border.color: uiRoot.frameColor
                            Behavior on x {
                                NumberAnimation {
                                    duration: unlockMouse.pressed ? 55 : 130
                                    easing.type: unlockMouse.pressed ? Easing.OutQuad : (unlockMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                                }
                            }
                            Behavior on y {
                                NumberAnimation {
                                    duration: unlockMouse.pressed ? 55 : 130
                                    easing.type: unlockMouse.pressed ? Easing.OutQuad : (unlockMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                                }
                            }
                            Behavior on color {
                                ColorAnimation { duration: 110; easing.type: Easing.OutCubic }
                            }

                            Text {
                                anchors.centerIn: parent
                                text: uiRoot.authBusy ? "Checking..." : "Unlock"
                                color: "#1C1B19"
                                font.family: uiRoot.uiFont
                                font.pixelSize: 13
                                font.bold: true
                                renderType: Text.NativeRendering
                            }

                            MouseArea {
                                id: unlockMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                enabled: !uiRoot.authBusy
                                onClicked: uiRoot.submitPassword()
                            }
                        }
                    }

                    Rectangle {
                        visible: uiRoot.errorMessageText.length > 0
                        width: 312
                        height: errorLbl.implicitHeight + 12
                        radius: 8
                        color: uiRoot.tintCoral
                        border.width: 1.5
                        border.color: "#1C1B19"

                        Text {
                            id: errorLbl
                            anchors.fill: parent
                            anchors.margins: 6
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            wrapMode: Text.Wrap
                            text: uiRoot.errorMessageText
                            color: uiRoot.errorTextCol
                            font.family: uiRoot.uiFont
                            font.pixelSize: 11
                            font.bold: true
                            renderType: Text.NativeRendering
                        }
                    }

                    Rectangle {
                        visible: uiRoot.infoMessageText.length > 0
                        width: 312
                        height: infoLbl.implicitHeight + 12
                        radius: 8
                        color: uiRoot.tintYellow
                        border.width: 1.5
                        border.color: "#1C1B19"

                        Text {
                            id: infoLbl
                            anchors.fill: parent
                            anchors.margins: 6
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            wrapMode: Text.Wrap
                            text: uiRoot.infoMessageText
                            color: "#1C1B19"
                            font.family: uiRoot.uiFont
                            font.pixelSize: 11
                            font.bold: true
                            renderType: Text.NativeRendering
                        }
                    }
                }
            }
        }

        Item {
            width: 1
            height: 16
        }

        Row {
            id: powerBar
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 10

            Repeater {
                model: [
                    { "label": "Sleep", "icon": "sleep.svg", "action": "suspend", "enabled": sessionManagement.canSuspend },
                    { "label": "Restart", "icon": "restart.svg", "action": "reboot", "enabled": sessionManagement.canReboot },
                    { "label": "Power Off", "icon": "power.svg", "action": "shutdown", "enabled": sessionManagement.canShutdown }
                ]

                delegate: Item {
                    required property var modelData
                    visible: modelData.enabled === true
                    width: 108
                    height: 38

                    Rectangle {
                        x: 2
                        y: 2
                        width: 106
                        height: 36
                        radius: 8
                        color: uiRoot.shadowColor
                    }

                    Rectangle {
                        id: pillFace
                        x: pwrMouse.pressed ? 2 : (pwrMouse.containsMouse ? -1 : 0)
                        y: pwrMouse.pressed ? 2 : (pwrMouse.containsMouse ? -1 : 0)
                        width: 106
                        height: 36
                        radius: 8
                        color: pwrMouse.containsMouse
                            ? (modelData.action === "shutdown" ? uiRoot.dangerHoverColor : uiRoot.selectionSoft)
                            : uiRoot.surfaceColor
                        border.width: 2
                        border.color: uiRoot.frameColor
                        Behavior on x {
                            NumberAnimation {
                                duration: pwrMouse.pressed ? 55 : 130
                                easing.type: pwrMouse.pressed ? Easing.OutQuad : (pwrMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                            }
                        }
                        Behavior on y {
                            NumberAnimation {
                                duration: pwrMouse.pressed ? 55 : 130
                                easing.type: pwrMouse.pressed ? Easing.OutQuad : (pwrMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                            }
                        }
                        Behavior on color {
                            ColorAnimation { duration: 110; easing.type: Easing.OutCubic }
                        }

                        Row {
                            anchors.centerIn: parent
                            spacing: 6
                            Image {
                                anchors.verticalCenter: parent.verticalCenter
                                source: Qt.resolvedUrl("../images/icons/" + modelData.icon)
                                sourceSize.width: 16
                                sourceSize.height: 16
                            }
                            Text {
                                anchors.verticalCenter: parent.verticalCenter
                                text: modelData.label
                                color: uiRoot.inkColor
                                font.family: uiRoot.uiFont
                                font.pixelSize: 12
                                font.bold: true
                                renderType: Text.NativeRendering
                            }
                        }

                        MouseArea {
                            id: pwrMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                if (modelData.action === "suspend") {
                                    sessionManagement.suspend()
                                } else if (modelData.action === "reboot") {
                                    sessionManagement.requestReboot(SessionManagement.ConfirmationMode.Skip)
                                } else if (modelData.action === "shutdown") {
                                    sessionManagement.requestShutdown(SessionManagement.ConfirmationMode.Skip)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
