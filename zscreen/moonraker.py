"""Client Moonraker (JSON-RPC sur websocket), dans un fil séparé."""
import itertools
import json
import threading
import time

import websocket

from .qt import QObject, Signal
from . import APP_NAME, VERSION


class Moonraker(QObject):
    opened = Signal()
    closed = Signal()
    message = Signal(object)

    def __init__(self, host, port=7125, api_key=""):
        super().__init__()
        self.url = f"ws://{host}:{port}/websocket"
        self.http = f"http://{host}:{port}"
        self.api_key = api_key
        self._ids = itertools.count(1)
        self._cb = {}
        self._ws = None
        self._run = True
        self.message.connect(self._dispatch)
        self.notify = None          # fonction(méthode, paramètres)
        threading.Thread(target=self._loop, daemon=True).start()

    # ---- fil réseau
    def _loop(self):
        while self._run:
            try:
                ws = websocket.create_connection(self.url, timeout=5)
                ws.settimeout(20)
                self._ws = ws
                self.opened.emit()
                while self._run:
                    try:
                        raw = ws.recv()
                    except websocket.WebSocketTimeoutException:
                        ws.ping()   # silence prolongé : lève une erreur si la liaison est morte
                        continue
                    if not raw:
                        break
                    self.message.emit(json.loads(raw))
            except Exception:
                pass
            had = self._ws is not None
            self._ws = None
            if self._run:
                if had:
                    try:
                        self.closed.emit()
                    except RuntimeError:    # application en cours de fermeture
                        return
                time.sleep(2)

    # ---- fil principal
    def _dispatch(self, m):
        if not self._run:
            return
        if "method" in m:
            if self.notify:
                self.notify(m["method"], m.get("params") or [])
            return
        cb = self._cb.pop(m.get("id"), None)
        if cb:
            err = m.get("error")
            cb(m.get("result"), (err.get("message") or str(err)) if err else None)

    def call(self, method, params=None, cb=None):
        """Envoie une requête ; cb(résultat, erreur). Renvoie False si la liaison est coupée."""
        ws = self._ws
        if not ws:
            return False
        i = next(self._ids)
        if cb:
            self._cb[i] = cb
        try:
            ws.send(json.dumps({"jsonrpc": "2.0", "method": method, "params": params or {}, "id": i}))
            return True
        except Exception:
            self._cb.pop(i, None)
            return False

    def identify(self, cb):
        p = {"client_name": APP_NAME, "version": VERSION, "type": "display",
             "url": "https://github.com/Luigi084/ZEBU-Screen"}
        if self.api_key:
            p["api_key"] = self.api_key
        self._cb.clear()
        self.call("server.connection.identify", p, cb)

    def stop(self):
        self._run = False
        self.notify = None
        ws = self._ws
        if ws:
            try:
                ws.close()
            except Exception:
                pass
