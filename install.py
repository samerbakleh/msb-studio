#!/usr/bin/env python3
"""Installs MSB Studio for this user, or updates it. install.sh checks the requirements first and then runs this.

    python3 install.py [--terminal]      --terminal also loads the prompt and the greeting from ~/.bashrc

The first installation keeps a copy of every file and setting it can change. uninstall.sh puts them back.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from studio import apply, paths  # noqa: E402
from studio.desktop import BACKGROUND, DECK, DOCK, INTERFACE, PTYXIS, ptyxis_profile, read, write  # noqa: E402

UUID = 'msb-studio@local'
TARGET = paths.DATA / 'msb-studio'
BACKUP = paths.DATA / 'msb-studio-backup'
EXTENSION = paths.DATA / 'gnome-shell/extensions' / UUID
COMMANDS = paths.HOME / '.local/bin'
LAUNCHER = paths.DATA / 'applications/org.msb.Studio.desktop'
ICON = paths.DATA / 'icons/hicolor/scalable/apps/org.msb.Studio.svg'
STYLE_FILES = [paths.CONFIG / f'gtk-{gtk}.0' / name for gtk in (3, 4) for name in ('gtk.css', 'deck-buttons.css')]
REPLACED = [TARGET, EXTENSION, COMMANDS / 'deck', COMMANDS / 'msb-studio', LAUNCHER, ICON, paths.PROMPT_FILE, *STYLE_FILES]

APP_PARTS = ('bin', 'builtin', 'studio', 'device.sh', 'grub-install.sh', 'install.py', 'uninstall.py', 'uninstall.sh', 'LICENSE')
ENABLED = '/org/gnome/shell/enabled-extensions'
BASHRC = paths.HOME / '.bashrc'
BASHRC_LINE = '[ -r ~/.local/share/msb-studio/builtin/terminal.sh ] && . ~/.local/share/msb-studio/builtin/terminal.sh  # MSB Studio\n'

DESKTOP_ENTRY = f"""[Desktop Entry]
Type=Application
Name=MSB Studio
Comment=Change how the whole desktop looks from one window
Comment[ar]=خصّص شكل اللابتوب كله من مكان واحد
Exec="{TARGET}/bin/msb-studio" %F
Icon=org.msb.Studio
Categories=Settings;GTK;
Keywords=theme;animation;grub;wallpaper;ثيم;الوان;حركات;خلفية;
"""


def settings_to_keep():
    """Every setting that the studio can change, except single shortcuts."""
    keys = {*apply.LOOK_SETTINGS, INTERFACE + 'accent-color', INTERFACE + 'color-scheme', INTERFACE + 'gtk-theme', INTERFACE + 'icon-theme', PTYXIS + 'use-system-font',
            BACKGROUND + 'picture-uri', BACKGROUND + 'picture-uri-dark',
            DOCK + 'custom-theme-running-dots-color', DOCK + 'custom-theme-running-dots-border-color'}
    keys |= {DECK + key for key in ('theme', 'look', 'prompt-style', 'button-style', 'grub', 'auto-colour', 'sync-apps', 'sync-wallpaper')}
    if ptyxis_profile():
        keys.add(ptyxis_profile() + 'palette')
    return {key: read(key) for key in sorted(keys)}


def back_up():
    """files.json is written last, so an interrupted backup is never mistaken for a complete one."""
    if BACKUP.exists():
        shutil.rmtree(BACKUP)
    (BACKUP / 'files').mkdir(parents=True)
    kept = {}
    for number, path in enumerate(REPLACED):
        copy = BACKUP / 'files' / f'{number}-{path.name}'
        if path.is_symlink() or path.is_file():
            shutil.copy2(path, copy, follow_symlinks=False)
        elif path.is_dir():
            shutil.copytree(path, copy, symlinks=True)
        kept[str(path)] = f'files/{copy.name}' if os.path.lexists(copy) else None
    (BACKUP / 'settings.json').write_text(json.dumps(settings_to_keep(), indent=1))
    (BACKUP / 'files.json').write_text(json.dumps(kept, indent=1))


def put(source, target):
    """Replaces target, whatever it is now."""
    if target.is_dir() and not target.is_symlink():
        shutil.rmtree(target)
    else:
        target.unlink(missing_ok=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(source, target, ignore=shutil.ignore_patterns('__pycache__'))
    else:
        shutil.copyfile(source, target)
        shutil.copymode(source, target)


def enable_extension():
    """The running shell does not know a new extension yet, so the setting is changed directly."""
    from gi.repository import GLib
    text = read(ENABLED)
    now = GLib.Variant.parse(GLib.VariantType('as'), text, None, None).unpack() if text else default_extensions()
    if UUID not in now:
        write({ENABLED: GLib.Variant('as', [*now, UUID]).print_(True)})


def default_extensions():
    from gi.repository import Gio
    return list(Gio.Settings.new('org.gnome.shell').get_strv('enabled-extensions'))


def load_in_terminal():
    text = BASHRC.read_text() if BASHRC.exists() else ''
    if BASHRC_LINE not in text:
        BASHRC.write_text(text + ('' if not text or text.endswith('\n') else '\n') + BASHRC_LINE)


def main():
    first = not (BACKUP / 'files.json').exists()
    if first:
        back_up()
    TARGET.mkdir(parents=True, exist_ok=True)
    for part in APP_PARTS:
        put(HERE / part, TARGET / part)
    put(HERE / 'extension', EXTENSION)
    subprocess.run(['glib-compile-schemas', '--strict', str(EXTENSION / 'schemas')], check=True)
    put(HERE / 'builtin/icon.svg', ICON)
    COMMANDS.mkdir(parents=True, exist_ok=True)
    for name in ('deck', 'msb-studio'):
        (COMMANDS / name).unlink(missing_ok=True)
        (COMMANDS / name).symlink_to(TARGET / 'bin' / name)
    LAUNCHER.parent.mkdir(parents=True, exist_ok=True)
    LAUNCHER.write_text(DESKTOP_ENTRY)
    enable_extension()
    if '--terminal' in sys.argv:
        load_in_terminal()
    print('Installed.' if first else 'Updated.')


if __name__ == '__main__':
    main()
