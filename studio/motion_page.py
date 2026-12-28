"""The page for everything that moves: ready packs, single effects, and how the desktop feels."""
from gi.repository import Adw, Gio, Gtk

from . import apply, library, packages
from .gallery import Gallery
from .widgets import deck_settings, in_background

FEELINGS = {'system': 'عادية', 'mac': 'ناعمة متل الماك', 'quick': 'سريعة', 'bouncy': 'نابضة'}
OLD_SESSION = 'سجّل خروج ودخول مرة وحدة، لتشتغل الحركات الجديدة'
SWITCHES = (('wobbly', 'نوافذ جيلي', 'النافذة بتتمايل وأنت عم تسحبها'), ('dock-bounce', 'الأيقونة بتنط', 'أيقونة التطبيق بالشريط بتنط لحد ما يفتح'))
PREVIEWS = {'packs': 'preview-minimize', 'open': 'preview', 'close': 'preview-close', 'minimize': 'preview-minimize'}


def item_note(item):
    return str(item.data.get('note', ''))[:120] or None


class MotionGallery(Gallery):
    def __init__(self, window, kind):
        super().__init__(window, kind)
        settings = deck_settings()
        self._banner = Adw.Banner(title=OLD_SESSION)
        self.prepend(self._banner)
        in_background(packages.needs_login, self._banner.set_revealed)

        row = Gtk.Box(spacing=18, margin_start=22, margin_end=22, margin_top=2, margin_bottom=6)
        names = list(FEELINGS)
        feeling = Gtk.DropDown(model=Gtk.StringList.new(list(FEELINGS.values())), valign=Gtk.Align.CENTER)

        def load(*_):
            name = settings.get_string('motion')
            feeling.set_selected(names.index(name) if name in names else 0)
        load()
        settings.connect('changed::motion', load)
        feeling.connect('notify::selected', lambda *_: settings.set_string('motion', names[feeling.get_selected()]))
        row.append(self._labelled('حركة النظام', feeling, 'التكبير، مساحات العمل، القوائم، والنظرة العامة'))
        for key, title, help_text in SWITCHES:
            switch = Gtk.Switch(valign=Gtk.Align.CENTER)
            settings.bind(key, switch, 'active', Gio.SettingsBindFlags.DEFAULT)
            row.append(self._labelled(title, switch, help_text))

        self._named = Gtk.Box(spacing=10, hexpand=True, halign=Gtk.Align.END)
        for name, label, message in (('random', 'مفاجأة كل مرة', 'كل مرة حركة مختلفة'), ('none', 'بلا حركة', 'رجعت حركة النظام العادية')):
            button = Gtk.Button(label=label, valign=Gtk.Align.CENTER)
            button.connect('clicked', lambda _, name=name, message=message: self.window.run(lambda: apply.animation(name, self.target), message))
            self._named.append(button)
        row.append(self._named)
        self.insert_child_after(row, self._banner.get_next_sibling())
        self._settings = settings
        self._shown = None
        # A switch can make a pack fit, or not fit any more.
        for key in ('motion', *(key for key, _, _ in SWITCHES)):
            settings.connect(f'changed::{key}', lambda *_: self.mark())

    def _labelled(self, title, widget, help_text):
        box = Gtk.Box(spacing=8, tooltip_text=help_text)
        box.append(Gtk.Label(label=title))
        box.append(widget)
        return box

    def items(self):
        if self.target == 'packs':
            return sorted(library.items('motions'), key=lambda item: item.data.get('order', 99))
        found = library.items('minimize') + (library.items('animations') if self.target != 'minimize' else [])
        return sorted(found, key=lambda item: (item.builtin, not item.name.startswith('mac-')))

    def reload(self):
        self._shown = self.target
        self._named.set_visible(self.target != 'packs')
        super().reload()
        for card in self.cards:
            card.set_tooltip_text(item_note(card.item))

    def mark(self):
        if self._shown and self._shown != self.target:
            self.reload()
            return
        name = apply.in_use('motions' if self.target == 'packs' else 'animations', self.target)
        for card in self.cards:
            card.set_active(card.item.name == name)

    def _clicked(self, card):
        if self._banner.get_revealed():
            self.window.toast(OLD_SESSION)
        else:
            super()._clicked(card)

    def _after(self):
        apply.tell_shell(PREVIEWS[self.target])
