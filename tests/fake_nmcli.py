#!/usr/bin/env python3
"""Faux nmcli : mêmes sorties que le vrai (1.46, vérifiées), état gardé dans $FAKE_NM. Mot de passe bon : « Zebu-2026! »."""
import json
import os
import sys

P = os.environ["FAKE_NM"]
try:
    S = json.load(open(P, encoding="utf-8"))
except OSError:
    S = {"on": True, "cur": "Freebox: salon\\2", "saved": {"Freebox: salon\\2": "uuid-1"}, "perm": "yes", "dev": True, "log": []}
AIR = [("Freebox: salon\\2", 82, "WPA2"), ("Freebox: salon\\2", 55, "WPA2"), ("Atelier", 64, "WPA2 WPA3"), ("Café ouvert", 38, ""),
       ("Bureau", 22, "WPA2 802.1X"), ("", 60, "WPA2")]
a = sys.argv[1:]
esc = lambda s: s.replace("\\", "\\\\").replace(":", "\\:")


def end(code=0, err=""):
    json.dump(S, open(P, "w", encoding="utf-8"))
    if err:
        print(err, file=sys.stderr)
    sys.exit(code)


def deny():
    if S["perm"] != "yes":
        end(4, "Error: not authorized to control networking.")


S["log"].append(a)
if a[-1] == "general":
    print("enabled" if S["on"] else "disabled")
elif a[-1] == "permissions":
    for n in ("enable-disable-wifi", "network-control", "settings.modify.system", "wifi.scan"):
        print(f"org.freedesktop.NetworkManager.{n}:{S['perm']}")
elif a[-1] == "device":
    print("eth0:ethernet:connected:Wired connection 1")
    if S["dev"]:
        print("wlan0:wifi:" + ("unavailable:" if not S["on"] else f"connected:{esc(S['cur'])}" if S["cur"] else "disconnected:"))
elif a[-2:] == ["connection", "show"]:
    print("uuid-eth:802-3-ethernet")
    for u in S["saved"].values():
        print(f"{u}:802-11-wireless")
elif "802-11-wireless.ssid" in a:
    print(next(s for s, u in S["saved"].items() if u == a[-1]))
elif "list" in a:
    for s, sig, sec in AIR:
        print(f"{'*' if s and s == S['cur'] and sig != 55 else ' '}:{esc(s)}:{sig}:{sec}")
elif "IP4.ADDRESS" in a:
    print("192.168.1.148/24" if S["cur"] else "")
elif a[0] == "radio":
    deny()
    S["on"] = a[2] == "on"
    S["cur"] = "" if not S["on"] else next(iter(S["saved"]), "")
elif "connect" in a:
    deny()
    ssid = a[a.index("connect") + 1]
    sec = next(x[2] for x in AIR if x[0] == ssid)
    S["saved"][ssid] = "uuid-" + ssid
    if sec and ("password" not in a or a[a.index("password") + 1] != "Zebu-2026!"):
        end(4, "Error: Connection activation failed: Secrets were required, but not provided.")
    S["cur"] = ssid
elif "up" in a:
    S["cur"] = next(s for s, u in S["saved"].items() if u == a[a.index("uuid") + 1])
elif "delete" in a:
    deny()
    ssid = next(s for s, u in S["saved"].items() if u == a[-1])
    del S["saved"][ssid]
    S["cur"] = "" if S["cur"] == ssid else S["cur"]
end()
