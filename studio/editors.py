"""Dialogs for making new things. Each one shows the result while it is being edited."""
from gi.repository import Adw, Gdk, GLib, Gtk

from . import art, grub, importers, library, previews
from .buttons import clean as clean_buttons
from .colours import theme_from_accent, to_hex
from .prompts import PLACES, STYLES
from .widgets import in_background, load_still

GLYPHS = {'always': 'ظاهر دايماً', 'hover': 'لما تقرّب الماوس', 'never': 'مخفي'}


class Editor(Adw.Dialog):
    """A picture on top, a form below, and a save button."""

    kind = ''
    delay = 250     # milliseconds of quiet before a redraw

    def __init__(self, window, title, start=None):
        super().__init__(title=title, content_width=560, content_height=720)
        self.window, self._timer, self._round = window, 0, 0
        save = Gtk.Button(label='احفظ', css_classes=['suggested-action'])
        save.connect('clicked', lambda *_: self._save())
        header = Adw.HeaderBar()
        header.pack_end(save)
        self.picture = Gtk.Picture(content_fit=Gtk.ContentFit.CONTAIN, height_request=250, css_classes=['studio-picture'], margin_top=6)
        self.form = Adw.PreferencesGroup()
        self.name = Adw.EntryRow(title='الاسم')
        self.form.add(self.name)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16, margin_start=18, margin_end=18, margin_bottom=18)
        self.spinner = Adw.Spinner(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, width_request=36, height_request=36)
        overlay = Gtk.Overlay(child=self.picture)
        overlay.add_overlay(self.spinner)
        box.append(overlay)
        box.append(self.form)
        view = Adw.ToolbarView(content=Gtk.ScrolledWindow(child=box, vexpand=True))
        view.add_top_bar(header)
        self.set_child(view)
        self.build(start or {})
        self.refresh()

    # Editors fill these in.
    def build(self, start): ...
    def values(self): ...

    def refresh(self, *_):
        """Redraws shortly after the last change."""
        if self._timer:
            GLib.source_remove(self._timer)
        self._timer = GLib.timeout_add(self.delay, self._redraw)

    def _redraw(self):
        self._timer = 0
        self._round += 1
        now, data = self._round, self.values()
        self.spinner.set_visible(True)

        def finished(picture):
            if now == self._round:      # otherwise a newer drawing is on its way
                self.picture.set_paintable(picture)
                self.spinner.set_visible(False)
        in_background(lambda: self.draw(data), finished, lambda _: finished(None))
        return False

    def draw(self, data):
        item = library.Item(self.kind, 'draft', data.get('title', ''), library.user_folder(self.kind) / 'draft', False, data)
        return load_still(previews.picture_for(item))

    def _save(self):
        title = self.name.get_text().strip()
        if not title:
            self.name.add_css_class('error')
            self.name.grab_focus()
            return
        item = library.save_json(self.kind, library.free_name(self.kind, title), {**self.values(), 'title': title})
        self.close()
        self.window.added([item])

    # Form rows.
    def colour(self, title, start):
        value = Gdk.RGBA()
        value.parse(start)
        button = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(with_alpha=False), rgba=value, valign=Gtk.Align.CENTER)
        button.connect('notify::rgba', self.refresh)
        row = Adw.ActionRow(title=title)
        row.add_suffix(button)
        self.form.add(row)
        return button

    def choice(self, title, choices, start):
        names = list(choices)
        row = Adw.ComboRow(title=title, model=Gtk.StringList.new(list(choices.values())), selected=names.index(start) if start in names else 0)
        row.connect('notify::selected', self.refresh)
        row.value = lambda: names[row.get_selected()]
        self.form.add(row)
        return row

    def number(self, title, lower, upper, start):
        row = Adw.SpinRow(title=title, adjustment=Gtk.Adjustment(lower=lower, upper=upper, step_increment=1, value=start))
        row.connect('notify::value', self.refresh)
        self.form.add(row)
        return row

    def entry(self, title, start):
        row = Adw.EntryRow(title=title, text=start)
        row.connect('changed', self.refresh)
        self.form.add(row)
        return row

    def text(self, title, start, height=110):
        view = Gtk.TextView(monospace=True, top_margin=10, bottom_margin=10, left_margin=12, right_margin=12, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        view.get_buffer().set_text(start)
        view.get_buffer().connect('changed', self.refresh)
        scroll = Gtk.ScrolledWindow(child=view, height_request=height, css_classes=['card'])
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_top=12)
        box.append(Gtk.Label(label=title, xalign=0, css_classes=['heading']))
        box.append(scroll)
        self.form.add(box)
        return view


def picked(button):
    colour = button.get_rgba()
    return to_hex(v * 255 for v in (colour.red, colour.green, colour.blue))


def words(view):
    buffer = view.get_buffer()
    return buffer.get_text(*buffer.get_bounds(), False)


class ThemeEditor(Editor):
    kind = 'themes'

    def build(self, start):
        start = {**theme_from_accent('#a97cff', ''), **start}
        self.accent = self.colour('اللون الأساسي', start['accent'])
        self.second = self.colour('اللون التاني', start['second'])
        self.surface = self.colour('لون البار والقوائم', start['surface'])
        self.ink = self.colour('لون الكتابة', start['text'])
        self.drawing = self.choice('رسمة الخلفية', art.STYLE_TITLES, start.get('drawing', 'circuits'))
        suggest = Gtk.Button(label='اقترح الباقي من اللون الأساسي', margin_top=12)
        suggest.connect('clicked', self._suggest)
        self.form.add(suggest)

    def _suggest(self, *_):
        ideas = theme_from_accent(picked(self.accent), '')
        for button, key in ((self.second, 'second'), (self.surface, 'surface'), (self.ink, 'text')):
            colour = Gdk.RGBA()
            colour.parse(ideas[key])
            button.set_rgba(colour)

    def values(self):
        name = library.slug(self.name.get_text() or 'draft')
        return {'title': self.name.get_text(), 'accent': picked(self.accent), 'second': picked(self.second), 'surface': picked(self.surface),
                'text': picked(self.ink), 'drawing': self.drawing.value(), 'wallpaper': f'my-{name}-{self.drawing.value()}-{picked(self.accent)[1:]}{picked(self.surface)[1:]}.png'}


class ButtonEditor(Editor):
    kind = 'buttons'

    def build(self, start):
        style = clean_buttons(start)
        self.colours = [self.colour(title, colour) for title, colour in zip(('تصغير', 'تكبير', 'تسكير'), style['colours'])]
        self.radius = self.number('تدوير الزوايا (99 دائرة)', 0, 99, style['radius'])
        self.size = self.number('الحجم', 14, 26, style['size'])
        self.glyph = self.choice('الرمز جواتها', GLYPHS, style['glyph'])
        self.outline = Adw.SwitchRow(title='إطار نيون بدون تعبئة', active=style['outline'])
        self.outline.connect('notify::active', self.refresh)
        self.form.add(self.outline)

    def values(self):
        return {'title': self.name.get_text(), 'colours': [picked(b) for b in self.colours], 'radius': int(self.radius.get_value()),
                'size': int(self.size.get_value()), 'glyph': self.glyph.value(), 'outline': self.outline.get_active()}


class PromptEditor(Editor):
    kind = 'prompts'

    def build(self, start):
        self.template = self.text('اكتب الشكل. اكبس على أي كلمة تحت لتضيفها.', start.get('template', '<accent><bold>{dir}</><green>{git}<red>{error}</> <status>❯</> '))
        chips = Adw.WrapBox(child_spacing=6, line_spacing=6, margin_top=12)
        for token in [f'{{{place}}}' for place in PLACES] + [f'<{style}>' for style in (*STYLES, 'status')]:
            chip = Gtk.Button(label=token, css_classes=['studio-chip'])
            chip.connect('clicked', lambda _, token=token: self.template.get_buffer().insert_at_cursor(token))
            chips.append(chip)
        self.form.add(chips)

    def values(self):
        return {'title': self.name.get_text(), 'template': words(self.template)[:500]}


class GrubEditor(Editor):
    kind = 'grub'
    delay = 1200    # each drawing starts a virtual machine

    def build(self, start):
        themes = {item.name: item.title for item in library.items('themes')}
        pictures = {'': 'رسمة الثيم'} | {item.name: item.title for item in library.items('wallpapers')}
        self.name.connect('changed', self.refresh)
        self.name.set_title('العنوان اللي بيظهر عالشاشة')
        self.layout = self.choice('التصميم', grub.LAYOUTS, start.get('layout', 'terminal'))
        self.theme = self.choice('الألوان', themes, start.get('theme', 'msb'))
        self.wallpaper = self.choice('الخلفية', pictures, start.get('wallpaper', ''))
        self.command = self.entry('الأمر المكتوب فوق القائمة', start.get('command', './choose-your-destiny.sh'))
        self.lines = self.text('الأسطر الصغيرة (كل سطر لحاله، ولحد 6)', '\n'.join(start.get('lines', ['[ ok ] coffee mounted', '[wait] human, please choose'])))
        self.form.add(Gtk.Label(label='المعاينة بتطلع من GRUB حقيقي، فبتاخد كم ثانية. شاشة الإقلاع بتقبل كتابة إنكليزية أوضح.', wrap=True, xalign=0, css_classes=['dim-label'], margin_top=8))

    def values(self):
        return grub.recipe(self.name.get_text() or 'BOOT', self.theme.value(), self.layout.value(), self.command.get_text(),
                           words(self.lines).splitlines(), self.wallpaper.value())


EDITORS = {'themes': ThemeEditor, 'buttons': ButtonEditor, 'prompts': PromptEditor, 'grub': GrubEditor}


class AskText(Adw.AlertDialog):
    """One question with a text answer."""

    def __init__(self, heading, body, placeholder, button, on_answer):
        super().__init__(heading=heading, body=body)
        entry = Gtk.Entry(placeholder_text=placeholder, activates_default=True)
        self.set_extra_child(entry)
        self.add_response('cancel', 'إلغاء')
        self.add_response('ok', button)
        self.set_response_appearance('ok', Adw.ResponseAppearance.SUGGESTED)
        self.set_default_response('ok')
        self.connect('response', lambda _, answer: on_answer(entry.get_text().strip()) if answer == 'ok' and entry.get_text().strip() else None)


class CodeDialog(Adw.Dialog):
    """Paste effect code from gl-transitions or Shadertoy."""

    def __init__(self, window):
        super().__init__(title='الصق كود حركة', content_width=620, content_height=560)
        self.window = window
        self.name = Adw.EntryRow(title='اسمها')
        self.code = Gtk.TextView(monospace=True, top_margin=10, left_margin=12, right_margin=12)
        self.answer = Gtk.Label(wrap=True, xalign=0, selectable=True, css_classes=['error'], visible=False)
        self.add_button = Gtk.Button(label='جرّبه وضيفه', css_classes=['suggested-action'])
        self.add_button.connect('clicked', self._add)
        header = Adw.HeaderBar()
        header.pack_end(self.add_button)
        names = Adw.PreferencesGroup(description='من gl-transitions.com للنوافذ، أو كود Shadertoy بدون صور لشاشات الهكرات. النوع بينعرف لحاله.')
        names.add(self.name)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_start=18, margin_end=18, margin_bottom=18)
        for child in (names, Gtk.ScrolledWindow(child=self.code, vexpand=True, css_classes=['card']), self.answer):
            box.append(child)
        view = Adw.ToolbarView(content=box)
        view.add_top_bar(header)
        self.set_child(view)

    def _add(self, *_):
        code, name = words(self.code), self.name.get_text()
        self.add_button.set_sensitive(False)
        in_background(lambda: importers.from_code(code, name), self._added, self._failed)

    def _added(self, items):
        self.close()
        self.window.added(items)

    def _failed(self, error):
        self.add_button.set_sensitive(True)
        self.answer.set_text(str(error))
        self.answer.set_visible(True)
