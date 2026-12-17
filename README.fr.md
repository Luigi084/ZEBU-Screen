# ZEBU Screen

[English](README.md)

Interface tactile moderne pour imprimantes Klipper, branchée sur Moonraker. Elle s'installe à côté de KlipperScreen et ne modifie ni Klipper, ni sa configuration.

![Paysage](docs/landscape-fr.png)
![Portrait](docs/portrait-fr.png)

*Captures faites avec l'imprimante et la caméra simulées de `tools/`.*

- La pièce se remplit à l'écran, couche par couche, comme de l'eau.
- Veille : un ciel étoilé qui tourne autour de l'heure.
- De vrais boutons en relief, qui s'enfoncent.
- Paysage, portrait, rotation intégrée, du 480x320 au 1920x480.
- Six langues : français, anglais, allemand, espagnol, italien, portugais.
- Neuf thèmes, clairs et sombres. Un thème = un fichier de quatre lignes : [créer un thème](docs/THEMES.fr.md).
- D'autres thèmes à télécharger depuis l'écran : [ZEBU-Screen-themes](https://github.com/Luigi084/ZEBU-Screen-themes).
- Pages, boutons et préchauffages au choix : [réglages](docs/CONFIGURATION.fr.md).
- Reprend vos macros `PREHEAT_…`, ou vos préréglages de température de Fluidd ou Mainsail.
- Chargement et déchargement du filament, buse chauffée d'abord, avec l'extrudeur animé.
- Maillage du plateau en 3D et input shaper, mesurés et enregistrés depuis l'écran.
- Caméra de Fluidd ou Mainsail, à côté de la pièce pendant l'impression et en grand d'un appui.
- Ventilateurs réglables, dans Chauffe.
- Lumière : un bouton apparaît dans le bandeau si Klipper a une macro [`TOGGLE_LED`](#macros-reconnues).
- Wi-Fi réglable depuis l'écran (NetworkManager), clavier compris.
- Fenêtres `action:prompt` des macros.

## Installer

Sur Debian 12 ou 13, Raspberry Pi OS, Ubuntu ou Armbian, avec l'utilisateur de Klipper :

```
curl -fsSL https://raw.githubusercontent.com/Luigi084/ZEBU-Screen/main/get.sh | bash
```

L'écran bascule aussitôt. Tant que vous ne l'avez pas adopté, un redémarrage ramène KlipperScreen.

| Commande | Effet |
|---|---|
| `zebu-screen garder` | l'adopter au démarrage |
| `zebu-screen retour` | revenir à KlipperScreen |
| `zebu-screen journal` | voir les messages |
| `~/ZEBU-Screen/install.sh --uninstall` | tout retirer |

## Macros reconnues

Rien à régler dans ZEBU Screen : si la macro existe dans Klipper, même dans un fichier à part, le bouton apparaît. Majuscules ou minuscules, peu importe.

| Macro | Ce qui apparaît |
|---|---|
| `TOGGLE_LED` | Bouton de la lumière, dans le bandeau et sur la caméra en grand |
| `CHANGEMENT_PEI` (ou `CHANGER_PEI`, `CHANGE_PEI`) | Bouton dans Déplacer, pour recalibrer après un changement de plaque |
| `PREHEAT_PLA`, `PREHEAT_PETG`… (ou `PRECHAUFFE_…`) | Boutons de préchauffage, un par macro |
| `LOAD_FILAMENT`, `UNLOAD_FILAMENT` (ou `CHARGER_FILAMENT`, `RETIRER_FILAMENT`) | Utilisées par la page Filament |

Vos macros portent un autre nom ? Indiquez-le dans les [réglages](docs/CONFIGURATION.fr.md). Les autres macros restent dans la page Macros.

### Lumière : `TOGGLE_LED`

Chaque appui lance la macro. L'ampoule s'allume avec la lumière, et le trait dessous indique l'intensité, même si elle change depuis Fluidd ou une autre macro. Pour cela, la macro doit contenir elle-même `SET_PIN PIN=…` ou `SET_LED LED=…`.

<details>
<summary>Exemple à copier : 30, 60, 100 %, puis éteint</summary>

```
[output_pin caselight]
pin: PA0                # la sortie de votre carte
pwm: true
value: 0.3              # intensité au démarrage
shutdown_value: 0
cycle_time: 0.0025

[gcode_macro TOGGLE_LED]
description: Lumière : 30, 60, 100 %, puis éteint
gcode:
    {% set v = printer['output_pin caselight'].value %}
    {% if v < 0.15 %}
        SET_PIN PIN=caselight VALUE=0.3
    {% elif v < 0.45 %}
        SET_PIN PIN=caselight VALUE=0.6
    {% elif v < 0.8 %}
        SET_PIN PIN=caselight VALUE=1
    {% else %}
        SET_PIN PIN=caselight VALUE=0
    {% endif %}
```

</details>

### Changement de plaque : `CHANGEMENT_PEI`

ZEBU Screen ne fait que lancer votre macro : c'est elle qui contient la calibration adaptée à votre sonde. Si elle pose une question avec `action:prompt`, la fenêtre s'affiche à l'écran. Sinon, ZEBU Screen demande une confirmation avant de la lancer.

<details>
<summary>Exemple à adapter : question à l'écran, puis nouveau maillage</summary>

```
[respond]

[gcode_macro CHANGEMENT_PEI]
description: Recalibre après un changement de plaque
gcode:
    RESPOND TYPE=command MSG="action:prompt_begin Changement de PEI"
    RESPOND TYPE=command MSG="action:prompt_text Plaque propre et bien à plat ?"
    RESPOND TYPE=command MSG="action:prompt_footer_button Annuler|RESPOND TYPE=command MSG=action:prompt_end|secondary"
    RESPOND TYPE=command MSG="action:prompt_footer_button Lancer|_PEI_START|primary"
    RESPOND TYPE=command MSG="action:prompt_show"

[gcode_macro _PEI_START]
gcode:
    RESPOND TYPE=command MSG="action:prompt_end"
    G28
    M190 S60                # température habituelle de votre plateau
    BED_MESH_CALIBRATE      # ajoutez avant la calibration de votre sonde, si besoin
    SAVE_CONFIG             # enregistre et redémarre Klipper
```

`[respond]` ne doit figurer qu'une fois dans votre configuration.

</details>

## Mises à jour

Automatiques, jamais pendant une impression. Si une version ne démarre pas, la précédente revient toute seule. Réglages permet de passer à la demande.

## Pas encore là

Calibration Z, macros avec paramètres.

## Essayer sur un PC

```
pip install PyQt6 websocket-client websockets pillow
python3 tools/sim_moonraker.py --state printing
python3 zebu_screen.py --host 127.0.0.1 --size 800x480
```

## Licence

Auteur : [Luigi Laplace](AUTHORS.md). GPL-3.0. Polices Barlow (OFL 1.1) et icônes Material Design, voir `assets/`.
