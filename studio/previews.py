"""Makes the picture on every card. Pictures are kept in the cache until the item changes."""
import hashlib
import html
import json
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

from . import art, grub, library, paths, web
from .art import MONO, STYLES, svg_to_image
from .buttons import clean as clean_buttons
from .colours import mix
from .prompts import to_markup

W, H = 400, 250
ICON_NAMES = ('folder', 'user-home', 'utilities-terminal', 'web-browser', 'system-file-manager', 'text-x-generic',
              'preferences-system', 'user-trash', 'folder-download', 'accessories-calculator', 'image-x-generic', 'folder-music')
CURSOR_NAMES = ('left_ptr', 'hand2', 'xterm', 'watch', 'crosshair', 'fleur')


MOVING = (*library.SHADER_KINDS, 'motions')


def picture_for(item, accent='#38B4C5'):
    """The finished picture. Can take seconds the first time, so call it from a worker thread."""
    path = Path(item.path)
    stamp = path.stat().st_mtime_ns if path.exists() else 0
    key = hashlib.sha1(f'2{item.kind}{item.name}{path}{stamp}{json.dumps(item.data, sort_keys=True)}{accent if item.kind in MOVING else ""}'.encode()).hexdigest()
    moving = item.kind in MOVING
    out = paths.CACHE / ('drafts' if item.name == 'draft' else 'previews') / f'{key}.{"webp" if moving else "png"}'
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        DRAW[item.kind](item, out, accent)
    return out


def _desktop_card():
    """Laptops can have two graphics cards. Speed has to be measured on the one that draws the desktop."""
    mesa = Path('/usr/share/glvnd/egl_vendor.d/50_mesa.json')
    for card in Path('/sys/class/drm').glob('card*/device'):
        try:
            if (card / 'boot_vga').read_text().strip() == '1' and (card / 'vendor').read_text().strip() != '0x10de' and mesa.exists():
                return {'__EGL_VENDOR_LIBRARY_FILENAMES': str(mesa)}
        except OSError:
            pass
    return {}


def render_shader(kind, source, out, accent='#38B4C5'):
    """Runs the renderer in its own process, with a time limit."""
    try:
        result = subprocess.run([sys.executable, '-m', 'studio.render', kind, str(source), str(out), accent],
                                cwd=paths.APP, env={**os.environ, **_desktop_card()}, capture_output=True, text=True, timeout=40)
        return json.loads(result.stdout.strip().splitlines()[-1])
    except subprocess.TimeoutExpired:
        return {'ok': False, 'error': 'الكود أخد وقت طويل كتير.'}
    except (ValueError, IndexError):
        return {'ok': False, 'error': result.stderr.strip()[-300:] or 'كرت الشاشة ما قدر يرسمه.'}


def _shader(item, out, accent):
    result = render_shader(item.kind, item.path, out, accent)
    if not result['ok']:
        raise RuntimeError(result['error'])


def _motion(item, out, accent):
    """A pack is shown with its most special part."""
    settings = item.data.get('settings', {})
    chosen = library.get('minimize', settings.get('minimize-effect')) or library.get('animations', settings.get('open-effect'))
    if not chosen:
        raise RuntimeError('ما فيه حركات.')
    _shader(chosen, out, accent)


def _cover(path, width=W, height=H):
    with Image.open(path) as image:
        image.draft('RGB', (width * 2, height * 2))
        image = image.convert('RGB')
        scale = max(width / image.width, height / image.height)
        image = image.resize((max(width, round(image.width * scale)), max(height, round(image.height * scale))))
        left, top = (image.width - width) // 2, (image.height - height) // 2
        return image.crop((left, top, left + width, top + height))


def _wallpaper(item, out, _accent):
    if 'style' in item.data:
        art.wallpaper(item.data['theme'], item.data['style'], item.name, (445, 250)).crop((22, 0, 422, 250)).save(out)
    elif 'web' in item.data:
        with tempfile.NamedTemporaryFile() as small:
            small.write(web.fetch(item.data['small'], 3_000_000))
            small.flush()
            _cover(small.name).save(out)
    else:
        _cover(item.path).save(out)


def _desktop(theme, picture=None):
    """A tiny desktop in the theme's colours."""
    if picture:
        base = _cover(picture).convert('RGBA')
    else:
        import random
        random.seed(theme['title'])
        base = svg_to_image(f'<rect width="1920" height="1080" fill="{theme["surface"]}"/>{STYLES.get(theme.get("drawing"), STYLES["dots"])(theme)}', W, H, '152 0 1616 1010')
    a, s, t, two = theme['accent'], theme['surface'], theme['text'], theme['second']
    files = ''.join(f'<path d="M{150 + i % 4 * 44} {96 + i // 4 * 42} h11 l4 4 h15 v20 h-30 z" fill="{a}"/>' for i in range(8))
    side = ''.join(f'<rect x="100" y="{98 + i * 16}" width="{(26, 32, 22, 28)[i]}" height="5" rx="2" fill="{t}" opacity="{0.8 if i == 0 else 0.35}"/>' for i in range(4))
    dock = ''.join(f'<rect x="{133 + i * 23}" y="221" width="16" height="16" rx="5" fill="{c}"/>' for i, c in enumerate((a, two, mix(a, t, 0.5), mix(two, s, 0.4), t, mix(a, s, 0.4))))
    base.alpha_composite(svg_to_image(f'''<rect width="{W}" height="14" fill="{s}" opacity="0.95"/><rect x="8" y="5" width="18" height="4" rx="2" fill="{t}"/>
<rect x="40" y="5" width="26" height="4" rx="2" fill="{a}"/><rect x="72" y="5" width="20" height="4" rx="2" fill="{two}"/><rect x="180" y="5" width="40" height="4" rx="2" fill="{t}"/>
<rect x="88" y="52" width="236" height="140" rx="9" fill="{mix(s, t, 0.08)}" stroke="{a}" stroke-opacity="0.4"/><path d="M88 61 a9 9 0 0 1 9 -9 h33 v140 h-33 a9 9 0 0 1 -9 -9 z" fill="{mix(s, t, 0.16)}"/>
<circle cx="288" cy="66" r="4" fill="#fd9d2b"/><circle cx="300" cy="66" r="4" fill="#5b95f7"/><circle cx="312" cy="66" r="4" fill="#f2545b"/>{side}{files}
<rect x="124" y="215" width="152" height="28" rx="10" fill="{s}" stroke="{a}" stroke-opacity="0.5"/>{dock}''', W, H))
    return base.convert('RGB')


def _theme_picture(name):
    path = paths.WALLPAPERS / name if name and '/' not in name else None
    return path if path and path.exists() else None


def _theme(item, out, _accent):
    _desktop(item.data, _theme_picture(item.data.get('wallpaper'))).save(out)


def _look(item, out, _accent):
    theme = library.get('themes', item.data.get('theme', '')) or library.get('themes', 'msb')
    _desktop(theme.data, _theme_picture(item.data.get('wallpaper')) or _theme_picture(theme.data.get('wallpaper'))).save(out)


def _grub(item, out, _accent):
    folder = grub.folder_of(item)
    if grub.can_preview():
        if not grub.preview(folder, out):
            raise RuntimeError('GRUB ما قدر يعرض هالثيم.')
        return
    pictures = [p for p in folder.glob('*') if p.suffix.lower() in library.IMAGES]
    _cover(max(pictures, key=lambda p: p.stat().st_size), 1280, 720).save(out)


def _spans(lines, x, y, size, ink):
    rows = []
    for i, line in enumerate(lines):
        words = ''.join(f'<tspan fill="{colour or ink}" font-weight="{700 if bold else 400}">{text}</tspan>' for text, colour, bold in line)
        rows.append(f'<text x="{x}" y="{y + i * size * 1.45}" font-family="{MONO}" font-size="{size}" xml:space="preserve">{words}</text>')
    return ''.join(rows)


def _terminal(c, body):
    dots = ''.join(f'<circle cx="{22 + i * 15}" cy="18" r="5" fill="{colour}"/>' for i, colour in enumerate(('#ff5c6c', '#ffc14d', '#7fe0b4')))
    return svg_to_image(f'<rect width="{W}" height="{H}" fill="{c["Background"]}"/><rect width="{W}" height="36" fill="{mix(c["Background"], c["Foreground"], 0.1)}"/>{dots}{body}', W, H).convert('RGB')


def _palette(item, out, _accent):
    c = item.data
    line = lambda *parts: [(html.escape(text), c[key], bold) for text, key, bold in parts]
    text = _spans([line(('$ ', 'Color6', True), ('ls ', 'Foreground', False), ('--color', 'Color3', False)),
                   line(('projects  ', 'Color4', True), ('run.sh  ', 'Color2', True), ('notes.md', 'Foreground', False)),
                   line(('error: ', 'Color1', True), ('it was DNS', 'Foreground', False)), line(('# ', 'Color8', False), ('coffee break', 'Color8', False))], 22, 70, 16, c['Foreground'])
    blocks = ''.join(f'<rect x="{22 + i % 8 * 45}" y="{182 + i // 8 * 25}" width="41" height="21" rx="5" fill="{c[f"Color{i}"]}"/>' for i in range(16))
    _terminal(c, text + blocks).save(out)


def _prompt(item, out, _accent):
    colours = {'accent': '#38b4c5', 'green': '#6fcf97', 'red': '#f2777a', 'blue': '#5fa8e8', 'yellow': '#f2c879', 'purple': '#c39be0', 'dim': '#7b8b98', 'status': '#38b4c5'}
    lines = to_markup(item.data.get('template', ''), colours)
    lines[-1].append(('git push', None, False))
    longest = max(sum(len(html.unescape(text)) for text, _, _ in line) for line in lines)
    _terminal({'Background': '#0f1720', 'Foreground': '#e6edf1'}, _spans(lines, 22, 125, min(17, 580 / max(longest, 1)), '#e6edf1')).save(out)


def _buttons(item, out, _accent):
    s = clean_buttons(item.data)
    size, parts = s['size'] * 2.6, []
    for i, (colour, glyph) in enumerate(zip(s['colours'], ('M-7 6 H7', 'M-6 -6 H6 V6 H-6 Z', 'M-6 -6 L6 6 M6 -6 L-6 6'))):
        x, radius = 200 + (i - 1) * 84, min(s['radius'] * 2.6, size / 2)
        fill, ink = ('none', colour) if s['outline'] else (colour, '#1a1a1a')
        parts.append(f'<rect x="{x - size / 2}" y="{125 - size / 2}" width="{size}" height="{size}" rx="{radius}" fill="{fill}" stroke="{colour}" stroke-width="{4 if s["outline"] else 0}"/>')
        if s['glyph'] != 'never':
            parts.append(f'<path d="{glyph}" transform="translate({x} 125) scale(1.5)" fill="none" stroke="{ink}" stroke-width="2.2" stroke-linecap="round" opacity="{0.8 if s["glyph"] == "always" else 0.3}"/>')
    svg_to_image(f'<rect width="{W}" height="{H}" fill="#1d242c"/><rect y="75" width="{W}" height="100" fill="#2a333d"/>{"".join(parts)}', W, H).convert('RGB').save(out)


def _icon_file(theme, name, seen=()):
    """The best file for an icon, also looking in the themes that this one builds on."""
    files = [p for suffix in ('svg', 'png') for p in theme.rglob(f'{name}.{suffix}') if 'symbolic' not in str(p)]
    if files:
        def score(path):
            sizes = [int(part.split('x')[0].split('@')[0]) for part in path.parts if part[:1].isdigit() and part.split('x')[0].split('@')[0].isdigit()]
            return (path.suffix == '.svg' and not sizes, min(sizes[-1] if sizes else 48, 256))
        return max(files, key=score)
    for line in (theme / 'index.theme').read_text(errors='replace').splitlines():
        if line.startswith('Inherits='):
            for parent in line[9:].split(','):
                folder = theme.parent / parent.strip()
                if parent.strip() not in (*seen, 'hicolor') and (folder / 'index.theme').is_file():
                    found = _icon_file(folder, name, (*seen, theme.name))
                    if found:
                        return found
    return None


def _icons(item, out, _accent):
    sheet, place = Image.new('RGBA', (W, H), (29, 36, 44, 255)), 0
    for name in ICON_NAMES:
        path = _icon_file(Path(item.path), name)
        if not path or place == 8:
            continue
        try:
            if path.suffix == '.svg':
                import io
                raw = subprocess.run(['rsvg-convert', '-w', '72', '-h', '72', '-a', str(path)], capture_output=True, check=True).stdout
                icon = Image.open(io.BytesIO(raw)).convert('RGBA')
            else:
                with Image.open(path) as image:
                    icon = image.convert('RGBA').resize((72, 72))
        except (OSError, subprocess.CalledProcessError):
            continue
        sheet.alpha_composite(icon, (26 + place % 4 * 92, 34 + place // 4 * 104))
        place += 1
    sheet.convert('RGB').save(out)


def read_cursor(path, wanted=48):
    """Reads one picture out of an Xcursor file."""
    data = path.read_bytes()
    if data[:4] != b'Xcur':
        return None
    count = struct.unpack_from('<I', data, 12)[0]
    images = [struct.unpack_from('<III', data, 16 + i * 12) for i in range(min(count, 500))]
    images = [(size, at) for kind, size, at in images if kind == 0xFFFD0002]
    if not images:
        return None
    _, at = min(images, key=lambda image: abs(image[0] - wanted))
    width, height = struct.unpack_from('<II', data, at + 16)
    if not 0 < width <= 512 or not 0 < height <= 512:
        return None
    return Image.frombuffer('RGBA', (width, height), data[at + 36:at + 36 + width * height * 4], 'raw', 'BGRA', 0, 1)


def _cursor(item, out, _accent):
    sheet = Image.new('RGBA', (W, H), (70, 84, 98, 255))
    for i, name in enumerate(CURSOR_NAMES):
        path = Path(item.path) / 'cursors' / name
        picture = read_cursor(path) if path.exists() else None
        if picture:
            picture = picture.resize((60, round(60 * picture.height / picture.width)))
            sheet.alpha_composite(picture, (50 + i % 3 * 120, 42 + i // 3 * 105))
    sheet.convert('RGB').save(out)


def _font(item, out, _accent):
    name = html.escape(item.name, quote=True)
    row = lambda y, size, colour, text: f'<text x="24" y="{y}" font-family="{name}" font-size="{size}" fill="{colour}">{html.escape(text)}</text>'
    svg_to_image(f'<rect width="{W}" height="{H}" fill="#141b23"/>' + row(92, 64, '#e6edf1', 'Aa 01') + row(140, 20, '#38b4c5', 'if (x != 0) => {}')
                 + row(176, 20, '#9fb0bb', 'O0o  l1I  {[()]}') + row(214, 20, '#e6edf1', 'The quick brown fox'), W, H).convert('RGB').save(out)


DRAW = {'looks': _look, 'themes': _theme, 'wallpapers': _wallpaper, 'animations': _shader, 'minimize': _shader, 'motions': _motion, 'screens': _shader, 'grub': _grub, 'palettes': _palette,
        'prompts': _prompt, 'buttons': _buttons, 'icons': _icons, 'cursors': _cursor, 'fonts': _font}


def main():
    """Draws every card ahead of time: python3 -m studio.previews"""
    from concurrent.futures import ThreadPoolExecutor

    def draw(item):
        try:
            picture_for(item)
        except Exception as error:  # one broken item must not stop the others
            print(item.kind, item.name, error)
    everything = [item for kind in DRAW for item in library.items(kind)]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(draw, everything))
    print(len(everything), 'pictures')


if __name__ == '__main__':
    main()
