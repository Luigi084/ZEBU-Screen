"""La surface ondule pendant l'impression, le ciel tourne pendant la veille, et rien ne tourne le reste du temps."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from capture import A, build, errors                             # noqa: E402
if A.QT == 6:
    from PyQt6.QtTest import QTest
else:
    from PyQt5.QtTest import QTest

PORT, bad = 7360, 0
count = {"Wave": 0, "Sky": 0}
for cls in (A.scenery.Wave, A.scenery.Sky):
    def counted(paint, name):
        def f(self, p):
            count[name] += 1
            paint(self, p)
        return f
    cls.paint = counted(cls.paint, cls.__name__)
sim = subprocess.Popen([os.environ.get("SIM_PY", sys.executable), f"{A.HERE}/tools/sim_moonraker.py", "--port", str(PORT),
                        "--state", "printing"], stdout=subprocess.PIPE, text=True)
sim.stdout.readline()
q, pr, ui, v = build((800, 480), PORT, "orange", 0)


def check(what, ok):
    global bad
    print(("  ok     " if ok else "  ÉCHEC  ") + what)
    bad += not ok


def walk(it):
    for c in it.childItems():
        yield c
        yield from walk(c)


def drawn(ms=1500):
    count.update(Wave=0, Sky=0)
    QTest.qWait(ms)
    return dict(count)


try:
    QTest.qWait(3500)
    item = v.rootObject().childItems()[0]
    wave = [c for c in walk(v.rootObject()) if isinstance(c, A.scenery.Wave)][0]
    sky = [c for c in walk(v.rootObject()) if isinstance(c, A.scenery.Sky)][0]
    n = drawn()
    check(f"impression : la surface ondule, le ciel dort {n}", n["Wave"] > 12 and n["Sky"] == 0)
    w, amp = wave.width(), 4 * wave._v["zoom"]
    ys = [wave.surface(x, w) for x in range(0, int(w))]
    check("ondulation légère, calme contre l'étiquette", 1.5 < max(ys) <= amp and -amp <= min(ys) < -1.5 and abs(wave.surface(w, w)) < 0.01)
    pr.pause()
    QTest.qWait(2500)
    n = drawn()
    check(f"pause : l'eau se calme {n}", n["Wave"] <= 2 and wave._v["amplitude"] == 0)
    pr.resume()
    QTest.qWait(2000)
    item.setProperty("asleep", True)
    QTest.qWait(1600)                       # l'eau met une seconde à se calmer
    n = drawn()
    check(f"veille : le ciel tourne, la vague s'arrête {n}", n["Sky"] > 12 and n["Wave"] <= 2)
    a = list(sky.places())
    check(f"{len(a)} étoiles à l'écran", 40 <= len(a) <= 120)
    over = 0
    for t in range(0, 900, 7):
        sky._t = float(t)
        over += sum(1 for x, y, r, *_ in sky.places() if abs(x - 400) < 118 and abs(y - 240) < 75)
    check("aucune ne passe sur l'heure en un quart d'heure", over == 0)
    num = [c for c in walk(v.rootObject()) if c.property("size") == 120][0]
    seen = set()
    for age in range(0, 700, 10):
        num.parentItem().setProperty("age", age)
        seen.add((round(num.x()), round(num.y())))
    check("l'heure dérive de quelques pixels", len(seen) > 20)
    ui.setStandbyStars(False)
    QTest.qWait(200)
    check("réglage « Heure seule »", not sky.isVisible() and drawn()["Sky"] == 0)
    ui.setStandbyStars(True)
    item.setProperty("asleep", False)
    QTest.qWait(300)
    n = drawn()
    check(f"réveil : le ciel s'arrête {n}", n["Sky"] == 0 and n["Wave"] > 12)
    check("aucune erreur dans les pages", not errors)
finally:
    sim.kill()
print("Tout est bon." if not bad else f"{bad} échec(s)")
sys.stdout.flush()
os._exit(bool(bad))
