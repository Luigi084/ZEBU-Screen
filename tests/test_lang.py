"""Chaque texte de l'interface est traduit dans chaque langue, avec les mêmes %1, %2."""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
used = set()
for p in glob.glob(f"{ROOT}/qml/**/*.qml", recursive=True) + glob.glob(f"{ROOT}/zscreen/*.py"):
    with open(p, encoding="utf-8") as f:
        used |= set(re.findall(r'\btr\("([^"]+)"', f.read()))
for p in glob.glob(f"{ROOT}/themes/*.json"):
    used.add(json.load(open(p, encoding="utf-8"))["name"])
bad = 0
for p in sorted(glob.glob(f"{ROOT}/lang/*.json")):
    d, lang = json.load(open(p, encoding="utf-8")), os.path.basename(p)
    if lang == "en.json":
        continue
    for k in sorted(used | set(d) - {"_name"}):
        if k not in d or sorted(re.findall(r"%\d", k)) != sorted(re.findall(r"%\d", d[k])):
            print(f"{lang}: {k}")
            bad += 1
print("Tout est bon." if not bad else f"{bad} texte(s) à revoir")
sys.exit(bool(bad))
