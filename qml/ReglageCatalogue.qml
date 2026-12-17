import QtQuick 2.15
import Zebu 1.0

// Catalogue en ligne : un appui télécharge et applique ; la corbeille retire un thème téléchargé.
Item {
    id: v
    Component.onCompleted: shop.load()
    Column {
        id: note
        visible: shop.message !== ""
        width: parent.width; spacing: 12
        Txt { width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 3; size: 19; text: shop.message }
        Btn { visible: !shop.loading; width: Math.min(parent.width, 300); height: 58; icon: "refresh"; label: L.tr("Search again"); onClicked: shop.load() }
    }
    GridView {
        id: grid
        y: note.visible ? note.height + 14 : 0
        width: v.width + 10; height: v.height - y
        clip: true; boundsBehavior: Flickable.StopAtBounds
        readonly property int cols: ui.portrait ? 1 : Math.max(2, Math.floor(width / 420))
        property real seat: 0               // la liste est refaite après un téléchargement : on reste au même endroit
        onMovementEnded: seat = contentY
        onModelChanged: Qt.callLater(function () { contentY = Math.max(0, Math.min(seat, contentHeight - height)) })
        cellWidth: width / cols; cellHeight: Math.max(150, height / Math.max(1, Math.round(height / 170)))
        model: shop.items
        delegate: Item {
            id: d
            width: grid.cellWidth; height: grid.cellHeight
            readonly property bool mine: modelData.state !== "new"
            ThemeCard {
                id: card
                width: parent.width - 10 - (d.mine ? 66 : 0); height: parent.height - 10
                t: modelData.look; title: modelData.look.name; author: modelData.author; picture: modelData.thumb
                current: app.theme.id === modelData.id
                mark: modelData.state === "new" ? "cloud-download-outline" : modelData.state === "update" ? "refresh" : current ? "check" : ""
                opacity: shop.busy === modelData.id ? 0.4 : 1
                onClicked: modelData.state === "have" ? app.setTheme(modelData.id) : shop.get(modelData.id)
            }
            Btn { visible: d.mine; anchors.left: card.right; anchors.leftMargin: 8; width: 58; height: card.height; icon: "delete-outline"
                  onClicked: { var id = modelData.id; ui.confirm(L.tr("Remove %1?", modelData.look.name), L.tr("You can download it again later."), L.tr("Remove"), function () { shop.remove(id) }) } }
        }
    }
    Rectangle {
        visible: grid.contentHeight > grid.height + 2
        x: v.width + 3; width: 5; radius: 2.5; color: app.theme.accent
        y: grid.y + grid.height * grid.visibleArea.yPosition; height: grid.height * grid.visibleArea.heightRatio
    }
}
