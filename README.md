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
- Choose your pages, buttons and preheats: [settings](docs/CONFIGURATION.md).
- Uses your `PREHEAT_…` macros, or your Fluidd or Mainsail temperature presets.
- Filament loading and unloading, nozzle heated first.
- Bed mesh in 3D and input shaper, measured and saved from the screen.
- Camera from Fluidd or Mainsail, next to the part while printing and full size at a touch.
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

By Luigi Laplace. GPL-3.0. Barlow fonts (OFL 1.1) and Material Design icons, see `assets/`.
