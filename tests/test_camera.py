"""Caméra, par de vrais appuis, face à des flux HTTP simulés.

    xvfb-run python3 tests/test_camera.py [rotation taille]
"""
import json
import os
import subprocess
import sys
import time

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

PORT, bad = 7340, 0
rot = int(sys.argv[1]) if len(sys.argv) > 1 else 0
size = tuple(int(x) for x in sys.argv[2].split("x")) if len(sys.argv) > 2 else (800, 480)
SHOT = os.environ.get("SHOTS")
sim = subprocess.Popen([os.environ.get("SIM_PY", sys.executable), f"{A.HERE}/tools/sim_moonraker.py", "--port", str(PORT),
                        "--state", "printing"], stdout=subprocess.PIPE, text=True)
sim.stdout.readline()


def server(**p):
    ws = websocket.create_connection(f"ws://127.0.0.1:{PORT}/websocket")
    ws.send(json.dumps({"jsonrpc": "2.0", "id": 9, "method": "sim.cams", "params": p}))
    r = {}
    while r.get("id") != 9:
        r = json.loads(ws.recv())
    ws.close()
    return r["result"]


def check(what, ok):
    global bad
    print(("  ok     " if ok else "  ÉCHEC  ") + what)
    bad += not ok


# ---- adresses
C = A.camera.candidates
check("adresse relative : serveur web de la machine, puis port direct de Crowsnest",
      C({"service": "mjpegstreamer-adaptive", "stream_url": "/webcam2/?action=stream", "snapshot_url": ""}, "10.0.0.5")
      == ["http://10.0.0.5/webcam2/?action=stream", "http://10.0.0.5:8081/?action=stream"])
check("localhost devient l'adresse de l'imprimante",
      C({"stream_url": "http://127.0.0.1:8080/?action=stream"}, "10.0.0.5") == ["http://10.0.0.5:8080/?action=stream"])
check("camera-streamer : flux MJPEG du même serveur",
      C({"service": "webrtc-camerastreamer", "stream_url": "/webcam/webrtc", "snapshot_url": ""}, "h")[0] == "http://h/webcam/stream")
check("go2rtc : image du même serveur",
      C({"service": "webrtc-go2rtc", "stream_url": "http://h:1984/stream.html?src=a b", "snapshot_url": ""}, "h")[0]
      == "http://h:1984/api/stream.mjpeg?src=a+b")

q, pr, ui, v = build(size, PORT, "orange", rot)
cam, root = ui.cam, None


def walk(it):
    for c in it.childItems():
        if c.isVisible():
            yield c
            yield from walk(c)


def press(it, wait=350):
    p = it.mapToScene(QPointF(it.width() / 2, it.height() / 2))
    QTest.mouseClick(v, LEFT, NOMOD, QPoint(int(p.x()), int(p.y())))
    QTest.qWait(wait)


def tap(label, prop="label", wait=350):
    hits = [c for c in walk(v.rootObject()) if c.property(prop) == label and c.isEnabled() and c.width() > 0]
    assert hits, f"« {label} » introuvable"
    press(hits[-1], wait)


def views():
    return [c for c in walk(v.rootObject()) if c.property("counted") is not None]


def until(cond, ms=9000):
    for _ in range(ms // 50):
        if cond():
            return True
        QTest.qWait(50)
    return False


def shot(n):
    if SHOT:
        os.makedirs(SHOT, exist_ok=True)
        v.grabWindow().save(f"{SHOT}/{n}_{rot}.png")


try:
    QTest.qWait(3000)
    check("par défaut : la pièce 3D, et aucun flux ouvert", not cam.inPrint and not views() and not server()["hits"])
    tap("video", "icon")                    # bouton de la page, le dernier des deux
    check("impression : l'image arrive", until(lambda: cam.live))
    QTest.qWait(500)
    shot("impression")
    box = cam.box
    check("décodée à la taille affichée, pas plus", 0 < cam.image.width() <= box[0] * 2 and cam.image.height() <= box[1] + 1)
    n = []
    cam.frame.connect(lambda: n.append(1))
    t = time.time()
    QTest.qWait(3000)
    rate = len(n) / (time.time() - t)
    check(f"environ 10 images par seconde ({rate:.1f})", 8 <= rate <= 11.5)
    tap("printer-3d-nozzle", "icon")
    check("bouton : la pièce seule", not cam.inPrint and not views())
    QTest.qWait(2200)
    check("personne ne regarde : le flux est coupé", server()["open"] == 0 and cam.state == "idle")
    tap("video", "icon")                    # le bandeau ou l'image : même icône, le dernier est celui de la page
    check("la caméra revient", cam.inPrint and until(lambda: cam.live))

    press(views()[0])
    item = v.rootObject().childItems()[0]
    check("toucher l'image l'ouvre en grand", item.property("camera"))
    QTest.qWait(700)
    check("un seul flux ouvert", server()["open"] == 1 and len([x for x in views() if x.property("counted")]) == 1)
    shot("grand")
    tap("Pause", wait=900)
    check("pause depuis la caméra", pr.s["state"] == "paused")
    shot("pause")
    h = cam.box[1]
    press(views()[0])
    check("un appui : l'image prend toute la place", cam.box[1] > h)
    press(views()[0])
    server(mode="two")
    check("deuxième caméra ajoutée dans Fluidd : vue aussitôt", until(lambda: cam.names == ["Chambre", "Buse"]))
    QTest.qWait(500)
    tap("Buse", wait=900)
    check("caméra tournée de 90°, flux sans Content-Length", until(lambda: cam.live) and cam.image.height() > cam.image.width())
    shot("deux")
    server(fail=True)
    check("caméra en panne : annoncée", until(lambda: cam.message == "La caméra ne répond pas.", 14000))
    shot("panne")
    server(fail=False)
    check("et reprise toute seule", until(lambda: cam.live, 9000))
    tap("Retour")
    check("retour à la page", not item.property("camera"))

    server(mode="webrtc")
    n0 = len(server()["hits"])
    check("caméra WebRTC : lue par ses captures", until(lambda: cam.live and server()["hits"][-1] == "/cam1/snapshot"))
    QTest.qWait(1000)
    check("sans insister", len(server()["hits"]) - n0 < 14)
    server(mode="video")
    check("format illisible : expliqué", until(lambda: "snapshot" in cam.message))
    QTest.qWait(300)
    shot("format")

    server(mode="two")
    until(lambda: cam.live)
    item.setProperty("asleep", True)
    QTest.qWait(2500)
    check("en veille : le flux est coupé", server()["open"] == 0)
    item.setProperty("asleep", False)
    check("au réveil : il revient", until(lambda: cam.live))
    tap("Réglages")
    shot("menu")
    tap("Caméra", "title", 900)
    check("aperçu dans les réglages", until(lambda: cam.live))
    shot("reglages")
    tap("Chambre")
    check("choix retenu", ui.cfg.data["camera"]["name"] == "Chambre" and cam.current == 0)
    tap("5")
    check("cadence réglable", cam.rate == 5)
    tap("Pièce en 3D")
    check("affichage pendant l'impression réglable", not cam.inPrint)

    server(mode="off")
    check("caméra désactivée dans Fluidd : plus de bouton", until(lambda: not cam.available) and not
          [c for c in walk(v.rootObject()) if c.property("icon") == "video" and c.property("face") is not None])
    QTest.qWait(400)
    shot("aucune")
    server(mode="none")
    real = A.camera.absolute
    A.camera.absolute = lambda u, h: [f"http://{h}:{PORT + 100}/cam1/snapshot"]
    tap("Chercher à nouveau", wait=100)
    check("rien de déclaré : caméra trouvée à l'adresse habituelle", until(lambda: cam.names == ["Caméra"]))
    A.camera.absolute = real
    ui.setPrinter(0)
    QTest.qWait(100)
    check("changement de machine : liste remise à zéro", not cam.available)
    check("aucune erreur dans les pages", not errors)
except AssertionError as e:
    shot("echec")
    check(str(e), False)
finally:
    sim.kill()
print("Tout est bon." if not bad else f"{bad} échec(s)")
sys.stdout.flush()
os._exit(bool(bad))
