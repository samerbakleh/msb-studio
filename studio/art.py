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
    return ''.join(f'<circle cx="{x}" cy="{y}" r="3" fill="{t["accent"]}" opacity="0.42"/>' for x in range(40, W, 60) for y in range(40, H, 60))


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


def _ridge(y, rough, seed_steps=9):
    """A jagged line across the picture, made by halving the distance again and again."""
    points = [(-20, y), (W + 20, y + random.uniform(-rough, rough))]
    for _ in range(seed_steps):
        rough *= 0.54
        finer = []
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            finer += [(x1, y1), ((x1 + x2) / 2, (y1 + y2) / 2 + random.uniform(-rough, rough))]
        points = finer + [points[-1]]
    return ' '.join(f'{x:.0f},{y:.0f}' for x, y in points)


def mountains(t):
    """Layers of mountains in the mist under a large moon."""
    x = random.randint(1150, 1500)
    layers = ''.join(f'<polygon points="{_ridge(500 + i * 105, 300 - i * 22)} {W + 20},{H} -20,{H}" fill="{mix(mix(t["surface"], t["accent"], 0.42 - i * 0.075), "#000000", i * 0.05)}"/>' for i in range(6))
    return f'''<linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['surface']}"/><stop offset="0.6" stop-color="{mix(t['surface'], t['accent'], 0.5)}"/></linearGradient>
<rect width="{W}" height="{H}" fill="url(#s)"/><circle cx="{x}" cy="330" r="118" fill="{mix(t['second'], t['text'], 0.45)}" opacity="0.92"/>{layers}'''


def waves(t):
    """Soft waves on top of each other."""
    parts = []
    for i in range(8):
        base, a, b = 330 + i * 95, random.uniform(40, 95), random.uniform(0, 6.28)
        points = ' '.join(f'{x},{base + a * math.sin(x / 310 + b) + a * 0.45 * math.sin(x / 140 + b * 2):.1f}' for x in range(-20, W + 40, 20))
        colour = mix(t['surface'], mix(t['accent'], t['second'], i / 7), 0.12 + i * 0.075)
        parts.append(f'<polygon points="{points} {W + 20},{H} -20,{H}" fill="{colour}"/>')
    return ''.join(parts)


def city(t):
    """A skyline at night with lit windows."""
    parts = []
    for row, (top, colour) in enumerate(((430, 0.20), (590, 0.11), (760, 0.03))):
        x = -30
        while x < W:
            wide, y = random.randint(70, 170), top + random.randint(-150, 130)
            parts.append(f'<rect x="{x}" y="{y}" width="{wide}" height="{H - y}" fill="{mix(mix(t["surface"], t["accent"], colour), "#000000", 0.12 * row)}"/>')
            if random.random() < 0.35:
                parts.append(f'<rect x="{x + wide / 2}" y="{y - 60}" width="4" height="60" fill="{mix(t["surface"], t["accent"], colour)}"/><circle cx="{x + wide / 2 + 2}" cy="{y - 62}" r="4" fill="{t["second"]}"/>')
            for wx in range(x + 14, x + wide - 16, 20):
                for wy in range(y + 18, H, 30):
                    if random.random() < 0.10 + row * 0.07:
                        parts.append(f'<rect x="{wx}" y="{wy}" width="9" height="13" fill="{random.choice((t["accent"], t["second"], t["text"]))}" opacity="{random.uniform(.3, .9):.2f}"/>')
            x += wide + random.randint(-6, 14)
    stars = ''.join(f'<circle cx="{random.randint(0, W)}" cy="{random.randint(0, 420)}" r="{random.choice((1, 1.4))}" opacity="{random.uniform(.2, .7):.2f}"/>' for _ in range(90))
    return f'''<linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['surface']}"/><stop offset="1" stop-color="{mix(t['surface'], t['accent'], 0.55)}"/></linearGradient>
<rect width="{W}" height="{H}" fill="url(#s)"/><g fill="{t['text']}">{stars}</g>{"".join(parts)}'''


def space(t):
    """A ringed planet, a small moon and a cloud of stars."""
    stars = ''.join(f'<circle cx="{random.randint(0, W)}" cy="{random.randint(0, H)}" r="{random.choice((1, 1, 1.5, 2.2))}" opacity="{random.uniform(.15, .95):.2f}"/>' for _ in range(420))
    clouds = ''.join(f'<ellipse cx="{random.randint(0, W)}" cy="{random.randint(100, 980)}" rx="{random.randint(260, 560)}" ry="{random.randint(120, 260)}" fill="{random.choice((t["accent"], t["second"]))}" opacity="0.16"/>' for _ in range(6))
    bands = ''.join(f'<rect x="900" y="{250 + i * 52}" width="700" height="{random.randint(12, 34)}" fill="{t["second"]}" opacity="{random.uniform(.08, .28):.2f}"/>' for i in range(10))
    ring = '<ellipse cx="1260" cy="500" rx="470" ry="96" fill="none" stroke="{}" stroke-width="{}" opacity="{}" transform="rotate(-18 1260 500)" {}/>'
    rings = lambda clip: ring.format(t['text'], 5, 0.75, clip) + ring.format(t['second'], 26, 0.32, clip)
    return f'''<filter id="b" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="90"/></filter>
<radialGradient id="p" cx="0.3" cy="0.28" r="0.85"><stop offset="0" stop-color="{mix(t['accent'], t['text'], 0.35)}"/><stop offset="0.55" stop-color="{t['accent']}"/><stop offset="1" stop-color="{mix(t['surface'], '#000000', 0.4)}"/></radialGradient>
<clipPath id="c"><circle cx="1260" cy="500" r="245"/></clipPath><clipPath id="f"><rect x="600" y="500" width="1300" height="500"/></clipPath>
<g filter="url(#b)">{clouds}</g><g fill="{t['text']}">{stars}</g>{rings('')}<circle cx="1260" cy="500" r="245" fill="url(#p)"/>
<g clip-path="url(#c)"><g transform="rotate(-18 1260 500)">{bands}</g></g><g clip-path="url(#f)" transform="rotate(-18 1260 500)">{rings('').replace(' transform="rotate(-18 1260 500)"', '')}</g>
<circle cx="560" cy="300" r="46" fill="{mix(t['second'], t['surface'], 0.25)}"/><circle cx="574" cy="288" r="46" fill="{t['surface']}" opacity="0.55"/>'''


def lowpoly(t):
    """Triangles that go from one colour to the other."""
    step, grid = 135, {}
    for i in range(-1, W // step + 3):
        for j in range(-1, H // step + 3):
            grid[i, j] = (i * step + random.uniform(-48, 48), j * step + random.uniform(-48, 48))
    parts = []
    for i, j in grid:
        if (i + 1, j + 1) in grid:
            for corners in ((grid[i, j], grid[i + 1, j], grid[i, j + 1]), (grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1])):
                x, y = sum(p[0] for p in corners) / 3, sum(p[1] for p in corners) / 3
                blend = mix(t['accent'], t['second'], max(0, min(1, x / W)))
                colour = mix(t['surface'], blend, max(0.02, min(0.6, 0.08 + 0.40 * y / H + random.uniform(-0.07, 0.07))))
                parts.append(f'<polygon points="{" ".join(f"{a:.0f},{b:.0f}" for a, b in corners)}" fill="{colour}" stroke="{colour}"/>')
    return ''.join(parts)


def aurora(t):
    """Northern lights: blurred curtains over a dark forest."""
    curtains = []
    for i in range(9):
        x, colour = random.randint(-100, W - 200), random.choice((t['accent'], t['accent'], t['second']))
        bend = random.randint(-260, 260)
        curtains.append(f'<path d="M{x} {random.randint(40, 200)} C{x + bend} 330 {x - bend + 220} 520 {x + 160} {random.randint(720, 900)} L{x + 420} {random.randint(640, 800)} C{x - bend + 480} 470 {x + bend + 260} 300 {x + 280} {random.randint(20, 160)} Z" fill="{colour}" opacity="{random.uniform(.16, .34):.2f}"/>')
    stars = ''.join(f'<circle cx="{random.randint(0, W)}" cy="{random.randint(0, 760)}" r="{random.choice((1, 1.4, 2))}" opacity="{random.uniform(.2, .9):.2f}"/>' for _ in range(200))
    trees, dark = [], mix(t['surface'], '#000000', 0.55)
    x = -20
    while x < W + 20:
        tall = random.randint(70, 210)
        trees.append(f'<path d="M{x} {H} l{tall * 0.24:.0f} 0 L{x + tall * 0.12:.0f} {H - 60 - tall} L{x - tall * 0.12:.0f} {H} Z"/>')
        x += random.randint(14, 40)
    return f'''<filter id="b" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="48"/></filter><g filter="url(#b)">{"".join(curtains)}</g>
<g fill="{t['text']}">{stars}</g><polygon points="{_ridge(940, 70, 6)} {W + 20},{H} -20,{H}" fill="{dark}"/><g fill="{dark}">{"".join(trees)}</g>'''


def hexgrid(t):
    """A honeycomb where some cells are lit."""
    r, parts = 62, []
    for row in range(-1, H // int(r * 1.5) + 2):
        for column in range(-1, int(W / (r * 1.732)) + 2):
            x, y = column * r * 1.732 + (row % 2) * r * 0.866, row * r * 1.5
            near = math.exp(-((x - 1350) ** 2 + (y - 480) ** 2) / 520 ** 2)
            corners = ' '.join(f'{x + (r - 4) * math.sin(k * math.pi / 3):.1f},{y + (r - 4) * math.cos(k * math.pi / 3):.1f}' for k in range(6))
            lit = random.random() < 0.05 + near * 0.42
            colour = random.choice((t['accent'], t['accent'], t['second']))
            parts.append(f'<polygon points="{corners}" fill="{colour if lit else mix(t["surface"], t["text"], 0.03)}" fill-opacity="{random.uniform(.12, .7) if lit else 1:.2f}" stroke="{t["accent"]}" stroke-opacity="{0.07 + near * 0.35:.2f}" stroke-width="1.5"/>')
    return ''.join(parts)


STYLES = {'rain': rain, 'sunset': sunset, 'contours': contours, 'scope': scope, 'radar': radar, 'circuits': circuits, 'dots': dots,
          'mountains': mountains, 'waves': waves, 'city': city, 'space': space, 'lowpoly': lowpoly, 'aurora': aurora, 'hexgrid': hexgrid}
STYLE_TITLES = {'rain': 'مطر حروف', 'sunset': 'غروب نيون', 'contours': 'خطوط تضاريس', 'scope': 'منظار', 'radar': 'رادار شبكة',
                'circuits': 'دارات', 'dots': 'نقاط هادية', 'mountains': 'جبال بالضباب', 'waves': 'موج', 'city': 'مدينة بالليل', 'space': 'فضاء',
                'lowpoly': 'مثلثات', 'aurora': 'شفق قطبي', 'hexgrid': 'خلايا نحل'}


def wallpaper(theme, style, seed='msb', size=(3840, 2160)):
    random.seed(f'{seed}{style}')
    body = f'<rect width="{W}" height="{H}" fill="{theme["surface"]}"/>{STYLES.get(style, dots)(theme)}'
    return svg_to_image(body, *size, view=f'0 0 {W} {H}').convert('RGB')
