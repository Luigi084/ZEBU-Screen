.pragma library
// Motifs de fond dessinés par l'écran (clé « pattern » d'un thème), avec un relief simulé :
// lumière en haut à gauche, dans la couleur de fond du thème. Canvas 2D seulement (pas de shader) :
// ça marche aussi avec le rendu logiciel des imprimantes. Dessiné une fois par changement de thème ou de taille.
//
// Les tailles sont données pour une image de 1280 px de côté, recadrée pour remplir l'écran : le même motif
// que l'image de secours fabriquée par ZEBU Theme Studio pour les versions plus anciennes.

function rgb(c) {
    return [parseInt(c.substr(1, 2), 16), parseInt(c.substr(3, 2), 16), parseInt(c.substr(5, 2), 16)]
}

// v de -1 à 1 : vers le noir ou vers le blanc, en gardant la teinte
function shade(c, v) {
    var a = rgb(c), out = []
    v = Math.max(-1, Math.min(1, v))
    for (var i = 0; i < 3; i++)
        out.push(Math.round(v > 0 ? a[i] + (255 - a[i]) * v : a[i] * (1 + v)))
    return "rgb(" + out.join(",") + ")"
}

function paint(ctx, w, h, theme) {
    var bg = theme.bg, kind = theme.pattern
    var relief = (theme.pattern_relief === undefined ? 50 : theme.pattern_relief) / 100
    var scale = (theme.pattern_scale === undefined ? 100 : theme.pattern_scale) / 100
    var k = Math.max(w, h) / 1280                    // l'image de 1280 px couvre l'écran
    ctx.reset()
    ctx.fillStyle = bg
    ctx.fillRect(0, 0, w, h)
    if (kind === "gradient") gradient(ctx, w, h, bg, relief)
    else if (kind === "honeycomb") honeycomb(ctx, w, h, bg, relief, 40 * scale * k)
    else if (kind === "treadplate") treadplate(ctx, w, h, bg, relief, 64 * scale * k)
    else if (kind === "carbon3d") carbon(ctx, w, h, bg, relief, 16 * scale * k)
}

function gradient(ctx, w, h, bg, relief) {
    var a = 0.10 + 0.40 * relief, s = Math.max(w, h)
    var x0 = (w - s) / 2, y0 = (h - s) / 2           // même cadrage que l'image carrée
    var g = ctx.createLinearGradient(x0, y0, x0 + s * 0.35 / 1.35, y0 + s / 1.35 * 1.35)
    g.addColorStop(0, shade(bg, a * 0.5))
    g.addColorStop(1, shade(bg, -a * 0.5))
    ctx.fillStyle = g
    ctx.fillRect(0, 0, w, h)
}

function hexagon(ctx, x, y, r) {
    ctx.beginPath()
    for (var i = 0; i < 6; i++) {
        var a = Math.PI / 180 * (60 * i - 90)
        if (i === 0) ctx.moveTo(x + r * Math.cos(a), y + r * Math.sin(a))
        else ctx.lineTo(x + r * Math.cos(a), y + r * Math.sin(a))
    }
    ctx.closePath()
}

function honeycomb(ctx, w, h, bg, relief, r) {
    var e = 0.06 + 0.22 * relief, s = Math.max(w, h)
    var x0 = (w - s) / 2, y0 = (h - s) / 2
    ctx.fillStyle = shade(bg, -0.12 - 0.10 * relief)          // fond des alvéoles
    ctx.fillRect(0, 0, w, h)
    var bevel = ctx.createLinearGradient(-r, -r, r, r)         // biseau : clair en haut à gauche
    bevel.addColorStop(0, shade(bg, e))
    bevel.addColorStop(0.5, bg)
    bevel.addColorStop(1, shade(bg, -e * 1.2))
    var dx = Math.sqrt(3) * r, dy = 1.5 * r
    for (var row = Math.floor(-y0 / dy) - 1; y0 + row * dy < h + r; row++)
        for (var col = Math.floor(-x0 / dx) - 1; x0 + col * dx < w + r; col++) {
            var cx = x0 + col * dx + (row % 2 ? dx / 2 : 0), cy = y0 + row * dy
            ctx.save()
            ctx.translate(cx, cy)
            ctx.fillStyle = bevel
            hexagon(ctx, 0, 0, r * 0.90)
            ctx.fill()
            ctx.fillStyle = bg
            hexagon(ctx, 0, 0, r * 0.74)
            ctx.fill()
            ctx.restore()
        }
}

function treadplate(ctx, w, h, bg, relief, p) {
    var e = 0.10 + 0.30 * relief, s = Math.max(w, h)
    var x0 = (w - s) / 2, y0 = (h - s) / 2
    var lit = ctx.createLinearGradient(0, -1, 0, 1)            // section d'une larme, dans son repère
    lit.addColorStop(0, shade(bg, e))
    lit.addColorStop(0.55, shade(bg, e * 0.2))
    lit.addColorStop(1, shade(bg, -e))
    var shadow = shade(bg, -e * 0.8)
    for (var j = Math.floor(-y0 / p) - 1; y0 + j * p < h + p; j++)
        for (var i = Math.floor(-x0 / p) - 1; x0 + i * p < w + p; i++) {
            var ang = ((i + j) % 2 === 0 ? 1 : -1) * Math.PI / 4
            ctx.save()
            ctx.translate(x0 + (i + 0.5) * p, y0 + (j + 0.5) * p)
            ctx.rotate(ang)
            ctx.save()                                         // ombre portée vers le bas à droite
            ctx.translate(0.035 * p, 0.035 * p)
            ctx.scale(0.36 * p, 0.10 * p)
            ctx.beginPath(); ctx.arc(0, 0, 1, 0, 2 * Math.PI)
            ctx.fillStyle = shadow
            ctx.fill()
            ctx.restore()
            ctx.scale(0.36 * p, 0.10 * p)
            ctx.beginPath(); ctx.arc(0, 0, 1, 0, 2 * Math.PI)
            ctx.fillStyle = lit
            ctx.fill()
            ctx.restore()
        }
}

function carbon(ctx, w, h, bg, relief, p) {
    var e = 0.04 + 0.16 * relief, s = Math.max(w, h)
    var x0 = (w - s) / 2, y0 = (h - s) / 2
    var mk = function (tone) {                                 // mèche : sombre sur les bords, brillante au milieu
        var g = ctx.createLinearGradient(0, 0, 0, p)
        g.addColorStop(0, shade(bg, tone - e))
        g.addColorStop(0.45, shade(bg, tone + e * 0.8))
        g.addColorStop(1, shade(bg, tone - e))
        return g
    }
    var across = mk(0.03), along = mk(-0.05)
    for (var j = Math.floor(-y0 / p); y0 + j * p < h; j++)
        for (var i = Math.floor(-x0 / p); x0 + i * p < w; i++) {
            var horiz = (((i + j) % 4) + 4) % 4 < 2          // sergé 2/2
            ctx.save()
            ctx.translate(x0 + i * p, y0 + j * p)
            if (!horiz) { ctx.translate(p, 0); ctx.rotate(Math.PI / 2) }
            ctx.fillStyle = horiz ? across : along
            ctx.fillRect(0, 0, p, p)
            ctx.restore()
        }
}
