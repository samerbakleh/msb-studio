"""Draws wallpapers from a theme's colours. Every function returns the inside of an SVG."""
import io
import math
import random
import subprocess

from PIL import Image

from .colours import mix

W, H = 1920, 1080
MONO = 'JetBrainsMono Nerd Font'


def svg_to_png(body, width, height, view=None):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view or f"0 0 {width} {height}"}">{body}</svg>'
    return subprocess.run(['rsvg-convert', '-w', str(width), '-h', str(height)], input=svg.encode(), capture_output=True, check=True).stdout


def svg_to_image(body, width, height, view=None):
    return Image.open(io.BytesIO(svg_to_png(body, width, height, view))).convert('RGBA')


def rain(t):
    """Columns of falling characters."""
    letters = '01アイウエオカキクケコサシスセソタチツテト<>/{}[]$#'
    parts = []
    for column in range(0, W, 30):
        head = random.randint(-10, 44)
        for row in range(random.randint(8, 26)):
            y = (head - row) * 26
            if 0 < y < H:
                colour = t['text'] if row == 0 else t['accent']
                fade = 0.75 if row == 0 else max(0.03, 0.34 - row * 0.016)
                letter = random.choice(letters).replace('<', '&lt;').replace('>', '&gt;')
                parts.append(f'<text x="{column}" y="{y}" fill="{colour}" opacity="{fade:.2f}" font-size="19">{letter}</text>')
    return f'<g font-family="{MONO}, Noto Sans Mono CJK JP">{"".join(parts)}</g>'


def sunset(t):
    """A striped sun over a neon grid."""
    horizon = 660
    sun = ''.join(f'<rect x="700" y="{300 + i * 46 + i * i}" width="520" height="{4 + i * 3}" fill="{t["surface"]}"/>' for i in range(8))
    rays = ''.join(f'<path d="M960 {horizon} L{960 + x * 260} {H}"/>' for x in range(-16, 17))
    rows = ''.join(f'<path d="M0 {horizon + 420 * (i / 13) ** 2:.0f} H{W}"/>' for i in range(14))
    stars = ''.join(f'<circle cx="{random.randint(0, W)}" cy="{random.randint(20, 520)}" r="{random.choice((1, 1.5, 2))}" opacity="{random.uniform(.2, .8):.2f}"/>' for _ in range(120))
    return f'''<linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFC371"/><stop offset="1" stop-color="{t['accent']}"/></linearGradient>
<g fill="{t['text']}">{stars}</g><circle cx="960" cy="440" r="230" fill="url(#s)"/>{sun}
<rect y="{horizon}" width="{W}" height="{H - horizon}" fill="{mix(t['surface'], '#000000', 0.35)}"/>
<g stroke="{t['accent']}" stroke-width="2" opacity="0.6">{rays}{rows}</g><path d="M0 {horizon} H{W}" stroke="{t['second']}" stroke-width="3"/>'''


def contours(t):
    """Contour lines, like steam over a cup."""
    lines = []
    for i in range(34):
        points = []
        for x in range(-20, W + 40, 20):
            bump = 210 * math.exp(-((x - 1250) / 330) ** 2) + 110 * math.exp(-((x - 520) / 240) ** 2)
            y = 260 + i * 27 - bump * math.exp(-((i - 13) / 9) ** 2) + 9 * math.sin(x / 90 + i * 0.6)
            points.append(f'{x},{y:.1f}')
        lines.append(f'<polyline points="{" ".join(points)}" opacity="{0.12 + 0.3 * math.exp(-((i - 12) / 8) ** 2):.2f}"/>')
    return f'<g fill="none" stroke="{t["accent"]}" stroke-width="2">{"".join(lines)}</g>'


def scope(t):
    """A target seen through a scope."""
    rings = ''.join(f'<circle cx="1340" cy="540" r="{r}" opacity="{0.5 - r / 1400:.2f}"/>' for r in range(70, 560, 70))
    ticks = ''.join(f'<path d="M1340 {540 - 440} v26" transform="rotate({a} 1340 540)" opacity="0.6"/>' for a in range(0, 360, 10))
    hexdump = ''.join(f'<text x="110" y="{180 + i * 30}" opacity="{0.10 + 0.012 * i:.2f}">{i * 16:08x}  {" ".join(f"{random.getrandbits(8):02x}" for _ in range(16))}</text>' for i in range(25))
    return f'''<g fill="none" stroke="{t['accent']}" stroke-width="2">{rings}{ticks}<path d="M1340 20 V1060 M820 540 H1860" opacity="0.3"/></g>
<circle cx="1340" cy="540" r="8" fill="{t['accent']}"/><g fill="{t['second']}" font-family="{MONO}" font-size="17">{hexdump}</g>'''


def radar(t):
    """A radar watching a small network."""
    nodes = [(960 + math.cos(a) * r, 540 + math.sin(a) * r) for a, r in
             ((random.uniform(0, 6.28), random.choice((170, 260, 350, 440, 620, 760))) for _ in range(46))]
    links = ''.join(f'<path d="M{a[0]:.0f} {a[1]:.0f} L{b[0]:.0f} {b[1]:.0f}"/>' for i, a in enumerate(nodes) for b in nodes[i + 1:] if math.dist(a, b) < 190)
    dots = ''.join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="5"/>' for x, y in nodes)
    rings = ''.join(f'<circle cx="960" cy="540" r="{r}"/>' for r in (170, 260, 350, 440))
    return f'''<path d="M960 540 L960 100 A440 440 0 0 1 1341 320 Z" fill="{t['accent']}" opacity="0.13"/>
<g fill="none" stroke="{t['accent']}" stroke-width="1.5"><g opacity="0.35">{rings}</g><g opacity="0.3">{links}</g></g><g fill="{t['second']}" opacity="0.8">{dots}</g>'''


def dots(t):
    """A quiet grid of dots."""
    return ''.join(f'<circle cx="{x}" cy="{y}" r="2" fill="{t["accent"]}" opacity="0.25"/>' for x in range(40, W, 60) for y in range(40, H, 60))


def circuits(t):
    """Circuit lines that turn at 45 degrees, with a few hexagons."""
    parts = []
    for _ in range(26):
        x, y, side = random.randint(0, W), random.randint(0, H), random.choice((-1, 1))
        a, b, c = random.randint(80, 260), random.randint(50, 170), random.randint(80, 320)
        end = (x + side * (a + b + c), y + b)
        parts.append(f'<path d="M{x} {y} h{side * a} l{side * b} {b} h{side * c}" opacity="{random.uniform(.18, .5):.2f}"/>'
                     f'<circle cx="{end[0]}" cy="{end[1]}" r="6" opacity="0.6"/>')
    for _ in range(7):
        x, y, r = random.randint(0, W), random.randint(0, H), random.randint(60, 150)
        corners = ' '.join(f'{x + r * math.sin(k * math.pi / 3):.0f},{y + r * math.cos(k * math.pi / 3):.0f}' for k in range(6))
        parts.append(f'<polygon points="{corners}" opacity="0.18"/>')
    return f'<g fill="none" stroke="{t["accent"]}" stroke-width="2.5">{"".join(parts)}</g>'


STYLES = {'rain': rain, 'sunset': sunset, 'contours': contours, 'scope': scope, 'radar': radar, 'circuits': circuits, 'dots': dots}
STYLE_TITLES = {'rain': 'مطر حروف', 'sunset': 'غروب نيون', 'contours': 'خطوط تضاريس', 'scope': 'منظار', 'radar': 'رادار شبكة',
                'circuits': 'دارات', 'dots': 'نقاط هادية'}


def wallpaper(theme, style, seed='msb', size=(3840, 2160)):
    random.seed(f'{seed}{style}')
    body = f'<rect width="{W}" height="{H}" fill="{theme["surface"]}"/>{STYLES.get(style, dots)(theme)}'
    return svg_to_image(body, *size, view=f'0 0 {W} {H}').convert('RGB')
