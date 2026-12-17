"""Bouton de la lumière : présent si la machine a toggle_led, et fidèle à l'état réel de la sortie."""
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

PORT, bad = 7370, 0
rot = int(sys.argv[1]) if len(sys.argv) > 1 else 0
size = tuple(int(x) for x in sys.argv[2].split("x")) if len(sys.argv) > 2 else (800, 480)
SHOT = os.environ.get("SHOTS")
PY = os.environ.get("SIM_PY", sys.executable)


def sim(port, *opt):
    p = subprocess.Popen([PY, f"{A.HERE}/tools/sim_moonraker.py", "--port", str(port), "--state", "printing", *opt], stdout=subprocess.PIPE, text=True)
    p.stdout.readline()
    return p


def check(what, ok):
    global bad
    print(("  ok     " if ok else "  ÉCHEC  ") + what)
    bad += not ok


def walk(it):
    for c in it.childItems():
        if c.isVisible():
            yield c
            yield from walk(c)


def keys():
    return [c for c in walk(v.rootObject()) if c.property("level") is not None and c.property("tint") is not None]


def press(it, wait=900):
    p = it.mapToScene(QPointF(it.width() / 2, it.height() / 2))
    QTest.mouseClick(v, LEFT, NOMOD, QPoint(int(p.x()), int(p.y())))
    QTest.qWait(wait)


def shot(n):
    if SHOT:
        os.makedirs(SHOT, exist_ok=True)
        v.grabWindow().save(f"{SHOT}/{n}_{rot}.png")


def elsewhere(line):
    ws = websocket.create_connection(f"ws://127.0.0.1:{PORT}/websocket")
    ws.send(json.dumps({"jsonrpc": "2.0", "id": 9, "method": "printer.gcode.script", "params": {"script": line}}))
    while json.loads(ws.recv()).get("id") != 9:
        pass
    ws.close()


sims = [sim(PORT), sim(PORT + 1, "--no-light")]
q, pr, ui, v = build(size, PORT, os.environ.get("ZTHEME", "orange"), rot)
try:
    QTest.qWait(2500)
    check("toggle_led présente : un bouton dans le bandeau", len(keys()) == 1)
    k = keys()[0]
    check("intensité lue au démarrage", k.property("level") == 0.3 and k.property("icon") == "lightbulb-on")
    shot("30")
    seen = []
    for _ in range(4):
        press(k)
        seen.append(k.property("level"))
        if seen[-1] in (0.0, 1.0):
            shot(f"{seen[-1] * 100:.0f}")
    check(f"appuis : 60, 100, éteint, 30 {seen}", seen == [0.6, 1.0, 0.0, 0.3])
    elsewhere("TOGGLE_LED")
    QTest.qWait(900)
    check("changée depuis Fluidd ou une macro : le bouton suit", k.property("level") == 0.6)
    item = v.rootObject().childItems()[0]
    item.setProperty("camera", True)
    QTest.qWait(600)
    check("aussi sur la caméra en grand", len(keys()) == 2)
    press(keys()[-1])
    check("et il agit", pr.s["light"] == 1.0)
    shot("camera")
    item.setProperty("camera", False)

    # formes de macros : sortie, LED adressable, sortie inconnue
    pr._objs = ["gcode_macro Toggle_Led2", "output_pin caselight", "neopixel barre"]
    for text, want in (("\n{% if 1 %}\n    SET_PIN PIN=caselight VALUE={POWER}", "output_pin caselight"),
                       ("\nSET_PIN VALUE=1 PIN=CaseLight", "output_pin caselight"),
                       ("\nSET_LED LED=barre RED=1 GREEN=1 BLUE=1", "neopixel barre"), ("\nled_on", "")):
        pr._gcodes = {"TOGGLE_LED2": text}
        check(f"source de « {text.split()[-1]} » : {want or 'inconnue'}", pr._light_source() == want)
    pr._light_src, pr._raw = "neopixel barre", {"neopixel barre": {"color_data": [[0.0, 0.5, 0.2, 0.0]]}}
    check("LED adressable : intensité lue", pr._light_level() == 0.5)

    # changement de plaque : noms français et anglais
    for name, label in (("CHANGEMENT_PEI", "Changement PEI"), ("CHANGE_PEI", "Change PEI"), ("change_pei", "Change PEI"), ("PEI_CHANGE", "PEI change")):
        pr._objs, pr._gcodes = ["gcode_macro " + name], {name.upper(): '\nRESPOND TYPE=command MSG="action:prompt_begin x"'}
        check(f"{name} : bouton « {label} » dans Déplacer", pr.moveMacros == [{"name": name, "label": label, "ask": False}])

    pr.connect_to({"name": "t", "host": "127.0.0.1", "port": PORT + 1})
    QTest.qWait(2500)
    check("machine sans toggle_led : pas de bouton", pr.s["state"] == "printing" and not keys())
    check("aucune erreur dans les pages", not errors)
finally:
    for p in sims:
        p.kill()
print("Tout est bon." if not bad else f"{bad} échec(s)")
sys.stdout.flush()
os._exit(bool(bad))
