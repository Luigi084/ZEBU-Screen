"""Déplacements jusqu'au bout de la course, et réglages de la vague (niveau, hauteur dans l'étiquette)."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from capture import A, build, errors                             # noqa: E402
if A.QT == 6:
    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtTest import QTest
    LEFT, NOMOD = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
else:
    from PyQt5.QtCore import QPoint, QPointF, Qt
    from PyQt5.QtTest import QTest
    LEFT, NOMOD = Qt.LeftButton, Qt.NoModifier

PORT, bad = 7390, 0
PY = os.environ.get("SIM_PY", sys.executable)
sims = [subprocess.Popen([PY, f"{A.HERE}/tools/sim_moonraker.py", "--port", str(PORT + k), *o], stdout=subprocess.PIPE, text=True)
        for k, o in ((0, []), (1, ["--state", "printing"]))]
for s in sims:
    s.stdout.readline()
q, pr, ui, v = build((800, 480), PORT, "orange", 0)
said = []
pr.toast.connect(lambda t, _k: said.append(t))


def check(what, ok):
    global bad
    print(("  ok     " if ok else "  ÉCHEC  ") + what)
    bad += not ok


def walk(it):
    for c in it.childItems():
        if c.isVisible():
            yield c
            yield from walk(c)


def tap(label, prop="label", wait=700, n=-1):
    hits = [c for c in walk(v.rootObject()) if c.property(prop) == label and c.isEnabled() and c.width() > 0]
    assert hits, f"« {label} » introuvable"
    if os.environ.get("DBG"):
        print(label, [(c.mapToScene(QPointF(0, 0)).x(), c.mapToScene(QPointF(0, 0)).y(), c.width(), c.height()) for c in hits])
    p = hits[n].mapToScene(QPointF(hits[n].width() / 2, hits[n].height() / 2))
    QTest.mouseClick(v, LEFT, NOMOD, QPoint(int(p.x()), int(p.y())))
    QTest.qWait(wait)


def z():
    return pr._raw["toolhead"]["position"][2]


def stage():
    return [c for c in walk(v.rootObject()) if c.property("zNow") is not None and c.property("fill") is not None][0]


try:
    QTest.qWait(2500)
    tap("Déplacer")
    tap("home", "icon", 1500)
    check("origines faites : Z à 10", z() == 10)
    tap("50", n=0)                               # le premier : les pas ; l'autre est l'extrusion
    pad = [c for c in walk(v.rootObject()) if c.property("step") is not None][0]
    check(f"pas de 50 choisi ({pad.property('step')})", pad.property("step") == 50)
    seen = []
    for _ in range(4):
        tap("Z+", wait=900)
        seen.append(z())
    check(f"50 mm par appui, puis arrêt en fin de course {seen}", seen == [60, 110, 160, 180])
    tap("Z+", wait=900)
    check("au bout : rien n'est envoyé, c'est annoncé", z() == 180 and "Fin de course atteinte." in said)
    tap("Z−", wait=900)
    check("et dans l'autre sens", z() == 130)

    pr.connect_to({"name": "t", "host": "127.0.0.1", "port": PORT + 1})
    QTest.qWait(2500)
    tap("Accueil")
    st = stage()
    check("par défaut : niveau selon Z / hauteur finale, hauteur dans l'étiquette",
          abs(st.property("f") - pr.s["z"] / pr.s["zmax"]) < 1e-6 and st.property("zNow") == pr.s["z"])
    tap("Réglages")
    tap("Écran", "title")
    tap("Pourcentage")
    tap("Masquée")
    check("réglages retenus", ui.cfg.data["wave_level"] == "progress" and ui.cfg.data["wave_z"] is False)
    tap("Accueil")
    st = stage()
    check("niveau selon le pourcentage, étiquette sans hauteur", abs(st.property("f") - pr.s["progress"]) < 1e-6 and st.property("zNow") == 0)
    check("aucune erreur dans les pages", not errors)
except AssertionError as e:
    check(str(e), False)
finally:
    for s in sims:
        s.kill()
print("Tout est bon." if not bad else f"{bad} échec(s)")
sys.stdout.flush()
os._exit(bool(bad))
