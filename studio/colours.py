"""Colour maths, terminal palettes, and picking a theme out of a picture."""
import colorsys
import json
import plistlib
import re

from PIL import Image

# The accent names GNOME knows, and the installed Yaru themes, by hue.
SYSTEM_HUES = {'red': 355, 'orange': 22, 'yellow': 42, 'green': 135, 'teal': 187, 'blue': 215, 'purple': 280, 'pink': 325}
YARU_HUES = {'red': 350, 'wartybrown': 20, 'yellow': 40, 'olive': 95, 'prussiangreen': 180, 'blue': 212, 'purple': 270, 'magenta': 310}
PALETTE_NAMES = ['black', 'red', 'green', 'yellow', 'blue', 'purple', 'cyan', 'white']


def to_rgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def to_hex(rgb):
    return '#' + ''.join(f'{max(0, min(255, round(v))):02x}' for v in rgb)


def is_colour(text):
    return isinstance(text, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', text) is not None


def mix(first, second, amount):
    return to_hex(a + (b - a) * amount for a, b in zip(to_rgb(first), to_rgb(second)))


def _hls(colour):
    return colorsys.rgb_to_hls(*(v / 255 for v in to_rgb(colour)))


def _from_hls(hue, light, saturation):
    return to_hex(v * 255 for v in colorsys.hls_to_rgb(hue % 1, light, saturation))


def _luminance(colour):
    parts = [v / 255 / 12.92 if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in to_rgb(colour)]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def contrast(first, second):
    a, b = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def readable(colour, surface, ratio=4.5):
    """Makes the colour lighter until it can be read on the surface."""
    hue, light, saturation = _hls(colour)
    while contrast(colour, surface) < ratio and light < 1:
        light = min(light + 0.03, 1)    # white would wash the colour out
        colour = _from_hls(hue, light, saturation)
    return colour


def closest(colour, hues):
    hue = _hls(colour)[0] * 360
    return min(hues, key=lambda name: min(abs(hue - hues[name]), 360 - abs(hue - hues[name])))


def theme_from_accent(accent, title):
    hue, light, saturation = _hls(accent)
    surface = _from_hls(hue, 0.075, min(saturation, 0.35))
    return {
        'title': title, 'accent': readable(accent, surface), 'second': readable(_from_hls(hue + 0.12, 0.68, min(saturation, 0.7)), surface),
        'surface': surface, 'text': _from_hls(hue, 0.92, min(saturation, 0.3)),
    }


def theme_from_picture(path, title):
    """The most colourful large area of the picture becomes the main colour."""
    with Image.open(path) as image:
        small = image.convert('RGB').resize((120, 120))
    reduced = small.quantize(24)
    palette = reduced.getpalette()
    best, best_score = (120, 140, 155), 0
    for count, index in reduced.getcolors():
        rgb = palette[index * 3:index * 3 + 3]
        _, saturation, value = colorsys.rgb_to_hsv(*(v / 255 for v in rgb))
        score = (count / 14400) ** 0.4 * saturation ** 1.5 * value
        if score > best_score:
            best, best_score = rgb, score
    hue, light, saturation = _hls(to_hex(best))
    if saturation > 0.12:       # a grey picture may stay grey
        saturation = max(saturation, 0.55)
    return theme_from_accent(_from_hls(hue, light, saturation), title)


# ---- terminal palettes: {'Background', 'Foreground', 'Cursor', 'Color0'..'Color15'} ----

def palette_from_theme(theme):
    """Famous themes bring their own 16 colours. The others get matching ones."""
    surface, text = theme['surface'], theme['text']
    own = theme.get('palette')
    if isinstance(own, list) and len(own) == 16 and all(map(is_colour, own)):
        return {'Background': surface, 'Foreground': text, 'Cursor': theme['accent'], **{f'Color{i}': colour for i, colour in enumerate(own)}}
    normal = [mix(surface, text, 0.12), '#F2777A', '#6FCF97', '#F2C879', '#5FA8E8', '#C39BE0', theme['accent'], mix(surface, text, 0.85)]
    bright = [mix(surface, text, 0.45)] + [mix(colour, '#FFFFFF', 0.3) for colour in normal[1:7]] + [text]
    return {'Background': surface, 'Foreground': text, 'Cursor': theme['accent'],
            **{f'Color{i}': colour for i, colour in enumerate(normal + bright)}}


def palette_text(title, colours):
    return '\n'.join(['[Palette]', f'Name={title}'] + [f'{key}={value}' for key, value in colours.items()]) + '\n'


def read_palette(path):
    """Understands Ptyxis, Windows Terminal and iTerm files. Returns (title, colours) or None."""
    raw = path.read_bytes()
    try:
        if path.suffix == '.itermcolors':
            title, colours = path.stem, _from_iterm(plistlib.loads(raw))
        elif path.suffix == '.json':
            data = json.loads(raw)
            title, colours = data.get('name', path.stem), _from_windows_terminal(data)
        else:
            pairs = dict(re.findall(r'^(\w+)=(.+)$', raw.decode('utf-8', 'replace'), re.M))
            title, colours = pairs.pop('Name', path.stem), pairs
    except (ValueError, KeyError, TypeError, AttributeError, plistlib.InvalidFileException):
        return None
    needed = ['Background', 'Foreground', *(f'Color{i}' for i in range(16))]
    if not all(is_colour(colours.get(key)) for key in needed):
        return None
    colours = {key: colours[key] for key in [*needed, 'Cursor'] if is_colour(colours.get(key))}
    return re.sub(r'[\r\n=]', ' ', str(title))[:50], {'Cursor': colours['Foreground'], **colours}


def _from_windows_terminal(data):
    names = PALETTE_NAMES + ['bright' + name.capitalize() for name in PALETTE_NAMES]
    colours = {f'Color{i}': data[name][:7] for i, name in enumerate(names)}
    return {'Background': data['background'][:7], 'Foreground': data['foreground'][:7], 'Cursor': data.get('cursorColor', '')[:7], **colours}


def _from_iterm(data):
    def colour(key):
        return to_hex(data[key][f'{part} Component'] * 255 for part in ('Red', 'Green', 'Blue'))
    names = {'Background Color': 'Background', 'Foreground Color': 'Foreground', 'Cursor Color': 'Cursor'}
    return {**{ours: colour(theirs) for theirs, ours in names.items() if theirs in data},
            **{f'Color{i}': colour(f'Ansi {i} Color') for i in range(16)}}
