"""Lecture et écriture de config.json, chargement des thèmes."""
import copy
import json
import os

from .i18n import tr
from .theme import read_theme

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER_DIR = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"),
                        "zebu-screen")

DEFAULTS = {
    "printers": [{"name": "Mon imprimante", "host": "127.0.0.1", "port": 7125}],
    "language": "",                 # vide : demandée au premier lancement
    "theme": "atelier",
    "rotation": 0,                  # 0, 90, 180, 270 (laisser 0 si X11 tourne déjà l'image)
    "hide_cursor": True,
    "themes_url": "https://raw.githubusercontent.com/Luigi084/ZEBU-Screen-themes/main",     # catalogue de thèmes
    "logo": "",                     # chemin d'une image PNG/SVG affichée sur l'accueil
    "pages": ["home", "heat", "move", "files", "macros", "settings"],
    # utilisés seulement si ni config.json, ni Fluidd, ni Mainsail n'en définissent
    "presets": [
        {"name": "PLA", "extruder": 200, "heater_bed": 60},
        {"name": "PETG", "extruder": 230, "heater_bed": 70},
        {"name": "ABS", "extruder": 245, "heater_bed": 100},
    ],
    "quick": [
        {"label": "Home all", "icon": "home", "gcode": "G28"},
        {"label": "Motors off", "icon": "engine-off", "gcode": "M84"},
    ],
    "filament": {
        "load_macro": "", "unload_macro": "",       # vide : détectée (LOAD_FILAMENT…), sinon séquence intégrée
        "load_mm": 60, "purge_mm": 30, "unload_mm": 80,
        "speed": 5, "purge_speed": 3,               # mm/s
        # température de chargement par matière, si le préchauffage est trop froid pour extruder
        "temps": {"PLA": 210, "PETG": 230, "ABS": 245, "ASA": 250, "TPU": 225},
    },
    "mesh_gcode": "",               # commande de mesure du plateau ; vide : BED_MESH_CALIBRATE
    # macros affichées dans la page Déplacer quand la machine les possède (2 au plus)
    "move_macros": ["CHANGEMENT_PEI", "CHANGER_PEI", "CHANGE_PEI", "PEI_CHANGE"],
    # interrupteur de la lumière, dans le bandeau : la première que la machine possède
    "light_macros": ["TOGGLE_LED", "LED_TOGGLE", "TOGGLE_LIGHT", "LIGHT_TOGGLE", "TOGGLE_CASELIGHT", "TOGGLE_LED2"],
    # caméra : celle affichée (nom dans Fluidd), montrée pendant l'impression, images par seconde
    "camera": {"name": "", "print": False, "fps": 10},
    "hidden_macros": [],
    "extrude_speed": 5,             # mm/s
    "move_speed": 100,              # mm/s en X/Y
    "move_speed_z": 10,             # mm/s en Z
    "auto_update": True,            # mise à jour depuis GitHub, machine libre
    "standby_printing": True,       # veille permise aussi pendant une impression
    "standby_min": 10,              # écran de veille après N minutes (0 = jamais)
    "wave_level": "height",         # niveau de la vague : "height" (Z / hauteur finale) ou "progress" (avancement du fichier)
    "wave_z": True,                 # hauteur actuelle sous le numéro de couche
    "standby_stars": True,          # ciel étoilé autour de l'heure ; false : l'heure seule
    "night": {"enabled": True, "start": "23:00", "end": "08:00", "level": 0.4},
}


def merge(base, over):
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


class Config:
    def __init__(self, path=None):
        self.path = path or os.path.join(USER_DIR, "config.json")
        self.user = {}
        self.error = ""
        if os.path.isfile(self.path) and os.path.getsize(self.path):
            try:
                with open(self.path, encoding="utf-8") as f:
                    self.user = json.load(f)
            except (OSError, ValueError) as e:
                self.error = tr("Unreadable config.json: %1", e)
        self.data = merge(DEFAULTS, self.user)

    def set(self, key, value):
        """Change un réglage et l'enregistre, sans toucher au reste du fichier."""
        self.user[key] = value
        self.data[key] = value
        if self.error:              # ne jamais écraser un fichier que l'on n'a pas su lire
            return False
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.user, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())    # survit à une coupure de courant
        os.replace(tmp, self.path)
        return True


DEPOT = os.path.join(USER_DIR, "themes-depot")      # thèmes téléchargés ; les vôtres restent dans « themes »


def themes_dirs():
    return [DEPOT, os.path.join(HERE, "themes"), os.path.join(USER_DIR, "themes")]


def load_themes():
    """Thèmes téléchargés, fournis, puis personnels (~/.config/zebu-screen/themes) : à nom égal, le dernier gagne."""
    themes = {}
    for folder in themes_dirs():
        if not os.path.isdir(folder):
            continue
        for fn in sorted(os.listdir(folder)):
            if not fn.endswith(".json"):
                continue
            t, errors, _ = read_theme(os.path.join(folder, fn))
            if errors:
                print(f"Thème ignoré {fn} : " + " ; ".join(errors))
            else:
                themes[t["id"]] = t
    return themes
