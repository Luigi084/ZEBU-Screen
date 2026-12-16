import QtQuick 2.15
import Zebu 1.0

Item {
    id: v
    readonly property bool p: ui.portrait
    readonly property var s: pr.s
    readonly property bool ok: s.state !== "printing"
    property real step: 10
    property real len: 10
    function has(a) { return ok && (s.homed || "").indexOf(a) >= 0 }

    Txt {
        visible: !v.ok; anchors.centerIn: parent; width: parent.width - 40; wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter; size: 20
        text: L.tr("Printing. Pause to move the head or the filament.")
    }
    Item {
        anchors.fill: parent; visible: v.ok
        Grid {
            id: pad
            columns: 4; spacing: 8
            readonly property real k: v.p ? (v.width - 24) / 4 : Math.min((v.width * 0.6 - 24) / 4, (v.height - 62 - 16) / 3)
            readonly property real kh: v.p ? 84 : k
            Item { width: pad.k; height: pad.kh }
            Btn { width: pad.k; height: pad.kh; vertical: true; icon: "chevron-up"; label: "Y+"; size: 16; enabled: v.has("y"); onClicked: pr.move("Y", v.step) }
            Item { width: pad.k; height: pad.kh }
            Btn { width: pad.k; height: pad.kh; vertical: true; icon: "arrow-up"; label: "Z+"; size: 16; enabled: v.has("z"); onClicked: pr.move("Z", v.step > 25 ? 25 : v.step) }
            Btn { width: pad.k; height: pad.kh; vertical: true; icon: "chevron-left"; label: "X−"; size: 16; enabled: v.has("x"); onClicked: pr.move("X", -v.step) }
            Btn { width: pad.k; height: pad.kh; vertical: true; icon: "home"; label: L.tr("All"); size: 16; kind: v.s.allHomed ? "normal" : "accent"; onClicked: pr.gcode("G28") }
            Btn { width: pad.k; height: pad.kh; vertical: true; icon: "chevron-right"; label: "X+"; size: 16; enabled: v.has("x"); onClicked: pr.move("X", v.step) }
            Btn { width: pad.k; height: pad.kh; vertical: true; icon: "home-outline"; label: "Z"; size: 16; enabled: v.has("x") && v.has("y"); onClicked: pr.gcode("G28 Z") }
            Btn { width: pad.k; height: pad.kh; vertical: true; icon: "home-outline"; label: "X Y"; size: 16; onClicked: pr.gcode("G28 X Y") }
            Btn { width: pad.k; height: pad.kh; vertical: true; icon: "chevron-down"; label: "Y−"; size: 16; enabled: v.has("y"); onClicked: pr.move("Y", -v.step) }
            Btn { width: pad.k; height: pad.kh; vertical: true; icon: "engine-off"; label: L.tr("Release"); size: 14; enabled: v.s.state !== "paused"; onClicked: pr.gcode("M84") }
            Btn { width: pad.k; height: pad.kh; vertical: true; icon: "arrow-down"; label: "Z−"; size: 16; enabled: v.has("z"); onClicked: pr.move("Z", v.step > 25 ? -25 : -v.step) }
        }
        Choice {
            id: steps
            y: pad.height + 12; width: pad.width
            options: [0.1, 1, 10, 25, 50].map(function (n) { return { label: "" + n, value: n } })
            value: v.step; onPicked: function (x) { v.step = x }
        }
        Txt { id: cap; y: steps.y + steps.height + 2; width: pad.width; size: 15; color: app.theme.muted; visible: v.p
              text: L.tr("Steps in millimetres, limited to 25 on Z") }

        Column {
            id: side
            x: v.p ? 0 : pad.width + 18; y: v.p ? cap.y + 26 : 0
            width: v.width - x; spacing: 8
            Row {
                width: parent.width
                Repeater { model: ["X", "Y", "Z"]
                    Column { width: side.width / 3
                        Txt { text: modelData; size: 15; color: app.theme.muted }
                        Num { size: 27; text: v.has(modelData.toLowerCase()) && v.s.pos ? v.s.pos[index].toFixed(1) : "?" } } }
            }
            Txt { text: L.tr("Filament (mm)"); color: app.theme.muted }
            Choice { width: parent.width; options: [5, 10, 25, 50].map(function (n) { return { label: "" + n, value: n } }); value: v.len; onPicked: function (x) { v.len = x } }
            Row {
                width: parent.width; spacing: 8
                Btn { width: (parent.width - 8) / 2; height: 66; icon: "tray-arrow-down"; label: L.tr("Extrude"); size: 16; enabled: !!v.s.canExtrude; onClicked: pr.extrude(v.len) }
                Btn { width: (parent.width - 8) / 2; height: 66; icon: "tray-arrow-up"; label: L.tr("Retract"); size: 16; enabled: !!v.s.canExtrude; onClicked: pr.extrude(-v.len) }
            }
            Txt { width: parent.width; wrapMode: Text.Wrap; size: 16; color: v.s.canExtrude ? app.theme.muted : app.theme.hot
                  visible: !v.s.canExtrude; text: L.tr("Nozzle too cold: heat it to move the filament.") }
            Grid {                          // macros de la machine, par exemple CHANGEMENT_PEI
                id: own
                width: parent.width; columns: v.p ? Math.max(1, pr.moveMacros.length) : 1; spacing: 8
                Repeater {
                    model: pr.moveMacros
                    Btn { width: (own.width - 8 * (own.columns - 1)) / own.columns; height: 60; size: 18; icon: "swap-horizontal"; label: modelData.label
                          enabled: !v.s.busy && v.s.state !== "paused"
                          onClicked: { var n = modelData.name
                              if (modelData.ask) ui.confirm(modelData.label, "", L.tr("Run"), function () { pr.gcode(n) })
                              else pr.gcode(n) } }
                }
            }
        }
    }
}
