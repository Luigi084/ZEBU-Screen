"""Page Wi-Fi : appuis réels, clavier compris, face à un faux nmcli.

    xvfb-run python3 tests/test_wifi.py [rotation taille]
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = tempfile.mktemp()
os.environ.update(ZEBU_NMCLI=f"{HERE}/fake_nmcli.py", FAKE_NM=STATE)
sys.path.insert(0, HERE)
from capture import A, build, errors                                     # noqa: E402
if A.QT == 6:
    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtTest import QTest
    LEFT, NOMOD = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
else:
    from PyQt5.QtCore import QPoint, QPointF, Qt
    from PyQt5.QtTest import QTest
    LEFT, NOMOD = Qt.LeftButton, Qt.NoModifier

rot = int(sys.argv[1]) if len(sys.argv) > 1 else 0
size = tuple(int(x) for x in sys.argv[2].split("x")) if len(sys.argv) > 2 else (800, 480)
SHOT = os.environ.get("SHOTS")
bad = 0
q, pr, ui, v = build(size, 7998, "orange", rot)      # imprimante absente : les réglages restent accessibles
net = ui.net


def walk(it):
    for c in it.childItems():
        if c.isVisible():
            yield c
            yield from walk(c)


def press(it):
    p = it.mapToScene(QPointF(it.width() / 2, it.height() / 2))
    QTest.mouseClick(v, LEFT, NOMOD, QPoint(int(p.x()), int(p.y())))


def tap(label, prop="label", wait=250):
    hits = [c for c in walk(v.rootObject()) if c.property(prop) == label and c.isEnabled() and c.width() > 0]
    assert hits, f"« {label} » introuvable"
    press(hits[-1])
    QTest.qWait(wait)


def settle():
    for _ in range(100):
        QTest.qWait(60)
        if net.busy == "":
            return


def check(what, ok):
    global bad
    print(("  ok     " if ok else "  ÉCHEC  ") + what)
    bad += not ok


def shot(n):
    if SHOT:
        os.makedirs(SHOT, exist_ok=True)
        v.grabWindow().save(f"{SHOT}/{n}.png")


def st():
    return json.load(open(STATE, encoding="utf-8"))


def write(pw):
    for c in pw:
        if c.isdigit():
            if not any(x.property("label") == c for x in walk(v.rootObject())):
                tap("1 2 3 @")
            tap(c, wait=60)
        elif c in "-!":
            if not any(x.property("label") == c for x in walk(v.rootObject())):
                tap("1 2 3 @")
            tap(c, wait=60)
        else:
            if any(x.property("label") == "a b c" for x in walk(v.rootObject())):
                tap("a b c")
            if c.isupper():
                tap("arrow-up-bold", "icon", 60)
            tap(c, wait=60)


msgs = []
net.toast.connect(lambda t, k: msgs.append((k, t)))
try:
    QTest.qWait(2500)
    tap("Réglages")
    shot(f"menu_{rot}")
    check("le menu annonce le réseau actuel", net.summary == "Freebox: salon\\2")
    tap("Wi-Fi", "title", 400)
    settle()
    shot(f"wifi_{rot}")
    n = net.s["nets"]
    check("réseaux : un seul par nom, l'actuel d'abord, sans les réseaux cachés",
          [x["ssid"] for x in n] == ["Freebox: salon\\2", "Atelier", "Café ouvert", "Bureau"] and n[0]["signal"] == 82)
    check("adresse affichée", net.s["ip"] == "192.168.1.148")

    tap("Atelier", "text", 500)
    write("abc")
    check("mot de passe trop court : Connecter reste grisé",
          not [c for c in walk(v.rootObject()) if c.property("label") == "Connecter" and c.isEnabled()])
    shot(f"clavier_{rot}")
    write("defghij")
    tap("Connecter", wait=100)
    settle()
    check("mauvais mot de passe : message clair", msgs[-1] == ("error", "Mot de passe incorrect."))
    check("et rien n'est gardé", "Atelier" not in st()["saved"] and st()["cur"] == "Freebox: salon\\2")

    tap("Atelier", "text", 500)
    write("Zebu-2026!")
    tap("Connecter", wait=100)
    settle()
    check("bon mot de passe, tapé au clavier de l'écran : connecté", st()["cur"] == "Atelier" and msgs[-1] == ("info", "Connecté à Atelier"))
    shot(f"connecte_{rot}")
    tap("Café ouvert", "text", 500)
    tap("Connecter", wait=100)
    settle()
    check("réseau ouvert : pas de mot de passe demandé", st()["cur"] == "Café ouvert")
    tap("Freebox: salon\\2", "text", 500)
    tap("Connecter", wait=100)
    settle()
    check("réseau enregistré : reconnexion directe", st()["cur"] == "Freebox: salon\\2")
    tap("Atelier", "text", 500)
    tap("Oublier")
    tap("Oublier", wait=100)
    settle()
    check("oublier un réseau", "Atelier" not in st()["saved"])

    tap("Désactivé", wait=300)
    check("couper demande confirmation", st()["on"])
    tap("Couper", wait=100)
    settle()
    check("Wi-Fi coupé", not st()["on"] and net.summary == "Désactivé")
    tap("Activé", wait=100)
    QTest.qWait(3200)
    settle()
    check("Wi-Fi réactivé", st()["on"] and net.s["ssid"] != "")
    d = st()
    d["perm"] = "auth"
    json.dump(d, open(STATE, "w", encoding="utf-8"))
    net.scan()
    settle()
    check("droit manquant : réglages verrouillés", net.s["allowed"] is False)
    shot(f"interdit_{rot}")
    d["dev"], d["perm"] = False, "yes"
    json.dump(d, open(STATE, "w", encoding="utf-8"))
    net.scan()
    settle()
    check("pas de carte Wi-Fi : annoncé", net.summary == "Pas de carte Wi-Fi")
    check("aucune erreur dans les pages", not errors)
except AssertionError as e:
    shot("echec")
    check(str(e), False)
print("Tout est bon." if not bad else f"{bad} échec(s)")
sys.stdout.flush()
os._exit(bool(bad))
