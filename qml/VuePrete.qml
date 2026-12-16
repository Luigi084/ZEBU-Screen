import QtQuick 2.15
import Zebu 1.0

// Accueil quand rien n'imprime : chauffer, puis agir.
Item {
    id: v
    readonly property bool p: ui.portrait
    readonly property var main: pr.heaters.filter(function (h, i) { return h.heater || i < 3 }).slice(0, p ? 4 : 3)

    readonly property int logoH: app.logo !== "" ? 56 : 0

    Item {
        id: a
        width: v.p ? v.width : v.width * 0.54
        height: v.p ? v.main.length * 66 + 16 + 100 + logoH : v.height
        Image { visible: app.logo !== ""; source: app.logo; height: v.logoH - 8; width: a.width
                fillMode: Image.PreserveAspectFit; horizontalAlignment: Image.AlignLeft }
        Panel {
            y: v.logoH
            width: a.width; height: a.height - 100 - y
            Column {
                id: hc
                x: 12; y: 8; width: parent.width - 24; height: parent.height - 16
                Repeater { model: v.main
                    HeaterRow { width: hc.width; height: hc.height / v.main.length; h: modelData; onEdit: ui.setTemp(modelData) } }
            }
        }
        Txt { anchors.bottom: pre.top; anchors.bottomMargin: 5; text: L.tr("Preheat"); color: app.theme.muted }
        Row {
            id: pre
            anchors.bottom: parent.bottom
            width: a.width; spacing: 8
            readonly property int n: app.presets.slice(0, 4).length + 1
            Repeater { model: app.presets.slice(0, 4)
                Btn { width: (pre.width - 8 * (pre.n - 1)) / pre.n; height: 60; label: modelData.name; onClicked: pr.preset(modelData) } }
            Btn { width: (pre.width - 8 * (pre.n - 1)) / pre.n; height: 60; label: L.tr("Off"); onClicked: pr.cooldown() }
        }
    }
    Graph {
        visible: v.p && v.height - q.y - q.height > 240
        y: q.y + q.height + 10; width: v.width; height: Math.min(420, v.height - y)
        ids: (v.main || []).map(function (h) { return h.id }); colors: app.theme.series
    }
    Flow {
        id: q
        x: v.p ? 0 : a.width + 16
        y: v.p ? a.height + 16 : 0
        width: v.width - x; height: v.p ? Math.min(v.height - y, 560) : v.height
        spacing: 10
        readonly property var items: app.quick.slice(0, 6)
        readonly property real kh: Math.min(190, (height - 10 * Math.ceil(items.length / 2)) / (1 + Math.ceil(items.length / 2)))
        Btn { width: Math.floor((q.width - 10) / 2); height: q.kh; kind: "accent"; vertical: q.kh > 84; icon: "printer-3d-nozzle"; iconSize: 50; label: L.tr("Print"); size: 22
              onClicked: ui.go("files") }
        Btn { width: Math.floor((q.width - 10) / 2); height: q.kh; vertical: q.kh > 84; icon: "swap-horizontal"; iconSize: 50; label: L.tr("Filament"); size: 22
              onClicked: ui.filament = true }
        Repeater { model: q.items
            Btn { // une touche seule sur sa ligne prend toute la largeur
                  width: index === q.items.length - 1 && index % 2 === 0 ? q.width : Math.floor((q.width - 10) / 2)
                  height: q.kh; vertical: q.kh > 84; icon: modelData.icon || "flash"; iconSize: 32; label: L.tr(modelData.label); size: 17
                  onClicked: modelData.confirm ? ui.confirm(L.tr(modelData.label), "", L.tr("Run"), function () { pr.gcode(modelData.gcode) }) : pr.gcode(modelData.gcode) } }
    }
}
