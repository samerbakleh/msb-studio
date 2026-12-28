"""Installs well-known extras from the system's own packages and from extensions.gnome.org."""
import json
import re
import shutil
import subprocess

from gi.repository import Gio, GLib

from . import paths

SHELL = ('org.gnome.Shell.Extensions', '/org/gnome/Shell/Extensions', 'org.gnome.Shell.Extensions')


def available(names):
    """{package: (size in MB, installed)} for the packages that this system offers. Empty where there is no apt."""
    if not shutil.which('apt-cache'):
        return {}
    text = subprocess.run(['apt-cache', 'show', '--no-all-versions', *names], capture_output=True, text=True).stdout
    state = subprocess.run(['dpkg-query', '-W', '-f', '${Package} ${db:Status-Status}\n', *names], capture_output=True, text=True).stdout
    installed = {line.split()[0] for line in state.splitlines() if line.endswith(' installed')}
    found = {}
    for block in text.split('\n\n'):
        fields = dict(re.findall(r'^(Package|Size): (.+)$', block, re.M))
        if 'Package' in fields and 'Size' in fields:
            found[fields['Package']] = (int(fields['Size']) / 1e6, fields['Package'] in installed)
    return found


def install_command(package):
    """pkexec shows the system's own password window."""
    if not re.fullmatch(r'[a-z0-9][a-z0-9+.-]+', package):
        raise ValueError(package)
    return ['pkexec', 'apt-get', 'install', '--yes', package]


def extensions():
    """The uuids of the extensions that are here already."""
    try:
        answer = Gio.bus_get_sync(Gio.BusType.SESSION).call_sync(*SHELL, 'ListExtensions', None, None, Gio.DBusCallFlags.NONE, 3000, None)
        return set(answer.unpack()[0])
    except GLib.Error:
        return set()


def needs_login():
    """The shell loads the extension at login. After an update the old one still runs, and does not know the new effects."""
    folder = paths.DATA / 'gnome-shell/extensions/msb-studio@local'
    try:
        installed = json.loads((folder / 'metadata.json').read_text())
        answer = Gio.bus_get_sync(Gio.BusType.SESSION).call_sync(*SHELL, 'GetExtensionInfo', GLib.Variant('(s)', (folder.name,)), None,
                                                                 Gio.DBusCallFlags.NONE, 3000, None)
        running = answer.unpack()[0]
    except (GLib.Error, OSError, ValueError):
        return False    # no shell to ask
    return running.get('version-name') != installed.get('version-name')


def install_extension(uuid, done):
    """The shell asks the user, downloads it and refuses versions that do not fit. done(problem or '')."""
    def answered(bus, result):
        try:
            answer = bus.call_finish(result).unpack()[0]
            done('' if answer == 'successful' else 'انلغت، وما تركّب شي')
        except GLib.Error as error:
            done('إصدار GNOME عندك مو مدعوم من هالإضافة، أو ما قدر يوصل للموقع.\n' + error.message)
    Gio.bus_get_sync(Gio.BusType.SESSION).call(*SHELL, 'InstallRemoteExtension', GLib.Variant('(s)', (uuid,)), None, Gio.DBusCallFlags.NONE,
                                               300_000, None, answered)
