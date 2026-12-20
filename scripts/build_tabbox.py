#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def build_metadata_json(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    payload = {
        "KPackageStructure": "KWin/WindowSwitcher",
        "KPlugin": {
            "Authors": [{"Email": m["author_email"], "Name": m["author_name"]}],
            "Category": "Window Switchers",
            "Description": "Slab Light Swiss Neo-Brutalist Alt+Tab Window Switcher for KDE Plasma 6",
            "Icon": "preferences-system-windows-switcher",
            "Id": m["slug"],
            "License": m["license_code"],
            "Name": m["display_name"],
            "Version": m["version"],
            "Website": m["repo_url"],
        },
        "X-Plasma-API-Minimum-Version": "6.0",
    }
    return json.dumps(payload, indent=2) + "\n"


def build_main_qml(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    t = tokens["typography"]
    rad = tokens["radii"]
    ui_font = t["ui_font"]
    mono_font = t["mono_font"]
    r_popup = rad["radius_popup"]
    r_card = rad["radius_card"]
    r_ctrl = rad["radius_control"]
    return f"""import QtQuick
import QtQuick.Layouts
import org.kde.plasma.core as PlasmaCore
import org.kde.kwin as KWin
import org.kde.kirigami as Kirigami

KWin.TabBoxSwitcher {{
    id: tabBox

    Instantiator {{
        active: tabBox.visible
        delegate: PlasmaCore.Dialog {{
            location: PlasmaCore.Types.Floating
            backgroundHints: PlasmaCore.Dialog.NoBackground
            visible: true
            flags: Qt.ToolTip | Qt.X11BypassWindowManagerHint
            x: tabBox.screenGeometry.x + Math.round((tabBox.screenGeometry.width - dialogMainItem.width) * 0.5)
            y: tabBox.screenGeometry.y + Math.round((tabBox.screenGeometry.height - dialogMainItem.height) * 0.5)

            mainItem: FocusScope {{
                id: dialogMainItem
                focus: true

                readonly property int cardW: 224
                readonly property int cardH: 186
                readonly property int cols: Math.max(1, Math.min(grid.count, 4))
                readonly property int rows: Math.max(1, Math.ceil(grid.count / cols))
                readonly property int innerW: cols * cardW + 24
                readonly property int innerH: rows * cardH + 56

                width: innerW + 10
                height: innerH + 10

                Kirigami.ShadowedRectangle {{
                    x: 5
                    y: 5
                    width: dialogMainItem.innerW
                    height: dialogMainItem.innerH
                    radius: {r_popup}
                    color: "{c['ink']}"
                    shadow.size: 0
                }}

                Kirigami.ShadowedRectangle {{
                    x: 0
                    y: 0
                    width: dialogMainItem.innerW
                    height: dialogMainItem.innerH
                    radius: {r_popup}
                    color: "{c['canvas']}"
                    border.color: "{c['ink']}"
                    border.width: 2
                    shadow.size: 0

                    ColumnLayout {{
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 8

                        RowLayout {{
                            Layout.fillWidth: true
                            Text {{
                                text: "SWITCH WINDOW"
                                color: "{c['ink']}"
                                font.family: "{mono_font}"
                                font.pixelSize: 10
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}
                            Item {{ Layout.fillWidth: true }}
                            Text {{
                                text: (grid.currentIndex + 1) + " / " + grid.count
                                color: "{c['ink_inactive']}"
                                font.family: "{mono_font}"
                                font.pixelSize: 10
                                font.weight: Font.Bold
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }}
                        }}

                        GridView {{
                            id: grid
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            model: tabBox.model
                            currentIndex: tabBox.currentIndex
                            cellWidth: dialogMainItem.cardW
                            cellHeight: dialogMainItem.cardH
                            interactive: false
                            keyNavigationWraps: true
                            highlightMoveDuration: 0

                            Connections {{
                                target: tabBox
                                function onCurrentIndexChanged() {{
                                    grid.currentIndex = tabBox.currentIndex
                                }}
                            }}

                            delegate: MouseArea {{
                                id: cardSlot
                                readonly property bool selected: GridView.isCurrentItem
                                width: grid.cellWidth
                                height: grid.cellHeight
                                hoverEnabled: true
                                onClicked: tabBox.model.activate(index)

                                Kirigami.ShadowedRectangle {{
                                    visible: cardSlot.selected
                                    x: 7
                                    y: 7
                                    width: cardSlot.width - 10
                                    height: cardSlot.height - 10
                                    radius: {r_card}
                                    color: "{c['ink']}"
                                    shadow.size: 0
                                }}

                                Kirigami.ShadowedRectangle {{
                                    x: 4
                                    y: 4
                                    width: cardSlot.width - 10
                                    height: cardSlot.height - 10
                                    radius: {r_card}
                                    color: cardSlot.selected ? "{c['accent_secondary']}" : "{c['surface']}"
                                    border.color: cardSlot.selected ? "{c['ink']}" : (cardSlot.containsMouse ? "{c['ink']}" : "{c['ink_inactive']}")
                                    border.width: cardSlot.selected ? 2 : 1.5
                                    shadow.size: 0

                                    ColumnLayout {{
                                        anchors.fill: parent
                                        anchors.margins: 8
                                        spacing: 6

                                        Item {{
                                            Layout.fillWidth: true
                                            Layout.fillHeight: true

                                            Kirigami.ShadowedRectangle {{
                                                anchors.fill: parent
                                                radius: {r_ctrl}
                                                color: "{c['canvas_alt']}"
                                                shadow.size: 0
                                            }}

                                            KWin.WindowThumbnail {{
                                                anchors.fill: parent
                                                anchors.margins: 2
                                                wId: windowId
                                            }}

                                            Kirigami.Icon {{
                                                anchors.right: parent.right
                                                anchors.bottom: parent.bottom
                                                anchors.margins: 6
                                                width: 64
                                                height: 64
                                                source: model.icon
                                            }}

                                            Kirigami.ShadowedRectangle {{
                                                anchors.fill: parent
                                                radius: {r_ctrl}
                                                color: "transparent"
                                                border.color: "{c['ink']}"
                                                border.width: 2
                                                shadow.size: 0
                                            }}
                                        }}

                                        Text {{
                                            Layout.fillWidth: true
                                            text: model.caption || "Window"
                                            color: "{c['ink']}"
                                            font.family: "{ui_font}"
                                            font.pixelSize: 12
                                            font.weight: cardSlot.selected ? Font.Bold : Font.DemiBold
                                            font.hintingPreference: Font.PreferDefaultHinting
                                            renderType: Text.NativeRendering
                                            elide: Text.ElideRight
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


def build_all_tabbox(tokens: dict[str, Any], root: Path) -> list[Path]:
    base = root / "dist" / "kwin" / "tabbox" / tokens["meta"]["slug"]
    meta = base / "metadata.json"
    qml = base / "contents" / "ui" / "main.qml"
    write_text(meta, build_metadata_json(tokens))
    write_text(qml, build_main_qml(tokens))
    return [meta, qml]


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    tokens_data = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    out = build_all_tabbox(tokens_data, root_dir)
    print(f"Built {len(out)} KWin TabBox files.")
