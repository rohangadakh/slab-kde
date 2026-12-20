import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    property alias cfg_accentColor: accentCombo.currentValue
    property alias cfg_showTopBarButton: showBtnCheck.checked

    Kirigami.FormLayout {
        QQC2.ComboBox {
            id: accentCombo
            Kirigami.FormData.label: "Hub accent:"
            textRole: "text"
            valueRole: "value"
            model: [
                { text: "Hero Yellow (#FFE066)", value: "#FFE066" },
                { text: "Pastel Mint (#63E6BE)", value: "#63E6BE" },
                { text: "Pastel Sky (#8DB4FF)", value: "#8DB4FF" }
            ]
        }
        QQC2.CheckBox {
            id: showBtnCheck
            Kirigami.FormData.label: "Top bar:"
            text: "Show Slab Hub button next to Desktop Pager"
        }
    }
}
