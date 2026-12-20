import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    property alias cfg_customWallpapers: wpField.text

    Kirigami.FormLayout {
        QQC2.TextField {
            id: wpField
            Kirigami.FormData.label: "Per-desktop wallpapers (JSON array):"
            placeholderText: 'JSON array of absolute paths: ["/one.png","/two.png"]'
        }
    }
}
