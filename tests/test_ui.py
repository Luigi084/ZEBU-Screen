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
from capture import A, build, errors                                     # noqa: E402
if A.QT == 6:
    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtTest import QTest
    LEFT, NOMOD = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
else:
    from PyQt5.QtCore import QPoint, QPointF, Qt
    from PyQt5.QtTest import QTest
    LEFT, NOMOD = Qt.LeftButton, Qt.NoModifier

PORT = 7299
NOMAC = "nomacro" in sys.argv
SHOT = os.environ.get("SHOTS")
sim = subprocess.Popen([os.environ.get("SIM_PY", sys.executable), os.path.join(A.HERE, "tools", "sim_moonraker.py"), "--port", str(PORT)] + (["--no-filament-macros"] if NOMAC else []),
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
args = [a for a in sys.argv[1:] if a != "nomacro"]
rot = int(args[0]) if args else 0
size = tuple(int(x) for x in args[1].split("x")) if len(args) > 1 else (800, 480)
q, pr, ui, v = build(size, PORT, "carbone-vert", rot, lang="")
QTest.qWait(2500)
print(f"Qt{A.QT}, {size[0]}x{size[1]}, rotation {rot}")
try:
    st = lambda: pr.s
    tap(v, "Français")
    check("premier lancement : langue demandée puis appliquée", ui.language == "fr" and not ui.askLanguage
          and pr.heaters[0]["label"] == "Buse" and bool(find(v, "Réglages")))
    check("connexion, imprimante prête", st()["state"] == "standby")
    check("macros internes cachées", all(not m["name"].startswith("_") for m in pr.macros) and len(pr.macros) == (7 if NOMAC else 9))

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
    tap(v, "Changer PEI")
    check("macro PEI dans Déplacer : confirmation si elle n'en demande pas", "CHANGER_PEI" not in rpc("sim.history"))
    shot(v, f"pei_{rot}")
    tap(v, "Retour")
    said = []
    pr.toast.connect(lambda t, _k: said.append(t))
    tap(v, "Y−", wait=0)                         # deux appuis rapides : le second part avant le retour de Klipper
    tap(v, "Y−", wait=700)
    check("appuis rapides : arrêt en fin de course, rien de refusé",
          abs(st()["pos"][1]) < 0.01 and not any(e["err"] for e in pr.log) and bool(said))
    pr.gcode("G90\nG1 Y-5")
    QTest.qWait(700)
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
    tap(v, "Filament", wait=500)
    shot(v, f"filament_{rot}")
    tap(v, "PETG 230°")
    tap(v, "Charger", wait=600)
    shot(v, f"filament_chauffe_{rot}")
    check("charger : la buse chauffe d'abord", pr.filament["stage"] == "heat" and "G1 E" not in " ".join(rpc("sim.history")))
    tap(v, "Annuler", wait=500)
    QTest.qWait(1500)
    check("annuler pendant la chauffe : rien ne bouge", pr.filament["stage"] == "idle")
    tap(v, "Charger", wait=300)
    for _ in range(150):
        if pr.filament["stage"] == "done":
            break
        QTest.qWait(200)
    h = rpc("sim.history")
    if NOMAC:
        e = [x for x in h if x.startswith("G1 E")]
        check("chargement intégré : 60 mm puis 30 mm, par 50 au plus", e == ["G1 E50 F300", "G1 E10 F300", "G1 E30 F180"])
    else:
        check("votre macro de chargement est utilisée", "CHARGER_FILAMENT" in h and not any(x.startswith("G1 E") for x in h))
    check("fin annoncée", pr.filament == {"stage": "done", "action": "load"})
    shot(v, f"filament_fini_{rot}")
    tap(v, "Purger encore", wait=800)
    check("purger encore", "G1 E20 F300" in rpc("sim.history"))
    tap(v, "Décharger", wait=300)
    for _ in range(80):
        if pr.filament == {"stage": "done", "action": "unload"}:
            break
        QTest.qWait(200)
    h = rpc("sim.history")
    check("déchargement", ("G1 E-30 F600" in h) if NOMAC else "RETIRER_FILAMENT" in h)
    tap(v, "Retour")
    tap(v, "Imprimer")
    pr.start("Vase_torsade_PETG_0.2.gcode")
    tap(v, "Accueil", wait=1800)
    check("impression lancée, aperçu chargé", st()["state"] == "printing" and pr.thumb != "")
    root = v.rootObject().childItems()[0]
    ui.setStandbyPrinting(False)
    ui.setStandby(0.02)                  # 1,2 s
    QTest.qWait(1800)
    check("veille : l'écran reste allumé pendant l'impression", root.property("asleep") is False)
    ui.setStandbyPrinting(True)
    QTest.qWait(1800)
    check("veille permise pendant l'impression", root.property("asleep") is True)
    ui.setStandby(0)
    QTest.qWait(200)
    QTest.mouseClick(v, LEFT, NOMOD, QPoint(v.width() // 2, v.height() // 2))
    QTest.qWait(1500)
    check("veille sur jamais : elle ne revient pas, même après un appui", root.property("asleep") is False)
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
    tap(v, "Filament", wait=500)
    check("changement de filament en pause, à la température du print", bool(find(v, "Actuelle 230°")))
    tap(v, "Retour", wait=500)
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

    for page in ("Thème", "Wi-Fi", "Écran", "Mises à jour", "Système"):
        tap(v, "Réglages")
        QTest.mouseClick(v, LEFT, NOMOD, at([c for c in walk(v.rootObject()) if c.property("title") == page][0]))
        QTest.qWait(500)
        shot(v, f"reglage_{page}_{rot}")
        if page == "Écran":
            tap(v, "30 min")
            tap(v, "Rester allumé")
            check("veille réglée à l'écran", ui.cfg.data["standby_min"] == 30 and ui.cfg.data["standby_printing"] is False)
            shot(v, f"veille_{rot}")
        if page == "Thème":
            QTest.mouseClick(v, LEFT, NOMOD, at([c for c in walk(v.rootObject()) if c.property("text") == "Vert clair"][0]))
            QTest.qWait(300)
            check("thème choisi dans la liste", ui.theme["id"] == "vert-clair")
    tap(v, "Réglages")
    ui.setTheme("clair")
    QTest.qWait(300)
    shot(v, f"clair_{rot}")
    QTest.mouseClick(v, LEFT, NOMOD, at([c for c in walk(v.rootObject()) if c.property("title") == "Langue"][0]))
    QTest.qWait(400)
    tap(v, "Deutsch")
    check("langue changée à chaud", bool(find(v, "Optionen")))
    check("thème changé à chaud", ui.theme["id"] == "clair")
    check("aucune erreur dans les pages", not errors)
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
