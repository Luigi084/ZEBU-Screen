import QtQuick 2.15

// Valeurs et grands chiffres
Text {
    property int size: 30
    color: app.theme.text
    font.family: app.theme.font_display
    font.pixelSize: size
    font.weight: Font.Bold
    verticalAlignment: Text.AlignVCenter
    textFormat: Text.PlainText
}
