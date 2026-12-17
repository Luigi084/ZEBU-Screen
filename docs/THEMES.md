# Making a theme

A theme is **one JSON file**. Four lines are enough; everything else is derived.

```json
{
  "name": "My theme",
  "bg": "#101012",
  "text": "#f5f3f2",
  "accent": "#e0252d"
}
```

1. Save it as `~/.config/zebu-screen/themes/my-theme.json` (lowercase, no spaces).
2. Check it: `cd ~/ZEBU-Screen && python3 -m zscreen.theme ~/.config/zebu-screen/themes/my-theme.json`
3. Run `zebu-screen restart`, then pick it in Settings.

To see each change as you save the file, on a PC: `python3 zebu_screen.py --host 127.0.0.1 --size 800x480 --theme my-theme.json`.
To share it with everyone: [ZEBU-Screen-themes](https://github.com/Luigi084/ZEBU-Screen-themes).

| Key | Role | Default |
|---|---|---|
| `name`, `bg`, `text`, `accent` | name, background, text, machine colour | required |
| `surface`, `raised`, `line` | panels, button faces, lines | mixed from `bg` and `text` |
| `muted`, `onAccent` | secondary text, text on `accent` | derived |
| `hot`, `ok`, `warn`, `err` | heating, ready, warning, error | orange, green, yellow, red |
| `radius` | button corners, 0 to 26 | 10 |
| `relief` | button depth, 0 (flat) to 6 | 4 |
| `background` | `plain` or `carbon` | `plain` |
| `background_image` | picture, path relative to the file | none |
| `pattern` | pattern drawn by the screen: `gradient`, `honeycomb`, `treadplate` or `carbon3d`; it replaces the picture, which older versions show instead | none |
| `pattern_relief`, `pattern_scale` | depth of the pattern, 0 to 100; size, 50 to 200 | 50, 100 |
| `order` | place in the theme list | last |
| `font`, `font_display` | text and number fonts | Barlow, Barlow Condensed |

Colours are written `#rrggbb`. The checker wants a contrast of 7 for `text` on `bg`, 4.5 for text on
buttons and secondary text, 3 for status colours. The emergency button stays red in every theme.
