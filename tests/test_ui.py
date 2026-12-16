"""Appuie pour de vrai sur les touches et vérifie ce que le simulateur a reçu.

    QT_QPA_PLATFORM=offscreen python3 tests/test_ui.py      (PyQt6)
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

import websocket

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from capture import A, build                                     # noqa: E402
if A.QT == 6:
    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtTest import QTest
    LEFT, NOMOD = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
else:
    from PyQt5.QtCore import QPoint, QPointF, Qt
    from PyQt5.QtTest import QTest
    LEFT, NOMOD = Qt.LeftButton, Qt.NoModifier

PORT = 7299
SHOT = os.environ.get("SHOTS")
sim = subprocess.Popen([os.environ.get("SIM_PY", sys.executable), os.path.join(A.HERE, "tools", "sim_moonraker.py"), "--port", str(PORT)],
                       stdout=subprocess.PIPE, text=True)
sim.stdout.readline()
probe = websocket.create_connection(f"ws://127.0.0.1:{PORT}/websocket")


def rpc(m, p=None):
    probe.send(json.dumps({"jsonrpc": "2.0", "id": 99999, "method": m, "params": p or {}}))
    while True:
        r = json.loads(probe.recv())
        if r.get("id") == 99999:
            return r.get("result")


def walk(it):
    for c in it.childItems():
        if c.isVisible():
            yield c
            yield from walk(c)


def find(v, label, icon=None, n=-1):
    hits = [c for c in walk(v.rootObject()) if c.property("label") == label and c.property("face") is not None
            and c.isEnabled() and (icon is None or c.property("icon") == icon)]
    assert hits, f"touche « {label} » introuvable"
    return hits[n]


def at(it):
    p = it.mapToScene(QPointF(it.width() / 2, it.height() / 2))
    return QPoint(int(p.x()), int(p.y()))


def tap(v, label, icon=None, wait=350, n=-1):
    QTest.mouseClick(v, LEFT, NOMOD, at(find(v, label, icon, n)))
    QTest.qWait(wait)


def shot(v, name):
    if SHOT:
        os.makedirs(SHOT, exist_ok=True)
        v.grabWindow().save(f"{SHOT}/{name}.png")


def check(what, ok):
    print(("  ok     " if ok else "  ÉCHEC  ") + what)
    check.bad += not ok


check.bad = 0
rot = int(sys.argv[1]) if len(sys.argv) > 1 else 0
size = tuple(int(x) for x in sys.argv[2].split("x")) if len(sys.argv) > 2 else (800, 480)
q, pr, ui, v = build(size, PORT, "carbone-vert", rot, lang="")
QTest.qWait(2500)
print(f"Qt{A.QT}, {size[0]}x{size[1]}, rotation {rot}")
try:
    st = lambda: pr.s
    tap(v, "Français")
    check("premier lancement : langue demandée puis appliquée", ui.language == "fr" and not ui.askLanguage
          and pr.heaters[0]["label"] == "Buse" and bool(find(v, "Réglages")))
    check("connexion, imprimante prête", st()["state"] == "standby")
    check("macros internes cachées", all(not m["name"].startswith("_") for m in pr.macros) and len(pr.macros) == 8)

    QTest.mousePress(v, LEFT, NOMOD, at(find(v, "Origines")))
    QTest.qWait(150)
    shot(v, f"appui_{rot}")
    QTest.mouseRelease(v, LEFT, NOMOD, at(find(v, "Origines")))
    QTest.qWait(1400)
    check("Origines envoie G28", "G28" in rpc("sim.history") and st()["homed"] == "xyz")

    tap(v, "Régler", n=0)
    for c in "999":
        tap(v, c, wait=60)
    check("Urgence accessible pendant une saisie", len([c for c in walk(v.rootObject()) if c.property("label") == "Urgence"]) == 2)
    check("999° refusé (maximum 310°)", not [c for c in walk(v.rootObject()) if c.property("label") == "Chauffer" and c.isEnabled()])
    for _ in "999":
        tap(v, "", "backspace-outline", wait=60)
    for c in "215":
        tap(v, c, wait=60)
    shot(v, f"pave_{rot}")
    tap(v, "Chauffer")
    check("pavé numérique : buse à 215°", "SET_HEATER_TEMPERATURE HEATER=extruder TARGET=215" in rpc("sim.history"))

    tap(v, "Déplacer")
    tap(v, "25", n=0)
    tap(v, "Y+", wait=700)
    check("Y+ de 25 mm", abs(st()["pos"][1] - 25) < 0.01)
    tap(v, "Y−", wait=300)
    tap(v, "Y−", wait=700)
    check("hors course : refusé et signalé", pr.log[-1]["err"] and "out of range" in pr.log[-1]["t"])
    shot(v, f"erreur_{rot}")

    tap(v, "Macros")
    tap(v, "CHANGER PEI")
    shot(v, f"confirme_{rot}")
    tap(v, "Retour")
    check("Retour n'exécute rien", "CHANGER_PEI" not in rpc("sim.history"))
    tap(v, "CHANGER PEI")
    tap(v, "Lancer", wait=600)
    check("fenêtre demandée par la macro", pr.prompt.get("title") == "Changement de plaque PEI")
    shot(v, f"macro_{rot}")
    tap(v, "Plaque en place", wait=600)
    check("sa touche lance la suite et la ferme", "SCAN_PLATEAU" in rpc("sim.history") and not pr.prompt)

    tap(v, "Accueil")
    tap(v, "Imprimer")
    pr.start("Vase_torsade_PETG_0.2.gcode")
    tap(v, "Accueil", wait=1800)
    check("impression lancée, aperçu chargé", st()["state"] == "printing" and pr.thumb != "")
    tap(v, "Ajuster")
    plus = [c for c in walk(v.rootObject()) if c.property("label") == "+" and c.property("face") is not None]
    QTest.mouseClick(v, LEFT, NOMOD, at(plus[0]))
    QTest.qWait(200)
    QTest.mouseClick(v, LEFT, NOMOD, at(plus[1]))
    QTest.qWait(900)
    check("Z +0,01 et vitesse 105 %", st()["zoff"] == 0.01 and st()["speed"] == 105)
    shot(v, f"ajuster_{rot}")
    tap(v, "Pause", wait=800)
    check("pause", st()["state"] == "paused")
    tap(v, "Reprendre", wait=800)
    tap(v, "Annuler")
    shot(v, f"annuler_{rot}")
    check("Annuler demande confirmation", st()["state"] == "printing")
    tap(v, "Annuler l'impression", wait=800)
    check("impression annulée", st()["state"] == "cancelled")
    tap(v, "Terminer", wait=800)
    check("retour à l'accueil", st()["state"] == "standby" and st()["file"] == "")

    tap(v, "Urgence", wait=900)
    check("arrêt d'urgence en un appui", st()["state"] == "error")
    tap(v, "Redémarrer le firmware", wait=5000)
    check("redémarrage du firmware", st()["state"] == "standby")

    tap(v, "Réglages")
    ui.setTheme("clair")
    QTest.qWait(300)
    shot(v, f"clair_{rot}")
    tap(v, "Deutsch")
    check("langue changée à chaud", bool(find(v, "Optionen")))
    check("thème changé à chaud", ui.theme["id"] == "clair")
    sim.kill()
    sim.wait()
    QTest.qWait(900)
    check("imprimante éteinte détectée", st()["state"] == "offline")
except AssertionError as e:
    shot(v, "echec")
    check(str(e), False)
finally:
    sim.kill()
print("Tout est bon." if not check.bad else f"{check.bad} échec(s)")
sys.stdout.flush()
os._exit(bool(check.bad))
