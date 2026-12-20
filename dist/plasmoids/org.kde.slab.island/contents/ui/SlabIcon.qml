import QtQuick
import QtQuick.Window

Image {
    id: iconRoot
    width: 16
    height: 16
    sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1)))
    sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1)))
    fillMode: Image.PreserveAspectFit
    smooth: true
    mipmap: false
    asynchronous: false
    anchors.alignWhenCentered: true
}
