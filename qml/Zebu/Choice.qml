import QtQuick 2.15

// Rangée de touches à choix unique
Row {
    id: c
    property var options: []                // [{ label, value }]
    property var value
    property int keyHeight: 50
    property int size: 17
    signal picked(var v)
    spacing: 6
    Repeater {
        model: c.options
        Btn {
            width: (c.width - c.spacing * (c.options.length - 1)) / c.options.length
            height: c.keyHeight; size: c.size
            label: modelData.label
            on: modelData.value === c.value
            onClicked: c.picked(modelData.value)
        }
    }
}
