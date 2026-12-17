import QtQuick 2.15

// Lumière de la machine : présente si Klipper a une macro TOGGLE_LED. L'ampoule dit si c'est allumé, le trait à combien.
Btn {
    id: k
    readonly property real level: pr.s.light === undefined ? -1 : pr.s.light    // -1 : intensité inconnue
    width: 56; height: 46; iconSize: 26
    icon: level > 0 ? "lightbulb-on" : "lightbulb"
    tint: level > 0 ? (app.theme.dark ? "#ffc93c" : "#d98200") : level === 0 ? app.theme.muted : app.theme.text
    onClicked: pr.toggleLight()
    Rectangle {
        visible: k.level > 0
        x: 10; y: k.height - app.theme.relief - 7 + (k.down ? app.theme.relief : 0)
        width: (k.width - 20) * Math.min(1, k.level); height: 3; radius: 1.5; color: k.tint
        Behavior on width { NumberAnimation { duration: 150 } }
    }
}
