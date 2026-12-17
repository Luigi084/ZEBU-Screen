"""Catalogue de thèmes : liste, téléchargement, mise à jour, retrait, et refus de tout ce qui est louche.

    xvfb-run python3 tests/test_themes.py [rotation taille]
"""
import base64
import hashlib
import json
import os
import shutil
import sys
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

TMP = tempfile.mkdtemp()
os.environ["XDG_CONFIG_HOME"] = TMP + "/conf"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from capture import A, build, errors                             # noqa: E402
from zscreen.config import DEPOT                                 # noqa: E402
from zscreen.qt import QColor, QImage                            # noqa: E402
if A.QT == 6:
    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtTest import QTest
    LEFT, NOMOD = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
else:
    from PyQt5.QtCore import QPoint, QPointF, Qt
    from PyQt5.QtTest import QTest
    LEFT, NOMOD = Qt.LeftButton, Qt.NoModifier

bad = 0
rot = int(sys.argv[1]) if len(sys.argv) > 1 else 0
size = tuple(int(x) for x in sys.argv[2].split("x")) if len(sys.argv) > 2 else (800, 480)
SHOT = os.environ.get("SHOTS")
WEB = TMP + "/web"
os.makedirs(WEB + "/themes/foret")
hits = []


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_a):
        hits.append(self.path)


srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=WEB))
threading.Thread(target=srv.serve_forever, daemon=True).start()


def check(what, ok):
    global bad
    print(("  ok     " if ok else "  ÉCHEC  ") + what)
    bad += not ok


def publish(*rows, form=1):
    with open(WEB + "/index.json", "w", encoding="utf-8") as f:
        json.dump({"format": form, "themes": rows}, f)


def row(tid, name, accent="#22cc88", image=None, **kw):
    return dict({"id": tid, "author": "Essai", "version": 1, "theme": {"name": name, "bg": "#101512", "text": "#f2f5f3", "accent": accent}, "image": image, "thumb": ""}, **kw)


def picture(color):
    im = QImage(800, 480, QImage.Format.Format_RGB32 if A.QT == 6 else QImage.Format_RGB32)
    im.fill(QColor(color))
    p = WEB + "/themes/foret/background.png"
    im.save(p)
    with open(p, "rb") as f:
        d = f.read()
    return {"file": "background.png", "sha256": hashlib.sha256(d).hexdigest(), "size": len(d)}, "data:image/png;base64," + base64.b64encode(d).decode()


def walk(it):
    for c in it.childItems():
        if c.isVisible():
            yield c
            yield from walk(c)


def press(it, wait=700):
    p = it.mapToScene(QPointF(it.width() / 2, it.height() / 2))
    QTest.mouseClick(v, LEFT, NOMOD, QPoint(int(p.x()), int(p.y())))
    QTest.qWait(wait)


def tap(label, prop="label", wait=700):
    hits_ = [c for c in walk(v.rootObject()) if c.property(prop) == label and c.isEnabled() and c.width() > 0]
    assert hits_, f"« {label} » introuvable"
    press(hits_[-1], wait)


def card(name):
    return [c for c in walk(v.rootObject()) if c.property("title") == name and c.property("mark") is not None]


def shot(n):
    if SHOT:
        os.makedirs(SHOT, exist_ok=True)
        v.grabWindow().save(f"{SHOT}/{n}_{rot}.png")


q, pr, ui, v = build(size, 7996, "orange", rot)         # imprimante absente : les thèmes restent accessibles
ui.cfg.data["themes_url"] = f"http://127.0.0.1:{srv.server_port}"
shop, said = ui.shop, []
pr.toast.connect(lambda t, _k: said.append(t))
try:
    QTest.qWait(1200)
    tap("Réglages")
    tap("Thème", "title")
    check("rien n'est demandé à Internet avant d'ouvrir le catalogue", not hits)
    tap("Plus de thèmes")
    check("catalogue absent : expliqué", shop.message == "Le catalogue n'est pas encore publié.")
    shot("absent")

    img, _ = picture("#123a24")
    evil = [row("../../x", "Chemin"), row("orange-x", "Image ailleurs", image={"file": "../../../etc/passwd", "sha256": "0" * 64}),
            row("mauvais", "Couleur", accent="red"), row("imbrique", "Imbriqué", theme={"name": {"a": 1}}), {"id": "vide"}, 42,
            row("pistage", "Pistage", thumb="http://exemple.invalid/x.jpg")]
    spy = row("espion", "Espion")
    spy["theme"].update(background_image="/etc/hostname", order=-5, font="Comic")
    publish(row("foret", "Forêt", image=img), row("citron", "Citron", accent="#e8d820"), spy, *evil)
    tap("Chercher à nouveau")
    names = [x["look"]["name"] for x in shop.items]
    check(f"lignes inutilisables écartées {names}", names == ["Forêt", "Citron", "Espion", "Pistage"])
    look = {x["id"]: x for x in shop.items}
    check("ni chemin, ni rang, ni police, ni vignette distante", look["espion"]["look"]["background_image"] == "" and look["espion"]["look"]["order"] == 100
          and look["espion"]["look"]["font"] == "Barlow" and look["pistage"]["thumb"] == "")
    shot("liste")
    press(card("Forêt")[0], 1200)
    check("un appui : téléchargé et appliqué", ui.theme["id"] == "foret" and os.path.isfile(ui.theme["background_image"]) and ui.cfg.data["theme"] == "foret")
    check("présent dans la liste des thèmes", "foret" in [t["id"] for t in ui.themes])
    shot("foret")

    first = ui.theme["background_image"]
    img2, _ = picture("#3a1224")
    publish(row("foret", "Forêt", image=img2, version=2), row("citron", "Citron", accent="#e8d820"))
    shop.load()
    QTest.qWait(600)
    check("nouvelle version signalée", [x["state"] for x in shop.items] == ["update", "new"])
    press(card("Forêt")[0], 1200)
    check("mise à jour : nouvelle image, l'ancienne effacée", ui.theme["background_image"] != first and not os.path.exists(first)
          and shop.items[0]["state"] == "have")

    publish(row("foret", "Forêt", image=dict(img2, sha256="1" * 64), version=3), row("citron", "Citron", accent="#e8d820"))
    shop.load()
    QTest.qWait(600)
    press(card("Forêt")[0], 1200)
    check("image modifiée en route : refusée, l'ancien thème reste", any("non téléchargé" in x for x in said) and ui.theme["id"] == "foret"
          and json.load(open(DEPOT + "/foret.json", encoding="utf-8"))["version"] == 2 and os.path.isfile(ui.theme["background_image"]))

    publish(form=2)
    shop.load()
    QTest.qWait(600)
    check("format plus récent : invite à mettre à jour", "plus récent" in shop.message)
    with open(WEB + "/index.json", "w") as f:
        f.write("{oups")
    shop.load()
    QTest.qWait(600)
    check("catalogue abîmé : expliqué", "illisible" in shop.message)
    srv.shutdown()
    srv.server_close()
    shop._rows = []
    shop.load()
    QTest.qWait(900)
    check("sans Internet : expliqué, les thèmes téléchargés restent", "Internet" in shop.message and [x["id"] for x in shop.items] == ["foret"])
    shot("horsligne")
    tap("delete-outline", "icon")
    shot("retirer")
    tap("Retirer")
    check("retiré : thème par défaut, plus aucun fichier", ui.theme["id"] == "atelier" and os.listdir(DEPOT) == [] and "foret" not in [t["id"] for t in ui.themes])
    tap("Retour")
    check("retour à la liste des thèmes", bool([c for c in walk(v.rootObject()) if c.property("label") == "Plus de thèmes"]))

    # aperçu en direct d'un fichier
    p = TMP + "/mien.json"
    mine = {"name": "Mien", "bg": "#101012", "text": "#ffffff", "accent": "#ff00aa"}
    json.dump(mine, open(p, "w"))
    ui.watchTheme(p)
    check("fichier suivi : appliqué", ui.theme["accent"] == "#ff00aa")
    QTest.qWait(50)
    json.dump(dict(mine, accent="#00aaff"), open(p, "w"))
    QTest.qWait(700)
    check("modifié : visible aussitôt", ui.theme["accent"] == "#00aaff")
    open(p, "w").write("{")
    QTest.qWait(700)
    check("fichier cassé : le dernier bon reste", ui.theme["accent"] == "#00aaff")
    check("rien n'est enregistré", ui.cfg.user.get("theme") == "atelier")
    check("aucune erreur dans les pages", not errors)
except AssertionError as e:
    shot("echec")
    check(str(e), False)
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print("Tout est bon." if not bad else f"{bad} échec(s)")
sys.stdout.flush()
os._exit(bool(bad))
