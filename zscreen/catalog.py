"""Catalogue de thèmes : liste publiée sur GitHub, installée d'un appui.

Un thème téléchargé n'est que des couleurs et, parfois, une image : rien n'est exécuté, tout est contrôlé.
"""
import hashlib
import json
import os
import re
import threading
import urllib.error
import urllib.request

from .config import DEFAULTS, DEPOT
from .i18n import tr
from .qt import READ_ONLY, Property, QBuffer, QByteArray, QImageReader, QObject, Signal, Slot
from .theme import complete

FORMAT = 1
MAX_INDEX, MAX_IMAGE, MAX_SIDE = 4 * 1024 * 1024, 1536 * 1024, 2048
ID = re.compile(r"[a-z0-9][a-z0-9-]{1,39}")
IMAGE = re.compile(r"background\.(png|jpg)")


def fetch(url, limit):
    req = urllib.request.Request(url, headers={"User-Agent": "ZEBU-Screen"})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError("trop gros")
    return data


def entry(e):
    """Une ligne du catalogue, contrôlée ; None si elle est inutilisable."""
    try:
        tid, raw = e["id"], dict(e["theme"])
        if not ID.fullmatch(tid) or not all(isinstance(v, (str, int, float)) for v in raw.values()):
            return None
        raw.pop("background_image", None)               # le seul chemin accepté est celui qu'on écrit soi-même
        for k in ("order", "font", "font_display"):      # place dans la liste et polices : celles de ZEBU Screen
            raw.pop(k, None)
        t, errors, _ = complete(raw, tid)
        if errors:
            return None
        img = e.get("image")
        if img and not (IMAGE.fullmatch(img["file"]) and re.fullmatch(r"[0-9a-f]{64}", img["sha256"])):
            return None
        thumb = e.get("thumb") or ""
        return {"id": tid, "raw": raw, "look": t, "image": img, "version": int(e.get("version", 1)), "author": str(e.get("author", ""))[:40],
                "thumb": thumb if re.match(r"data:image/jpeg;base64,[A-Za-z0-9+/=]+$", thumb) and len(thumb) < 40000 else ""}
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def check_image(data, img):
    if hashlib.sha256(data).hexdigest() != img["sha256"]:
        raise ValueError("image modifiée en route")
    ba = QByteArray(data)
    buf = QBuffer(ba)
    buf.open(READ_ONLY)
    r = QImageReader(buf)
    if bytes(r.format()).decode() not in ("png", "jpeg", "jpg") or not 0 < r.size().width() <= MAX_SIDE or not 0 < r.size().height() <= MAX_SIDE:
        raise ValueError("image refusée")


def write(path, data):
    with open(path + ".tmp", "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(path + ".tmp", path)


def installed():
    """Thèmes déjà téléchargés : identifiant -> contenu du fichier."""
    out = {}
    for fn in sorted(os.listdir(DEPOT)) if os.path.isdir(DEPOT) else []:
        if fn.endswith(".json"):
            try:
                with open(os.path.join(DEPOT, fn), encoding="utf-8") as f:
                    out[fn[:-5]] = json.load(f)
            except (OSError, ValueError):
                pass
    return out


class Catalog(QObject):
    changed = Signal()
    itemsChanged = Signal()
    _listed = Signal(object, str)
    _got = Signal(str, str)

    def __init__(self, cfg, ui):
        super().__init__()
        self.cfg, self.ui = cfg, ui
        self._rows, self._state, self._busy = [], "idle", ""
        self._listed.connect(self._on_listed)
        self._got.connect(self._on_got)

    def _url(self, path):
        return self.cfg.data["themes_url"].rstrip("/") + "/" + path

    @Slot()
    def load(self):
        if self._state == "loading":
            return
        self._state = "loading"
        self.changed.emit()

        def work():
            try:
                d = json.loads(fetch(self._url("index.json"), MAX_INDEX))
                if int(d["format"]) > FORMAT:
                    self._listed.emit(None, "format")
                else:
                    self._listed.emit([x for x in map(entry, d["themes"][:500]) if x], "")
            except urllib.error.HTTPError as e:
                self._listed.emit(None, "empty" if e.code == 404 else "net")
            except OSError:
                self._listed.emit(None, "net")
            except Exception:
                self._listed.emit(None, "bad")
        threading.Thread(target=work, daemon=True).start()

    def _on_listed(self, rows, err):
        self._state = err or "ready"
        if rows is not None:
            self._rows = rows
        self.itemsChanged.emit()
        self.changed.emit()

    @Slot(str)
    def get(self, tid):
        """Télécharge (ou met à jour) puis applique."""
        e = next((x for x in self._rows if x["id"] == tid), None)
        if not e or self._busy:
            return
        self._busy = tid
        self.changed.emit()

        def work():
            try:
                os.makedirs(DEPOT, exist_ok=True)
                raw = dict(e["raw"], author=e["author"], version=e["version"])
                if e["image"]:
                    data = fetch(self._url(f"themes/{tid}/{e['image']['file']}"), MAX_IMAGE)
                    check_image(data, e["image"])
                    # nom lié au contenu : une image mise à jour n'est pas confondue avec l'ancienne
                    raw["background_image"] = f"{tid}-{e['image']['sha256'][:8]}.{e['image']['file'].rpartition('.')[2]}"
                    write(os.path.join(DEPOT, raw["background_image"]), data)
                write(os.path.join(DEPOT, tid + ".json"), json.dumps(raw, ensure_ascii=False, indent=2).encode())
                self._sweep(tid, raw.get("background_image"))
                self._got.emit(tid, "")
            except Exception as err:
                self._got.emit(tid, str(err)[:80] or "?")
        threading.Thread(target=work, daemon=True).start()

    @staticmethod
    def _sweep(tid, keep=None):
        for fn in os.listdir(DEPOT):
            if re.fullmatch(re.escape(tid) + r"-[0-9a-f]{8}\.(png|jpg)", fn) and fn != keep:
                os.remove(os.path.join(DEPOT, fn))

    def _on_got(self, tid, err):
        self._busy = ""
        if err:
            self.ui.printer.toast.emit(tr("Theme not downloaded: %1", err), "error")
        else:
            self.ui.reloadThemes()
            self.ui.setTheme(tid)
            self.itemsChanged.emit()
        self.changed.emit()

    @Slot(str)
    def remove(self, tid):
        if tid not in installed():
            return
        if self.cfg.data["theme"] == tid:
            self.ui.setTheme(DEFAULTS["theme"])
        os.remove(os.path.join(DEPOT, tid + ".json"))
        self._sweep(tid)
        self.ui.reloadThemes()
        self.itemsChanged.emit()

    def _items(self):
        have, out = installed(), []
        for e in self._rows:
            mine = have.pop(e["id"], None)
            state = "new" if mine is None else "update" if e["version"] > int(mine.get("version", 1)) else "have"
            out.append({"id": e["id"], "look": e["look"], "author": e["author"], "thumb": e["thumb"], "state": state})
        for tid, raw in have.items():                   # retirés du catalogue, ou catalogue injoignable : restent supprimables
            t = self.ui.theme_of(tid)
            if t:
                out.append({"id": tid, "look": t, "author": str(raw.get("author", "")), "thumb": t["background_url"], "state": "have"})
        return out

    def _message(self):
        return {"loading": tr("Reading the catalogue…"), "net": tr("No Internet connection, or GitHub does not answer."),
                "empty": tr("The catalogue is not published yet."), "bad": tr("The catalogue is unreadable."),
                "format": tr("This catalogue needs a newer ZEBU Screen: install the update.")}.get(self._state, "")

    items = Property("QVariantList", _items, notify=itemsChanged)
    message = Property(str, _message, notify=changed)
    loading = Property(bool, lambda self: self._state == "loading", notify=changed)
    busy = Property(str, lambda self: self._busy, notify=changed)
