"""Installing, updating and removing, in a throwaway home folder."""
import hashlib
import os
import subprocess
import sys
import unittest

import install
from studio import paths
from studio.desktop import DECK, INTERFACE, read, write


def snapshot():
    """Every file under the places that the installer touches."""
    folders = [paths.CONFIG, paths.DATA, paths.HOME / '.local/bin', paths.HOME / '.bashrc']
    files = [f for folder in folders for f in ([folder] if folder.is_file() else folder.rglob('*')) if f.is_symlink() or f.is_file()]
    files = [f for f in files if 'org.gnome.Ptyxis' not in f.parts]     # colour files stay, they are only offered in the terminal's settings
    return {str(f): str(f.readlink()) if f.is_symlink() else hashlib.sha256(f.read_bytes()).hexdigest() for f in files if 'dconf' not in f.parts}


def run(script, *options):
    result = subprocess.run([sys.executable, script, *options], cwd=paths.APP, capture_output=True, text=True)
    if result.returncode:
        raise AssertionError(result.stderr)
    return result.stdout


class Install(unittest.TestCase):
    def test_install_update_use_and_remove(self):
        (paths.HOME / '.bashrc').write_text('alias mine=ls')
        css = paths.CONFIG / 'gtk-4.0/gtk.css'
        css.parent.mkdir(parents=True, exist_ok=True)
        css.write_text('/* mine */\n')
        write({INTERFACE + 'accent-color': "'pink'", install.ENABLED: "['other@test']"})
        before = snapshot()

        self.assertIn('Installed', run('install.py', '--terminal'))
        # A running shell reads this file straight from the disk, and dies if it is written over instead of replaced.
        settings = install.EXTENSION / 'schemas/gschemas.compiled'
        with settings.open('rb') as in_use:
            self.assertIn('Updated', run('install.py', '--terminal'))
            self.assertFalse(os.path.samestat(os.fstat(in_use.fileno()), settings.stat()))
        self.assertEqual(read(install.ENABLED), f"['other@test', '{install.UUID}']")
        self.assertEqual((paths.HOME / '.bashrc').read_text(), 'alias mine=ls\n' + install.BASHRC_LINE)

        deck = str(install.COMMANDS / 'deck')
        for command in (['theme', 'matrix'], ['buttons', 'lights'], ['prompt', 'kali'], ['open', 'portal'], ['look', 'hack']):
            subprocess.run([deck, *command], check=True, capture_output=True)
        self.assertEqual(read(DECK + 'look'), "'hack'")
        self.assertIn('deck-buttons.css', css.read_text())

        run(str(install.TARGET / 'uninstall.py'))
        self.assertEqual(read(DECK + 'look'), '')
        self.assertEqual(read(INTERFACE + 'accent-color'), "'pink'")
        self.assertEqual(read(install.ENABLED), "['other@test']")
        after = snapshot()
        after[str(paths.HOME / '.bashrc')] = before[str(paths.HOME / '.bashrc')]     # it only gained a final newline
        self.assertEqual((paths.HOME / '.bashrc').read_text(), 'alias mine=ls\n')
        self.assertEqual(after, before)
