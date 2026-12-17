# ZEBU Screen

[Français](README.fr.md)

A modern touch interface for Klipper printers, talking to Moonraker. It installs next to KlipperScreen and changes neither Klipper nor its configuration.

![Landscape](docs/landscape-en.png)
![Portrait](docs/portrait-en.png)

*Screenshots taken with the simulated printer and camera in `tools/`.*

- The part fills up on screen, layer by layer, like water.
- Standby: a starry sky turning around the clock.
- Real raised buttons that press down.
- Landscape, portrait, built-in rotation, from 480x320 to 1920x480.
- Six languages: English, French, German, Spanish, Italian, Portuguese.
- Nine themes, light and dark. A theme is a four-line file: [make a theme](docs/THEMES.md).
- More themes to download from the screen: [ZEBU-Screen-themes](https://github.com/Luigi084/ZEBU-Screen-themes).
- Choose your pages, buttons and preheats: [settings](docs/CONFIGURATION.md).
- Uses your `PREHEAT_…` macros, or your Fluidd or Mainsail temperature presets.
- Filament loading and unloading, nozzle heated first, with an animated extruder.
- Bed mesh in 3D and input shaper, measured and saved from the screen.
- Camera from Fluidd or Mainsail, next to the part while printing and full size at a touch.
- Fans can be set, on the Heat page.
- Light: a key appears in the header when Klipper has a [`TOGGLE_LED`](#macros-it-recognises) macro.
- Wi-Fi set from the screen (NetworkManager), with an on-screen keyboard.
- Macro `action:prompt` windows.

## Install

On Debian 12 or 13, Raspberry Pi OS, Ubuntu or Armbian, as the Klipper user:

```
curl -fsSL https://raw.githubusercontent.com/Luigi084/ZEBU-Screen/main/get.sh | bash
```

The display switches right away. Until you keep it, a reboot brings KlipperScreen back.

| Command | Effect |
|---|---|
| `zebu-screen keep` | start it with the machine |
| `zebu-screen revert` | go back to KlipperScreen |
| `zebu-screen log` | show messages |
| `~/ZEBU-Screen/install.sh --uninstall` | remove it |

## Macros it recognises

Nothing to set in ZEBU Screen: if Klipper has the macro, even in a separate file, the key appears. Upper or lower case, either works.

| Macro | What appears |
|---|---|
| `TOGGLE_LED` | Light key, in the header and on the full-size camera |
| `CHANGE_PEI` (or `CHANGEMENT_PEI`, `PEI_CHANGE`) | Key on the Move page, to recalibrate after changing the plate |
| `PREHEAT_PLA`, `PREHEAT_PETG`… | Preheat keys, one per macro |
| `LOAD_FILAMENT`, `UNLOAD_FILAMENT` | Used by the Filament page |

Your macros have other names? Give them in the [settings](docs/CONFIGURATION.md). All other macros stay on the Macros page.

### Light: `TOGGLE_LED`

Each touch runs the macro. The bulb lights up with the light, and the line below shows the level, even when it is changed from Fluidd or another macro. For that, the macro itself must contain `SET_PIN PIN=…` or `SET_LED LED=…`.

<details>
<summary>Example to copy: 30, 60, 100 %, then off</summary>

```
[output_pin caselight]
pin: PA0                # the output on your board
pwm: true
value: 0.3              # level at startup
shutdown_value: 0
cycle_time: 0.0025

[gcode_macro TOGGLE_LED]
description: Light: 30, 60, 100 %, then off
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

### Plate change: `CHANGE_PEI`

ZEBU Screen only runs your macro: the calibration that suits your probe goes in there. If it asks a question with `action:prompt`, the window shows on screen. Otherwise ZEBU Screen asks for confirmation before running it.

<details>
<summary>Example to adapt: question on screen, then a new mesh</summary>

```
[respond]

[gcode_macro CHANGE_PEI]
description: Recalibrate after changing the plate
gcode:
    RESPOND TYPE=command MSG="action:prompt_begin Plate change"
    RESPOND TYPE=command MSG="action:prompt_text Plate clean and lying flat?"
    RESPOND TYPE=command MSG="action:prompt_footer_button Cancel|RESPOND TYPE=command MSG=action:prompt_end|secondary"
    RESPOND TYPE=command MSG="action:prompt_footer_button Start|_PEI_START|primary"
    RESPOND TYPE=command MSG="action:prompt_show"

[gcode_macro _PEI_START]
gcode:
    RESPOND TYPE=command MSG="action:prompt_end"
    G28
    M190 S60                # your usual bed temperature
    BED_MESH_CALIBRATE      # add your probe calibration before it, if needed
    SAVE_CONFIG             # saves and restarts Klipper
```

`[respond]` must appear only once in your configuration.

</details>

## Updates

Automatic, never during a print. If a version fails to start, the previous one comes back by itself. Settings lets you switch to on demand.

## Not there yet

Z calibration, macros with parameters.

## Try it on a PC

```
pip install PyQt6 websocket-client websockets pillow
python3 tools/sim_moonraker.py --state printing
python3 zebu_screen.py --host 127.0.0.1 --size 800x480
```

## License

By [Luigi Laplace](AUTHORS.md). GPL-3.0. Barlow fonts (OFL 1.1) and Material Design icons, see `assets/`.
