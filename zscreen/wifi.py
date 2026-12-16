"""Wi-Fi par NetworkManager (commande nmcli). Toutes les commandes passent dans un fil séparé."""
import os
import re
import subprocess
import threading

from .i18n import tr
from .qt import QObject, QTimer, Property, Signal, Slot

NMCLI = os.environ.get("ZEBU_NMCLI", "nmcli")
NEEDED = ("enable-disable-wifi", "network-control", "settings.modify.system")


class NmError(RuntimeError):
    pass


def nm(*args, timeout=20):
    try:
        r = subprocess.run([NMCLI, *args], capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, env=dict(os.environ, LC_ALL="C.UTF-8", LANGUAGE="C"))
    except FileNotFoundError:
        raise NmError("missing") from None
    except subprocess.TimeoutExpired:
        raise NmError("timeout") from None
    if r.returncode:
        raise NmError((r.stderr.strip() or r.stdout.strip() or f"nmcli {r.returncode}").splitlines()[-1])
    return r.stdout


def fields(line):
    """Découpe une ligne de « nmcli -t » : les « : » et « \\ » des valeurs sont précédés de « \\ »."""
    out, cur, esc = [], "", False
    for c in line:
        if esc:
            cur, esc = cur + c, False
        elif c == "\\":
            esc = True
        elif c == ":":
            out.append(cur)
            cur = ""
        else:
            cur += c
    return out + [cur]


def rows(text):
    return [fields(x) for x in text.splitlines() if x]


def read_state(rescan):
    """Relevé complet : dictionnaire prêt pour l'interface."""
    on = nm("-t", "-f", "WIFI", "general").strip()
    devs = [d for d in rows(nm("-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device")) if d[1] == "wifi"]
    perms = dict(p[:2] for p in rows(nm("-t", "-f", "PERMISSION,VALUE", "general", "permissions")) if len(p) > 1)
    allowed = all(perms.get("org.freedesktop.NetworkManager." + n, "yes") not in ("no", "auth") for n in NEEDED)
    st = {"support": "ok" if devs else "noadapter", "allowed": allowed, "on": on == "enabled",
          "device": devs[0][0] if devs else "", "ssid": "", "ip": "", "nets": []}
    if not st["on"] or not devs:
        return st
    saved = {}                              # SSID -> identifiant du profil enregistré
    for uuid, kind in (r[:2] for r in rows(nm("-t", "-f", "UUID,TYPE", "connection", "show"))):
        if kind == "802-11-wireless":
            ssid = nm("-t", "-e", "no", "-g", "802-11-wireless.ssid", "connection", "show", uuid).strip("\n")
            saved.setdefault(ssid, uuid)
    best = {}
    for use, ssid, sig, sec in rows(nm("-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "device", "wifi", "list",
                                      "ifname", st["device"], "--rescan", "yes" if rescan else "auto", timeout=40)):
        if not ssid:
            continue
        n = {"ssid": ssid, "signal": int(sig or 0), "secure": bool(sec and sec != "--"),
             "enterprise": "802.1X" in sec, "current": use == "*", "saved": ssid in saved, "uuid": saved.get(ssid, "")}
        old = best.get(ssid)
        if not old or (n["current"], n["signal"]) > (old["current"], old["signal"]):
            best[ssid] = n
    st["nets"] = sorted(best.values(), key=lambda n: (not n["current"], not n["saved"], -n["signal"]))
    st["ssid"] = next((n["ssid"] for n in st["nets"] if n["current"]), "")
    ip = nm("-t", "-g", "IP4.ADDRESS", "device", "show", st["device"]).split("|")[0].strip()
    st["ip"] = ip.split("/")[0]
    return st


def explain(err, secure=True):
    """Message clair à partir de la réponse de NetworkManager."""
    e = err.lower()
    if err == "missing":
        return tr("NetworkManager is not installed: Wi-Fi cannot be set from here.")
    if "secrets were required" in e or "802-11-wireless-security" in e or "psk" in e:
        return tr("Wrong password.")
    if "not authorized" in e or "insufficient privileges" in e:
        return tr("Not allowed: run the install command again to enable Wi-Fi settings.")
    if "no network with ssid" in e:
        return tr("This network is no longer in range.")
    if err == "timeout" or "timeout" in e or "timed out" in e:
        return tr("The network did not answer in time.")
    return tr("Wi-Fi: %1", err[:120])


class Wifi(QObject):
    changed = Signal()
    toast = Signal(str, str)
    _result = Signal(object, str, str)      # relevé, message, genre

    def __init__(self):
        super().__init__()
        self._st = {"support": "unknown", "allowed": True, "on": False, "device": "", "ssid": "", "ip": "", "nets": []}
        self._busy = ""
        self._lock = threading.Lock()
        self._result.connect(self._got)
        self._timer = QTimer(self)          # rafraîchit la liste tant que la page est ouverte
        self._timer.setInterval(15000)
        self._timer.timeout.connect(lambda: self._busy or self._start("", lambda: None, True))
        QTimer.singleShot(1500, lambda: self._start("", lambda: None, False))

    def _start(self, busy, work, rescan):
        self._busy = busy
        self.changed.emit()

        def run():
            with self._lock:
                msg, kind = "", "info"
                try:
                    msg = work() or ""
                except NmError as e:
                    msg, kind = explain(str(e)), "error"
                try:
                    st = read_state(rescan)
                except NmError as e:
                    st = {"support": "missing"} if str(e) == "missing" else None
                except (ValueError, IndexError) as e:
                    print("Wi-Fi :", e)
                    st = None
                self._result.emit((st, busy), msg, kind)
        threading.Thread(target=run, daemon=True).start()

    def _got(self, res, msg, kind):
        st, busy = res
        if st:
            self._st = dict(self._st, **st)
        if busy == self._busy:
            self._busy = ""
        self.changed.emit()
        if msg:
            self.toast.emit(msg, kind)

    # ---- page ouverte ou fermée
    @Slot(bool)
    def watch(self, on):
        if on:
            self._timer.start()
            if not self._busy:
                self._start("scan", lambda: None, True)
        else:
            self._timer.stop()

    @Slot()
    def scan(self):
        if not self._busy:
            self._start("scan", lambda: None, True)

    @Slot(bool)
    def setOn(self, on):
        if not self._busy:
            def work():
                nm("radio", "wifi", "on" if on else "off")
                if on:                      # la carte met quelques secondes à revenir
                    threading.Event().wait(3)
            self._start("radio", work, on)

    @Slot(str, str)
    def connectTo(self, ssid, password):
        net = next((n for n in self._st["nets"] if n["ssid"] == ssid), None)
        if self._busy or not net:
            return
        dev = self._st["device"]

        def work():
            if net["saved"] and not password:
                nm("--wait", "40", "connection", "up", "uuid", net["uuid"], "ifname", dev, timeout=50)
                return tr("Connected to %1", ssid)
            before = self._profiles()
            args = ["--wait", "40", "device", "wifi", "connect", ssid, "ifname", dev]
            try:
                nm(*args, *(["password", password] if password else []), timeout=50)
            except NmError:
                for uuid in self._profiles() - before:      # ne pas garder un mot de passe refusé
                    try:
                        nm("connection", "delete", "uuid", uuid)
                    except NmError:
                        pass
                raise
            return tr("Connected to %1", ssid)
        self._start(ssid, work, False)

    @staticmethod
    def _profiles():
        return {r[0] for r in rows(nm("-t", "-f", "UUID,TYPE", "connection", "show")) if r[1] == "802-11-wireless"}

    @Slot(str)
    def forget(self, ssid):
        net = next((n for n in self._st["nets"] if n["ssid"] == ssid and n["saved"]), None)
        if net and not self._busy:
            self._start(ssid, lambda: nm("connection", "delete", "uuid", net["uuid"]) and "", False)

    @Slot(str, result=bool)
    def validPassword(self, pw):
        """WPA : 8 à 63 caractères, ou 64 chiffres hexadécimaux."""
        return 8 <= len(pw) <= 63 or bool(re.fullmatch(r"[0-9a-fA-F]{64}", pw))

    def _summary(self):
        s = self._st
        if s["support"] == "missing":
            return tr("Unavailable")
        if s["support"] == "noadapter":
            return tr("No Wi-Fi adapter")
        if s["support"] == "unknown":
            return ""
        return tr("Disabled") if not s["on"] else s["ssid"] or tr("Not connected")

    s = Property("QVariantMap", lambda self: self._st, notify=changed)
    busy = Property(str, lambda self: self._busy, notify=changed)
    summary = Property(str, _summary, notify=changed)
