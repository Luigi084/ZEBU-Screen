"""Extrudeur animé (avec des macros qui chauffent elles-mêmes) et réglage des ventilateurs.

    xvfb-run python3 tests/test_filament.py [rotation taille]
"""
import os
import subprocess
import sys
import time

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

PORT, bad = 7380, 0
rot = int(sys.argv[1]) if len(sys.argv) > 1 else 0
size = tuple(int(x) for x in sys.argv[2].split("x")) if len(sys.argv) > 2 else (800, 480)
sim = subprocess.Popen([os.environ.get("SIM_PY", sys.executable), f"{A.HERE}/tools/sim_moonraker.py", "--port", str(PORT),
                        "--real-macros", "--slow-macros"], stdout=subprocess.PIPE, text=True)
sim.stdout.readline()
q, pr, ui, v = build(size, PORT, "orange", rot)


def check(what, ok):
    global bad
    print(("  ok     " if ok else "  ÉCHEC  ") + what)
    bad += not ok


def walk(it, every=False):
    for c in it.childItems():
        if every or c.isVisible():
            yield c
            yield from walk(c, every)


def labelled(label):
    return [c for c in walk(v.rootObject()) if c.property("label") == label and c.isEnabled() and c.width() > 0]


def press(it, wait=600):
    p = it.mapToScene(QPointF(it.width() / 2, it.height() / 2))
    QTest.mouseClick(v, LEFT, NOMOD, QPoint(int(p.x()), int(p.y())))
    QTest.qWait(wait)


def tap(label, which=-1, wait=600):
    hits = labelled(label)
    assert hits, f"« {label} » introuvable"
    press(hits[which], wait)


def until(cond, ms=20000):
    for _ in range(ms // 50):
        if cond():
            return True
        QTest.qWait(50)
    return False


def feed():
    return [c for c in walk(v.rootObject(), True) if isinstance(c, A.scenery.Feed)][0]


def says(text):
    return any(c.property("text") == text for c in walk(v.rootObject()))


try:
    check("imprimante prête", until(lambda: pr.s["state"] == "standby"))
    tap("Filament")
    for label, action in (("Charger", "load"), ("Décharger", "unload")):
        tap(label, wait=400)
        f = feed()
        if action == "load":
            check("la macro chauffe : poulies arrêtées, température lue dans la macro", pr.filament["stage"] == "move" and not pr.filament["hot"]
                  and pr.filament["target"] == 230 and not f._v["running"] and says("La buse chauffe à 230°"))
            check("filament engagé, pas plus bas", f.tip() == f.GEAR_Y + 6)
        check("température atteinte mais pas stable : annoncé, poulies arrêtées", until(lambda: says("Stabilisation de la température")) and not f._v["running"])
        check(f"{label} : les poulies partent quand l'extrudeur bouge vraiment", until(lambda: f._v["running"]) and abs(pr.feed) == 11.7 and pr.filament["stage"] == "move")
        began = time.monotonic()
        a, t = f.tip(), f._travel
        QTest.qWait(700)
        if action == "load":
            check("le filament descend", f.tip() > a and f._travel > t)
            check("puis coule sous la buse", until(f.flowing, 5000))
        else:
            check("le filament remonte", f.tip() < a and f._travel < t and not f.flowing())
        done = until(lambda: pr.filament["stage"] == "done", 9000)
        lasted = time.monotonic() - began
        check(f"fin : avec l'extrudeur, pas avant ({lasted:.1f} s pour 5)", done and 4.3 < lasted < 6 and not f._v["running"])
    tap("Retour")

    tap("Chauffe")
    tap("Ventilateurs")
    ids = [(x["id"], x["auto"]) for x in pr.fans]
    check(f"réglables d'abord, automatiques ensuite {ids}", ids == [("fan", False), ("fan_generic extraction", False), ("output_pin ventilo_carte", False), ("heater_fan hotend_fan", True)])
    speed = lambda o: pr.s["fans"][o]["v"]
    tap("50 %", 0)
    check("pièce à 50 %", until(lambda: speed("fan") == 50, 3000))
    tap("+", 0)
    check("puis 60 %", until(lambda: speed("fan") == 60, 3000))
    tap("\u2212", 0)
    tap("\u2212", 0)
    check("puis 40 %", until(lambda: speed("fan") == 40, 3000))
    tap("100 %", 1)
    check("ventilateur nommé à 100 %, avec son régime", until(lambda: speed("fan_generic extraction") == 100, 3000) and pr.s["fans"]["fan_generic extraction"]["rpm"] == 5200)
    tap("Arrêt", 0)
    check("arrêt", until(lambda: speed("fan") == 0, 3000))
    pr.setFanSpeed("output_pin ventilo_carte", 30)
    check("sortie à l'échelle 0-255", until(lambda: speed("output_pin ventilo_carte") == 30, 3000))
    pr.setFanSpeed("heater_fan hotend_fan", 0)
    QTest.qWait(600)
    check("celui de la tête reste à Klipper", speed("heater_fan hotend_fan") == 100)
    tap("Températures")
    check("retour aux températures", bool(labelled("Régler")))
    check("aucune erreur dans les pages", not errors)
except AssertionError as e:
    check(str(e), False)
finally:
    sim.kill()
print("Tout est bon." if not bad else f"{bad} échec(s)")
sys.stdout.flush()
os._exit(bool(bad))
