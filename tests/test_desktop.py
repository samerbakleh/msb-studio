"""The extension in a real GNOME Shell without a screen. Skipped where GNOME 50 is not installed."""
import json
import os
import shutil
import subprocess
import sys
import unittest

import install
from studio import paths
from studio.desktop import write

WINDOW = '''import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
app = Gtk.Application()
app.connect("activate", lambda app: Gtk.ApplicationWindow(application=app, default_width=900, default_height=600).present())
app.run()'''


def has_shell():
    return bool(shutil.which('gnome-shell')) and ' 50' in subprocess.run(['gnome-shell', '--version'], capture_output=True, text=True).stdout


@unittest.skipUnless(has_shell(), 'needs GNOME Shell 50')
class Desktop(unittest.TestCase):
    def test_restarting_effects_does_not_crash_the_shell(self):
        driver = paths.DATA / 'gnome-shell/extensions/driver@test'
        driver.mkdir(parents=True)
        shutil.copyfile(paths.APP / 'tests/desktop_driver.js', driver / 'extension.js')
        (driver / 'metadata.json').write_text(json.dumps({'uuid': 'driver@test', 'name': 'driver', 'description': 'test', 'shell-version': ['50']}))
        write({install.ENABLED: "['driver@test']"})
        subprocess.run([sys.executable, 'install.py', '--terminal'], cwd=paths.APP, check=True, capture_output=True)
        window = paths.HOME / 'window.py'
        window.write_text(WINDOW)
        effects, flights = (sorted(path.stem for path in (paths.APP / 'builtin' / kind).glob('*.glsl')) for kind in ('animations', 'minimize'))

        result = subprocess.run(['gnome-shell', '--headless', '--wayland-display=studio-test', '--virtual-monitor', '1280x800'],
                                env={**os.environ, 'EFFECTS': ' '.join(effects), 'FLIGHTS': ' '.join(flights), 'WINDOW': f'{sys.executable} {window}'},
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stdout[-1500:])
        self.assertIn(f'RESULT effects={len(effects)} left=0 fine=true', result.stdout)
