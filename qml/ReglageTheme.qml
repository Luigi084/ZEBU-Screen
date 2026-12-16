import QtQuick 2.15
import Zebu 1.0

// Liste des thèmes, présentée comme les fichiers : chaque touche est dessinée avec les couleurs du thème.
Item {
    id: v
    GridView {
        id: grid
        width: v.width + 10; height: v.height
        clip: true; boundsBehavior: Flickable.StopAtBounds
        readonly property int cols: ui.portrait ? 1 : Math.max(2, Math.floor(width / 420))
        cellWidth: width / cols; cellHeight: height / Math.max(1, Math.round(height / 170))
        model: app.themes
        Component.onCompleted: { for (var i = 0; i < app.themes.length; i++) if (app.themes[i].id === app.theme.id) positionViewAtIndex(i, GridView.Contain) }
        delegate: Item {
            width: grid.cellWidth; height: grid.cellHeight
            readonly property var t: modelData
            readonly property bool cur: app.theme.id === t.id
            Rectangle {
                id: card
                width: parent.width - 10; height: parent.height - 10; radius: 10; clip: true
                color: t.bg; border.width: cur ? 4 : 1; border.color: cur ? t.accent : app.theme.line
                Column {                    // petites touches de navigation
                    x: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 6
                    Repeater { model: 3
                        Rectangle { width: 38; height: (card.height - 44) / 3; radius: Math.min(8, t.radius); color: index === 0 ? t.accentEdge : t.edge
                            Rectangle { width: parent.width; height: parent.height - Math.min(3, t.relief); radius: parent.radius; color: index === 0 ? t.accent : t.raised } } }
                }
                Txt { x: 68; y: 16; width: parent.width - x - 50; text: L.tr(t.name); color: t.text; font.family: t.font; bold: true; size: 21 }
                Num { x: 68; y: 46; text: "215°"; color: t.hot; font.family: t.font_display; size: 34 }
                Num { x: 140; y: 46; text: "64 %"; color: t.accentInk; font.family: t.font_display; size: 34 }
                Rectangle { x: 68; width: parent.width - x - 18; height: 34; radius: Math.min(12, t.radius); color: t.accentEdge; anchors.bottom: parent.bottom; anchors.bottomMargin: 14
                    Rectangle { y: ma.pressed ? t.relief : 0; width: parent.width; height: parent.height - t.relief; radius: parent.radius; color: t.accent } }
                Ico { visible: cur; anchors.right: parent.right; anchors.rightMargin: 16; y: 16; name: "check"; size: 28; color: t.accentInk }
            }
            MouseArea { id: ma; anchors.fill: parent; anchors.rightMargin: 10; anchors.bottomMargin: 10; onClicked: app.setTheme(t.id) }
        }
    }
    Rectangle {
        visible: grid.contentHeight > grid.height + 2
        x: v.width + 3; width: 5; radius: 2.5; color: app.theme.accent
        y: grid.height * grid.visibleArea.yPosition; height: grid.height * grid.visibleArea.heightRatio
    }
}
