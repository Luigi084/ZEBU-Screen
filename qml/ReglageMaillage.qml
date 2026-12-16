import QtQuick 2.15
import Zebu 1.0

// Relief du plateau en 3D (on le fait tourner au doigt) ou vu de dessus avec les valeurs.
Item {
    id: v
    readonly property bool p: ui.portrait
    readonly property var m: cal.mesh
    property bool top_: false
    property real angle: -0.6

    Txt { visible: !cal.meshReady; width: parent.width; wrapMode: Text.Wrap; size: 20; color: app.theme.muted
          text: ui.usable ? L.tr("Bed mesh is not set up in Klipper: add a [bed_mesh] section.") : ui.stateLabel }
    Item {
        anchors.fill: parent; visible: cal.meshReady
        Panel {
            id: view
            width: v.p ? parent.width : parent.width * 0.6; height: v.p ? parent.height * 0.5 : parent.height - 4
            Txt { visible: !v.m.has; anchors.centerIn: parent; text: L.tr("No mesh loaded"); size: 20; color: app.theme.muted }
            Canvas {
                id: c
                anchors.fill: parent; anchors.margins: 8
                visible: v.m.has
                function mix(a, b, t) { return "rgb(" + Math.round(255 * (a.r + (b.r - a.r) * t)) + "," + Math.round(255 * (a.g + (b.g - a.g) * t)) + "," + Math.round(255 * (a.b + (b.b - a.b) * t)) + ")" }
                readonly property color low: app.theme.dark ? "#3fa0ff" : "#1c6fd0"
                readonly property color mid: app.theme.dark ? "#d9dcd8" : "#e9ece6"
                readonly property color high: app.theme.dark ? "#ff6a3d" : "#d8431a"
                function shade(z) {
                    var h = Math.max(0.025, v.m.range / 2), t = Math.max(-1, Math.min(1, (z - (v.m.min + v.m.max) / 2) / h))
                    return t < 0 ? mix(mid, low, -t) : mix(mid, high, t)
                }
                onPaint: {
                    var g = getContext("2d"), d = v.m
                    g.reset()
                    if (!d.has) return
                    v.top_ ? flat(g, d) : relief(g, d)
                }
                function flat(g, d) {
                    var s = Math.min(width / d.width, (height - 22) / d.depth), w = d.width * s, h = d.depth * s, x0 = (width - w) / 2
                    var cw = w / d.cols, ch = h / d.rows, big = cw > 44 && ch > 20
                    g.font = "bold " + Math.round(Math.min(17, cw / 3.1)) + "px '" + app.theme.font_display + "'"
                    g.textAlign = "center"; g.textBaseline = "middle"
                    for (var r = 0; r < d.rows; r++) for (var k = 0; k < d.cols; k++) {
                        var z = d.probed[r][k], x = x0 + k * cw, y = h - (r + 1) * ch
                        g.fillStyle = shade(z); g.fillRect(x + 1, y + 1, cw - 2, ch - 2)
                        if (big) { g.fillStyle = "#10161a"; var n = z.toFixed(2); g.fillText(n === "-0.00" || n === "0.00" ? "0.00" : (z > 0 ? "+" : "") + n, x + cw / 2, y + ch / 2) }
                    }
                    front(g, width / 2, h + 14)
                }
                function front(g, x, y) { g.fillStyle = app.theme.muted; g.font = "15px '" + app.theme.font + "'"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(L.tr("Front"), x, y) }
                function relief(g, d) {
                    var S = d.surface, R = S.length, C = S[0].length, big = Math.max(d.width, d.depth)
                    var ax = d.width / big, ay = d.depth / big, ca = Math.cos(v.angle), sa = Math.sin(v.angle)
                    var zs = 0.5 / Math.max(0.15, d.range), zm = (d.min + d.max) / 2, k = Math.min(width / 2.75, height / 2.05)
                    var cx = width / 2, cy = height * 0.5
                    var pt = function (u, w, z) {       // u, w de -1 à 1 ; w = -1 devant
                        var x = u * ax, y = w * ay, rx = x * ca - y * sa, ry = x * sa + y * ca
                        return [cx + rx * k, cy - ry * k * 0.52 - z * k, ry]
                    }
                    var base = -0.42, q = [pt(-1, -1, base), pt(1, -1, base), pt(1, 1, base), pt(-1, 1, base)]
                    g.fillStyle = app.theme.raised; g.strokeStyle = app.theme.line; g.lineWidth = 1
                    g.beginPath(); for (var i = 0; i < 4; i++) g.lineTo(q[i][0], q[i][1]); g.closePath(); g.fill(); g.stroke()
                    var P = [], cells = []
                    for (var r = 0; r < R; r++) { P.push([]); for (var c_ = 0; c_ < C; c_++) P[r].push(pt(2 * c_ / (C - 1) - 1, 2 * r / (R - 1) - 1, (S[r][c_] - zm) * zs)) }
                    for (r = 0; r < R - 1; r++) for (c_ = 0; c_ < C - 1; c_++)
                        cells.push([P[r][c_][2] + P[r + 1][c_ + 1][2], r, c_])
                    cells.sort(function (a, b) { return b[0] - a[0] })      // du fond vers l'avant
                    g.lineWidth = 0.7
                    for (i = 0; i < cells.length; i++) {
                        r = cells[i][1]; c_ = cells[i][2]
                        var f = shade((S[r][c_] + S[r + 1][c_] + S[r][c_ + 1] + S[r + 1][c_ + 1]) / 4)
                        g.fillStyle = f; g.strokeStyle = "rgba(0,0,0,0.35)"
                        g.beginPath(); g.moveTo(P[r][c_][0], P[r][c_][1]); g.lineTo(P[r][c_ + 1][0], P[r][c_ + 1][1])
                        g.lineTo(P[r + 1][c_ + 1][0], P[r + 1][c_ + 1][1]); g.lineTo(P[r + 1][c_][0], P[r + 1][c_][1]); g.closePath(); g.fill(); g.stroke()
                    }
                    var fr = pt(0, -1.22, base); front(g, fr[0], Math.min(height - 8, fr[1] + 4))
                }
                onWidthChanged: requestPaint(); onHeightChanged: requestPaint(); onVisibleChanged: requestPaint()
                Connections { target: cal; function onMeshChanged() { c.requestPaint() } }
                Connections { target: app; function onThemeChanged() { c.requestPaint() } function onLanguageChanged() { c.requestPaint() } }
                Connections { target: v; function onAngleChanged() { c.requestPaint() } function onTop_Changed() { c.requestPaint() } }
            }
            MouseArea {
                anchors.fill: parent; enabled: v.m.has && !v.top_
                property real last: 0
                onPressed: function (e) { last = e.x }
                onPositionChanged: function (e) { v.angle += (e.x - last) * 0.009; last = e.x }
            }
        }
        Column {
            id: side
            x: v.p ? 0 : view.width + 14; y: v.p ? view.height + 10 : 0
            width: parent.width - x; spacing: 8
            Row {
                visible: v.m.has; spacing: 18
                Column {
                    Txt { text: L.tr("Range"); size: 15; color: app.theme.muted }
                    Num { text: v.m.has ? v.m.range.toFixed(3) : ""; size: 42; color: !v.m.has ? app.theme.text : v.m.range < 0.2 ? app.theme.ok : v.m.range < 0.4 ? app.theme.warn : app.theme.err }
                }
                Column {
                    y: 6
                    Txt { text: L.tr("Highest %1", v.m.has ? (v.m.max > 0 ? "+" : "") + v.m.max.toFixed(3) : ""); size: 17 }
                    Txt { text: L.tr("Lowest %1", v.m.has ? (v.m.min > 0 ? "+" : "") + v.m.min.toFixed(3) : ""); size: 17 }
                }
            }
            Choice { visible: v.m.has; width: parent.width; keyHeight: 50
                     options: [{ label: L.tr("Relief"), value: false }, { label: L.tr("From above"), value: true }]; value: v.top_; onPicked: function (x) { v.top_ = x } }
            Row {                           // profils enregistrés
                id: prof
                readonly property var names: v.m.profiles.slice(0, 3)
                visible: names.length > 1 || (names.length === 1 && !v.m.has)
                width: parent.width; spacing: 6
                Repeater { model: prof.names
                    Btn { width: (prof.width - 6 * (prof.names.length - 1)) / prof.names.length; height: 50; size: 16; label: modelData; on: v.m.has && v.m.name === modelData; enabled: cal.free; onClicked: cal.loadMesh(modelData) } }
            }
            Btn { width: parent.width; height: 60; kind: cal.pending ? "normal" : "accent"; enabled: cal.free
                  icon: "grid"; label: cal.task === "mesh" ? L.tr("Measuring…") : L.tr("Measure the bed")
                  onClicked: ui.confirm(L.tr("Measure the bed?"), L.tr("The bed must be empty and the nozzle clean. The machine homes itself first if needed. Heat the bed beforehand for a true result."), L.tr("Measure"), function () { cal.measureMesh() }) }
            Btn { visible: cal.pending; width: parent.width; height: 60; kind: "accent"; icon: "check"; label: L.tr("Save"); enabled: cal.free; onClicked: ui.saveConfig() }
        }
    }
}
