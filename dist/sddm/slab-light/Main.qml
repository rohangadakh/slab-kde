import QtQuick
import QtQuick.Window

Item {
    id: sddmRoot
    width: 1366
    height: 768

    property int userIndex: 0
    property int sessionIndex: 0
    property bool showPassword: false
    property bool loggingIn: false
    readonly property bool capsOn: Boolean(typeof keyboard !== "undefined" && keyboard && keyboard.capsLock)
    property string errorBanner: ""
    readonly property real stackScale: Math.min(1.0, (height - 24) / Math.max(1, centerStack.implicitHeight))

    property string clockHour: "00"
    property string clockMinute: "00"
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
    readonly property string loginHoverColor: "#FFE885"
    readonly property string disabledFillColor: "#F2ECE1"
    readonly property string disabledTextColor: "#4E4942"
    readonly property string dangerColor: "#FF8080"
    readonly property string dangerHoverColor: sddmRoot.dangerColor
    readonly property string coralColor: "#FF9E8A"
    readonly property string tintCoral: "#FF9E8A"
    readonly property string errorTextCol: "#A82424"

    readonly property var sddmObj: typeof sddm !== "undefined" ? sddm : null
    readonly property var userModelObj: typeof userModel !== "undefined" ? userModel : null
    readonly property var sessionModelObj: typeof sessionModel !== "undefined" ? sessionModel : null
    readonly property var keyboardObj: typeof keyboard !== "undefined" ? keyboard : null
    readonly property bool autoFocusPassword: {
        if (typeof config === "undefined" || !config || config.AutoFocusPassword === undefined || config.AutoFocusPassword === null || config.AutoFocusPassword === "") {
            return true
        }
        return String(config.AutoFocusPassword).trim().toLowerCase() !== "false"
    }

    readonly property string currentUserName: userView.currentItem && userView.currentItem.userName
        ? userView.currentItem.userName
        : "user"
    readonly property string currentUserRealName: userView.currentItem && userView.currentItem.userRealName
        ? userView.currentItem.userRealName
        : currentUserName
    readonly property string currentUserIcon: userView.currentItem && userView.currentItem.userIcon
        ? userView.currentItem.userIcon
        : ""
    readonly property string currentSessionName: sessionView.currentItem && sessionView.currentItem.sessionName
        ? sessionView.currentItem.sessionName
        : "Plasma (Wayland)"

    function updateClock() {
        const now = new Date()
        clockHour = String(now.getHours()).padStart(2, "0")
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

    function cycleUser(delta) {
        if (userView.count <= 1) {
            return
        }
        userIndex = (userIndex + delta + userView.count) % userView.count
        userView.currentIndex = userIndex
        passwordBox.forceActiveFocus()
    }

    function cycleSession() {
        if (sessionView.count <= 1) {
            return
        }
        sessionIndex = (sessionIndex + 1) % sessionView.count
        sessionView.currentIndex = sessionIndex
    }

    function cycleKeyboardLayout() {
        if (!keyboardObj || !keyboardObj.layouts || keyboardObj.layouts.length <= 1) {
            return
        }
        keyboardObj.currentLayout = (keyboardObj.currentLayout + 1) % keyboardObj.layouts.length
    }

    function layoutShortName() {
        if (!keyboardObj || !keyboardObj.layouts || keyboardObj.layouts.length === 0) {
            return "US"
        }
        const item = keyboardObj.layouts[keyboardObj.currentLayout]
        return item && item.shortName ? String(item.shortName).toUpperCase() : "US"
    }

    function submitLogin() {
        if (!sddmObj || loggingIn) {
            return
        }
        errorBanner = ""
        loggingIn = true
        loginTimeout.restart()
        sddmObj.login(currentUserName, passwordBox.text, sessionIndex)
    }

    ListView {
        id: userView
        visible: false
        width: 1
        height: 1
        model: sddmRoot.userModelObj
        currentIndex: sddmRoot.userIndex
        delegate: Item {
            readonly property string userName: typeof name !== "undefined" ? String(name) : "user"
            readonly property string userRealName: typeof realName !== "undefined" && realName ? String(realName) : userName
            readonly property string userIcon: typeof icon !== "undefined" ? String(icon) : ""
        }
    }

    ListView {
        id: sessionView
        visible: false
        width: 1
        height: 1
        model: sddmRoot.sessionModelObj
        currentIndex: sddmRoot.sessionIndex
        delegate: Item {
            readonly property string sessionName: typeof name !== "undefined" ? String(name) : "Plasma (Wayland)"
        }
    }

    Timer {
        interval: 1000
        repeat: true
        running: true
        onTriggered: sddmRoot.updateClock()
    }

    Connections {
        target: sddmRoot.sddmObj
        ignoreUnknownSignals: true
        function onLoginFailed() {
            loginTimeout.stop()
            sddmRoot.loggingIn = false
            sddmRoot.errorBanner = "Login failed. Check your password."
            passwordBox.text = ""
            passwordBox.forceActiveFocus()
        }
        function onLoginSucceeded() {
            loginTimeout.stop()
            sddmRoot.loggingIn = false
            sddmRoot.errorBanner = ""
        }
        function onInformationMessage(message) {
            if (message) {
                sddmRoot.errorBanner = String(message)
            }
        }
    }

    Timer {
        id: loginTimeout
        interval: 15000
        running: false
        repeat: false
        onTriggered: {
            if (sddmRoot.loggingIn) {
                sddmRoot.loggingIn = false
                sddmRoot.errorBanner = "Login timed out. Try again."
            }
        }
    }

    Component.onCompleted: {
        updateClock()
        if (userModelObj && typeof userModelObj.lastIndex === "number" && userModelObj.lastIndex >= 0) {
            userIndex = userModelObj.lastIndex
            userView.currentIndex = userIndex
        }
        if (sessionModelObj && typeof sessionModelObj.lastIndex === "number" && sessionModelObj.lastIndex >= 0) {
            sessionIndex = sessionModelObj.lastIndex
            sessionView.currentIndex = sessionIndex
        }
        if (autoFocusPassword) {
            passwordBox.forceActiveFocus()
        }
    }

    Rectangle {
        anchors.fill: parent
        color: sddmRoot.canvasColor
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("background.png")
        fillMode: Image.PreserveAspectCrop
        smooth: true
        asynchronous: true
    }

    Column {
        id: centerStack
        width: 380
        anchors.centerIn: parent
        spacing: 0
        scale: sddmRoot.stackScale
        transformOrigin: Item.Center

        Row {
            id: clockRow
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
                    color: sddmRoot.shadowColor
                }
                Rectangle {
                    width: 68
                    height: 58
                    radius: 10
                    color: sddmRoot.marigoldColor
                    border.width: 2
                    border.color: sddmRoot.frameColor
                    Text {
                        anchors.centerIn: parent
                        text: sddmRoot.clockHour
                        color: "#1C1B19"
                        font.family: sddmRoot.monoFont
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
                color: sddmRoot.inkColor
                font.family: sddmRoot.monoFont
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
                    color: sddmRoot.shadowColor
                }
                Rectangle {
                    width: 68
                    height: 58
                    radius: 10
                    color: sddmRoot.marigoldColor
                    border.width: 2
                    border.color: sddmRoot.frameColor
                    Text {
                        anchors.centerIn: parent
                        text: sddmRoot.clockMinute
                        color: "#1C1B19"
                        font.family: sddmRoot.monoFont
                        font.pixelSize: 30
                        font.bold: true
                        renderType: Text.NativeRendering
                    }
                }
            }

            Item {
                readonly property int calW: Math.max(96, Math.ceil(Math.max(sddmWeekdayTxt.implicitWidth, sddmMonthDayTxt.implicitWidth) + 24))
                width: calW + 3
                height: 61
                Rectangle {
                    x: 3
                    y: 3
                    width: parent.calW
                    height: 58
                    radius: 10
                    color: sddmRoot.shadowColor
                }
                Rectangle {
                    width: parent.calW
                    height: 58
                    radius: 10
                    color: sddmRoot.surfaceColor
                    clip: true

                    Rectangle {
                        x: 0
                        y: 0
                        width: parent.width
                        height: 22
                        radius: 10
                        color: sddmRoot.coralColor
                    }

                    Rectangle {
                        x: 0
                        y: 12
                        width: parent.width
                        height: 10
                        color: sddmRoot.coralColor
                    }

                    Rectangle {
                        x: 0
                        y: 22
                        width: parent.width
                        height: 2
                        color: sddmRoot.frameColor
                    }

                    Text {
                        id: sddmWeekdayTxt
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 2
                        height: 20
                        verticalAlignment: Text.AlignVCenter
                        text: sddmRoot.clockWeekday
                        color: "#1C1B19"
                        font.family: sddmRoot.monoFont
                        font.pixelSize: 10
                        font.bold: true
                        renderType: Text.NativeRendering
                    }

                    Text {
                        id: sddmMonthDayTxt
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 24
                        height: 32
                        verticalAlignment: Text.AlignVCenter
                        text: sddmRoot.clockMonthDay
                        color: sddmRoot.inkColor
                        font.family: sddmRoot.monoFont
                        font.pixelSize: 13
                        font.bold: true
                        renderType: Text.NativeRendering
                    }

                    Rectangle {
                        anchors.fill: parent
                        radius: 10
                        color: "transparent"
                        border.width: 2
                        border.color: sddmRoot.frameColor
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
            width: 364
            height: loginCard.height + 4
            anchors.horizontalCenter: parent.horizontalCenter

            Rectangle {
                x: 4
                y: 4
                width: 360
                height: loginCard.height
                radius: 14
                color: sddmRoot.shadowColor
            }

            Rectangle {
                id: loginCard
                width: 360
                height: cardCol.implicitHeight + 56
                radius: 14
                color: sddmRoot.canvasColor
                border.width: 2
                border.color: sddmRoot.frameColor

                Column {
                    id: cardCol
                    x: 28
                    y: 28
                    width: 304
                    spacing: 14

                    Rectangle {
                        width: 68
                        height: 68
                        anchors.horizontalCenter: parent.horizontalCenter
                        radius: 14
                        color: sddmRoot.tintYellow
                        border.width: 2
                        border.color: sddmRoot.frameColor
                        clip: true

                        Text {
                            anchors.centerIn: parent
                            visible: avatarImage.status !== Image.Ready
                            text: sddmRoot.initialsFor(sddmRoot.currentUserRealName)
                            color: "#1C1B19"
                            font.family: sddmRoot.uiFont
                            font.pixelSize: 22
                            font.bold: true
                            renderType: Text.NativeRendering
                        }

                        Image {
                            id: avatarImage
                            anchors.fill: parent
                            anchors.margins: 2
                            source: sddmRoot.currentUserIcon
                            fillMode: Image.PreserveAspectCrop
                            smooth: true
                            asynchronous: true
                            visible: status === Image.Ready
                        }
                    }

                    Column {
                        width: 304
                        spacing: 3

                        Text {
                            width: 304
                            horizontalAlignment: Text.AlignHCenter
                            text: sddmRoot.currentUserRealName
                            color: sddmRoot.inkColor
                            font.family: sddmRoot.uiFont
                            font.pixelSize: 16
                            font.bold: true
                            elide: Text.ElideRight
                            renderType: Text.NativeRendering
                        }

                    }

                    Row {
                        visible: userView.count > 1
                        anchors.horizontalCenter: parent.horizontalCenter
                        spacing: 8

                        Rectangle {
                            width: 28
                            height: 24
                            radius: 6
                            color: prevUserMouse.containsMouse ? sddmRoot.selectionSoft : sddmRoot.surfaceColor
                            border.width: 1.5
                            border.color: sddmRoot.frameColor
                            x: prevUserMouse.pressed ? 1 : (prevUserMouse.containsMouse ? -1 : 0)
                            y: prevUserMouse.pressed ? 1 : (prevUserMouse.containsMouse ? -1 : 0)
                            Behavior on color {
                                ColorAnimation { duration: 110; easing.type: Easing.OutCubic }
                            }
                            Behavior on x {
                                NumberAnimation {
                                    duration: prevUserMouse.pressed ? 55 : 130
                                    easing.type: prevUserMouse.pressed ? Easing.OutQuad : Easing.OutCubic
                                }
                            }
                            Behavior on y {
                                NumberAnimation {
                                    duration: prevUserMouse.pressed ? 55 : 130
                                    easing.type: prevUserMouse.pressed ? Easing.OutQuad : Easing.OutCubic
                                }
                            }
                            Text {
                                anchors.centerIn: parent
                                text: "<"
                                color: sddmRoot.inkColor
                                font.family: sddmRoot.monoFont
                                font.pixelSize: 12
                                font.bold: true
                                renderType: Text.NativeRendering
                            }
                            MouseArea {
                                id: prevUserMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: sddmRoot.cycleUser(-1)
                            }
                        }

                        Rectangle {
                            width: 28
                            height: 24
                            radius: 6
                            color: nextUserMouse.containsMouse ? sddmRoot.selectionSoft : sddmRoot.surfaceColor
                            border.width: 1.5
                            border.color: sddmRoot.frameColor
                            x: nextUserMouse.pressed ? 1 : (nextUserMouse.containsMouse ? -1 : 0)
                            y: nextUserMouse.pressed ? 1 : (nextUserMouse.containsMouse ? -1 : 0)
                            Behavior on color {
                                ColorAnimation { duration: 110; easing.type: Easing.OutCubic }
                            }
                            Behavior on x {
                                NumberAnimation {
                                    duration: nextUserMouse.pressed ? 55 : 130
                                    easing.type: nextUserMouse.pressed ? Easing.OutQuad : Easing.OutCubic
                                }
                            }
                            Behavior on y {
                                NumberAnimation {
                                    duration: nextUserMouse.pressed ? 55 : 130
                                    easing.type: nextUserMouse.pressed ? Easing.OutQuad : Easing.OutCubic
                                }
                            }
                            Text {
                                anchors.centerIn: parent
                                text: ">"
                                color: sddmRoot.inkColor
                                font.family: sddmRoot.monoFont
                                font.pixelSize: 12
                                font.bold: true
                                renderType: Text.NativeRendering
                            }
                            MouseArea {
                                id: nextUserMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: sddmRoot.cycleUser(1)
                            }
                        }
                    }

                    Rectangle {
                        visible: sddmRoot.capsOn
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: capsBadgeRow.implicitWidth + 16
                        height: 24
                        radius: 6
                        color: sddmRoot.marigoldColor
                        border.width: 1.5
                        border.color: sddmRoot.frameColor
                        Row {
                            id: capsBadgeRow
                            anchors.centerIn: parent
                            spacing: 5
                            Image {
                                anchors.verticalCenter: parent.verticalCenter
                                source: Qt.resolvedUrl("icons/warning.svg")
                                sourceSize.width: 13
                                sourceSize.height: 13
                            }
                            Text {
                                anchors.verticalCenter: parent.verticalCenter
                                text: "CAPS LOCK ON"
                                color: "#1C1B19"
                                font.family: sddmRoot.monoFont
                                font.pixelSize: 10
                                font.bold: true
                                renderType: Text.NativeRendering
                            }
                        }
                    }

                    Rectangle {
                        width: 304
                        height: 42
                        radius: 8
                        color: sddmRoot.surfaceColor
                        border.width: 2
                        border.color: sddmRoot.frameColor

                        Image {
                            id: lockIcon
                            x: 12
                            anchors.verticalCenter: parent.verticalCenter
                            source: Qt.resolvedUrl("icons/lock.svg")
                            sourceSize.width: 16
                            sourceSize.height: 16
                        }

                        TextInput {
                            id: passwordBox
                            anchors.left: lockIcon.right
                            anchors.leftMargin: 8
                            anchors.right: revealBtn.left
                            anchors.rightMargin: 6
                            anchors.top: parent.top
                            anchors.bottom: parent.bottom
                            verticalAlignment: TextInput.AlignVCenter
                            color: sddmRoot.inkColor
                            selectionColor: sddmRoot.marigoldColor
                            selectedTextColor: "#1C1B19"
                            font.family: sddmRoot.uiFont
                            font.pixelSize: 13
                            echoMode: sddmRoot.showPassword ? TextInput.Normal : TextInput.Password
                            focus: sddmRoot.autoFocusPassword
                            clip: true
                            renderType: Text.NativeRendering

                            Keys.onReturnPressed: sddmRoot.submitLogin()
                            Keys.onEnterPressed: sddmRoot.submitLogin()

                            Text {
                                anchors.fill: parent
                                verticalAlignment: Text.AlignVCenter
                                text: "Enter password..."
                                color: "#666057"
                                font.family: sddmRoot.uiFont
                                font.pixelSize: 13
                                visible: passwordBox.text.length === 0
                                renderType: Text.NativeRendering
                            }
                        }

                        Item {
                            id: revealBtn
                            width: 28
                            height: 28
                            anchors.right: parent.right
                            anchors.rightMargin: 6
                            anchors.verticalCenter: parent.verticalCenter

                            Rectangle {
                                anchors.fill: parent
                                radius: 6
                                color: revealMouse.containsMouse ? "#F2ECE1" : "transparent"
                            }

                            Image {
                                anchors.centerIn: parent
                                source: sddmRoot.showPassword
                                    ? Qt.resolvedUrl("icons/eye-off.svg")
                                    : Qt.resolvedUrl("icons/eye.svg")
                                sourceSize.width: 16
                                sourceSize.height: 16
                            }

                            MouseArea {
                                id: revealMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: {
                                    sddmRoot.showPassword = !sddmRoot.showPassword
                                    passwordBox.forceActiveFocus()
                                }
                            }
                        }
                    }

                    Item {
                        width: 306
                        height: 44
                        anchors.horizontalCenter: parent.horizontalCenter

                        Rectangle {
                            x: 2
                            y: 2
                            width: 304
                            height: 42
                            radius: 8
                            color: sddmRoot.shadowColor
                        }

                        Rectangle {
                            x: loginBtnMouse.pressed ? 2 : (loginBtnMouse.containsMouse && !sddmRoot.loggingIn ? -1 : 0)
                            y: loginBtnMouse.pressed ? 2 : (loginBtnMouse.containsMouse && !sddmRoot.loggingIn ? -1 : 0)
                            width: 304
                            height: 42
                            radius: 8
                            color: sddmRoot.loggingIn ? sddmRoot.disabledFillColor : (loginBtnMouse.pressed ? sddmRoot.marigoldColor : (loginBtnMouse.containsMouse ? sddmRoot.loginHoverColor : sddmRoot.marigoldColor))
                            border.width: 2
                            border.color: sddmRoot.frameColor
                            Behavior on x {
                                NumberAnimation {
                                    duration: loginBtnMouse.pressed ? 55 : 130
                                    easing.type: loginBtnMouse.pressed ? Easing.OutQuad : (loginBtnMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                                }
                            }
                            Behavior on y {
                                NumberAnimation {
                                    duration: loginBtnMouse.pressed ? 55 : 130
                                    easing.type: loginBtnMouse.pressed ? Easing.OutQuad : (loginBtnMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                                }
                            }
                            Behavior on color {
                                ColorAnimation { duration: 110; easing.type: Easing.OutCubic }
                            }

                            Text {
                                anchors.centerIn: parent
                                text: sddmRoot.loggingIn ? "Signing In..." : "Log In"
                                color: sddmRoot.loggingIn ? sddmRoot.disabledTextColor : "#1C1B19"
                                font.family: sddmRoot.uiFont
                                font.pixelSize: 13
                                font.bold: true
                                renderType: Text.NativeRendering
                            }

                            MouseArea {
                                id: loginBtnMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                enabled: !sddmRoot.loggingIn
                                onClicked: sddmRoot.submitLogin()
                            }
                        }
                    }

                    Rectangle {
                        visible: sddmRoot.errorBanner.length > 0
                        width: 304
                        height: errBannerText.implicitHeight + 12
                        radius: 8
                        color: sddmRoot.tintCoral
                        border.width: 1.5
                        border.color: sddmRoot.frameColor

                        Text {
                            id: errBannerText
                            anchors.fill: parent
                            anchors.margins: 6
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            wrapMode: Text.Wrap
                            text: sddmRoot.errorBanner
                            color: "#1C1B19"
                            font.family: sddmRoot.uiFont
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
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 10

            Repeater {
                model: [
                    { "label": "Sleep", "icon": "sleep.svg", "action": "suspend", "enabled": Boolean(sddmRoot.sddmObj && sddmRoot.sddmObj.canSuspend) },
                    { "label": "Restart", "icon": "restart.svg", "action": "reboot", "enabled": Boolean(sddmRoot.sddmObj && sddmRoot.sddmObj.canReboot) },
                    { "label": "Shut Down", "icon": "power.svg", "action": "powerOff", "enabled": Boolean(sddmRoot.sddmObj && sddmRoot.sddmObj.canPowerOff) }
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
                        color: sddmRoot.shadowColor
                    }

                    Rectangle {
                        id: pFace
                        x: pMouse.pressed ? 2 : (pMouse.containsMouse ? -1 : 0)
                        y: pMouse.pressed ? 2 : (pMouse.containsMouse ? -1 : 0)
                        width: 106
                        height: 36
                        radius: 8
                        color: pMouse.containsMouse
                            ? (modelData.action === "powerOff" ? sddmRoot.dangerHoverColor : sddmRoot.selectionSoft)
                            : sddmRoot.surfaceColor
                        border.width: 2
                        border.color: sddmRoot.frameColor
                        Behavior on x {
                            NumberAnimation {
                                duration: pMouse.pressed ? 55 : 130
                                easing.type: pMouse.pressed ? Easing.OutQuad : (pMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                            }
                        }
                        Behavior on y {
                            NumberAnimation {
                                duration: pMouse.pressed ? 55 : 130
                                easing.type: pMouse.pressed ? Easing.OutQuad : (pMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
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
                                source: Qt.resolvedUrl("icons/" + modelData.icon)
                                sourceSize.width: 16
                                sourceSize.height: 16
                            }
                            Text {
                                anchors.verticalCenter: parent.verticalCenter
                                text: modelData.label
                                color: sddmRoot.inkColor
                                font.family: sddmRoot.uiFont
                                font.pixelSize: 12
                                font.bold: true
                                renderType: Text.NativeRendering
                            }
                        }

                        MouseArea {
                            id: pMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                if (!sddmRoot.sddmObj) {
                                    return
                                }
                                if (modelData.action === "suspend") {
                                    sddmRoot.sddmObj.suspend()
                                } else if (modelData.action === "reboot") {
                                    sddmRoot.sddmObj.reboot()
                                } else if (modelData.action === "powerOff") {
                                    sddmRoot.sddmObj.powerOff()
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    Row {
        id: utilityStrip
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 24
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 10
        scale: sddmRoot.stackScale
        transformOrigin: Item.Bottom

        Item {
            readonly property int chipW: Math.min(220, Math.max(96, Math.ceil(sessionChipRow.implicitWidth + 24)))
            width: chipW + 2
            height: 32
            visible: sessionView.count > 0

            Rectangle {
                x: 2
                y: 2
                width: parent.chipW
                height: 30
                radius: 8
                color: sddmRoot.shadowColor
            }

            Rectangle {
                x: sessionMouse.pressed ? 2 : (sessionMouse.containsMouse ? -1 : 0)
                y: sessionMouse.pressed ? 2 : (sessionMouse.containsMouse ? -1 : 0)
                width: parent.chipW
                height: 30
                radius: 8
                color: sessionMouse.containsMouse ? sddmRoot.selectionSoft : sddmRoot.surfaceColor
                border.width: 1.5
                border.color: sddmRoot.frameColor
                Behavior on x {
                    NumberAnimation {
                        duration: sessionMouse.pressed ? 55 : 130
                        easing.type: sessionMouse.pressed ? Easing.OutQuad : (sessionMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                    }
                }
                Behavior on y {
                    NumberAnimation {
                        duration: sessionMouse.pressed ? 55 : 130
                        easing.type: sessionMouse.pressed ? Easing.OutQuad : (sessionMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                    }
                }
                Behavior on color {
                    ColorAnimation { duration: 110; easing.type: Easing.OutCubic }
                }

                Row {
                    id: sessionChipRow
                    anchors.centerIn: parent
                    spacing: 6

                    Text {
                        width: Math.min(180, implicitWidth)
                        anchors.verticalCenter: parent.verticalCenter
                        elide: Text.ElideRight
                        text: sddmRoot.currentSessionName
                        color: sddmRoot.inkColor
                        font.family: sddmRoot.uiFont
                        font.pixelSize: 11
                        font.bold: true
                        renderType: Text.NativeRendering
                    }

                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        text: "▾"
                        color: sddmRoot.mutedColor
                        font.family: sddmRoot.monoFont
                        font.pixelSize: 10
                        font.bold: true
                        renderType: Text.NativeRendering
                    }
                }

                MouseArea {
                    id: sessionMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: sddmRoot.cycleSession()
                }
            }
        }

        Item {
            readonly property int chipW: Math.max(58, Math.ceil(kbdChipRow.implicitWidth + 20))
            width: chipW + 2
            height: 32

            Rectangle {
                x: 2
                y: 2
                width: parent.chipW
                height: 30
                radius: 8
                color: sddmRoot.shadowColor
            }

            Rectangle {
                x: kbdMouse.pressed ? 2 : (kbdMouse.containsMouse ? -1 : 0)
                y: kbdMouse.pressed ? 2 : (kbdMouse.containsMouse ? -1 : 0)
                width: parent.chipW
                height: 30
                radius: 8
                color: kbdMouse.containsMouse ? sddmRoot.selectionSoft : sddmRoot.surfaceColor
                border.width: 1.5
                border.color: sddmRoot.frameColor
                Behavior on x {
                    NumberAnimation {
                        duration: kbdMouse.pressed ? 55 : 130
                        easing.type: kbdMouse.pressed ? Easing.OutQuad : (kbdMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                    }
                }
                Behavior on y {
                    NumberAnimation {
                        duration: kbdMouse.pressed ? 55 : 130
                        easing.type: kbdMouse.pressed ? Easing.OutQuad : (kbdMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                    }
                }
                Behavior on color {
                    ColorAnimation { duration: 110; easing.type: Easing.OutCubic }
                }

                Row {
                    id: kbdChipRow
                    anchors.centerIn: parent
                    spacing: 5

                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        text: sddmRoot.layoutShortName()
                        color: sddmRoot.inkColor
                        font.family: sddmRoot.monoFont
                        font.pixelSize: 11
                        font.bold: true
                        renderType: Text.NativeRendering
                    }

                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        text: "▾"
                        color: sddmRoot.mutedColor
                        font.family: sddmRoot.monoFont
                        font.pixelSize: 10
                        font.bold: true
                        renderType: Text.NativeRendering
                    }
                }

                MouseArea {
                    id: kbdMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: sddmRoot.cycleKeyboardLayout()
                }
            }
        }
    }
}
