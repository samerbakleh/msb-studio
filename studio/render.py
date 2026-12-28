"""Draws preview frames of a shader without a window.

It runs as its own process, so a bad shader can never take the studio down:
    python3 -m studio.render KIND SOURCE.glsl OUT.webp #RRGGBB
Prints one line of JSON: {"ok": true, "ms": 1.2, "warnings": []} or {"ok": false, "error": "..."}.
"""
import ctypes as c
import json
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

from .shaders import ShaderError, full_program

SIZE = (400, 250)
FRAMES = {'animations': 24, 'screens': 40, 'minimize': 36}
FRAME_MS = {'animations': 45, 'screens': 70, 'minimize': 40}
WINDOW, ICON = (90, 28, 220, 137), (246, 218, 22, 22)     # a small desktop for the effects that fly to the dock
FULL_SIZE = (1920, 1080)
SLOW_MS, TOO_SLOW_MS = 14, 120

VERTEX = '''#version 140
in vec2 corner;
out vec4 _cogl_tex_coord[1];
void main() {
    _cogl_tex_coord[0] = vec4(corner, 0.0, 1.0);
    gl_Position = vec4(corner * 2.0 - 1.0, 0.0, 1.0);
}
'''


class Gl:
    """The few OpenGL calls that are needed, on a context without a screen."""

    def __init__(self):
        self.egl, self.gl = c.CDLL('libEGL.so.1'), c.CDLL('libGL.so.1')
        self.egl.eglGetPlatformDisplay.restype = self.egl.eglCreateContext.restype = c.c_void_p
        display = c.c_void_p(self.egl.eglGetPlatformDisplay(0x31DD, None, None))  # Mesa, no screen
        if not self.egl.eglInitialize(display, None, None):
            raise RuntimeError('no OpenGL')
        self.egl.eglBindAPI(0x30A2)
        config, count = c.c_void_p(), c.c_int()
        self.egl.eglChooseConfig(display, (c.c_int * 3)(0x3040, 0x0008, 0x3038), c.byref(config), 1, c.byref(count))
        context = c.c_void_p(self.egl.eglCreateContext(display, config, None, (c.c_int * 5)(0x3098, 3, 0x30FB, 1, 0x3038)))
        if not self.egl.eglMakeCurrent(display, None, None, context):
            raise RuntimeError('no OpenGL context')

    def __getattr__(self, name):
        return getattr(self.gl, 'gl' + name)

    def make(self, function):
        value = c.c_uint()
        getattr(self, function)(1, c.byref(value))
        return value.value

    def shader(self, kind, source):
        shader = self.CreateShader(kind)
        text = c.c_char_p(source.encode())
        self.ShaderSource(shader, 1, c.byref(text), None)
        self.CompileShader(shader)
        ok, log = c.c_int(), c.create_string_buffer(2000)
        self.GetShaderiv(shader, 0x8B81, c.byref(ok))
        if not ok.value:
            self.GetShaderInfoLog(shader, 2000, None, log)
            raise ShaderError(log.value.decode(errors='replace').strip())
        return shader

    def program(self, fragment):
        program = self.CreateProgram()
        for kind, source in ((0x8B31, VERTEX), (0x8B30, fragment)):
            self.AttachShader(program, self.shader(kind, source))
        self.LinkProgram(program)
        ok, log = c.c_int(), c.create_string_buffer(2000)
        self.GetProgramiv(program, 0x8B82, c.byref(ok))
        if not ok.value:
            self.GetProgramInfoLog(program, 2000, None, log)
            raise ShaderError(log.value.decode(errors='replace').strip())
        self.UseProgram(program)
        return program

    def texture(self, size, pixels=None):
        texture = self.make('GenTextures')
        self.BindTexture(0x0DE1, texture)
        for option, value in ((0x2801, 0x2601), (0x2800, 0x2601), (0x2802, 0x812F), (0x2803, 0x812F)):
            self.TexParameteri(0x0DE1, option, value)
        self.TexImage2D(0x0DE1, 0, 0x8058, *size, 0, 0x1908, 0x1401, pixels)
        return texture


class Renderer:
    def __init__(self, source, picture, accent):
        self.gl = gl = Gl()
        self.program = gl.program(full_program(source))
        gl.BindVertexArray(gl.make('GenVertexArrays'))
        gl.BindBuffer(0x8892, gl.make('GenBuffers'))
        corners = (c.c_float * 8)(0, 0, 1, 0, 0, 1, 1, 1)
        gl.BufferData(0x8892, c.c_ssize_t(c.sizeof(corners)), corners, 0x88E4)
        place = gl.GetAttribLocation(self.program, b'corner')
        gl.EnableVertexAttribArray(place)
        gl.VertexAttribPointer(place, 2, 0x1406, 0, 0, None)
        self.picture = gl.texture(picture.size, picture.tobytes())
        self.uniform('uAccent', *accent)
        self.uniform('uSeed', 0.37)
        self.uniform('uOpening', 1.0)
        for name, box in (('uWindow', WINDOW), ('uIcon', ICON)):
            self.uniform(name, *(value / SIZE[i % 2] for i, value in enumerate(box)))
        self.targets = {}

    def uniform(self, name, *values):
        place = self.gl.GetUniformLocation(self.program, name.encode())
        getattr(self.gl, f'Uniform{len(values)}f')(place, *(c.c_float(v) for v in values))

    def draw(self, size, progress, seconds=0.0):
        gl = self.gl
        if size not in self.targets:
            texture, frame = gl.texture(size), gl.make('GenFramebuffers')
            gl.BindFramebuffer(0x8D40, frame)
            gl.FramebufferTexture2D(0x8D40, 0x8CE0, 0x0DE1, texture, 0)
            self.targets[size] = frame
        gl.BindFramebuffer(0x8D40, self.targets[size])
        gl.BindTexture(0x0DE1, self.picture)
        gl.Viewport(0, 0, *size)
        self.uniform('uSize', *(float(v) for v in size))
        self.uniform('uProgress', progress)
        self.uniform('uTime', seconds)
        gl.DrawArrays(5, 0, 4)
        gl.Finish()

    def pixels(self, size):
        buffer = c.create_string_buffer(size[0] * size[1] * 4)
        self.gl.ReadPixels(0, 0, *size, 0x1908, 0x1401, buffer)
        return np.frombuffer(buffer.raw, np.uint8).reshape(size[1], size[0], 4).astype(np.float32)


def sample_window(accent):
    """A small fake terminal window, the subject of the animation previews."""
    width, height = SIZE
    image = Image.new('RGBA', SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    colour = tuple(round(v * 255) for v in accent)
    draw.rounded_rectangle((46, 30, width - 46, height - 30), 12, (22, 30, 40, 255))
    draw.rounded_rectangle((46, 30, width - 46, 56), 12, (36, 46, 58, 255))
    draw.rectangle((46, 46, width - 46, 56), (36, 46, 58, 255))
    for i, dot in enumerate(((255, 92, 108), (255, 193, 77), (127, 224, 180))):
        draw.ellipse((58 + i * 16, 38, 68 + i * 16, 48), dot + (255,))
    for i, length in enumerate((120, 200, 90, 230, 160, 60)):
        y = 74 + i * 22
        draw.rounded_rectangle((62, y, 72, y + 8), 3, colour + (255,))
        draw.rounded_rectangle((80, y, 80 + length, y + 8), 3, (150, 166, 178, 255) if i % 2 else (220, 230, 236, 255))
    return image


def small_desktop(accent):
    """The fake window on its place on a desktop, for the effects that fly to the dock."""
    window = sample_window(accent).crop((46, 30, SIZE[0] - 46, SIZE[1] - 30)).resize(WINDOW[2:], Image.LANCZOS)
    image = Image.new('RGBA', SIZE, (0, 0, 0, 0))
    image.paste(window, WINDOW[:2])
    return image


def backdrop(accent, dock=False):
    base = np.array((14, 22, 30), np.float32)
    glow = np.linspace(0, 1, SIZE[1])[:, None, None] * np.array(accent, np.float32) * 46
    behind = np.broadcast_to(base + glow, (SIZE[1], SIZE[0], 3))
    if not dock:
        return behind
    image = Image.fromarray(behind.astype(np.uint8))
    draw = ImageDraw.Draw(image, 'RGBA')
    x, y, size, _ = ICON
    draw.rounded_rectangle((x - 128, y - 5, x + size + 34, y + size + 5), 9, (255, 255, 255, 38))
    for i in range(-4, 2):
        colour = tuple(round(v * 255) for v in accent) + (255,) if i == 0 else (255, 255, 255, 70)
        draw.rounded_rectangle((x + i * 29, y, x + i * 29 + size, y + size), 6, colour)
    return np.asarray(image, np.float32)


def main(kind, source_path, out_path, colour):
    source = open(source_path, encoding='utf-8').read()
    accent = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    picture = small_desktop(accent) if kind == 'minimize' else sample_window(accent)
    renderer = Renderer(source, picture, accent)
    behind = backdrop(accent, dock=kind == 'minimize')

    count, frames = FRAMES[kind], []
    for i in range(count):
        if kind == 'animations':
            renderer.draw(SIZE, i / (count - 1))
        elif kind == 'minimize':    # goes, rests a moment and comes back
            half = count // 2
            going = i < half
            renderer.uniform('uOpening', 0.0 if going else 1.0)
            renderer.draw(SIZE, 1 - i / (half - 3) if i < half - 2 else 0.0 if going else (i - half) / (half - 1))
        else:
            renderer.draw(SIZE, 1.0, 2 + i * FRAME_MS[kind] / 1000)
        pixels = renderer.pixels(SIZE)
        mixed = pixels[..., :3] + behind * (1 - pixels[..., 3:] / 255)
        frames.append(Image.fromarray(mixed.clip(0, 255).astype(np.uint8)))

    warnings = []
    if kind != 'screens':
        # The last frame has to be the untouched window, or it would jump at the end.
        if np.abs(pixels - np.asarray(picture, np.float32)).mean() > 3:
            warnings.append('jump')
        renderer.draw(SIZE, 0.0)
        if renderer.pixels(SIZE)[..., 3].mean() > 20:
            warnings.append('start')
    renderer.draw(FULL_SIZE, 0.5, 3.0)  # the first draw also compiles, so it is not measured
    start = time.perf_counter()
    for i in range(3):
        renderer.draw(FULL_SIZE, 0.4 + i / 10, 3.0 + i)
    ms = (time.perf_counter() - start) / 3 * 1000
    if ms > TOO_SLOW_MS:
        raise ShaderError(f'هالكود تقيل كتير على كرت الشاشة ({ms:.0f} ms للصورة الوحدة).')
    if ms > SLOW_MS:
        warnings.append('slow')
    frames[0].save(out_path, save_all=True, append_images=frames[1:], duration=FRAME_MS[kind], loop=0, quality=82)
    return {'ok': True, 'ms': round(ms, 1), 'warnings': warnings}


if __name__ == '__main__':
    try:
        print(json.dumps(main(*sys.argv[1:])))
    except ShaderError as error:
        print(json.dumps({'ok': False, 'error': str(error)}))
