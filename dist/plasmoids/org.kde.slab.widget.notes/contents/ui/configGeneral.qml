import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    property alias cfg_scratchNote: scratchField.text

    Kirigami.FormLayout {
        QQC2.TextField {
            id: scratchField
            Kirigami.FormData.label: "Scratch note:"
            placeholderText: "Scratch note text"
        }
    }
}
