"""Reads and changes desktop settings. Every change can be taken back."""
import subprocess

DECK = '/org/gnome/shell/extensions/msb-studio/'
INTERFACE = '/org/gnome/desktop/interface/'
BACKGROUND = '/org/gnome/desktop/background/'
NOTIFICATIONS = '/org/gnome/desktop/notifications/'
DOCK = '/org/gnome/shell/extensions/dash-to-dock/'
PTYXIS = '/org/gnome/Ptyxis/'


def _dconf(*arguments, text=None):
    result = subprocess.run(['dconf', *arguments], input=text, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return result.stdout.strip()


def read(path):
    """The value as GVariant text, or '' when the default is in use."""
    return _dconf('read', path)


def read_string(path, default=''):
    return read(path).strip("'") or default


def write(values):
    """values is {path: GVariant text, or '' for the default}. Returns the old values, ready to write back."""
    old = {path: read(path) for path in values}
    changed = {path: value for path, value in values.items() if value != old[path]}
    groups = {}
    for path, value in changed.items():
        if value:
            folder, key = path.rsplit('/', 1)
            groups.setdefault(folder.strip('/'), []).append(f'{key}={value}')
        else:
            _dconf('reset', path)
    if groups:
        # One load is one change, so the desktop repaints once.
        _dconf('load', '/', text=''.join(f'[{folder}]\n' + '\n'.join(lines) + '\n\n' for folder, lines in groups.items()))
    return {path: old[path] for path in changed}


def quote(text):
    return "'" + str(text).replace('\\', '\\\\').replace("'", "\\'") + "'"


def ptyxis_profile():
    uuid = read_string(PTYXIS + 'default-profile-uuid')
    return f'{PTYXIS}Profiles/{uuid}/' if uuid else None
