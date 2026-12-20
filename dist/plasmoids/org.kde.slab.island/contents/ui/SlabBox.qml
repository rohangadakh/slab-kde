import QtQuick
import org.kde.kirigami as Kirigami

Item {
    property bool isDark: (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5
    id: boxRoot
    default property alias content: surfaceRect.data
    property real radius: 10
    property color fillColor: isDark ? "#24221F" : "#FFFFFF"
    property color borderColor: isDark ? "#6E675C" : "#1C1B19"
    property real borderWidth: 2
    property color shadowColor: isDark ? "#090908" : "#1C1B19"
    property int shadowOffset: 0
    property bool pressed: false
    property bool hovered: false
    property real topLeftRadius: -1
    property real topRightRadius: -1
    property real bottomLeftRadius: -1
    property real bottomRightRadius: -1

    property int hoverLift: 1
    property int hoverLiftX: boxRoot.hoverLift
    property int hoverLiftY: boxRoot.hoverLift
    readonly property int faceX: (boxRoot.pressed && boxRoot.shadowOffset > 0) ? boxRoot.shadowOffset : ((boxRoot.hovered && boxRoot.shadowOffset > 0) ? -boxRoot.hoverLiftX : 0)
    readonly property int faceY: (boxRoot.pressed && boxRoot.shadowOffset > 0) ? boxRoot.shadowOffset : ((boxRoot.hovered && boxRoot.shadowOffset > 0) ? -boxRoot.hoverLiftY : 0)
    readonly property int boxW: Math.max(0, Math.round(width - shadowOffset))
    readonly property int boxH: Math.max(0, Math.round(height - shadowOffset))

    Kirigami.ShadowedRectangle {
        visible: boxRoot.shadowOffset > 0
        x: boxRoot.shadowOffset
        y: boxRoot.shadowOffset
        width: boxRoot.boxW
        height: boxRoot.boxH
        radius: boxRoot.radius
        color: boxRoot.shadowColor
        border.width: 0
        shadow.size: 0
        corners.topLeftRadius: boxRoot.topLeftRadius >= 0 ? boxRoot.topLeftRadius : boxRoot.radius
        corners.topRightRadius: boxRoot.topRightRadius >= 0 ? boxRoot.topRightRadius : boxRoot.radius
        corners.bottomLeftRadius: boxRoot.bottomLeftRadius >= 0 ? boxRoot.bottomLeftRadius : boxRoot.radius
        corners.bottomRightRadius: boxRoot.bottomRightRadius >= 0 ? boxRoot.bottomRightRadius : boxRoot.radius
    }

    Kirigami.ShadowedRectangle {
        id: surfaceRect
        x: boxRoot.faceX
        y: boxRoot.faceY
        width: boxRoot.boxW
        height: boxRoot.boxH
        radius: boxRoot.radius
        color: boxRoot.fillColor
        border.width: boxRoot.borderWidth
        border.color: boxRoot.borderColor
        shadow.size: 0
        corners.topLeftRadius: boxRoot.topLeftRadius >= 0 ? boxRoot.topLeftRadius : boxRoot.radius
        corners.topRightRadius: boxRoot.topRightRadius >= 0 ? boxRoot.topRightRadius : boxRoot.radius
        corners.bottomLeftRadius: boxRoot.bottomLeftRadius >= 0 ? boxRoot.bottomLeftRadius : boxRoot.radius
        corners.bottomRightRadius: boxRoot.bottomRightRadius >= 0 ? boxRoot.bottomRightRadius : boxRoot.radius

        Behavior on x {
            NumberAnimation {
                duration: boxRoot.pressed ? 55 : 130
                easing.type: boxRoot.pressed ? Easing.OutQuad : (boxRoot.hovered ? Easing.OutCubic : Easing.OutBack)
            }
        }
        Behavior on y {
            NumberAnimation {
                duration: boxRoot.pressed ? 55 : 130
                easing.type: boxRoot.pressed ? Easing.OutQuad : (boxRoot.hovered ? Easing.OutCubic : Easing.OutBack)
            }
        }
        Behavior on color {
            ColorAnimation { duration: 110; easing.type: Easing.OutCubic }
        }
    }
}
