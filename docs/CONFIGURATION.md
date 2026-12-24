# Settings: `~/.config/zebu-screen/config.json`

Only write what you want to change, then run `zebu-screen restart`.

```json
{
  "printers": [{"name": "Small CoreXY", "host": "127.0.0.1", "port": 7125}],
  "language": "en",
  "theme": "vert-clair",
  "presets": [{"name": "PETG", "extruder": 230, "heater_bed": 70}],
  "quick": [{"label": "Home all", "icon": "home", "gcode": "G28"}],
  "pages": ["home", "heat", "move", "files", "macros", "settings"]
}
```

| Key | Role |
|---|---|
| `printers` | one or more machines, switched in Settings; add `api_key` if Moonraker needs one |
| `language` | `en`, `fr`, `de`, `es`, `it`, `pt`; asked on first start |
| `auto_update` | `true`: updates itself when the machine is free and the screen untouched for 5 min |
| `rotation` | 0, 90, 180, 270: picture **and** touch turn together |
| `logo` | picture shown on the home page |
| `presets` | preheats; not needed if you have Klipper macros `PREHEAT_PLA` (one per material), or Fluidd or Mainsail presets: they are picked up by themselves, in that order. Those written here win; every key except `name` is a Klipper heater name |
| `quick` | up to 6 home buttons; `"confirm": true` asks first; icon names are in `zscreen/icons.py` |
| `pages` | page order; `{"file": "mine.qml", "label": "Mine", "icon": "grid"}` adds your own from `~/.config/zebu-screen/pages/` |
| `filament` | Filament page. `load_macro`, `unload_macro`: your macros (`LOAD_FILAMENT`, `UNLOAD_FILAMENT` and common names are found automatically). Without macros: `load_mm`, `purge_mm`, `unload_mm`, `speed`, `purge_speed`. `temps`: loading temperature per material, when the preheat is too cold to extrude |
| `camera` | `{"name": "", "print": false, "fps": 10}`: camera shown, visible or not while printing, images per second. Can be set on screen. Cameras come from Moonraker (the ones in Fluidd and Mainsail), rotation included. For any other, add `"camera": "http://…"` to the machine in `printers`: MJPEG stream or JPEG image |
| `mesh_gcode` | bed measuring command, such as one of your macros. Empty: `BED_MESH_CALIBRATE`, with `METHOD=scan` for an Eddy probe |
| `wave_level`, `wave_z` | print level by height (`"height"`) or percentage (`"progress"`), and height shown under the layer number (`true`/`false`). Also set on screen |
| `themes_url` | address of the “More themes” catalogue, to use another repository than [ZEBU-Screen-themes](https://github.com/Luigi084/ZEBU-Screen-themes) |
| `light_macros` | macro run by the light key: the first one the machine has. Default: `TOGGLE_LED` and variants. The bulb follows the pin (`SET_PIN`) or LED (`SET_LED`) that the macro drives |
| `move_macros` | macros added to the Move page when the machine has them (2 at most). Default: `CHANGE_PEI` and variants |
| `hidden_macros` | macros to hide, besides those starting with `_` |
| `move_speed`, `move_speed_z`, `extrude_speed` | manual speeds, mm/s |
| `standby_min` | minutes before the clock screen, 0 for never. `standby_printing`: `false` keeps the screen on during a print. `standby_stars`: `false` for the clock only, without the stars. Also set on screen |
| `night` | `{"enabled": true, "start": "23:00", "end": "08:00", "level": 0.4}` |

## Translating

Copy `lang/fr.json` to `~/.config/zebu-screen/lang/xx.json`, set `_name`, translate the values and keep
`%1`, `%2`. Pull requests are welcome; `python3 tests/test_lang.py` checks for missing texts.
