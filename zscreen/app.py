"""Point d'entrée : fenêtre QML, thème, réglages."""
import argparse
import json
import os
import signal
import sys
from datetime import datetime
from types import SimpleNamespace

from . import APP_NAME, VERSION, i18n
from . import camera, scenery
from .calibration import Calibration
from .catalog import Catalog
from .config import DEFAULTS, HERE, USER_DIR, Config, load_themes
from .icons import ICONS
from .printer import Printer
from .theme import complete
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


WATCHED = "_apercu"


class App(QObject):
    """Réglages de l'interface exposés au QML sous le nom « app »."""
    changed = Signal()
    themeChanged = Signal()
    themesChanged = Signal()
    tick = Signal()
    languageChanged = Signal()

    def __init__(self, cfg, printer, force_night=False):
        super().__init__()
        self.cfg, self.printer, self.force_night = cfg, printer, force_night
        self._themes = load_themes()
        if cfg.data["theme"] not in self._themes:
            cfg.data["theme"] = DEFAULTS["theme"]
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
    themes = Property("QVariantList", lambda self: sorted(self._themes.values(), key=lambda t: (t["order"], t["name"])), notify=themesChanged)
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
    waveLevel = Property(str, lambda self: self.cfg.data["wave_level"], notify=changed)
    waveZ = Property(bool, lambda self: bool(self.cfg.data["wave_z"]), notify=changed)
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
        if tid == WATCHED:
            self.cfg.data["theme"] = tid    # un aperçu ne s'enregistre pas
        else:
            self.cfg.set("theme", tid)
        self.themeChanged.emit()

    def theme_of(self, tid):
        return self._themes.get(tid)

    def reloadThemes(self):
        watched = self._themes.get(WATCHED)
        self._themes = load_themes()
        if watched:
            self._themes[WATCHED] = watched
        self.themesChanged.emit()

    def showTheme(self, raw, folder=""):
        """Aperçu d'un thème brut (dict), sans rien enregistrer. Renvoie (erreurs, avertissements)."""
        t, errors, warns = complete(raw, WATCHED, folder)
        if not errors:
            self._themes[WATCHED] = t
            self.cfg.data["theme"] = WATCHED
            self.themesChanged.emit()
            self.themeChanged.emit()
        return errors, warns

    def watchTheme(self, path):
        """Suit un fichier de thème : chaque enregistrement se voit aussitôt."""
        seen = [None]

        def look():
            try:
                m = os.stat(path).st_mtime_ns
                if m == seen[0]:
                    return
                seen[0] = m
                with open(path, encoding="utf-8") as f:
                    errors, warns = self.showTheme(json.load(f), os.path.dirname(os.path.abspath(path)))
            except (OSError, ValueError) as e:
                errors, warns = [str(e)], []
            for x in errors + warns:
                print("thème :", x, flush=True)
            if errors:
                self.printer.toast.emit(errors[0], "error")
        self._watch = QTimer(self)
        self._watch.setInterval(300)
        self._watch.timeout.connect(look)
        self._watch.start()
        look()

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
    @Slot(str)
    def setWaveLevel(self, how):
        self.cfg.set("wave_level", "progress" if how == "progress" else "height")
        self.changed.emit()

    @Slot(bool)
    def setWaveZ(self, on):
        self.cfg.set("wave_z", on)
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


def create_screen(cfg, night=False):
    """Construit l'interface complète sans l'afficher : « view » est une QQuickView prête à montrer ou à intégrer.

    Sert au programme, aux tests, et aux outils qui veulent un aperçu fidèle (créateur de thèmes).
    Garder l'objet renvoyé aussi longtemps que la vue.
    """
    for f in sorted(os.listdir(os.path.join(HERE, "assets"))):
        if f.endswith(".ttf"):
            QFontDatabase.addApplicationFont(os.path.join(HERE, "assets", f))
    camera.register()
    scenery.register()
    s = SimpleNamespace(cfg=cfg, printer=Printer(cfg.data, own_presets="presets" in cfg.user))
    s.ui = App(cfg, s.printer, night)
    s.updater, s.wifi = Updater(cfg, s.printer), Wifi()
    s.calibration, s.camera, s.catalog = Calibration(s.printer), camera.Camera(cfg, s.printer), Catalog(cfg, s.ui)
    for sig in (s.updater.changed, s.calibration.changed, s.calibration.meshChanged, s.camera.changed, s.wifi.changed, s.catalog.changed):
        s.ui.languageChanged.connect(sig)
    s.view = QQuickView()
    s.view.setTitle(APP_NAME)
    s.view.engine().addImportPath(os.path.join(HERE, "qml"))
    for name, obj in (("app", s.ui), ("pr", s.printer), ("upd", s.updater), ("net", s.wifi), ("cal", s.calibration), ("cam", s.camera),
                      ("shop", s.catalog)):
        s.view.rootContext().setContextProperty(name, obj)
    s.view.setResizeMode(SIZE_ROOT)
    s.view.setSource(QUrl.fromLocalFile(os.path.join(HERE, "qml", "Main.qml")))
    return s


def main():
    ap = argparse.ArgumentParser(description=f"{APP_NAME} {VERSION}")
    ap.add_argument("--config", help="chemin du config.json")
    ap.add_argument("--host", help="adresse Moonraker, ex. 192.168.1.50 ou 192.168.1.50:7125")
    ap.add_argument("--size", help="mode fenêtre, ex. 800x480 ou 480x800")
    ap.add_argument("--theme", help="identifiant d'un thème, ou fichier .json suivi en direct pendant qu'on le modifie")
    ap.add_argument("--night", action="store_true", help="force le mode nuit")
    a = ap.parse_args()

    signal.signal(signal.SIGINT, signal.SIG_DFL)
    cfg = Config(a.config)
    i18n.use(cfg.data["language"])
    if a.host:
        h, _, p = a.host.partition(":")
        cfg.data["printers"] = [{"name": h, "host": h, "port": int(p or 7125)}]
    watched = a.theme if a.theme and a.theme.endswith(".json") else ""
    if a.theme and not watched:
        cfg.data["theme"] = a.theme

    qapp = QGuiApplication(sys.argv[:1])
    if cfg.data["hide_cursor"] and not a.size:
        qapp.setOverrideCursor(BLANK_CURSOR)

    scr = create_screen(cfg, night=a.night)
    ui, printer, view = scr.ui, scr.printer, scr.view
    scr.updater.restart.connect(qapp.quit)      # systemd relance aussitôt la nouvelle version
    if view.status() == VIEW_ERROR:
        sys.exit("Interface QML illisible (voir les messages ci-dessus).")
    if watched:
        ui.watchTheme(watched)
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
    scr.camera._stop()
    del view, scr.view
    sys.exit(code)
