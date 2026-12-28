"""Small building blocks shared by the pages: workers, cards and setting rows."""
from concurrent.futures import ThreadPoolExecutor

from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango
from PIL import Image

from . import library, paths, previews
from .desktop import DECK, read_string

CARD_WIDTH, CARD_HEIGHT = 264, 165
STILL_FRAME = 0.42      # how far into an animation its still picture is taken

_workers = ThreadPoolExecutor(3)
_urgent = ThreadPoolExecutor(2)     # for what the user is waiting for, so it never queues behind the cards


def in_background(work, done=None, failed=None, urgent=True):
    """Runs work() in a thread, then done(result) or failed(error) in the window's thread."""
    def in_window(function, value):
        def call():
            function(value)
            return False    # once is enough
        GLib.idle_add(call)

    def run():
        try:
            result = work()
        except Exception as error:  # every problem is shown to the user, none may stop the worker
            in_window(failed or (lambda problem: print('studio:', problem)), error)
        else:
            if done:
                in_window(done, result)
    return (_urgent if urgent else _workers).submit(run)


def texture(image):
    image = image.convert('RGB')
    return Gdk.MemoryTexture.new(image.width, image.height, Gdk.MemoryFormat.R8G8B8, GLib.Bytes.new(image.tobytes()), image.width * 3)


def load_still(path, frame=None):
    with Image.open(path) as image:
        if getattr(image, 'n_frames', 1) > 1:
            image.seek(min(frame, image.n_frames - 1) if frame else int((image.n_frames - 1) * STILL_FRAME))
        return texture(image)


def load_frames(path):
    with Image.open(path) as image:
        frames = []
        for i in range(image.n_frames):
            image.seek(i)
            frames.append(texture(image))
        return frames, image.info.get('duration', 50)


def accent_in_use():
    theme = library.get('themes', read_string(DECK + 'theme', 'msb'))
    return theme.data['accent'] if theme else '#38B4C5'


class Card(Gtk.FlowBoxChild):
    """One thing in the library. Moving pictures play while the pointer is on them."""

    def __init__(self, item, menu=None):
        super().__init__(css_classes=['studio-card'], halign=Gtk.Align.CENTER, valign=Gtk.Align.START)
        self.item, self._frames, self._player, self._path = item, None, 0, None
        # A boot screen is shown whole, because its text starts right at the edge.
        fit = Gtk.ContentFit.FILL if item.kind == 'grub' else Gtk.ContentFit.COVER
        self.picture = Gtk.Picture(content_fit=fit, width_request=CARD_WIDTH, height_request=CARD_HEIGHT,
                                   css_classes=['studio-picture'], can_shrink=True, overflow=Gtk.Overflow.HIDDEN)
        self.spinner = Adw.Spinner(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, width_request=28, height_request=28)
        self.badge = Gtk.Label(label='✓ شغّال', css_classes=['studio-badge'], halign=Gtk.Align.START, valign=Gtk.Align.START, visible=False)
        # The clamp stops large pictures from making wide cards.
        overlay = Gtk.Overlay(child=Adw.Clamp(child=self.picture, maximum_size=CARD_WIDTH, tightening_threshold=CARD_WIDTH))
        for child in (self.spinner, self.badge):
            overlay.add_overlay(child)
        title = Gtk.Label(label=item.title, ellipsize=Pango.EllipsizeMode.END, xalign=0, hexpand=True, max_width_chars=18, tooltip_text=item.title)
        foot = Gtk.Box(spacing=4, css_classes=['studio-foot'])
        foot.append(title)
        if not item.builtin and item.kind != 'wallpapers':
            foot.append(Gtk.Label(label='إلك', css_classes=['studio-mine'], valign=Gtk.Align.CENTER))
        if menu:
            foot.append(Gtk.MenuButton(icon_name='view-more-symbolic', menu_model=menu, css_classes=['flat', 'circular'], tooltip_text='خيارات'))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.append(overlay)
        box.append(foot)
        self.set_child(box)
        self.update_property([Gtk.AccessibleProperty.LABEL], [item.title])

        if item.kind in previews.MOVING:
            pointer = Gtk.EventControllerMotion()
            pointer.connect('enter', lambda *_: self._play())
            pointer.connect('leave', lambda *_: self._stop())
            overlay.add_controller(pointer)
        self.connect('unrealize', lambda *_: self._stop())

    def load(self, accent):
        in_background(lambda: self._prepare(accent), self._show, self._failed, urgent=False)

    def _prepare(self, accent):
        path = previews.picture_for(self.item, accent)
        # In the middle of a flight to the dock there is no window to see.
        return path, load_still(path, frame=7 if self.item.kind in ('minimize', 'motions') else None)

    def _show(self, result):
        self._path, still = result
        self.picture.set_paintable(still)
        self._still = still
        self.spinner.set_visible(False)

    def _failed(self, error):
        self.spinner.set_visible(False)
        self.set_tooltip_text(f'المعاينة ما طلعت: {error}')
        self.add_css_class('studio-broken')

    def _play(self):
        if not self._path or self._player:
            return
        frames, duration = load_frames(self._path)
        hold = 8 if self.item.kind != 'screens' else 0  # rest a moment on the finished window
        order, step = frames + [frames[-1]] * hold, [0]

        def tick():
            self.picture.set_paintable(order[step[0] % len(order)])
            step[0] += 1
            return True
        self._player = GLib.timeout_add(duration, tick)

    def _stop(self):
        if self._player:
            GLib.source_remove(self._player)
            self._player = 0
            self.picture.set_paintable(self._still)

    def set_active(self, active):
        self.badge.set_visible(active)
        (self.add_css_class if active else self.remove_css_class)('studio-active')


# ---- rows for settings ----

def deck_settings():
    folder = paths.DATA / 'gnome-shell/extensions/msb-studio@local/schemas'
    source = Gio.SettingsSchemaSource.new_from_directory(str(folder), Gio.SettingsSchemaSource.get_default(), False)
    return Gio.Settings.new_full(source.lookup('org.gnome.shell.extensions.msb-studio', False), None, None)


def settings_for(schema):
    known = Gio.SettingsSchemaSource.get_default().lookup(schema, True)
    return Gio.Settings.new(schema) if known else None


def group(page, title, description=''):
    box = Adw.PreferencesGroup(title=title, description=description)
    page.add(box)
    return box


def switch_row(box, settings, key, title, subtitle=''):
    row = Adw.SwitchRow(title=title, subtitle=subtitle)
    settings.bind(key, row, 'active', Gio.SettingsBindFlags.DEFAULT)
    box.add(row)
    return row


def number_row(box, settings, key, title, lower, upper, step, digits=0):
    row = Adw.SpinRow(title=title, digits=digits, adjustment=Gtk.Adjustment(lower=lower, upper=upper, step_increment=step))
    settings.bind(key, row, 'value', Gio.SettingsBindFlags.DEFAULT)
    box.add(row)
    return row


def choice_row(box, settings, key, title, choices):
    """choices is {value: title}."""
    values = list(choices)
    row = Adw.ComboRow(title=title, model=Gtk.StringList.new(list(choices.values())))

    def load(*_):
        value = settings.get_string(key)
        if value in values:
            row.set_selected(values.index(value))
    load()
    settings.connect(f'changed::{key}', load)
    row.connect('notify::selected', lambda *_: settings.set_string(key, values[row.get_selected()]))
    box.add(row)
    return row


def button_row(box, title, subtitle, label, on_click):
    row = Adw.ActionRow(title=title, subtitle=subtitle)
    button = Gtk.Button(label=label, valign=Gtk.Align.CENTER)
    button.connect('clicked', lambda *_: on_click())
    row.add_suffix(button)
    row.set_activatable_widget(button)
    box.add(row)
    return row
