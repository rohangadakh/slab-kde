#!/usr/bin/env python3
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from hugeicons_loader import render_hugeicon_svg


__author__ = "Rohan Gadakh"


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def token_props(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    dk = tokens.get("dark", {})
    t = tokens.get("typography", {})
    lines = [
        '    readonly property bool isDark: (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5',
        f'    readonly property color cCanvas: isDark ? "{dk.get("surface_canvas", "#181715")}" : "{c.get("canvas", "#FBF7F0")}"',
        f'    readonly property color cCard: isDark ? "{dk.get("surface_card", "#24221F")}" : "{c.get("surface", "#FFFFFF")}"',
        f'    readonly property color cTrack: isDark ? "{dk.get("surface_muted", "#2F2C27")}" : "{c.get("canvas_alt", "#F2ECE1")}"',
        f'    readonly property color cBorder: isDark ? "{dk.get("border_primary", "#6E675C")}" : "{c.get("ink", "#1C1B19")}"',
        f'    readonly property color cInnerBorder: isDark ? "{dk.get("border_subtle", "#3E3A34")}" : "{c.get("divider_subtle", "#DDD4C5")}"',
        f'    readonly property color cShadow: isDark ? "{dk.get("shadow_hard", "#090908")}" : "{c.get("ink", "#1C1B19")}"',
        f'    readonly property color cInk: isDark ? "{dk.get("ink_primary", "#F4EFE6")}" : "{c.get("ink", "#1C1B19")}"',
        f'    readonly property color cInkMuted: isDark ? "{dk.get("ink_muted", "#B3AA9C")}" : "{c.get("ink_inactive", "#4E4942")}"',
        '    readonly property color cInkOnAccent: "#1C1B19"',
        f'    readonly property color cHoverNeutral: isDark ? "{dk.get("hover_neutral", "#33302B")}" : "{c.get("tint_yellow", "#FFF3BF")}"',
        f'    readonly property string monoFont: "{t.get("mono_font", "JetBrains Mono")}"',
        f'    readonly property string uiFont: "{t.get("ui_font", "Plus Jakarta Sans")}"',
    ]
    return "\n".join(lines) + "\n"


def build_metadata_json(tokens: dict[str, Any], spec: dict[str, Any]) -> str:
    m = tokens["meta"]
    payload = {
        "KPackageStructure": "Plasma/Applet",
        "KPlugin": {
            "Authors": [{"Email": m["author_email"], "Name": m["author_name"]}],
            "Category": spec["category"],
            "Description": spec["description"],
            "Icon": spec["theme_icon"],
            "Id": spec["id"],
            "License": m["license_code"],
            "Name": spec["name"],
            "Version": m["version"],
            "Website": m["repo_url"],
        },
        "X-Plasma-API-Minimum-Version": "6.0",
    }
    return json.dumps(payload, indent=2) + "\n"


def build_main_xml(entries: list[tuple[str, str, str]]) -> str:
    rows = []
    for name, typ, default in entries:
        rows.append(
            f'    <entry name="{name}" type="{typ}">\n      <default>{default}</default>\n    </entry>'
        )
    body = "\n".join(rows)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<kcfg xmlns="http://www.kde.org/standards/kcfg/1.0"\n'
        '      xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"\n'
        '      xsi:schemaLocation="http://www.kde.org/standards/kcfg/1.0 http://www.kde.org/standards/kcfg/1.0/kcfg.xsd">\n'
        '  <kcfgfile name=""/>\n'
        '  <group name="General">\n'
        + body
        + "\n  </group>\n</kcfg>\n"
    )


def build_config_qml(name: str) -> str:
    return (
        "import QtQuick\n"
        "import org.kde.plasma.configuration\n"
        "\n"
        "ConfigModel {\n"
        "    ConfigCategory {\n"
        f'        name: "{name}"\n'
        '        icon: "preferences-desktop-theme"\n'
        '        source: "configGeneral.qml"\n'
        "    }\n"
        "}\n"
    )


def build_config_general_qml(spec: dict[str, Any]) -> str:
    controls = {
        "org.kde.slab.widget.clock": (
            '        QQC2.CheckBox {\n'
            "            id: use24Check\n"
            '            Kirigami.FormData.label: "Time format:"\n'
            '            text: "Use 24-hour clock"\n'
            "        }\n"
        ),
        "org.kde.slab.widget.notes": (
            '        QQC2.TextField {\n'
            "            id: scratchField\n"
            '            Kirigami.FormData.label: "Scratch note:"\n'
            '            placeholderText: "Scratch note text"\n'
            "        }\n"
        ),
        "org.kde.slab.widget.media": (
            '        QQC2.CheckBox {\n'
            "            id: eqCheck\n"
            '            Kirigami.FormData.label: "Equalizer:"\n'
            '            text: "Show dancing equalizer"\n'
            "        }\n"
        ),
        "org.kde.slab.widget.timer": (
            '        QQC2.SpinBox {\n'
            "            id: minsSpin\n"
            '            Kirigami.FormData.label: "Focus minutes:"\n'
            "            from: 1\n"
            "            to: 180\n"
            "        }\n"
        ),
    }
    aliases = {
        "org.kde.slab.widget.clock": "    property alias cfg_use24Hour: use24Check.checked\n",
        "org.kde.slab.widget.notes": "    property alias cfg_scratchNote: scratchField.text\n",
        "org.kde.slab.widget.media": "    property alias cfg_showEqualizer: eqCheck.checked\n",
        "org.kde.slab.widget.timer": "    property alias cfg_activeMinutes: minsSpin.value\n",
    }
    return (
        "import QtQuick\n"
        "import QtQuick.Controls as QQC2\n"
        "import org.kde.kirigami as Kirigami\n"
        "import org.kde.kcmutils as KCM\n"
        "\n"
        "KCM.SimpleKCM {\n"
        + aliases[spec["id"]]
        + "\n"
        "    Kirigami.FormLayout {\n"
        + controls[spec["id"]]
        + "    }\n"
        "}\n"
    )


def root_open(tokens: dict[str, Any], spec: dict[str, Any], extra_imports: str, extra_props: str) -> str:
    wdt = spec["width"]
    hgt = spec["height"]
    min_w = int(spec.get("min_width", wdt))
    max_w = int(spec.get("max_width", wdt))
    min_h = int(spec.get("min_height", hgt))
    max_h = int(spec.get("max_height", hgt))
    txt = (
        "import QtQuick\n"
        "import QtQuick.Layouts\n"
        "import QtQuick.Window\n"
        "import org.kde.plasma.plasmoid\n"
        "import org.kde.plasma.core as PlasmaCore\n"
        "import org.kde.kirigami as Kirigami\n"
        + extra_imports
        + "\n"
        "PlasmoidItem {\n"
        "    id: root\n"
        "    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground\n"
        "    preferredRepresentation: fullRepresentation\n"
        "    toolTipMainText: \"\"\n"
        "    toolTipSubText: \"\"\n"
        f"    implicitWidth: {wdt}\n"
        f"    implicitHeight: {hgt}\n"
        f"    Layout.minimumWidth: {min_w}\n"
        f"    Layout.preferredWidth: {wdt}\n"
        f"    Layout.maximumWidth: {max_w}\n"
        f"    Layout.minimumHeight: {min_h}\n"
        f"    Layout.preferredHeight: {hgt}\n"
        f"    Layout.maximumHeight: {max_h}\n"
        + token_props(tokens)
        + extra_props
        + "\n"
    )
    return txt


def compact_block() -> str:
    return (
        "    compactRepresentation: Item {\n"
        "        implicitWidth: 32\n"
        "        implicitHeight: 32\n"
        "        Image {\n"
        "            anchors.centerIn: parent\n"
        "            width: 28\n"
        "            height: 28\n"
        "            source: Qt.resolvedUrl(\"../icons/compact.svg\")\n"
        "            sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1)))\n"
        "            sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1)))\n"
        "            smooth: true\n"
        "        }\n"
        "    }\n"
    )


def flap_tile(x_pos: int, digit_expr: str) -> str:
    return f"""        Item {{
            id: flapWrap_{x_pos}
            x: {x_pos}
            y: 1
            width: 100
            height: 100
            property string targetDigit: {digit_expr}
            property string shownDigit: ""
            property string prevDigit: ""
            property bool ready: false
            property real flipProgress: 1.0

            Component.onCompleted: {{
                shownDigit = targetDigit
                prevDigit = targetDigit
                ready = true
                flipProgress = 1.0
            }}

            onTargetDigitChanged: {{
                if (!ready || targetDigit === shownDigit) return
                prevDigit = shownDigit
                shownDigit = targetDigit
                flipAnim_{x_pos}.restart()
            }}

            NumberAnimation {{
                id: flipAnim_{x_pos}
                target: flapWrap_{x_pos}
                property: "flipProgress"
                from: 0.0
                to: 1.0
                duration: 300
                easing.type: Easing.InOutCubic
            }}

            Rectangle {{
                x: 3
                y: 3
                width: 96
                height: 96
                radius: 18
                color: root.cShadow
                border.width: 0
            }}
            Rectangle {{
                width: 96
                height: 96
                radius: 18
                color: "#FFF3BF"
                border.width: 2
                border.color: "#1C1B19"
                clip: true

                Item {{
                    x: 0
                    y: 0
                    width: 96
                    height: 48
                    clip: true
                    Rectangle {{
                        width: 96
                        height: 96
                        radius: 18
                        color: "#FFF3BF"
                        Rectangle {{
                            x: 2
                            y: 2
                            width: parent.width - 4
                            height: 45
                            topLeftRadius: 16
                            topRightRadius: 16
                            bottomLeftRadius: 0
                            bottomRightRadius: 0
                            color: Qt.rgba(1, 1, 1, 0.38)
                        }}
                        Text {{
                            anchors.centerIn: parent
                            text: flapWrap_{x_pos}.shownDigit
                            color: "#1C1B19"
                            font.family: root.monoFont
                            font.pixelSize: 50
                            font.weight: Font.Bold
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                        }}
                    }}
                }}

                Item {{
                    x: 0
                    y: 48
                    width: 96
                    height: 48
                    clip: true
                    Rectangle {{
                        y: -48
                        width: 96
                        height: 96
                        radius: 18
                        color: "#FFF3BF"
                        Text {{
                            anchors.centerIn: parent
                            text: flapWrap_{x_pos}.flipProgress < 1.0 ? flapWrap_{x_pos}.prevDigit : flapWrap_{x_pos}.shownDigit
                            color: "#1C1B19"
                            font.family: root.monoFont
                            font.pixelSize: 50
                            font.weight: Font.Bold
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                        }}
                    }}
                }}

                Item {{
                    visible: flapWrap_{x_pos}.flipProgress < 0.5
                    x: 0
                    y: 0
                    width: 96
                    height: 48
                    clip: true
                    transform: Scale {{
                        origin.x: 48
                        origin.y: 48
                        yScale: Math.max(0.01, 1.0 - flapWrap_{x_pos}.flipProgress * 2.0)
                    }}
                    Rectangle {{
                        width: 96
                        height: 96
                        radius: 18
                        color: "#FFF3BF"
                        Rectangle {{
                            x: 2
                            y: 2
                            width: parent.width - 4
                            height: 45
                            topLeftRadius: 16
                            topRightRadius: 16
                            bottomLeftRadius: 0
                            bottomRightRadius: 0
                            color: Qt.rgba(1, 1, 1, 0.38)
                        }}
                        Text {{
                            anchors.centerIn: parent
                            text: flapWrap_{x_pos}.prevDigit
                            color: "#1C1B19"
                            font.family: root.monoFont
                            font.pixelSize: 50
                            font.weight: Font.Bold
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                        }}
                        Rectangle {{
                            width: 96
                            height: 48
                            color: "#1C1B19"
                            opacity: Math.min(0.42, flapWrap_{x_pos}.flipProgress * 0.84)
                        }}
                    }}
                }}

                Item {{
                    visible: flapWrap_{x_pos}.flipProgress >= 0.5 && flapWrap_{x_pos}.flipProgress < 1.0
                    x: 0
                    y: 48
                    width: 96
                    height: 48
                    clip: true
                    transform: Scale {{
                        origin.x: 48
                        origin.y: 0
                        yScale: Math.max(0.01, (flapWrap_{x_pos}.flipProgress - 0.5) * 2.0)
                    }}
                    Rectangle {{
                        y: -48
                        width: 96
                        height: 96
                        radius: 18
                        color: "#FFF3BF"
                        Text {{
                            anchors.centerIn: parent
                            text: flapWrap_{x_pos}.shownDigit
                            color: "#1C1B19"
                            font.family: root.monoFont
                            font.pixelSize: 50
                            font.weight: Font.Bold
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                        }}
                        Rectangle {{
                            y: 48
                            width: 96
                            height: 48
                            color: "#1C1B19"
                            opacity: Math.min(0.42, (1.0 - flapWrap_{x_pos}.flipProgress) * 0.84)
                        }}
                    }}
                }}

                Rectangle {{
                    y: 47
                    width: parent.width
                    height: 2
                    color: Qt.rgba(0.11, 0.106, 0.098, 0.24)
                    z: 20
                }}
                Rectangle {{
                    x: 2
                    y: 47
                    width: 5
                    height: 5
                    radius: 2
                    color: "#1C1B19"
                    z: 25
                }}
                Rectangle {{
                    x: 89
                    y: 47
                    width: 5
                    height: 5
                    radius: 2
                    color: "#1C1B19"
                    z: 25
                }}
                Rectangle {{
                    anchors.fill: parent
                    radius: 18
                    color: "transparent"
                    border.width: 2
                    border.color: "#1C1B19"
                    z: 50
                }}
            }}
        }}
"""


def build_clock_qml(tokens: dict[str, Any], spec: dict[str, Any]) -> str:
    clock_write_code = (
        "import json,os,sys,tempfile\n"
        "d=os.path.join(os.environ.get('XDG_STATE_HOME',os.path.expanduser('~/.local/state')),'slab-light')\n"
        "os.makedirs(d,exist_ok=True)\n"
        "p=os.path.join(d,'clock_format.json')\n"
        "data=json.dumps({'use24Hour':sys.stdin.read().strip()=='true'}).encode('utf-8')\n"
        "fd,t=tempfile.mkstemp(dir=d,prefix='.clock_format.',suffix='.tmp')\n"
        "try:\n"
        " with os.fdopen(fd,'wb') as fh:\n"
        "  fd=-1\n"
        "  fh.write(data)\n"
        "  fh.flush()\n"
        "  os.fsync(fh.fileno())\n"
        " os.replace(t,p)\n"
        "except BaseException:\n"
        " if fd>=0:\n"
        "  os.close(fd)\n"
        " try:\n"
        "  os.unlink(t)\n"
        " except OSError:\n"
        "  pass\n"
        " raise\n"
    )
    clock_read_code = (
        "import json,os\n"
        "p=os.path.join(os.environ.get('XDG_STATE_HOME',os.path.expanduser('~/.local/state')),'slab-light','clock_format.json')\n"
        "print(json.dumps({'use24Hour':bool(json.load(open(p)).get('use24Hour',True))}) if os.path.isfile(p) else '')\n"
    )
    head = root_open(
        tokens,
        spec,
        "import org.kde.plasma.plasma5support as Plasma5Support\n",
        shell_quote_fn()
        + "    property date nowDate: new Date()\n"
        "    property bool colonOn: true\n"
        "    property real pendingSaveUntil: 0\n"
        "    readonly property bool use24Hour: Plasmoid.configuration.use24Hour !== false\n"
        "    readonly property int hourRaw: nowDate.getHours()\n"
        "    readonly property int hour12: hourRaw % 12 === 0 ? 12 : hourRaw % 12\n"
        "    readonly property string hourText: (use24Hour ? hourRaw : hour12) < 10 ? \"0\" + (use24Hour ? hourRaw : hour12) : \"\" + (use24Hour ? hourRaw : hour12)\n"
        "    readonly property string minText: nowDate.getMinutes() < 10 ? \"0\" + nowDate.getMinutes() : \"\" + nowDate.getMinutes()\n"
        "    readonly property string ampmText: hourRaw < 12 ? \"AM\" : \"PM\"\n"
        "    readonly property string weekdayText: Qt.formatDate(nowDate, \"ddd\").toUpperCase()\n"
        "    readonly property string monthText: Qt.formatDate(nowDate, \"MMM\").toUpperCase()\n"
        "    function saveClockFormat(nextUse24) {\n"
        "        pendingSaveUntil = Date.now() + 2500\n"
        f"        var code = {json.dumps(clock_write_code)}\n"
        "        clockFmtDs.connectSource(\"printf '%s' \" + shellQuote(nextUse24 ? \"true\" : \"false\") + \" | python3 -c \" + shellQuote(code))\n"
        "    }\n"
        "    function refreshClockFormat() {\n"
        "        if (Date.now() < pendingSaveUntil) return\n"
        f"        var code = {json.dumps(clock_read_code)}\n"
        "        clockFmtReadDs.connectSource(\"python3 -c \" + shellQuote(code))\n"
        "    }\n"
        "    Plasma5Support.DataSource {\n"
        "        id: clockFmtDs\n"
        "        engine: \"executable\"\n"
        "        connectedSources: []\n"
        "        onNewData: function(sourceName, data) { disconnectSource(sourceName) }\n"
        "    }\n"
        "    Plasma5Support.DataSource {\n"
        "        id: clockFmtReadDs\n"
        "        engine: \"executable\"\n"
        "        connectedSources: []\n"
        "        onNewData: function(sourceName, data) {\n"
        "            var raw = (data && data[\"stdout\"]) ? String(data[\"stdout\"]).trim() : \"\"\n"
        "            disconnectSource(sourceName)\n"
        "            if (raw.length === 0 || Date.now() < root.pendingSaveUntil) return\n"
        "            try {\n"
        "                var obj = JSON.parse(raw)\n"
        "                if (obj && typeof obj.use24Hour === \"boolean\" && obj.use24Hour !== root.use24Hour) {\n"
        "                    Plasmoid.configuration.use24Hour = obj.use24Hour\n"
        "                }\n"
        "            } catch (e) {}\n"
        "        }\n"
        "    }\n"
        "    Timer {\n"
        "        interval: 2000\n"
        "        running: true\n"
        "        repeat: true\n"
        "        triggeredOnStart: true\n"
        "        onTriggered: root.refreshClockFormat()\n"
        "    }\n"
        "    Timer {\n"
        "        interval: 1000\n"
        "        running: true\n"
        "        repeat: true\n"
        "        triggeredOnStart: true\n"
        "        onTriggered: { root.nowDate = new Date(); root.colonOn = !root.colonOn }\n"
        "    }\n",
    )
    body = (
        "    fullRepresentation: Item {\n"
        "        implicitWidth: 400\n"
        "        implicitHeight: 128\n"
        + flap_tile(6, "root.hourText")
        + """        Column {
            x: 108
            y: 34
            spacing: 16
            Rectangle {
                width: 10
                height: 10
                radius: 5
                color: "#FFE066"
                border.width: 2
                border.color: "#1C1B19"
                opacity: root.colonOn ? 1.0 : 0.28
                Behavior on opacity { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
            }
            Rectangle {
                width: 10
                height: 10
                radius: 5
                color: "#FFE066"
                border.width: 2
                border.color: "#1C1B19"
                opacity: root.colonOn ? 1.0 : 0.28
                Behavior on opacity { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
            }
        }
"""
        + flap_tile(124, "root.minText")
        + """        Item {
            x: 238
            y: 1
            width: 86
            height: 100
            Rectangle {
                x: 3
                y: 3
                width: 82
                height: 96
                radius: 18
                color: root.cShadow
                border.width: 0
            }
            Rectangle {
                width: 82
                height: 96
                radius: 18
                color: root.cCard
                border.width: 2
                border.color: "#1C1B19"
                clip: true
                Rectangle {
                    x: 2
                    y: 2
                    width: parent.width - 4
                    height: 26
                    topLeftRadius: 16
                    topRightRadius: 16
                    bottomLeftRadius: 0
                    bottomRightRadius: 0
                    color: "#FF9E8A"
                }
                Rectangle {
                    x: 2
                    y: 28
                    width: parent.width - 4
                    height: 2
                    color: "#1C1B19"
                }
                Rectangle {
                    x: 7
                    y: 11
                    width: 5
                    height: 5
                    radius: 2
                    color: root.cInkOnAccent
                    border.width: 1
                    border.color: "#1C1B19"
                }
                Rectangle {
                    x: 70
                    y: 11
                    width: 5
                    height: 5
                    radius: 2
                    color: root.cInkOnAccent
                    border.width: 1
                    border.color: "#1C1B19"
                }
                Text {
                    x: 2
                    y: 9
                    width: parent.width - 4
                    horizontalAlignment: Text.AlignHCenter
                    text: root.weekdayText
                    color: root.cInkOnAccent
                    font.family: root.monoFont
                    font.pixelSize: 10
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Text {
                    anchors.centerIn: parent
                    anchors.verticalCenterOffset: 6
                    text: "" + root.nowDate.getDate()
                    color: root.cInk
                    font.family: root.monoFont
                    font.pixelSize: 26
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Text {
                    anchors.centerIn: parent
                    anchors.verticalCenterOffset: 26
                    text: root.monthText
                    color: root.cInkMuted
                    font.family: root.monoFont
                    font.pixelSize: 10
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Rectangle {
                    anchors.fill: parent
                    radius: 18
                    color: "transparent"
                    border.width: 2
                    border.color: "#1C1B19"
                    z: 50
                }
            }
        }
        Item {
            x: 257
            y: 106
            width: 44
            height: 20
            Rectangle {
                x: 2
                y: 2
                width: 42
                height: 16
                radius: 8
                color: root.cShadow
                border.width: 0
            }
            Rectangle {
                id: fmtFace
                width: 42
                height: 16
                radius: 8
                color: fmtMouse.containsMouse ? root.cHoverNeutral : root.cCard
                border.width: 2
                border.color: root.cBorder
                Behavior on x { NumberAnimation { duration: fmtMouse.pressed ? 55 : 130; easing.type: fmtMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                Behavior on y { NumberAnimation { duration: fmtMouse.pressed ? 55 : 130; easing.type: fmtMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                x: fmtMouse.pressed ? 2 : (fmtMouse.containsMouse ? -1 : 0)
                y: fmtMouse.pressed ? 2 : (fmtMouse.containsMouse ? -1 : 0)
                Text {
                    anchors.centerIn: parent
                    text: root.use24Hour ? "24H" : root.ampmText
                    color: root.cInk
                    font.family: root.monoFont
                    font.pixelSize: 9
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                MouseArea {
                    id: fmtMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: { var nextUse24 = !root.use24Hour; Plasmoid.configuration.use24Hour = nextUse24; root.saveClockFormat(nextUse24) }
                }
            }
        }
    }
"""
    )
    return head + body + compact_block() + "}\n"


def script_fallback_props(var_name: str, bundled_rel: str) -> str:
    return (
        f'    readonly property string {var_name}: (function() {{ var s = Qt.resolvedUrl("{bundled_rel}").toString(); if (s.indexOf("file://") === 0) s = s.substring(7); try {{ return decodeURIComponent(s) }} catch (e) {{ return s }} }})()\n'
    )


def shell_quote_fn() -> str:
    return (
        "    function shellQuote(s) {\n"
        "        return \"'\" + String(s).replace(/'/g, \"'\\\\''\") + \"'\"\n"
        "    }\n"
    )


def build_notes_qml(tokens: dict[str, Any], spec: dict[str, Any]) -> str:
    scratch_write_code = (
        "import base64,os,sys,tempfile\n"
        "d=os.path.join(os.environ.get('XDG_DATA_HOME',os.path.expanduser('~/.local/share')),'slab-light')\n"
        "os.makedirs(d,exist_ok=True)\n"
        "p=os.path.join(d,'scratch_note.txt')\n"
        "data=base64.b64decode(sys.stdin.buffer.read().strip(),validate=True)\n"
        "fd,t=tempfile.mkstemp(dir=d,prefix='.scratch_note.',suffix='.tmp')\n"
        "try:\n"
        " with os.fdopen(fd,'wb') as fh:\n"
        "  fd=-1\n"
        "  fh.write(data)\n"
        "  fh.flush()\n"
        "  os.fsync(fh.fileno())\n"
        " os.replace(t,p)\n"
        "except BaseException:\n"
        " if fd>=0:\n"
        "  os.close(fd)\n"
        " try:\n"
        "  os.unlink(t)\n"
        " except OSError:\n"
        "  pass\n"
        " raise\n"
    )
    head = root_open(
        tokens,
        spec,
        "import org.kde.plasma.plasma5support as Plasma5Support\nimport QtQuick.Controls as QQC2\n",
        script_fallback_props("plannerScript", "../scripts/slab_planner.py")
        + shell_quote_fn()
        + "    property var taskItems: []\n"
        "    property int openCount: 0\n"
        "    property bool scratchUpdating: false\n"
        "    property string scratchDraft: \"\"\n"
        "    property bool scratchSavedVisible: false\n"
        "    function plannerCmd(rest) {\n"
        "        var base = \"python3 \" + shellQuote(plannerScript) + \" \" + rest\n"
        "        var xdgPath = \"${XDG_DATA_HOME:-$HOME/.local/share}/slab-light/scripts/slab_planner.py\"\n"
        "        var xdg = \"python3 \\\"\" + xdgPath + \"\\\" \" + rest\n"
        "        return \"if test -f \\\"\" + xdgPath + \"\\\"; then \" + xdg + \"; else \" + base + \"; fi\"\n"
        "    }\n"
        "    function encodeUtf8Base64(text) {\n"
        "        var s = String(text || \"\")\n"
        "        var utf8 = []\n"
        "        for (var i = 0; i < s.length; i++) {\n"
        "            var code = s.charCodeAt(i)\n"
        "            if (code < 0x80) {\n"
        "                utf8.push(code)\n"
        "            } else if (code < 0x800) {\n"
        "                utf8.push(0xC0 | (code >> 6), 0x80 | (code & 0x3F))\n"
        "            } else if (code >= 0xD800 && code <= 0xDBFF && i + 1 < s.length) {\n"
        "                var next = s.charCodeAt(i + 1)\n"
        "                if (next >= 0xDC00 && next <= 0xDFFF) {\n"
        "                    code = 0x10000 + (((code - 0xD800) << 10) | (next - 0xDC00))\n"
        "                    i++\n"
        "                    utf8.push(0xF0 | (code >> 18), 0x80 | ((code >> 12) & 0x3F), 0x80 | ((code >> 6) & 0x3F), 0x80 | (code & 0x3F))\n"
        "                } else {\n"
        "                    utf8.push(0xEF, 0xBF, 0xBD)\n"
        "                }\n"
        "            } else if (code >= 0xD800 && code <= 0xDFFF) {\n"
        "                utf8.push(0xEF, 0xBF, 0xBD)\n"
        "            } else {\n"
        "                utf8.push(0xE0 | (code >> 12), 0x80 | ((code >> 6) & 0x3F), 0x80 | (code & 0x3F))\n"
        "            }\n"
        "        }\n"
        "        var alphabet = \"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/\"\n"
        "        var out = \"\"\n"
        "        for (var j = 0; j < utf8.length; j += 3) {\n"
        "            var b0 = utf8[j]\n"
        "            var hasB1 = (j + 1) < utf8.length\n"
        "            var hasB2 = (j + 2) < utf8.length\n"
        "            var b1 = hasB1 ? utf8[j + 1] : 0\n"
        "            var b2 = hasB2 ? utf8[j + 2] : 0\n"
        "            var triplet = (b0 << 16) | (b1 << 8) | b2\n"
        "            out += alphabet.charAt((triplet >> 18) & 0x3F)\n"
        "            out += alphabet.charAt((triplet >> 12) & 0x3F)\n"
        "            out += hasB1 ? alphabet.charAt((triplet >> 6) & 0x3F) : \"=\"\n"
        "            out += hasB2 ? alphabet.charAt(triplet & 0x3F) : \"=\"\n"
        "        }\n"
        "        return out\n"
        "    }\n"
        "    function saveScratchFile() {\n"
        "        var b64 = \"\"\n"
        "        try { b64 = encodeUtf8Base64(root.scratchDraft) } catch (e) { return }\n"
        "        if (b64.length > 120000) return\n"
        f"        var code = {json.dumps(scratch_write_code)}\n"
        "        scratchDs.connectSource(\"printf '%s' \" + shellQuote(b64) + \" | python3 -c \" + shellQuote(code))\n"
        "    }\n"
        "    function plannerRun(rest) { plannerDs.connectSource(plannerCmd(rest)) }\n"
        "    function applyPlanner(obj) {\n"
        "        if (!obj) return\n"
        "        var tasks = obj.tasks || []\n"
        "        taskItems = tasks\n"
        "        var n = 0\n"
        "        for (var i = 0; i < tasks.length; i++) { if (!tasks[i].done) n++ }\n"
        "        openCount = n\n"
        "    }\n"
        "    Component.onCompleted: plannerRun(\"load\")\n"
        "    Timer {\n"
        "        interval: 60000\n"
        "        running: true\n"
        "        repeat: true\n"
        "        onTriggered: plannerRun(\"load\")\n"
        "    }\n"
        "    Timer {\n"
        "        id: scratchDebounce\n"
        "        interval: 600\n"
        "        running: false\n"
        "        repeat: false\n"
        "        onTriggered: {\n"
        "            Plasmoid.configuration.scratchNote = root.scratchDraft\n"
        "            saveScratchFile()\n"
        "            scratchSavedVisible = true\n"
        "            savedHideTimer.restart()\n"
        "        }\n"
        "    }\n"
        "    Timer {\n"
        "        id: savedHideTimer\n"
        "        interval: 1600\n"
        "        running: false\n"
        "        repeat: false\n"
        "        onTriggered: scratchSavedVisible = false\n"
        "    }\n"
        "    Plasma5Support.DataSource {\n"
        "        id: plannerDs\n"
        "        engine: \"executable\"\n"
        "        connectedSources: []\n"
        "        onNewData: function(sourceName, data) {\n"
        "            var out = (data && data[\"stdout\"]) ? String(data[\"stdout\"]).trim() : \"\"\n"
        "            if (out.length > 0) { try { applyPlanner(JSON.parse(out)) } catch (e) {} }\n"
        "            disconnectSource(sourceName)\n"
        "        }\n"
        "    }\n"
        "    Plasma5Support.DataSource {\n"
        "        id: scratchDs\n"
        "        engine: \"executable\"\n"
        "        connectedSources: []\n"
        "        onNewData: function(sourceName, data) { disconnectSource(sourceName) }\n"
        "    }\n",
    )
    body = """    fullRepresentation: Item {
        implicitWidth: 274
        implicitHeight: 412
        Repeater {
            model: 6
            Rectangle {
                required property int index
                x: 36 + index * 40
                y: 8
                width: 11
                height: 29
                radius: 6
                color: Qt.rgba(0, 0, 0, 0)
                border.width: 2
                border.color: root.isDark ? "#D8D1C4" : "#1C1B19"
                z: 20
            }
        }
        Rectangle {
            x: 9
            y: 23
            width: 257
            height: 380
            radius: 20
            color: root.cShadow
            border.width: 0
        }
        Rectangle {
            x: 6
            y: 20
            width: 257
            height: 380
            radius: 20
            color: root.cCanvas
            border.width: 2
            border.color: root.cBorder
            clip: true
            Rectangle {
                x: 2
                y: 2
                width: parent.width - 4
                height: 50
                topLeftRadius: 18
                topRightRadius: 18
                bottomLeftRadius: 0
                bottomRightRadius: 0
                color: "#63E6BE"
            }
            Rectangle {
                x: 2
                y: 52
                width: parent.width - 4
                height: 2
                color: "#1C1B19"
            }
            Repeater {
                model: 6
                Rectangle {
                    required property int index
                    x: 30 + index * 40
                    y: 6
                    width: 11
                    height: 11
                    radius: 5
                    color: "#1C1B19"
                    z: 5
                }
            }
            Text {
                x: 16
                y: 30
                text: "DESK PAD"
                color: root.cInkOnAccent
                font.family: root.monoFont
                font.pixelSize: 11
                font.weight: Font.Bold
                font.hintingPreference: Font.PreferDefaultHinting
                renderType: Text.NativeRendering
            }
            Rectangle {
                x: 178
                y: 26
                width: 66
                height: 20
                radius: 8
                color: "#FBF7F0"
                border.width: 1
                border.color: "#1C1B19"
                Text {
                    anchors.centerIn: parent
                    text: root.openCount + " OPEN"
                    color: root.cInkOnAccent
                    font.family: root.monoFont
                    font.pixelSize: 9
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
            }
            Flickable {
                x: 12
                y: 64
                width: 233
                height: 168
                contentHeight: taskColumn.height
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: taskColumn
                    width: 233
                    Repeater {
                        model: root.taskItems
                        Item {
                            id: taskRow
                            required property var modelData
                            width: 233
                            height: 34
                            property bool rowHover: taskRowMouse.containsMouse
                            Rectangle {
                                id: checkBox
                                x: 2
                                y: 9
                                width: 16
                                height: 16
                                radius: 4
                                color: modelData.done ? "#63E6BE" : root.cCard
                                border.width: modelData.done ? 2 : 1
                                border.color: modelData.done ? "#1C1B19" : root.cBorder
                                Image {
                                    anchors.centerIn: parent
                                    width: 12
                                    height: 12
                                    visible: modelData.done
                                    source: Qt.resolvedUrl("../icons/check.svg")
                                    sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1)))
                                    sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1)))
                                    smooth: true
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: root.plannerRun("toggle-task " + root.shellQuote(String(modelData.id || "")))
                                }
                            }
                            Text {
                                x: 26
                                anchors.verticalCenter: parent.verticalCenter
                                width: 172
                                elide: Text.ElideRight
                                text: String(modelData.text || "")
                                color: modelData.done ? root.cInkMuted : root.cInk
                                font.family: root.uiFont
                                font.pixelSize: 12
                                font.weight: Font.DemiBold
                                font.strikeout: Boolean(modelData.done)
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                            Rectangle {
                                x: 201
                                y: 6
                                width: 22
                                height: 22
                                radius: 6
                                color: delMouse.containsMouse ? "#FF8080" : Qt.rgba(0, 0, 0, 0)
                                border.width: 0
                                Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                                Image {
                                    anchors.centerIn: parent
                                    width: 12
                                    height: 12
                                    opacity: delMouse.containsMouse ? 1.0 : 0.55
                                    source: Qt.resolvedUrl((root.isDark && !delMouse.containsMouse) ? "../icons/close-chalk.svg" : "../icons/close.svg")
                                    sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1)))
                                    sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1)))
                                    smooth: true
                                }
                                MouseArea {
                                    id: delMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: root.plannerRun("delete-task " + root.shellQuote(String(modelData.id || "")))
                                }
                            }
                            Row {
                                x: 2
                                y: 33
                                spacing: 4
                                Repeater {
                                    model: 26
                                    Rectangle { width: 5; height: 1; color: root.cInnerBorder; opacity: 0.7 }
                                }
                            }
                            MouseArea {
                                id: taskRowMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                acceptedButtons: Qt.NoButton
                            }
                        }
                    }
                    Text {
                        visible: root.taskItems.length === 0
                        text: "No open tasks"
                        color: root.cInkMuted
                        font.family: root.uiFont
                        font.pixelSize: 12
                        font.weight: Font.Medium
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }
                }
            }
            Rectangle {
                x: 12
                y: 238
                width: 233
                height: 84
                radius: 12
                color: root.cTrack
                border.width: 1
                border.color: root.cBorder
                Text {
                    x: 12
                    y: 8
                    text: "SCRATCH NOTE"
                    color: root.cInkMuted
                    font.family: root.monoFont
                    font.pixelSize: 9
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Text {
                    anchors.right: parent.right
                    anchors.rightMargin: 12
                    y: 8
                    visible: root.scratchSavedVisible
                    text: "SAVED"
                    color: root.cInkMuted
                    font.family: root.monoFont
                    font.pixelSize: 9
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Flickable {
                    id: scratchFlick
                    x: 8
                    y: 24
                    width: 217
                    height: 52
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    flickableDirection: Flickable.VerticalFlick
                    contentWidth: width
                    contentHeight: Math.max(height, scratchArea.implicitHeight)
                    interactive: contentHeight > height
                    onContentHeightChanged: {
                        var maxY = Math.max(0, contentHeight - height)
                        if (contentY > maxY) contentY = maxY
                    }
                    QQC2.ScrollBar.vertical: QQC2.ScrollBar {
                        id: scratchScrollBar
                        policy: scratchFlick.contentHeight > scratchFlick.height ? QQC2.ScrollBar.AlwaysOn : QQC2.ScrollBar.AlwaysOff
                        width: 4
                        anchors.right: parent.right
                        contentItem: Rectangle {
                            implicitWidth: 4
                            radius: 2
                            color: root.cBorder
                            opacity: scratchScrollBar.active ? 0.85 : 0.45
                        }
                        background: Item {}
                    }
                    QQC2.TextArea {
                        id: scratchArea
                        width: scratchFlick.width - 8
                        height: Math.max(scratchFlick.height, implicitHeight)
                        leftPadding: 2
                        rightPadding: 2
                        topPadding: 2
                        bottomPadding: 4
                        color: root.cInk
                        font.family: root.uiFont
                        font.pixelSize: 12
                        wrapMode: TextEdit.Wrap
                        textFormat: TextEdit.PlainText
                        selectByMouse: true
                        background: Rectangle { color: Qt.rgba(0, 0, 0, 0) }
                        onCursorRectangleChanged: {
                            if (scratchFlick.contentHeight <= scratchFlick.height) return
                            var cy = cursorRectangle.y
                            var ch = cursorRectangle.height
                            var maxY = Math.max(0, scratchFlick.contentHeight - scratchFlick.height)
                            if (cy < scratchFlick.contentY) {
                                scratchFlick.contentY = Math.max(0, cy)
                            } else if (cy + ch > scratchFlick.contentY + scratchFlick.height) {
                                scratchFlick.contentY = Math.min(maxY, cy + ch - scratchFlick.height + 4)
                            }
                        }
                        Component.onCompleted: {
                            var savedNote = String(Plasmoid.configuration.scratchNote || "")
                            if (savedNote.length > 0 && text !== savedNote) {
                                root.scratchUpdating = true
                                root.scratchDraft = savedNote
                                deselect()
                                text = savedNote
                                root.scratchUpdating = false
                            }
                        }
                        onTextChanged: {
                            root.scratchDraft = text
                            if (!root.scratchUpdating) scratchDebounce.restart()
                        }
                    }
                }
            }
            Item {
                x: 12
                y: 332
                width: 233
                height: 36
                Rectangle {
                    y: 2
                    width: 197
                    height: 32
                    radius: 10
                    color: root.cTrack
                    border.width: 1
                    border.color: root.cBorder
                    QQC2.TextField {
                        id: addField
                        anchors.fill: parent
                        anchors.margins: 3
                        color: root.cInk
                        font.family: root.uiFont
                        font.pixelSize: 12
                        placeholderText: "Add task..."
                        background: Rectangle { color: Qt.rgba(0, 0, 0, 0) }
                        onAccepted: {
                            var t = text.trim()
                            if (t.length > 0) { root.plannerRun("add-task " + root.shellQuote(t)); deselect(); clear() }
                        }
                    }
                }
                Item {
                    x: 203
                    y: 2
                    width: 32
                    height: 32
                    Rectangle {
                        x: 2
                        y: 2
                        width: 30
                        height: 30
                        radius: 8
                        color: root.cShadow
                        border.width: 0
                    }
                    Rectangle {
                        id: addBtnFace
                        width: 30
                        height: 30
                        radius: 8
                        x: addBtnMouse.pressed ? 2 : (addBtnMouse.containsMouse ? -1 : 0)
                        y: addBtnMouse.pressed ? 2 : (addBtnMouse.containsMouse ? -1 : 0)
                        color: addBtnMouse.containsMouse ? "#FFEB99" : "#FFE066"
                        border.width: 2
                        border.color: "#1C1B19"
                        Behavior on x { NumberAnimation { duration: addBtnMouse.pressed ? 55 : 130; easing.type: addBtnMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on y { NumberAnimation { duration: addBtnMouse.pressed ? 55 : 130; easing.type: addBtnMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Image {
                            anchors.centerIn: parent
                            width: 16
                            height: 16
                            source: Qt.resolvedUrl("../icons/plus.svg")
                            sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1)))
                            sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1)))
                            smooth: true
                        }
                        MouseArea {
                            id: addBtnMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                var t = addField.text.trim()
                                if (t.length > 0) { root.plannerRun("add-task " + root.shellQuote(t)); addField.deselect(); addField.clear() }
                            }
                        }
                    }
                }
            }
            Rectangle {
                anchors.fill: parent
                radius: 20
                color: "transparent"
                border.width: 2
                border.color: root.cBorder
                z: 50
            }
        }
    }
"""
    return head + body + compact_block() + "}\n"


def build_media_qml(tokens: dict[str, Any], spec: dict[str, Any]) -> str:
    head = root_open(
        tokens,
        spec,
        "import QtQuick.Effects\n",
        "    readonly property bool isPlaying: mprisLoader.item !== null && Boolean(mprisLoader.item.playing)\n"
        "    readonly property bool hasPlayer: mprisLoader.item !== null && Boolean(mprisLoader.item.hasPlayer)\n"
        "    readonly property bool hasTrack: hasPlayer && mprisLoader.item !== null && String(mprisLoader.item.track || \"\").length > 0\n"
        "    readonly property string trackTitle: hasTrack ? String(mprisLoader.item.track) : \"Nothing Playing\"\n"
        "    readonly property string trackArtist: hasTrack ? (String(mprisLoader.item.artist || \"\") || \"Open Spotify, Chrome, or a media player\") : \"Open Spotify, Chrome, or a media player\"\n"
        "    readonly property string mediaArtUrl: hasTrack && mprisLoader.item.artUrl ? String(mprisLoader.item.artUrl) : \"\"\n"
        "    readonly property string playerLabel: hasTrack && mprisLoader.item.playerName ? String(mprisLoader.item.playerName).toUpperCase() : \"SIDE A\"\n"
        "    readonly property real trackLength: (mprisLoader.item && mprisLoader.item.lengthMicros > 0) ? Number(mprisLoader.item.lengthMicros) : 0\n"
        "    readonly property real trackPosition: mprisLoader.item ? Number(mprisLoader.item.positionMicros || 0) : 0\n"
        "    readonly property real playProgress: trackLength > 0 ? Math.max(0, Math.min(1, trackPosition / trackLength)) : 0\n"
        "    property bool eqTick: false\n"
        "    property var waveHeights: [16, 24, 32, 22, 36, 28, 18, 30, 38, 24, 34, 20, 28, 38, 26, 18, 32, 24, 30, 16]\n"
        "    function fmtTime(us) {\n"
        "        if (!us || us <= 0) return \"0:00\"\n"
        "        var sec = Math.floor(us / 1000000)\n"
        "        var mm = Math.floor(sec / 60)\n"
        "        var ss = sec % 60\n"
        "        return mm + \":\" + (ss < 10 ? \"0\" + ss : ss)\n"
        "    }\n"
        "    function eqHeightFor(i) {\n"
        "        if (!isPlaying) return 6\n"
        "        if (i === 0) return eqTick ? 16 : 9\n"
        "        if (i === 1) return eqTick ? 9 : 15\n"
        "        return eqTick ? 13 : 8\n"
        "    }\n"
        "    Loader { id: mprisLoader; source: \"MprisBridge.qml\" }\n"
        "    Timer {\n"
        "        interval: 1000\n"
        "        running: isPlaying && trackLength > 0\n"
        "        repeat: true\n"
        "        onTriggered: { if (mprisLoader.item && mprisLoader.item.updatePosition) mprisLoader.item.updatePosition() }\n"
        "    }\n"
        "    Timer {\n"
        "        interval: 300\n"
        "        running: isPlaying\n"
        "        repeat: true\n"
        "        onTriggered: eqTick = !eqTick\n"
        "    }\n",
    )
    body = """    fullRepresentation: Item {
        implicitWidth: 498
        implicitHeight: 216
        Rectangle {
            x: 9
            y: 9
            width: 486
            height: 204
            radius: 20
            color: root.cShadow
            border.width: 0
        }
        Rectangle {
            x: 6
            y: 6
            width: 486
            height: 204
            radius: 20
            color: root.cCanvas
            border.width: 2
            border.color: root.cBorder
            clip: true
            Rectangle {
                x: 16
                y: 26
                width: 144
                height: 144
                radius: 72
                color: root.cTrack
                border.width: 1
                border.color: root.cBorder
            }
            Item {
                x: 22
                y: 32
                width: 132
                height: 132
                Rectangle {
                    x: 3
                    y: 3
                    width: 132
                    height: 132
                    radius: 66
                    color: root.cShadow
                    border.width: 0
                }
                Rectangle {
                    id: vinylDisc
                    width: 132
                    height: 132
                    radius: 66
                    color: "#1C1B19"
                    border.width: 2
                    border.color: "#1C1B19"
                    clip: true
                    NumberAnimation on rotation { from: 0; to: 360; duration: 7500; loops: Animation.Infinite; running: root.isPlaying; alwaysRunToEnd: false }
                    Rectangle { anchors.centerIn: parent; width: 114; height: 114; radius: 57; color: Qt.rgba(0, 0, 0, 0); border.width: 1; border.color: root.isDark ? "#36332D" : "#3E3A34" }
                    Rectangle { anchors.centerIn: parent; width: 92; height: 92; radius: 46; color: Qt.rgba(0, 0, 0, 0); border.width: 1; border.color: root.isDark ? "#36332D" : "#3E3A34" }
                    Rectangle { anchors.centerIn: parent; width: 70; height: 70; radius: 35; color: Qt.rgba(0, 0, 0, 0); border.width: 1; border.color: root.isDark ? "#36332D" : "#3E3A34" }
                    Canvas {
                        anchors.fill: parent
                        onPaint: {
                            var ctx = getContext("2d")
                            ctx.reset()
                            ctx.beginPath()
                            ctx.arc(width / 2, height / 2, width / 2 - 2, 0, Math.PI * 2)
                            ctx.clip()
                            ctx.fillStyle = "rgba(255, 255, 255, 0.08)"
                            ctx.save()
                            ctx.translate(width / 2, height / 2)
                            ctx.rotate(0.42)
                            ctx.fillRect(-width * 0.35, -width / 2, width * 0.22, width)
                            ctx.rotate(Math.PI)
                            ctx.fillStyle = "rgba(255, 255, 255, 0.05)"
                            ctx.fillRect(-width * 0.26, -width / 2, width * 0.14, width)
                            ctx.restore()
                        }
                        Component.onCompleted: requestPaint()
                    }
                    Rectangle {
                        anchors.centerIn: parent
                        width: 48
                        height: 48
                        radius: 24
                        color: "#CFA8F5"
                        border.width: 0
                    }
                    Item {
                        anchors.centerIn: parent
                        width: 46
                        height: 46
                        visible: root.mediaArtUrl.length > 0
                        Image {
                            id: albumArt
                            anchors.fill: parent
                            source: root.mediaArtUrl
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                            sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1)))
                            sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1)))
                            visible: false
                            layer.enabled: true
                            layer.smooth: true
                            layer.textureSize: Qt.size(Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))), Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))))
                        }
                        Rectangle {
                            id: albumMask
                            anchors.fill: parent
                            radius: width / 2
                            color: "#000000"
                            visible: false
                            layer.enabled: true
                            layer.smooth: true
                            layer.textureSize: Qt.size(Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))), Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))))
                        }
                        MultiEffect {
                            anchors.fill: parent
                            source: albumArt
                            maskSource: albumMask
                            maskEnabled: true
                            maskThresholdMin: 0.5
                            maskSpreadAtMin: 1.0
                        }
                    }
                    Rectangle {
                        anchors.centerIn: parent
                        width: 48
                        height: 48
                        radius: 24
                        color: "transparent"
                        border.width: 2
                        border.color: "#1C1B19"
                        z: 10
                    }
                    Rectangle {
                        anchors.centerIn: parent
                        width: 10
                        height: 10
                        radius: 5
                        color: "#FBF7F0"
                        border.width: 1
                        border.color: "#1C1B19"
                        z: 10
                    }
                }
            }
            Rectangle {
                x: 128
                y: 142
                width: 10
                height: 10
                radius: 5
                color: "#6E675C"
                border.width: 1
                border.color: "#1C1B19"
            }
            Item {
                id: tonearmItem
                x: 104
                y: 32
                width: 72
                height: 104
                property real tonearmAngle: root.isPlaying ? 24 : 0
                transform: Rotation { origin.x: 40; origin.y: 16; angle: tonearmItem.tonearmAngle; Behavior on angle { NumberAnimation { duration: 480; easing.type: Easing.OutCubic } } }
                Image {
                    anchors.fill: parent
                    source: Qt.resolvedUrl("../icons/tonearm.svg")
                    sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1)))
                    sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1)))
                    fillMode: Image.PreserveAspectFit
                    smooth: true
                }
            }
            Rectangle {
                x: 182
                y: 18
                width: 290
                height: 22
                color: Qt.rgba(0, 0, 0, 0)
                Rectangle {
                    width: 104
                    height: 20
                    radius: 6
                    color: "#CFA8F5"
                    border.width: 1
                    border.color: "#1C1B19"
                    Text {
                        anchors.centerIn: parent
                        text: root.isPlaying ? "NOW PLAYING" : (root.hasTrack ? "PAUSED" : "IDLE")
                        color: root.cInkOnAccent
                        font.family: root.monoFont
                        font.pixelSize: 9
                        font.weight: Font.Bold
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }
                }
                Text {
                    x: 112
                    anchors.verticalCenter: parent.verticalCenter
                    text: root.playerLabel
                    color: root.cInkMuted
                    font.family: root.monoFont
                    font.pixelSize: 10
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Row {
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 3
                    Repeater {
                        model: 3
                        Rectangle {
                            required property int index
                            width: 5
                            property int barH: root.eqHeightFor(index)
                            height: root.isPlaying ? barH : Math.max(3, Math.round(20 * 0.28))
                            y: 20 - height
                            radius: 2
                            color: index === 0 ? "#63E6BE" : (index === 1 ? "#FFE066" : "#FF9E8A")
                            border.width: 1
                            border.color: "#1C1B19"
                            Behavior on height { NumberAnimation { duration: 280; easing.type: Easing.OutCubic } }
                        }
                    }
                }
            }
            Text {
                x: 182
                y: 46
                width: 290
                elide: Text.ElideRight
                text: root.trackTitle
                color: root.cInk
                font.family: root.uiFont
                font.pixelSize: 16
                font.weight: Font.Bold
                font.hintingPreference: Font.PreferDefaultHinting
                renderType: Text.NativeRendering
            }
            Text {
                x: 182
                y: 68
                width: 290
                elide: Text.ElideRight
                text: root.trackArtist
                color: root.cInkMuted
                font.family: root.uiFont
                font.pixelSize: 12
                font.weight: Font.DemiBold
                font.hintingPreference: Font.PreferDefaultHinting
                renderType: Text.NativeRendering
            }
            Item {
                x: 182
                y: 92
                width: 290
                height: 44
                Row {
                    anchors.centerIn: parent
                    spacing: 3
                    Repeater {
                        model: 20
                        Rectangle {
                            required property int index
                            width: 11
                            height: root.waveHeights[index]
                            anchors.verticalCenter: parent.verticalCenter
                            radius: 3
                            color: (index + 1) / 20 <= root.playProgress + 0.001 && root.trackLength > 0 ? "#FF9E8A" : root.cTrack
                            border.width: 1
                            border.color: (index + 1) / 20 <= root.playProgress + 0.001 && root.trackLength > 0 ? "#1C1B19" : root.cBorder
                        }
                    }
                }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: function(mouse) { if (root.trackLength <= 0) return; if (mprisLoader.item && mprisLoader.item.seekToFraction) mprisLoader.item.seekToFraction(mouse.x / width) }
                }
            }
            Text {
                x: 182
                y: 138
                text: root.fmtTime(root.trackPosition)
                color: root.cInkMuted
                font.family: root.monoFont
                font.pixelSize: 10
                font.weight: Font.Bold
                font.hintingPreference: Font.PreferDefaultHinting
                renderType: Text.NativeRendering
            }
            Text {
                anchors.right: parent.right
                anchors.rightMargin: 14
                y: 138
                text: root.fmtTime(root.trackLength)
                color: root.cInkMuted
                font.family: root.monoFont
                font.pixelSize: 10
                font.weight: Font.Bold
                font.hintingPreference: Font.PreferDefaultHinting
                renderType: Text.NativeRendering
            }
            Row {
                x: 182
                y: 158
                spacing: 10
                Item {
                    width: 36
                    height: 36
                    Rectangle { x: 2; y: 2; width: 34; height: 34; radius: 8; color: root.cShadow; border.width: 0 }
                    Rectangle {
                        id: prevFace
                        width: 34
                        height: 34
                        radius: 8
                        x: prevMouse.pressed ? 2 : (prevMouse.containsMouse ? -1 : 0)
                        y: prevMouse.pressed ? 2 : (prevMouse.containsMouse ? -1 : 0)
                        color: prevMouse.containsMouse ? root.cHoverNeutral : root.cCard
                        border.width: 2
                        border.color: root.cBorder
                        Behavior on x { NumberAnimation { duration: prevMouse.pressed ? 55 : 130; easing.type: prevMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on y { NumberAnimation { duration: prevMouse.pressed ? 55 : 130; easing.type: prevMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                        Image { anchors.centerIn: parent; width: 18; height: 18; source: Qt.resolvedUrl(root.isDark ? "../icons/prev-chalk.svg" : "../icons/prev.svg"); sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))); sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))); smooth: true }
                        MouseArea { id: prevMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (mprisLoader.item && mprisLoader.item.previous) mprisLoader.item.previous() }
                    }
                }
                Item {
                    width: 72
                    height: 36
                    Rectangle { x: 2; y: 2; width: 66; height: 34; radius: 10; color: root.cShadow; border.width: 0 }
                    Rectangle {
                        id: playFace
                        width: 66
                        height: 34
                        radius: 10
                        x: playMouse.pressed ? 2 : (playMouse.containsMouse ? -1 : 0)
                        y: playMouse.pressed ? 2 : (playMouse.containsMouse ? -1 : 0)
                        color: playMouse.containsMouse ? "#FFEB99" : "#FFE066"
                        border.width: 2
                        border.color: "#1C1B19"
                        Behavior on x { NumberAnimation { duration: playMouse.pressed ? 55 : 130; easing.type: playMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on y { NumberAnimation { duration: playMouse.pressed ? 55 : 130; easing.type: playMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                        Image { anchors.centerIn: parent; width: 20; height: 20; source: Qt.resolvedUrl(root.isPlaying ? "../icons/pause.svg" : "../icons/play.svg"); sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))); sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))); smooth: true }
                        MouseArea { id: playMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (mprisLoader.item && mprisLoader.item.playPause) mprisLoader.item.playPause() }
                    }
                }
                Item {
                    width: 36
                    height: 36
                    Rectangle { x: 2; y: 2; width: 34; height: 34; radius: 8; color: root.cShadow; border.width: 0 }
                    Rectangle {
                        id: nextFace
                        width: 34
                        height: 34
                        radius: 8
                        x: nextMouse.pressed ? 2 : (nextMouse.containsMouse ? -1 : 0)
                        y: nextMouse.pressed ? 2 : (nextMouse.containsMouse ? -1 : 0)
                        color: nextMouse.containsMouse ? root.cHoverNeutral : root.cCard
                        border.width: 2
                        border.color: root.cBorder
                        Behavior on x { NumberAnimation { duration: nextMouse.pressed ? 55 : 130; easing.type: nextMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on y { NumberAnimation { duration: nextMouse.pressed ? 55 : 130; easing.type: nextMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                        Image { anchors.centerIn: parent; width: 18; height: 18; source: Qt.resolvedUrl(root.isDark ? "../icons/next-chalk.svg" : "../icons/next.svg"); sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1))); sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1))); smooth: true }
                        MouseArea { id: nextMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (mprisLoader.item && mprisLoader.item.next) mprisLoader.item.next() }
                    }
                }
            }
            Rectangle {
                anchors.fill: parent
                radius: 20
                color: "transparent"
                border.width: 2
                border.color: root.cBorder
                z: 50
            }
        }
    }
"""
    return head + body + compact_block() + "}\n"


def build_timer_qml(tokens: dict[str, Any], spec: dict[str, Any]) -> str:
    head = root_open(
        tokens,
        spec,
        "import org.kde.plasma.plasma5support as Plasma5Support\n",
        "    property string benchMode: \"SW\"\n"
        "    property bool swRunning: false\n"
        "    property bool timerRunning: false\n"
        "    property real swBaseMs: 0\n"
        "    property real swStartMs: 0\n"
        "    property real timerBaseMs: 1500000\n"
        "    property real timerStartMs: 0\n"
        "    property real nowMs: Date.now()\n"
        "    property var lapItems: []\n"
        "    property int statePresetMin: 25\n"
        "    property real pendingUntil: 0\n"
        "    property real lastClaimMs: 0\n"
        "    readonly property bool isSw: benchMode === \"SW\"\n"
        "    readonly property real swElapsedMs: swRunning ? (swBaseMs + Math.max(0, nowMs - swStartMs)) : swBaseMs\n"
        "    readonly property real timerRemainingMs: timerRunning ? Math.max(0, timerBaseMs - (nowMs - timerStartMs)) : timerBaseMs\n"
        "    readonly property string timerStateScript: (function() { var s = Qt.resolvedUrl(\"../scripts/slab_timer_state.py\").toString(); if (s.indexOf(\"file://\") === 0) s = s.substring(7); try { return decodeURIComponent(s) } catch (e) { return s } })()\n"
        "    function stateCmd(rest) {\n"
        "        var base = \"python3 \" + shellQuote2(timerStateScript) + \" \" + rest\n"
        "        var xdgPath = \"${XDG_DATA_HOME:-$HOME/.local/share}/slab-light/scripts/slab_timer_state.py\"\n"
        "        var xdg = \"python3 \\\"\" + xdgPath + \"\\\" \" + rest\n"
        "        return \"(test -f \\\"\" + xdgPath + \"\\\" && \" + xdg + \") || \" + base\n"
        "    }\n"
        "    function pushCmd(rest) {\n"
        "        pendingUntil = Date.now() + 1200\n"
        "        timerStateDs.connectSource(stateCmd(rest))\n"
        "    }\n"
        "    function pollState() { timerStateDs.connectSource(stateCmd(\"get\")) }\n"
        "    function claimTimerEnd(endMs) {\n"
        "        if (endMs <= 0 || endMs === lastClaimMs) return\n"
        "        lastClaimMs = endMs\n"
        "        claimDs.connectSource(stateCmd(\"mark-notified \" + endMs))\n"
        "    }\n"
        "    function applyState(obj) {\n"
        "        if (!obj || obj.ok === false) return\n"
        "        if (Date.now() < pendingUntil) { if (Number(obj.due_end_ms || 0) > 0) claimTimerEnd(Number(obj.due_end_ms)); return }\n"
        "        var mode = String(obj.mode || \"stopwatch\")\n"
        "        benchMode = mode === \"timer\" ? \"TMR\" : \"SW\"\n"
        "        statePresetMin = Number(obj.timer_preset_min || 25)\n"
        "        var running = Boolean(obj.running)\n"
        "        if (mode === \"stopwatch\") {\n"
        "            swBaseMs = Number(obj.sw_elapsed_ms || 0)\n"
        "            swRunning = running\n"
        "            swStartMs = running ? Date.now() : 0\n"
        "            timerRunning = false\n"
        "            timerBaseMs = Number(obj.timer_live_remaining_sec || 0) * 1000\n"
        "            var laps = []\n"
        "            var raw = obj.sw_laps || []\n"
        "            for (var i = 0; i < raw.length; i++) laps.push({ timeMs: Number(raw[i].total || 0), deltaMs: Number(raw[i].split || 0) })\n"
        "            lapItems = laps\n"
        "        } else {\n"
        "            swRunning = false\n"
        "            timerBaseMs = Number(obj.timer_live_remaining_sec || 0) * 1000\n"
        "            timerRunning = running\n"
        "            timerStartMs = running ? Date.now() : 0\n"
        "        }\n"
        "        if (Number(obj.due_end_ms || 0) > 0) claimTimerEnd(Number(obj.due_end_ms))\n"
        "        nowMs = Date.now()\n"
        "    }\n"
        "    function pad2(v) { return v < 10 ? \"0\" + v : \"\" + v }\n"
        "    function fmtMain(ms) {\n"
        "        var totalSec = Math.floor(ms / 1000)\n"
        "        var h = Math.floor(totalSec / 3600)\n"
        "        var m = Math.floor((totalSec % 3600) / 60)\n"
        "        var s = totalSec % 60\n"
        "        if (h >= 1) return h + \":\" + pad2(m) + \":\" + pad2(s)\n"
        "        return pad2(m) + \":\" + pad2(s)\n"
        "    }\n"
        "    function fmtTenths(ms) { return \".\" + Math.floor((ms % 1000) / 100) }\n"
        "    function fmtLap(ms) { return fmtMain(ms) + fmtTenths(ms) }\n"
        "    function segFilled() {\n"
        "        if (isSw) { if (swElapsedMs <= 0) return 0; return Math.min(12, Math.floor((swElapsedMs % 60000) / 5000) + 1) }\n"
        "        if (timerBaseMs <= 0) return 0\n"
        "        return Math.round((timerRemainingMs / timerBaseMs) * 12)\n"
        "    }\n"
        "    function toggleRun() {\n"
        "        if (isSw) {\n"
        "            if (swRunning) { pushCmd(\"pause-sw\"); swBaseMs = swElapsedMs; swRunning = false } else { pushCmd(\"start-sw\"); swStartMs = Date.now(); swRunning = true }\n"
        "        } else {\n"
        "            if (timerRunning) { pushCmd(\"pause-tmr\"); timerBaseMs = timerRemainingMs; timerRunning = false } else { if (timerBaseMs <= 0) timerBaseMs = Number(statePresetMin || 25) * 60000; pushCmd(\"start-tmr\"); timerStartMs = Date.now(); timerRunning = true }\n"
        "        }\n"
        "        nowMs = Date.now()\n"
        "    }\n"
        "    function resetBench() {\n"
        "        if (isSw) { pushCmd(\"reset-sw\"); swRunning = false; swBaseMs = 0; lapItems = [] } else { pushCmd(\"reset-tmr\"); timerRunning = false; timerBaseMs = Number(statePresetMin || 25) * 60000 }\n"
        "        nowMs = Date.now()\n"
        "    }\n"
        "    function addLap() {\n"
        "        if (!swRunning) return\n"
        "        var elapsed = swElapsedMs\n"
        "        var prev = lapItems.length > 0 ? Number(lapItems[lapItems.length - 1].timeMs) : 0\n"
        "        var copy = lapItems.slice()\n"
        "        copy.push({ timeMs: elapsed, deltaMs: elapsed - prev })\n"
        "        lapItems = copy\n"
        "        pushCmd(\"lap-sw\")\n"
        "    }\n"
        "    function setPreset(mins) {\n"
        "        statePresetMin = mins\n"
        "        pushCmd(\"set-preset \" + mins)\n"
        "        timerRunning = false\n"
        "        timerBaseMs = mins * 60000\n"
        "        nowMs = Date.now()\n"
        "    }\n"
        "    Component.onCompleted: pollState()\n"
        "    Timer {\n"
        "        interval: (swRunning || timerRunning) ? 2000 : 15000\n"
        "        running: true\n"
        "        repeat: true\n"
        "        onTriggered: pollState()\n"
        "    }\n"
        "    Timer {\n"
        "        id: benchTick\n"
        "        interval: swRunning ? 100 : 500\n"
        "        running: swRunning || timerRunning\n"
        "        repeat: true\n"
        "        onTriggered: {\n"
        "            nowMs = Date.now()\n"
        "            if (!isSw && timerRunning && timerRemainingMs <= 0) pollState()\n"
        "        }\n"
        "    }\n"
        + shell_quote_fn().replace("shellQuote", "shellQuote2")
        + "    Plasma5Support.DataSource {\n"
        "        id: timerStateDs\n"
        "        engine: \"executable\"\n"
        "        connectedSources: []\n"
        "        onNewData: function(sourceName, data) {\n"
        "            var out = (data && data[\"stdout\"]) ? String(data[\"stdout\"]).trim() : \"\"\n"
        "            disconnectSource(sourceName)\n"
        "            if (out.length === 0) return\n"
        "            try { applyState(JSON.parse(out)) } catch (e) {}\n"
        "        }\n"
        "    }\n"
        "    Plasma5Support.DataSource {\n"
        "        id: claimDs\n"
        "        engine: \"executable\"\n"
        "        connectedSources: []\n"
        "        onNewData: function(sourceName, data) {\n"
        "            var out = (data && data[\"stdout\"]) ? String(data[\"stdout\"]).trim() : \"\"\n"
        "            disconnectSource(sourceName)\n"
        "            if (out.length === 0) return\n"
        "            try {\n"
        "                var obj = JSON.parse(out)\n"
        "                if (obj && obj.claimed) cmdRunner.connectSource(\"notify-send \" + shellQuote2(\"Slab Focus Timer\") + \" \" + shellQuote2(\"Focus session complete\"))\n"
        "            } catch (e) {}\n"
        "        }\n"
        "    }\n"
        "    Plasma5Support.DataSource {\n"
        "        id: cmdRunner\n"
        "        engine: \"executable\"\n"
        "        connectedSources: []\n"
        "        onNewData: function(sourceName, data) { disconnectSource(sourceName) }\n"
        "    }\n",
    )
    body = """    fullRepresentation: Item {
        implicitWidth: 262
        implicitHeight: 238
        Rectangle {
            x: 9
            y: 9
            width: 250
            height: 226
            radius: 20
            color: root.cShadow
            border.width: 0
        }
        Rectangle {
            x: 6
            y: 6
            width: 250
            height: 226
            radius: 20
            color: root.cCanvas
            border.width: 2
            border.color: root.cBorder
            clip: true
            Rectangle {
                x: 2
                y: 2
                width: parent.width - 4
                height: 40
                topLeftRadius: 18
                topRightRadius: 18
                bottomLeftRadius: 0
                bottomRightRadius: 0
                color: "#FFC078"
            }
            Rectangle {
                x: 2
                y: 42
                width: parent.width - 4
                height: 2
                color: "#1C1B19"
            }
            Image {
                x: 14
                y: 13
                width: 16
                height: 16
                source: Qt.resolvedUrl("../icons/timer.svg")
                sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1)))
                sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1)))
                smooth: true
            }
            Text {
                x: 36
                y: 14
                text: root.isSw ? "STOPWATCH" : "FOCUS TIMER"
                color: root.cInkOnAccent
                font.family: root.monoFont
                font.pixelSize: 10
                font.weight: Font.Bold
                font.hintingPreference: Font.PreferDefaultHinting
                renderType: Text.NativeRendering
            }
            Row {
                anchors.right: parent.right
                anchors.rightMargin: 12
                y: 10
                Rectangle {
                    width: 62
                    height: 22
                    radius: 7
                    color: Qt.rgba(0, 0, 0, 0)
                    border.width: 1
                    border.color: "#1C1B19"
                    Row {
                        anchors.fill: parent
                        anchors.margins: 2
                        Rectangle {
                            width: 29
                            height: 18
                            radius: 5
                            color: root.isSw ? "#1C1B19" : Qt.rgba(0, 0, 0, 0)
                            Text {
                                anchors.centerIn: parent
                                text: "SW"
                                color: root.isSw ? "#FFE066" : root.cInkOnAccent
                                font.family: root.monoFont
                                font.pixelSize: 9
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { root.benchMode = "SW"; root.pushCmd("set-mode stopwatch"); root.nowMs = Date.now() } }
                        }
                        Rectangle {
                            width: 29
                            height: 18
                            radius: 5
                            color: root.isSw ? Qt.rgba(0, 0, 0, 0) : "#1C1B19"
                            Text {
                                anchors.centerIn: parent
                                text: "TMR"
                                color: root.isSw ? root.cInkOnAccent : "#FFE066"
                                font.family: root.monoFont
                                font.pixelSize: 9
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { root.benchMode = "TMR"; root.pushCmd("set-mode timer"); root.nowMs = Date.now() } }
                        }
                    }
                }
            }
            Rectangle {
                x: 14
                y: 54
                width: 222
                height: 86
                radius: 12
                color: root.cCard
                border.width: 2
                border.color: lcdMouse.containsMouse ? "#FFC078" : root.cBorder
                Rectangle {
                    width: parent.width
                    height: 10
                    color: Qt.rgba(1, 1, 1, 0.06)
                }
                Rectangle {
                    x: 12
                    y: 10
                    width: 8
                    height: 8
                    radius: 4
                    color: (root.swRunning || root.timerRunning) ? "#63E6BE" : root.cInkMuted
                    border.width: 1
                    border.color: "#1C1B19"
                    opacity: (root.swRunning || root.timerRunning) ? 1.0 : 0.7
                    Behavior on opacity { NumberAnimation { duration: 480; easing.type: Easing.OutCubic } }
                }
                Text {
                    x: 26
                    y: 8
                    text: root.isSw ? (root.swRunning ? "RUNNING" : (root.swElapsedMs > 0 ? "PAUSED" : "READY")) : (root.timerRunning ? "FOCUS" : (root.timerRemainingMs <= 0 ? "DONE" : "READY"))
                    color: root.cInkMuted
                    font.family: root.monoFont
                    font.pixelSize: 9
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Text {
                    anchors.right: parent.right
                    anchors.rightMargin: 12
                    y: 8
                    text: root.isSw ? "60S SWEEP" : (root.timerRunning ? ("" + Math.round(root.timerRemainingMs / 60000) + "M SESSION") : "TAP DISPLAY")
                    color: root.cInkMuted
                    font.family: root.monoFont
                    font.pixelSize: 9
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Row {
                    x: 12
                    y: 24
                    spacing: 2
                    Text {
                        text: root.isSw ? root.fmtMain(root.swElapsedMs) : root.fmtMain(root.timerRemainingMs)
                        color: root.cInk
                        font.family: root.monoFont
                        font.pixelSize: 36
                        font.weight: Font.Bold
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }
                    Text {
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: 5
                        visible: root.isSw
                        text: root.fmtTenths(root.swElapsedMs)
                        color: root.isDark ? "#FFC078" : "#C94C18"
                        font.family: root.monoFont
                        font.pixelSize: 19
                        font.weight: Font.Bold
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }
                }
                RowLayout {
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.leftMargin: 10
                    anchors.rightMargin: 10
                    y: 68
                    spacing: 3
                    Repeater {
                        model: 12
                        Rectangle {
                            required property int index
                            Layout.fillWidth: true
                            Layout.preferredHeight: 7
                            radius: 2
                            color: index < root.segFilled() ? (root.isSw ? (root.swRunning ? "#63E6BE" : "#FFC078") : (root.timerRunning ? "#FFE066" : "#8DB4FF")) : root.cTrack
                            border.width: 1
                            border.color: root.cInnerBorder
                        }
                    }
                }
                MouseArea {
                    id: lcdMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.toggleRun()
                }
            }
            Item {
                x: 14
                y: 148
                width: 222
                height: 28
                Rectangle {
                    anchors.fill: parent
                    visible: root.isSw
                    radius: 8
                    color: root.cTrack
                    border.width: 1
                    border.color: root.cBorder
                    Row {
                        anchors.fill: parent
                        anchors.margins: 4
                        spacing: 8
                        Rectangle {
                            width: 34
                            height: 18
                            radius: 6
                            color: root.lapItems.length > 0 ? "#FFE066" : root.cCard
                            border.width: 1
                            border.color: "#1C1B19"
                            Text {
                                anchors.centerIn: parent
                                text: root.lapItems.length > 0 ? ("L" + root.lapItems.length) : "L0"
                                color: root.lapItems.length > 0 ? root.cInkOnAccent : root.cInkMuted
                                font.family: root.monoFont
                                font.pixelSize: 9
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                        }
                        Text {
                            anchors.verticalCenter: parent.verticalCenter
                            text: root.lapItems.length > 0 ? root.fmtLap(Number(root.lapItems[root.lapItems.length - 1].timeMs)) : (root.swRunning ? "PRESS LAP" : "NO LAPS YET")
                            color: root.cInk
                            font.family: root.monoFont
                            font.pixelSize: 11
                            font.weight: Font.Bold
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                        }
                    }
                    Text {
                        anchors.right: parent.right
                        anchors.rightMargin: 10
                        anchors.verticalCenter: parent.verticalCenter
                        text: root.lapItems.length > 0 ? ("+" + (Number(root.lapItems[root.lapItems.length - 1].deltaMs) / 1000).toFixed(1) + "s") : "--"
                        color: root.cInkMuted
                        font.family: root.monoFont
                        font.pixelSize: 10
                        font.weight: Font.Bold
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }
                }
                Row {
                    anchors.fill: parent
                    visible: !root.isSw
                    spacing: 8
                    Repeater {
                        model: [5, 15, 25]
                        Rectangle {
                            required property int modelData
                            width: 68
                            height: 28
                            radius: 8
                            color: root.statePresetMin === modelData ? "#8DB4FF" : root.cCard
                            border.width: 1
                            border.color: root.statePresetMin === modelData ? "#1C1B19" : root.cBorder
                            Text {
                                anchors.centerIn: parent
                                text: modelData + "m"
                                color: root.statePresetMin === modelData ? root.cInkOnAccent : root.cInk
                                font.family: root.monoFont
                                font.pixelSize: 11
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.setPreset(modelData) }
                        }
                    }
                }
            }
            Item {
                x: 14
                y: 184
                width: 222
                height: 36
                Rectangle {
                    x: 2
                    y: 2
                    width: 142
                    height: 34
                    radius: 9
                    color: root.cShadow
                    border.width: 0
                }
                Rectangle {
                    id: mainBtn
                    width: 142
                    height: 34
                    radius: 9
                    x: mainMouse.pressed ? 2 : (mainMouse.containsMouse ? -1 : 0)
                    y: mainMouse.pressed ? 2 : (mainMouse.containsMouse ? -1 : 0)
                    color: (root.swRunning || root.timerRunning) ? (mainMouse.containsMouse ? "#FFEB99" : "#FFE066") : (mainMouse.containsMouse ? "#9EF0D6" : "#63E6BE")
                    border.width: 2
                    border.color: "#1C1B19"
                    Behavior on x { NumberAnimation { duration: mainMouse.pressed ? 55 : 130; easing.type: mainMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                    Behavior on y { NumberAnimation { duration: mainMouse.pressed ? 55 : 130; easing.type: mainMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                    Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                    Text {
                        anchors.centerIn: parent
                        text: (root.swRunning || root.timerRunning) ? "PAUSE" : "START"
                        color: root.cInkOnAccent
                        font.family: root.monoFont
                        font.pixelSize: 12
                        font.weight: Font.Bold
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }
                    MouseArea {
                        id: mainMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.toggleRun()
                    }
                }
                Item {
                    x: 154
                    width: 68
                    height: 36
                    Rectangle {
                        x: 2
                        y: 2
                        width: 64
                        height: 34
                        radius: 9
                        color: root.cShadow
                        border.width: 0
                    }
                    Rectangle {
                        id: subBtn
                        width: 64
                        height: 34
                        radius: 9
                        x: subMouse.pressed ? 2 : (subMouse.containsMouse ? -1 : 0)
                        y: subMouse.pressed ? 2 : (subMouse.containsMouse ? -1 : 0)
                        color: root.isSw && root.swRunning ? (subMouse.containsMouse ? "#B8D4FF" : "#8DB4FF") : (subMouse.containsMouse ? root.cHoverNeutral : root.cCard)
                        border.width: 2
                        border.color: root.isSw && root.swRunning ? "#1C1B19" : root.cBorder
                        Behavior on x { NumberAnimation { duration: subMouse.pressed ? 55 : 130; easing.type: subMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on y { NumberAnimation { duration: subMouse.pressed ? 55 : 130; easing.type: subMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                        Text {
                            anchors.centerIn: parent
                            text: root.isSw && root.swRunning ? "LAP" : "RST"
                            color: root.isSw && root.swRunning ? root.cInkOnAccent : root.cInk
                            font.family: root.monoFont
                            font.pixelSize: 12
                            font.weight: Font.Bold
                            font.hintingPreference: Font.PreferDefaultHinting
                            renderType: Text.NativeRendering
                        }
                        MouseArea {
                            id: subMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: { if (root.isSw && root.swRunning) root.addLap(); else root.resetBench() }
                        }
                    }
                }
            }
            Rectangle {
                anchors.fill: parent
                radius: 20
                color: "transparent"
                border.width: 2
                border.color: root.cBorder
                z: 50
            }
        }
    }
"""
    return head + body + compact_block() + "}\n"




def tonearm_svg() -> bytes:
    return b'<?xml version="1.0" encoding="UTF-8"?>\n<svg version="1.1" width="72" height="104" viewBox="0 0 72 104" shape-rendering="geometricPrecision">\n  <rect x="98" y="4" width="14" height="16" fill="#1C1B19" stroke="#1C1B19" stroke-width="1"/>\n  <rect x="32" y="0" width="16" height="10" fill="#6E675C" stroke="#1C1B19" stroke-width="1"/>\n  <rect x="38" y="16" width="4" height="52" fill="#6E675C" stroke="#1C1B19" stroke-width="1"/>\n  <rect x="38" y="68" width="4" height="24" fill="#6E675C" stroke="#1C1B19" stroke-width="1" transform="rotate(31 40 68)"/>\n  <g transform="translate(28 89) rotate(31)"><rect x="-5" y="-7" width="10" height="18" fill="#FFE066" stroke="#1C1B19" stroke-width="2"/></g>\n  <circle cx="40" cy="16" r="10" fill="none" stroke="#1C1B19" stroke-width="1"/>\n  <circle cx="40" cy="16" r="8" fill="#FFE066" stroke="#1C1B19" stroke-width="2"/>\n  <circle cx="40" cy="16" r="3" fill="#1C1B19"/>\n</svg>\n'

WIDGET_SPECS: list[dict[str, Any]] = [
    {
        "id": "org.kde.slab.widget.clock",
        "name": "Slab Split-Flap Clock",
        "description": "Frameless Neo-Brutalist split-flap clock and coral tear-off calendar",
        "category": "Clock",
        "theme_icon": "clock",
        "width": 400,
        "height": 128,
        "entries": [("use24Hour", "Bool", "true")],
        "icons": {"compact.svg": ("Clock01Icon", 24)},
        "scripts": [],
        "builder": "clock",
    },
    {
        "id": "org.kde.slab.widget.notes",
        "name": "Slab Desk Notepad",
        "description": "Spiral-bound mint desk pad synced with the Slab planner tasks",
        "category": "Office",
        "theme_icon": "text-editor",
        "width": 274,
        "height": 412,
        "entries": [("scratchNote", "String", "")],
        "icons": {
            "compact.svg": ("Note01Icon", 24),
            "check.svg": ("Tick02Icon", 16),
            "plus.svg": ("PlusSignIcon", 18),
            "close.svg": ("Cancel01Icon", 16),
        },
        "scripts": ["slab_planner.py"],
        "builder": "notes",
    },
    {
        "id": "org.kde.slab.widget.media",
        "name": "Slab Vinyl Turntable",
        "description": "Spinning vinyl turntable deck with tonearm, waveform and transport",
        "category": "Multimedia",
        "theme_icon": "multimedia-player",
        "width": 498,
        "height": 216,
        "entries": [("showEqualizer", "Bool", "true")],
        "icons": {
            "compact.svg": ("DiscIcon", 24),
            "prev.svg": ("PreviousIcon", 18),
            "play.svg": ("PlayIcon", 18),
            "pause.svg": ("PauseIcon", 18),
            "next.svg": ("NextIcon", 18),
        },
        "scripts": [],
        "builder": "media",
    },
    {
        "id": "org.kde.slab.widget.timer",
        "name": "Slab Bench Stopwatch",
        "description": "Braun-inspired stopwatch and focus timer bench card",
        "category": "Utilities",
        "theme_icon": "timer",
        "width": 262,
        "height": 238,
        "entries": [("activeMinutes", "Int", "25"), ("timerMode", "String", "SW")],
        "icons": {
            "compact.svg": ("Timer02Icon", 24),
            "timer.svg": ("Timer02Icon", 18),
        },
        "scripts": ["slab_timer_state.py"],
        "builder": "timer",
    },
]


def build_all_widgets(tokens: dict[str, Any], root: Path) -> list[Path]:
    from build_dashboard import build_mpris_bridge_qml as hub_mpris_bridge

    builders = {
        "clock": build_clock_qml,
        "notes": build_notes_qml,
        "media": build_media_qml,
        "timer": build_timer_qml,
    }
    c = tokens["colors"]
    stale_weather = root / "dist" / "plasmoids" / "org.kde.slab.widget.weather"
    if stale_weather.exists():
        shutil.rmtree(stale_weather)
    stale_sticker = root / "dist" / "plasmoids" / "org.kde.slab.widget.sticker"
    if stale_sticker.exists():
        shutil.rmtree(stale_sticker)
    written: list[Path] = []
    for spec in WIDGET_SPECS:
        spec = dict(spec)
        spec["category"] = str(spec["category"]).strip()
        base = root / "dist" / "plasmoids" / spec["id"]
        main_qml = builders[spec["builder"]](tokens, spec)
        files = {
            base / "metadata.json": build_metadata_json(tokens, spec),
            base / "contents" / "config" / "main.xml": build_main_xml(spec["entries"]),
            base / "contents" / "config" / "config.qml": build_config_qml(spec["name"]),
            base / "contents" / "ui" / "configGeneral.qml": build_config_general_qml(spec),
            base / "contents" / "ui" / "main.qml": main_qml,
        }
        if spec["builder"] == "media":
            bridge = hub_mpris_bridge().replace(
                '    property string artist:',
                '    property string playerName: hasPlayer ? String(model.currentPlayer.name || model.currentPlayer.serviceName || "") : ""\n    property string artist:',
                1,
            )
            media_helpers = (
                "    Timer {\n"
                "        id: seekRefreshTimer\n"
                "        interval: 250\n"
                "        repeat: false\n"
                "        onTriggered: bridge.updatePosition()\n"
                "    }\n\n"
                "    function updatePosition() {\n"
                "        if (model.currentPlayer && model.currentPlayer.updatePosition) {\n"
                "            model.currentPlayer.updatePosition()\n"
                "        }\n"
                "    }\n\n"
                "    function seekToFraction(frac) {\n"
                "        var clamped = Math.max(0, Math.min(1, Number(frac) || 0))\n"
                "        seekRatio(clamped)\n"
                "        seekRefreshTimer.restart()\n"
                "    }\n"
                "}\n"
            )
            bridge_idx = bridge.rfind("}\n")
            if bridge_idx != -1:
                bridge = bridge[:bridge_idx] + media_helpers
            files[base / "contents" / "ui" / "MprisBridge.qml"] = bridge
        for path, content in files.items():
            write_text(path, content)
            written.append(path)
        for helper_name in spec["scripts"]:
            h_src = root / "scripts" / helper_name
            h_dst = base / "contents" / "scripts" / helper_name
            h_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(h_src, h_dst)
            h_dst.chmod(0o755)
            written.append(h_dst)
        icons_dir = base / "contents" / "icons"
        icons_dir.mkdir(parents=True, exist_ok=True)
        for fname, (icon_name, px_sz) in spec["icons"].items():
            ip = icons_dir / fname
            ip.write_bytes(render_hugeicon_svg(icon_name, size=int(px_sz), stroke=c["ink"], stroke_width=2.0))
            written.append(ip)
        if spec["builder"] == "notes":
            chalk_col = tokens.get("dark", {}).get("ink_primary", "#F4EFE6")
            cp = icons_dir / "close-chalk.svg"
            cp.write_bytes(render_hugeicon_svg("Cancel01Icon", size=16, stroke=chalk_col, stroke_width=2.0))
            written.append(cp)
        if spec["builder"] == "media":
            chalk_col = tokens.get("dark", {}).get("ink_primary", "#F4EFE6")
            for chalk_name, chalk_icon in (("prev-chalk.svg", "PreviousIcon"), ("next-chalk.svg", "NextIcon")):
                cp = icons_dir / chalk_name
                cp.write_bytes(render_hugeicon_svg(chalk_icon, size=18, stroke=chalk_col, stroke_width=2.0))
                written.append(cp)
            tp = icons_dir / "tonearm.svg"
            tp.write_bytes(tonearm_svg())
            written.append(tp)
    return written
