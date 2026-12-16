import QtQuick 2.15

// Historique de 5 minutes ; la consigne est en pointillés.
Canvas {
    id: g
    property var ids: []
    property var colors: []
    onPaint: {
        var c = getContext("2d"), t = app.theme
        c.reset()
        var LM = 36, B = 22, w = width - LM - 6, h = height - B - 8, all = [], mx = 60
        for (var i = 0; i < ids.length; i++) {
            all.push(pr.history(ids[i]))
            for (var j = 0; j < all[i].length; j++) mx = Math.max(mx, all[i][j][0], all[i][j][1])
        }
        var st = mx > 200 ? 100 : mx > 92 ? 50 : 25, nb = Math.ceil((mx + 8) / st)
        mx = nb * st
        c.font = "14px '" + t.font + "'"
        c.lineWidth = 1
        for (var k = 0; k <= nb; k++) {
            var y = 8 + h * k / nb
            c.strokeStyle = t.line; c.globalAlpha = 0.6
            c.beginPath(); c.moveTo(LM, y); c.lineTo(LM + w, y); c.stroke()
            c.globalAlpha = 1; c.fillStyle = t.muted
            c.textAlign = "right"; c.fillText(Math.round(mx * (1 - k / nb)) + "°", LM - 6, y + 5)
        }
        c.textAlign = "left"; c.fillText(L.tr("5 min ago"), LM, height - 4)
        c.textAlign = "right"; c.fillText(L.tr("now"), LM + w, height - 4)
        for (i = 0; i < all.length; i++) {
            var d = all[i], n = d.length
            if (n < 2) continue
            var X = function (j) { return LM + w * (1 - (n - 1 - j) / 299) }
            var Y = function (v) { return 8 + h * (1 - v / mx) }
            c.strokeStyle = colors[i]
            c.globalAlpha = 0.55; c.lineWidth = 1.5
            for (j = 0; j < n; j += 6) {
                if (!d[j][1]) continue
                c.beginPath(); c.moveTo(X(j), Y(d[j][1])); c.lineTo(X(Math.min(n - 1, j + 3)), Y(d[j][1])); c.stroke()
            }
            c.globalAlpha = 1; c.lineWidth = 2.5; c.lineJoin = "round"
            c.beginPath(); c.moveTo(X(0), Y(d[0][0]))
            for (j = 1; j < n; j++) c.lineTo(X(j), Y(d[j][0]))
            c.stroke()
        }
    }
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    Connections { target: pr; function onHistoryChanged() { if (g.visible) g.requestPaint() } }
    Connections { target: app; function onThemeChanged() { g.requestPaint() } }
}
