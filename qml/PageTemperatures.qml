import QtQuick 2.15
import Zebu 1.0

Item {
    id: v
    readonly property bool p: ui.portrait
    readonly property var cols: app.theme.series

    Graph {
        id: g
        width: v.p ? v.width : v.width * 0.5; height: v.p ? v.height * 0.36 : v.height - 68
        ids: pr.heaters.map(function (h) { return h.id }).slice(0, 6); colors: v.cols
    }
    Row {
        id: pre
        y: v.p ? v.height - 58 : g.height + 10
        width: g.width; spacing: 8
        readonly property int n: app.presets.slice(0, 3).length + 1
        Repeater { model: app.presets.slice(0, 3)
            Btn { width: (pre.width - 8 * (pre.n - 1)) / pre.n; height: 58; label: modelData.name; onClicked: pr.preset(modelData) } }
        Btn { width: (pre.width - 8 * (pre.n - 1)) / pre.n; height: 58; label: L.tr("Off"); onClicked: pr.cooldown() }
    }
    Flickable {
        x: v.p ? 0 : g.width + 14; y: v.p ? g.height + 10 : 0
        width: v.width - x; height: v.p ? pre.y - y - 8 : v.height
        contentHeight: list.implicitHeight; clip: true; boundsBehavior: Flickable.StopAtBounds
        Column {
            id: list
            width: parent.width; spacing: 8
            Repeater { model: pr.heaters
                Panel {
                    width: list.width; height: row.height + 8
                    Rectangle { x: 0; y: 12; width: 4; height: parent.height - 24; radius: 2; color: v.cols[index % 6] }
                    HeaterRow { id: row; x: 12; y: 4; width: parent.width - 20; compact: !modelData.heater; h: modelData; onEdit: ui.setTemp(modelData) }
                }
            }
        }
    }
}
