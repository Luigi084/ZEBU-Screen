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


def run(port, web, own=False):
    global bad
    sim = subprocess.Popen([os.environ.get("SIM_PY", sys.executable), f"{ROOT}/tools/sim_moonraker.py", "--port", str(port),
                            "--web", web], stdout=subprocess.PIPE, text=True)
    sim.stdout.readline()
    pr = Printer(DEFAULTS, own)
    pr.connect_to({"name": "t", "host": "127.0.0.1", "port": port})
    wait(1500)
    got = pr.presets
    pr.preset(got[0])
    wait(500)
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
print("Tout est bon." if not bad else f"{bad} échec(s)")
sys.stdout.flush()
os._exit(bool(bad))
