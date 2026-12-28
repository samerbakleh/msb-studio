"""The studio window: a sidebar with every kind of thing, and one page for each."""
import shutil
import sys

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

from . import importers, paths  # noqa: E402
from .editors import AskText, CodeDialog  # noqa: E402
from .gallery import PAGES, Gallery  # noqa: E402
from .settings_pages import EXTRA_PAGES  # noqa: E402
from .motion_page import MotionGallery  # noqa: E402
from .wallpaper_page import WallpaperGallery  # noqa: E402
from .widgets import accent_in_use, in_background  # noqa: E402

CSS = '''
.studio-card { padding: 0; border-radius: 14px; background: alpha(currentColor, 0.05); outline: 2px solid transparent; transition: 140ms; }
.studio-card:hover { background: alpha(currentColor, 0.10); }
.studio-active { outline-color: ACCENT; }
.studio-broken { opacity: 0.55; }
.studio-picture { border-radius: 14px 14px 6px 6px; background: alpha(black, 0.25); }
.studio-foot { padding: 6px 12px; min-height: 34px; }
.studio-badge { margin: 8px; padding: 2px 10px; border-radius: 99px; font-size: 0.8em; font-weight: bold; color: #0b0e13; background: ACCENT; }
.studio-mine { font-size: 0.75em; padding: 1px 7px; border-radius: 99px; color: ACCENT; background: alpha(ACCENT, 0.15); }
.studio-gauge { padding: 14px 6px; border-radius: 14px; background: alpha(currentColor, 0.05); }
.studio-chip { font-family: monospace; padding: 2px 10px; min-height: 24px; border-radius: 99px; }
.studio-drop { background: alpha(ACCENT, 0.18); border: 3px dashed ACCENT; border-radius: 18px; margin: 18px; font-size: 1.6em; font-weight: bold; }
.studio-brand { font-family: "JetBrainsMono Nerd Font", monospace; font-weight: 800; color: ACCENT; }
'''


class StudioWindow(Adw.ApplicationWindow):
    def __init__(self, app, start='looks'):
        super().__init__(application=app, title='MSB Studio', default_width=1180, default_height=780)
        self.search_text = ''
        self.pages = {}

        self.sidebar = Gtk.ListBox(css_classes=['navigation-sidebar'])
        self.sidebar.connect('row-selected', lambda _, row: row and self.open(row.name))
        for name, (title, icon, _) in {**PAGES, **EXTRA_PAGES}.items():
            self.sidebar.append(self._sidebar_row(name, title, icon))
        self.sidebar.set_header_func(self._sidebar_header)
        side = Adw.ToolbarView(content=Gtk.ScrolledWindow(child=self.sidebar, vexpand=True))
        side_bar = Adw.HeaderBar(title_widget=Gtk.Label(label='> MSB Studio_', css_classes=['studio-brand']))
        side.add_top_bar(side_bar)

        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=140)
        self.search = Gtk.SearchEntry(placeholder_text='دوّر هون', width_request=200)
        self.search.connect('search-changed', self._search)
        self.search.connect('activate', self._search_web)
        self.heading = Gtk.Label(css_classes=['title-3'], ellipsize=Pango.EllipsizeMode.END)
        header = Adw.HeaderBar(title_widget=self.heading)
        header.pack_start(self._import_button())
        header.pack_end(self.search)
        self.banner = Adw.Banner(title='سجّل خروج وادخل من جديد لتشتغل حركات النوافذ والبار')
        content = Adw.ToolbarView(content=self.stack)
        content.add_top_bar(header)
        content.add_top_bar(self.banner)

        self.drop_hint = Gtk.Label(label='اتركه هون وأنا بعرف شو نوعه', css_classes=['studio-drop'], visible=False, can_target=False)
        overlay = Gtk.Overlay(child=content)
        overlay.add_overlay(self.drop_hint)
        split = Adw.NavigationSplitView(sidebar=Adw.NavigationPage(child=side, title='MSB Studio'), content=Adw.NavigationPage(child=overlay, title='المكتبة'),
                                        min_sidebar_width=215, max_sidebar_width=250)
        self.toasts = Adw.ToastOverlay(child=split)
        self.set_content(self.toasts)
        self._accept_drops()
        self._watch_shell()
        self._paint()
        self.select(start)

    # ---- navigation ----

    def _sidebar_row(self, name, title, icon):
        box = Gtk.Box(spacing=12, margin_top=4, margin_bottom=4)
        box.append(Gtk.Image(icon_name=icon))
        box.append(Gtk.Label(label=title, xalign=0, ellipsize=Pango.EllipsizeMode.END))
        row = Gtk.ListBoxRow(child=box)
        row.name = name
        return row

    def _sidebar_header(self, row, _before):
        if row.name == next(iter(EXTRA_PAGES)) and not row.get_header():
            row.set_header(Gtk.Separator(margin_top=6, margin_bottom=6))

    def select(self, name):
        for i, known in enumerate({**PAGES, **EXTRA_PAGES}):
            if known == name:
                row = self.sidebar.get_row_at_index(i)
                self.sidebar.select_row(row)
                row.grab_focus()    # so Enter does not jump back to the previous page

    def open(self, name):
        if name not in self.pages:
            gallery = {'wallpapers': WallpaperGallery, 'animations': MotionGallery}.get(name, Gallery)
            self.pages[name] = gallery(self, name) if name in PAGES else EXTRA_PAGES[name][2](self)
            self.stack.add_named(self.pages[name], name)
        self.stack.set_visible_child_name(name)
        self.heading.set_label({**PAGES, **EXTRA_PAGES}[name][0])
        self.search.set_visible(name in PAGES)
        self.search.set_text('')
        if name in PAGES:
            self.pages[name].load()

    def _search(self, entry):
        self.search_text = entry.get_text()
        page = self.stack.get_visible_child()
        if isinstance(page, Gallery):
            page.flow.invalidate_filter()

    def _search_web(self, entry):
        page = self.stack.get_visible_child()
        if isinstance(page, WallpaperGallery):
            page.search_web(entry.get_text())

    def discover(self, section):
        self.select('discover')
        self.pages['discover'].show_section(section)

    def refresh(self, name):
        """Something new was installed for this page."""
        if isinstance(self.pages.get(name), Gallery):
            self.pages[name].reload()

    # ---- doing things ----

    def run(self, work, message, after=None):
        """Runs work() and offers to take it back."""
        def done(undo):
            self._paint()
            for page in self.pages.values():
                if isinstance(page, Gallery):
                    page.mark()
            toast = Adw.Toast(title=message, button_label='تراجع', timeout=6)
            toast.connect('button-clicked', lambda *_: in_background(undo.run, lambda _: self._after_undo(), self.problem))
            self.toasts.add_toast(toast)
            if after:
                after()
        in_background(work, done, self.problem)

    def _after_undo(self):
        self._paint()
        for page in self.pages.values():
            if isinstance(page, Gallery):
                page.mark()
        self.toast('رجعت متل ما كانت')

    def toast(self, text):
        self.toasts.add_toast(Adw.Toast(title=GLib.markup_escape_text(text)))

    def problem(self, error):
        dialog = Adw.AlertDialog(heading='ما زبطت', body=str(error))
        dialog.add_response('ok', 'تمام')
        dialog.present(self)

    def added(self, items):
        """Shows new things on their page."""
        kinds = list(dict.fromkeys('animations' if item.kind in ('minimize', 'motions') else item.kind for item in items))
        for kind in kinds:
            if kind in self.pages:
                self.pages[kind].reload()
        self.select(kinds[0])
        warnings = {word for item in items for word in item.data.get('warnings', [])}
        text = f'انضاف: {items[0].title}' if len(items) == 1 else f'انضافوا {len(items)} أشياء'
        if 'slow' in warnings:
            text += '. تقيل شوي على الكرت'
        if 'jump' in warnings:
            text += '. ممكن تنط شوي بآخرها'
        self.toast(text)

    # ---- importing ----

    def _import_button(self):
        menu = Gio.Menu()
        for label, action, function in (('ملف من جهازك', 'import-file', self._import_file), ('رابط', 'import-link', self._import_link),
                                        ('كود حركة', 'import-code', lambda: CodeDialog(self).present(self))):
            entry = Gio.SimpleAction.new(action, None)
            entry.connect('activate', lambda *_, function=function: function())
            self.add_action(entry)
            menu.append(label, f'win.{action}')
        return Gtk.MenuButton(label='استورد', menu_model=menu, tooltip_text='أو اسحب أي ملف على النافذة')

    def _import_file(self):
        def chosen(dialog, result):
            try:
                files = dialog.open_multiple_finish(result)
            except GLib.Error:  # the user closed the window
                return
            self.import_files([file.get_path() for file in files])
        Gtk.FileDialog(title='اختار ملف أو أكتر').open_multiple(self, None, chosen)

    def _import_link(self):
        AskText('استورد من رابط', 'رابط ملف مباشر، أو صفحة مشروع GitHub، أو صفحة حركة من gl-transitions.com.', 'https://', 'نزّل وضيف',
                lambda link: self._import(lambda: importers.from_link(link))).present(self)

    def import_files(self, files):
        self._import(lambda: [item for file in files for item in importers.from_path(file)])

    def _import(self, work):
        self.toast('عم أفحصه…')
        in_background(work, self.added, self.problem)

    def _accept_drops(self):
        target = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        target.connect('enter', lambda *_: self.drop_hint.set_visible(True) or Gdk.DragAction.COPY)
        target.connect('leave', lambda *_: self.drop_hint.set_visible(False))

        def dropped(_target, files, _x, _y):
            self.drop_hint.set_visible(False)
            self.import_files([file.get_path() for file in files.get_files() if file.get_path()])
            return True
        target.connect('drop', dropped)
        self.add_controller(target)

    # ---- looks of the studio itself ----

    def _paint(self):
        """The studio wears the current theme's colour."""
        provider = Gtk.CssProvider()
        provider.load_from_string(CSS.replace('ACCENT', accent_in_use()))
        display = self.get_display()
        if getattr(self, '_provider', None):
            Gtk.StyleContext.remove_provider_for_display(display, self._provider)
        Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self._provider = provider

    def _watch_shell(self):
        """The bar and the window effects live in the shell, which only loads them at login."""
        def answered(bus, result):
            try:
                info = bus.call_finish(result).unpack()[0]
            except GLib.Error:
                info = {}
            self.banner.set_revealed(info.get('state') != 1)
        Gio.bus_get_sync(Gio.BusType.SESSION).call('org.gnome.Shell.Extensions', '/org/gnome/Shell/Extensions', 'org.gnome.Shell.Extensions', 'GetExtensionInfo',
                                                   GLib.Variant('(s)', ('msb-studio@local',)), None, Gio.DBusCallFlags.NONE, 3000, None, answered)


class Studio(Adw.Application):
    def __init__(self):
        super().__init__(application_id='org.msb.Studio', flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)

    def do_command_line(self, command_line):
        """msb-studio [--page NAME] [FILES...]"""
        arguments = command_line.get_arguments()[1:]
        page = arguments[1] if arguments[:1] == ['--page'] and len(arguments) > 1 else None
        files = [] if page else arguments
        window = self.get_active_window()
        if not window:
            shutil.rmtree(paths.CACHE / 'drafts', ignore_errors=True)  # pictures from old editing
            Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
            window = StudioWindow(self, page if page in {**PAGES, **EXTRA_PAGES} else 'looks')
        elif page:
            window.select(page)
        window.present()
        if files:
            window.import_files([command_line.create_file_for_arg(file).get_path() for file in files])
        return 0


def main():
    GLib.set_application_name('MSB Studio')
    return Studio().run(sys.argv)
