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
- Pages, boutons et préchauffages au choix : [réglages](docs/CONFIGURATION.fr.md).
- Reprend vos macros `PREHEAT_…`, ou vos préréglages de température de Fluidd ou Mainsail.
- Chargement et déchargement du filament, buse chauffée d'abord.
- Maillage du plateau en 3D et input shaper, mesurés et enregistrés depuis l'écran.
- Caméra de Fluidd ou Mainsail, à côté de la pièce pendant l'impression et en grand d'un appui.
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

Auteur : Luigi Laplace. GPL-3.0. Polices Barlow (OFL 1.1) et icônes Material Design, voir `assets/`.
