"""The pages that are not a gallery: bar and alerts, desktop, texts and shortcuts."""
from gi.repository import Adw, Gdk, Gio, GLib, Gtk

from . import paths
from .device_page import DevicePage
from .discover_page import DiscoverPage
from .editors import AskText, words
from .widgets import button_row, choice_row, deck_settings, group, number_row, settings_for, switch_row

MEDIA_KEYS = 'org.gnome.settings-daemon.plugins.media-keys'
CUSTOM_PATH = '/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/'
TEXT_FILES = {
    'greetings': ('ترحيب التيرمنال', 'سطر عشوائي بيطلع مع كل تيرمنال جديد.'),
    'intro': ('مقدمة الدخول', 'بتقدر تستخدم {user} و{os} و{ram} و{temp} و{vpn}.'),
    'heat': ('لما يحمى المعالج', 'جملة عشوائية بتنبيه الحرارة.'),
    'ram': ('لما تمتلي الرام', 'جملة عشوائية بتنبيه الرام.'),
    'bedtime': ('لما تسهر', 'جملة عشوائية بين الساعة 2 و5 الفجر.'),
}
SHORTCUTS = (
    ('اللوحة', None, (('key-settings', 'افتح الاستوديو'), ('key-next-theme', 'الثيم التالي'), ('key-next-scene', 'الإطلالة التالية'), ('key-rain', 'شاشة الهكرات'))),
    ('النوافذ', 'org.gnome.desktop.wm.keybindings', (('close', 'سكّر النافذة'), ('toggle-fullscreen', 'ملء الشاشة'), ('toggle-maximized', 'كبّر أو رجّع'),
                                                     ('minimize', 'نزّل النافذة'), ('show-desktop', 'سطح المكتب'), ('switch-input-source', 'بدّل اللغة'))),
    ('البرامج', MEDIA_KEYS, (('terminal', 'التيرمنال'), ('home', 'الملفات'), ('www', 'المتصفح'), ('control-center', 'إعدادات النظام'), ('screensaver', 'قفل الشاشة'))),
    ('الشاشة', 'org.gnome.shell.keybindings', (('show-screenshot-ui', 'لقطة شاشة'), ('toggle-message-tray', 'الإشعارات'), ('toggle-overview', 'نظرة عامة'))),
)


def bar_page(_window):
    page, deck = Adw.PreferencesPage(), deck_settings()
    bar = group(page, 'البار')
    choice_row(bar, deck, 'bar-side', 'مكان الأرقام', {'left': 'يسار', 'right': 'يمين'})
    for key, title in (('show-net', 'سرعة النت'), ('show-cpu', 'المعالج والحرارة'), ('show-ram', 'الرام'), ('show-day', 'سحب اليوم')):
        switch_row(bar, deck, key, title)
    number_row(bar, deck, 'surface-opacity', 'شفافية البار والقوائم (%)', 40, 100, 2)
    number_row(bar, deck, 'corner-radius', 'تدوير الزوايا', 0, 30, 1)

    motion = group(page, 'الحركة')
    number_row(motion, deck, 'effect-duration', 'مدة الفتح والتسكير (ميلي ثانية)', 100, 1500, 50)
    number_row(motion, deck, 'minimize-duration', 'مدة التصغير والرجوع (ميلي ثانية)', 100, 1500, 50)
    switch_row(motion, deck, 'login-show', 'مقدمة هكرية بعد تسجيل الدخول', 'أي زر بيتخطاها')

    colour = group(page, 'الألوان')
    switch_row(colour, deck, 'auto-colour', 'لوّن النظام من الخلفية لحاله', 'كل ما غيّرت الخلفية، من هون أو من إعدادات النظام')
    switch_row(colour, deck, 'sync-wallpaper', 'الثيم بيغيّر الخلفية معه')
    switch_row(colour, deck, 'sync-apps', 'الثيم بيلوّن البرامج والأيقونات والتيرمنال')

    alerts = group(page, 'تنبيهات ذكية', 'بتحكي بس لما في شي بيستاهل')
    switch_row(alerts, deck, 'smart-alerts', 'شغّل التنبيهات', 'حرارة، رام، بطارية، وانقطاع النت')
    number_row(alerts, deck, 'heat-limit', 'نبّهني لما توصل الحرارة', 70, 105, 1)
    switch_row(alerts, deck, 'bedtime', 'ذكّرني بالنوم')
    switch_row(alerts, deck, 'terminal-greeting', 'جملة مضحكة بالتيرمنال')
    return page


def desktop_page(_window):
    page = Adw.PreferencesPage()
    interface = settings_for('org.gnome.desktop.interface')
    sizes = group(page, 'الأحجام')
    number_row(sizes, interface, 'text-scaling-factor', 'حجم الكتابة', 0.8, 1.6, 0.05, 2)
    number_row(sizes, interface, 'cursor-size', 'حجم المؤشر', 16, 64, 4)

    dock = settings_for('org.gnome.shell.extensions.dash-to-dock')
    if dock:
        box = group(page, 'الـDock')
        choice_row(box, dock, 'dock-position', 'مكانه', {'BOTTOM': 'تحت', 'LEFT': 'يسار', 'RIGHT': 'يمين'})
        number_row(box, dock, 'dash-max-icon-size', 'حجم الأيقونات', 24, 72, 4)
        switch_row(box, dock, 'dock-fixed', 'ظاهر دايماً')
        switch_row(box, dock, 'extend-height', 'بعرض الشاشة كلها')

    windows = group(page, 'النوافذ')
    choice_row(windows, settings_for('org.gnome.desktop.wm.preferences'), 'button-layout', 'مكان أزرار النافذة',
               {':minimize,maximize,close': 'يمين', 'close,minimize,maximize:': 'يسار، ستايل ماك', ':close': 'زر التسكير بس'})
    switch_row(windows, interface, 'enable-hot-corners', 'زاوية الشاشة بتفتح النظرة العامة')

    clock = group(page, 'الساعة')
    choice_row(clock, interface, 'clock-format', 'النظام', {'24h': '24 ساعة', '12h': '12 ساعة'})
    switch_row(clock, interface, 'clock-show-seconds', 'الثواني')
    switch_row(clock, interface, 'clock-show-weekday', 'اسم اليوم')
    switch_row(clock, interface, 'show-battery-percentage', 'نسبة البطارية')
    return page


def texts_page(window):
    page = Adw.PreferencesPage()
    for name, (title, help_text) in TEXT_FILES.items():
        own, original = paths.TEXTS / f'{name}.txt', paths.BUILTIN / 'texts' / f'{name}.txt'
        view = Gtk.TextView(monospace=True, top_margin=10, bottom_margin=10, left_margin=12, right_margin=12)
        view.get_buffer().set_text((own if own.exists() else original).read_text())
        timer = [0]

        def save(own=own, view=view, timer=timer):
            timer[0] = 0
            own.parent.mkdir(parents=True, exist_ok=True)
            own.write_text(words(view).strip() + '\n')
            window.toast('انحفظ')
            return False

        def changed(_buffer, timer=timer, save=save):
            if timer[0]:
                GLib.source_remove(timer[0])
            timer[0] = GLib.timeout_add(900, save)
        view.get_buffer().connect('changed', changed)
        box = group(page, title, help_text)
        reset = Gtk.Button(label='رجّع الأصلي', css_classes=['flat'], valign=Gtk.Align.CENTER)
        reset.connect('clicked', lambda _, view=view, original=original: view.get_buffer().set_text(original.read_text()))
        box.set_header_suffix(reset)
        box.add(Gtk.ScrolledWindow(child=view, height_request=150, css_classes=['card']))
    return page


# ---- shortcuts ----

def _shortcut_settings():
    """Every known shortcut as (settings, key, title)."""
    for _, schema, keys in SHORTCUTS:
        settings = settings_for(schema) if schema else deck_settings()
        for key, title in keys:
            if settings and settings.get_property('settings-schema').has_key(key):
                yield settings, key, title


def _taken_by(accelerator, own):
    wanted = Gtk.accelerator_parse(accelerator)[1:]
    for settings, key, title in _shortcut_settings():
        if (settings.get_property('schema-id'), key) != own and any(Gtk.accelerator_parse(a)[1:] == wanted for a in settings.get_strv(key)):
            return title
    return None


def capture(window, title, own, on_done):
    """Waits for the next key combination."""
    dialog = Adw.Window(transient_for=window, modal=True, default_width=420, default_height=230, title=title)
    status = Adw.StatusPage(title=title, description='اكبس الاختصار الجديد. Esc إلغاء، Backspace حذف.')
    dialog.set_content(status)
    keys = Gtk.EventControllerKey()

    def pressed(_controller, keyval, _code, state):
        modifiers = state & Gtk.accelerator_get_default_mod_mask()
        if keyval == Gdk.KEY_Escape and not modifiers:
            dialog.close()
        elif keyval == Gdk.KEY_BackSpace and not modifiers:
            on_done('')
            dialog.close()
        elif Gtk.accelerator_valid(keyval, modifiers) and (modifiers & ~Gdk.ModifierType.SHIFT_MASK or Gdk.KEY_F1 <= keyval <= Gdk.KEY_F35):
            accelerator = Gtk.accelerator_name(keyval, modifiers)
            other = _taken_by(accelerator, own)
            if other:
                status.set_description(f'هاد مأخوذ لـ "{other}". جرّب غيره.')
            else:
                on_done(accelerator)
                dialog.close()
        return True
    keys.connect('key-pressed', pressed)
    dialog.add_controller(keys)
    # Otherwise the desktop would catch the shortcut before this window sees it.
    dialog.connect('map', lambda *_: dialog.get_surface().inhibit_system_shortcuts(None))
    dialog.present()


def _shortcut_row(window, box, settings, key, title):
    row = Adw.ActionRow(title=title)
    label = Adw.ShortcutLabel(valign=Gtk.Align.CENTER, disabled_text='بلا اختصار')
    button = Gtk.Button(child=label, valign=Gtk.Align.CENTER, css_classes=['flat'])

    def load(*_):
        label.set_accelerator(next(iter(settings.get_strv(key)), ''))
    load()
    settings.connect(f'changed::{key}', load)
    button.connect('clicked', lambda *_: capture(window, title, (settings.get_property('schema-id'), key),
                                                 lambda accelerator: settings.set_strv(key, [accelerator] if accelerator else [])))
    row.add_suffix(button)
    row.set_activatable_widget(button)
    box.add(row)


def shortcuts_page(window):
    page = Adw.PreferencesPage()
    own = group(page, 'اختصارات من عندك', 'أي أمر أو برنامج بدك ياه')
    _custom_rows(window, own)
    for title, schema, keys in SHORTCUTS:
        settings = settings_for(schema) if schema else deck_settings()
        box = group(page, title)
        for key, label in keys:
            if settings and settings.get_property('settings-schema').has_key(key):
                _shortcut_row(window, box, settings, key, label)
    return page


def _custom_rows(window, box):
    media = settings_for(MEDIA_KEYS)
    rows = []

    def entry(path):
        return Gio.Settings.new_with_path(f'{MEDIA_KEYS}.custom-keybinding', path)

    def fill():
        while rows:
            box.remove(rows.pop())
        for path in media.get_strv('custom-keybindings'):
            settings = entry(path)
            row = Adw.ActionRow(title=GLib.markup_escape_text(settings.get_string('name')), subtitle=GLib.markup_escape_text(settings.get_string('command')))
            label = Adw.ShortcutLabel(accelerator=settings.get_string('binding'), disabled_text='بلا اختصار', valign=Gtk.Align.CENTER)
            button = Gtk.Button(child=label, css_classes=['flat'], valign=Gtk.Align.CENTER)

            def changed(accelerator, settings=settings):
                settings.set_string('binding', accelerator)
                fill()
            button.connect('clicked', lambda *_, settings=settings, changed=changed: capture(window, settings.get_string('name'), None, changed))
            row.add_suffix(button)
            box.add(row)
            rows.append(row)
        rows.append(button_row(box, 'اختصار جديد', 'مثلاً: btop أو أي برنامج', 'ضيف', ask))

    def ask():
        AskText('اختصار جديد', 'اكتب الأمر اللي بدك يشتغل.', 'مثلاً: ptyxis -- btop', 'التالي', add).present(window)

    def add(command):
        paths_now = media.get_strv('custom-keybindings')
        number = next(i for i in range(1000) if f'{CUSTOM_PATH}studio{i}/' not in paths_now)
        path = f'{CUSTOM_PATH}studio{number}/'

        def done(accelerator):
            if accelerator:
                settings = entry(path)
                settings.set_string('name', command.split()[0])
                settings.set_string('command', command)
                settings.set_string('binding', accelerator)
                media.set_strv('custom-keybindings', [*media.get_strv('custom-keybindings'), path])
                fill()
        capture(window, command, None, done)
    fill()


EXTRA_PAGES = {
    'discover': ('اكتشف', 'system-search-symbolic', DiscoverPage),
    'device': ('الجهاز والحرارة', 'power-profile-performance-symbolic', DevicePage),
    'bar': ('البار والتنبيهات', 'utilities-system-monitor-symbolic', bar_page),
    'desktop': ('سطح المكتب', 'user-desktop-symbolic', desktop_page),
    'texts': ('النصوص والنكت', 'document-edit-symbolic', texts_page),
    'shortcuts': ('الاختصارات', 'input-keyboard-symbolic', shortcuts_page),
}
