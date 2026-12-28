"""Finds everything that can be chosen. Built-in things and the user's own look the same from outside."""
import configparser
import json
import re
import shutil
import subprocess
import zlib
from dataclasses import dataclass, field
from pathlib import Path

from . import paths
from .art import STYLE_TITLES
from .colours import palette_from_theme, read_palette
from .shaders import title_of

IMAGES = {'.png', '.jpg', '.jpeg', '.webp'}
JSON_KINDS = ('looks', 'themes', 'prompts', 'buttons', 'motions')
SHADER_KINDS = ('animations', 'screens', 'minimize')


@dataclass
class Item:
    kind: str
    name: str
    title: str
    path: Path
    builtin: bool = True
    data: dict = field(default_factory=dict)


def slug(text):
    """A safe file name. Titles without Latin letters get a short code."""
    name = re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')[:40]
    return name if len(name) > 1 else f'item-{zlib.crc32(text.encode()):08x}'


def user_folder(kind):
    folder = paths.LIBRARY / kind
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def items(kind):
    found = {'wallpapers': _wallpapers, 'grub': _grub, 'palettes': _palettes, 'icons': _icons, 'cursors': _cursors, 'fonts': _fonts}
    if kind in found:
        return found[kind]()
    suffix = '.glsl' if kind in SHADER_KINDS else '.json'
    result = {}
    for folder, builtin in ((paths.BUILTIN / kind, True), (paths.LIBRARY / kind, False)):
        for path in sorted(folder.glob('*' + suffix)):
            item = _read(kind, path, builtin)
            if item:
                result[item.name] = item  # the user's version wins over a built-in with the same name
    return sorted(result.values(), key=lambda item: item.builtin)


def get(kind, name):
    return next((item for item in items(kind) if item.name == name), None)


def _read(kind, path, builtin):
    try:
        text = path.read_text()
        if kind in SHADER_KINDS:
            return Item(kind, path.stem, title_of(text, path.stem), path, builtin)
        data = json.loads(text)
        return Item(kind, path.stem, str(data.get('title', path.stem)), path, builtin, data)
    except (OSError, ValueError, AttributeError):
        return None


def save_json(kind, name, data):
    path = user_folder(kind) / f'{name}.json'
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    return _read(kind, path, False)


def free_name(kind, title):
    """A name that does not replace anything that already exists."""
    base = name = slug(title)
    taken = {item.name for item in items(kind)}
    number = 2
    while name in taken:
        name, number = f'{base}-{number}', number + 1
    return name


def can_delete(item):
    """Only things inside the user's own folders."""
    own = (paths.LIBRARY, paths.WALLPAPERS, paths.ICONS, paths.FONTS, paths.PALETTES)
    return not item.builtin and any(Path(item.path).is_relative_to(folder) for folder in own)


def delete(item):
    if not can_delete(item):
        raise PermissionError(item.name)
    # The trash keeps a way back.
    subprocess.run(['gio', 'trash', str(item.path)], check=True)


def _wallpapers():
    files = [p for p in paths.WALLPAPERS.glob('*') if p.suffix.lower() in IMAGES]
    return [Item('wallpapers', p.name, re.sub(r'^(deck|msb|my)-|-[0-9a-f]{6,12}$', '', p.stem).replace('-', ' ').title(), p, False)
            for p in sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)]


def drawings(theme):
    """Every kind of drawing in the colours of one theme. The full picture is only made when somebody chooses it."""
    colours = {key: theme.data[key] for key in ('accent', 'second', 'surface', 'text')}
    code = (colours['accent'] + colours['surface']).replace('#', '')
    return [Item('wallpapers', f'msb-{theme.name}-{style}-{code}.png', title, theme.path, True, {'style': style, 'theme': colours})
            for style, title in STYLE_TITLES.items()]


def _grub():
    result = []
    for path in sorted((paths.BUILTIN / 'grub').glob('*.json')) + sorted((paths.LIBRARY / 'grub').glob('*.json')):
        item = _read('grub', path, path.is_relative_to(paths.BUILTIN))
        if item:
            result.append(item)
    for path in sorted((paths.LIBRARY / 'grub').glob('*/theme.txt')):
        result.append(Item('grub', path.parent.name, path.parent.name.replace('-', ' ').title(), path.parent, False))
    return sorted(result, key=lambda item: item.builtin)


def _palettes():
    result = []
    for path in sorted(paths.PALETTES.glob('*.palette')):
        palette = read_palette(path)
        if palette:
            result.append(Item('palettes', path.stem, palette[0], path, not path.stem.startswith('my-'), palette[1]))
    ready = {item.name for item in result}
    result += [Item('palettes', f'deck-{theme.name}', theme.title, theme.path, True, palette_from_theme(theme.data))
               for theme in items('themes') if f'deck-{theme.name}' not in ready and 'accent' in theme.data]
    return sorted(result, key=lambda item: item.builtin)


def _icon_folders():
    for folder in (paths.ICONS, paths.HOME / '.icons', Path('/usr/share/icons')):
        if folder.is_dir():
            yield from sorted(p for p in folder.iterdir() if (p / 'index.theme').is_file() or (p / 'cursors').is_dir())


def _theme_title(folder):
    config = configparser.RawConfigParser(strict=False)
    try:
        config.read(folder / 'index.theme')
        return config.get('Icon Theme', 'Name', fallback=folder.name), config
    except (configparser.Error, UnicodeDecodeError):
        return folder.name, config


def _icons():
    result = {}
    for folder in _icon_folders():
        title, config = _theme_title(folder)
        usable = config.get('Icon Theme', 'Directories', fallback='') and config.get('Icon Theme', 'Hidden', fallback='false') != 'true'
        if usable and folder.name not in result and folder.name not in ('hicolor', 'locolor', 'default', 'gnome', 'HighContrast'):
            result[folder.name] = Item('icons', folder.name, title, folder, not folder.is_relative_to(paths.ICONS))
    return list(result.values())


def _cursors():
    result = {}
    for folder in _icon_folders():
        if (folder / 'cursors').is_dir() and folder.name not in result:
            result[folder.name] = Item('cursors', folder.name, folder.name.replace('-', ' '), folder, not folder.is_relative_to(paths.ICONS))
    return list(result.values())


def _fonts():
    """Monospace families first, they suit the terminal."""
    def families(pattern):
        lines = subprocess.run(['fc-list', pattern, 'family'], capture_output=True, text=True).stdout.splitlines()
        return {line.split(',')[0].replace('\\', '').strip() for line in lines}

    added = {path.stem for path in paths.FONTS.glob('*')}
    mono = families(':spacing=100') | {name for name in families(':') if re.search(r'\b(Mono|Code|Console)\b', name)}
    hidden = re.compile(r'Emoji|Symbols|Icons|D050000L|Standard Symbols|NL Nerd|Propo|^Noto Sans [A-Z]|^Noto Serif [A-Z]')
    result = [Item('fonts', name, name, paths.FONTS, True, {'mono': name in mono}) for name in families(':') if name and not hidden.search(name)]
    return sorted(result, key=lambda item: (not item.data['mono'], item.name.lower()))
