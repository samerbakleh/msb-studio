"""Window button styles. One small description becomes CSS for GTK 4 and GTK 3."""
from . import paths
from .colours import is_colour

NAMES = ('minimize', 'maximize', 'close')
GLYPHS = '/usr/share/icons/Adwaita/symbolic/ui/window-{}-symbolic.svg'


def clean(style):
    """Fills in defaults, so a hand-written or imported style is always safe to use."""
    colours = [c for c in style.get('colours', []) if is_colour(c)]
    return {
        'colours': colours if len(colours) == 3 else ['#fd9d2b', '#5b95f7', '#f2545b'],
        'radius': max(0, min(99, int(style.get('radius', 99)))),
        'size': max(14, min(26, int(style.get('size', 18)))),
        'glyph': style.get('glyph') if style.get('glyph') in ('always', 'hover', 'never') else 'always',
        'outline': bool(style.get('outline', False)),
    }


def css(style, gtk):
    s = clean(style)
    padding = (s['size'] - 12) // 2
    show, hover = {'always': (0.75, 0.75), 'hover': (0, 0.75), 'never': (0, 0)}[s['glyph']]
    rules = []
    for name, colour in zip(NAMES, s['colours']):
        fill = 'transparent' if s['outline'] else colour
        ink = colour if s['outline'] else 'black'
        border = f'box-shadow: inset 0 0 0 2px {colour};' if s['outline'] else 'box-shadow: none;'
        alpha = lambda value: f'color: alpha({ink}, {1 if s["outline"] and value else value});'
        if gtk == 4:
            target = f'windowcontrols > button.{name}'
            rules.append(f'''{target} > image {{
  -gtk-icon-size: 12px; min-width: 12px; min-height: 12px; padding: {padding}px;
  border-radius: {s["radius"]}px; background: {fill}; {border} {alpha(show)}
}}
{target}:hover > image {{ {alpha(hover)} filter: brightness(1.15); }}
{target}:active > image {{ filter: brightness(0.8); }}
{target} > image:backdrop {{ background: rgba(255, 255, 255, 0.18); box-shadow: none; color: rgba(255, 255, 255, {show}); }}''')
        else:
            target = f'button.titlebutton.{name}'
            glyph = lambda icon: f'background-image: -gtk-recolor(url("file://{GLYPHS.format(icon)}"));'
            rules.append(f'''{target} {{
  min-width: {s["size"]}px; min-height: {s["size"]}px; padding: 0; margin: 0 4px; border: none;
  border-radius: {s["radius"]}px; background-color: {fill}; {border} {alpha(show)}
  background-repeat: no-repeat; background-position: center; background-size: 12px; {glyph(name)}
}}
{target} image {{ opacity: 0; }}
{target}:hover {{ {alpha(hover)} background-color: {fill if s["outline"] else f"lighter({colour})"}; }}
{target}:backdrop {{ background-color: rgba(255, 255, 255, 0.18); box-shadow: none; color: rgba(255, 255, 255, {show}); }}''')
            if name == 'maximize':
                rules.append(f'.maximized {target} {{ {glyph("restore")} }}')
    return '\n'.join(rules) + '\n'


def install(style):
    """Keeps to its own file. gtk.css only gets one import line."""
    for gtk in (3, 4):
        folder = paths.CONFIG / f'gtk-{gtk}.0'
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'deck-buttons.css').write_text(css(style, gtk))
        main, line = folder / 'gtk.css', '@import url("deck-buttons.css");\n'
        text = main.read_text() if main.exists() else ''
        if line not in text:
            main.write_text(line + text)
