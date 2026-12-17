"""Dessins animés : la surface de l'impression, qui ondule comme de l'eau, et le ciel de la veille.

Cadence basse et surfaces réduites : l'ordinateur de l'imprimante a mieux à faire.
"""
import math
import random
import time

from .qt import (ANTIALIAS, NO_BRUSH, NO_PEN, ROUND_CAP, SMOOTH_SCALE, STRETCH, Property, QColor, QImage, QPainterPath, QPen, QPointF,
                 QQuickPaintedItem, QRectF, QTimer, QUrl, Signal, qml_register)


def prop(kind, name, after=None):
    """Propriété QML simple : redessine quand elle change."""
    def read(self):
        return self._v[name]

    def write(self, v):
        if v != self._v[name]:
            self._v[name] = v
            if after:
                after(self)
            self.edited.emit()
            self.update()
    return Property(kind, read, write)


def blend(a, b, k):
    k = max(0.0, min(1.0, k))
    return QColor(*(round(x + (y - x) * k) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3])))


class Moving(QQuickPaintedItem):
    edited = Signal()
    start = {}
    period = 66                             # ms entre deux images

    def __init__(self, parent=None):
        super().__init__(parent)
        self._v = dict({"running": False}, **self.start)
        self._t, self._last = 0.0, 0.0
        self._clock = QTimer(self)
        self._clock.setInterval(self.period)
        self._clock.timeout.connect(self._step)

    def _step(self):
        now = time.monotonic()
        self._t += min(0.2, now - self._last)   # reprend où il en était après un arrêt
        self._last = now
        self.update()

    def _run(self):
        self._last = time.monotonic()
        self._clock.start() if self._v["running"] else self._clock.stop()

    running = prop(bool, "running", _run)


class Wave(Moving):
    """Bande étroite autour de la couche en cours : la ligne, et le bord de la pièce qui la suit."""
    start = {"source": "", "color": QColor("white"), "partX": 0.0, "partWidth": 0.0, "partHeight": 0.0, "line": 0.0,
             "amplitude": 4.0, "zoom": 1.0}

    def __init__(self, parent=None):
        super().__init__(parent)
        self._img, self._fit = QImage(), None

    def _load(self):
        self._img, self._fit = QImage(QUrl(self._v["source"]).toLocalFile()) if self._v["source"] else QImage(), None

    def surface(self, x, w):
        """Hauteur de l'eau en x : deux houles lentes qui se croisent, calmes au bord droit, contre l'étiquette."""
        z = self._v["zoom"]
        calm = min(1.0, (w - x) / (34 * z))
        return self._v["amplitude"] * z * calm * (0.62 * math.sin(x / (21 * z) + 1.5 * self._t) + 0.38 * math.sin(x / (13 * z) - 1.05 * self._t))

    def paint(self, p):
        v, w, h = self._v, self.width(), self.height()
        z, mid = v["zoom"], h / 2
        step = 4 * z
        pts = [QPointF(min(w, i * step), mid + self.surface(min(w, i * step), w)) for i in range(int(w / step) + 2)]
        crest = QPainterPath(pts[0])
        for q in pts[1:]:
            crest.lineTo(q)
        size = (round(v["partWidth"] * z), round(v["partHeight"] * z))
        if not self._img.isNull() and min(size) > 0:
            if self._fit is None or (self._fit.width(), self._fit.height()) != size:
                self._fit = self._img.scaled(size[0], size[1], STRETCH, SMOOTH_SCALE)
            water = QPainterPath(crest)
            water.lineTo(w, h)
            water.lineTo(0, h)
            water.closeSubpath()
            p.save()
            p.setClipPath(water)
            p.drawImage(QPointF(v["partX"] * z, mid - v["line"] * z), self._fit)
            p.restore()
        p.setRenderHint(ANTIALIAS)
        p.setPen(QPen(v["color"], 2 * z))
        p.drawPath(crest)

    source = prop(str, "source", _load)
    color = prop(QColor, "color")
    partX = prop(float, "partX")
    partWidth = prop(float, "partWidth")
    partHeight = prop(float, "partHeight")
    line = prop(float, "line")
    amplitude = prop(float, "amplitude")
    zoom = prop(float, "zoom")


class Feed(Moving):
    """Extrudeur en coupe : les poulies poussent le filament, qui fond et coule ; au déchargement, tout repart vers le haut.

    Dessiné dans un cadre de 240 x 340, agrandi à la taille de l'élément.
    """
    start = {"action": "load", "active": False, "speed": 0.0, "heat": 0.0, "filament": QColor("white"), "hot": QColor("orange"), "metal": QColor("gray"),
             "plate": QColor("black"), "inner": QColor("black"), "ink": QColor("white")}
    period = 50
    W, H, CX = 240.0, 340.0, 120.0
    GEAR_Y, PITCH, TEETH = 92.0, 33.0, 16
    BLOCK, TIP, FLOOR = 214.0, 286.0, 331.0     # haut du bloc chauffant, pointe de la buse, sol

    def __init__(self, parent=None):
        super().__init__(parent)
        self._reset()

    def _reset(self):
        load = self._v["action"] == "load"
        self._travel = 0.0                      # chemin des poulies, négatif vers le haut
        self._tip = self.GEAR_Y + 6 if load else self.TIP
        self._melted = 0.0                      # secondes de coulée

    def _begin(self):
        if self._v["active"]:
            self._reset()

    def _pace(self):
        """Vitesse réelle de l'extrudeur (mm/s) → unités du cadre par seconde, dans des limites agréables à l'œil."""
        v = self._v["speed"]
        return math.copysign(max(26.0, min(90.0 if v > 0 else 60.0, abs(v) * (6 if v > 0 else 3.5))), v) if v else 0.0

    def _step(self):
        t = self._t
        super()._step()
        dt = self._t - t
        d = self._pace() * dt
        self._travel += d
        if d > 0 and self._tip >= self.TIP:
            self._melted += dt
        self._tip = max(-20.0, min(self.TIP, self._tip + d))

    def tip(self):
        return self._tip

    def flowing(self):
        return self._v["running"] and self._v["speed"] > 0 and self._tip >= self.TIP

    def paint(self, p):
        v, cx = self._v, self.CX
        k = min(self.width() / self.W, self.height() / self.H)
        if k <= 0:
            return
        p.setRenderHint(ANTIALIAS)
        p.translate((self.width() - self.W * k) / 2, (self.height() - self.H * k) / 2)
        p.scale(k, k)
        p.setPen(NO_PEN)

        def box(x, y, w, h, color, r=0.0):
            p.setBrush(color)
            p.drawRoundedRect(QRectF(x, y, w, h), r, r)
        metal, warm = v["metal"], blend(v["metal"], v["hot"], v["heat"])
        box(34, 34, 172, 116, v["plate"], 14)               # corps
        box(cx - 15, 8, 30, 34, metal, 5)                   # entrée
        for i in range(4):                                  # radiateur
            box(cx - 40, 156 + i * 13, 80, 8, metal, 3)
        box(cx - 13, 150, 26, self.BLOCK - 148, metal)
        box(cx - 46, self.BLOCK, 92, 44, warm, 7)           # bloc chauffant
        nozzle = QPainterPath(QPointF(cx - 20, self.BLOCK + 44))
        for x, y in ((20, 44), (20, 54), (7, self.TIP - self.BLOCK), (-7, self.TIP - self.BLOCK), (-20, 54)):
            nozzle.lineTo(cx + x, self.BLOCK + y)
        nozzle.closeSubpath()
        p.setBrush(QColor("#c99a3f"))
        p.drawPath(nozzle)
        box(cx - 9, 0, 18, self.BLOCK + 50, v["inner"])     # passage, vu en coupe
        box(cx - 4, self.BLOCK + 48, 8, self.TIP - self.BLOCK - 48, v["inner"])

        self._strand(p)
        turn = self._travel / self.PITCH
        self._gear(p, cx - self.PITCH - 7, turn)
        self._gear(p, cx + self.PITCH + 7, -turn + math.pi / self.TEETH)
        if self._melted:
            self._melt(p)

    def _strand(self, p):
        v, cx, tip = self._v, self.CX, self.tip()
        melt = self.BLOCK + 8                               # plus bas, il est fondu
        soft = blend(v["filament"], v["hot"], 0.75)
        if tip > 0:
            p.setBrush(v["filament"])
            p.drawRect(QRectF(cx - 6.5, 0, 13, min(tip, melt)))
        if tip > melt:
            p.setBrush(soft)
            p.drawRect(QRectF(cx - 6.5, melt - 0.5, 13, min(tip, self.BLOCK + 50) - melt + 0.5))
            if tip > self.BLOCK + 50:
                p.drawRect(QRectF(cx - 3, self.BLOCK + 49, 6, tip - self.BLOCK - 49))
        shine = blend(v["filament"], QColor(255, 255, 255) if v["filament"].lightnessF() < 0.6 else QColor(0, 0, 0), 0.35)
        p.setPen(QPen(shine, 2.2))                          # stries : on voit le filament avancer
        y = self._travel % 17 - 17
        while y < min(tip, melt) - 5:
            if y > 0:
                p.drawLine(QPointF(cx - 5.2, y + 4), QPointF(cx + 5.2, y))
            y += 17
        p.setPen(NO_PEN)

    def _gear(self, p, x, a):
        v, y, n = self._v, self.GEAR_Y, self.TEETH
        path = QPainterPath()
        for i in range(n):
            for d, rad in ((-0.30, 29.5), (-0.17, 35.0), (0.17, 35.0), (0.30, 29.5)):
                t = a + (i + d) * 2 * math.pi / n
                q = QPointF(x + rad * math.cos(t), y + rad * math.sin(t))
                path.lineTo(q) if i or d > -0.3 else path.moveTo(q)
        path.closeSubpath()
        p.setPen(QPen(v["plate"], 1.6))
        p.setBrush(v["ink"])
        p.drawPath(path)
        p.setPen(NO_PEN)
        p.setBrush(v["plate"])
        for i in range(4):                                  # trous : la rotation se voit d'un coup d'œil
            t = a + i * math.pi / 2
            p.drawEllipse(QPointF(x + 17.5 * math.cos(t), y + 17.5 * math.sin(t)), 5.0, 5.0)
        p.drawEllipse(QPointF(x, y), 6.0, 6.0)

    def _melt(self, p):
        """Le fil qui coule sous la buse, puis s'enroule en petit tas."""
        v, cx = self._v, self.CX
        t = self._melted
        end = min(self.FLOOR, self.TIP + 60 * t)
        hot = blend(v["filament"], v["hot"], 0.75)
        if end >= self.FLOOR:
            grown = min(1.0, (t - 0.75) / 7)
            p.setBrush(v["filament"])
            p.setPen(QPen(blend(v["filament"], QColor(0, 0, 0), 0.3), 1.2))
            rows = 1 + int(grown * 3)
            for i in range(rows):
                rx = (13 + 25 * grown) * (1 - i / (rows + 1.2))
                p.drawEllipse(QPointF(cx + 2.5 * math.sin(i * 2.4), self.FLOOR - 1 - i * 6.5), rx, 5.5)
            end -= 5 + (rows - 1) * 6.5
        if not self.flowing():                              # plus rien ne sort : il reste le tas
            p.setPen(NO_PEN)
            return
        path, y = QPainterPath(QPointF(cx, self.TIP - 1)), self.TIP
        while y < end:
            y = min(end, y + 3)
            far = (y - self.TIP) / (self.FLOOR - self.TIP)
            path.lineTo(cx + 7 * far * far * math.sin(4.2 * t - 3.0 * far), y)
        pen = QPen(hot, 5.5)
        pen.setCapStyle(ROUND_CAP)
        p.setPen(pen)
        p.setBrush(NO_BRUSH)
        p.drawPath(path)

    action = prop(str, "action", _reset)
    active = prop(bool, "active", _begin)
    speed = prop(float, "speed")
    heat = prop(float, "heat")
    filament = prop(QColor, "filament")
    hot = prop(QColor, "hot")
    metal = prop(QColor, "metal")
    plate = prop(QColor, "plate")
    inner = prop(QColor, "inner")
    ink = prop(QColor, "ink")


class Sky(Moving):
    """Ciel étoilé qui tourne lentement autour de l'heure, sans jamais passer dessus."""
    start = {"level": 1.0, "zoom": 1.0, "clearWidth": 330.0, "clearHeight": 250.0}
    tints = ("#ffffff", "#ffffff", "#dfe9ff", "#c4d6ff", "#ffeccf")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setOpaquePainting(True)
        self._stars, self._for = [], None

    def _sow(self, w, h, z):
        rnd = random.Random(7)
        ax, ay = w / math.sqrt(2), h / math.sqrt(2)     # orbites à la forme de l'écran, coins compris
        hole = max(self._v["clearWidth"] * z / 2 / ax, self._v["clearHeight"] * z / 2 / ay)
        n = int(min(170, max(60, w * h / (z * z) / 3200)))
        self._stars = []
        for _ in range(n):
            near = rnd.random() ** 3                    # beaucoup de lointaines, quelques proches
            r = math.sqrt(hole * hole + rnd.random() * max(0.0, 1 - hole * hole))
            self._stars.append((ax * r, ay * r, rnd.uniform(0, 2 * math.pi), 2 * math.pi / (300 - 150 * near),
                                (1.0 + 1.7 * near) * z, 0.55 + 0.45 * near, rnd.uniform(0.5, 1.7), rnd.uniform(0, 6.3), QColor(rnd.choice(self.tints))))
        self._for = (w, h, z)

    def places(self):
        w, h, z = self.width(), self.height(), self._v["zoom"]
        if self._for != (w, h, z):
            self._sow(w, h, z)
        t = self._t
        for ax, ay, a, speed, r, light, beat, ph, c in self._stars:
            x, y = w / 2 + ax * math.cos(a + speed * t), h / 2 + ay * math.sin(a + speed * t)
            if -4 < x < w + 4 and -4 < y < h + 4:
                yield x, y, r, light * (0.78 + 0.22 * math.sin(beat * t + ph)), c

    def paint(self, p):
        p.fillRect(QRectF(0, 0, self.width(), self.height()), QColor(0, 0, 0))
        p.setRenderHint(ANTIALIAS)
        p.setPen(NO_PEN)
        for x, y, r, light, c in self.places():
            p.setBrush(c)
            if r > 1.9 * self._v["zoom"]:       # halo des plus proches
                for k, o in ((3.2, 0.10), (2.0, 0.18)):
                    p.setOpacity(o * light * self._v["level"])
                    p.drawEllipse(QPointF(x, y), r * k, r * k)
            p.setOpacity(light * self._v["level"])
            p.drawEllipse(QPointF(x, y), r, r)

    level = prop(float, "level")
    zoom = prop(float, "zoom")
    clearWidth = prop(float, "clearWidth")
    clearHeight = prop(float, "clearHeight")


def register():
    qml_register(Wave, "ZebuScenery", 1, 0, "Wave")
    qml_register(Feed, "ZebuScenery", 1, 0, "Feed")
    qml_register(Sky, "ZebuScenery", 1, 0, "Sky")
