import QtQuick 2.15
import Zebu 1.0

Item {
    id: v
    readonly property bool sub: pr.folder !== "gcodes"
    readonly property var items: (pr.files.dirs || []).map(function (d) { return { dir: d } }).concat(pr.files.files || [])

    Row {
        id: head
        visible: v.sub; height: visible ? 54 : 0; spacing: 12
        Btn { width: 120; height: 48; icon: "chevron-left"; label: L.tr("Back"); onClicked: pr.list_dir(pr.folder.substring(0, pr.folder.lastIndexOf("/"))) }
        Txt { height: 48; text: pr.folder.substring(7); size: 19 }
    }
    Column {
        visible: v.items.length === 0; anchors.centerIn: parent; spacing: 8
        Ico { anchors.horizontalCenter: parent.horizontalCenter; name: "folder-outline"; size: 72; color: app.theme.line }
        Txt { text: L.tr("No files here. Send a G-code from your slicer."); size: 18; color: app.theme.muted }
    }
    GridView {
        id: grid
        y: head.height; width: v.width + 10; height: v.height - y
        clip: true; boundsBehavior: Flickable.StopAtBounds
        // peu de fichiers à la fois, mais gros : environ 4 par écran
        readonly property int cols: ui.portrait ? 1 : Math.max(2, Math.floor(width / 420))
        cellWidth: width / cols; cellHeight: height / Math.max(1, Math.round(height / (ui.portrait ? 160 : 200)))
        model: v.items
        delegate: Item {
            id: cell
            width: grid.cellWidth; height: grid.cellHeight
            readonly property var f: modelData
            Rectangle {                     // même touche en relief que les boutons
                width: parent.width - 10; height: parent.height - 10 - app.theme.relief; y: app.theme.relief
                radius: app.theme.radius; color: app.theme.edge
            }
            Rectangle {
                width: parent.width - 10; height: parent.height - 10 - app.theme.relief
                y: ma.pressed ? app.theme.relief : 0
                Behavior on y { NumberAnimation { duration: 60 } }
                radius: app.theme.radius; color: ma.pressed ? app.theme.line : app.theme.raised
                Item {
                    id: pic; x: 10; y: 8; height: parent.height - 16; width: Math.min(height, parent.width * 0.44)
                    Image { id: im; anchors.fill: parent; source: f.thumb || ""; fillMode: Image.PreserveAspectFit; asynchronous: true; mipmap: true }
                    Ico { anchors.centerIn: parent; visible: im.status !== Image.Ready; name: f.dir ? "folder" : "file-outline"; size: 80
                          color: f.dir ? app.theme.accent : app.theme.muted }
                }
                Column {
                    anchors.left: pic.right; anchors.leftMargin: 14; anchors.right: parent.right; anchors.rightMargin: 10
                    anchors.verticalCenter: parent.verticalCenter; spacing: 3
                    Txt { width: parent.width; text: (f.dir || f.name).replace(/([_.-])/g, "$1\u200b"); bold: true; size: 21; wrapMode: Text.Wrap; maximumLineCount: 3 }
                    Num { visible: !f.dir && !!f.time; text: f.time || ""; size: 27; color: app.theme.accentInk }
                    Txt { width: parent.width; visible: !f.dir; size: 17; color: app.theme.muted
                          text: [f.weight, f.filament].filter(function (x) { return !!x }).join(", ") || f.date || "" }
                }
            }
            MouseArea { id: ma; anchors.fill: parent; anchors.rightMargin: 10; anchors.bottomMargin: 10
                onClicked: {
                    if (f.dir) { pr.list_dir(pr.folder + "/" + f.dir); return }
                    if (pr.s.active) { toast.show(L.tr("A print is already running."), "info"); return }
                    var path = f.path
                    ui.confirm(L.tr("Print %1?", f.name), (f.time ? L.tr("Estimated time: %1.", f.time) + " " : "") + L.tr("Make sure the bed is clear."), L.tr("Print"),
                               function () { pr.start(path); ui.go("home") })
                } }
        }
    }
    Rectangle {                             // position dans la liste
        visible: grid.contentHeight > grid.height + 2
        x: v.width + 3; width: 5; radius: 2.5; color: app.theme.accent
        y: grid.y + grid.height * grid.visibleArea.yPosition; height: grid.height * grid.visibleArea.heightRatio
    }
}
