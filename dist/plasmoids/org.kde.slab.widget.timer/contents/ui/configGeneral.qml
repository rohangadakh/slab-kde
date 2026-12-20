import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    property alias cfg_activeMinutes: minsSpin.value

    Kirigami.FormLayout {
        QQC2.SpinBox {
            id: minsSpin
            Kirigami.FormData.label: "Focus minutes:"
            from: 1
            to: 180
        }
    }
}
