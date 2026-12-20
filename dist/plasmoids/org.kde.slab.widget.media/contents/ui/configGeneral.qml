import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    property alias cfg_showEqualizer: eqCheck.checked

    Kirigami.FormLayout {
        QQC2.CheckBox {
            id: eqCheck
            Kirigami.FormData.label: "Equalizer:"
            text: "Show dancing equalizer"
        }
    }
}
