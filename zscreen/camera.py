"""Caméra : liste fournie par Moonraker, images lues en MJPEG ou image par image.

Rien n'est lu tant qu'aucune page ne montre la caméra : ni réseau, ni processeur.
"""
import base64
import re
import threading
import time
import urllib.parse
import urllib.request

from .i18n import tr
from .qt import (ANTIALIAS, READ_ONLY, SMOOTH, Property, QBuffer, QByteArray, QImageReader, QObject,
                 QPainterPath, QQuickPaintedItem, QRectF, QSize, QTimer, QTransform, Signal, Slot, qml_register)

LOCAL = ("localhost", "127.0.0.1", "::1", "0.0.0.0")
MAX_JPEG = 16 * 1024 * 1024
TIMEOUT = 6
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def candidates(cam, host):
    """Adresses à essayer, dans l'ordre. C'est la réponse de la caméra qui dit si c'est un flux ou une image."""
    stream, snap, service = cam.get("stream_url") or "", cam.get("snapshot_url") or "", cam.get("service") or ""
    if "camerastreamer" in service:         # WebRTC illisible ici ; le même serveur donne aussi du MJPEG
        order = [re.sub(r"/webrtc/?$", "/stream", stream), snap]
    elif "go2rtc" in service:
        u = urllib.parse.urlsplit(stream)
        src = urllib.parse.parse_qs(u.query).get("src", [""])[0]
        q = urllib.parse.urlencode({"src": src})
        order = [snap] + ([f"{u.scheme}://{u.netloc}/api/{p}?{q}" for p in ("stream.mjpeg", "frame.jpeg")] if src and u.netloc else [])
    elif "mjpeg" in service or "action=stream" in stream or not service:
        order = [stream, snap]
    else:
        order = [snap, stream]
    out = []
    for url in order:
        for full in absolute(url, host):
            if full not in out:
                out.append(full)
    return out


def absolute(url, host):
    """Une adresse relative passe par le serveur web de la machine, ou en direct par le port de Crowsnest."""
    url = url.strip()
    if not url:
        return []
    h = f"[{host}]" if ":" in host else host
    if not re.match(r"\w+://", url):
        path = "/" + url.lstrip("/")
        out = [f"http://{h}{path}"]
        m = re.match(r"/webcam([2-4]?)(/.*)?$", path)
        if m:
            out.append(f"http://{h}:{8079 + int(m.group(1) or 1)}{m.group(2) or '/'}")
        return out
    u = urllib.parse.urlsplit(url)
    if u.scheme not in ("http", "https"):
        return []
    if u.hostname in LOCAL:                 # « localhost » vu depuis l'imprimante, pas depuis cet écran
        port = f":{u.port}" if u.port else ""
        auth = u.netloc.rpartition("@")[0]
        url = u._replace(netloc=(auth + "@" if auth else "") + h + port).geturl()
    return [url]


def fetch(url, timeout=TIMEOUT):
    u = urllib.parse.urlsplit(url)
    head = {"User-Agent": "ZEBU-Screen"}
    if u.username is not None:
        pair = f"{urllib.parse.unquote(u.username)}:{urllib.parse.unquote(u.password or '')}"
        head["Authorization"] = "Basic " + base64.b64encode(pair.encode()).decode()
        url = u._replace(netloc=u.netloc.rpartition("@")[2]).geturl()
    return _opener.open(urllib.request.Request(url, headers=head), timeout=timeout)


def parts(resp):
    """Images JPEG d'un flux multipart, avec ou sans Content-Length."""
    m = re.search(r'boundary="?([^";]+)', resp.headers.get("Content-Type", ""))
    mark = b"--" + (m.group(1).strip().lstrip("-").encode() if m else b"")
    while True:
        size, head = None, False
        while True:                         # en-têtes de l'image
            line = resp.readline(4096)
            if not line:
                return
            if line.strip() == b"":
                if head:
                    break
                continue
            k, _, val = line.partition(b":")
            if k.strip().lower() in (b"content-type", b"content-length"):
                head = True
                if k.strip().lower() == b"content-length":
                    size = int(val)
        if size is not None:
            if not 0 <= size <= MAX_JPEG:
                return
            data = resp.read(size)
            if len(data) < size:
                return
        else:
            data = bytearray()
            while True:
                line = resp.readline(65536)
                if not line or len(data) > MAX_JPEG:
                    return
                if line.startswith(b"--") and line.lstrip(b"-").startswith(mark.lstrip(b"-")) and data[:2] == b"\xff\xd8":
                    break
                data += line
        if data:
            yield bytes(data)


def decode(data, box, cover, rotation=0, flip_h=False, flip_v=False):
    """JPEG → image déjà à la taille affichée : bien moins de travail sur un petit ordinateur."""
    ba = QByteArray(data)
    buf = QBuffer(ba)
    buf.open(READ_ONLY)
    r = QImageReader(buf)
    s = r.size()
    bw, bh = box if rotation % 180 == 0 else box[::-1]
    if s.isValid() and s.width() and s.height() and bw and bh:
        k = (max if cover else min)(bw / s.width(), bh / s.height())
        if k < 1:
            r.setScaledSize(QSize(max(1, round(s.width() * k)), max(1, round(s.height() * k))))
    img = r.read()
    if img.isNull():
        return None
    if rotation or flip_h or flip_v:        # même ordre que Fluidd et Mainsail : tourner, puis retourner
        t = QTransform()
        t.scale(-1 if flip_h else 1, -1 if flip_v else 1)
        t.rotate(rotation)
        img = img.transformed(t)
    return img


class _Reader(threading.Thread):
    def __init__(self, owner, cam, urls):
        super().__init__(daemon=True)
        self.owner, self.cam, self.urls = owner, cam, urls
        self.stop = threading.Event()
        self.waiting = False                # image donnée, pas encore affichée

    def say(self, what, value):
        if not self.stop.is_set():
            try:
                self.owner._event.emit(self, what, value)
            except RuntimeError:            # application en cours de fermeture
                self.stop.set()

    def show(self, data):
        if self.waiting:
            return True                     # l'écran est en retard : on saute, on n'empile pas
        o, c = self.owner, self.cam
        img = decode(data, o.box, o.cover, c["rotation"], c["flip_h"], c["flip_v"])
        if img is None:
            return False
        self.waiting = True
        self.say("frame", img)
        return True

    def pace(self):
        return 1 / max(1, min(self.owner.fps, self.cam["fps"] or 60))

    def play(self, url):
        """Renvoie « image » si au moins une image est passée, sinon « format »."""
        seen, due = False, 0.0
        while not self.stop.is_set():
            t0 = time.monotonic()
            with fetch(url) as resp:
                kind = resp.headers.get_content_type()
                if kind.startswith("multipart/"):
                    for data in parts(resp):
                        if self.stop.is_set():
                            return "image"
                        now = time.monotonic()
                        if now < due:
                            continue
                        due = max(due + self.pace(), now - self.pace())   # tient la moyenne demandée
                        if self.show(data):
                            seen = True
                    return "image" if seen else "format"
                if not kind.startswith("image/"):
                    return "image" if seen else "format"
                data = resp.read(MAX_JPEG)
            if not self.show(data):
                return "image" if seen else "format"
            seen = True
            self.stop.wait(max(0.05, max(self.pace(), 0.2) - (time.monotonic() - t0)))
        return "image"

    def run(self):
        while not self.stop.is_set():
            why = "silent"
            for url in self.urls:
                try:
                    res = self.play(url)
                except Exception:           # réseau, HTTP, flux coupé
                    res = "silent"
                if self.stop.is_set():
                    return
                if res == "image":
                    why = "cut"
                    break
                if res == "format":
                    why = "format"
            self.say("error", why)
            self.stop.wait(1 if why == "cut" else 3)


class Camera(QObject):
    changed = Signal()
    frame = Signal()
    _event = Signal(object, str, object)
    _found = Signal(object)

    def __init__(self, cfg, printer):
        super().__init__()
        self.cfg, self.pr = cfg, printer
        self.cams, self._cur = [], 0
        self.image, self.state, self._why = None, "idle", ""
        self.box, self.cover = (0, 0), False
        self._watch, self._reader = 0, None
        self._event.connect(self._on_event)
        self._found.connect(self._on_found)
        printer.webcams.connect(self._on_list)
        self._linger = QTimer(self)         # passer d'une page à l'autre ne coupe pas le flux
        self._linger.setSingleShot(True)
        self._linger.setInterval(1500)
        self._linger.timeout.connect(self._stop)

    fps = property(lambda self: self._opt("fps", 10))

    def _opt(self, k, default):
        return self.cfg.data["camera"].get(k, default)

    def _set(self, k, v):
        # n'écrit que ce qui a été choisi : le reste suit les valeurs par défaut
        self.cfg.set("camera", dict(self.cfg.user.get("camera") or {}, **{k: v}))

    # ------------------------------------------------------------ liste
    def _on_list(self, rows):
        """rows : réponse de Moonraker ; None quand on change de machine."""
        if rows is None:
            self._use([])
            return
        own = self.pr.info.get("camera")
        if own:
            rows = [{"name": "", "stream_url": own}]
        if rows:
            self._use([c for c in rows if c.get("enabled", True)])
            return
        self._use([])
        host = self.pr.info.get("host", "127.0.0.1")

        def look():                         # rien de déclaré : l'adresse habituelle de Crowsnest répond-elle ?
            cam = {"name": "", "stream_url": "/webcam/?action=stream", "snapshot_url": "/webcam/?action=snapshot"}
            for url in absolute(cam["snapshot_url"], host):
                try:
                    with fetch(url, 3) as r:
                        if r.headers.get_content_type().startswith("image/"):
                            self._found.emit((host, cam))
                            return
                except Exception:
                    pass
        threading.Thread(target=look, daemon=True).start()

    def _on_found(self, hc):
        if hc[0] == self.pr.info.get("host", "127.0.0.1") and not self.cams:
            self._use([hc[1]])

    def _use(self, rows):
        cams = [{"name": c.get("name") or "", "urls": candidates(c, self.pr.info.get("host", "127.0.0.1")),
                 "rotation": int(c.get("rotation") or 0) % 360, "fps": int(c.get("target_fps") or 0),
                 "flip_h": bool(c.get("flip_horizontal")), "flip_v": bool(c.get("flip_vertical"))} for c in rows]
        if cams == self.cams:
            return
        self.cams = cams
        names = [c["name"] for c in cams]
        self._cur = names.index(self._opt("name", "")) if self._opt("name", "") in names else 0
        self._restart()

    # ------------------------------------------------------------ lecture
    def _stop(self):
        if self._reader:
            self._reader.stop.set()
            self._reader = None
        self.image, self.state, self._why = None, "idle", ""
        self.frame.emit()
        self.changed.emit()

    def _restart(self):
        self._stop()
        if self._watch > 0 and self.cams:
            self.state = "wait"
            c = self.cams[self._cur]
            self._reader = _Reader(self, c, c["urls"])
            self._reader.start()
        self.changed.emit()

    def _on_event(self, reader, what, value):
        if reader is not self._reader:
            return
        if what == "frame":
            self.image = value
            reader.waiting = False
            self.frame.emit()
            new = ("live", "")
        else:
            new = ("wait", "") if value == "cut" else ("error", value)
            if value != "cut":
                self.image = None
                self.frame.emit()
        if new != (self.state, self._why):
            self.state, self._why = new
            self.changed.emit()

    @Slot(bool)
    def watch(self, on):
        """Une vue caméra apparaît ou disparaît."""
        self._watch = max(0, self._watch + (1 if on else -1))
        if not self._watch:
            self._linger.start()
            return
        self._linger.stop()
        if not self._reader:
            self._restart()

    @Slot(float, float, bool)
    def fit(self, w, h, cover):
        self.box, self.cover = (max(0, round(w)), max(0, round(h))), cover

    @Slot(int)
    def select(self, i):
        if 0 <= i < len(self.cams) and i != self._cur:
            self._cur = i
            self._set("name", self.cams[i]["name"])
            self._restart()

    @Slot()
    def search(self):
        self.pr.load_webcams()

    @Slot(bool)
    def setPrint(self, on):
        self._set("print", on)
        self.changed.emit()

    @Slot(int)
    def setFps(self, n):
        self._set("fps", n)
        self.changed.emit()

    def _names(self):
        return [c["name"] or (tr("Camera") if len(self.cams) == 1 else f"{tr('Camera')} {i + 1}") for i, c in enumerate(self.cams)]

    def _message(self):
        if self.state == "wait":
            return tr("Waiting for the image…")
        if self.state == "error":
            return tr("This camera only sends a video format that cannot be shown here. Give it a snapshot address in Fluidd or Mainsail.") \
                if self._why == "format" else tr("The camera does not answer.")
        return ""

    available = Property(bool, lambda self: bool(self.cams), notify=changed)
    names = Property("QVariantList", _names, notify=changed)
    current = Property(int, lambda self: self._cur, notify=changed)
    live = Property(bool, lambda self: self.state == "live", notify=changed)
    message = Property(str, _message, notify=changed)
    inPrint = Property(bool, lambda self: bool(self._opt("print", False)), notify=changed)
    rate = Property(int, lambda self: int(self.fps), notify=changed)
    summary = Property(str, lambda self: ", ".join(self._names()) or tr("None found"), notify=changed)


class CameraFrame(QQuickPaintedItem):
    """Dernière image reçue, entière ou recadrée (cover), coins arrondis."""
    sourceChanged = Signal()
    coverChanged = Signal()
    radiusChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._src, self._cover, self._radius = None, False, 0.0

    def _set_src(self, s):
        self._src = s
        if s is not None:
            s.frame.connect(self.refresh)
        self.sourceChanged.emit()

    def _set_cover(self, v):
        self._cover = v
        self.coverChanged.emit()
        self.update()

    def _set_radius(self, v):
        self._radius = v
        self.radiusChanged.emit()
        self.update()

    @Slot()
    def refresh(self):
        if self.isVisible():
            self.update()

    def paint(self, p):
        img = self._src.image if self._src is not None else None
        if img is None:
            return
        w, h = self.width(), self.height()
        k = (max if self._cover else min)(w / img.width(), h / img.height())
        tw, th = img.width() * k, img.height() * k
        dst = QRectF((w - tw) / 2, (h - th) / 2, tw, th)
        p.setRenderHint(SMOOTH)
        if self._radius > 0:
            p.setRenderHint(ANTIALIAS)
            path = QPainterPath()
            path.addRoundedRect(dst.intersected(QRectF(0, 0, w, h)), self._radius, self._radius)
            p.setClipPath(path)
        p.drawImage(dst, img)

    source = Property(QObject, lambda self: self._src, _set_src, notify=sourceChanged)
    cover = Property(bool, lambda self: self._cover, _set_cover, notify=coverChanged)
    radius = Property(float, lambda self: self._radius, _set_radius, notify=radiusChanged)


def register():
    qml_register(CameraFrame, "ZebuCamera", 1, 0, "CameraFrame")
