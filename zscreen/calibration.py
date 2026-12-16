"""Maillage du plateau et input shaper : mesures, lecture des résultats, enregistrement."""
import csv
import os
import re

from .i18n import tr
from .qt import QObject, Property, Signal, Slot

MAX_SIDE = 25                           # points par côté envoyés au dessin 3D


def thin(seq, n):
    """Réduit une liste à n éléments au plus, extrémités gardées."""
    if len(seq) <= n:
        return list(seq)
    return [seq[round(i * (len(seq) - 1) / (n - 1))] for i in range(n)]


def read_curve(path, best):
    """Spectre mesuré, avant et après le filtre retenu : [[Hz, avant, après], …]."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    head = [h.strip() for h in rows[0]]
    stop = head.index("shapers:") if "shapers:" in head else len(head)
    psd = head.index("psd_xyz") if "psd_xyz" in head else stop - 1
    fit = next((i for i, h in enumerate(head) if i > stop and h.split("(")[0] == best), None)
    out = []
    for r in rows[1:]:
        p = float(r[psd])
        out.append([float(r[0]), p, p * float(r[fit]) if fit is not None else p])
    top = max((r[1] for r in out), default=0) or 1
    return [[f, a / top, b / top] for f, a, b in thin(out, 220)]


class Calibration(QObject):
    changed = Signal()
    meshChanged = Signal()

    def __init__(self, printer):
        super().__init__()
        self.pr = printer
        self._task, self._progress = "", 0.0
        self._mesh, self._key = {"has": False, "profiles": []}, None
        self._results, self._axis = {}, ""
        self._seen = None
        printer.changed.connect(self._update)
        printer.structure.connect(self._structure)
        printer.gcodeLine.connect(self._line)

    # ------------------------------------------------------------ état
    def _structure(self):
        if not self.pr.settings:            # imprimante changée ou éteinte
            self._results = {}
        self._key = None
        self._update()

    def _update(self):
        raw = self.pr.raw("bed_mesh")
        key = (raw.get("profile_name"), str(raw.get("probed_matrix")), tuple(raw.get("profiles") or ()))
        if key != self._key:
            self._key = key
            self._mesh = self._read_mesh(raw)
            self.meshChanged.emit()
        if self._task and self.pr.s.get("state") in ("offline", "starting", "error"):
            self._task = ""
        now = (self._task, self._progress, self.pending, self.pr.s.get("state"), self.pr.s.get("active"))
        if now != self._seen:
            self._seen = now
            self.changed.emit()

    @staticmethod
    def _read_mesh(raw):
        out = {"has": False, "name": raw.get("profile_name") or "", "profiles": sorted(raw.get("profiles") or ())}
        probed = raw.get("probed_matrix") or [[]]
        if not probed or not probed[0]:
            return out
        fine = raw.get("mesh_matrix") or [[]]
        if not fine or not fine[0]:
            fine = probed
        flat = [v for row in probed for v in row]
        lo, hi = raw.get("mesh_min") or (0, 0), raw.get("mesh_max") or (1, 1)
        out.update(has=True, min=min(flat), max=max(flat), range=max(flat) - min(flat), cols=len(probed[0]), rows=len(probed),
                   width=hi[0] - lo[0] or 1, depth=hi[1] - lo[1] or 1, probed=[list(r) for r in probed],
                   surface=[thin(r, MAX_SIDE) for r in thin(fine, MAX_SIDE)])
        return out

    def _current(self, axis):
        r = self._results.get(axis)
        if r and r.get("best"):
            return {"type": r["best"], "freq": r["freq"]}
        s = self.pr.settings.get("input_shaper") or {}
        freq = float(s.get(f"shaper_freq_{axis}") or 0)
        return {"type": s.get(f"shaper_type_{axis}") or s.get("shaper_type") or "", "freq": freq}

    def _shaper(self):
        return {"available": "resonance_tester" in self.pr.settings, "x": self._current("x"), "y": self._current("y"),
                "results": self._results}

    def _summary(self):
        s = self._shaper()
        if not s["available"]:
            return tr("No accelerometer")
        return "   ".join(f"{a.upper()} {s[a]['type'].upper()} {s[a]['freq']:.0f} Hz" for a in "xy" if s[a]["freq"]) or tr("Not set")

    def _mesh_summary(self):
        if not self.pr.settings.get("bed_mesh"):
            return tr("Not set up in Klipper")
        return tr("Range %1 mm", f"{self._mesh['range']:.3f}") if self._mesh["has"] else tr("No mesh loaded")

    # ------------------------------------------------------------ réponses de Klipper
    def _line(self, l):
        if not self._task.startswith("shaper"):
            if self._task == "sensor" and re.search(r"accelerometer values|Detected|z =", l, re.I):
                self.pr.toast.emit(l, "info")
            return
        m = re.match(r"Testing axis (\w)", l, re.I)
        if m:
            self._axis = m.group(1).lower()
        m = re.match(r"Testing frequency ([\d.]+) Hz", l)
        if m:
            c = self.pr.settings.get("resonance_tester") or {}
            lo, hi = float(c.get("min_freq") or 5), float(c.get("max_freq") or 133)
            part = min(1.0, max(0.0, (float(m.group(1)) - lo) / max(1, hi - lo)))
            both = self._task == "shaper"
            self._progress = part / 2 + (0.5 if self._axis == "y" else 0) if both else part
            self.changed.emit()
            return
        m = re.match(r"Calculating the best input shaper parameters for (\w) axis", l)
        if m:
            self._axis = m.group(1).lower()
            self._results = dict(self._results, **{self._axis: {"list": [], "curve": [], "best": "", "freq": 0}})
        res = self._results.get(self._axis)
        if res is None:
            return
        m = re.match(r"Fitted shaper '(\w+)' frequency = ([\d.]+) Hz \(vibrations = ([\d.]+)%, smoothing ~= ([\d.]+)\)", l)
        if m:
            res["list"].append({"name": m.group(1), "freq": float(m.group(2)), "vib": float(m.group(3)),
                                "smooth": float(m.group(4)), "accel": 0})
        m = re.match(r"To avoid too much smoothing with '(\w+)', suggested max_accel <= ([\d.]+)", l)
        if m:
            for s in res["list"]:
                if s["name"] == m.group(1):
                    s["accel"] = int(float(m.group(2)))
        m = re.match(r"Recommended shaper_type_(\w) = (\w+), shaper_freq_\w = ([\d.]+) Hz", l)
        if m:
            res["best"], res["freq"] = m.group(2), float(m.group(3))
        m = re.match(r"Shaper calibration data written to (\S+) file", l)
        if m and os.path.isfile(m.group(1)):        # lisible seulement si l'écran est sur la machine de Klipper
            try:
                res["curve"] = read_curve(m.group(1), res["best"])
            except (OSError, ValueError, IndexError) as e:
                print("Courbe illisible :", e)
        self._results = dict(self._results)
        self.changed.emit()

    # ------------------------------------------------------------ commandes
    def _run(self, task, script, done=""):
        s = self.pr.s
        if self._task or s.get("active") or s.get("state") not in ("standby", "complete", "cancelled", "failed"):
            return
        self._task, self._progress, self._axis = task, 0.0, ""
        self.changed.emit()

        def after(ok):
            self._task = ""
            self.changed.emit()
            if ok and done:
                self.pr.toast.emit(done, "info")
        self.pr.run_script(script, after)

    def _home(self):
        return "" if self.pr.s.get("allHomed") else "G28\n"

    @Slot()
    def measureMesh(self):
        own = self.pr.cfg["mesh_gcode"]
        # les sondes Eddy balaient le plateau sans le toucher
        eddy = any(k.startswith(("probe_eddy_current", "probe_eddy_ng")) for k in self.pr.settings)
        self._run("mesh", self._home() + (own or "BED_MESH_CALIBRATE" + (" METHOD=scan" if eddy else "")), tr("Mesh measured."))

    @Slot(str)
    def loadMesh(self, name):
        self._run("load", f'BED_MESH_PROFILE LOAD="{name}"')

    @Slot()
    def clearMesh(self):
        self._run("load", "BED_MESH_CLEAR")

    @Slot(str)
    def measureShaper(self, axis):
        self._run("shaper" + axis, self._home() + "SHAPER_CALIBRATE" + (f" AXIS={axis.upper()}" if axis else ""), tr("Measurement finished."))

    @Slot()
    def testSensor(self):
        self._run("sensor", "ACCELEROMETER_QUERY")

    @Slot()
    def save(self):
        if not self._task and not self.pr.s.get("active"):
            self.pr.saving = True
            self.pr.run_script("SAVE_CONFIG", lambda ok: None, restarts=True)

    mesh = Property("QVariantMap", lambda self: self._mesh, notify=meshChanged)
    meshReady = Property(bool, lambda self: bool(self.pr.settings.get("bed_mesh")), notify=changed)
    meshSummary = Property(str, _mesh_summary, notify=meshChanged)
    shaper = Property("QVariantMap", _shaper, notify=changed)
    shaperSummary = Property(str, _summary, notify=changed)
    task = Property(str, lambda self: self._task, notify=changed)
    progress = Property(float, lambda self: self._progress, notify=changed)
    pending = Property(bool, lambda self: bool(self.pr.raw("configfile").get("save_config_pending")), notify=changed)
    free = Property(bool, lambda self: not self._task and not self.pr.s.get("active")
                    and self.pr.s.get("state") in ("standby", "complete", "cancelled", "failed"), notify=changed)
