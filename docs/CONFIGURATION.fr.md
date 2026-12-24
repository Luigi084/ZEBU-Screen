# Réglages : `~/.config/zebu-screen/config.json`

Ne mettre que ce que l'on veut changer, puis `zebu-screen relancer`.

```json
{
  "printers": [
    {"name": "Petite CoreXY", "host": "127.0.0.1", "port": 7125},
    {"name": "Grande CoreXY", "host": "192.168.1.50", "port": 7125}
  ],
  "language": "fr",
  "theme": "carbone-vert",
  "rotation": 0,
  "logo": "~/.config/zebu-screen/logo.png",
  "presets": [
    {"name": "PETG", "extruder": 230, "heater_bed": 70},
    {"name": "ABS", "extruder": 245, "heater_bed": 100, "chambre": 45}
  ],
  "quick": [
    {"label": "Origines", "icon": "home", "gcode": "G28"},
    {"label": "Plaque PEI", "icon": "swap-horizontal", "gcode": "CHANGER_PEI", "confirm": true}
  ],
  "pages": ["home", "heat", "move", "files", "macros", "settings"]
}
```

| Clé | Rôle |
|---|---|
| `printers` | Une ou plusieurs machines ; on passe de l'une à l'autre dans Réglages. Ajouter `api_key` si Moonraker l'exige |
| `language` | `fr`, `en`, `de`, `es`, `it` ou `pt` ; demandée au premier lancement |
| `auto_update` | `true` : mise à jour seule, machine libre et écran non touché depuis 5 min. `false` : bouton dans Réglages |
| `rotation` | 0, 90, 180 ou 270 : image **et** tactile tournent ensemble. Laisser 0 si le système tourne déjà l'écran |
| `presets` | Préchauffages. Inutile si vous avez des macros Klipper `PREHEAT_PLA` ou `PRECHAUFFE_PLA` (une par matière), ou des préréglages Fluidd ou Mainsail : ils sont repris tout seuls, dans cet ordre. Ceux écrits ici passent avant. Chaque clé autre que `name` est le nom Klipper d'une chauffe |
| `quick` | Jusqu'à 6 boutons d'accueil : texte, icône (noms dans `zscreen/icons.py`), G-code, `confirm` pour demander avant |
| `pages` | Ordre et choix des pages. `{"file": "ma_page.qml", "label": "Ma page", "icon": "grid"}` ajoute la sienne, à placer dans `~/.config/zebu-screen/pages/` |
| `filament` | Page Filament. `load_macro` et `unload_macro` : vos macros (`LOAD_FILAMENT`, `UNLOAD_FILAMENT` et noms courants détectés seuls). Sans macro : `load_mm`, `purge_mm`, `unload_mm`, `speed`, `purge_speed`. `temps` : température de chargement par matière, si le préchauffage est trop froid pour extruder |
| `camera` | `{"name": "", "print": false, "fps": 10}` : caméra affichée, visible ou non pendant l'impression, images par seconde. Réglable à l'écran. Les caméras viennent de Moonraker (celles de Fluidd et Mainsail), avec leur rotation. Pour une autre, ajouter `"camera": "http://…"` à la machine dans `printers` : flux MJPEG ou image JPEG |
| `mesh_gcode` | Commande de mesure du plateau, par exemple une de vos macros. Vide : `BED_MESH_CALIBRATE`, avec `METHOD=scan` pour une sonde Eddy |
| `wave_level`, `wave_z` | Niveau de la pièce pendant l'impression selon la hauteur (`"height"`) ou le pourcentage (`"progress"`), et hauteur affichée sous le numéro de couche (`true`/`false`). Réglables à l'écran |
| `themes_url` | Adresse du catalogue de « Plus de thèmes », pour utiliser un autre dépôt que [ZEBU-Screen-themes](https://github.com/Luigi084/ZEBU-Screen-themes) |
| `light_macros` | Macro lancée par le bouton de la lumière : la première que la machine possède. Par défaut : `TOGGLE_LED` et ses variantes. L'ampoule suit la sortie (`SET_PIN`) ou la LED (`SET_LED`) que la macro commande |
| `move_macros` | Macros ajoutées dans Déplacer si la machine les possède (2 au plus). Par défaut : `CHANGEMENT_PEI` et ses variantes |
| `hidden_macros` | Macros à masquer, en plus de celles qui commencent par `_` |
| `move_speed`, `move_speed_z`, `extrude_speed` | Vitesses des déplacements manuels, en mm/s |
| `standby_min` | Minutes avant l'écran de veille (horloge), 0 pour jamais. `standby_printing` : `false` pour garder l'écran allumé pendant une impression. `standby_stars` : `false` pour l'heure seule, sans les étoiles. Réglable à l'écran |
| `night` | `{"enabled": true, "start": "23:00", "end": "08:00", "level": 0.4}` |

## Page personnelle

```qml
import QtQuick 2.15
import Zebu 1.0

Column {
    spacing: 10
    Txt { text: L.tr("Nozzle") + " : " + Math.round(pr.s.temps["extruder"].t) + "°" }
    Btn { label: "Purger"; kind: "accent"; onClicked: pr.gcode("PURGE_LIGNE") }
}
```
