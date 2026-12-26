"""The two scripts that need the password, run on a fake system folder."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from studio import paths

MENU = "menuentry 'Ubuntu' {\n\tlinux /vmlinuz\n}\n"


class FakeSystem(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(dir=paths.HOME))
        self.addCleanup(shutil.rmtree, self.root)
        self.tool('systemctl', 'exit 0')

    def file(self, name, text=''):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def tool(self, name, body):
        self.file(f'bin/{name}', f'#!/bin/bash\n{body}\n').chmod(0o755)

    def run_script(self, script, *arguments):
        environment = {**os.environ, 'ROOT': str(self.root), 'TEST_PATH': f'{self.root}/bin:/usr/bin:/bin'}
        return subprocess.run(['bash', str(paths.APP / script), *arguments], env=environment, capture_output=True, text=True).returncode


class Device(FakeSystem):
    def setUp(self):
        super().setUp()
        self.speed = self.file('sys/devices/system/cpu/intel_pstate/max_perf_pct', '100')
        self.battery = self.file('sys/class/power_supply/BAT0/charge_control_end_threshold', '100')
        self.unit = self.root / 'etc/systemd/system/msb-studio-device.service'
        self.unit.parent.mkdir(parents=True)

    def test_limits_are_set_kept_and_taken_back(self):
        self.assertEqual(self.run_script('device.sh', '80', '60', '-'), 0)
        self.assertEqual((self.speed.read_text().strip(), self.battery.read_text().strip()), ('80', '60'))
        self.assertIn("'echo 60 > /sys/class/power_supply/BAT0/charge_control_end_threshold'", self.unit.read_text())
        self.assertEqual(self.run_script('device.sh', '--undo'), 0)     # this one has no MSI fans, and that is fine
        self.assertEqual((self.speed.read_text().strip(), self.battery.read_text().strip()), ('100', '100'))
        self.assertFalse(self.unit.exists())

    def test_bad_values_change_nothing(self):
        for bad in (('5', '80', 'off'), ('80; id', '80', 'off'), ('80', '101', 'off'), ('80', '80', 'maybe'), ()):
            with self.subTest(bad):
                self.assertEqual(self.run_script('device.sh', *bad), 2)
        self.assertEqual(self.speed.read_text(), '100')


class Grub(FakeSystem):
    def setUp(self):
        super().setUp()
        self.defaults = self.file('etc/default/grub', 'GRUB_TIMEOUT=0\n')
        self.config = self.file('boot/grub/grub.cfg', MENU)
        (self.root / 'usr/share/grub/themes').mkdir(parents=True)
        self.theme = self.file('theme/theme.txt', 'title-text: ""\n').parent
        self.file('theme/install.sh', 'evil')
        (self.theme / 'link.png').symlink_to('/etc/passwd')
        self.tool('grub-mkconfig', f"printf '%s' \"{MENU}\" > \"$2\"")
        self.tool('grub-script-check', 'exit 0')

    def test_install_and_undo(self):
        self.assertEqual(self.run_script('grub-install.sh', str(self.theme), 'mine', '8'), 0)
        installed = self.root / 'usr/share/grub/themes/msb-studio-mine'
        self.assertEqual([f.name for f in installed.iterdir()], ['theme.txt'])     # no scripts, no links
        self.assertIn('msb-studio-mine/theme.txt', self.defaults.read_text())
        self.assertEqual(self.run_script('grub-install.sh', '--undo'), 0)
        self.assertEqual(self.defaults.read_text(), 'GRUB_TIMEOUT=0\n')
        self.assertFalse(installed.exists())

    def test_a_broken_menu_is_never_used(self):
        self.tool('grub-script-check', 'exit 1')
        self.assertNotEqual(self.run_script('grub-install.sh', str(self.theme), 'mine', '8'), 0)
        self.assertEqual((self.defaults.read_text(), self.config.read_text()), ('GRUB_TIMEOUT=0\n', MENU))

    def test_bad_names_are_refused(self):
        for name, seconds in (('../x', '8'), ('a b', '8'), ('mine', '8; id')):
            with self.subTest(name):
                self.assertNotEqual(self.run_script('grub-install.sh', str(self.theme), name, seconds), 0)
        self.assertEqual(self.defaults.read_text(), 'GRUB_TIMEOUT=0\n')
