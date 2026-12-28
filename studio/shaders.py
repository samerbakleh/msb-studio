"""The .glsl library format, and converters for the two formats that are common on the web.

A file starts with '// title: ...' lines, then optional functions, then '// main' and the body.
"""
import re

from .paths import BUILTIN

COMMON = (BUILTIN / 'common.glsl').read_text()
MAIN_MARK = '\n// main\n'

HEADER = '''#version 140
in vec4 _cogl_tex_coord[1];
out vec4 cogl_color_out;
#define cogl_tex_coord_in _cogl_tex_coord
'''


class ShaderError(Exception):
    """The code cannot be used. The message is shown to the user."""


def title_of(source, fallback):
    match = re.search(r'^// *title: *(.+)$', source, re.M)
    return match.group(1).strip()[:60] if match else fallback


def split(source):
    """Returns (functions, body)."""
    functions, mark, body = ('\n' + source).partition(MAIN_MARK)
    if not mark:
        raise ShaderError('الملف ما فيه سطر "// main".')
    return functions, body


def full_program(source):
    functions, body = split(source)
    return f'{HEADER}{COMMON}\n{functions}\nvoid main() {{\n{body}\n}}\n'


def convert(source, name):
    """Returns (kind, library source) for our own format, gl-transitions or Shadertoy."""
    if MAIN_MARK in '\n' + source:
        body = split(source)[1]
        return 'minimize' if 'spin(' in body else 'screens' if 'uTime' in body else 'animations', source
    if re.search(r'\bvec4\s+transition\s*\(', source):
        return 'animations', _from_gl_transition(source, name)
    if re.search(r'\bvoid\s+mainImage\s*\(', source):
        return 'screens', _from_shadertoy(source, name)
    raise ShaderError('ما عرفت نوع الكود. بدعم gl-transitions (فيه transition) وShadertoy (فيه mainImage).')


def _rename_clashes(source):
    """Our helper functions have common names, so a clash gets a new name in the imported code."""
    helpers = set(re.findall(r'^(?:float|vec2|vec4)\s+(\w+)\s*\(', COMMON, re.M))
    for helper in helpers:
        source = re.sub(rf'\b{helper}\b', f'their_{helper}', source)
    return source


def _credit(source):
    lines = re.findall(r'^\s*//\s*((?:author|license)\s*:.*)$', source, re.M | re.I)
    return ''.join(f'// {line.strip()}\n' for line in lines[:2])


def _from_gl_transition(source, name):
    constants = []

    def keep_default(match):
        kind, variable, default = match.group(1), match.group(2), match.group(3)
        if kind == 'sampler2D':
            raise ShaderError('هالحركة بدها صورة إضافية، وهاد مو مدعوم.')
        default = re.sub(r'^\s*=?\s*', '', default or '').strip().rstrip(';') or '0.5'
        if kind == 'int':
            default = str(int(float(default)))
        elif kind != 'bool' and '(' not in default:
            default = f'{kind}({default})'
        constants.append(f'const {kind} {variable} = {default};')
        return ''

    code = re.sub(r'^\s*uniform\s+(\w+)\s+(\w+)\s*(?:/\*.*?\*/)?\s*;[ \t]*(?://|/\*)?([^\n]*?)(?:\*/)?$', keep_default, source, flags=re.M)
    code = _rename_clashes(re.sub(r'^\s*precision\s.*$', '', code, flags=re.M))
    return f'''// title: {name}
{_credit(source)}#define progress uProgress
#define ratio (uSize.x / uSize.y)
{chr(10).join(constants)}
vec4 getFromColor(vec2 uv) {{ return vec4(0.0); }}
vec4 getToColor(vec2 uv) {{ return window(vec2(uv.x, 1.0 - uv.y)); }}
{code.strip()}
// main
vec2 uv = cogl_tex_coord_in[0].st;
vec4 c = transition(vec2(uv.x, 1.0 - uv.y));
cogl_color_out = vec4(min(c.rgb, vec3(c.a)), c.a);
'''


def _from_shadertoy(source, name):
    if re.search(r'\biChannel\d', source):
        raise ShaderError('هالكود بيعتمد على صور أو صوت من Shadertoy (iChannel)، وهاد مو مدعوم. جرّب واحد بدونهم.')
    code = _rename_clashes(re.sub(r'^\s*precision\s.*$', '', source, flags=re.M))
    return f'''// title: {name}
{_credit(source)}#define iTime uTime
#define iGlobalTime uTime
#define iResolution vec3(uSize, 1.0)
#define iMouse vec4(0.0)
#define iTimeDelta 0.033
#define iFrame int(uTime * 30.0)
#define iDate vec4(2026.0, 1.0, 1.0, uTime)
{code.strip()}
// main
vec2 uv = cogl_tex_coord_in[0].st;
vec4 c = vec4(0.0);
mainImage(c, vec2(uv.x, 1.0 - uv.y) * uSize);
cogl_color_out = vec4(clamp(c.rgb, 0.0, 1.0) * uProgress, uProgress);
'''
