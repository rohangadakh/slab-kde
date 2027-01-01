#!/usr/bin/env python3
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

import slab_brand
from hugeicons_loader import render_hugeicon_svg


ICON_MAPPING = {
    "eye": "EyeIcon",
    "eye-off": "EyeOffIcon",
    "lock": "LockIcon",
    "sleep": "Moon02Icon",
    "restart": "Refresh01Icon",
    "power": "ShutDownIcon",
    "warning": "Alert02Icon",
    "user": "UserIcon",
    "volume": "VolumeHighIcon",
    "volume-muted": "MuteIcon",
    "microphone": "Mic01Icon",
    "sun": "Sun01Icon",
}


def _write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def _emit_icons(icons_dir: Path, stroke_color: str) -> list[Path]:
    icons_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for out_name, huge_name in ICON_MAPPING.items():
        icon_stroke = "#1C1B19" if out_name == "warning" else stroke_color
        svg_bytes = render_hugeicon_svg(
            huge_name,
            size=24,
            stroke=icon_stroke,
            stroke_width=1.5,
            fill="none",
        )
        out_path = icons_dir / f"{out_name}.svg"
        _write_bytes(out_path, svg_bytes)
        written.append(out_path)
    return written


def _build_metadata_json(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    mode_kw = "Dark" if m["slug"] == "slab-dark" else "Light"
    payload: dict[str, Any] = {
        "KPackageStructure": "Plasma/LookAndFeel",
        "KPlugin": {
            "Authors": [
                {
                    "Email": m["author_email"],
                    "Name": m["author_name"],
                }
            ],
            "Category": "",
            "Description": (
                "Neo-Brutalist Warm Obsidian Global Theme for KDE Plasma 6"
                if m["slug"] == "slab-dark"
                else "Neo-Brutalist Warm Risograph Paper Global Theme for KDE Plasma 6"
            ),
            "Id": f"org.kde.{m['slug']}",
            "License": m["license_code"],
            "Name": m["display_name"],
            "Version": m["version"],
            "Website": m["repo_url"],
        },
        "Keywords": f"Desktop;Workspace;Appearance;Look and Feel;Neo-Brutalism;Slab;{mode_kw};Splash;Lock;",
    }
    if m["slug"] == "slab-light":
        payload["X-KPackage-Dependencies"] = [
            "kns://colorschemes.knsrc/api.kde-look.org/2384983",
            "kns://plasma-themes.knsrc/api.kde-look.org/2384987",
            "kns://aurorae.knsrc/api.kde-look.org/2384989",
            "kns://icons.knsrc/api.kde-look.org/2384986",
            "kns://wallpaper.knsrc/api.kde-look.org/2384990",
        ]
    payload["X-Plasma-APIVersion"] = "2"
    return json.dumps(payload, indent=2) + "\n"


def _build_defaults_ini(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    slug = m["slug"]
    scheme = m["scheme_basename"]
    icon_slug = tokens["icons"]["theme_slug"]
    cursor_theme = "breeze_cursors" if slug == "slab-dark" else "Breeze_Light"
    return "\n".join(
        [
            "[kdeglobals][General]",
            f"ColorScheme={scheme}",
            "",
            "[kdeglobals][Icons]",
            f"Theme={icon_slug}",
            "",
            "[kcminputrc][Mouse]",
            f"cursorTheme={cursor_theme}",
            "",
            "[plasmarc][Theme]",
            f"name={slug}",
            "",
            "[kwinrc][org.kde.kdecoration2]",
            "library=org.kde.kwin.aurorae.v2",
            f"theme=__aurorae__svg__{slug}",
            "",
            "[Wallpaper]",
            f"Image={scheme}",
            "",
            "[ksplashrc][KSplash]",
            f"Theme=org.kde.{slug}",
            "Engine=KSplashQML",
            "",
        ]
    )


def _build_splash_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    t = tokens["typography"]
    ui_font = t["ui_font"]
    mono_font = t["mono_font"]
    shadow_col = tokens["geometry"]["shadow_sm"]["color"]
    return f"""import QtQuick

Rectangle {{
    id: root
    color: "{c['canvas']}"

    property int stage: 0

    readonly property string uiFont: "{ui_font}"
    readonly property string monoFont: "{mono_font}"
    readonly property string inkColor: "{c['ink']}"
    readonly property string mutedColor: "{c['ink_inactive']}"
    readonly property string surfaceColor: "{c['surface']}"
    readonly property string marigoldColor: "{c['accent_primary']}"
    readonly property string coralColor: "{c['pastel_coral']}"
    readonly property string skyColor: "{c['pastel_sky']}"
    readonly property string mintColor: "{c['pastel_mint']}"
    readonly property string trackColor: "{c['canvas_alt']}"
    readonly property string shadowColor: "{shadow_col}"

    Image {{
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: -28
        width: 64
        height: 64
        source: Qt.resolvedUrl("../images/slab-logo-emblem.svg")
        fillMode: Image.PreserveAspectFit
        smooth: true
    }}

    Rectangle {{
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: 34
        width: 220
        height: 10
        radius: 5
        color: root.surfaceColor
        border.width: 2
        border.color: root.inkColor
        clip: true

        Rectangle {{
            x: 2
            y: 2
            height: 6
            radius: 3
            width: Math.max(8, Math.round(216 * Math.min(1, Math.max(0.04, root.stage / 6))))
            color: root.marigoldColor
            Behavior on width {{
                NumberAnimation {{
                    duration: 130
                    easing.type: Easing.OutCubic
                }}
            }}
        }}
    }}
}}
"""


def _build_password_sync_qml() -> str:
    return """pragma Singleton

import QtQuick

QtObject {
    property string password: ""
}
"""


def _build_lockscreen_qmldir() -> str:
    return "singleton PasswordSync 1.0 PasswordSync.qml\n"


def _build_lockscreen_qml() -> str:
    return """import QtQuick

Item {
    id: root
    property bool debug: false
    property string notification: ""
    signal clearPassword()
    signal notificationRepeated()
    property bool viewVisible: false

    LayoutMirroring.enabled: Application.layoutDirection === Qt.RightToLeft
    LayoutMirroring.childrenInherit: true

    implicitWidth: 1366
    implicitHeight: 768

    LockScreenUi {
        anchors.fill: parent
        lockRoot: root
    }
}
"""


def _build_lockscreen_ui_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    t = tokens["typography"]
    ui_font = t["ui_font"]
    mono_font = t["mono_font"]
    is_dark = tokens.get("meta", {}).get("slug") == "slab-dark"
    dk = tokens.get("dark", {})
    frame_col = dk.get("border_subtle", "#3E3A34") if is_dark else c["ink"]
    shadow_col = dk.get("shadow_hard", "#090908") if is_dark else c["ink"]
    danger_hover_expr = '"#5C2522"' if is_dark else "uiRoot.dangerColor"
    unlock_hover_expr = '"#FFE885"' if is_dark else "uiRoot.selectionSoft"
    return f"""import QtQuick
import QtQuick.Window
import org.kde.plasma.private.sessions
import org.kde.plasma.private.keyboardindicator as KeyboardIndicator

Item {{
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

    readonly property string uiFont: "{ui_font}"
    readonly property string monoFont: "{mono_font}"
    readonly property string inkColor: "{c['ink']}"
    readonly property string frameColor: "{frame_col}"
    readonly property string shadowColor: "{shadow_col}"
    readonly property string mutedColor: "{c['ink_inactive']}"
    readonly property string canvasColor: "{c['canvas']}"
    readonly property string surfaceColor: "{c['surface']}"
    readonly property string marigoldColor: "{c['accent_primary']}"
    readonly property string tintYellow: "{c['tint_yellow']}"
    readonly property string selectionSoft: "{c['accent_selection_soft']}"
    readonly property string unlockHoverColor: {unlock_hover_expr}
    readonly property string dangerColor: "{c['accent_danger']}"
    readonly property string dangerHoverColor: {danger_hover_expr}
    readonly property string coralColor: "{c['pastel_coral']}"
    readonly property string tintCoral: "{c['tint_coral']}"
    readonly property string errorTextCol: "#1C1B19"
    readonly property string placeholderColor: "{c['ink_placeholder']}"

    readonly property var authObj: typeof authenticator !== "undefined" ? authenticator : null
    readonly property string activeUser: typeof kscreenlocker_userName !== "undefined" && kscreenlocker_userName ? kscreenlocker_userName : "User"
    readonly property string activeAvatar: typeof kscreenlocker_userImage !== "undefined" && kscreenlocker_userImage
        ? ("file://" + String(kscreenlocker_userImage).split("/").map(encodeURIComponent).join("/"))
        : ""

    function detect12Hour(now) {{
        try {{
            const s = Qt.formatTime(now, Locale.ShortFormat)
            return s.indexOf("AP") >= 0 || s.indexOf("ap") >= 0
        }} catch (e) {{
            return false
        }}
    }}

    function updateClock() {{
        const now = new Date()
        const hr = now.getHours()
        if (detect12Hour(now)) {{
            const h12 = hr % 12 === 0 ? 12 : hr % 12
            clockHour = String(h12).padStart(2, "0")
            clockAmPm = hr < 12 ? "AM" : "PM"
        }} else {{
            clockHour = String(hr).padStart(2, "0")
            clockAmPm = ""
        }}
        clockMinute = String(now.getMinutes()).padStart(2, "0")
        const days = ["SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY"]
        const months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
        clockWeekday = days[now.getDay()]
        clockMonthDay = months[now.getMonth()] + " " + String(now.getDate()).padStart(2, "0")
    }}

    function initialsFor(name) {{
        const parts = String(name || "U").trim().split(/\\s+/)
        if (parts.length >= 2) {{
            return (parts[0].charAt(0) + parts[1].charAt(0)).toUpperCase()
        }}
        return String(name || "U").slice(0, 2).toUpperCase()
    }}

    function submitPassword() {{
        if (!authObj) {{
            return
        }}
        const pw = passwordInput.text
        errorMessageText = ""
        authenticating = true
        if (authObj.inPasswordDelay) {{
            pendingPassword = pw
            return
        }}
        authObj.respond(pw)
    }}
    SessionManagement {{
        id: sessionManagement
    }}

    KeyboardIndicator.KeyState {{
        id: capsLockState
        key: Qt.Key_CapsLock
    }}

    Timer {{
        interval: 1000
        repeat: true
        running: true
        onTriggered: uiRoot.updateClock()
    }}

    Timer {{
        interval: 1000
        repeat: true
        running: uiRoot.authObj !== null && !uiRoot.authObj.unlocked && uiRoot.uiVisible
        onTriggered: {{
            if (uiRoot.authObj) {{
                uiRoot.authObj.startAuthenticating()
            }}
        }}
    }}

    Connections {{
        target: uiRoot.authObj
        ignoreUnknownSignals: true
        function onFailed(kind) {{
            uiRoot.authenticating = false
            if (kind !== 0) {{
                uiRoot.errorMessageText = (uiRoot.authObj && uiRoot.authObj.errorMessage)
                    ? uiRoot.authObj.errorMessage
                    : "Authentication failed. Try again."
                return
            }}
            uiRoot.errorMessageText = (uiRoot.authObj && uiRoot.authObj.errorMessage)
                ? uiRoot.authObj.errorMessage
                : "Incorrect password. Please try again."
            uiRoot.pamPromptText = ""
            PasswordSync.password = ""
            passwordInput.forceActiveFocus()
            if (uiRoot.authObj) {{
                uiRoot.authObj.startAuthenticating()
            }}
        }}
        function onSucceeded() {{
            uiRoot.authenticating = false
            if (uiRoot.authObj) {{
                uiRoot.authObj.stopAuthenticating()
            }}
            Qt.quit()
        }}
        function onBusyChanged() {{
            if (uiRoot.authObj && !uiRoot.authObj.busy && !uiRoot.authObj.unlocked) {{
                uiRoot.authenticating = false
            }}
        }}
        function onInPasswordDelayChanged() {{
            if (uiRoot.authObj && !uiRoot.authObj.inPasswordDelay && uiRoot.pendingPassword.length > 0) {{
                const pw = uiRoot.pendingPassword
                uiRoot.pendingPassword = ""
                uiRoot.authObj.respond(pw)
            }}
        }}
        function onErrorMessageChanged() {{
            if (uiRoot.authObj && uiRoot.authObj.errorMessage) {{
                uiRoot.errorMessageText = uiRoot.authObj.errorMessage
            }}
        }}
        function onInfoMessageChanged() {{
            if (uiRoot.authObj && uiRoot.authObj.infoMessage) {{
                uiRoot.infoMessageText = uiRoot.authObj.infoMessage
            }}
        }}
        function onPromptChanged() {{
            uiRoot.pamPromptText = (uiRoot.authObj && uiRoot.authObj.prompt) ? uiRoot.authObj.prompt : ""
            passwordInput.forceActiveFocus()
        }}
        function onPromptForSecretChanged() {{
            uiRoot.showPassword = false
            uiRoot.pamPromptText = (uiRoot.authObj && uiRoot.authObj.promptForSecret) ? uiRoot.authObj.promptForSecret : ""
            passwordInput.forceActiveFocus()
        }}
    }}

    Connections {{
        target: PasswordSync
        function onPasswordChanged() {{
            if (passwordInput.text !== PasswordSync.password) {{
                passwordInput.text = PasswordSync.password
            }}
        }}
    }}

    Connections {{
        target: uiRoot.lockRoot
        ignoreUnknownSignals: true
        function onViewVisibleChanged() {{
            if (uiRoot.lockRoot && uiRoot.lockRoot.viewVisible) {{
                uiRoot.uiVisible = true
                passwordInput.forceActiveFocus()
                if (uiRoot.authObj) {{
                    uiRoot.authObj.startAuthenticating()
                }}
            }}
        }}
        function onClearPassword() {{
            PasswordSync.password = ""
            passwordInput.forceActiveFocus()
        }}
    }}

    Connections {{
        target: sessionManagement
        function onAboutToSuspend() {{
            PasswordSync.password = ""
        }}
    }}

    Component.onCompleted: {{
        updateClock()
        passwordInput.forceActiveFocus()
        if (authObj) {{
            authObj.startAuthenticating()
        }}
    }}

    Rectangle {{
        anchors.fill: parent
        color: uiRoot.canvasColor
    }}

    Image {{
        anchors.fill: parent
        source: Qt.resolvedUrl("../images/wallpaper.png")
        fillMode: Image.PreserveAspectCrop
        smooth: true
        asynchronous: true
    }}

    MouseArea {{
        anchors.fill: parent
        onClicked: {{
            uiRoot.uiVisible = true
            passwordInput.forceActiveFocus()
            if (uiRoot.authObj) {{
                uiRoot.authObj.startAuthenticating()
            }}
        }}
    }}

    Keys.onEscapePressed: {{
        PasswordSync.password = ""
        uiRoot.errorMessageText = ""
        uiRoot.pamPromptText = ""
    }}

    Column {{
        id: centerStack
        width: 380
        anchors.centerIn: parent
        spacing: 0
        scale: uiRoot.stackScale
        transformOrigin: Item.Center

        Row {{
            id: bentoClockRow
            height: 64
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 8

            Item {{
                width: 71
                height: 61
                Rectangle {{
                    x: 3
                    y: 3
                    width: 68
                    height: 58
                    radius: 10
                    color: uiRoot.shadowColor
                }}
                Rectangle {{
                    width: 68
                    height: 58
                    radius: 10
                    color: uiRoot.marigoldColor
                    border.width: 2
                    border.color: uiRoot.frameColor
                    Text {{
                        anchors.centerIn: parent
                        text: uiRoot.clockHour
                        color: "#1C1B19"
                        font.family: uiRoot.monoFont
                        font.pixelSize: 30
                        font.bold: true
                        renderType: Text.NativeRendering
                    }}
                }}
            }}

            Text {{
                height: 58
                verticalAlignment: Text.AlignVCenter
                text: ":"
                color: uiRoot.inkColor
                font.family: uiRoot.monoFont
                font.pixelSize: 28
                font.bold: true
                renderType: Text.NativeRendering
            }}

            Item {{
                width: 71
                height: 61
                Rectangle {{
                    x: 3
                    y: 3
                    width: 68
                    height: 58
                    radius: 10
                    color: uiRoot.shadowColor
                }}
                Rectangle {{
                    width: 68
                    height: 58
                    radius: 10
                    color: uiRoot.marigoldColor
                    border.width: 2
                    border.color: uiRoot.frameColor
                    Text {{
                        anchors.centerIn: parent
                        text: uiRoot.clockMinute
                        color: "#1C1B19"
                        font.family: uiRoot.monoFont
                        font.pixelSize: 30
                        font.bold: true
                        renderType: Text.NativeRendering
                    }}
                }}
            }}

            Item {{
                visible: uiRoot.clockAmPm.length > 0
                width: 35
                height: 61
                Rectangle {{
                    x: 3
                    y: 3
                    width: 32
                    height: 58
                    radius: 10
                    color: uiRoot.shadowColor
                }}
                Rectangle {{
                    width: 32
                    height: 58
                    radius: 10
                    color: uiRoot.surfaceColor
                    border.width: 2
                    border.color: uiRoot.frameColor
                    Text {{
                        anchors.centerIn: parent
                        text: uiRoot.clockAmPm
                        color: uiRoot.inkColor
                        font.family: uiRoot.monoFont
                        font.pixelSize: 12
                        font.bold: true
                        renderType: Text.NativeRendering
                    }}
                }}
            }}

            Item {{
                readonly property int calW: Math.max(96, Math.ceil(Math.max(lockWeekdayTxt.implicitWidth, lockMonthDayTxt.implicitWidth) + 24))
                width: calW + 3
                height: 61
                Rectangle {{
                    x: 3
                    y: 3
                    width: parent.calW
                    height: 58
                    radius: 10
                    color: uiRoot.shadowColor
                }}
                Rectangle {{
                    width: parent.calW
                    height: 58
                    radius: 10
                    color: uiRoot.surfaceColor
                    clip: true

                    Rectangle {{
                        x: 0
                        y: 0
                        width: parent.width
                        height: 22
                        radius: 10
                        color: uiRoot.coralColor
                    }}

                    Rectangle {{
                        x: 0
                        y: 12
                        width: parent.width
                        height: 10
                        color: uiRoot.coralColor
                    }}

                    Rectangle {{
                        x: 0
                        y: 22
                        width: parent.width
                        height: 2
                        color: uiRoot.frameColor
                    }}

                    Text {{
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
                    }}

                    Text {{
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
                    }}

                    Rectangle {{
                        anchors.fill: parent
                        radius: 10
                        color: "transparent"
                        border.width: 2
                        border.color: uiRoot.frameColor
                        z: 2
                    }}
                }}
            }}
        }}

        Item {{
            width: 1
            height: 14
        }}

        Item {{
            id: loginCardWrap
            width: 364
            height: loginCard.height + 4
            anchors.horizontalCenter: parent.horizontalCenter

            Rectangle {{
                x: 4
                y: 4
                width: 360
                height: loginCard.height
                radius: 14
                color: uiRoot.shadowColor
            }}

            Rectangle {{
                id: loginCard
                width: 360
                height: cardCol.implicitHeight + 48
                radius: 14
                color: uiRoot.canvasColor
                border.width: 2
                border.color: uiRoot.frameColor

                Column {{
                    id: cardCol
                    x: 24
                    y: 24
                    width: 312
                    spacing: 12

                    Rectangle {{
                        width: 64
                        height: 64
                        anchors.horizontalCenter: parent.horizontalCenter
                        radius: 14
                        color: uiRoot.tintYellow
                        border.width: 2
                        border.color: uiRoot.frameColor
                        clip: true

                        Text {{
                            anchors.centerIn: parent
                            visible: avatarImg.status !== Image.Ready
                            text: uiRoot.initialsFor(uiRoot.activeUser)
                            color: "#1C1B19"
                            font.family: uiRoot.uiFont
                            font.pixelSize: 22
                            font.bold: true
                            renderType: Text.NativeRendering
                        }}

                        Image {{
                            id: avatarImg
                            anchors.fill: parent
                            anchors.margins: 2
                            source: uiRoot.activeAvatar
                            fillMode: Image.PreserveAspectCrop
                            smooth: true
                            asynchronous: true
                            visible: status === Image.Ready
                        }}
                    }}

                    Column {{
                        width: 312
                        spacing: 3

                        Text {{
                            width: 312
                            horizontalAlignment: Text.AlignHCenter
                            text: uiRoot.activeUser
                            color: uiRoot.inkColor
                            font.family: uiRoot.uiFont
                            font.pixelSize: 16
                            font.bold: true
                            elide: Text.ElideRight
                            renderType: Text.NativeRendering
                        }}

                    }}

                    Rectangle {{
                        visible: capsLockState.locked
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: capsRow.implicitWidth + 16
                        height: 24
                        radius: 6
                        color: uiRoot.marigoldColor
                        border.width: 1.5
                        border.color: "#1C1B19"

                        Row {{
                            id: capsRow
                            anchors.centerIn: parent
                            spacing: 5
                            Image {{
                                anchors.verticalCenter: parent.verticalCenter
                                source: Qt.resolvedUrl("../images/icons/warning.svg")
                                sourceSize.width: 13
                                sourceSize.height: 13
                            }}
                            Text {{
                                anchors.verticalCenter: parent.verticalCenter
                                text: "CAPS LOCK ON"
                                color: "#1C1B19"
                                font.family: uiRoot.monoFont
                                font.pixelSize: 10
                                font.bold: true
                                renderType: Text.NativeRendering
                            }}
                        }}
                    }}

                    Rectangle {{
                        id: passwordContainer
                        width: 312
                        height: 40
                        radius: 8
                        color: uiRoot.surfaceColor
                        border.width: 2
                        border.color: uiRoot.frameColor

                        Image {{
                            id: lockIcon
                            x: 12
                            anchors.verticalCenter: parent.verticalCenter
                            source: Qt.resolvedUrl("../images/icons/lock.svg")
                            sourceSize.width: 16
                            sourceSize.height: 16
                        }}

                        TextInput {{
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

                            onTextChanged: {{
                                if (PasswordSync.password !== text) {{
                                    PasswordSync.password = text
                                }}
                            }}

                            Keys.onReturnPressed: uiRoot.submitPassword()
                            Keys.onEnterPressed: uiRoot.submitPassword()

                            Text {{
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
                            }}
                        }}

                        Item {{
                            id: eyeBtn
                            width: 28
                            height: 28
                            anchors.right: parent.right
                            anchors.rightMargin: 6
                            anchors.verticalCenter: parent.verticalCenter

                            Rectangle {{
                                anchors.fill: parent
                                radius: 6
                                color: eyeMouse.containsMouse ? "{c['canvas_alt']}" : "transparent"
                            }}

                            Image {{
                                anchors.centerIn: parent
                                source: uiRoot.showPassword
                                    ? Qt.resolvedUrl("../images/icons/eye-off.svg")
                                    : Qt.resolvedUrl("../images/icons/eye.svg")
                                sourceSize.width: 16
                                sourceSize.height: 16
                            }}

                            MouseArea {{
                                id: eyeMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: {{
                                    uiRoot.showPassword = !uiRoot.showPassword
                                    passwordInput.forceActiveFocus()
                                }}
                            }}
                        }}
                    }}

                    Item {{
                        width: 314
                        height: 42
                        anchors.horizontalCenter: parent.horizontalCenter

                        Rectangle {{
                            x: 2
                            y: 2
                            width: 312
                            height: 40
                            radius: 8
                            color: uiRoot.shadowColor
                        }}

                        Rectangle {{
                            id: unlockBtn
                            x: unlockMouse.pressed ? 2 : (unlockMouse.containsMouse && !uiRoot.authBusy ? -1 : 0)
                            y: unlockMouse.pressed ? 2 : (unlockMouse.containsMouse && !uiRoot.authBusy ? -1 : 0)
                            width: 312
                            height: 40
                            radius: 8
                            color: unlockMouse.pressed ? uiRoot.marigoldColor : (unlockMouse.containsMouse && !uiRoot.authBusy ? uiRoot.unlockHoverColor : uiRoot.marigoldColor)
                            border.width: 2
                            border.color: uiRoot.frameColor
                            Behavior on x {{
                                NumberAnimation {{
                                    duration: unlockMouse.pressed ? 55 : 130
                                    easing.type: unlockMouse.pressed ? Easing.OutQuad : (unlockMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                                }}
                            }}
                            Behavior on y {{
                                NumberAnimation {{
                                    duration: unlockMouse.pressed ? 55 : 130
                                    easing.type: unlockMouse.pressed ? Easing.OutQuad : (unlockMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                                }}
                            }}
                            Behavior on color {{
                                ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                            }}

                            Text {{
                                anchors.centerIn: parent
                                text: uiRoot.authBusy ? "Checking..." : "Unlock"
                                color: "#1C1B19"
                                font.family: uiRoot.uiFont
                                font.pixelSize: 13
                                font.bold: true
                                renderType: Text.NativeRendering
                            }}

                            MouseArea {{
                                id: unlockMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                enabled: !uiRoot.authBusy
                                onClicked: uiRoot.submitPassword()
                            }}
                        }}
                    }}

                    Rectangle {{
                        visible: uiRoot.errorMessageText.length > 0
                        width: 312
                        height: errorLbl.implicitHeight + 12
                        radius: 8
                        color: uiRoot.tintCoral
                        border.width: 1.5
                        border.color: "#1C1B19"

                        Text {{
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
                        }}
                    }}

                    Rectangle {{
                        visible: uiRoot.infoMessageText.length > 0
                        width: 312
                        height: infoLbl.implicitHeight + 12
                        radius: 8
                        color: uiRoot.tintYellow
                        border.width: 1.5
                        border.color: "#1C1B19"

                        Text {{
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
                        }}
                    }}
                }}
            }}
        }}

        Item {{
            width: 1
            height: 16
        }}

        Row {{
            id: powerBar
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 10

            Repeater {{
                model: [
                    {{ "label": "Sleep", "icon": "sleep.svg", "action": "suspend", "enabled": sessionManagement.canSuspend }},
                    {{ "label": "Restart", "icon": "restart.svg", "action": "reboot", "enabled": sessionManagement.canReboot }},
                    {{ "label": "Power Off", "icon": "power.svg", "action": "shutdown", "enabled": sessionManagement.canShutdown }}
                ]

                delegate: Item {{
                    required property var modelData
                    visible: modelData.enabled === true
                    width: 108
                    height: 38

                    Rectangle {{
                        x: 2
                        y: 2
                        width: 106
                        height: 36
                        radius: 8
                        color: uiRoot.shadowColor
                    }}

                    Rectangle {{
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
                        Behavior on x {{
                            NumberAnimation {{
                                duration: pwrMouse.pressed ? 55 : 130
                                easing.type: pwrMouse.pressed ? Easing.OutQuad : (pwrMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                            }}
                        }}
                        Behavior on y {{
                            NumberAnimation {{
                                duration: pwrMouse.pressed ? 55 : 130
                                easing.type: pwrMouse.pressed ? Easing.OutQuad : (pwrMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                            }}
                        }}
                        Behavior on color {{
                            ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                        }}

                        Row {{
                            anchors.centerIn: parent
                            spacing: 6
                            Image {{
                                anchors.verticalCenter: parent.verticalCenter
                                source: Qt.resolvedUrl("../images/icons/" + modelData.icon)
                                sourceSize.width: 16
                                sourceSize.height: 16
                            }}
                            Text {{
                                anchors.verticalCenter: parent.verticalCenter
                                text: modelData.label
                                color: uiRoot.inkColor
                                font.family: uiRoot.uiFont
                                font.pixelSize: 12
                                font.bold: true
                                renderType: Text.NativeRendering
                            }}
                        }}

                        MouseArea {{
                            id: pwrMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {{
                                if (modelData.action === "suspend") {{
                                    sessionManagement.suspend()
                                }} else if (modelData.action === "reboot") {{
                                    sessionManagement.requestReboot(SessionManagement.ConfirmationMode.Skip)
                                }} else if (modelData.action === "shutdown") {{
                                    sessionManagement.requestShutdown(SessionManagement.ConfirmationMode.Skip)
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


def _build_osd_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    t = tokens["typography"]
    ui_font = t["ui_font"]
    mono_font = t["mono_font"]
    return f"""import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.workspace.osd

OsdWindow {{
    id: osdWin

    LayoutMirroring.enabled: Application.layoutDirection === Qt.RightToLeft
    LayoutMirroring.childrenInherit: true

    property alias timeout: osdRoot.timeout
    property alias osdValue: osdRoot.osdValue
    property alias osdMaxValue: osdRoot.osdMaxValue
    property alias osdAdditionalText: osdRoot.osdAdditionalText
    property alias icon: osdRoot.icon
    property alias showingProgress: osdRoot.showingProgress

    width: Math.max(Math.min(Screen.desktopAvailableWidth / 2, mainItem.implicitWidth), 260) + leftPadding + rightPadding
    height: mainItem.implicitHeight + topPadding + bottomPadding

    mainItem: Item {{
        id: osdRoot
        property int timeout: 1800
        property var osdValue: 0
        property int osdMaxValue: 100
        property string osdAdditionalText: ""
        property string icon: ""
        property bool showingProgress: false

        implicitWidth: Math.max(248, osdLayout.implicitWidth + 16)
        implicitHeight: osdLayout.implicitHeight + 12

        RowLayout {{
            id: osdLayout
            anchors.fill: parent
            anchors.margins: 6
            spacing: 12

            Kirigami.Icon {{
                id: osdKirigamiIcon
                Layout.preferredWidth: 22
                Layout.preferredHeight: 22
                Layout.alignment: Qt.AlignVCenter
                source: osdRoot.icon
                visible: valid
            }}

            Image {{
                Layout.preferredWidth: 22
                Layout.preferredHeight: 22
                Layout.alignment: Qt.AlignVCenter
                visible: !osdKirigamiIcon.valid
                source: {{
                    var ic = String(osdRoot.icon).toLowerCase()
                    if (ic.indexOf("mute") !== -1) return Qt.resolvedUrl("../images/icons/volume-muted.svg")
                    if (ic.indexOf("microphone") !== -1 || ic.indexOf("mic") !== -1) return Qt.resolvedUrl("../images/icons/microphone.svg")
                    if (ic.indexOf("brightness") !== -1 || ic.indexOf("sun") !== -1) return Qt.resolvedUrl("../images/icons/sun.svg")
                    if (ic.indexOf("volume") !== -1 || ic.indexOf("audio") !== -1) return Qt.resolvedUrl("../images/icons/volume.svg")
                    return Qt.resolvedUrl("../images/slab-logo-emblem.svg")
                }}
                sourceSize.width: 22
                sourceSize.height: 22
            }}

            ColumnLayout {{
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignVCenter
                spacing: 4

                Text {{
                    Layout.fillWidth: true
                    visible: text.length > 0
                    text: osdRoot.showingProgress ? osdRoot.osdAdditionalText : String(osdRoot.osdValue ?? "")
                    color: "{c['ink']}"
                    font.family: "{ui_font}"
                    font.pixelSize: 12
                    font.bold: true
                    elide: Text.ElideRight
                    renderType: Text.NativeRendering
                }}

                RowLayout {{
                    visible: osdRoot.showingProgress
                    Layout.fillWidth: true
                    spacing: 10

                    Rectangle {{
                        Layout.fillWidth: true
                        Layout.minimumWidth: 140
                        Layout.preferredHeight: 14
                        radius: 7
                        color: "{c['canvas_alt']}"
                        border.width: 2
                        border.color: "{c['ink']}"
                        clip: true

                        Rectangle {{
                            x: 2
                            y: 2
                            height: 10
                            radius: 5
                            property real ratio: osdRoot.osdMaxValue > 0
                                ? Math.min(1, Math.max(0, Number(osdRoot.osdValue) / osdRoot.osdMaxValue))
                                : 0
                            width: Math.max(0, Math.round((parent.width - 4) * ratio))
                            color: {{ var ic = String(osdRoot.icon).toLowerCase(); if (ic.indexOf("brightness") !== -1 || ic.indexOf("sun") !== -1) return "{c['accent_primary']}"; if (ic.indexOf("volume") !== -1 || ic.indexOf("audio") !== -1 || ic.indexOf("speaker") !== -1 || ic.indexOf("mute") !== -1 || ic.indexOf("mic") !== -1) return "{c['pastel_sky']}"; return Number(osdRoot.osdValue) > 100 ? "{c['accent_primary']}" : "{c['accent_secondary']}" }}
                        }}
                    }}

                    Text {{
                        Layout.preferredWidth: 44
                        horizontalAlignment: Text.AlignRight
                        text: Math.round(Number(osdRoot.osdValue || 0)) + "%"
                        color: "{c['ink']}"
                        font.family: "{mono_font}"
                        font.pixelSize: 12
                        font.bold: true
                        renderType: Text.NativeRendering
                    }}
                }}
            }}
        }}
    }}
}}
"""


def _build_sddm_metadata_desktop(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    palette_label = "Warm Obsidian" if tokens.get("meta", {}).get("slug") == "slab-dark" else "Warm Paper"
    return "\n".join(
        [
            "[SddmGreeterTheme]",
            f"Name={m['display_name']}",
            f"Theme-Id={m['slug']}",
            f"Description=Neo-Brutalist {palette_label} SDDM Theme",
            f"Author={m['author_name']}",
            f"Email={m['author_email']}",
            f"License={m['license_code']}",
            "Type=sddm-theme",
            f"Version={m['version']}",
            "MainScript=Main.qml",
            "ConfigFile=theme.conf",
            "QtVersion=6",
            "",
        ]
    )


def _build_sddm_theme_conf(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    ui_font = tokens["typography"]["ui_font"]
    return "\n".join(
        [
            "[General]",
            "background=background.png",
            "type=image",
            f"color={c['canvas']}",
            f"font={ui_font}",
            "AutoFocusPassword=false",
            "",
        ]
    )


def _build_sddm_main_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    t = tokens["typography"]
    ui_font = t["ui_font"]
    mono_font = t["mono_font"]
    is_dark = tokens.get("meta", {}).get("slug") == "slab-dark"
    dk = tokens.get("dark", {})
    frame_col = dk.get("border_subtle", "#3E3A34") if is_dark else c["ink"]
    shadow_col = dk.get("shadow_hard", "#090908") if is_dark else c["ink"]
    selection_soft_col = dk.get("hover_neutral", "#33302B") if is_dark else c["accent_selection_soft"]
    danger_hover_expr = '"#5C2522"' if is_dark else "sddmRoot.dangerColor"
    disabled_fill_col = dk.get("surface_muted", "#2F2C27") if is_dark else c["canvas_alt"]
    disabled_text_col = dk.get("ink_muted", "#B3AA9C") if is_dark else c["ink_inactive"]
    return f"""import QtQuick
import QtQuick.Window

Item {{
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

    readonly property string uiFont: "{ui_font}"
    readonly property string monoFont: "{mono_font}"
    readonly property string inkColor: "{c['ink']}"
    readonly property string frameColor: "{frame_col}"
    readonly property string shadowColor: "{shadow_col}"
    readonly property string mutedColor: "{c['ink_inactive']}"
    readonly property string canvasColor: "{c['canvas']}"
    readonly property string surfaceColor: "{c['surface']}"
    readonly property string marigoldColor: "{c['accent_primary']}"
    readonly property string tintYellow: "{c['tint_yellow']}"
    readonly property string selectionSoft: "{selection_soft_col}"
    readonly property string loginHoverColor: "#FFE885"
    readonly property string disabledFillColor: "{disabled_fill_col}"
    readonly property string disabledTextColor: "{disabled_text_col}"
    readonly property string dangerColor: "{c['accent_danger']}"
    readonly property string dangerHoverColor: {danger_hover_expr}
    readonly property string coralColor: "{c['pastel_coral']}"
    readonly property string tintCoral: "{c['tint_coral']}"
    readonly property string errorTextCol: "{c['negative_text']}"

    readonly property var sddmObj: typeof sddm !== "undefined" ? sddm : null
    readonly property var userModelObj: typeof userModel !== "undefined" ? userModel : null
    readonly property var sessionModelObj: typeof sessionModel !== "undefined" ? sessionModel : null
    readonly property var keyboardObj: typeof keyboard !== "undefined" ? keyboard : null
    readonly property bool autoFocusPassword: {{
        if (typeof config === "undefined" || !config || config.AutoFocusPassword === undefined || config.AutoFocusPassword === null || config.AutoFocusPassword === "") {{
            return true
        }}
        return String(config.AutoFocusPassword).trim().toLowerCase() !== "false"
    }}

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

    function updateClock() {{
        const now = new Date()
        clockHour = String(now.getHours()).padStart(2, "0")
        clockMinute = String(now.getMinutes()).padStart(2, "0")
        const days = ["SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY"]
        const months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
        clockWeekday = days[now.getDay()]
        clockMonthDay = months[now.getMonth()] + " " + String(now.getDate()).padStart(2, "0")
    }}

    function initialsFor(name) {{
        const parts = String(name || "U").trim().split(/\\s+/)
        if (parts.length >= 2) {{
            return (parts[0].charAt(0) + parts[1].charAt(0)).toUpperCase()
        }}
        return String(name || "U").slice(0, 2).toUpperCase()
    }}

    function cycleUser(delta) {{
        if (userView.count <= 1) {{
            return
        }}
        userIndex = (userIndex + delta + userView.count) % userView.count
        userView.currentIndex = userIndex
        passwordBox.forceActiveFocus()
    }}

    function cycleSession() {{
        if (sessionView.count <= 1) {{
            return
        }}
        sessionIndex = (sessionIndex + 1) % sessionView.count
        sessionView.currentIndex = sessionIndex
    }}

    function cycleKeyboardLayout() {{
        if (!keyboardObj || !keyboardObj.layouts || keyboardObj.layouts.length <= 1) {{
            return
        }}
        keyboardObj.currentLayout = (keyboardObj.currentLayout + 1) % keyboardObj.layouts.length
    }}

    function layoutShortName() {{
        if (!keyboardObj || !keyboardObj.layouts || keyboardObj.layouts.length === 0) {{
            return "US"
        }}
        const item = keyboardObj.layouts[keyboardObj.currentLayout]
        return item && item.shortName ? String(item.shortName).toUpperCase() : "US"
    }}

    function submitLogin() {{
        if (!sddmObj || loggingIn) {{
            return
        }}
        errorBanner = ""
        loggingIn = true
        loginTimeout.restart()
        sddmObj.login(currentUserName, passwordBox.text, sessionIndex)
    }}

    ListView {{
        id: userView
        visible: false
        width: 1
        height: 1
        model: sddmRoot.userModelObj
        currentIndex: sddmRoot.userIndex
        delegate: Item {{
            readonly property string userName: typeof name !== "undefined" ? String(name) : "user"
            readonly property string userRealName: typeof realName !== "undefined" && realName ? String(realName) : userName
            readonly property string userIcon: typeof icon !== "undefined" ? String(icon) : ""
        }}
    }}

    ListView {{
        id: sessionView
        visible: false
        width: 1
        height: 1
        model: sddmRoot.sessionModelObj
        currentIndex: sddmRoot.sessionIndex
        delegate: Item {{
            readonly property string sessionName: typeof name !== "undefined" ? String(name) : "Plasma (Wayland)"
        }}
    }}

    Timer {{
        interval: 1000
        repeat: true
        running: true
        onTriggered: sddmRoot.updateClock()
    }}

    Connections {{
        target: sddmRoot.sddmObj
        ignoreUnknownSignals: true
        function onLoginFailed() {{
            loginTimeout.stop()
            sddmRoot.loggingIn = false
            sddmRoot.errorBanner = "Login failed. Check your password."
            passwordBox.text = ""
            passwordBox.forceActiveFocus()
        }}
        function onLoginSucceeded() {{
            loginTimeout.stop()
            sddmRoot.loggingIn = false
            sddmRoot.errorBanner = ""
        }}
        function onInformationMessage(message) {{
            if (message) {{
                sddmRoot.errorBanner = String(message)
            }}
        }}
    }}

    Timer {{
        id: loginTimeout
        interval: 15000
        running: false
        repeat: false
        onTriggered: {{
            if (sddmRoot.loggingIn) {{
                sddmRoot.loggingIn = false
                sddmRoot.errorBanner = "Login timed out. Try again."
            }}
        }}
    }}

    Component.onCompleted: {{
        updateClock()
        if (userModelObj && typeof userModelObj.lastIndex === "number" && userModelObj.lastIndex >= 0) {{
            userIndex = userModelObj.lastIndex
            userView.currentIndex = userIndex
        }}
        if (sessionModelObj && typeof sessionModelObj.lastIndex === "number" && sessionModelObj.lastIndex >= 0) {{
            sessionIndex = sessionModelObj.lastIndex
            sessionView.currentIndex = sessionIndex
        }}
        if (autoFocusPassword) {{
            passwordBox.forceActiveFocus()
        }}
    }}

    Rectangle {{
        anchors.fill: parent
        color: sddmRoot.canvasColor
    }}

    Image {{
        anchors.fill: parent
        source: Qt.resolvedUrl("background.png")
        fillMode: Image.PreserveAspectCrop
        smooth: true
        asynchronous: true
    }}

    Column {{
        id: centerStack
        width: 380
        anchors.centerIn: parent
        spacing: 0
        scale: sddmRoot.stackScale
        transformOrigin: Item.Center

        Row {{
            id: clockRow
            height: 64
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 8

            Item {{
                width: 71
                height: 61
                Rectangle {{
                    x: 3
                    y: 3
                    width: 68
                    height: 58
                    radius: 10
                    color: sddmRoot.shadowColor
                }}
                Rectangle {{
                    width: 68
                    height: 58
                    radius: 10
                    color: sddmRoot.marigoldColor
                    border.width: 2
                    border.color: sddmRoot.frameColor
                    Text {{
                        anchors.centerIn: parent
                        text: sddmRoot.clockHour
                        color: "#1C1B19"
                        font.family: sddmRoot.monoFont
                        font.pixelSize: 30
                        font.bold: true
                        renderType: Text.NativeRendering
                    }}
                }}
            }}

            Text {{
                height: 58
                verticalAlignment: Text.AlignVCenter
                text: ":"
                color: sddmRoot.inkColor
                font.family: sddmRoot.monoFont
                font.pixelSize: 28
                font.bold: true
                renderType: Text.NativeRendering
            }}

            Item {{
                width: 71
                height: 61
                Rectangle {{
                    x: 3
                    y: 3
                    width: 68
                    height: 58
                    radius: 10
                    color: sddmRoot.shadowColor
                }}
                Rectangle {{
                    width: 68
                    height: 58
                    radius: 10
                    color: sddmRoot.marigoldColor
                    border.width: 2
                    border.color: sddmRoot.frameColor
                    Text {{
                        anchors.centerIn: parent
                        text: sddmRoot.clockMinute
                        color: "#1C1B19"
                        font.family: sddmRoot.monoFont
                        font.pixelSize: 30
                        font.bold: true
                        renderType: Text.NativeRendering
                    }}
                }}
            }}

            Item {{
                readonly property int calW: Math.max(96, Math.ceil(Math.max(sddmWeekdayTxt.implicitWidth, sddmMonthDayTxt.implicitWidth) + 24))
                width: calW + 3
                height: 61
                Rectangle {{
                    x: 3
                    y: 3
                    width: parent.calW
                    height: 58
                    radius: 10
                    color: sddmRoot.shadowColor
                }}
                Rectangle {{
                    width: parent.calW
                    height: 58
                    radius: 10
                    color: sddmRoot.surfaceColor
                    clip: true

                    Rectangle {{
                        x: 0
                        y: 0
                        width: parent.width
                        height: 22
                        radius: 10
                        color: sddmRoot.coralColor
                    }}

                    Rectangle {{
                        x: 0
                        y: 12
                        width: parent.width
                        height: 10
                        color: sddmRoot.coralColor
                    }}

                    Rectangle {{
                        x: 0
                        y: 22
                        width: parent.width
                        height: 2
                        color: sddmRoot.frameColor
                    }}

                    Text {{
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
                    }}

                    Text {{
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
                    }}

                    Rectangle {{
                        anchors.fill: parent
                        radius: 10
                        color: "transparent"
                        border.width: 2
                        border.color: sddmRoot.frameColor
                        z: 2
                    }}
                }}
            }}
        }}

        Item {{
            width: 1
            height: 14
        }}

        Item {{
            width: 364
            height: loginCard.height + 4
            anchors.horizontalCenter: parent.horizontalCenter

            Rectangle {{
                x: 4
                y: 4
                width: 360
                height: loginCard.height
                radius: 14
                color: sddmRoot.shadowColor
            }}

            Rectangle {{
                id: loginCard
                width: 360
                height: cardCol.implicitHeight + 56
                radius: 14
                color: sddmRoot.canvasColor
                border.width: 2
                border.color: sddmRoot.frameColor

                Column {{
                    id: cardCol
                    x: 28
                    y: 28
                    width: 304
                    spacing: 14

                    Rectangle {{
                        width: 68
                        height: 68
                        anchors.horizontalCenter: parent.horizontalCenter
                        radius: 14
                        color: sddmRoot.tintYellow
                        border.width: 2
                        border.color: sddmRoot.frameColor
                        clip: true

                        Text {{
                            anchors.centerIn: parent
                            visible: avatarImage.status !== Image.Ready
                            text: sddmRoot.initialsFor(sddmRoot.currentUserRealName)
                            color: "#1C1B19"
                            font.family: sddmRoot.uiFont
                            font.pixelSize: 22
                            font.bold: true
                            renderType: Text.NativeRendering
                        }}

                        Image {{
                            id: avatarImage
                            anchors.fill: parent
                            anchors.margins: 2
                            source: sddmRoot.currentUserIcon
                            fillMode: Image.PreserveAspectCrop
                            smooth: true
                            asynchronous: true
                            visible: status === Image.Ready
                        }}
                    }}

                    Column {{
                        width: 304
                        spacing: 3

                        Text {{
                            width: 304
                            horizontalAlignment: Text.AlignHCenter
                            text: sddmRoot.currentUserRealName
                            color: sddmRoot.inkColor
                            font.family: sddmRoot.uiFont
                            font.pixelSize: 16
                            font.bold: true
                            elide: Text.ElideRight
                            renderType: Text.NativeRendering
                        }}

                    }}

                    Row {{
                        visible: userView.count > 1
                        anchors.horizontalCenter: parent.horizontalCenter
                        spacing: 8

                        Rectangle {{
                            width: 28
                            height: 24
                            radius: 6
                            color: prevUserMouse.containsMouse ? sddmRoot.selectionSoft : sddmRoot.surfaceColor
                            border.width: 1.5
                            border.color: sddmRoot.frameColor
                            x: prevUserMouse.pressed ? 1 : (prevUserMouse.containsMouse ? -1 : 0)
                            y: prevUserMouse.pressed ? 1 : (prevUserMouse.containsMouse ? -1 : 0)
                            Behavior on color {{
                                ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                            }}
                            Behavior on x {{
                                NumberAnimation {{
                                    duration: prevUserMouse.pressed ? 55 : 130
                                    easing.type: prevUserMouse.pressed ? Easing.OutQuad : Easing.OutCubic
                                }}
                            }}
                            Behavior on y {{
                                NumberAnimation {{
                                    duration: prevUserMouse.pressed ? 55 : 130
                                    easing.type: prevUserMouse.pressed ? Easing.OutQuad : Easing.OutCubic
                                }}
                            }}
                            Text {{
                                anchors.centerIn: parent
                                text: "<"
                                color: sddmRoot.inkColor
                                font.family: sddmRoot.monoFont
                                font.pixelSize: 12
                                font.bold: true
                                renderType: Text.NativeRendering
                            }}
                            MouseArea {{
                                id: prevUserMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: sddmRoot.cycleUser(-1)
                            }}
                        }}

                        Rectangle {{
                            width: 28
                            height: 24
                            radius: 6
                            color: nextUserMouse.containsMouse ? sddmRoot.selectionSoft : sddmRoot.surfaceColor
                            border.width: 1.5
                            border.color: sddmRoot.frameColor
                            x: nextUserMouse.pressed ? 1 : (nextUserMouse.containsMouse ? -1 : 0)
                            y: nextUserMouse.pressed ? 1 : (nextUserMouse.containsMouse ? -1 : 0)
                            Behavior on color {{
                                ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                            }}
                            Behavior on x {{
                                NumberAnimation {{
                                    duration: nextUserMouse.pressed ? 55 : 130
                                    easing.type: nextUserMouse.pressed ? Easing.OutQuad : Easing.OutCubic
                                }}
                            }}
                            Behavior on y {{
                                NumberAnimation {{
                                    duration: nextUserMouse.pressed ? 55 : 130
                                    easing.type: nextUserMouse.pressed ? Easing.OutQuad : Easing.OutCubic
                                }}
                            }}
                            Text {{
                                anchors.centerIn: parent
                                text: ">"
                                color: sddmRoot.inkColor
                                font.family: sddmRoot.monoFont
                                font.pixelSize: 12
                                font.bold: true
                                renderType: Text.NativeRendering
                            }}
                            MouseArea {{
                                id: nextUserMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: sddmRoot.cycleUser(1)
                            }}
                        }}
                    }}

                    Rectangle {{
                        visible: sddmRoot.capsOn
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: capsBadgeRow.implicitWidth + 16
                        height: 24
                        radius: 6
                        color: sddmRoot.marigoldColor
                        border.width: 1.5
                        border.color: sddmRoot.frameColor
                        Row {{
                            id: capsBadgeRow
                            anchors.centerIn: parent
                            spacing: 5
                            Image {{
                                anchors.verticalCenter: parent.verticalCenter
                                source: Qt.resolvedUrl("icons/warning.svg")
                                sourceSize.width: 13
                                sourceSize.height: 13
                            }}
                            Text {{
                                anchors.verticalCenter: parent.verticalCenter
                                text: "CAPS LOCK ON"
                                color: "#1C1B19"
                                font.family: sddmRoot.monoFont
                                font.pixelSize: 10
                                font.bold: true
                                renderType: Text.NativeRendering
                            }}
                        }}
                    }}

                    Rectangle {{
                        width: 304
                        height: 42
                        radius: 8
                        color: sddmRoot.surfaceColor
                        border.width: 2
                        border.color: sddmRoot.frameColor

                        Image {{
                            id: lockIcon
                            x: 12
                            anchors.verticalCenter: parent.verticalCenter
                            source: Qt.resolvedUrl("icons/lock.svg")
                            sourceSize.width: 16
                            sourceSize.height: 16
                        }}

                        TextInput {{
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

                            Text {{
                                anchors.fill: parent
                                verticalAlignment: Text.AlignVCenter
                                text: "Enter password..."
                                color: "{c['ink_placeholder']}"
                                font.family: sddmRoot.uiFont
                                font.pixelSize: 13
                                visible: passwordBox.text.length === 0
                                renderType: Text.NativeRendering
                            }}
                        }}

                        Item {{
                            id: revealBtn
                            width: 28
                            height: 28
                            anchors.right: parent.right
                            anchors.rightMargin: 6
                            anchors.verticalCenter: parent.verticalCenter

                            Rectangle {{
                                anchors.fill: parent
                                radius: 6
                                color: revealMouse.containsMouse ? "{c['canvas_alt']}" : "transparent"
                            }}

                            Image {{
                                anchors.centerIn: parent
                                source: sddmRoot.showPassword
                                    ? Qt.resolvedUrl("icons/eye-off.svg")
                                    : Qt.resolvedUrl("icons/eye.svg")
                                sourceSize.width: 16
                                sourceSize.height: 16
                            }}

                            MouseArea {{
                                id: revealMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: {{
                                    sddmRoot.showPassword = !sddmRoot.showPassword
                                    passwordBox.forceActiveFocus()
                                }}
                            }}
                        }}
                    }}

                    Item {{
                        width: 306
                        height: 44
                        anchors.horizontalCenter: parent.horizontalCenter

                        Rectangle {{
                            x: 2
                            y: 2
                            width: 304
                            height: 42
                            radius: 8
                            color: sddmRoot.shadowColor
                        }}

                        Rectangle {{
                            x: loginBtnMouse.pressed ? 2 : (loginBtnMouse.containsMouse && !sddmRoot.loggingIn ? -1 : 0)
                            y: loginBtnMouse.pressed ? 2 : (loginBtnMouse.containsMouse && !sddmRoot.loggingIn ? -1 : 0)
                            width: 304
                            height: 42
                            radius: 8
                            color: sddmRoot.loggingIn ? sddmRoot.disabledFillColor : (loginBtnMouse.pressed ? sddmRoot.marigoldColor : (loginBtnMouse.containsMouse ? sddmRoot.loginHoverColor : sddmRoot.marigoldColor))
                            border.width: 2
                            border.color: sddmRoot.frameColor
                            Behavior on x {{
                                NumberAnimation {{
                                    duration: loginBtnMouse.pressed ? 55 : 130
                                    easing.type: loginBtnMouse.pressed ? Easing.OutQuad : (loginBtnMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                                }}
                            }}
                            Behavior on y {{
                                NumberAnimation {{
                                    duration: loginBtnMouse.pressed ? 55 : 130
                                    easing.type: loginBtnMouse.pressed ? Easing.OutQuad : (loginBtnMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                                }}
                            }}
                            Behavior on color {{
                                ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                            }}

                            Text {{
                                anchors.centerIn: parent
                                text: sddmRoot.loggingIn ? "Signing In..." : "Log In"
                                color: sddmRoot.loggingIn ? sddmRoot.disabledTextColor : "#1C1B19"
                                font.family: sddmRoot.uiFont
                                font.pixelSize: 13
                                font.bold: true
                                renderType: Text.NativeRendering
                            }}

                            MouseArea {{
                                id: loginBtnMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                enabled: !sddmRoot.loggingIn
                                onClicked: sddmRoot.submitLogin()
                            }}
                        }}
                    }}

                    Rectangle {{
                        visible: sddmRoot.errorBanner.length > 0
                        width: 304
                        height: errBannerText.implicitHeight + 12
                        radius: 8
                        color: sddmRoot.tintCoral
                        border.width: 1.5
                        border.color: sddmRoot.frameColor

                        Text {{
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
                        }}
                    }}
                }}
            }}
        }}

        Item {{
            width: 1
            height: 16
        }}

        Row {{
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 10

            Repeater {{
                model: [
                    {{ "label": "Sleep", "icon": "sleep.svg", "action": "suspend", "enabled": Boolean(sddmRoot.sddmObj && sddmRoot.sddmObj.canSuspend) }},
                    {{ "label": "Restart", "icon": "restart.svg", "action": "reboot", "enabled": Boolean(sddmRoot.sddmObj && sddmRoot.sddmObj.canReboot) }},
                    {{ "label": "Shut Down", "icon": "power.svg", "action": "powerOff", "enabled": Boolean(sddmRoot.sddmObj && sddmRoot.sddmObj.canPowerOff) }}
                ]

                delegate: Item {{
                    required property var modelData
                    visible: modelData.enabled === true
                    width: 108
                    height: 38

                    Rectangle {{
                        x: 2
                        y: 2
                        width: 106
                        height: 36
                        radius: 8
                        color: sddmRoot.shadowColor
                    }}

                    Rectangle {{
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
                        Behavior on x {{
                            NumberAnimation {{
                                duration: pMouse.pressed ? 55 : 130
                                easing.type: pMouse.pressed ? Easing.OutQuad : (pMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                            }}
                        }}
                        Behavior on y {{
                            NumberAnimation {{
                                duration: pMouse.pressed ? 55 : 130
                                easing.type: pMouse.pressed ? Easing.OutQuad : (pMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                            }}
                        }}
                        Behavior on color {{
                            ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                        }}

                        Row {{
                            anchors.centerIn: parent
                            spacing: 6
                            Image {{
                                anchors.verticalCenter: parent.verticalCenter
                                source: Qt.resolvedUrl("icons/" + modelData.icon)
                                sourceSize.width: 16
                                sourceSize.height: 16
                            }}
                            Text {{
                                anchors.verticalCenter: parent.verticalCenter
                                text: modelData.label
                                color: sddmRoot.inkColor
                                font.family: sddmRoot.uiFont
                                font.pixelSize: 12
                                font.bold: true
                                renderType: Text.NativeRendering
                            }}
                        }}

                        MouseArea {{
                            id: pMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {{
                                if (!sddmRoot.sddmObj) {{
                                    return
                                }}
                                if (modelData.action === "suspend") {{
                                    sddmRoot.sddmObj.suspend()
                                }} else if (modelData.action === "reboot") {{
                                    sddmRoot.sddmObj.reboot()
                                }} else if (modelData.action === "powerOff") {{
                                    sddmRoot.sddmObj.powerOff()
                                }}
                            }}
                        }}
                    }}
                }}
            }}
        }}
    }}

    Row {{
        id: utilityStrip
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 24
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 10
        scale: sddmRoot.stackScale
        transformOrigin: Item.Bottom

        Item {{
            readonly property int chipW: Math.min(220, Math.max(96, Math.ceil(sessionChipRow.implicitWidth + 24)))
            width: chipW + 2
            height: 32
            visible: sessionView.count > 0

            Rectangle {{
                x: 2
                y: 2
                width: parent.chipW
                height: 30
                radius: 8
                color: sddmRoot.shadowColor
            }}

            Rectangle {{
                x: sessionMouse.pressed ? 2 : (sessionMouse.containsMouse ? -1 : 0)
                y: sessionMouse.pressed ? 2 : (sessionMouse.containsMouse ? -1 : 0)
                width: parent.chipW
                height: 30
                radius: 8
                color: sessionMouse.containsMouse ? sddmRoot.selectionSoft : sddmRoot.surfaceColor
                border.width: 1.5
                border.color: sddmRoot.frameColor
                Behavior on x {{
                    NumberAnimation {{
                        duration: sessionMouse.pressed ? 55 : 130
                        easing.type: sessionMouse.pressed ? Easing.OutQuad : (sessionMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                    }}
                }}
                Behavior on y {{
                    NumberAnimation {{
                        duration: sessionMouse.pressed ? 55 : 130
                        easing.type: sessionMouse.pressed ? Easing.OutQuad : (sessionMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                    }}
                }}
                Behavior on color {{
                    ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                }}

                Row {{
                    id: sessionChipRow
                    anchors.centerIn: parent
                    spacing: 6

                    Text {{
                        width: Math.min(180, implicitWidth)
                        anchors.verticalCenter: parent.verticalCenter
                        elide: Text.ElideRight
                        text: sddmRoot.currentSessionName
                        color: sddmRoot.inkColor
                        font.family: sddmRoot.uiFont
                        font.pixelSize: 11
                        font.bold: true
                        renderType: Text.NativeRendering
                    }}

                    Text {{
                        anchors.verticalCenter: parent.verticalCenter
                        text: "▾"
                        color: sddmRoot.mutedColor
                        font.family: sddmRoot.monoFont
                        font.pixelSize: 10
                        font.bold: true
                        renderType: Text.NativeRendering
                    }}
                }}

                MouseArea {{
                    id: sessionMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: sddmRoot.cycleSession()
                }}
            }}
        }}

        Item {{
            readonly property int chipW: Math.max(58, Math.ceil(kbdChipRow.implicitWidth + 20))
            width: chipW + 2
            height: 32

            Rectangle {{
                x: 2
                y: 2
                width: parent.chipW
                height: 30
                radius: 8
                color: sddmRoot.shadowColor
            }}

            Rectangle {{
                x: kbdMouse.pressed ? 2 : (kbdMouse.containsMouse ? -1 : 0)
                y: kbdMouse.pressed ? 2 : (kbdMouse.containsMouse ? -1 : 0)
                width: parent.chipW
                height: 30
                radius: 8
                color: kbdMouse.containsMouse ? sddmRoot.selectionSoft : sddmRoot.surfaceColor
                border.width: 1.5
                border.color: sddmRoot.frameColor
                Behavior on x {{
                    NumberAnimation {{
                        duration: kbdMouse.pressed ? 55 : 130
                        easing.type: kbdMouse.pressed ? Easing.OutQuad : (kbdMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                    }}
                }}
                Behavior on y {{
                    NumberAnimation {{
                        duration: kbdMouse.pressed ? 55 : 130
                        easing.type: kbdMouse.pressed ? Easing.OutQuad : (kbdMouse.containsMouse ? Easing.OutCubic : Easing.OutBack)
                    }}
                }}
                Behavior on color {{
                    ColorAnimation {{ duration: 110; easing.type: Easing.OutCubic }}
                }}

                Row {{
                    id: kbdChipRow
                    anchors.centerIn: parent
                    spacing: 5

                    Text {{
                        anchors.verticalCenter: parent.verticalCenter
                        text: sddmRoot.layoutShortName()
                        color: sddmRoot.inkColor
                        font.family: sddmRoot.monoFont
                        font.pixelSize: 11
                        font.bold: true
                        renderType: Text.NativeRendering
                    }}

                    Text {{
                        anchors.verticalCenter: parent.verticalCenter
                        text: "▾"
                        color: sddmRoot.mutedColor
                        font.family: sddmRoot.monoFont
                        font.pixelSize: 10
                        font.bold: true
                        renderType: Text.NativeRendering
                    }}
                }}

                MouseArea {{
                    id: kbdMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: sddmRoot.cycleKeyboardLayout()
                }}
            }}
        }}
    }}
}}
"""


def _load_font(root: Path, filename: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    fpath = root / "assets" / "fonts" / filename
    if fpath.is_file():
        return ImageFont.truetype(str(fpath), size)
    return ImageFont.load_default()


def _draw_brutal_card(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    *,
    fill: str,
    border: str,
    radius: int,
    border_w: int = 2,
    shadow_dx: int = 4,
    shadow_dy: int = 4,
) -> None:
    x1, y1, x2, y2 = box
    draw.rounded_rectangle((x1 + shadow_dx, y1 + shadow_dy, x2 + shadow_dx, y2 + shadow_dy), radius=radius, fill=border)
    draw.rounded_rectangle((x1, y1, x2, y2), radius=radius, fill=fill, outline=border, width=border_w)


def _render_preview_composite(tokens: dict[str, Any], root: Path, wallpaper_path: Path, out_w: int, out_h: int) -> Image.Image:
    c = tokens["colors"]
    ink = c["ink"]
    is_dark = tokens["meta"]["slug"].endswith("dark")
    on_accent = c.get("ink_on_accent", "#1C1B19") if is_dark else ink
    title_fg = on_accent
    title_btn_border = on_accent if is_dark else ink
    home_fill = "#36301C" if is_dark else c["accent_secondary"]
    home_border = c["accent_primary"] if is_dark else ink
    home_fg = "#F4EFE6" if is_dark else ink
    swatch_left_fill = "#36301C" if is_dark else c["tint_yellow"]
    swatch_left_border = c["accent_primary"] if is_dark else ink
    swatch_left_fg = "#F4EFE6" if is_dark else ink
    swatch_right_fg = on_accent
    palette_label = "Warm Obsidian" if is_dark else "Warm Paper"
    prompt_fg = c["accent_primary"] if is_dark else ink
    base = Image.open(wallpaper_path).convert("RGB").resize((out_w, out_h), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(base)

    sx = out_w / 1366.0
    sy = out_h / 768.0
    def rx(v: float) -> int:
        return int(round(v * sx))
    def ry(v: float) -> int:
        return int(round(v * sy))

    font_ui = _load_font(root, "PlusJakartaSans-Bold.ttf", max(11, ry(14)))
    font_sm = _load_font(root, "PlusJakartaSans-SemiBold.ttf", max(10, ry(12)))
    font_mono = _load_font(root, "JetBrainsMono-Bold.ttf", max(10, ry(12)))

    bar_h = ry(34)
    _draw_brutal_card(draw, (rx(14), ry(10), rx(168), ry(10) + bar_h), fill=c["surface_topbar"], border=ink, radius=ry(10), shadow_dx=2, shadow_dy=2)
    draw.text((rx(26), ry(19)), tokens["meta"]["display_name"], fill=ink, font=font_sm)

    _draw_brutal_card(draw, (rx(550), ry(10), rx(816), ry(10) + bar_h), fill=c["surface_topbar"], border=ink, radius=ry(10), shadow_dx=2, shadow_dy=2)
    draw.rounded_rectangle((rx(560), ry(16), rx(582), ry(38)), radius=ry(6), fill=c["accent_secondary"], outline=ink, width=2)
    draw.text((rx(592), ry(19)), "Mon Dec 14  14:40", fill=ink, font=font_mono)

    _draw_brutal_card(draw, (rx(1180), ry(10), rx(1352), ry(10) + bar_h), fill=c["surface_topbar"], border=ink, radius=ry(10), shadow_dx=2, shadow_dy=2)
    draw.text((rx(1196), ry(19)), "WiFi  88%  Hub", fill=ink, font=font_sm)

    win1 = (rx(110), ry(106), rx(760), ry(560))
    _draw_brutal_card(draw, win1, fill=c["canvas"], border=ink, radius=ry(12), shadow_dx=4, shadow_dy=4)
    draw.rounded_rectangle((rx(110), ry(106), rx(760), ry(144)), radius=ry(12), fill=c["accent_secondary"], outline=ink, width=2)
    draw.rectangle((rx(110), ry(132), rx(760), ry(144)), fill=c["accent_secondary"], outline=ink, width=0)
    draw.line((rx(110), ry(144), rx(760), ry(144)), fill=ink, width=2)
    draw.text((rx(128), ry(117)), "Dolphin - Slab Workspace", fill=title_fg, font=font_ui)
    for idx, bcol in enumerate((c["surface"], c["tint_yellow"], c["accent_primary"])):
        bx = rx(724 - idx * 28)
        draw.rounded_rectangle((bx, ry(114), bx + rx(20), ry(134)), radius=ry(5), fill=bcol, outline=title_btn_border, width=2)

    _draw_brutal_card(draw, (rx(134), ry(168), rx(290), ry(534)), fill=c["surface_alt"], border=ink, radius=ry(10), shadow_dx=2, shadow_dy=2)
    draw.rounded_rectangle((rx(146), ry(184), rx(278), ry(218)), radius=ry(8), fill=home_fill, outline=home_border, width=2)
    draw.text((rx(158), ry(194)), "Home", fill=home_fg, font=font_sm)
    for row_i, label in enumerate(("Documents", "Downloads", "Pictures", "Projects")):
        draw.text((rx(158), ry(236 + row_i * 34)), label, fill=c["ink_inactive"], font=font_sm)

    _draw_brutal_card(draw, (rx(312), ry(168), rx(736), ry(328)), fill=c["surface"], border=ink, radius=ry(10), shadow_dx=2, shadow_dy=2)
    draw.text((rx(332), ry(186)), "tokens.json  //  v" + tokens["meta"]["version"], fill=ink, font=font_mono)
    draw.rounded_rectangle((rx(332), ry(220), rx(510), ry(298)), radius=ry(8), fill=swatch_left_fill, outline=swatch_left_border, width=2)
    draw.text((rx(348), ry(236)), f"Canvas {c['canvas']}", fill=swatch_left_fg, font=font_mono)
    draw.text((rx(348), ry(262)), f"Ink    {c['ink']}", fill=swatch_left_fg, font=font_mono)
    draw.rounded_rectangle((rx(528), ry(220), rx(714), ry(298)), radius=ry(8), fill=c["tint_coral"], outline=ink, width=2)
    draw.text((rx(544), ry(236)), f"Coral  {c['pastel_coral']}", fill=swatch_right_fg, font=font_mono)
    draw.text((rx(544), ry(262)), f"Gold   {c['accent_primary']}", fill=swatch_right_fg, font=font_mono)

    win2 = (rx(610), ry(208), rx(1256), ry(636))
    _draw_brutal_card(draw, win2, fill=c["canvas"], border=ink, radius=ry(12), shadow_dx=4, shadow_dy=4)
    draw.rounded_rectangle((rx(610), ry(208), rx(1256), ry(246)), radius=ry(12), fill=c["surface_inactive"], outline=ink, width=2)
    draw.rectangle((rx(610), ry(234), rx(1256), ry(246)), fill=c["surface_inactive"], outline=ink, width=0)
    draw.line((rx(610), ry(246), rx(1256), ry(246)), fill=ink, width=2)
    draw.text((rx(628), ry(219)), f"Konsole - {tokens['meta']['display_name']}.profile", fill=ink, font=font_ui)

    term_lines = [
        ("user@slab-studio", prompt_fg),
        (f"fastfetch --config {tokens['meta']['slug']}.jsonc", ink),
        ("OS      KDE Plasma 6 (Wayland)", ink),
        ("Theme   " + tokens["meta"]["display_name"] + " v" + tokens["meta"]["version"] + " [Neo-Brutalist]", c["accent_link_text"]),
        (f"Colors  {palette_label} {c['surface_canvas']} // Hero Yellow {c['accent_primary']}", ink),
    ]
    for idx, (txt, col) in enumerate(term_lines):
        draw.text((rx(636), ry(274 + idx * 34)), txt, fill=col, font=font_mono)

    swatch_cols = (c["ink"], c["accent_primary"], c["positive_fill"], c["accent_secondary"], c["accent_periwinkle"], c["accent_tertiary_fill"])
    for idx, scol in enumerate(swatch_cols):
        sx0 = rx(636 + idx * 42)
        draw.rounded_rectangle((sx0, ry(462), sx0 + rx(32), ry(494)), radius=ry(6), fill=scol, outline=ink, width=2)

    dock_box = (rx(446), ry(694), rx(920), ry(752))
    _draw_brutal_card(draw, dock_box, fill=c["canvas"], border=ink, radius=ry(14), shadow_dx=4, shadow_dy=4)
    dock_cols = (c["accent_secondary"], c["tint_coral"], c["tint_mint"], c["tint_periwinkle"], c["surface"], c["tint_yellow"])
    for idx, dcol in enumerate(dock_cols):
        dx0 = rx(472 + idx * 72)
        draw.rounded_rectangle((dx0, ry(704), dx0 + rx(46), ry(742)), radius=ry(10), fill=dcol, outline=ink, width=2)

    return base


def build_all_lookandfeel(tokens: dict[str, Any], root: Path) -> list[Path]:
    slug = tokens["meta"]["slug"]
    scheme = tokens["meta"]["scheme_basename"]
    ink = tokens["colors"]["ink"]

    wallpaper_src = root / "dist" / "wallpapers" / scheme / "contents" / "images" / "1920x1080.png"
    if not wallpaper_src.is_file():
        raise FileNotFoundError(f"Expected built wallpaper at {wallpaper_src}")

    lnf_dir = root / "dist" / "plasma" / "look-and-feel" / f"org.kde.{slug}"
    written: list[Path] = []

    meta_path = lnf_dir / "metadata.json"
    _write_lf(meta_path, _build_metadata_json(tokens))
    written.append(meta_path)

    defaults_path = lnf_dir / "contents" / "defaults"
    _write_lf(defaults_path, _build_defaults_ini(tokens))
    written.append(defaults_path)

    lnf_wallpaper = lnf_dir / "contents" / "images" / "wallpaper.png"
    lnf_wallpaper.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(wallpaper_src, lnf_wallpaper)
    written.append(lnf_wallpaper)

    written.extend(_emit_icons(lnf_dir / "contents" / "images" / "icons", ink))

    splash_path = lnf_dir / "contents" / "splash" / "Splash.qml"
    _write_lf(splash_path, _build_splash_qml(tokens))
    written.append(splash_path)

    splash_logo = slab_brand.write_copy(tokens, lnf_dir / "contents" / "images" / "slab-bento.svg")
    written.append(splash_logo)
    splash_emblem = slab_brand.write_logo_emblem(tokens, lnf_dir / "contents" / "images" / "slab-logo-emblem.svg", tokens["meta"]["slug"].endswith("dark"))
    written.append(splash_emblem)

    lock_dir = lnf_dir / "contents" / "lockscreen"
    for fname, content in (
        ("qmldir", _build_lockscreen_qmldir()),
        ("PasswordSync.qml", _build_password_sync_qml()),
        ("LockScreen.qml", _build_lockscreen_qml()),
        ("LockScreenUi.qml", _build_lockscreen_ui_qml(tokens)),
    ):
        fpath = lock_dir / fname
        _write_lf(fpath, content)
        written.append(fpath)

    osd_path = lnf_dir / "contents" / "osd" / "Osd.qml"
    _write_lf(osd_path, _build_osd_qml(tokens))
    written.append(osd_path)

    previews_dir = lnf_dir / "contents" / "previews"
    previews_dir.mkdir(parents=True, exist_ok=True)
    preview_png = previews_dir / "preview.png"
    fullscreen_jpg = previews_dir / "fullscreenpreview.jpg"
    _render_preview_composite(tokens, root, wallpaper_src, 800, 600).save(preview_png, format="PNG", optimize=True)
    _render_preview_composite(tokens, root, wallpaper_src, 1366, 768).save(fullscreen_jpg, format="JPEG", quality=92)
    written.extend([preview_png, fullscreen_jpg])

    sddm_dir = root / "dist" / "sddm" / slug
    sddm_meta = sddm_dir / "metadata.desktop"
    _write_lf(sddm_meta, _build_sddm_metadata_desktop(tokens))
    written.append(sddm_meta)

    sddm_conf = sddm_dir / "theme.conf"
    _write_lf(sddm_conf, _build_sddm_theme_conf(tokens))
    written.append(sddm_conf)

    sddm_bg = sddm_dir / "background.png"
    sddm_bg.parent.mkdir(parents=True, exist_ok=True)
    studio_4k = root / "dist" / "wallpapers" / scheme / f"{slug}-studio-4k.png"
    sddm_bg_src = studio_4k if studio_4k.is_file() else wallpaper_src
    shutil.copyfile(sddm_bg_src, sddm_bg)
    written.append(sddm_bg)

    written.extend(_emit_icons(sddm_dir / "icons", ink))

    sddm_main = sddm_dir / "Main.qml"
    _write_lf(sddm_main, _build_sddm_main_qml(tokens))
    written.append(sddm_main)

    return written


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    tokens_data = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    out = build_all_lookandfeel(tokens_data, root_dir)
    print(f"Built {len(out)} LookAndFeel + SDDM files.")
