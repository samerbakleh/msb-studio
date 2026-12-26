"""GRUB boot screens: draws them, shows them in a virtual machine, and installs them."""
import html
import json
import re
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path

from PIL import Image

from . import library, paths
from .art import MONO, svg_to_image, svg_to_png, wallpaper
from .colours import mix

LAYOUTS = {'terminal': 'نافذة تيرمنال', 'center': 'بالنص', 'side': 'لوح جانبي'}
W, H = 1920, 1080
# Where the menu window sits, in percent of the screen. GRUB only accepts whole numbers.
WINDOWS = {'terminal': (47, 21, 47, 52), 'center': (28, 30, 44, 50), 'side': (0, 0, 36, 100)}
ALLOWED = {'.txt', '.png', '.jpg', '.jpeg', '.tga', '.pf2'}
ICONS = {'ubuntu': '\uf31b', 'gnu-linux': '\uf17c', 'memtest': '\uf2db', 'windows': '\uf17a'}


class GrubError(Exception):
    """The message is shown to the user."""


def recipe(title, theme_name, layout, command, lines, wallpaper_name=''):
    """The user's own boot screen, saved as a small description that can be edited again."""
    return {'title': title, 'theme': theme_name, 'layout': layout if layout in LAYOUTS else 'terminal',
            'command': command[:60], 'lines': [line[:60] for line in lines if line.strip()][:6], 'wallpaper': wallpaper_name}


def folder_of(item):
    """The finished GRUB theme of an item. Descriptions are drawn first."""
    if Path(item.path).is_dir():
        return Path(item.path)
    folder = paths.CACHE / 'grub' / item.name
    stamp = folder / 'recipe.json'
    wanted = json.dumps(item.data, sort_keys=True)
    if not (stamp.exists() and stamp.read_text() == wanted):
        shutil.rmtree(folder, ignore_errors=True)
        _draw(item.data, folder)
        stamp.write_text(wanted)
    return folder


def _text(x, y, size, colour, words, weight=400):
    return (f'<text x="{x}" y="{y}" font-family="{MONO}, Noto Sans Arabic" font-size="{size}" fill="{colour}" '
            f'font-weight="{weight}" xml:space="preserve">{html.escape(words)}</text>')


def _background(data, theme):
    chosen = library.get('wallpapers', data.get('wallpaper') or '')
    if chosen:
        with Image.open(chosen.path) as picture:
            picture = picture.convert('RGB')
            scale = max(W / picture.width, H / picture.height)
            picture = picture.resize((round(picture.width * scale), round(picture.height * scale)))
            left, top = (picture.width - W) // 2, (picture.height - H) // 2
            return picture.crop((left, top, left + W, top + H))
    return wallpaper(theme, theme.get('drawing', 'dots'), data['title'], (W, H))


def _draw(data, folder):
    found = library.get('themes', data.get('theme', '')) or library.get('themes', 'msb')
    theme, layout = found.data, data.get('layout', 'terminal')
    accent, ink, text = theme['accent'], theme['surface'], theme['text']
    dim = mix(ink, text, 0.6)
    left, top, width, height = WINDOWS[layout]
    x, y, w, h = left * W // 100, top * H // 100, width * W // 100, height * H // 100
    (folder / 'icons').mkdir(parents=True)

    def log(x, y):
        return ''.join(_text(x, y + i * 36, 22, dim if i < len(lines) - 1 else '#FFC14D', line) for i, line in enumerate(lines))

    lines, title, command = data.get('lines', []), data['title'], data.get('command', '')
    if layout == 'side':
        art = (f'<rect width="{w}" height="{H}" fill="{ink}" fill-opacity="0.93"/><rect x="{w - 3}" width="3" height="{H}" fill="{accent}"/>'
               + _text(70, 170, 46, text, title[:20], 700) + _text(70, 225, 22, accent, f'$ {command}'[:44]) + log(70, H - 40 - 36 * len(lines)))
    else:
        dots = ''.join(f'<circle cx="{x + 32 + i * 28}" cy="{y + 28}" r="8" fill="{c}"/>' for i, c in enumerate(('#FF5C6C', '#FFC14D', '#7FE0B4')))
        art = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="{ink}" fill-opacity="0.95" stroke="{accent}" stroke-opacity="0.5" stroke-width="2"/>'
               f'<path d="M{x} {y + 56} H{x + w}" stroke="{accent}" stroke-opacity="0.3" stroke-width="2"/>{dots}'
               + _text(x + 122, y + 36, 22, dim, 'root@boot: /boot') + _text(x + 40, y + 106, 24, accent, '$') + _text(x + 66, y + 106, 24, text, command))
        if layout == 'center':
            art += f'<g text-anchor="middle">{_text(W // 2, 190, 76, text, title, 700)}<rect x="{W // 2 - 60}" y="225" width="120" height="5" rx="2" fill="{accent}"/></g>'
            art += f'<g text-anchor="middle">{_text(W // 2, 285, 22, dim, lines[0] if lines else "")}</g>'
        else:
            art += _text(120, 500, 76, text, title[:16], 700) + f'<rect x="122" y="535" width="120" height="5" rx="2" fill="{accent}"/>' + log(120, 860)
    base = _background(data, theme).convert('RGBA')
    base.alpha_composite(svg_to_image(art, W, H))
    base.convert('RGB').save(folder / 'background.png')

    row = f'<rect width="40" height="56" fill="{accent}" fill-opacity="0.2"/>'
    pieces = {'select_c.png': (8, 56, row), 'select_e.png': (8, 56, row), 'select_w.png': (8, 56, f'{row}<rect width="5" height="56" fill="{accent}"/>'),
              'bar_c.png': (8, 8, f'<rect width="8" height="8" fill="{accent}" fill-opacity="0.2"/>'), 'fill_c.png': (8, 8, f'<rect width="8" height="8" fill="{accent}"/>')}
    for name, glyph in ICONS.items():
        pieces[f'icons/{name}.png'] = (40, 40, f'<text x="20" y="33" text-anchor="middle" font-family="{MONO}" font-size="36" fill="{accent}">{glyph}</text>')
    for name, (pw, ph, body) in pieces.items():
        (folder / name).write_bytes(svg_to_png(body, pw, ph))

    for style, size in (('Regular', 24), ('Bold', 24), ('Regular', 18)):
        font = subprocess.run(['fc-match', '-f', '%{file}', f'JetBrainsMono Nerd Font Mono:style={style}'], capture_output=True, text=True).stdout
        subprocess.run(['grub-mkfont', '-s', str(size), '-n', 'Deck', '-r', '0x20-0x17F,0x2010-0x2026,0x2500-0x259F',
                        '-o', str(folder / f'deck-{style.lower()}-{size}.pf2'), font], check=True, capture_output=True)

    menu_top = top + (26 if layout == 'side' else 13)
    bar_top = 74 if layout == 'side' else top + height - 7
    inner_left, inner_width = left + 2, width - 4
    (folder / 'theme.txt').write_text(f'''# Made by MSB Studio
title-text: ""
desktop-image: "background.png"
desktop-color: "{ink}"
terminal-font: "Deck Regular 18"
terminal-left: "10%"
terminal-top: "10%"
terminal-width: "80%"
terminal-height: "80%"

+ boot_menu {{
  left = {inner_left}%
  top = {menu_top}%
  width = {inner_width}%
  height = {bar_top - menu_top - 1}%
  item_font = "Deck Regular 24"
  selected_item_font = "Deck Bold 24"
  item_color = "{mix(ink, text, 0.72)}"
  selected_item_color = "#ffffff"
  item_height = 56
  item_spacing = 8
  item_padding = 14
  icon_width = 32
  icon_height = 32
  item_icon_space = 18
  selected_item_pixmap_style = "select_*.png"
  scrollbar = false
}}
+ progress_bar {{
  id = "__timeout__"
  left = {inner_left}%
  top = {bar_top}%
  width = {inner_width}%
  height = 8
  show_text = false
  bar_style = "bar_*.png"
  highlight_style = "fill_*.png"
}}
+ label {{
  id = "__timeout__"
  left = {inner_left}%
  top = {bar_top + 3}%
  width = {inner_width}%
  color = "{dim}"
  font = "Deck Regular 18"
  text = "auto-boot in %d s, press any key to stop"
}}
''')


def check(folder):
    """Refuses anything that is not a plain GRUB theme."""
    if not (folder / 'theme.txt').is_file():
        raise GrubError('ما لقيت theme.txt، فهاد مو ثيم GRUB.')
    for path in folder.rglob('*'):
        if path.is_symlink():
            raise GrubError('الثيم فيه روابط لملفات برا مجلده، فرفضته.')


def copy_clean(source, target):
    """Copies only pictures, fonts and texts. Scripts that come with a theme stay behind."""
    check(source)
    for path in source.rglob('*'):
        if path.is_file() and path.suffix.lower() in ALLOWED:
            place = target / path.relative_to(source)
            place.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, place)


def can_preview():
    return all(shutil.which(tool) for tool in ('grub-mkrescue', 'qemu-system-x86_64')) and Path('/usr/lib/grub/i386-pc').is_dir()


def preview(folder, out):
    """Starts the theme in a small virtual machine and takes a picture. Nothing on the disk is touched."""
    check(folder)
    with tempfile.TemporaryDirectory(prefix='studio-grub-') as temp:
        temp = Path(temp)
        theme = temp / 'iso/boot/grub/themes/preview'
        copy_clean(folder, theme)
        fonts = '\n'.join(f'loadfont /boot/grub/themes/preview/{p.relative_to(theme)}' for p in theme.rglob('*.pf2') if re.fullmatch(r'[\w./ -]+', str(p.relative_to(theme))) and ' ' not in p.name)
        (temp / 'iso/boot/grub/grub.cfg').write_text(f'''insmod all_video
insmod gfxterm
insmod gfxmenu
insmod png
insmod jpeg
insmod tga
{fonts}
set gfxmode=1920x1080,auto
terminal_output gfxterm
set theme=/boot/grub/themes/preview/theme.txt
set timeout=12
menuentry 'Ubuntu' --class ubuntu --class gnu-linux --class gnu --class os {{ true; }}
submenu 'Advanced options for Ubuntu' {{ true; }}
menuentry 'Memory test (memtest86+x64.efi)' --class memtest {{ true; }}
menuentry 'UEFI Firmware Settings' {{ true; }}
''')
        subprocess.run(['grub-mkrescue', '-d', '/usr/lib/grub/i386-pc', '-o', str(temp / 'disk.iso'), str(temp / 'iso')], check=True, capture_output=True, timeout=60)
        picture = _photograph(temp / 'disk.iso', temp)
        dark = sum(picture.resize((64, 36)).convert('L').histogram()[:4]) / (64 * 36)
        picture.resize((1280, 720)).save(out)
        return dark < 0.97  # an error message is white text on an empty black screen


def _photograph(iso, temp):
    # The socket path has a length limit, so the machine runs inside the temporary folder.
    machine = subprocess.Popen(['qemu-system-x86_64', '-accel', 'kvm', '-accel', 'tcg', '-m', '256', '-nic', 'none', '-display', 'none',
                                '-device', 'VGA,vgamem_mb=32,xres=1920,yres=1080', '-cdrom', str(iso), '-qmp', 'unix:q,server,nowait'],
                               cwd=temp, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(2)
        with socket.socket(socket.AF_UNIX) as link:
            link.settimeout(10)
            for _ in range(30):
                try:
                    link.connect(str(temp / 'q'))
                    break
                except OSError:
                    time.sleep(0.2)
            stream = link.makefile('rw')

            def ask(command, **arguments):
                stream.write(json.dumps({'execute': command, 'arguments': arguments}) + '\n')
                stream.flush()
                while 'event' in (answer := json.loads(stream.readline())):
                    pass
                return answer

            stream.readline()
            ask('qmp_capabilities')
            last = None
            for _ in range(12):  # wait until the picture stops loading
                time.sleep(0.8)
                ask('screendump', filename=str(temp / 'shot.ppm'))
                with Image.open(temp / 'shot.ppm') as shot:
                    picture = shot.convert('RGB')
                small = picture.resize((48, 27)).tobytes()
                loaded = picture.size == (1920, 1080) and max(small) > 40
                if loaded and last and sum(abs(a - b) for a, b in zip(small, last)) < 6000:
                    break
                last = small if loaded else None
            return picture
    finally:
        machine.kill()
        machine.wait()


def install_command(folder, name, timeout):
    """pkexec shows the system's own password window. The studio never sees the password."""
    return ['pkexec', 'bash', str(paths.APP / 'grub-install.sh'), str(folder), name, str(int(timeout))]


def undo_command():
    return ['pkexec', 'bash', str(paths.APP / 'grub-install.sh'), '--undo']
