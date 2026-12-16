"""Pilote l'interface contre le simulateur : captures, et appuis réels sur les touches.

    QT_QPA_PLATFORM=offscreen python3 tests/capture.py DOSSIER TAILLE PORT [theme] [page,page…] [rotation]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("QT_QUICK_BACKEND", "software")
os.environ.setdefault("XDG_CONFIG_HOME", "/tmp/zs-conf")
from zscreen import app as A                                    # noqa: E402
from zscreen.updater import Updater                              # noqa: E402
from zscreen.wifi import Wifi                                    # noqa: E402
if A.QT == 6:
    from PyQt6.QtCore import qInstallMessageHandler              # noqa: E402
else:
    from PyQt5.QtCore import qInstallMessageHandler              # noqa: E402
from zscreen.qt import QT, QFontDatabase, QGuiApplication, QQuickView, QTimer, QUrl, SIZE_ROOT  # noqa: E402


errors = []


def _log(_kind, _ctx, msg):
    if ".qml" in msg:
        errors.append(msg)
    print(msg, file=sys.stderr)


def build(size, port, theme="atelier", rot=0, night=False, lang="fr"):
    cfg = A.Config("/tmp/zs-conf/none.json")
    cfg.data["printers"] = [{"name": "CoreXY 300", "host": "127.0.0.1", "port": port}]
    cfg.data["theme"], cfg.data["rotation"] = theme, rot
    cfg.data["language"] = lang
    A.i18n.use(lang)
    cfg.data["night"]["enabled"] = night
    cfg.set = lambda k, v: (cfg.user.__setitem__(k, v), cfg.data.__setitem__(k, v))     # comme la vraie, sans fichier
    qInstallMessageHandler(_log)
    q = QGuiApplication(sys.argv[:1])
    for f in os.listdir(os.path.join(A.HERE, "assets")):
        if f.endswith(".ttf"):
            QFontDatabase.addApplicationFont(os.path.join(A.HERE, "assets", f))
    pr = A.Printer(cfg.data)
    ui = A.App(cfg, pr, night)
    v = QQuickView()
    v.engine().addImportPath(os.path.join(A.HERE, "qml"))
    v.rootContext().setContextProperty("app", ui)
    v.rootContext().setContextProperty("pr", pr)
    ui.upd = Updater(cfg, pr)
    v.rootContext().setContextProperty("upd", ui.upd)
    ui.net = Wifi()
    ui.cal = A.Calibration(pr)
    A.camera.register()
    A.scenery.register()
    ui.cam = A.camera.Camera(cfg, pr)
    ui.languageChanged.connect(ui.cam.changed)
    v.rootContext().setContextProperty("cam", ui.cam)
    ui.languageChanged.connect(ui.cal.changed)
    ui.languageChanged.connect(ui.cal.meshChanged)
    v.rootContext().setContextProperty("cal", ui.cal)
    v.rootContext().setContextProperty("net", ui.net)
    ui.languageChanged.connect(ui.upd.changed)
    v.setResizeMode(SIZE_ROOT)
    v.setSource(QUrl.fromLocalFile(os.path.join(A.HERE, "qml", "Main.qml")))
    v.resize(*size)
    v.show()
    ui.setPrinter(0)
    return q, pr, ui, v


if __name__ == "__main__":
    out, size, port = sys.argv[1], tuple(int(x) for x in sys.argv[2].split("x")), int(sys.argv[3])
    theme = sys.argv[4] if len(sys.argv) > 4 else "atelier"
    pages = sys.argv[5].split(",") if len(sys.argv) > 5 else list(A.PAGES)
    rot = int(sys.argv[6]) if len(sys.argv) > 6 else 0
    os.makedirs(out, exist_ok=True)
    q, pr, ui, v = build(size, port, theme, rot, lang=os.environ.get("ZLANG", "fr"))
    item = v.rootObject().childItems()[0]

    def snap(i=0):
        if i >= len(pages):
            q.quit()
            return
        item.setProperty("page", list(A.PAGES).index(pages[i]))
        QTimer.singleShot(1300, lambda: (v.grabWindow().save(f"{out}/{theme}_{size[0]}x{size[1]}_{pages[i]}.png"), snap(i + 1)))
    QTimer.singleShot(2500, snap)
    (q.exec if QT == 6 else q.exec_)()
    os._exit(0)
