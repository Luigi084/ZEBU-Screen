"""Les préchauffages viennent de Fluidd, sinon de Mainsail, sinon des valeurs par défaut.

    QT_QPA_PLATFORM=offscreen python3 tests/test_presets.py
"""
import json
import os
import subprocess
import sys

import websocket

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from zscreen.config import DEFAULTS                              # noqa: E402
from zscreen.printer import Printer                              # noqa: E402
from zscreen.qt import QT, QGuiApplication, QTimer               # noqa: E402

q = QGuiApplication(["t"])
bad = 0


def wait(ms):
    QTimer.singleShot(ms, q.quit)
    (q.exec if QT == 6 else q.exec_)()


def run(port, web, own=False, real=False, then=None):
    global bad
    sim = subprocess.Popen([os.environ.get("SIM_PY", sys.executable), f"{ROOT}/tools/sim_moonraker.py", "--port", str(port),
                            "--web", web] + (["--real-macros", "--state", "paused"] if real else []), stdout=subprocess.PIPE, text=True)
    sim.stdout.readline()
    pr = Printer(DEFAULTS, own)
    pr.connect_to({"name": "t", "host": "127.0.0.1", "port": port})
    wait(1500)
    got = pr.presets
    pr.preset(got[0])
    wait(500)
    if then:
        then(pr)
    ws = websocket.create_connection(f"ws://127.0.0.1:{port}/websocket")
    ws.send(json.dumps({"jsonrpc": "2.0", "id": 9, "method": "sim.history", "params": {}}))
    r = {}
    while r.get("id") != 9:
        r = json.loads(ws.recv())
    ws.close()
    pr.mr.stop()
    sim.kill()
    return got, r["result"]


def check(what, ok):
    global bad
    print(("  ok     " if ok else "  ÉCHEC  ") + what)
    bad += not ok


got, sent = run(7311, "fluidd")
check("Fluidd : noms et températures repris", [(p["name"], p["extruder"], p["heater_bed"]) for p in got]
      == [("PETG maison", 190, 70), ("ABS", 240, 98)])
check("une chauffe non cochée est laissée de côté", "chambre" not in got[0])
check("le bouton envoie les mêmes commandes que Fluidd", sent
      == ["SET_HEATER_TEMPERATURE HEATER=extruder TARGET=190", "SET_HEATER_TEMPERATURE HEATER=heater_bed TARGET=70", "M106 S0"])
got, _ = run(7312, "mainsail")
check("Mainsail : repris aussi", got == [{"name": "ASA", "extruder": 250, "chambre": 55}])
got, _ = run(7313, "")
check("aucun des deux : valeurs par défaut", got == DEFAULTS["presets"])
got, _ = run(7314, "fluidd", own=True)
check("config.json garde la priorité", got == DEFAULTS["presets"])

seen = {}


def filament(pr):
    seen.update(pei=pr.moveMacros, mats=pr.materials, heat=pr.macrosHeat)
    pr.gcode("CHANGEMENT_PEI")
    wait(500)
    seen["prompt"] = dict(pr.prompt)
    pr.gcode("RESPOND TYPE=command MSG=action:prompt_end")
    wait(400)
    seen["closed"] = not pr.prompt
    pr.gcode("M104 S0")                  # sans effet sur le simulateur
    pr.setTemp("extruder", 240)
    pr.setFan(40)
    wait(900)
    pr.startFilament("load", 230)
    wait(1500)
    seen.update(stage=pr.filament["stage"], target=pr.s["temps"]["extruder"]["target"], fan=pr.s["fan"])


got, sent = run(7315, "fluidd", real=True, then=filament)
check("macros PREHEAT_* : passent avant Fluidd", [p["name"] for p in got] == ["PLA", "PETG", "ABS"])
check("leurs températures sont lues", (got[2]["extruder"], got[2]["heater_bed"], got[2]["chambre"]) == (100, 98, 45))
check("CHANGEMENT_PEI : bouton dans Déplacer, sans double confirmation", seen["pei"][0] == {"name": "CHANGEMENT_PEI", "label": "Changement PEI", "ask": False})
b = seen["prompt"]
check("sa fenêtre : titre, trois lignes, Annuler et Lancer", b["title"] == "Changement PEI" and b["text"].count("\n") == 2
      and [(x["label"], x["gcode"], x["style"]) for x in b["footer"]]
      == [("Annuler", "RESPOND TYPE=command MSG=action:prompt_end", "secondary"), ("Lancer", "_PEI_LANCER BED=98.0 BUSE=100.0", "primary")])
check("Annuler la ferme", seen["closed"])
check("le bouton lance la macro, rien d'autre", sent[0] == "PREHEAT_PLA" and "TARGET=100" not in " ".join(sent))
check("page Filament : températures d'extrusion, pas celles du préchauffage",
      seen["mats"] == [{"name": "PLA", "temp": 210}, {"name": "PETG", "temp": 230}, {"name": "ABS", "temp": 245}])
check("macro qui chauffe seule : lancée directement", seen["heat"] and seen["stage"] == "done"
      and sent[sent.index("LOAD_FILAMENT") - 1].startswith("M106"))
check("en pause : buse et ventilateur remis comme avant", seen["target"] == 240 and seen["fan"] == 40)

# ordre réel d'une machine : la sonde de chambre est déclarée après les cartes
pr = Printer(DEFAULTS)
pr._objs = []
names = ["temperature_sensor btt_eddy_mcu", "temperature_sensor EBB36", "heater_bed", "temperature_sensor Chambre",
         "temperature_sensor Skipr", "extruder"]
pr._build_structure({n: None for n in names}, {})
check("sonde de chambre : 3e, juste après le plateau", [h["short"] for h in pr.heaters]
      == ["extruder", "heater_bed", "Chambre", "btt_eddy_mcu", "EBB36", "Skipr"])
pr._build_structure({n: None for n in names + ["heater_generic chauffage_chambre"]}, {})
check("chambre chauffée et sonde : le chauffage d'abord", [h["short"] for h in pr.heaters][2:4] == ["chauffage_chambre", "Chambre"])
print("Tout est bon." if not bad else f"{bad} échec(s)")
sys.stdout.flush()
os._exit(bool(bad))
