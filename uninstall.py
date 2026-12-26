#!/usr/bin/env python3
"""Puts the desktop back as it was before MSB Studio. uninstall.sh runs this.  --dry-run only lists.

What the user added to the library, and the wallpapers, stay.
"""
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from install import BACKUP, BASHRC, BASHRC_LINE, ENABLED, UUID  # noqa: E402
from studio.paths import CACHE  # noqa: E402
from studio.desktop import read, write  # noqa: E402


def put_back(path, copy):
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    elif os.path.lexists(path):
        path.unlink()
    if copy and copy.is_dir() and not copy.is_symlink():
        shutil.copytree(copy, path, symlinks=True)
    elif copy:
        shutil.copy2(copy, path, follow_symlinks=False)


def disable_extension():
    from gi.repository import GLib
    text = read(ENABLED)
    if text:
        now = GLib.Variant.parse(GLib.VariantType('as'), text, None, None).unpack()
        write({ENABLED: GLib.Variant('as', [name for name in now if name != UUID]).print_(True)})


def main():
    if not (BACKUP / 'files.json').exists():
        sys.exit('MSB Studio is not installed for this user.')
    files = json.loads((BACKUP / 'files.json').read_text())
    settings = json.loads((BACKUP / 'settings.json').read_text())
    if '--dry-run' in sys.argv:
        for path, copy in files.items():
            print('put back:' if copy else 'remove:  ', path)
        print(len(settings), 'settings would be put back.')
        return
    disable_extension()
    for path, copy in files.items():
        put_back(Path(path), BACKUP / copy if copy else None)
    write(settings)
    if BASHRC.exists() and BASHRC_LINE in BASHRC.read_text():
        BASHRC.write_text(BASHRC.read_text().replace(BASHRC_LINE, ''))
    shutil.rmtree(CACHE, ignore_errors=True)
    shutil.rmtree(BACKUP)
    print('Removed. Log out and in again.')


if __name__ == '__main__':
    main()
