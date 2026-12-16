"""Traductions : lang/xx.json, clés en anglais. Un texte absent s'affiche en anglais.

Une langue personnelle se place dans ~/.config/zebu-screen/lang/.
"""
import json
import locale
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIRS = [os.path.join(HERE, "lang"),
        os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "zebu-screen", "lang")]
_words, _lang = {}, "en"


def _load():
    out = {}
    for d in DIRS:
        for fn in sorted(os.listdir(d)) if os.path.isdir(d) else ():
            if fn.endswith(".json"):
                try:
                    with open(os.path.join(d, fn), encoding="utf-8") as f:
                        out.setdefault(fn[:-5], {}).update(json.load(f))
                except (OSError, ValueError) as e:
                    print(f"{fn}: {e}")
    return out


_all = _load()


def available():
    return [{"id": k, "name": v.get("_name", k)} for k, v in sorted(_all.items(), key=lambda x: x[1].get("_name", x[0]))]


def use(lang=""):
    """Choisit la langue ; vide : celle du système, sinon l'anglais."""
    global _words, _lang
    lang = lang or (locale.getlocale()[0] or os.environ.get("LANG", ""))[:2].lower()
    _lang = lang if lang in _all else "en"
    _words = _all.get(_lang, {})


def current():
    return _lang


def words():
    return _words


def tr(text, *args):
    out = _words.get(text) or text
    for i, a in enumerate(args, 1):
        out = out.replace(f"%{i}", str(a))
    return out
