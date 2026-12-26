"""Everything that ships with the studio is complete and valid."""
import json
import subprocess
import sys
import unittest

from studio import apply, library, paths, prompts
from studio.desktop import DECK


def built_in(kind):
    return [item for item in library.items(kind) if item.builtin]


class BuiltIn(unittest.TestCase):
    def test_json_files_are_valid(self):
        files = list(paths.BUILTIN.glob('*/*.json'))
        self.assertGreater(len(files), 30)
        for file in files:
            with self.subTest(file.name):
                self.assertTrue(json.loads(file.read_text())['title'])

    def test_themes_have_real_colours(self):
        for item in built_in('themes'):
            with self.subTest(item.name):
                self.assertTrue(apply.valid_theme(item.data))

    def test_looks_point_at_things_that_exist(self):
        for item in built_in('looks'):
            with self.subTest(item.name):
                self.assertTrue(library.get('themes', item.data['theme']))
                for kind in ('prompts', 'buttons'):
                    if item.data.get(kind):
                        self.assertTrue(library.get(kind, item.data[kind]))
                settings = item.data.get('settings', {})
                self.assertEqual(set(apply.clean_look_settings(settings)), set(settings))
                for moment in ('open', 'close'):
                    effect = settings.get(f'{DECK}{moment}-effect', "'none'").strip("'")
                    self.assertTrue(effect in ('none', 'random') or library.get('animations', effect), effect)

    def test_grub_screens_use_real_themes(self):
        for item in built_in('grub'):
            with self.subTest(item.name):
                self.assertTrue(library.get('themes', item.data['theme']))

    def test_effects_compile_and_draw(self):
        for kind in ('animations', 'screens'):
            for item in built_in(kind):
                with self.subTest(item.name):
                    out = paths.HOME / f'{item.name}.webp'
                    result = subprocess.run([sys.executable, '-m', 'studio.render', kind, str(item.path), str(out), '#38B4C5'],
                                            cwd=paths.APP, capture_output=True, text=True)
                    self.assertTrue(result.stdout, result.stderr[-500:])
                    self.assertTrue(json.loads(result.stdout.splitlines()[-1])['ok'], result.stdout)

    def test_a_prompt_never_runs_code(self):
        prompts.install('$(touch hacked) `touch hacked` {dir}')
        subprocess.run(['bash', '-c', 'PS1=$(<"$1"); : "${PS1@P}"', '-', str(paths.PROMPT_FILE)], cwd=paths.HOME, check=True)
        self.assertFalse((paths.HOME / 'hacked').exists())
