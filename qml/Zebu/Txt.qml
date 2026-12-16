import QtQuick 2.15

// Texte courant
Text {
    property int size: 17
    property bool bold: false
    color: app.theme.text
    font.family: app.theme.font
    font.pixelSize: size
    font.weight: bold ? Font.Bold : Font.Normal
    elide: Text.ElideRight
    verticalAlignment: Text.AlignVCenter
    textFormat: Text.PlainText
}
