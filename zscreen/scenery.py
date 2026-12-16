"""Dessins animés : la surface de l'impression, qui ondule comme de l'eau, et le ciel de la veille.

Cadence basse et surfaces réduites : l'ordinateur de l'imprimante a mieux à faire.
"""
import math
import random
import time

from .qt import (ANTIALIAS, NO_PEN, SMOOTH_SCALE, STRETCH, Property, QColor, QImage, QPainterPath, QPen, QPointF,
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
    qml_register(Sky, "ZebuScenery", 1, 0, "Sky")
