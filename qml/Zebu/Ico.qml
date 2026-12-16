import QtQuick 2.15

Text {
    property string name
    property int size: 24
    text: app.icons[name] || ""
    color: app.theme.text
    font.family: "Material Design Icons"
    font.pixelSize: size
    horizontalAlignment: Text.AlignHCenter
    verticalAlignment: Text.AlignVCenter
}
