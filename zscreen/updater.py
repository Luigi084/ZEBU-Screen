"""Mise à jour automatique depuis GitHub.

La branche « main » ne reçoit que des versions testées. L'installation se fait sans mot de passe :
on avance la copie locale, puis le programme se ferme et systemd le relance. Si la nouvelle version
ne démarre pas, scripts/run.sh remet la précédente.
"""
import os
import subprocess
import threading
import time

from . import VERSION
from .config import HERE
from .i18n import tr
from .qt import QObject, QTimer, Property, Signal, Slot

STATE = os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "zebu-screen")
PENDING, BAD = os.path.join(STATE, "maj-en-cours"), os.path.join(STATE, "maj-refusee")
LEVEL = os.path.join(STATE, "niveau-installation")
IDLE = 300                              # secondes sans toucher l'écran avant une mise à jour automatique


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def git(*args, timeout=90):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", LC_ALL="C")
    r = subprocess.run(["git", "-C", HERE, *args], capture_output=True, text=True, timeout=timeout, env=env)
    if r.returncode:
        raise RuntimeError((r.stderr.strip().splitlines() or ["git a échoué"])[-1])
    return r.stdout.strip()


class Updater(QObject):
    changed = Signal()
    restart = Signal()
    _done = Signal(str, str, str)       # état, version, message

    def __init__(self, cfg, printer):
        super().__init__()
        self.cfg, self.printer = cfg, printer
        self._state = "idle"            # idle | checking | current | available | blocked | error | off
        self._version, self._msg = "", ""
        self._busy = False
        self.last_touch = time.monotonic()
        self._done.connect(self._finished)
        if not os.path.isdir(os.path.join(HERE, ".git")):
            self._state, self._msg = "off", "This copy was not installed with git: no automatic updates."
            return
        t = QTimer(self)
        t.setInterval(6 * 3600 * 1000)
        t.timeout.connect(self.check)
        t.start()
        QTimer.singleShot(30000, self.check)
        a = QTimer(self)                # dès que la machine est libre
        a.setInterval(60000)
        a.timeout.connect(self._auto)
        a.start()
        QTimer.singleShot(30000, self._confirm_start)

    def _confirm_start(self):
        """L'interface tient depuis 30 s : la mise à jour est validée."""
        if os.path.exists(PENDING):
            os.remove(PENDING)

    # ---- recherche
    @Slot()
    def check(self):
        if self._state in ("off", "checking") or self._busy:
            return
        self._state = "checking"
        self.changed.emit()
        threading.Thread(target=self._check, daemon=True).start()

    def _check(self):
        try:
            git("fetch", "--quiet", "origin", "main")
            head, new = git("rev-parse", "HEAD"), git("rev-parse", "origin/main")
            if git("merge-base", head, new) == new:
                self._done.emit("current", "", "")
                return
            src = git("show", "origin/main:zscreen/__init__.py")
            ver = next((l.split('"')[1] for l in src.splitlines() if l.startswith("VERSION")), new[:7])
            if new == read(BAD):
                self._done.emit("blocked", ver, "This version did not start here: the previous one was restored.")
            elif int(git("show", "origin/main:INSTALL_LEVEL")) > int(read(LEVEL) or 1):
                self._done.emit("blocked", ver, "Run the install command again for this version.")
            elif git("status", "--porcelain", "--untracked-files=no"):
                self._done.emit("blocked", ver, "Program files were edited by hand.")
            elif git("merge-base", head, new) != head:
                self._done.emit("blocked", ver, "The local copy no longer matches GitHub.")
            else:
                self._done.emit("available", ver, "")
        except Exception as e:
            self._done.emit("error", "", tr("GitHub unreachable: %1", str(e)[:90]))

    def _finished(self, state, version, msg):
        self._busy = False
        self._state, self._version, self._msg = state, version, msg
        self.changed.emit()
        if state == "restart":
            self.restart.emit()

    # ---- installation
    def _free(self):
        s = self.printer.s
        return not s.get("active") and not s.get("busy")

    def _auto(self):
        if self.cfg.data["auto_update"] and self._state == "available" and self._free() \
                and time.monotonic() - self.last_touch > IDLE:
            self.install()

    @Slot()
    def install(self):
        if self._busy or self._state != "available" or not self._free():
            return
        self._busy = True
        self.changed.emit()
        threading.Thread(target=self._install, daemon=True).start()

    def _install(self):
        try:
            old = git("rev-parse", "HEAD")
            os.makedirs(STATE, exist_ok=True)
            with open(PENDING, "w", encoding="utf-8") as f:
                f.write(old + "\n")
            git("merge", "--ff-only", "--quiet", "origin/main")
            getattr(os, "sync", int)()                   # survit à une coupure de courant
            self._done.emit("restart", self._version, "")
        except Exception as e:
            if os.path.exists(PENDING):
                os.remove(PENDING)
            self._done.emit("error", "", tr("Update failed: %1", str(e)[:90]))

    # ---- affichage
    def _text(self):
        if self._state == "available":
            return tr("Version %1 available (current: %2)", self._version, VERSION)
        if self._state == "restart":
            return tr("Installed, restarting the screen")
        if self._state in ("checking", "current"):
            return tr("Version %1, checking" if self._state == "checking" else "Version %1, up to date", VERSION)
        return tr("Version %1", VERSION) + (". " + tr(self._msg) if self._msg else "")

    text = Property(str, _text, notify=changed)
    available = Property(bool, lambda self: self._state == "available" and not self._busy, notify=changed)
    enabled = Property(bool, lambda self: self._state != "off", notify=changed)
    auto = Property(bool, lambda self: bool(self.cfg.data["auto_update"]), notify=changed)

    @Slot(bool)
    def setAuto(self, on):
        self.cfg.set("auto_update", on)
        self.changed.emit()

    @Slot()
    def touched(self):
        self.last_touch = time.monotonic()
