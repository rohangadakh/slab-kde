import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    property alias cfg_use24Hour: use24Check.checked

    Kirigami.FormLayout {
        QQC2.CheckBox {
            id: use24Check
            Kirigami.FormData.label: "Time format:"
            text: "Use 24-hour clock"
        }
    }
}
