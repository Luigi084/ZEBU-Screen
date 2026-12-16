import QtQuick 2.15
import Zebu 1.0

Item {
    id: v
    readonly property bool p: ui.portrait
    Txt { visible: pr.macros.length === 0; width: grid.width; wrapMode: Text.Wrap; color: app.theme.muted
          text: L.tr("No visible macros. Those starting with _ stay hidden.") }
    GridView {
        id: grid
        width: v.p ? v.width + 8 : v.width * 0.58; height: v.p ? v.height * 0.66 : v.height
        clip: true; boundsBehavior: Flickable.StopAtBounds
        cellWidth: width / 2; cellHeight: 70
        model: pr.macros
        delegate: Item {
            width: grid.cellWidth; height: grid.cellHeight
            Btn { width: parent.width - 8; height: 62; label: modelData.label; size: 16
                  onClicked: { var n = modelData.name
                      ui.confirm(modelData.label, (modelData.desc ? modelData.desc + "\n" : "") + (pr.s.state === "printing" ? L.tr("Careful, a print is running.") : ""),
                                 L.tr("Run"), function () { pr.gcode(n) }, pr.s.state === "printing") } }
        }
    }
    Panel {
        x: v.p ? 0 : grid.width + 8; y: v.p ? grid.height + 8 : 0
        width: v.width - x; height: v.height - y
        Txt { id: t; x: 12; y: 8; text: L.tr("Klipper messages"); color: app.theme.muted; size: 15 }
        ListView {
            anchors.fill: parent; anchors.margins: 12; anchors.topMargin: 34
            clip: true; model: pr.log; spacing: 3
            onCountChanged: positionViewAtEnd()
            delegate: Txt { width: ListView.view.width; wrapMode: Text.Wrap; size: 15; text: modelData.t; color: modelData.err ? app.theme.err : app.theme.text }
        }
    }
}
