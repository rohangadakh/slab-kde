import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    property alias cfg_accentColor: accentCombo.currentValue
    property alias cfg_compactWidth: widthSpin.value
    property alias cfg_enableMedia: mediaCheck.checked
    property alias cfg_enableTimer: timerCheck.checked
    property alias cfg_enableVolumeHud: volCheck.checked
    property alias cfg_enablePrivacy: privacyCheck.checked
    property alias cfg_weatherCity: cityField.text
    property alias cfg_autoReturnSeconds: autoReturnSpin.value

    Kirigami.FormLayout {
        QQC2.ComboBox {
            id: accentCombo
            Kirigami.FormData.label: "Live accent:"
            textRole: "text"
            valueRole: "value"
            model: [
                { text: "Coral-Vermilion (#FFE066)", value: "#FFE066" },
                { text: "Studio Marigold (#FFE066)", value: "#FFE066" },
                { text: "Soft Sea-Teal (#CFA8F5)", value: "#CFA8F5" },
                { text: "Studio Sage-Mint (#63E6BE)", value: "#63E6BE" }
            ]
        }
        QQC2.SpinBox {
            id: widthSpin
            Kirigami.FormData.label: "Idle strip width (px):"
            from: 150
            to: 240
            stepSize: 4
        }
        QQC2.TextField {
            id: cityField
            Kirigami.FormData.label: "Weather city:"
            placeholderText: "Auto-detect via IP if empty"
        }
        QQC2.SpinBox {
            id: autoReturnSpin
            Kirigami.FormData.label: "Auto-return to time (s, 0=off):"
            from: 0
            to: 120
            stepSize: 5
        }
        QQC2.CheckBox {
            id: mediaCheck
            Kirigami.FormData.label: "Live Activities:"
            text: "Now Playing media & visualizer"
        }
        QQC2.CheckBox {
            id: timerCheck
            text: "Focus Timer & stopwatch satellite"
        }
        QQC2.CheckBox {
            id: volCheck
            text: "Volume HUD pulse"
        }
        QQC2.CheckBox {
            id: privacyCheck
            text: "Mic/Camera privacy dot"
        }
    }
}
