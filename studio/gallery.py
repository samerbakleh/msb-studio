"""One page of the library: a wall of cards for one kind of thing."""
from gi.repository import Adw, Gio, Gtk

from . import apply, grub, importers, library
from .desktop import DECK, write, quote
from .editors import EDITORS, AskText
from .previews import picture_for
from .widgets import Card, accent_in_use, in_background, load_still

# kind: (title, icon, one line of help)
PAGES = {
    'looks': ('إطلالات كاملة', 'starred-symbolic', 'كبسة وحدة بتغيّر كل شي سوا: الثيم والحركات والتيرمنال. وفيك تحفظ شكلك الحالي.'),
    'themes': ('الثيمات', 'preferences-desktop-appearance-symbolic', 'ألوان البار والقوائم والأيقونات والتيرمنال والخلفية.'),
    'wallpapers': ('الخلفيات', 'preferences-desktop-wallpaper-symbolic', 'خلفياتك، ورسومات بألوان أي ثيم، وبحث بالنت.'),
    'animations': ('حركات النوافذ', 'media-playback-start-symbolic', 'مرّر الماوس لتشوف الحركة، واكبس لتختارها.'),
    'screens': ('شاشات هكرات', 'video-display-symbolic', 'بتغطي كل الشاشة مع Super+F10، وأي زر بيسكّرها.'),
    'grub': ('شاشة الإقلاع GRUB', 'computer-symbolic', 'الصور من GRUB حقيقي شغال بجهاز وهمي. اكبس لتركّب.'),
    'palettes': ('ألوان التيرمنال', 'utilities-terminal-symbolic', 'بيقبل ملفات Windows Terminal وiTerm وPtyxis.'),
    'prompts': ('سطر الأوامر', 'format-text-plaintext-symbolic', 'بيتغير بالتيرمنالات الجديدة.'),
    'buttons': ('أزرار النوافذ', 'window-close-symbolic', 'بيبين بالبرامج بعد ما تسكّرها وتفتحها.'),
    'icons': ('الأيقونات', 'view-app-grid-symbolic', 'نزّل ملف من gnome-look واسحبه لهون.'),
    'cursors': ('مؤشر الماوس', 'input-mouse-symbolic', 'نزّل ملف من gnome-look واسحبه لهون.'),
    'fonts': ('الخطوط', 'preferences-desktop-font-symbolic', 'خطوط الكود بالأول. اسحب ملف ttf أو otf ليصير عندك.'),
}
TARGETS = {'animations': (('open', 'لما يفتح التطبيق'), ('close', 'لما يتسكر')), 'fonts': (('terminal', 'للتيرمنال'), ('system', 'لكل النظام'))}

SHOPS = ('icons', 'cursors', 'fonts', 'grub')      # the discover page has a part for these


class Gallery(Gtk.Box):
    def __init__(self, window, kind):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.window, self.kind, self.target, self.loaded = window, kind, TARGETS.get(kind, ((None, ''),))[0][0], False
        self.cards = []
        _, _, help_text = PAGES[kind]

        bar = Gtk.Box(spacing=10, margin_start=22, margin_end=22, margin_top=14, margin_bottom=6)
        bar.append(Gtk.Label(label=help_text, xalign=0, hexpand=True, wrap=True, css_classes=['dim-label']))
        if kind in TARGETS:
            bar.append(self._target_switch())
        for widget in self._tools():
            bar.append(widget)
        self.flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, activate_on_single_click=True, column_spacing=14, row_spacing=14, min_children_per_line=2,
                                max_children_per_line=8, margin_start=20, margin_end=20, margin_top=8, margin_bottom=24, valign=Gtk.Align.START)
        self.flow.set_filter_func(self._matches)
        self.flow.connect('child-activated', lambda _, card: self._clicked(card))
        self.append(bar)
        self.append(Gtk.ScrolledWindow(child=self.flow, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER))

    def _target_switch(self):
        group = Adw.ToggleGroup(valign=Gtk.Align.CENTER)
        for name, label in TARGETS[self.kind]:
            group.add(Adw.Toggle(name=name, label=label))
        group.set_active_name(self.target)

        def changed(*_):
            self.target = group.get_active_name()
            self.mark()
        group.connect('notify::active-name', changed)
        return group

    def _tools(self):
        def tool(label, action, main=False):
            button = Gtk.Button(label=label, valign=Gtk.Align.CENTER, css_classes=['suggested-action'] if main else [])
            button.connect('clicked', lambda *_: action())
            return button

        if self.kind in EDITORS:
            yield tool('+ اعمل واحد', lambda: EDITORS[self.kind](self.window, 'جديد').present(self.window), True)
        if self.kind == 'looks':
            yield tool('+ احفظ شكلي الحالي', self._save_look, True)
        if self.kind in SHOPS:
            yield tool('اكتشف المشهور', lambda: self.window.discover(self.kind))
        if self.kind == 'wallpapers':
            yield tool('لوّن النظام منها', lambda: self.window.run(apply.colours_from_wallpaper, 'أخدت الألوان من الخلفية'), True)
        if self.kind == 'animations':
            yield tool('مفاجأة كل مرة', lambda: self._apply_named('random', 'كل مرة حركة مختلفة'))
            yield tool('بلا حركة', lambda: self._apply_named('none', 'رجعت حركة النظام العادية'))
        if self.kind == 'grub':
            yield tool('رجّع GRUB القديم', self._undo_grub)

    # ---- cards ----

    def load(self):
        """The first visit fills the page. Later visits only update the marks."""
        if self.loaded:
            self.mark()
            return
        self.loaded = True
        self.reload()

    def items(self):
        return library.items(self.kind)

    def reload(self):
        self.flow.remove_all()
        accent = accent_in_use()
        self.cards = [Card(item, self._menu(item)) for item in self.items()]
        for card in self.cards:
            self.flow.append(card)
            card.load(accent)
        self.mark()

    def mark(self):
        name = apply.in_use(self.kind, self.target)
        for card in self.cards:
            card.set_active(card.item.name == name)

    def _matches(self, card):
        return self.window.search_text.lower() in f'{card.item.title} {card.item.name}'.lower()

    def _menu(self, item):
        menu = Gio.Menu()

        def add(label, action, function):
            name = f'{action}-{self.kind}-{item.name}'.replace(' ', '_')
            entry = Gio.SimpleAction.new(name, None)
            entry.connect('activate', lambda *_: function(item))
            self.window.add_action(entry)
            option = Gio.MenuItem.new(label, None)
            option.set_action_and_target_value(f'win.{name}', None)
            menu.append_item(option)

        if self.kind in EDITORS and item.data.get('title'):
            add('عدّل نسخة منه', 'edit', lambda item: EDITORS[self.kind](self.window, f'نسخة من {item.title}', item.data).present(self.window))
        if self.kind == 'screens':
            add('شغّلها هلق', 'play', lambda item: self._play_screen(item))
        if self.kind == 'looks':
            add('صدّرها كملف', 'export', self._export)
        if library.can_delete(item):
            add('انقله للسلة', 'delete', self._delete)
        return menu if menu.get_n_items() else None

    # ---- actions ----

    def _clicked(self, card):
        item = card.item
        if self.kind == 'grub':
            self._offer_grub(item)
            return
        function = apply.APPLY[self.kind]
        work = (lambda: function(item, self.target)) if self.kind in TARGETS else (lambda: function(item))
        self.window.run(work, f'صار: {item.title}', after=self._preview_motion if self.kind == 'animations' else None)

    def _preview_motion(self):
        if self.target == 'open':
            apply.tell_shell('preview')

    def _apply_named(self, name, message):
        self.window.run(lambda: apply.animation(name, self.target), message)

    def _play_screen(self, item):
        self.window.run(lambda: apply.screen(item), f'صار: {item.title}', after=lambda: apply.tell_shell('rain'))

    def _save_look(self):
        def save(title):
            in_background(lambda: apply.current_look(title), lambda item: self.window.added([item]), self.window.problem)
        AskText('احفظ شكلك الحالي', 'الثيم والخلفية والحركات والخطوط والأيقونات، كلهم سوا.', 'مثلاً: شكل الجامعة', 'احفظ', save).present(self.window)

    def _export(self, item):
        def chosen(dialog, result):
            try:
                target = dialog.save_finish(result).get_path()
            except Exception:  # the user closed the window
                return
            in_background(lambda: importers.export_look(item, target), lambda _: self.window.toast('انحفظ الملف، وفيك تبعته لأي حدا عنده الاستوديو'), self.window.problem)
        Gtk.FileDialog(title='وين أحفظها؟', initial_name=f'{item.name}.deck').save(self.window, None, chosen)

    def _delete(self, item):
        if item.name == apply.in_use(self.kind, self.target):
            self.window.toast('هاد شغّال هلق. اختار غيره أول.')
            return
        in_background(lambda: library.delete(item), lambda _: (self.reload(), self.window.toast(f'نقلت "{item.title}" للسلة')), self.window.problem)

    def _offer_grub(self, item):
        dialog = Adw.AlertDialog(heading=item.title, body='بدها كلمة سر الجهاز، وما بتعيد التشغيل. بتشوفها أول مرة تشغّل فيها اللابتوب.')
        dialog.set_prefer_wide_layout(True)
        picture = Gtk.Picture(width_request=560, height_request=315, css_classes=['studio-picture'])
        seconds = Adw.SpinRow(title='كم ثانية تستنى قبل ما يقلّع', adjustment=Gtk.Adjustment(lower=1, upper=60, step_increment=1, value=5))
        rows = Gtk.ListBox(css_classes=['boxed-list'], selection_mode=Gtk.SelectionMode.NONE)
        rows.append(seconds)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.append(picture)
        box.append(rows)
        dialog.set_extra_child(box)
        dialog.add_response('cancel', 'إلغاء')
        dialog.add_response('install', 'ركّبها')
        dialog.set_response_appearance('install', Adw.ResponseAppearance.SUGGESTED)
        dialog.set_response_enabled('install', False)

        def ready(still):
            picture.set_paintable(still)
            dialog.set_response_enabled('install', True)
        in_background(lambda: load_still(picture_for(item)), ready, lambda error: dialog.set_body(f'ما فيني ركّبها: {error}'))
        dialog.connect('response', lambda _, answer: self._install_grub(item, seconds.get_value()) if answer == 'install' else None)
        dialog.present(self.window)

    def _install_grub(self, item, seconds):
        def work():
            return grub.install_command(grub.folder_of(item), library.slug(item.name), seconds)
        in_background(work, lambda command: self._run_as_admin(command, f'تركّبت "{item.title}". بتشوفها بالتشغيل الجاي.', item.name), self.window.problem)

    def _undo_grub(self):
        self._run_as_admin(grub.undo_command(), 'رجع GRUB متل ما كان', '')

    def _run_as_admin(self, command, message, name):
        """The system asks for the password in its own window."""
        process = Gio.Subprocess.new(command, Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_MERGE)

        def finished(process, result):
            _, output, _ = process.communicate_utf8_finish(result)
            if process.get_exit_status() == 0:
                write({DECK + 'grub': quote(name)})
                self.mark()
                self.window.toast(message)
            elif process.get_exit_status() in (126, 127):
                self.window.toast('انلغت، وما تغير شي')
            else:
                last = (output or '').strip().splitlines()[-1:] or ['']
                self.window.problem('ما في شي قديم أرجّعه.' if 'Nothing to undo' in last[0] else f'ما زبطت، وGRUB ضل متل ما هو.\n{last[0]}')
        process.communicate_utf8_async(None, None, finished)
