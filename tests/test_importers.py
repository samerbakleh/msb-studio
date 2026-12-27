"""Things from the web: good ones are converted, dangerous or broken ones are refused with a clear message."""
import io
import json
import plistlib
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from PIL import Image

from studio import apply, importers, library, paths

TRANSITION = '''// Author: test
uniform float softness; // = 0.1
vec4 transition(vec2 p) { return mix(getFromColor(p), getToColor(p), step(p.x, progress + softness * 0.0)); }'''
SHADERTOY = 'void mainImage(out vec4 c, in vec2 f) { vec2 uv = f / iResolution.xy; c = vec4(0.5 + 0.5 * cos(iTime + uv.xyx), 1.0); }'
COLOURS = ('black red green yellow blue purple cyan white brightBlack brightRed brightGreen brightYellow '
           'brightBlue brightPurple brightCyan brightWhite').split()
GRUB_THEME = b'title-text: ""\n+ boot_menu {\n left = 10%\n top = 20%\n width = 50%\n height = 50%\n}\n'


class Importers(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(dir=paths.HOME))
        picture = io.BytesIO()
        Image.new('RGB', (640, 360), '#335577').save(picture, 'PNG')
        self.picture = picture.getvalue()

    def file(self, name, content):
        path = self.folder / name
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        return path

    def tar(self, name, files, links=()):
        with tarfile.open(self.folder / name, 'w:gz') as archive:
            for member, content in files.items():
                info = tarfile.TarInfo(member)
                info.size = len(content)
                archive.addfile(info, io.BytesIO(content))
            for member, target in links:
                info = tarfile.TarInfo(member)
                info.type, info.linkname = tarfile.SYMTYPE, target
                archive.addfile(info)
        return self.folder / name

    def zip(self, name, files):
        with zipfile.ZipFile(self.folder / name, 'w') as archive:
            for member, content in files.items():
                archive.writestr(member, content)
        return self.folder / name

    def assertImports(self, kind, items):
        self.assertEqual([item.kind for item in items], [kind])
        return items[0]

    def assertRefused(self, function, *arguments):
        with self.assertRaises(importers.KNOWN_PROBLEMS):
            function(*arguments)

    def test_effects(self):
        self.assertImports('animations', importers.from_path(self.file('slide.glsl', TRANSITION)))
        self.assertImports('screens', importers.from_code(SHADERTOY, 'rainbow'))
        self.assertRefused(importers.from_code, 'void mainImage(out vec4 c, in vec2 f) { c = nope; }', 'x')
        self.assertRefused(importers.from_code, 'hello world', 'x')

    def test_terminal_colours(self):
        scheme = {'name': 'Two\nPalette=lines', 'background': '#101010', 'foreground': '#eeeeee', 'cursorColor': '#ffffff',
                  **{name: f'#{i * 15:02x}4455' for i, name in enumerate(COLOURS)}}
        item = self.assertImports('palettes', importers.from_path(self.file('wt.json', json.dumps(scheme))))
        self.assertNotIn('\nPalette=', item.path.read_text())
        colour = {'Red Component': .3, 'Green Component': .4, 'Blue Component': .5}
        iterm = {f'{name} Color': colour for name in (*(f'Ansi {i}' for i in range(16)), 'Background', 'Foreground', 'Cursor')}
        self.assertImports('palettes', importers.from_path(self.file('my.itermcolors', plistlib.dumps(iterm))))

    def test_theme_keeps_only_known_values(self):
        theme = {'title': 'T', 'accent': '#ff8800', 'second': '#00ff88', 'surface': '#101820', 'text': '#ffffff',
                 'wallpaper': '../../x.png', 'extra': 'x'}
        item = self.assertImports('themes', importers.from_path(self.file('t.json', json.dumps(theme))))
        self.assertNotIn('extra', item.data)
        self.assertNotIn('/', item.data.get('wallpaper', ''))

    def test_broken_files_are_refused(self):
        for name, content in (('b.json', '{nope'), ('l.json', '[1, 2]'), ('a.exe', 'MZ'), ('p.png', 'not a picture'), ('f.ttf', 'not a font')):
            with self.subTest(name):
                self.assertRefused(importers.from_path, self.file(name, content))

    def test_archives_cannot_leave_their_folder(self):
        self.assertRefused(importers.from_path, self.tar('up.tar.gz', {'../../out.png': self.picture}))
        self.assertRefused(importers.from_path, self.tar('link.tar.gz', {'a.png': self.picture}, [('l', '/etc/passwd')]))
        self.assertRefused(importers.from_path, self.zip('up.zip', {'../../out.png': self.picture}))
        self.assertFalse(list(paths.HOME.rglob('out.png')))

    def test_grub_theme_brings_no_scripts(self):
        archive = self.tar('grub.tar.gz', {'x/theme.txt': GRUB_THEME, 'x/bg.png': self.picture, 'x/install.sh': b'evil'})
        item = self.assertImports('grub', importers.from_path(archive))
        self.assertEqual(sorted(file.name for file in item.path.rglob('*')), ['bg.png', 'theme.txt'])

    def test_look_survives_a_round_trip_and_changes_only_what_it_may(self):
        effect = importers.from_path(self.file('look-effect.glsl', TRANSITION))[0]
        settings = {apply.DECK + 'open-effect': f"'{effect.name}'", '/org/gnome/desktop/lockdown/x': 'true', apply.DECK + 'corner-radius': "'no'"}
        look = library.save_json('looks', 'mine', {'title': 'Mine', 'theme': 'msb', 'settings': settings})
        importers.export_look(look, self.folder / 'mine.deck')
        item = self.assertImports('looks', importers.from_path(self.folder / 'mine.deck'))
        self.assertEqual(set(item.data['settings']), {apply.DECK + 'open-effect'})

    def test_links(self):
        direct = importers._direct_link
        self.assertEqual(direct('https://github.com/a/b/blob/main/x.glsl'), 'https://raw.githubusercontent.com/a/b/main/x.glsl')
        self.assertEqual(direct('https://github.com/a/b'), 'https://codeload.github.com/a/b/tar.gz/HEAD')
        for link in ('http://x.y/z.zip', 'file:///etc/passwd', 'hello'):
            with self.subTest(link):
                self.assertRefused(importers.from_link, link)
