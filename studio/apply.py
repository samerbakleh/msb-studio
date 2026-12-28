"""Puts a library item on the desktop. Each function returns what is needed to take it back."""
import json
import shutil
import time
from pathlib import Path

from . import buttons, library, paths, prompts
from .colours import SYSTEM_HUES, YARU_HUES, closest, is_colour, palette_from_theme, palette_text, theme_from_accent, theme_from_picture
from .desktop import BACKGROUND, DECK, DOCK, INTERFACE, NOTIFICATIONS, PTYXIS, ptyxis_profile, quote, read, read_string, write


class Undo:
    """Old settings and old file contents."""

    def __init__(self, settings=None, files=None):
        self.settings, self.files = settings or {}, files or {}

    def add(self, other):
        self.settings = {**other.settings, **self.settings}  # the oldest value is the one to go back to
        self.files = {**other.files, **self.files}
        return self

    def run(self):
        for path, content in self.files.items():
            path.unlink(missing_ok=True) if content is None else path.write_text(content)
        write(self.settings)
        tell_shell('reload')


def _files_before(*files):
    return {path: path.read_text() if path.exists() else None for path in files}


def tell_shell(command):
    """The shell extension listens to this key."""
    write({DECK + 'command': quote(f'{command}|{time.time_ns()}')})


def wallpaper_values(path):
    uri = quote(path.resolve().as_uri())
    return {BACKGROUND + 'picture-uri': uri, BACKGROUND + 'picture-uri-dark': uri}


def _palette_values(name):
    profile = ptyxis_profile()
    return {profile + 'palette': quote(name)} if profile else {}


def theme_values(item, with_wallpaper=True):
    """All settings that belong to a theme."""
    theme = item.data
    values = {DECK + 'theme': quote(item.name)}
    if read(DECK + 'sync-apps') != 'false':
        system = theme.get('system') if theme.get('system') in SYSTEM_HUES else closest(theme['accent'], SYSTEM_HUES)
        yaru = f"Yaru-{closest(theme['accent'], YARU_HUES)}-dark"
        paths.PALETTES.mkdir(parents=True, exist_ok=True)
        (paths.PALETTES / f'deck-{item.name}.palette').write_text(palette_text(item.title, palette_from_theme(theme)))
        for key, folder in (('gtk-theme', '/usr/share/themes'), ('icon-theme', '/usr/share/icons')):
            if Path(folder, yaru).is_dir():     # Ubuntu has these, other systems keep their own
                values[INTERFACE + key] = quote(yaru)
        values |= {
            INTERFACE + 'accent-color': quote(system), INTERFACE + 'color-scheme': "'prefer-dark'",
            DOCK + 'custom-theme-running-dots-color': quote(theme['accent']),
            DOCK + 'custom-theme-running-dots-border-color': quote(theme['accent']),
            **_palette_values(f'deck-{item.name}'),
        }
    if with_wallpaper and read(DECK + 'sync-wallpaper') != 'false':
        picture = theme_wallpaper(item)
        if picture:
            values |= wallpaper_values(picture)
    return values


def theme_wallpaper(item):
    """The theme's picture. It is drawn the first time it is needed."""
    from . import art
    name = item.data.get('wallpaper')
    if not name or '/' in name:
        return None
    path, shipped = paths.WALLPAPERS / name, paths.BUILTIN / 'pictures' / name
    if not path.exists() and shipped.exists():
        paths.WALLPAPERS.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(shipped, path)
    if not path.exists() and item.data.get('drawing') in art.STYLES:
        paths.WALLPAPERS.mkdir(parents=True, exist_ok=True)
        art.wallpaper(item.data, item.data['drawing'], item.name).save(path)
    return path if path.exists() else None


def valid_theme(data):
    return all(is_colour(data.get(key)) for key in ('accent', 'second', 'surface', 'text'))


def theme(item, with_wallpaper=True):
    undo = Undo(write(theme_values(item, with_wallpaper)))
    tell_shell('reload')
    return undo


def own_colour(colour):
    """A theme made from a single colour. The wallpaper stays."""
    item = library.save_json('themes', 'my-colour', theme_from_accent(colour, 'لوني الخاص'))
    return theme(item, with_wallpaper=False)


def colours_from_wallpaper():
    """A theme made from the current wallpaper."""
    from urllib.parse import unquote, urlparse
    picture = unquote(urlparse(read_string(BACKGROUND + 'picture-uri-dark') or read_string(BACKGROUND + 'picture-uri')).path)
    item = library.save_json('themes', 'from-wallpaper', theme_from_picture(picture, 'من الخلفية'))
    return theme(item, with_wallpaper=False)


def _wallpaper_file(item):
    """Drawings are made, and pictures from the web are downloaded, when they are chosen for the first time."""
    if 'style' in item.data:
        from . import art
        path = paths.WALLPAPERS / item.name
        if not path.exists():
            paths.WALLPAPERS.mkdir(parents=True, exist_ok=True)
            art.wallpaper(item.data['theme'], item.data['style'], item.name).save(path)
        return path
    if 'web' in item.data:
        from . import importers
        path = paths.WALLPAPERS / item.name
        return path if path.exists() else importers.from_link(item.data['web'])[0].path
    return item.path


def wallpaper(item):
    undo = Undo(write(wallpaper_values(_wallpaper_file(item))))
    if read(DECK + 'auto-colour') == 'true':
        undo.add(colours_from_wallpaper())
    return undo


def animation(item, moment='open'):
    return Undo(write({f'{DECK}{moment}-effect': quote(item if isinstance(item, str) else item.name)}))


# What a motion pack may change, with the type of each value.
MOTION_SETTINGS = {
    DECK + 'open-effect': 's', DECK + 'close-effect': 's', DECK + 'minimize-effect': 's', DECK + 'effect-duration': 'i',
    DECK + 'minimize-duration': 'i', DECK + 'motion': 's', DECK + 'wobbly': 'b', DECK + 'dock-bounce': 'b',
}


def _motion_values(item):
    """The settings of a pack as dconf text."""
    values = {}
    for key, value in item.data.get('settings', {}).items():
        kind = {str: 's', bool: 'b', int: 'i'}.get(type(value))
        if kind and MOTION_SETTINGS.get(DECK + key) == kind:
            values[DECK + key] = quote(value) if kind == 's' else str(value).lower()
    return values


def motion(item, _moment=None):
    """All movements at once: open, close, minimize, and how the desktop feels."""
    return Undo(write(_motion_values(item)))


def screen(item):
    return Undo(write({DECK + 'screen-effect': quote(item.name)}))


def palette(item):
    values = _palette_values(item.name)
    if not values:
        raise RuntimeError('افتح التيرمنال (Ptyxis) مرة وحدة، وبعدها جرّب من جديد.')
    file = paths.PALETTES / f'{item.name}.palette'
    if not file.exists():
        paths.PALETTES.mkdir(parents=True, exist_ok=True)
        file.write_text(palette_text(item.title, item.data))
    return Undo(write(values))


def prompt(item):
    undo = Undo(files=_files_before(paths.PROMPT_FILE))
    prompts.install(item.data['template'])
    return undo.add(Undo(write({DECK + 'prompt-style': quote(item.name)})))


def button_style(item):
    files = [paths.CONFIG / f'gtk-{gtk}.0' / name for gtk in (3, 4) for name in ('gtk.css', 'deck-buttons.css')]
    undo = Undo(files=_files_before(*files))
    buttons.install(item.data)
    return undo.add(Undo(write({DECK + 'button-style': quote(item.name)})))


def icons(item):
    return Undo(write({INTERFACE + 'icon-theme': quote(item.name)}))


def cursor(item):
    return Undo(write({INTERFACE + 'cursor-theme': quote(item.name)}))


def font(item, target='terminal'):
    """Changes the family and keeps the size."""
    def sized(path, size):
        last = read_string(path).rsplit(' ', 1)[-1]
        return quote(f'{item.name} {last if last.isdigit() else size}')
    if target == 'terminal':
        return Undo(write({INTERFACE + 'monospace-font-name': sized(INTERFACE + 'monospace-font-name', 11),
                           PTYXIS + 'font-name': sized(PTYXIS + 'font-name', 11), PTYXIS + 'use-system-font': 'false'}))
    return Undo(write({INTERFACE + 'font-name': sized(INTERFACE + 'font-name', 11)}))


def look(item):
    """A look is a bundle: theme, picture, effects, prompt, buttons and a few settings."""
    data, undo, values = item.data, Undo(), {}
    chosen = library.get('themes', data.get('theme', ''))
    if chosen:
        values |= theme_values(chosen, with_wallpaper=not data.get('wallpaper'))
    picture = library.get('wallpapers', data.get('wallpaper', ''))
    if picture:
        values |= wallpaper_values(picture.path)
    values |= clean_look_settings(data.get('settings', {}))
    for kind, function in (('prompts', prompt), ('buttons', button_style)):
        part = library.get(kind, data.get(kind, ''))
        if part:
            undo.add(function(part))
    values[DECK + 'look'] = quote(item.name)
    undo.add(Undo(write(values)))
    tell_shell('reload')
    return undo


# What a look may change, with the type of each value. Anything else in an imported look is ignored.
LOOK_SETTINGS = {
    **MOTION_SETTINGS, DECK + 'screen-effect': 's',
    DECK + 'surface-opacity': 'i', DECK + 'corner-radius': 'i', DECK + 'bar-side': 's',
    INTERFACE + 'icon-theme': 's', INTERFACE + 'cursor-theme': 's', INTERFACE + 'font-name': 's', INTERFACE + 'monospace-font-name': 's',
    PTYXIS + 'font-name': 's', DOCK + 'dash-max-icon-size': 'i', DOCK + 'dock-position': 's', DOCK + 'dock-fixed': 'b',
    NOTIFICATIONS + 'show-banners': 'b',
}


def clean_look_settings(settings):
    from gi.repository import GLib
    good = {}
    for path, text in settings.items():
        if path in LOOK_SETTINGS and isinstance(text, str) and text:
            try:
                good[path] = GLib.Variant.parse(GLib.VariantType(LOOK_SETTINGS[path]), text, None, None).print_(False)
            except GLib.Error:
                continue
    return good


def current_look(title, message=''):
    """Saves the desktop as it is now."""
    from urllib.parse import unquote, urlparse
    picture = Path(unquote(urlparse(read_string(BACKGROUND + 'picture-uri-dark')).path))
    data = {
        'title': title, 'message': message, 'theme': read_string(DECK + 'theme', 'msb'),
        'wallpaper': picture.name if picture.parent == paths.WALLPAPERS else '',
        'prompts': read_string(DECK + 'prompt-style'), 'buttons': read_string(DECK + 'button-style'),
        'settings': {path: read(path) for path in LOOK_SETTINGS if read(path)},
    }
    return library.save_json('looks', library.free_name('looks', title), json.loads(json.dumps(data)))


APPLY = {'looks': look, 'themes': theme, 'wallpapers': wallpaper, 'animations': animation, 'minimize': animation, 'motions': motion, 'screens': screen, 'palettes': palette,
         'prompts': prompt, 'buttons': button_style, 'icons': icons, 'cursors': cursor, 'fonts': font}


def in_use(kind, target=None):
    """The name of the item that is on the desktop now."""
    if kind == 'wallpapers':
        from urllib.parse import unquote
        return unquote(read_string(BACKGROUND + 'picture-uri-dark')).rsplit('/', 1)[-1]
    if kind == 'fonts':
        return read_string((INTERFACE + 'font-name') if target == 'system' else (PTYXIS + 'font-name')).rsplit(' ', 1)[0]
    if kind == 'palettes':
        return read_string(ptyxis_profile() + 'palette') if ptyxis_profile() else ''
    if kind == 'motions':
        return next((item.name for item in library.items('motions')
                     if all(read(path) == value for path, value in _motion_values(item).items())), '')
    path, default = {
        'looks': (DECK + 'look', ''), 'themes': (DECK + 'theme', 'msb'), 'screens': (DECK + 'screen-effect', 'rain'),
        'animations': (f'{DECK}{target or "open"}-effect', 'glitch' if target == 'close' else 'hexagons'),
        'minimize': (f'{DECK}{target or "minimize"}-effect', 'none'),
        'prompts': (DECK + 'prompt-style', 'msb'), 'buttons': (DECK + 'button-style', 'circles'),
        'icons': (INTERFACE + 'icon-theme', 'Yaru'), 'cursors': (INTERFACE + 'cursor-theme', 'Yaru'), 'grub': (DECK + 'grub', ''),
    }[kind]
    return read_string(path, default)
