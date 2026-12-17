"""Motifs de fond dessinés par l'écran (clé « pattern », qml/Patterns.js).

    QT_QPA_PLATFORM=offscreen python3 tests/test_patterns.py
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from capture import build, errors                                # noqa: E402
from zscreen.qt import QImage, QTimer                            # noqa: E402
from zscreen.theme import PATTERNS, complete                     # noqa: E402

bad = 0


def check(what, ok):
    global bad
    print(("ok      " if ok else "ÉCHEC   ") + what)
    bad += not ok


BASE = {"name": "Motif", "bg": "#2a2f35", "text": "#f0f2ef", "accent": "#43d9a4"}

# ---------------------------------------------------------------- règles
t, e, w = complete(dict(BASE, pattern="honeycomb", pattern_relief=70, pattern_scale=150), "m")
check("motif connu accepté", not e and not w and t["pattern"] == "honeycomb" and t["pattern_relief"] == 70)
t, e, w = complete(dict(BASE, pattern="zigzag"), "m")
check("motif inconnu : ignoré, avec un avertissement", not e and t["pattern"] == "" and any("pattern" in x for x in w))
t, e, w = complete(dict(BASE, pattern=3), "m")
check("motif qui n'est pas un nom : refusé", bool(e))
t, e, w = complete(dict(BASE, pattern_relief=101), "m")
check("relief hors limites : refusé", bool(e))
t, e, w = complete(dict(BASE, pattern_scale=49), "m")
check("taille hors limites : refusée", bool(e))
check("sans motif : rien ne change", complete(BASE, "m")[0]["pattern"] == "")

# ---------------------------------------------------------------- rendu
q, pr, ui, v = build((800, 480), 9)                 # pas d'imprimante : seul le fond compte ici
img = os.path.join(tempfile.mkdtemp(), "fond.png")
red = QImage(64, 64, QImage.Format.Format_RGB32 if hasattr(QImage, "Format") else QImage.Format_RGB32)
red.fill(0xFFFF0000)
red.save(img)


def pixel(im, x, y):
    c = im.pixelColor(x, y)
    return c.red(), c.green(), c.blue()


def look(name):
    """Couleurs de la zone libre à droite de la barre, sous le bandeau."""
    im = v.grabWindow()
    return {pixel(im, x, y) for x in range(420, 780, 7) for y in range(140, 470, 7)}


steps = []
for kind in PATTERNS:
    steps.append((kind, dict(BASE, pattern=kind, background_image=img)))
steps.append(("image seule", dict(BASE, background_image=img)))


def run(i=0):
    if i >= len(steps):
        check("aucune erreur QML", not errors)
        q.quit()
        return
    name, raw = steps[i]
    e, _ = ui.showTheme(raw, "")
    check(f"{name} : thème accepté", not e)

    def after():
        colors = look(name)
        if name == "image seule":
            check("image seule : l'image est affichée", (255, 0, 0) in colors)
        else:
            check(f"{name} : le motif remplace l'image", (255, 0, 0) not in colors)
            check(f"{name} : le motif est dessiné (plusieurs teintes)", len(colors) > 3)
        run(i + 1)
    QTimer.singleShot(900, after)


QTimer.singleShot(800, run)
q.exec()
sys.stdout.flush()
os._exit(bool(bad))                   # sans démonter l'interface : ce serait une pluie de faux messages d'erreur
