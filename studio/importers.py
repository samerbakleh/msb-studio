"""Brings outside things into the library: a file, a folder, an archive, a link or pasted code."""
import json
import re
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

from PIL import Image

from . import apply, archive, grub, library, paths, previews, shaders
from .buttons import clean as clean_buttons
from .colours import is_colour, palette_text, read_palette

MAX_DOWNLOAD = 400_000_000
FONTS = {'.ttf', '.otf'}
SHADERS = {'.glsl', '.frag', '.fs'}


class ImportProblem(Exception):
    """The message is shown to the user."""


KNOWN_PROBLEMS = (ImportProblem, archive.ArchiveError, shaders.ShaderError, grub.GrubError)


def from_link(link):
    """Downloads what the link points to and imports it."""
    link = _direct_link(link.strip())
    if urllib.parse.urlparse(link).scheme != 'https':
        raise ImportProblem('الرابط لازم يبدأ بـ https.')
    with tempfile.TemporaryDirectory(prefix='studio-') as temp:
        request = urllib.request.Request(link, headers={'User-Agent': 'Mozilla/5.0'})
        try:
            with urllib.request.urlopen(request, timeout=30) as answer:
                if 'text/html' in answer.headers.get('Content-Type', ''):
                    raise ImportProblem('هاد رابط صفحة مو رابط ملف. افتح الصفحة، نزّل الملف، واسحبه لهون.')
                named = re.search(r'filename="?([^";]+)', answer.headers.get('Content-Disposition', ''))
                name = Path(urllib.parse.unquote(named.group(1) if named else urllib.parse.urlparse(answer.url).path)).name or 'download'
                target = Path(temp) / name
                _save(answer, target)
        except (urllib.error.URLError, TimeoutError) as error:
            raise ImportProblem(f'ما قدرت نزّل الملف: {error}') from error
        return from_path(target)


def _save(answer, target):
    done = 0
    with open(target, 'wb') as out:
        while block := answer.read(1 << 18):
            done += len(block)
            if done > MAX_DOWNLOAD:
                raise ImportProblem('الملف أكبر من 400 ميغا، فوقفت التنزيل.')
            out.write(block)


def _direct_link(link):
    """People copy the address of the page. For these sites the file behind it is known."""
    rules = (
        (r'https://github\.com/([^/]+/[^/]+)/blob/(.+)', r'https://raw.githubusercontent.com/\1/\2'),
        (r'https://github\.com/([^/]+/[^/#?]+?)(?:\.git)?/?', r'https://codeload.github.com/\1/tar.gz/HEAD'),
        (r'https://gl-transitions\.com/editor/(\w+).*', r'https://raw.githubusercontent.com/gl-transitions/gl-transitions/master/transitions/\1.glsl'),
    )
    for pattern, target in rules:
        if re.fullmatch(pattern, link):
            return re.sub(pattern, target, link, count=1)
    return link


def from_code(code, title):
    """Shader code that the user pasted."""
    return [_shader(code, title.strip() or 'كود ملصوق')]


def from_path(path):
    """Returns the list of new library items."""
    path = Path(path)
    if path.is_dir():
        return _from_folder(path, path.name)
    if archive.is_archive(path):
        with tempfile.TemporaryDirectory(prefix='studio-') as temp:
            archive.unpack(path, temp)
            return _from_folder(Path(temp), re.sub(r'(\.tar)?\.\w+$', '', path.name))
    item = _from_file(path)
    if not item:
        raise ImportProblem(f'ما عرفت شو نوع "{path.name}".')
    return [item]


def _from_folder(folder, name):
    if (folder / 'look.json').is_file():
        return [_look(folder)]
    boot_themes = _find(folder, 'theme.txt')
    added = [_grub(p.parent, name if len(boot_themes) == 1 else p.parent.name) for p in boot_themes]
    if added:
        return added

    skipped = []
    for index in _find(folder, 'index.theme'):
        try:
            added += _icon_theme(index.parent, name)
        except ImportProblem as problem:    # one of several is already here
            skipped.append(problem)
    if added or skipped:
        if not added:
            raise skipped[0]
        return added

    fonts = [p for p in sorted(folder.rglob('*')) if p.suffix.lower() in FONTS and p.is_file() and not p.is_symlink()]
    if fonts:
        return _font_files(fonts)

    for path in sorted(folder.rglob('*')):
        if path.is_file() and not path.is_symlink() and path.suffix.lower() in SHADERS | library.IMAGES | {'.palette', '.itermcolors', '.json'}:
            try:
                item = _from_file(path)
            except KNOWN_PROBLEMS as problem:
                skipped.append(problem)
                continue
            added += [item] if item else []
    if not added:
        raise skipped[0] if skipped else ImportProblem('ما لقيت جواته شي بعرفه: ثيم GRUB، أيقونات، مؤشر، خلفيات، خطوط، ألوان أو حركات.')
    return added


def _find(folder, name):
    return sorted((p for p in folder.rglob(name) if p.is_file() and not p.is_symlink()), key=lambda p: len(p.parts))


def _from_file(path):
    kind = path.suffix.lower()
    if kind in library.IMAGES:
        return _wallpaper(path)
    if kind in SHADERS or kind == '.txt':
        return _shader(path.read_text(errors='replace'), path.stem)
    if kind in FONTS:
        return _font(path)
    if kind in ('.palette', '.itermcolors', '.json'):
        palette = read_palette(path)
        if palette:
            return add_palette(*palette)
    if kind == '.json':
        return _description(path)
    return None


def _wallpaper(path):
    try:
        with Image.open(path) as image:
            image.verify()
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
        raise ImportProblem(f'"{path.name}" مو صورة سليمة.') from error
    paths.WALLPAPERS.mkdir(parents=True, exist_ok=True)
    target, number = paths.WALLPAPERS / path.name, 2
    while target.exists() and target.read_bytes() != path.read_bytes():
        target, number = target.with_name(f'{path.stem}-{number}{path.suffix}'), number + 1
    shutil.copyfile(path, target)
    return library.get('wallpapers', target.name)


def _shader(source, title):
    """Converts the code and proves that it draws before it may enter the library."""
    title = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', title).strip()
    kind, code = shaders.convert(source, title)
    name = library.free_name(kind, title)
    with tempfile.TemporaryDirectory(prefix='studio-') as temp:
        trial = Path(temp) / 'trial.glsl'
        trial.write_text(code)
        result = previews.render_shader(kind, trial, Path(temp) / 'trial.webp')
    if not result['ok']:
        raise shaders.ShaderError(f"الكود ما اشتغل، فما ضفته.\n{result['error'][:400]}")
    path = library.user_folder(kind) / f'{name}.glsl'
    path.write_text(code)
    item = library.get(kind, name)
    item.data['warnings'] = result['warnings']
    return item


def _font(path):
    paths.FONTS.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, paths.FONTS / path.name)
    subprocess.run(['fc-cache', str(paths.FONTS)], check=False)
    family = subprocess.run(['fc-scan', '-f', '%{family[0]}', str(paths.FONTS / path.name)], capture_output=True, text=True).stdout.strip()
    if not family:
        (paths.FONTS / path.name).unlink()
        raise ImportProblem(f'"{path.name}" مو ملف خط سليم.')
    return library.get('fonts', family) or library.Item('fonts', family, family, paths.FONTS / path.name, False)


def _font_files(files):
    """A family has many files. The system reads them all once, at the end."""
    paths.FONTS.mkdir(parents=True, exist_ok=True)
    families = {}
    for path in files:
        family = subprocess.run(['fc-scan', '-f', '%{family[0]}', str(path)], capture_output=True, text=True).stdout.strip()
        if family:
            shutil.copyfile(path, paths.FONTS / path.name)
            families.setdefault(family.split('%')[0], paths.FONTS / path.name)
    if not families:
        raise ImportProblem('ما لقيت جواته خطوط سليمة.')
    subprocess.run(['fc-cache', str(paths.FONTS)], check=False)
    return [library.get('fonts', family) or library.Item('fonts', family, family, path, False) for family, path in families.items()]


def add_palette(title, colours):
    paths.PALETTES.mkdir(parents=True, exist_ok=True)
    name = f"my-{library.free_name('palettes', title)}"
    (paths.PALETTES / f'{name}.palette').write_text(palette_text(title, colours))
    return library.get('palettes', name)


def _description(path):
    """A theme, prompt or button style in our own format."""
    try:
        data = json.loads(path.read_text())
    except ValueError as error:
        raise ImportProblem(f'"{path.name}" مو ملف JSON سليم.') from error
    if not isinstance(data, dict):
        return None
    title = str(data.get('title') or path.stem)[:60]
    if apply.valid_theme(data):
        keep = {key: data[key] for key in ('accent', 'second', 'surface', 'text')}
        extra = {key: data[key] for key in ('wallpaper', 'drawing') if re.fullmatch(r'[\w. -]+', str(data.get(key, '')))}
        if isinstance(data.get('palette'), list) and len(data['palette']) == 16 and all(map(is_colour, data['palette'])):
            extra['palette'] = data['palette']
        return library.save_json('themes', library.free_name('themes', title), {'title': title, **keep, **extra})
    if isinstance(data.get('template'), str):
        return library.save_json('prompts', library.free_name('prompts', title), {'title': title, 'template': data['template'][:500]})
    if isinstance(data.get('colours'), list):
        return library.save_json('buttons', library.free_name('buttons', title), {'title': title, **clean_buttons(data)})
    return None


def _grub(folder, name):
    target_name = library.free_name('grub', name)
    target = library.user_folder('grub') / target_name
    grub.copy_clean(folder, target)
    return library.get('grub', target_name)


def _icon_theme(folder, fallback):
    """An archive can hold icons, a cursor, or both."""
    name = re.sub(r'[^\w .+-]', '', folder.name if not folder.name.startswith('studio-') else fallback).strip('. ') or fallback
    text = (folder / 'index.theme').read_text(errors='replace')
    kinds = (['cursors'] if (folder / 'cursors').is_dir() else []) + (['icons'] if re.search(r'^Directories=.', text, re.M) else [])
    if not kinds:
        return []
    target = paths.ICONS / name
    if target.exists():
        raise ImportProblem(f'"{name}" موجود عندك من قبل.')
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(folder, target, symlinks=True, ignore_dangling_symlinks=True)
    return [item for item in (library.get(kind, name) for kind in kinds) if item]


# ---- whole looks, as one .deck file ----

def export_look(item, target):
    """Packs the look with every file it needs, so it works on another computer."""
    data = item.data
    parts = [library.get('themes', data.get('theme', '')), library.get('prompts', data.get('prompts', '')), library.get('buttons', data.get('buttons', ''))]
    settings = data.get('settings', {})
    for key in ('open-effect', 'close-effect'):
        name = settings.get(apply.DECK + key, '').strip("'")
        parts.append(library.get('animations', name) or library.get('minimize', name))
    parts.append(library.get('screens', settings.get(apply.DECK + 'screen-effect', '').strip("'")))
    picture = library.get('wallpapers', data.get('wallpaper', ''))
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as pack:
        pack.writestr('look.json', json.dumps(data, indent=2, ensure_ascii=False))
        for part in filter(None, parts):
            if not part.builtin:
                pack.write(part.path, f'{part.kind}/{part.path.name}')
        if picture:
            pack.write(picture.path, f'wallpapers/{picture.name}')


def _look(folder):
    try:
        data = json.loads((folder / 'look.json').read_text())
    except ValueError as error:
        raise ImportProblem('ملف الإطلالة مو سليم.') from error
    if not isinstance(data, dict):
        raise ImportProblem('ملف الإطلالة مو سليم.')
    renamed = {}
    for path in sorted(folder.glob('*/*')):
        if path.is_file() and not path.is_symlink():
            item = _from_file(path)
            if item:
                renamed[path.parent.name, path.stem if item.kind != 'wallpapers' else path.name] = item.name
    clean = {'title': str(data.get('title', 'إطلالة'))[:60], 'message': str(data.get('message', ''))[:120]}
    for key, kind in (('theme', 'themes'), ('wallpaper', 'wallpapers'), ('prompts', 'prompts'), ('buttons', 'buttons')):
        value = str(data.get(key, ''))
        clean[key] = renamed.get((kind, value), value)
    settings = apply.clean_look_settings(data.get('settings') if isinstance(data.get('settings'), dict) else {})
    for key, kind in (('open-effect', 'animations'), ('close-effect', 'animations'), ('open-effect', 'minimize'), ('close-effect', 'minimize'),
                      ('minimize-effect', 'minimize'), ('screen-effect', 'screens')):
        value = settings.get(apply.DECK + key, '').strip("'")
        if (kind, value) in renamed:
            settings[apply.DECK + key] = f"'{renamed[kind, value]}'"
    return library.save_json('looks', library.free_name('looks', clean['title']), {**clean, 'settings': settings})
