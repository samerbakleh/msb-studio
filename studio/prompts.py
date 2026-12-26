"""Terminal prompts written as friendly templates, for example:  <accent><bold>{dir}</> <status>❯</>

A template is only text. It can never run a command, even when it comes from the web.
"""
import html
import re

from . import paths

STYLES = {'accent': '36', 'green': '32', 'red': '31', 'blue': '34', 'yellow': '33', 'purple': '35', 'dim': '90', 'bold': '1', '/': '0'}
PLACES = {'user': r'\u', 'host': r'\h', 'dir': r'\w', 'folder': r'\W', 'time': r'\A',
          'git': '${__ui_git_text}', 'error': '${__ui_error_text}', 'symbol': '${__ui_symbol}'}
SAMPLE = {'user': 'root', 'host': 'msb', 'dir': '~/projects', 'folder': 'projects', 'time': '13:37',
          'git': ' on \ue0a0 main', 'error': ' ✗ 1', 'symbol': '$'}
TOKENS = re.compile(r'(<(?:%s|status)>|\{(?:%s)\})' % ('|'.join(STYLES), '|'.join(PLACES)))


def to_bash(template):
    parts = []
    for part in TOKENS.split(template):
        if part == '<status>':
            parts.append(r'\[\e[${__ui_status_colour}m\]')
        elif TOKENS.fullmatch(part):
            key = part[1:-1]
            parts.append(PLACES[key] if part[0] == '{' else rf'\[\e[{STYLES[key]}m\]')
        else:
            # Without these characters bash has nothing to expand.
            parts.append(re.sub(r'[\\$`!]', '', part).replace('\n', r'\n'))
    return ''.join(parts) + r'\[\e[0m\]'


def to_markup(template, colours):
    """The same prompt for a preview, as lines of (text, colour, bold)."""
    lines, colour, bold = [[]], None, False
    for part in TOKENS.split(template):
        if part == '</>':
            colour, bold = None, False
        elif part == '<bold>':
            bold = True
        elif TOKENS.fullmatch(part) and part[0] == '<':
            colour = colours.get(part[1:-1], colour)
        else:
            text = SAMPLE[part[1:-1]] if TOKENS.fullmatch(part) else part
            for i, piece in enumerate(text.split('\n')):
                if i:
                    lines.append([])
                if piece:
                    lines[-1].append((html.escape(piece), colour, bold))
    return lines


def install(template):
    paths.PROMPT_FILE.parent.mkdir(parents=True, exist_ok=True)
    paths.PROMPT_FILE.write_text(to_bash(template))
