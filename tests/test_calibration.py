"""Maillage et input shaper, par de vrais appuis, face au simulateur (messages au format de Klipper).

    xvfb-run python3 tests/test_calibration.py [rotation taille]
"""
import json
import os
import subprocess
import sys

import websocket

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

PORT, bad = 7333, 0
rot = int(sys.argv[1]) if len(sys.argv) > 1 else 0
size = tuple(int(x) for x in sys.argv[2].split("x")) if len(sys.argv) > 2 else (800, 480)
SHOT = os.environ.get("SHOTS")


def simulator(*opt):
    p = subprocess.Popen([os.environ.get("SIM_PY", sys.executable), f"{A.HERE}/tools/sim_moonraker.py", "--port", str(PORT), *opt],
                         stdout=subprocess.PIPE, text=True)
    p.stdout.readline()
    return p


def history():
    ws = websocket.create_connection(f"ws://127.0.0.1:{PORT}/websocket")
    ws.send(json.dumps({"jsonrpc": "2.0", "id": 9, "method": "sim.history", "params": {}}))
    r = {}
    while r.get("id") != 9:
        r = json.loads(ws.recv())
    ws.close()
    return r["result"]


synced, said = [], []
os.sync = lambda: synced.append(1)
sim = simulator()
q, pr, ui, v = build(size, PORT, "orange", rot)
cal = ui.cal
pr.toast.connect(lambda t, _k: said.append(t))


def walk(it):
    for c in it.childItems():
        if c.isVisible():
            yield c
            yield from walk(c)


def tap(label, prop="label", wait=350):
    hits = [c for c in walk(v.rootObject()) if c.property(prop) == label and c.isEnabled() and c.width() > 0]
    assert hits, f"« {label} » introuvable"
    p = hits[-1].mapToScene(QPointF(hits[-1].width() / 2, hits[-1].height() / 2))
    QTest.mouseClick(v, LEFT, NOMOD, QPoint(int(p.x()), int(p.y())))
    QTest.qWait(wait)


def until(cond, ms=12000):
    for _ in range(ms // 50):
        if cond():
            return True
        QTest.qWait(50)
    return False


def check(what, ok):
    global bad
    print(("  ok     " if ok else "  ÉCHEC  ") + what)
    bad += not ok


def shot(n):
    if SHOT:
        os.makedirs(SHOT, exist_ok=True)
        v.grabWindow().save(f"{SHOT}/{n}_{rot}.png")


try:
    QTest.qWait(2800)
    tap("Réglages")
    shot("menu")
    tap("Maillage du plateau", "title", 600)
    m = cal.mesh
    flat = [z for r in m["probed"] for z in r]
    check("maillage lu : 7 x 7 points, écart juste", (m["cols"], m["rows"]) == (7, 7) and abs(m["range"] - (max(flat) - min(flat))) < 1e-9)
    shot("relief")
    tap("De dessus")
    shot("dessus")
    tap("Relief")
    tap("chaud_70", wait=900)
    check("autre profil chargé", cal.mesh["name"] == "chaud_70")
    before = cal.mesh["min"]
    tap("Mesurer le plateau")
    shot("demande")
    check("la mesure demande confirmation", "BED_MESH" not in " ".join(h for h in history() if "PROFILE" not in h))
    tap("Mesurer", wait=200)
    check("mesure en cours", cal.task == "mesh")
    until(lambda: cal.task == "")
    QTest.qWait(700)
    h = history()
    i = h.index("BED_MESH_CALIBRATE METHOD=scan")
    check("origines d'abord, puis balayage sans contact pour une sonde Eddy", h[i - 1] == "G28")
    check("nouveau relief affiché", cal.mesh["name"] == "default" and cal.mesh["min"] != before)
    check("Enregistrer est proposé", cal.pending)
    shot("mesure")
    tap("Enregistrer")
    tap("Enregistrer", wait=600)
    check("enregistrement : SAVE_CONFIG envoyé, sans fausse erreur", "SAVE_CONFIG" in history()
          and not any("Disconnected" in x["t"] for x in pr.log))
    check("Klipper revient tout seul", until(lambda: pr.s["state"] == "standby") and not cal.pending)

    QTest.qWait(800)
    check("printer.cfg forcé sur le disque, puis annoncé", len(synced) >= 1 and "Enregistré et écrit sur le disque." in said)
    tap("Réglages")
    check("le menu montre le réglage actuel", cal.shaperSummary == "X MZV 48 Hz")
    tap("Input shaper", "title", 600)
    tap("Tester le capteur", wait=600)
    tap("Mesurer X et Y")
    tap("Mesurer", wait=900)
    check("progression affichée", cal.task == "shaper" and 0 < cal.progress < 1)
    shot("vibre")
    check("mesure finie", until(lambda: cal.task == "", 20000))
    QTest.qWait(500)
    r = cal.shaper["results"]
    check("filtre conseillé pour X et Y", (r["x"]["best"], r["x"]["freq"], r["y"]["best"], r["y"]["freq"]) == ("mzv", 52.4, "ei", 48.6))
    check("tableau complet, accélérations comprises", [(s["name"], s["accel"]) for s in r["x"]["list"]]
          == [("zv", 12300), ("mzv", 8400), ("ei", 7100), ("2hump_ei", 6600), ("3hump_ei", 5900)])
    c = r["x"]["curve"]
    check("courbe avant et après lue", len(c) == 220 and max(p[1] for p in c) == 1 and max(p[2] for p in c) < 0.5)
    shot("courbe")
    tap("Y   EI  48.6 Hz")
    shot("courbe_y")
    synced.clear(), said.clear()
    tap("Enregistrer")
    tap("Enregistrer", wait=600)
    until(lambda: pr.s["state"] == "standby")
    QTest.qWait(800)
    check("input shaper : même protection à l'enregistrement", len(synced) >= 1 and "Enregistré et écrit sur le disque." in said)
    pr.start("Vase_torsade_PETG_0.2.gcode")
    QTest.qWait(900)
    check("pendant une impression : tout est verrouillé", not cal.free)
    n = len(history())
    cal.measureMesh()
    cal.measureShaper("x")
    cal.save()
    QTest.qWait(300)
    check("et rien ne part", len(history()) == n)
    sim.kill()
    sim.wait()
    until(lambda: pr.s["state"] == "offline")
    sim = simulator("--bare")
    until(lambda: pr.s["state"] == "standby")
    QTest.qWait(700)
    check("machine sans capteur ni maillage : annoncé", not cal.shaper["available"] and not cal.meshReady
          and cal.shaperSummary == "Pas d'accéléromètre")
    shot("sans")
    check("aucune erreur dans les pages", not errors)
except AssertionError as e:
    shot("echec")
    check(str(e), False)
finally:
    sim.kill()
print("Tout est bon." if not bad else f"{bad} échec(s)")
sys.stdout.flush()
os._exit(bool(bad))
