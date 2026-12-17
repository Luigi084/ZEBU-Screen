"""Thèmes : lecture, couleurs déduites et contrôle du cahier des charges (docs/THEMES.md).

Vérifier un thème :  python3 -m zscreen.theme mon_theme.json
"""
import json
import os
import pathlib
import re
import sys

REQUIRED = ("name", "bg", "text", "accent")
COLORS = ("bg", "surface", "raised", "line", "text", "muted", "accent", "onAccent",
          "hot", "ok", "warn", "err")
DEFAULTS = {"hot": "#ff8b3d", "ok": "#6fcf7c", "warn": "#f2b63c", "err": "#f2574d",
            "radius": 10, "relief": 4, "order": 100, "background": "plain", "background_image": "",
            "font": "Barlow", "font_display": "Barlow Condensed",
            "pattern": "", "pattern_relief": 50, "pattern_scale": 100}
META = ("name", "author", "version")                     # sans effet sur l'affichage, sauf le nom
RANGES = {"radius": (0, 26), "relief": (0, 6), "pattern_relief": (0, 100), "pattern_scale": (50, 200)}
# motifs dessinés par l'écran (qml/Patterns.js) ; un motif inconnu est ignoré : l'image de fond, s'il y en a une, le remplace
PATTERNS = ("gradient", "honeycomb", "treadplate", "carbon3d")


def rgb(c):
    return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def mix(a, b, k):
    """k = part de b dans le mélange."""
    return "#" + "".join(f"{round(x + (y - x) * k):02x}" for x, y in zip(rgb(a), rgb(b)))


def luminance(c):
    v = [x / 255 for x in rgb(c)]
    v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contrast(a, b):
    x, y = sorted((luminance(a), luminance(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def read_theme(path):
    """Renvoie (thème complet, erreurs, avertissements)."""
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError) as e:
        return {}, [f"fichier illisible ({e})"], []
    return complete(raw, os.path.splitext(os.path.basename(path))[0], os.path.dirname(os.path.abspath(path)))


def complete(raw, tid, folder=""):
    """Thème brut (dict) → thème complet, couleurs déduites comprises. Même retour que read_theme."""
    if not isinstance(raw, dict):
        return {}, ["le fichier doit contenir un objet { … }"], []
    errors = [f"« {k} » manquant" for k in REQUIRED if not raw.get(k)]
    known = set(COLORS) | set(DEFAULTS) | set(META)
    warns = [f"« {k} » inconnu, ignoré" for k in raw if k not in known]
    for k in COLORS:
        if k in raw and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(raw[k])):
            errors.append(f"« {k} » doit être une couleur du type #1a2b3c")
    for k, (lo, hi) in RANGES.items():
        if k in raw and not (isinstance(raw[k], (int, float)) and lo <= raw[k] <= hi):
            errors.append(f"« {k} » doit être un nombre de {lo} à {hi}")
    if raw.get("background", "plain") not in ("plain", "carbon"):
        errors.append("« background » doit valoir plain ou carbon")
    if "pattern" in raw and not isinstance(raw["pattern"], str):
        errors.append("« pattern » doit être un nom de motif")
    if errors:
        return {}, errors, warns

    bg, tx = raw["bg"], raw["text"]
    t = dict(DEFAULTS, surface=mix(bg, tx, 0.06), raised=mix(bg, tx, 0.19), line=mix(bg, tx, 0.26),
             muted=mix(tx, bg, 0.32),
             onAccent=max(("#ffffff", "#10161a"), key=lambda c: contrast(c, raw["accent"])))
    t.update({k: v for k, v in raw.items() if k in known})
    t["id"] = tid
    if t["pattern"] and t["pattern"] not in PATTERNS:
        warns.append(f"« pattern » : motif inconnu ({t['pattern']}), ignoré")
        t["pattern"] = ""
    t["edge"] = mix(t["raised"], "#000000", 0.42)         # tranche des boutons
    t["accentEdge"] = mix(t["accent"], "#000000", 0.45)
    t["danger"] = mix(t["err"], "#b80000", 0.6)           # touches et messages d'alerte
    t["errEdge"] = mix(t["danger"], "#000000", 0.45)
    t["onErr"] = "#ffffff"
    t["dark"] = luminance(bg) < 0.2
    # accentuation lisible en texte ou en trait fin : assombrie (ou éclaircie) si le fond l'exige
    ink, k = t["accent"], 0.0
    while contrast(ink, t["bg"]) < 4.5 and k < 0.9:
        k += 0.04
        ink = mix(t["accent"], "#ffffff" if t["dark"] else "#000000", k)
    t["accentInk"] = ink
    t["series"] = [t["hot"]] + (["#4aa8e8", "#b48cf2", "#3fc1a5", "#d9c24a", "#9aa5aa"] if t["dark"] else
                                ["#1769aa", "#7b45b8", "#0d7f6a", "#7d6a00", "#5a666d"])
    img = t["background_image"]
    if img:
        img = os.path.expanduser(img)
        t["background_image"] = img if os.path.isabs(img) else \
            os.path.join(folder, img)
        if not os.path.isfile(t["background_image"]):
            warns.append(f"image de fond introuvable : {t['background_image']}")
            t["background_image"] = ""
    t["background_url"] = pathlib.Path(t["background_image"]).as_uri() if t["background_image"] else ""

    for a, b, mini in (("text", "bg", 7), ("text", "raised", 4.5), ("muted", "bg", 4.5),
                       ("muted", "surface", 4.5), ("onAccent", "accent", 4.5),
                       ("accent", "bg", 1.6), ("hot", "bg", 3), ("ok", "bg", 3), ("warn", "bg", 3),
                       ("err", "bg", 3)):
        c = contrast(t[a], t[b])
        if c < mini:
            warns.append(f"« {a} » sur « {b} » : contraste {c:.1f}, il faut au moins {mini}")
    return t, errors, warns


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    bad = False
    for p in sys.argv[1:]:
        _, errors, warns = read_theme(p)
        bad |= bool(errors)
        print(f"{p} : " + ("REFUSÉ" if errors else "correct" if not warns else "utilisable, à revoir"))
        for e in errors:
            print("   erreur :", e)
        for w in warns:
            print("   attention :", w)
    sys.exit(bad)


if __name__ == "__main__":
    main()
