"""What people use most to customise Linux, with one button to install or to open its page."""
import json

from gi.repository import Adw, Gio, Gtk

from . import packages, paths
from .widgets import in_background


class DiscoverPage(Gtk.Box):
    def __init__(self, window):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.window = window
        self._sections = json.loads((paths.BUILTIN / 'discover.json').read_text())
        self._packages, self._extensions = {}, set()

        self._names = Gtk.DropDown(model=Gtk.StringList.new([section['title'] for section in self._sections]), valign=Gtk.Align.CENTER)
        self._names.connect('notify::selected', lambda *_: self._show())
        self._help = Gtk.Label(xalign=0, hexpand=True, wrap=True, css_classes=['dim-label'])
        bar = Gtk.Box(spacing=14, margin_start=22, margin_end=22, margin_top=14, margin_bottom=6)
        bar.append(self._names)
        bar.append(self._help)
        self.append(bar)
        self._place = Adw.Bin(vexpand=True)
        self.append(self._place)
        self._show()
        self._look_around()

    def show_section(self, name):
        self._names.set_selected([section['name'] for section in self._sections].index(name))

    def _look_around(self):
        """What is installed, and how large the rest is."""
        wanted = [thing['apt'] for section in self._sections for thing in section['things'] if 'apt' in thing]

        def ready(answer):
            self._packages, self._extensions = answer
            self._show()
        in_background(lambda: (packages.available(wanted), packages.extensions()), ready)

    def _show(self):
        section = self._sections[self._names.get_selected()]
        self._help.set_label(section['help'])
        page, box = Adw.PreferencesPage(), Adw.PreferencesGroup()
        page.add(box)
        for thing in section['things']:
            box.add(self._row(thing, section))
        self._place.set_child(page)

    def _row(self, thing, section):
        row = Adw.ActionRow(title=thing['title'], subtitle=thing['note'], use_markup=False)
        row.add_prefix(Gtk.Image(icon_name=section['icon']))
        if 'stars' in thing:
            row.add_suffix(Gtk.Label(label=f'★ {thing["stars"] / 1000:.1f} ألف', css_classes=['dim-label', 'numeric'], tooltip_text='نجوم GitHub، كانون الأول 2026'))
        size, here = self._packages.get(thing.get('apt'), (None, False))
        if here or thing.get('uuid') in self._extensions:
            row.add_suffix(Gtk.Label(label='✓ عندك', css_classes=['studio-badge'], valign=Gtk.Align.CENTER))
        elif size is not None:
            row.add_suffix(self._button(f'ركّب · {max(size, 0.1):.1f} ميغا', lambda button: self._install(thing, section, button)))
        elif 'uuid' in thing:
            row.add_suffix(self._button('ركّب', lambda button: self._install_extension(thing, button)))
        page = Gtk.Button(icon_name='web-browser-symbolic', valign=Gtk.Align.CENTER, css_classes=['flat'], tooltip_text='افتح صفحته')
        page.connect('clicked', lambda *_: Gtk.UriLauncher.new(thing['page']).launch(self.window, None, None))
        row.add_suffix(page)
        return row

    def _button(self, label, action):
        button = Gtk.Button(label=label, valign=Gtk.Align.CENTER)
        button.connect('clicked', action)
        return button

    def _install(self, thing, section, button):
        button.set_sensitive(False)
        self.window.toast(f'عم ركّب {thing["title"]}…')
        process = Gio.Subprocess.new(packages.install_command(thing['apt']), Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_MERGE)

        def finished(process, result):
            _, output, _ = process.communicate_utf8_finish(result)
            button.set_sensitive(True)
            if process.get_exit_status() == 0:
                self.window.toast(f'تركّب {thing["title"]}. {section["help"]}')
                self.window.refresh(section['name'])
                self._look_around()
            elif process.get_exit_status() in (126, 127):
                self.window.toast('انلغت، وما تركّب شي')
            else:
                self.window.problem((output or '').strip()[-400:])
        process.communicate_utf8_async(None, None, finished)

    def _install_extension(self, thing, button):
        button.set_sensitive(False)

        def done(problem):
            button.set_sensitive(True)
            if problem:
                self.window.problem(problem)
            else:
                self.window.toast(f'تركّبت {thing["title"]}')
                self._look_around()
        packages.install_extension(thing['uuid'], done)
