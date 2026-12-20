import QtQuick

Item {
    id: root
    property bool debug: false
    property string notification: ""
    signal clearPassword()
    signal notificationRepeated()
    property bool viewVisible: false

    LayoutMirroring.enabled: Application.layoutDirection === Qt.RightToLeft
    LayoutMirroring.childrenInherit: true

    implicitWidth: 1366
    implicitHeight: 768

    LockScreenUi {
        anchors.fill: parent
        lockRoot: root
    }
}
