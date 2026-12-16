"""Mise à jour de bout en bout sur un dépôt local : version saine, machine occupée, version cassée.

    DISPLAY=:0 python3 tests/test_update.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = tempfile.mkdtemp()
os.environ.update(XDG_STATE_HOME=f"{T}/state", XDG_CONFIG_HOME=f"{T}/conf", QT_QUICK_BACKEND="software",
                  GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t",
                  GIT_CONFIG_GLOBAL="/dev/null", PYTHONDONTWRITEBYTECODE="1")
dev, app = f"{T}/dev", f"{T}/app"
bad = 0


def sh(*c, cwd=None):
    return subprocess.run(c, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def release(version, breakage=""):
    with open(f"{dev}/zscreen/__init__.py", "w", encoding="utf-8") as f:
        f.write(f'APP_NAME = "ZEBU Screen"\nVERSION = "{version}"\n{breakage}\n')
    sh("git", "commit", "-qam", version, cwd=dev)
    sh("git", "push", "-q", "origin", "main", cwd=dev)


def check(what, ok):
    global bad
    print(("  ok     " if ok else "  ÉCHEC  ") + what)
    bad += not ok


DRIVE = """
import sys; sys.path.insert(0, {app!r})
from zscreen import updater as U
from zscreen.qt import QT, QGuiApplication, QTimer
class P: s = {{"active": {active}, "busy": False}}
class C: data = {{"auto_update": True}}
U.IDLE = -1
q = QGuiApplication(["t"]); u = U.Updater(C(), P())
u.restart.connect(q.quit)
def tick():
    if u._state in ("error", "blocked", "current"): q.quit()
    u._auto()
t = QTimer(); t.timeout.connect(tick); t.start(200)
QTimer.singleShot(4000, q.quit); u.check()
q.exec() if QT == 6 else q.exec_()
print(u._state, "|", u.text)
"""


def drive(active=False):
    r = subprocess.run([sys.executable, "-c", DRIVE.format(app=app, active=active)], capture_output=True, text=True)
    return r.stdout.strip() or r.stderr


sh("git", "init", "-q", "--bare", "-b", "main", f"{T}/hub.git")
shutil.copytree(SRC, dev, ignore=shutil.ignore_patterns(".git", "__pycache__"))
sh("git", "init", "-q", "-b", "main", cwd=dev)
sh("git", "add", "-A", cwd=dev)
sh("git", "commit", "-qm", "base", cwd=dev)
sh("git", "remote", "add", "origin", f"{T}/hub.git", cwd=dev)
sh("git", "push", "-q", "origin", "main", cwd=dev)
sh("git", "clone", "-q", f"{T}/hub.git", app)
head = lambda: sh("git", "rev-parse", "HEAD", cwd=app)
version = lambda: open(f"{app}/zscreen/__init__.py").read().split('VERSION = "')[1].split('"')[0]

check("rien de neuf : à jour", "current" in drive())
release("9.1.0")
out = drive(active=True)
check("impression en cours : signalée, pas installée", "available" in out and version() != "9.1.0")
out = drive()
check("machine libre : installée", "restart" in out and version() == "9.1.0")
good = head()


def start(seconds):
    """Comme systemd : un démarrage par xinit ; renvoie vrai si l'interface tient."""
    p = subprocess.Popen([f"{app}/scripts/run.sh"], env=dict(os.environ, ZEBU_PYTHON=sys.executable),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(seconds)
    alive = p.poll() is None
    if alive:
        p.terminate()
        p.wait()
    return alive


check("la nouvelle version démarre", start(33))
check("puis est validée au bout de 30 s", not os.path.exists(f"{T}/state/zebu-screen/maj-en-cours"))
release("9.2.0", "raise RuntimeError('version cassée')")
drive()
check("version cassée installée", version() == "9.2.0")
check("elle plante deux fois", not start(3) and not start(3))
check("au 3e démarrage, l'ancienne revient", start(6) and head() == good)
check("et la version cassée n'est plus reprise", "blocked" in drive() and head() == good)
release("9.3.0")
drive()
check("le correctif suivant s'installe", version() == "9.3.0")
shutil.rmtree(T, ignore_errors=True)
print("Tout est bon." if not bad else f"{bad} échec(s)")
sys.exit(bool(bad))
