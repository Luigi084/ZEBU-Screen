"""Point d'entrée : fenêtre QML, thème, réglages."""
import argparse
import os
import signal
import sys
from datetime import datetime

from . import APP_NAME, VERSION, i18n
from . import camera, scenery
from .calibration import Calibration
from .config import HERE, USER_DIR, Config, load_themes
from .icons import ICONS
from .printer import Printer
from .updater import Updater
from .wifi import Wifi
from .qt import (BLANK_CURSOR, QT, SIZE_ROOT, VIEW_ERROR, QFontDatabase, QGuiApplication, QObject,
                 QQuickView, QTimer, QUrl, Property, Signal, Slot)

PAGES = {
    "home": ("Home", "printer-3d", "PageAccueil.qml"),
    "heat": ("Heat", "thermometer", "PageTemperatures.qml"),
    "move": ("Move", "arrow-all", "PageDeplacer.qml"),
    "files": ("Files", "folder-outline", "PageFichiers.qml"),
    "macros": ("Macros", "play-box-multiple", "PageMacros.qml"),
    "settings": ("Settings", "cog", "PageReglages.qml"),
}


def minutes(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


class App(QObject):
    """Réglages de l'interface exposés au QML sous le nom « app »."""
    changed = Signal()
    themeChanged = Signal()
    tick = Signal()
    languageChanged = Signal()

    def __init__(self, cfg, printer, force_night=False):
        super().__init__()
        self.cfg, self.printer, self.force_night = cfg, printer, force_night
        self._themes = load_themes()
        if cfg.data["theme"] not in self._themes:
            cfg.data["theme"] = "atelier"
        self._cur = 0
        self._now = datetime.now()
        t = QTimer(self)
        t.setInterval(1000)
        t.timeout.connect(self._tick)
        t.start()

    def _tick(self):
        self._now = datetime.now()
        self.tick.emit()

    def _night(self):
        n = self.cfg.data["night"]
        if self.force_night:
            return True
        if not n.get("enabled"):
            return False
        a, b = minutes(n["start"]), minutes(n["end"])
        m = self._now.hour * 60 + self._now.minute
        return a <= m < b if a < b else (m >= a or m < b)

    def _pages(self):
        out = []
        for p in self.cfg.data["pages"]:
            if isinstance(p, str) and p in PAGES:
                label, icon, f = PAGES[p]
                out.append({"id": p, "label": label, "icon": icon,
                            "src": QUrl.fromLocalFile(os.path.join(HERE, "qml", f)).toString()})
            elif isinstance(p, dict) and p.get("file"):     # page personnelle
                f = os.path.join(USER_DIR, "pages", p["file"])
                out.append({"id": p["file"], "label": p.get("label", p["file"]),
                            "icon": p.get("icon", "grid"), "src": QUrl.fromLocalFile(f).toString()})
            else:
                print("Page inconnue ignorée :", p)
        return out or [{"id": "settings", "label": "Settings", "icon": "cog",
                        "src": QUrl.fromLocalFile(os.path.join(HERE, "qml", "PageReglages.qml")).toString()}]

    def _logo(self):
        p = os.path.expanduser(self.cfg.data["logo"] or "")
        return QUrl.fromLocalFile(p).toString() if p and os.path.isfile(p) else ""

    theme = Property("QVariantMap", lambda self: self._themes[self.cfg.data["theme"]], notify=themeChanged)
    themes = Property("QVariantList", lambda self: sorted(self._themes.values(), key=lambda t: (t["order"], t["name"])), constant=True)
    icons = Property("QVariantMap", lambda self: ICONS, constant=True)
    pages = Property("QVariantList", _pages, constant=True)
    quick = Property("QVariantList", lambda self: self.cfg.data["quick"], constant=True)
    logo = Property(str, _logo, constant=True)
    printers = Property("QVariantList", lambda self: self.cfg.data["printers"], constant=True)
    current = Property(int, lambda self: self._cur, notify=changed)
    rotation = Property(int, lambda self: int(self.cfg.data["rotation"]) % 360, notify=changed)
    nightEnabled = Property(bool, lambda self: bool(self.cfg.data["night"]["enabled"]), notify=changed)
    nightStart = Property(str, lambda self: self.cfg.data["night"]["start"], constant=True)
    nightEnd = Property(str, lambda self: self.cfg.data["night"]["end"], constant=True)
    words = Property("QVariantMap", lambda self: i18n.words(), notify=languageChanged)
    language = Property(str, lambda self: i18n.current(), notify=languageChanged)
    languages = Property("QVariantList", lambda self: i18n.available(), constant=True)
    askLanguage = Property(bool, lambda self: not self.cfg.data["language"], notify=languageChanged)
    nightLevel = Property(float, lambda self: float(self.cfg.data["night"]["level"]), constant=True)
    night = Property(bool, _night, notify=tick)
    standbyMin = Property(float, lambda self: float(self.cfg.data["standby_min"]), notify=changed)
    standbyPrinting = Property(bool, lambda self: bool(self.cfg.data["standby_printing"]), notify=changed)
    standbyStars = Property(bool, lambda self: bool(self.cfg.data["standby_stars"]), notify=changed)
    clock = Property(str, lambda self: self._now.strftime("%H:%M"), notify=tick)
    version = Property(str, lambda self: f"{APP_NAME} {VERSION}", constant=True)
    configPath = Property(str, lambda self: self.cfg.path, constant=True)

    @Slot(str)
    def setLanguage(self, lang):
        self.cfg.set("language", lang)
        i18n.use(lang)
        self.languageChanged.emit()
        self.printer.structure.emit()

    @Slot(str)
    def setTheme(self, tid):
        self.cfg.set("theme", tid)
        self.themeChanged.emit()

    @Slot(int)
    def setRotation(self, r):
        self.cfg.set("rotation", r % 360)
        self.changed.emit()

    @Slot(float)
    def setStandby(self, minutes_):
        self.cfg.set("standby_min", int(minutes_) if minutes_ == int(minutes_) else minutes_)
        self.changed.emit()

    @Slot(bool)
    def setStandbyPrinting(self, on):
        self.cfg.set("standby_printing", on)
        self.changed.emit()

    @Slot(bool)
    def setStandbyStars(self, on):
        self.cfg.set("standby_stars", on)
        self.changed.emit()

    @Slot(bool)
    def setNight(self, on):
        self.cfg.set("night", dict(self.cfg.data["night"], enabled=on))
        self.changed.emit()
        self.tick.emit()

    @Slot(int)
    def setPrinter(self, i):
        if 0 <= i < len(self.cfg.data["printers"]):
            self._cur = i
            self.printer.connect_to(self.cfg.data["printers"][i])
            self.changed.emit()


def main():
    ap = argparse.ArgumentParser(description=f"{APP_NAME} {VERSION}")
    ap.add_argument("--config", help="chemin du config.json")
    ap.add_argument("--host", help="adresse Moonraker, ex. 192.168.1.50 ou 192.168.1.50:7125")
    ap.add_argument("--size", help="mode fenêtre, ex. 800x480 ou 480x800")
    ap.add_argument("--theme")
    ap.add_argument("--night", action="store_true", help="force le mode nuit")
    a = ap.parse_args()

    signal.signal(signal.SIGINT, signal.SIG_DFL)
    cfg = Config(a.config)
    i18n.use(cfg.data["language"])
    if a.host:
        h, _, p = a.host.partition(":")
        cfg.data["printers"] = [{"name": h, "host": h, "port": int(p or 7125)}]
    if a.theme:
        cfg.data["theme"] = a.theme

    qapp = QGuiApplication(sys.argv[:1])
    for f in sorted(os.listdir(os.path.join(HERE, "assets"))):
        if f.endswith(".ttf"):
            QFontDatabase.addApplicationFont(os.path.join(HERE, "assets", f))
    if cfg.data["hide_cursor"] and not a.size:
        qapp.setOverrideCursor(BLANK_CURSOR)

    printer = Printer(cfg.data, own_presets="presets" in cfg.user)
    ui = App(cfg, printer, a.night)
    upd = Updater(cfg, printer)
    upd.restart.connect(qapp.quit)      # systemd relance aussitôt la nouvelle version
    camera.register()
    scenery.register()
    view = QQuickView()
    view.setTitle(APP_NAME)
    view.engine().addImportPath(os.path.join(HERE, "qml"))
    ui.languageChanged.connect(upd.changed)
    cal = Calibration(printer)
    ui.languageChanged.connect(cal.changed)
    ui.languageChanged.connect(cal.meshChanged)
    cam = camera.Camera(cfg, printer)
    ui.languageChanged.connect(cam.changed)
    net = Wifi()
    ui.languageChanged.connect(net.changed)
    ctx = view.rootContext()
    ctx.setContextProperty("app", ui)
    ctx.setContextProperty("pr", printer)
    ctx.setContextProperty("upd", upd)
    ctx.setContextProperty("net", net)
    ctx.setContextProperty("cal", cal)
    ctx.setContextProperty("cam", cam)
    view.setResizeMode(SIZE_ROOT)
    view.setSource(QUrl.fromLocalFile(os.path.join(HERE, "qml", "Main.qml")))
    if view.status() == VIEW_ERROR:
        sys.exit("Interface QML illisible (voir les messages ci-dessus).")
    if a.size:
        w, h = (int(v) for v in a.size.lower().split("x"))
        view.resize(w, h)
        view.show()
    else:
        view.setGeometry(qapp.primaryScreen().geometry())    # X11 sans gestionnaire de fenêtres
        view.showFullScreen()
    ui.setPrinter(0)
    if cfg.error:
        printer.toast.emit(cfg.error, "error")
    print(f"{APP_NAME} {VERSION} (Qt{QT})")
    # la vue doit disparaître avant les objets qu'elle affiche
    code = qapp.exec() if QT == 6 else qapp.exec_()
    cam._stop()
    del view
    sys.exit(code)
