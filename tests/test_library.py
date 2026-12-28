"""Everything that ships with the studio is complete and valid."""
import json
import subprocess
import unittest
import unittest.mock
from concurrent.futures import ThreadPoolExecutor

from studio import apply, art, library, packages, paths, previews, prompts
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
                    self.assertTrue(effect in ('none', 'random') or library.get('animations', effect) or library.get('minimize', effect), effect)

    def test_grub_screens_use_real_themes(self):
        for item in built_in('grub'):
            with self.subTest(item.name):
                self.assertTrue(library.get('themes', item.data['theme']))

    def test_effects_compile_and_draw(self):
        effects = [item for kind in ('animations', 'minimize', 'screens') for item in built_in(kind)]
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda item: previews.render_shader(item.kind, item.path, paths.HOME / f'{item.name}.webp'), effects))
        for item, result in zip(effects, results):
            with self.subTest(item.name):
                self.assertTrue(result['ok'], result)

    def test_a_prompt_never_runs_code(self):
        prompts.install('$(touch hacked) `touch hacked` {dir}')
        subprocess.run(['bash', '-c', 'PS1=$(<"$1"); : "${PS1@P}"', '-', str(paths.PROMPT_FILE)], cwd=paths.HOME, check=True)
        self.assertFalse((paths.HOME / 'hacked').exists())

    def test_famous_themes_keep_their_own_terminal_colours(self):
        item = library.get('palettes', 'deck-dracula')
        self.assertEqual(item.data['Color1'].lower(), '#ff5555')
        with unittest.mock.patch.object(apply, 'ptyxis_profile', return_value='/org/gnome/Ptyxis/Profiles/test/'):
            apply.palette(item)
        self.assertIn('Name=Dracula', (paths.PALETTES / 'deck-dracula.palette').read_text())

    def test_every_drawing_works_in_every_theme(self):
        for theme in built_in('themes'):
            for item in library.drawings(theme):
                with self.subTest(item.name):
                    self.assertEqual(art.wallpaper(item.data['theme'], item.data['style'], item.name, (96, 54)).size, (96, 54))

    def test_a_drawing_becomes_a_wallpaper(self):
        item = library.drawings(library.get('themes', 'nord'))[0]
        apply.wallpaper(item)
        self.assertEqual(apply.in_use('wallpapers'), item.name)
        self.assertTrue(library.get('wallpapers', item.name))

    def test_discover_list(self):
        for section in json.loads((paths.BUILTIN / 'discover.json').read_text()):
            for thing in section['things']:
                with self.subTest(thing['title']):
                    self.assertTrue(thing['page'].startswith('https://') and thing['note'])
                    if 'apt' in thing:
                        self.assertEqual(packages.install_command(thing['apt'])[-1], thing['apt'])
        self.assertRaises(ValueError, packages.install_command, '-o evil')

    def test_motion_packs(self):
        for item in built_in('motions'):
            with self.subTest(item.name):
                self.assertEqual(len(apply._motion_values(item)), len(item.data['settings']))
                for key in ('open-effect', 'close-effect', 'minimize-effect'):
                    name = item.data['settings'][key]
                    self.assertTrue(library.get('minimize', name) or key != 'minimize-effect' and library.get('animations', name), name)
                undo = apply.motion(item)
                self.assertEqual(apply.in_use('motions'), item.name)
                undo.run()

    def test_effect_names_are_not_used_twice(self):
        self.assertFalse({item.name for item in library.items('animations')} & {item.name for item in library.items('minimize')})
