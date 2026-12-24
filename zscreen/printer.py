"""État de l'imprimante, calculé depuis Moonraker et exposé à l'interface QML."""
import hashlib
import os
import re
import socket
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from collections import deque
from datetime import datetime, timedelta

from .i18n import tr
from .moonraker import Moonraker
from .qt import ALPHA8, QImage, QObject, QTimer, QUrl, Property, Signal, Slot

LABELS = {"extruder": "Nozzle", "heater_bed": "Bed", "chamber": "Chamber", "chambre": "Chamber"}
ICONS = {"extruder": "printer-3d-nozzle", "heater_bed": "radiator"}
LOAD = ("LOAD_FILAMENT", "FILAMENT_LOAD", "CHARGER_FILAMENT", "CHARGE_FILAMENT", "M701")
UNLOAD = ("UNLOAD_FILAMENT", "FILAMENT_UNLOAD", "DECHARGER_FILAMENT", "DECHARGE_FILAMENT", "RETIRER_FILAMENT", "M702")
CHAMBER = re.compile(r"chamb|enclosure|caisson|kammer|c[aá]mara", re.I)
HIST = 300                           # points d'historique (1 par seconde)


def fmt_dur(sec):
    if sec is None or sec < 0:
        return "—"
    h, r = divmod(int(sec), 3600)
    m, s = divmod(r, 60)
    return f"{h} h {m:02d}" if h else f"{m} min" if m >= 10 else f"{m} min {s:02d}" if m else f"{s} s"


def label_for(obj):
    short = obj.split(" ", 1)[-1]
    if short.lower() in LABELS:
        return tr(LABELS[short.lower()])
    m = re.fullmatch(r"extruder(\d+)", short)
    return f"{tr('Nozzle')} {int(m.group(1)) + 1}" if m else (short[:1].upper() + short[1:]).replace("_", " ")


def web_presets(raw, flag):
    """Préréglages de Fluidd (liste, « active ») ou de Mainsail (dictionnaire, « bool »)."""
    out = []
    for p in (raw.values() if isinstance(raw, dict) else raw if isinstance(raw, list) else ()):
        if not isinstance(p, dict) or not p.get("name"):
            continue
        item = {"name": str(p["name"])}
        for key, v in (p.get("values") or {}).items():
            try:
                val = float(v["value"])
            except (KeyError, TypeError, ValueError):
                continue
            if v.get(flag) and val >= 0:
                short = key.split(" ", 1)[-1]
                if v.get("type") == "heater":
                    item[short] = val
                else:
                    item.setdefault("fans", {})[short] = val
        if p.get("gcode"):
            item["gcode"] = str(p["gcode"])
        if len(item) > 1:
            out.append(item)
    return out


def crop_to_part(data):
    """Recadre l'aperçu du slicer au plus près de la pièce (pixels non transparents)."""
    img = QImage()
    if not img.loadFromData(data):
        return None
    if not img.hasAlphaChannel():
        return img
    a = img.convertToFormat(ALPHA8)
    w, h, bpl = a.width(), a.height(), a.bytesPerLine()
    ptr = a.constBits()
    ptr.setsize(h * bpl)
    buf = bytes(ptr)
    top = bottom = left = right = None
    for y in range(h):
        row = buf[y * bpl:y * bpl + w]
        solid = row.translate(_SOLID)
        i = solid.find(1)
        if i < 0:
            continue
        j = solid.rfind(1)
        top = y if top is None else top
        bottom = y
        left = i if left is None else min(left, i)
        right = j if right is None else max(right, j)
    if top is None:
        return None
    return img.copy(left, top, right - left + 1, bottom - top + 1)


_SOLID = bytes(1 if v > 40 else 0 for v in range(256))


# ventilateurs : réglables à la main, ou menés par Klipper (affichés seulement)
FAN = re.compile(r"(?:fan|fan_generic|heater_fan|controller_fan|temperature_fan)(?: |$)|output_pin \w*(?:fan|vent|extract|filter)", re.I)
AUTO_FAN = ("heater_fan ", "controller_fan ", "temperature_fan ")


def is_local(host):
    """Vrai si cette adresse est celle de la machine où tourne l'écran."""
    try:
        fam, kind, proto, _, addr = socket.getaddrinfo(host, 0, type=socket.SOCK_STREAM)[0]
        with socket.socket(fam, kind, proto) as s:
            s.bind(addr)
        return True
    except OSError:
        return False


class Printer(QObject):
    changed = Signal()               # valeurs qui bougent (températures, progression…)
    structure = Signal()             # capteurs, macros, limites
    filesChanged = Signal()
    historyChanged = Signal()
    logChanged = Signal()
    promptChanged = Signal()
    thumbChanged = Signal()
    filamentChanged = Signal()
    feedChanged = Signal()
    gcodeLine = Signal(str)
    webcams = Signal(object)         # liste de Moonraker, None au changement de machine
    presetsChanged = Signal()
    toast = Signal(str, str)         # texte, genre (info | error)
    _thumbReady = Signal(str, str)

    def __init__(self, cfg, own_presets=False):
        super().__init__()
        self.cfg = cfg
        self._own_presets, self._presets = own_presets, cfg["presets"]
        self.mr = None
        self.info = {}
        self._conn = "offline"
        self._msg = ""
        self._raw, self._meta, self._metafn = {}, {}, None
        self._s = {}
        self._heaters, self._macros, self._limits = [], [], {}
        self._fans, self._fil_since = [], 0.0
        self._files, self._dir = {"dirs": [], "files": []}, "gcodes"
        self._hist = {}
        self._log = deque(maxlen=80)
        self._prompt, self._building = {}, {}
        self._fil, self._fil_restore = {"stage": "idle"}, None
        self._feed, self._feed_asked = 0.0, 0.0
        self._feed_clock = QTimer(self)  # vitesse réelle de l'extrudeur, demandée seulement pendant un chargement
        self._feed_clock.setInterval(150)
        self._feed_clock.timeout.connect(self._ask_feed)
        self._objs, self._step, self._min_extrude = [], 50, 170.0
        self._gcodes, self._web_presets, self.settings = {}, [], {}
        self._light_src = ""
        self._thumb = ""
        self._last_err = ("", 0.0)
        self.saving = False              # SAVE_CONFIG demandé depuis cet écran
        self._thumbReady.connect(self._set_thumb)
        self._dirty = False
        self._flush = QTimer(self)
        self._flush.setInterval(400)         # regroupe les mises à jour, ménage le Pi
        self._flush.timeout.connect(self._on_flush)
        self._flush.start()
        self._sec = QTimer(self)
        self._sec.setInterval(1000)
        self._sec.timeout.connect(self._on_second)
        self._sec.start()
        self._retry = QTimer(self)
        self._retry.setInterval(2000)
        self._retry.timeout.connect(self._check_klippy)
        self._web = QTimer(self)         # un préréglage modifié dans Fluidd arrive ici en moins d'une minute
        self._web.setInterval(60000)
        self._web.timeout.connect(self._load_presets)
        self._web.start()

    # ------------------------------------------------------------ connexion
    def connect_to(self, info):
        if self.mr:
            self.mr.stop()
            for sig in (self.mr.opened, self.mr.closed):
                sig.disconnect()
        self.info = info
        self.webcams.emit(None)
        self._reset("offline")
        self._files, self._dir = {"dirs": [], "files": []}, "gcodes"
        self.filesChanged.emit()
        self._log.clear()
        self.logChanged.emit()
        self._objs, self._gcodes, self._web_presets = [], {}, []
        self._presets = self.cfg["presets"]
        self.presetsChanged.emit()
        self.mr = Moonraker(info.get("host", "127.0.0.1"), int(info.get("port", 7125)),
                            info.get("api_key", ""))
        self.mr.notify = self._notify
        self.mr.opened.connect(self._opened)
        self.mr.closed.connect(lambda: self._reset("offline"))

    def _reset(self, conn, msg=""):
        self._conn, self._msg = conn, msg
        self._raw, self._hist = {}, {}
        self._metafn, self._meta = None, {}
        self._retry.stop()
        self._set_fil("idle")
        self._close_prompt()
        if conn == "offline":
            self._heaters, self._macros, self._limits, self.settings = [], [], {}, {}
            self._fans = []
            self.structure.emit()
        self._compute()

    def _opened(self):
        def after(_res, err):
            if err:
                self._reset("error", tr("Moonraker refused the connection: %1", err))
                return
            self.load_webcams()
            self._check_klippy()
        self.mr.identify(after)

    def load_webcams(self):
        if self.mr:                          # un vieux Moonraker sans cette fonction répond une erreur : liste vide
            self.mr.call("server.webcams.list", cb=lambda r, _e: self.webcams.emit((r or {}).get("webcams") or []))

    def _check_klippy(self):
        def after(res, _err):
            st = (res or {}).get("klippy_state", "disconnected")
            if st == "ready":
                self._retry.stop()
                self._load()
                return
            self._retry.start()
            if st == "disconnected":
                self._set_conn("starting", tr("Klipper is not running yet."))
                return
            self.mr.call("printer.info", cb=lambda r, _e: self._set_conn(
                "starting" if st == "startup" else "error", (r or {}).get("state_message", "")))
        self.mr.call("server.info", cb=after)

    def _set_conn(self, conn, msg=""):
        if (conn, msg) != (self._conn, self._msg):
            self._conn, self._msg = conn, msg.strip()
            self._compute()

    def _load(self):
        self.mr.call("printer.objects.list", cb=self._got_objects)
        self.list_dir(self._dir)
        self._load_presets()

    # ---- préchauffages : config.json s'il en contient, sinon les macros Klipper, Fluidd, Mainsail
    def _load_presets(self):
        if self._own_presets or self._conn == "offline" and not self.mr:
            return

        def apply(presets):
            self._web_presets = presets
            self._apply_presets()

        def fluidd(res, _err):
            found = web_presets((res or {}).get("value"), "active")
            if found:
                apply(found)
            else:
                self.mr.call("server.database.get_item", {"namespace": "mainsail", "key": "presets.presets"},
                             lambda r, _e: apply(web_presets((r or {}).get("value"), "bool")))
        self.mr.call("server.database.get_item",
                     {"namespace": "fluidd", "key": "uiSettings.dashboard.tempPresets"}, fluidd)

    def _apply_presets(self):
        self._presets = self.cfg["presets"] if self._own_presets else \
            self._macro_presets() or self._web_presets or self.cfg["presets"]
        self.presetsChanged.emit()

    def _macro_presets(self):
        """Macros Klipper PREHEAT_PLA, PRECHAUFFE_PETG… : le bouton « PLA » lance la macro."""
        out = []
        for o in self._objs:
            m = re.fullmatch(r"gcode_macro ((?:PREHEAT|PRECHAUFFE|PRECHAUFFAGE)_(\w+))", o, re.I)
            if not m:
                continue
            p = {"name": m.group(2).replace("_", " ").upper(), "macro": m.group(1)}
            # températures écrites en clair dans la macro : reprises dans le pavé numérique
            for heater, codes in (("extruder", "M10[49]"), ("heater_bed", "M1[49]0")):
                t = re.search(rf"^\s*{codes}\s+S(\d+(?:\.\d+)?)\b", self._gcodes.get(m.group(1).upper(), ""), re.M | re.I)
                if t and float(t.group(1)) > 0:
                    p[heater] = float(t.group(1))
            for name, t in re.findall(r"^\s*SET_HEATER_TEMPERATURE\s+HEATER=\"?([\w-]+)\"?\s+TARGET=(\d+(?:\.\d+)?)\b",
                                      self._gcodes.get(m.group(1).upper(), ""), re.M | re.I):
                if float(t) > 0:
                    p[name] = float(t)
            out.append(p)
        return out

    def _materials(self):
        """Matières de la page Filament, avec une température qui permet d'extruder."""
        temps, out = self.cfg["filament"]["temps"], []
        for p in self._presets:
            t = p.get("extruder") or 0
            if t < self._min_extrude:
                words = re.split(r"[^A-Z0-9]+", p["name"].upper())
                t = next((v for k, v in temps.items() if k.upper() in words), 0)
            if t >= self._min_extrude:
                out.append({"name": p["name"], "temp": t})
        return out or [{"name": k, "temp": v} for k, v in temps.items() if v >= self._min_extrude][:3]

    def _move_macros(self):
        have = {o[12:].upper(): o[12:] for o in self._objs if o.startswith("gcode_macro ")}
        out = []
        for n in self.cfg["move_macros"]:
            n = n.upper()
            if n in have:
                label = have[n].replace("_", " ")
                # une macro qui pose elle-même ses questions à l'écran n'est pas confirmée deux fois
                out.append({"name": have[n], "label": re.sub(r"\bpei\b", "PEI", label[:1].upper() + label[1:].lower(), flags=re.I),
                            "ask": "action:prompt" not in self._gcodes.get(n, "")})
        return out[:2]

    def _light_macro(self):
        have = {o[12:].upper(): o[12:] for o in self._objs if o.startswith("gcode_macro ")}
        return next((have[n.upper()] for n in self.cfg["light_macros"] if n.upper() in have), "")

    def _light_source(self):
        """Sortie pilotée par la macro de lumière : elle dit si c'est allumé, et à combien."""
        text = self._gcodes.get(self._light_macro().upper(), "")
        for kind, pat in ((r"output_pin|pwm_tool", r"^\s*SET_PIN\s+(?:.*\s)?PIN=(\w+)"), (r"neopixel|dotstar|led|pca\w+", r"^\s*SET_LED\s+(?:.*\s)?LED=(\w+)")):
            m = re.search(pat, text, re.M | re.I)
            if m:
                for o in self._objs:
                    if re.fullmatch(rf"({kind}) {re.escape(m.group(1))}", o, re.I):
                        return o
        return ""

    def _light_level(self):
        """De 0 à 1 ; -1 si la machine ne le dit pas."""
        st = self._raw.get(self._light_src) or {}
        if "value" in st:
            return float(st["value"])
        if st.get("color_data"):
            return max((float(x) for led in st["color_data"] for x in led), default=0.0)
        return -1.0

    def _fil_heats(self, action):
        """Vrai si la macro règle elle-même la température de la buse."""
        return bool(re.search(r"^\s*(M109|M104|TEMPERATURE_WAIT|SET_HEATER_TEMPERATURE)\b",
                              self._gcodes.get(self._fil_macro(action).upper(), ""), re.M | re.I))

    def _got_objects(self, res, err):
        if err:
            return
        objs = res["objects"]
        self._objs = objs
        want = ["webhooks", "print_stats", "virtual_sdcard", "display_status", "gcode_move",
                "toolhead", "heaters", "fan", "pause_resume", "idle_timeout", "exclude_object", "bed_mesh"]
        sub = {o: None for o in want if o in objs}
        sub["configfile"] = ["save_config_pending"]
        for o in objs:
            if re.match(r"(extruder\d*|heater_bed)$", o) or \
                    o.startswith(("heater_generic ", "temperature_sensor ", "temperature_fan ")) or FAN.match(o):
                sub[o] = None

        def settings(r, _e):
            st = ((r or {}).get("status") or {}).get("configfile", {}).get("settings", {})
            self._build_structure(sub, st)
            self._light_src = self._light_source()
            if self._light_src:
                sub[self._light_src] = None
            self.mr.call("printer.objects.subscribe", {"objects": sub}, subscribed)

        def subscribed(r, e):
            if e:
                self._set_conn("error", e)
                return
            self._raw = r["status"]
            self._conn, self._msg = "ready", ""
            self._compute()
            self.mr.call("server.temperature_store", {"include_monitors": False}, stored)

        def stored(r, _e):                  # courbe déjà remplie au démarrage
            for h in self._heaters:
                d = (r or {}).get(h["id"]) or {}
                t = d.get("temperatures") or []
                g = d.get("targets") or [0] * len(t)
                self._hist[h["id"]] = deque([(a, b or 0) for a, b in zip(t, g) if a is not None][-HIST:],
                                            maxlen=HIST)
            self.historyChanged.emit()
        self.mr.call("printer.objects.query", {"objects": {"configfile": ["settings"]}}, settings)

    def _build_structure(self, sub, st):
        self.settings = st
        ex = st.get("extruder") or {}
        self._step = max(1.0, min(50.0, float(ex.get("max_extrude_only_distance") or 50)))
        self._min_extrude = float(ex.get("min_extrude_temp") or 170)
        # texte des macros, tel que Klipper l'a lu, quel que soit le fichier d'origine
        self._gcodes = {o[12:].upper(): str((st.get(o.lower()) or st.get(o) or {}).get("gcode", ""))
                        for o in self._objs if o.startswith("gcode_macro ")}
        self._apply_presets()
        heaters = []
        for o in sub:
            short = o.split(" ", 1)[-1]
            is_heater = o.startswith(("extruder", "heater_bed", "heater_generic "))
            if not is_heater and not o.startswith(("temperature_sensor ", "temperature_fan ")):
                continue
            c = st.get(o) or st.get(o.lower()) or {}
            heaters.append({"id": o, "short": short, "label": "",
                            "icon": ICONS.get(short.rstrip("0123456789"), "thermometer"),
                            "heater": is_heater, "max": int(c.get("max_temp", 0) or 0)})
        # buse, plateau, chambre (chauffée ou simple sonde), autres chauffes, puis cartes et autres sondes
        def rank(h):
            if h["id"].startswith("extruder"):
                return 0
            if h["id"] == "heater_bed":
                return 1
            if CHAMBER.search(h["short"]):
                return 2 if h["heater"] else 3
            return 4 if h["heater"] else 5
        heaters.sort(key=rank)
        self._heaters = heaters
        self._fans = []
        for o in sorted((o for o in sub if FAN.match(o) and not o.split(" ")[-1].startswith("_")), key=lambda o: (o != "fan", o.startswith(AUTO_FAN), o)):
            c = st.get(o) or st.get(o.lower()) or {}
            name = o.split(" ", 1)[-1]
            self._fans.append({"id": o, "name": name, "label": (name[:1].upper() + name[1:]).replace("_", " "), "auto": o.startswith(AUTO_FAN),
                               "steps": not o.startswith("output_pin ") or bool(c.get("pwm")), "scale": float(c.get("scale") or 1)})
        hidden = {m.upper() for m in self.cfg["hidden_macros"]}
        macros = []
        for o in self._objs:
            if not o.startswith("gcode_macro "):
                continue
            n = o[12:]
            c = st.get(o.lower()) or st.get(o) or {}
            if n.startswith("_") or n.upper() in hidden or c.get("rename_existing"):
                continue
            desc = c.get("description", "")
            macros.append({"name": n, "label": n.replace("_", " "),
                           "desc": "" if desc == "G-Code macro" else desc})
        self._macros = sorted(macros, key=lambda m: m["name"])
        self.structure.emit()

    # ------------------------------------------------------------ notifications
    def _notify(self, method, params):
        if method == "notify_status_update" and params:
            for o, vals in params[0].items():
                self._raw.setdefault(o, {}).update(vals)
            self._dirty = True
        elif method == "notify_gcode_response" and params:
            self._gcode_line(params[0])
        elif method == "notify_webcams_changed":
            self.load_webcams()
        elif method == "notify_klippy_ready":
            self._check_klippy()
            self._to_disk(self.saving)
            self.saving = False
        elif method in ("notify_klippy_shutdown", "notify_klippy_disconnected"):
            self._close_prompt()
            self._check_klippy()
            self._to_disk()
        elif method == "notify_filelist_changed":
            self._metafn = None
            self.list_dir(self._dir)

    def _to_disk(self, tell=False):
        """Klipper remplace printer.cfg sans forcer l'écriture : courant coupé trop tôt, le fichier est vide."""
        host = self.info.get("host", "127.0.0.1")

        def work():
            if not is_local(host):
                return
            getattr(os, "sync", int)()
            if tell:
                try:
                    self.toast.emit(tr("Saved and written to disk."), "info")
                except RuntimeError:         # application en cours de fermeture
                    pass
        threading.Thread(target=work, daemon=True).start()

    def _gcode_line(self, line):
        for l in line.splitlines():
            if l.startswith("// action:"):
                self._action(l[10:].strip())
                continue
            if l.startswith("!!"):
                self._error(l[2:].strip())
            if re.match(r"(ok|B:|T\d*:)", l):
                continue
            self.gcodeLine.emit(l[3:] if l.startswith("// ") else l)
            self._log.append({"t": l[3:] if l.startswith(("// ", "!! ")) else l,
                              "err": l.startswith("!!")})
            self.logChanged.emit()

    def _error(self, txt):
        now = time.time()
        if txt and (txt != self._last_err[0] or now - self._last_err[1] > 3):
            self._last_err = (txt, now)
            self.toast.emit(txt, "error")

    # fenêtres demandées par une macro : même protocole « action:prompt_* » que KlipperScreen,
    # Mainsail et Fluidd
    def _action(self, a):
        if not a.startswith("prompt_"):
            return
        cmd, _, arg = a.partition(" ")
        b = self._building
        if cmd == "prompt_begin":
            self._building = {"title": arg, "text": [], "buttons": [], "footer": []}
        elif cmd == "prompt_text" and b:
            b["text"].append(arg)
        elif cmd in ("prompt_button", "prompt_footer_button") and b:
            p = (arg.split("|") + ["", ""])[:3]
            b["footer" if "footer" in cmd else "buttons"].append(
                {"label": p[0], "gcode": p[1] or p[0], "style": p[2]})
        elif cmd == "prompt_show" and b:
            self._prompt = dict(b, text="\n".join(b["text"]))
            self.promptChanged.emit()
        elif cmd == "prompt_end":
            self._close_prompt()

    def _close_prompt(self):
        if self._prompt or self._building:
            self._prompt, self._building = {}, {}
            self.promptChanged.emit()

    # ------------------------------------------------------------ calculs
    def _on_flush(self):
        if self._dirty:
            self._dirty = False
            self._compute()

    def _on_second(self):
        if self._conn != "ready":
            return
        for h in self._heaters:
            o = self._raw.get(h["id"], {})
            if o.get("temperature") is not None:
                d = self._hist.setdefault(h["id"], deque(maxlen=HIST))
                d.append((o["temperature"], o.get("target") or 0))
        self.historyChanged.emit()

    def _compute(self):
        r = self._raw
        ps, vs = r.get("print_stats", {}), r.get("virtual_sdcard", {})
        gm, th = r.get("gcode_move", {}), r.get("toolhead", {})
        state = ps.get("state", "standby") if self._conn == "ready" else self._conn
        if self._conn == "ready" and r.get("webhooks", {}).get("state", "ready") != "ready":
            state = "error"
            self._msg = r["webhooks"].get("state_message", "")
        elif state == "error" and self._conn == "ready":
            state = "failed"         # impression arrêtée sur erreur, Klipper reste prêt
            self._msg = ps.get("message", "")
        fn = ps.get("filename") or ""
        if self._conn == "ready" and fn != self._metafn:
            self._metafn, self._meta = fn, {}
            self._thumb = ""
            self.thumbChanged.emit()
            if fn:
                self.mr.call("server.files.metadata", {"filename": fn},
                             lambda res, _e, fn=fn: self._got_meta(fn, res))
        m = self._meta
        active = state in ("printing", "paused")

        prog = vs.get("progress") or 0.0
        fp, gs, ge = vs.get("file_position"), m.get("gcode_start_byte"), m.get("gcode_end_byte")
        if fp and gs and ge and ge > gs:
            prog = min(1.0, max(0.0, (fp - gs) / (ge - gs)))
        if state == "complete":
            prog = 1.0
        pd = ps.get("print_duration") or 0
        rem = None
        if active:
            if prog > 0.02 and pd > 0:
                rem = pd / prog - pd
            elif m.get("estimated_time"):
                rem = max(0, m["estimated_time"] - pd)

        inf = ps.get("info") or {}
        cl, tl = inf.get("current_layer"), inf.get("total_layer") or m.get("layer_count")
        z = (gm.get("gcode_position") or [0, 0, 0])[2]
        if not cl and active and pd > 0:
            lh, flh = m.get("layer_height"), m.get("first_layer_height")
            if lh and flh and z:
                cl = max(1, round((z - flh) / lh) + 1)
        if cl and tl:
            cl = min(cl, tl)
        if state == "complete":
            cl = tl
        top = m.get("object_height")                # hauteur finale, lue par Moonraker dans le fichier
        if not top and m.get("layer_count") and m.get("layer_height"):
            top = (m.get("first_layer_height") or m["layer_height"]) + (m["layer_count"] - 1) * m["layer_height"]

        temps = {}
        for h in self._heaters:
            o = r.get(h["id"], {})
            temps[h["id"]] = {"t": o.get("temperature"), "target": o.get("target") or 0,
                              "power": o.get("power") or 0}
        homed = th.get("homed_axes") or ""
        self._s = {
            "state": state, "msg": self._msg, "active": active,
            "file": os.path.splitext(os.path.basename(fn))[0], "path": fn,
            "progress": prog, "layer": int(cl or 0), "layers": int(tl or 0),
            "z": round(z, 2) if fn else 0.0, "zmax": round(float(top), 2) if top else 0.0,
            "elapsed": fmt_dur(ps.get("total_duration") or 0),
            "remaining": fmt_dur(rem),
            "eta": (datetime.now() + timedelta(seconds=rem)).strftime("%H:%M") if rem is not None else "—",
            "speed": round((gm.get("speed_factor") or 1) * 100),
            "flow": round((gm.get("extrude_factor") or 1) * 100),
            "fan": round((r.get("fan", {}).get("speed") or 0) * 100), "hasFan": "fan" in r,
            "fans": {f["id"]: self._fan_state(f["id"]) for f in self._fans},
            "zoff": round((gm.get("homing_origin") or [0, 0, 0])[2], 3),
            "pos": [round(v, 2) for v in (gm.get("gcode_position") or [0, 0, 0])[:3]],
            "homed": homed, "allHomed": all(a in homed for a in "xyz"),
            "canExtrude": bool(r.get("extruder", {}).get("can_extrude")),
            "temps": temps,
            "light": self._light_level(),
            "busy": r.get("idle_timeout", {}).get("state") == "Printing" and not active,
        }
        self.changed.emit()
        self._fil_tick()

    def _fan_state(self, o):
        d = self._raw.get(o) or {}
        v = d.get("speed", d.get("value")) or 0
        return {"v": round(v * 100), "rpm": round(d.get("rpm") or 0)}

    def _got_meta(self, fn, res):
        if fn != self._metafn:
            return
        self._meta = res or {}
        url = self._thumb_url(os.path.dirname(fn), self._meta.get("thumbnails"), 0)
        if url:
            threading.Thread(target=self._fetch_thumb, args=(fn, url), daemon=True).start()
        self._compute()

    def _thumb_url(self, folder, thumbs, want):
        """Adresse de l'aperçu : le plus grand (want=0) ou le plus petit suffisant."""
        th = sorted((t for t in thumbs or [] if t.get("relative_path")),
                    key=lambda t: t.get("width", 0))
        if not th:
            return ""
        t = th[-1] if not want else next((t for t in th if t.get("width", 0) >= want), th[-1])
        rel = os.path.normpath(os.path.join(folder, t["relative_path"]))
        return f"{self.mr.http}/server/files/gcodes/{urllib.parse.quote(rel)}"

    def _fetch_thumb(self, fn, url):
        try:
            with urllib.request.urlopen(url, timeout=5) as r:
                img = crop_to_part(r.read())
            if img is None:
                return
            name = hashlib.sha1((url + str(time.time())).encode()).hexdigest()[:16] + ".png"
            path = os.path.join(self._cache(), name)
            img.save(path)
            self._thumbReady.emit(fn, path)
        except Exception as e:
            print("Aperçu indisponible :", e)

    def _cache(self):
        if not hasattr(self, "_tmp"):
            self._tmp = tempfile.TemporaryDirectory(prefix="zebu-screen-")
        return self._tmp.name

    def _set_thumb(self, fn, path):
        if fn == self._metafn:
            self._thumb = QUrl.fromLocalFile(path).toString()
            self.thumbChanged.emit()

    # ------------------------------------------------------------ propriétés QML
    s = Property("QVariantMap", lambda self: self._s, notify=changed)
    heaters = Property("QVariantList", lambda self: [dict(h, label=label_for(h["id"])) for h in self._heaters], notify=structure)
    fans = Property("QVariantList", lambda self: [dict(f, label=tr("Part cooling")) if f["id"] == "fan" else f for f in self._fans], notify=structure)
    macros = Property("QVariantList", lambda self: self._macros, notify=structure)
    files = Property("QVariantMap", lambda self: self._files, notify=filesChanged)
    folder = Property(str, lambda self: self._dir, notify=filesChanged)
    thumb = Property(str, lambda self: self._thumb, notify=thumbChanged)
    filament = Property("QVariantMap", lambda self: self._fil, notify=filamentChanged)
    feed = Property(float, lambda self: self._feed, notify=feedChanged)     # mm/s, négatif au déchargement
    presets = Property("QVariantList", lambda self: self._presets, notify=presetsChanged)
    materials = Property("QVariantList", _materials, notify=presetsChanged)
    moveMacros = Property("QVariantList", _move_macros, notify=presetsChanged)
    light = Property(bool, lambda self: bool(self._light_macro()), notify=presetsChanged)
    minExtrude = Property(float, lambda self: self._min_extrude, notify=presetsChanged)
    macrosHeat = Property(bool, lambda self: self._fil_heats("load") and self._fil_heats("unload"), notify=presetsChanged)
    prompt = Property("QVariantMap", lambda self: self._prompt, notify=promptChanged)
    log = Property("QVariantList", lambda self: list(self._log), notify=logChanged)

    @Slot(str, result="QVariantList")
    def history(self, hid):
        return [list(p) for p in self._hist.get(hid, ())]

    # ------------------------------------------------------------ commandes
    def _send(self, method, params=None, cb=None):
        def after(res, err):
            if err:
                self._error(err)
            elif cb:
                cb(res)
        if not self.mr or not self.mr.call(method, params, after):
            self.toast.emit(tr("Printer not connected: command not sent."), "error")

    def raw(self, obj):
        return self._raw.get(obj) or {}

    def run_script(self, script, done, restarts=False):
        """Comme gcode(), en prévenant à la fin ; restarts : la coupure de liaison est normale."""
        def after(_res, err):
            if err and not (restarts and re.search(r"disconnect|shutdown|restart|not ready", err, re.I)):
                self._error(err)
            done(not err)
        if not self.mr or not self.mr.call("printer.gcode.script", {"script": script}, after):
            self.toast.emit(tr("Printer not connected: command not sent."), "error")
            done(False)

    @Slot(str)
    def gcode(self, script):
        self._send("printer.gcode.script", {"script": script})

    @Slot()
    def toggleLight(self):
        if self._light_macro():
            self.gcode(self._light_macro())

    @Slot(str, float)
    def setTemp(self, short, target):
        self.gcode(f"SET_HEATER_TEMPERATURE HEATER={short} TARGET={target:.0f}")

    @Slot("QVariantMap")
    def preset(self, p):
        if p.get("macro"):
            self.gcode(p["macro"])
            return
        for h in self._heaters:
            if h["heater"] and p.get(h["short"]) is not None:
                self.setTemp(h["short"], float(p[h["short"]]))
        for name, val in (p.get("fans") or {}).items():
            self.gcode(f"SET_TEMPERATURE_FAN_TARGET TEMPERATURE_FAN={name} TARGET={val:g}")
        if p.get("gcode"):
            self.gcode(p["gcode"])

    @Slot()
    def cooldown(self):
        self.gcode("TURN_OFF_HEATERS")

    def _relative(self, move):
        self.gcode(f"SAVE_GCODE_STATE NAME=_zebu_screen\n{move}\nRESTORE_GCODE_STATE NAME=_zebu_screen")

    @Slot(str, float)
    def move(self, axis, dist):
        """Déplacement relatif, ramené à la course de la machine : Klipper refuserait sinon tout le mouvement."""
        th, i = self._raw.get("toolhead") or {}, "XYZ".index(axis)
        lo, hi, pos = th.get("axis_minimum"), th.get("axis_maximum"), th.get("position")
        if axis.lower() in (th.get("homed_axes") or "") and lo and hi and pos:
            # appuis rapides : Klipper n'a pas encore renvoyé la position du mouvement précédent
            aim = getattr(self, "_aim", {}).get(axis)
            here = aim[0] if aim and abs(aim[1] - pos[i]) < 1e-6 else pos[i]
            room = (hi[i] - here) if dist > 0 else (lo[i] - here)
            if abs(room) < 0.01:
                self.toast.emit(tr("End of travel reached."), "info")
                return
            dist = round(min(dist, room) if dist > 0 else max(dist, room), 3)
            self._aim = dict(getattr(self, "_aim", {}), **{axis: (here + dist, pos[i])})
        f = self.cfg["move_speed_z" if axis == "Z" else "move_speed"] * 60
        self._relative(f"G91\nG1 {axis}{dist:g} F{f:g}")

    @Slot(float)
    def extrude(self, dist):
        self._relative(f"M83\nG1 E{dist:g} F{self.cfg['extrude_speed'] * 60:g}")

    # ---- charger et décharger : on chauffe, on attend la température, puis on bouge le filament
    def _set_fil(self, stage, **kw):
        new = dict(kw, stage=stage)
        if new != self._fil:
            self._fil = new
            if stage == "move":
                self._feed_clock.start()
            else:
                self._feed_clock.stop()
                self._set_feed(0.0)
            self.filamentChanged.emit()

    def _set_feed(self, v):
        v = round(v, 1)
        if v != self._feed:
            self._feed = v
            self.feedChanged.emit()
        if v and self._fil["stage"] == "move" and not self._fil["hot"]:
            self._set_fil(**dict(self._fil, hot=True))

    def _ask_feed(self):
        now = time.monotonic()
        if "motion_report" not in self._objs:       # Klipper ancien : on se fie à la température
            if self._fil["hot"] or self._fil_flows(self._fil["target"]):
                self._set_feed(6.0 if self._fil["action"] == "load" else -6.0)
            return
        if now - self._feed_asked < 2:              # une question à la fois
            return

        def got(res, _err):
            self._feed_asked = 0.0
            if self._fil["stage"] == "move":
                self._set_feed((((res or {}).get("status") or {}).get("motion_report") or {}).get("live_extruder_velocity") or 0.0)
        self._feed_asked = now
        self.mr.call("printer.objects.query", {"objects": {"motion_report": ["live_extruder_velocity"]}}, got)

    def _fil_macro(self, action):
        own = self.cfg["filament"][f"{action}_macro"]
        have = {o[12:].upper(): o[12:] for o in self._objs if o.startswith("gcode_macro ")}
        return own or next((have[n] for n in (LOAD if action == "load" else UNLOAD) if n in have), "")

    @Slot(str, result=str)
    def filamentMacro(self, action):
        return self._fil_macro(action)

    @Slot(str, float)
    def startFilament(self, action, target):
        if action not in ("load", "unload") or target <= 0 or self._fil["stage"] in ("heat", "move") \
                or self._s.get("state") == "printing":
            return
        # pendant une pause, on remettra buse et ventilateur comme avant une fois la macro finie
        paused = self._s.get("state") == "paused"
        self._fil_restore = (self._raw.get("extruder", {}).get("target") or 0, self._s.get("fan", 0)) if paused else None
        if self._fil_heats(action):
            self._fil_run(action, target)
            return
        self.setTemp("extruder", target)
        self._set_fil("heat", action=action, target=target)
        self._fil_tick()

    @Slot()
    def cancelFilament(self):
        if self._fil["stage"] == "heat":    # la chauffe reste ; le filament n'a pas encore bougé
            self._set_fil("idle")

    @Slot()
    def filamentSeen(self):
        if self._fil["stage"] == "done":
            self._set_fil("idle")

    def _fil_tick(self):
        f = self._fil
        if f["stage"] not in ("heat", "move"):
            return
        if self._s.get("state") in ("printing", "error", "offline", "starting"):
            self._set_fil("idle")
            return
        o = self._raw.get("extruder", {})
        if f["stage"] != "heat" or (o.get("temperature") or 0) < f["target"] - 2 or not o.get("can_extrude"):
            return
        # consigne baissée entre-temps : on ne pousse pas dans une buse qui refroidit
        if (o.get("target") or 0) < f["target"] - 2:
            return
        self._fil_run(f["action"], f["target"])

    def _fil_run(self, action, target):
        heats = self._fil_heats(action)
        if heats:                           # la température est celle de la macro, si elle est écrite en clair
            text = self._gcodes.get(self._fil_macro(action).upper(), "")
            target = max((float(x) for x in re.findall(r"^\s*M10[49]\s[^;\n]*?S(\d+(?:\.\d+)?)|^\s*SET_HEATER_TEMPERATURE\s+HEATER=extruder\s+TARGET=(\d+)", text, re.M | re.I)
                          for x in x if x), default=0.0)
        self._fil_since = time.monotonic()
        self._set_fil("move", action=action, target=target, hot=False)

        def after(_res, err):
            if err:
                self._error(err)
            if self._fil["stage"] == "move":
                self._set_fil(*(("idle",) if err else ("done",)), **({} if err else {"action": action}))
        # M400 : sans lui, Klipper dit « fini » dès que le mouvement est en file, alors que le filament bouge encore
        script = self._fil_script(action) + "\nM400"
        if self._fil_restore and self._fil_macro(action):
            temp, fan = self._fil_restore
            script += f"\nSET_HEATER_TEMPERATURE HEATER=extruder TARGET={temp:g}\nM106 S{round(fan * 2.55)}"
        if not self.mr.call("printer.gcode.script", {"script": script}, after):
            self._set_fil("idle")

    def _fil_flows(self, want):
        """Buse assez chaude pour que le filament bouge vraiment : avant, la macro ne fait que chauffer."""
        o = self._raw.get("extruder", {})
        t, target = o.get("temperature") or 0, o.get("target") or 0
        if not o.get("can_extrude"):
            return False
        if want or target:
            return t >= (want or target) - 4
        return time.monotonic() - self._fil_since > 2

    def _fil_script(self, action):
        macro, c = self._fil_macro(action), self.cfg["filament"]
        if macro:
            return macro

        def feed(mm, speed):                # Klipper limite la longueur d'un mouvement d'extrudeur seul
            out, left = [], abs(mm)
            while left > 0.01:
                d = min(left, self._step)
                out.append(f"G1 E{d if mm > 0 else -d:g} F{speed * 60:g}")
                left -= d
            return out
        moves = feed(c["load_mm"], c["speed"]) + feed(c["purge_mm"], c["purge_speed"]) if action == "load" else \
            feed(8, c["purge_speed"]) + feed(-c["unload_mm"], c["speed"] * 2)   # petite purge : évite le bouchon
        return "\n".join(["SAVE_GCODE_STATE NAME=_zebu_filament", "M83", *moves,
                          "RESTORE_GCODE_STATE NAME=_zebu_filament"])

    @Slot(float)
    def babystep(self, d):
        self.gcode(f"SET_GCODE_OFFSET Z_ADJUST={d:+g}" + (" MOVE=1" if self._s.get("allHomed") else ""))

    @Slot(int)
    def setSpeed(self, v):
        self.gcode(f"M220 S{max(10, min(300, v))}")

    @Slot(int)
    def setFlow(self, v):
        self.gcode(f"M221 S{max(50, min(150, v))}")

    @Slot(int)
    def setFan(self, v):
        self.gcode(f"M106 S{round(max(0, min(100, v)) * 2.55)}")

    @Slot(str, int)
    def setFanSpeed(self, oid, v):
        f = next((x for x in self._fans if x["id"] == oid and not x["auto"]), None)
        if not f:
            return
        v = max(0, min(100, v if f["steps"] else (100 if v else 0)))
        if oid == "fan":
            self.setFan(v)
        elif oid.startswith("output_pin "):
            self.gcode(f"SET_PIN PIN={f['name']} VALUE={v / 100 * f['scale']:g}")
        else:
            self.gcode(f"SET_FAN_SPEED FAN={f['name']} SPEED={v / 100:g}")

    @Slot()
    def pause(self):
        self._send("printer.print.pause")

    @Slot()
    def resume(self):
        self._send("printer.print.resume")

    @Slot()
    def cancel(self):
        self._send("printer.print.cancel")

    @Slot(str)
    def start(self, path):
        self._send("printer.print.start", {"filename": path})

    @Slot()
    def clearJob(self):
        self.gcode("SDCARD_RESET_FILE")

    @Slot()
    def emergencyStop(self):
        self._send("printer.emergency_stop")

    @Slot()
    def restartKlipper(self):
        self._send("printer.restart")

    @Slot()
    def restartFirmware(self):
        self._send("printer.firmware_restart")

    @Slot()
    def reboot(self):
        self._send("machine.reboot")

    @Slot()
    def shutdown(self):
        self._send("machine.shutdown")

    @Slot()
    def dismissPrompt(self):
        self._close_prompt()
        self.gcode('RESPOND type="command" msg="action:prompt_end"')

    @Slot(str)
    def list_dir(self, path):
        def got(res, err):
            if err:
                if path != "gcodes":         # dossier supprimé : retour à la racine
                    self.list_dir("gcodes")
                return
            folder = path[len("gcodes"):].strip("/")
            files = []
            for f in res.get("files", []):
                if not f["filename"].lower().endswith((".gcode", ".g", ".gco")):
                    continue
                files.append({
                    "name": os.path.splitext(f["filename"])[0],
                    "path": f"{folder}/{f['filename']}" if folder else f["filename"],
                    "modified": f.get("modified", 0),
                    "date": datetime.fromtimestamp(f.get("modified", 0)).strftime("%d/%m %H:%M"),
                    "time": fmt_dur(f["estimated_time"]) if f.get("estimated_time") else "",
                    "weight": f"{f['filament_weight_total']:.0f} g" if f.get("filament_weight_total") else "",
                    "filament": (f.get("filament_type") or "").split(";")[0],
                    "thumb": self._thumb_url(folder, f.get("thumbnails"), 160)})
            files.sort(key=lambda f: -f["modified"])
            dirs = sorted(d["dirname"] for d in res.get("dirs", []) if not d["dirname"].startswith("."))
            self._dir, self._files = path, {"dirs": dirs, "files": files}
            self.filesChanged.emit()
        if self.mr:
            self.mr.call("server.files.get_directory", {"path": path, "extended": True}, got)
