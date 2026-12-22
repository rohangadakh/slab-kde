import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    property alias cfg_accentColor: accentCombo.currentValue

    Kirigami.FormLayout {
        QQC2.ComboBox {
            id: accentCombo
            Kirigami.FormData.label: "Active accent:"
            textRole: "text"
            valueRole: "value"
            model: [
                { text: "Studio Marigold (#FFE066)", value: "#FFE066" },
                { text: "Coral-Vermilion (#E85D3F)", value: "#E85D3F" },
                { text: "Studio Sage-Mint (#63E6BE)", value: "#63E6BE" }
            ]
        }
    }
}
