import QtQuick 2.15
import Zebu 1.0

// Input shaper : mesure des résonances, courbe avant et après, filtres comparés.
Item {
    id: v
    readonly property bool p: ui.portrait
    readonly property var s: cal.shaper
    property string axis: "x"
    readonly property var res: s.results[axis]
    readonly property bool running: cal.task.indexOf("shaper") === 0

    Txt { visible: !v.s.available; width: parent.width; wrapMode: Text.Wrap; size: 20; color: app.theme.muted
          text: ui.usable ? L.tr("No accelerometer is set up in Klipper: add a [resonance_tester] section and its sensor.") : ui.stateLabel }
    Item {
        anchors.fill: parent; visible: v.s.available
        Item {
            id: left
            width: v.p ? parent.width : parent.width * 0.6; height: v.p ? parent.height * 0.56 : parent.height - 4
            Choice { id: ax; width: parent.width; keyHeight: 52; size: 18
                     options: ["x", "y"].map(function (a) { return { label: a.toUpperCase() + (v.s[a].freq > 0 ? "   " + v.s[a].type.toUpperCase() + "  " + v.s[a].freq.toFixed(1) + " Hz" : ""), value: a } })
                     value: v.axis; onPicked: function (x) { v.axis = x } }
            Panel {
                y: ax.height + 8; width: parent.width; height: parent.height - y
                // --- pendant la mesure
                Column {
                    visible: v.running; anchors.centerIn: parent; width: parent.width - 50; spacing: 14
                    Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; size: 20; text: cal.progress > 0.985 ? L.tr("Computing the best filter…") : L.tr("The head is shaking: keep your hands away.") }
                    Rectangle { width: parent.width; height: 14; radius: 7; color: app.theme.raised
                        Rectangle { height: 14; radius: 7; color: app.theme.accent; width: Math.max(14, parent.width * cal.progress) } }
                }
                // --- sans résultat
                Txt { visible: !v.running && !v.res; anchors.centerIn: parent; width: parent.width - 50; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; size: 18; color: app.theme.muted
                      text: L.tr("Start a measurement to see the vibrations of axis %1 and the best filter.", v.axis.toUpperCase()) }
                // --- courbe
                Canvas {
                    id: c
                    visible: !v.running && !!v.res && v.res.curve.length > 1
                    x: 10; y: 8; width: parent.width - 20; height: parent.height - table.height - 22
                    onPaint: {
                        var g = getContext("2d"), t = app.theme
                        g.reset()
                        if (!v.res || v.res.curve.length < 2) return
                        var d = v.res.curve, h = height - 20, f0 = d[0][0], f1 = d[d.length - 1][0]
                        var X = function (f) { return width * (f - f0) / (f1 - f0) }, Y = function (a) { return 4 + (h - 4) * (1 - a) }
                        g.font = "13px '" + t.font + "'"; g.fillStyle = t.muted; g.strokeStyle = t.line; g.lineWidth = 1; g.textAlign = "center"
                        for (var f = 25; f < f1 - 4; f += 25) { g.beginPath(); g.moveTo(X(f), 4); g.lineTo(X(f), h); g.stroke(); g.fillText(f + " Hz", X(f), height - 4) }
                        var draw = function (i, col, w, fill) {
                            g.beginPath(); g.moveTo(X(d[0][0]), Y(d[0][i])); for (var k = 1; k < d.length; k++) g.lineTo(X(d[k][0]), Y(d[k][i]))
                            g.strokeStyle = col; g.lineWidth = w; g.lineJoin = "round"; g.stroke()
                            if (fill) { g.lineTo(X(f1), h); g.lineTo(X(f0), h); g.closePath(); g.globalAlpha = 0.28; g.fillStyle = col; g.fill(); g.globalAlpha = 1 }
                        }
                        draw(1, t.muted, 2, false); draw(2, t.accentInk, 3, true)
                        g.textAlign = "right"; g.fillStyle = t.muted; g.fillText(L.tr("before"), width - 4, 16); g.fillStyle = t.accentInk; g.fillText(L.tr("after"), width - 4, 34)
                    }
                    onVisibleChanged: requestPaint(); onHeightChanged: requestPaint()
                    Connections { target: cal; function onChanged() { c.requestPaint() } }
                    Connections { target: app; function onThemeChanged() { c.requestPaint() } }
                    Connections { target: v; function onAxisChanged() { c.requestPaint() } }
                }
                // --- filtres comparés
                Column {
                    id: table
                    visible: !v.running && !!v.res
                    anchors.bottom: parent.bottom; anchors.bottomMargin: 8; x: 12; width: parent.width - 24
                    readonly property var w_: [0.2, 0.2, 0.28, 0.32]
                    Row { width: parent.width
                        Repeater { model: [L.tr("Filter"), "Hz", L.tr("Vibrations"), L.tr("Max accel.")]
                            Txt { width: table.width * table.w_[index]; text: modelData; size: 14; color: app.theme.muted; horizontalAlignment: index ? Text.AlignRight : Text.AlignLeft } } }
                    Repeater {
                        model: v.res ? v.res.list : []
                        Item {
                            width: table.width; height: 23
                            readonly property var f: modelData
                            readonly property bool best: v.res && v.res.best === f.name
                            Rectangle { visible: best; anchors.fill: parent; anchors.leftMargin: -6; anchors.rightMargin: -6; radius: 5; color: app.theme.accent }
                            Row { anchors.verticalCenter: parent.verticalCenter
                                Repeater { model: [f.name.toUpperCase(), f.freq.toFixed(1), f.vib.toFixed(1) + " %", f.accel]
                                    Txt { width: table.width * table.w_[index]; text: modelData; size: 16; bold: best; color: best ? app.theme.onAccent : app.theme.text; horizontalAlignment: index ? Text.AlignRight : Text.AlignLeft } } }
                        }
                    }
                }
            }
        }
        Column {
            x: v.p ? 0 : left.width + 14; y: v.p ? left.height + 10 : 0
            width: parent.width - x; spacing: 8
            Row {
                id: two
                width: parent.width; spacing: 8
                Repeater { model: ["x", "y"]
                    Btn { width: (two.width - 8) / 2; height: 64; size: 18; enabled: cal.free; label: L.tr("Measure %1", modelData.toUpperCase())
                          onClicked: { var a = modelData; v.axis = a; v.ask(a) } } }
            }
            Btn { width: parent.width; height: 60; kind: cal.pending ? "normal" : "accent"; icon: "speedometer"; enabled: cal.free; label: L.tr("Measure X and Y"); onClicked: v.ask("") }
            Btn { width: parent.width; height: 54; size: 17; enabled: cal.free; label: L.tr("Test the sensor"); onClicked: cal.testSensor() }
            Btn { visible: cal.pending; width: parent.width; height: 60; kind: "accent"; icon: "check"; label: L.tr("Save"); enabled: cal.free; onClicked: ui.saveConfig() }
            Txt { width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 4; size: 15; color: app.theme.muted
                  text: v.res && v.res.best ? L.tr("Recommended: %1. Do not print faster than its maximum acceleration.", v.res.best.toUpperCase()) : "" }
        }
    }
    function ask(a) {
        ui.confirm(L.tr("Measure the vibrations?"), L.tr("The head will shake loudly for a few minutes. The bed must be empty and the sensor firmly fixed. Only the emergency button stops it."), L.tr("Measure"), function () { cal.measureShaper(a) })
    }
}
