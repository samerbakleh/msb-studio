"""The wallpaper page: the user's pictures, drawings in the colours of a theme, and a search on the web."""
from gi.repository import Adw, Gio, Gtk

from . import apply, library, web
from .desktop import DECK, read_string
from .gallery import Gallery
from .widgets import Card, accent_in_use, in_background

SOURCES = (('mine', 'خلفياتي'), ('drawn', 'رسومات'), ('web', 'من النت'))


class WallpaperGallery(Gallery):
    def __init__(self, window, kind):
        super().__init__(window, kind)
        self._words, self._page, self._asked = '', 1, 0
        self.source = 'mine' if library.items('wallpapers') else 'drawn'

        self._sources = Adw.ToggleGroup(valign=Gtk.Align.CENTER)
        for name, label in SOURCES:
            self._sources.add(Adw.Toggle(name=name, label=label))
        self._sources.set_active_name(self.source)
        self._sources.connect('notify::active-name', lambda *_: self.show_source(self._sources.get_active_name()))

        self._themes = library.items('themes')
        names = [theme.name for theme in self._themes]
        used = read_string(DECK + 'theme', 'msb')
        self._colours = Gtk.DropDown(model=Gtk.StringList.new([theme.title for theme in self._themes]), valign=Gtk.Align.CENTER,
                                     selected=names.index(used) if used in names else 0, tooltip_text='بألوان أي ثيم؟')
        self._colours.connect('notify::selected', lambda *_: self.reload())

        self._topics = Gtk.DropDown(model=Gtk.StringList.new(list(web.TOPICS.values())), valign=Gtk.Align.CENTER, tooltip_text='موضوع')
        self._topics.connect('notify::selected', lambda *_: self.search_web(list(web.TOPICS)[self._topics.get_selected()]))
        self._match = Gtk.ToggleButton(label='بلون الثيم', valign=Gtk.Align.CENTER, tooltip_text='بس الصور القريبة من لون ثيمك')
        self._match.connect('toggled', lambda *_: self.search_web(self._words))

        row = Gtk.Box(spacing=10, margin_start=22, margin_end=22, margin_top=4, margin_bottom=4)
        for widget in (self._sources, self._colours, self._topics, self._match):
            row.append(widget)
        self.insert_child_after(row, self.get_first_child())

        self._status = Gtk.Label(css_classes=['dim-label'], wrap=True, margin_top=30, visible=False)
        self.insert_child_after(self._status, row)
        self._more = Gtk.Button(label='هات كمان', halign=Gtk.Align.CENTER, margin_top=6, margin_bottom=12, css_classes=['pill'])
        self._more.connect('clicked', lambda *_: self._ask(self._page + 1))
        self.append(self._more)
        self._arrange()

    def _arrange(self, more=False):
        self._colours.set_visible(self.source == 'drawn')
        self._topics.set_visible(self.source == 'web')
        self._match.set_visible(self.source == 'web')
        self._more.set_visible(self.source == 'web' and more)
        self._status.set_visible(False)

    def show_source(self, source):
        self.source = source
        self._sources.set_active_name(source)
        self._arrange()
        self.reload()

    def items(self):
        return library.drawings(self._themes[self._colours.get_selected()]) if self.source == 'drawn' else library.items('wallpapers')

    def reload(self):
        if self.source == 'web':
            self._ask(1)
        else:
            super().reload()

    def _matches(self, card):
        return self.source == 'web' or super()._matches(card)

    def _menu(self, item):
        if 'page' not in item.data:
            return super()._menu(item)
        entry = Gio.SimpleAction.new(f'page-{item.name}', None)
        entry.connect('activate', lambda *_: Gtk.UriLauncher.new(item.data['page']).launch(self.window, None, None))
        self.window.add_action(entry)
        menu = Gio.Menu()
        menu.append('افتح صفحتها وشوف صاحبها', f'win.page-{item.name}')
        return menu

    # ---- the web ----

    def search_web(self, words):
        self._words = words
        if self.source == 'web':
            self._ask(1)
        elif words:
            self.show_source('web')

    def _ask(self, page):
        """A slow answer to an older question is thrown away."""
        self._asked += 1
        number, words, colour = self._asked, self._words, accent_in_use() if self._match.get_active() else ''
        if page == 1:
            self.flow.remove_all()
            self.cards = []
        self._arrange()
        self._say('عم دوّر…')

        def answered(answer):
            if number != self._asked or self.source != 'web':
                return
            found, more = answer
            self._page = page
            self._arrange(more)
            accent = accent_in_use()
            for item in found:
                card = Card(item, self._menu(item))
                self.cards.append(card)
                self.flow.append(card)
                card.load(accent)
            self.mark()
            if not self.cards:
                self._say('ما لقيت شي. جرّب كلمة إنكليزية تانية.')

        def failed(error):
            if number == self._asked:
                self._say(str(error))
        in_background(lambda: web.search(words, page, colour), answered, failed)

    def _say(self, text):
        self._status.set_label(text)
        self._status.set_visible(True)

    def mark(self):
        super().mark()
        name = apply.in_use('wallpapers')
        for card in self.cards:
            card.set_active(card.item.name == name)
