import QtQuick 2.15

// Un thème montré avec ses propres couleurs : touches, chiffres, barre, et image de fond s'il en a une.
Item {
    id: c
    property var t
    property string title: L.tr(t.name)
    property string author
    property string picture: t.background_url
    property bool current: false
    property string mark                    // icône en haut à droite
    signal clicked()
    Rectangle {
        id: card
        anchors.fill: parent; radius: 10; clip: true
        color: c.t.bg; border.width: c.current ? 4 : 1; border.color: c.current ? c.t.accent : app.theme.line
        Image { anchors.fill: parent; anchors.margins: card.border.width; source: c.picture; fillMode: Image.PreserveAspectCrop; sourceSize.width: 480; asynchronous: true }
        Column {                            // petites touches de navigation
            x: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 6
            Repeater { model: 3
                Rectangle { width: 38; height: (card.height - 44) / 3; radius: Math.min(8, c.t.radius); color: index === 0 ? c.t.accentEdge : c.t.edge
                    Rectangle { width: parent.width; height: parent.height - Math.min(3, c.t.relief); radius: parent.radius; color: index === 0 ? c.t.accent : c.t.raised } } }
        }
        Txt { id: nm; x: 68; y: 14; width: parent.width - x - (c.mark !== "" ? 54 : 14); text: c.title; color: c.t.text; font.family: c.t.font; bold: true; size: 21 }
        Num { id: deg; x: 68; y: 44; text: "215°"; color: c.t.hot; font.family: c.t.font_display; size: 34 }
        Num { id: pc; x: 140; y: 44; text: "64 %"; color: c.t.accentInk; font.family: c.t.font_display; size: 34 }
        Txt { visible: c.author !== "" && width > 80; anchors.left: pc.right; anchors.leftMargin: 14; anchors.right: parent.right; anchors.rightMargin: 18; anchors.verticalCenter: pc.verticalCenter
              horizontalAlignment: Text.AlignRight; text: c.author; color: c.t.muted; font.family: c.t.font; size: 15 }
        Rectangle { x: 68; width: parent.width - x - 18; height: 34; radius: Math.min(12, c.t.radius); color: c.t.accentEdge; anchors.bottom: parent.bottom; anchors.bottomMargin: 14
            Rectangle { y: ma.pressed ? c.t.relief : 0; width: parent.width; height: parent.height - c.t.relief; radius: parent.radius; color: c.t.accent } }
        Ico { visible: c.mark !== ""; anchors.right: parent.right; anchors.rightMargin: 16; y: 13; name: c.mark || "check"; size: 28; color: c.t.accentInk }
    }
    MouseArea { id: ma; anchors.fill: parent; onClicked: c.clicked() }
}
