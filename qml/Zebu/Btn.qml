import QtQuick 2.15

// Touche en relief : elle repose sur une tranche et s'y enfonce quand on appuie.
Item {
    id: b
    property string label
    property string icon
    property string kind: "normal"          // normal | accent | danger
    property bool on: false                 // touche verrouillée enfoncée (choix actif)
    property bool vertical: false           // icône au-dessus du texte
    property color tint: ink                // couleur de l'icône
    property int size: 18
    property int iconSize: vertical ? 28 : 24
    property bool repeat: false             // maintien = répétition
    signal clicked()

    readonly property var t: app.theme
    readonly property int relief: t.relief
    readonly property bool down: area.pressed && area.containsMouse
    readonly property color face: kind === "danger" ? t.danger : (kind === "accent" || on) ? t.accent : t.raised
    readonly property color ink: kind === "danger" ? t.onErr : (kind === "accent" || on) ? t.onAccent : t.text
    readonly property color edge: kind === "danger" ? t.errEdge : (kind === "accent" || on) ? t.accentEdge : t.edge

    implicitHeight: 54
    implicitWidth: Math.max(54, row.implicitWidth + 30)
    opacity: enabled ? 1 : 0.38

    Rectangle {                             // ombre portée
        visible: b.relief > 0
        anchors.fill: parent; anchors.topMargin: b.relief; anchors.bottomMargin: -2
        radius: b.t.radius; color: "black"; opacity: b.t.dark ? 0.45 : 0.16
    }
    Rectangle {                             // tranche
        anchors.fill: parent
        anchors.topMargin: b.relief
        radius: b.t.radius
        color: b.edge
    }
    Rectangle {                             // dessus de la touche
        id: cap
        width: parent.width
        height: parent.height - b.relief
        y: b.down ? b.relief : b.on ? b.relief * 0.6 : 0
        radius: b.t.radius
        color: b.face
        gradient: Gradient {                // dessus légèrement bombé, qui se creuse à l'appui
            GradientStop { position: 0; color: b.down ? Qt.darker(b.face, 1.28) : b.relief > 0 ? Qt.lighter(b.face, b.face === b.t.raised && b.t.dark ? 1.16 : 1.04) : b.face }
            GradientStop { position: 1; color: b.down ? Qt.darker(b.face, 1.12) : b.relief > 0 && !b.t.dark ? Qt.darker(b.face, 1.05) : b.face }
        }
        Behavior on y { NumberAnimation { duration: 60 } }

        Rectangle {                         // arête éclairée
            visible: b.relief > 0 && !b.down
            x: Math.max(2, b.t.radius * 0.8); y: 1
            width: parent.width - 2 * x; height: 1
            color: "#ffffff"
            opacity: b.t.dark ? 0.28 : 0.9
        }
        Grid {
            id: row
            anchors.centerIn: parent
            columns: b.vertical || b.icon === "" || b.label === "" ? 1 : 2
            spacing: b.vertical ? 1 : 8
            horizontalItemAlignment: Grid.AlignHCenter
            verticalItemAlignment: Grid.AlignVCenter
            Ico {
                visible: b.icon !== ""
                name: b.icon; size: b.iconSize; color: b.tint
            }
            Txt {
                visible: b.label !== ""
                text: b.label; size: b.size; color: b.ink
                width: Math.min(implicitWidth, b.width - 8 - (b.icon !== "" && !b.vertical ? b.iconSize + 8 : 0))
                horizontalAlignment: Text.AlignHCenter
            }
        }
    }
    MouseArea {
        id: area
        anchors.fill: parent
        onClicked: b.clicked()
        onPressAndHold: if (b.repeat) rep.start()
        onReleased: rep.stop()
        onCanceled: rep.stop()
        Timer { id: rep; interval: 140; repeat: true; onTriggered: if (area.containsMouse && b.enabled) b.clicked() }
    }
}
