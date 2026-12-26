"""The page for heat, speed, fans and battery. It measures only while it is on the screen."""
import math
from collections import deque

from gi.repository import Adw, Gdk, Gio, GLib, Gtk

from . import device
from .widgets import accent_in_use, group, in_background

EVERY = 2               # seconds between readings
HISTORY = 90            # readings on the chart, so three minutes
WARM, HOT = 75, 88      # degrees
AMBER, RED = '#FFB454', '#FF5C6C'
PROFILES = {'power-saver': 'توفير', 'balanced': 'متوازن', 'performance': 'أداء عالي'}
POWER_BUS = ('org.freedesktop.UPower.PowerProfiles', '/org/freedesktop/UPower/PowerProfiles', 'org.freedesktop.UPower.PowerProfiles')


def heat_colour(degrees):
    return RED if degrees >= HOT else AMBER if degrees >= WARM else accent_in_use()


def _set_colour(context, colour, opacity=1.0):
    rgba = Gdk.RGBA()
    rgba.parse(colour)
    context.set_source_rgba(rgba.red, rgba.green, rgba.blue, opacity)


class Gauge(Gtk.Box):
    """A ring with a number in it."""

    def __init__(self, title):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=2, css_classes=['studio-gauge'], hexpand=True)
        self._share, self._colour = 0, accent_in_use()
        self._ring = Gtk.DrawingArea(content_width=112, content_height=112, halign=Gtk.Align.CENTER)
        self._ring.set_draw_func(self._draw)
        self._number = Gtk.Label(css_classes=['title-2', 'numeric'])
        overlay = Gtk.Overlay(child=self._ring)
        overlay.add_overlay(self._number)
        self._note = Gtk.Label(css_classes=['dim-label', 'caption'])
        for child in (overlay, Gtk.Label(label=title, css_classes=['heading']), self._note):
            self.append(child)

    def show(self, text, share, colour, note=''):
        self._share, self._colour = min(max(share, 0), 1), colour
        self._number.set_label(text)
        self._note.set_label(note)
        self._ring.queue_draw()

    def _draw(self, _area, context, width, height):
        radius, start, whole = min(width, height) / 2 - 8, math.pi * 0.75, math.pi * 1.5
        context.set_line_width(9)
        context.set_line_cap(1)     # round ends
        ink = self.get_color()
        context.set_source_rgba(ink.red, ink.green, ink.blue, 0.12)
        context.arc(width / 2, height / 2, radius, start, start + whole)
        context.stroke()
        if self._share:
            _set_colour(context, self._colour)
            context.arc(width / 2, height / 2, radius, start, start + whole * self._share)
            context.stroke()


class Bar(Gtk.DrawingArea):
    """A thin horizontal bar that fills from the reading side."""

    def __init__(self):
        super().__init__(content_width=170, content_height=8, valign=Gtk.Align.CENTER)
        self._share = 0
        self.set_draw_func(self._draw)

    def show(self, share):
        self._share = min(max(share, 0), 1)
        self.queue_draw()

    def _draw(self, _area, context, width, height):
        rtl = self.get_direction() == Gtk.TextDirection.RTL
        start, end = (width - 4, 4) if rtl else (4, width - 4)
        ink = self.get_color()
        context.set_line_width(height)
        context.set_line_cap(1)     # round ends
        context.set_source_rgba(ink.red, ink.green, ink.blue, 0.12)
        context.move_to(start, height / 2)
        context.line_to(end, height / 2)
        context.stroke()
        _set_colour(context, accent_in_use())
        context.move_to(start, height / 2)
        context.line_to(start + (end - start) * self._share, height / 2)
        context.stroke()


class HeatChart(Gtk.DrawingArea):
    """The last three minutes, newest on the right."""

    LOW, HIGH = 40, 100

    def __init__(self):
        super().__init__(content_height=150, hexpand=True)
        self.readings = deque(maxlen=HISTORY)
        self.set_draw_func(self._draw)

    def add(self, degrees):
        self.readings.append(degrees)
        self.queue_draw()

    def _draw(self, _area, context, width, height):
        left, top, right, bottom = 40, 10, width - 12, height - 10
        y = lambda degrees: bottom - (min(max(degrees, self.LOW), self.HIGH) - self.LOW) / (self.HIGH - self.LOW) * (bottom - top)
        ink = self.get_color()
        context.set_font_size(11)
        context.set_line_width(1)
        for degrees in (40, 60, 80, 100):
            context.set_source_rgba(ink.red, ink.green, ink.blue, 0.10)
            context.move_to(left, round(y(degrees)) + 0.5)
            context.line_to(right, round(y(degrees)) + 0.5)
            context.stroke()
            context.set_source_rgba(ink.red, ink.green, ink.blue, 0.55)
            context.move_to(8, y(degrees) + 4)
            context.show_text(f'{degrees}°')
        if len(self.readings) < 2:
            return
        step = (right - left) / (HISTORY - 1)
        first = right - step * (len(self.readings) - 1)
        points = [(first + step * i, y(degrees)) for i, degrees in enumerate(self.readings)]
        colour = heat_colour(self.readings[-1])
        context.new_path()      # the text above left a starting point behind
        for point in points:
            context.line_to(*point)
        path = context.copy_path()
        context.line_to(points[-1][0], bottom)
        context.line_to(points[0][0], bottom)
        context.close_path()
        _set_colour(context, colour, 0.15)
        context.fill()
        context.append_path(path)
        _set_colour(context, colour)
        context.set_line_width(2.5)
        context.set_line_join(1)
        context.stroke()


class DevicePage(Adw.Bin):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self._sensors, self._programs, self._timer, self._ticks = device.Sensors(), device.Programs(), 0, 0
        self._current = device.limits()
        page = Adw.PreferencesPage()
        self._add_readings(page)
        self._add_power(page)
        self._add_limits(page)
        self._add_programs(page)
        self.set_child(page)
        self._load_limits()
        self.connect('map', lambda *_: self._start())
        self.connect('unmap', lambda *_: self._stop())

    # ---- live readings ----

    def _add_readings(self, page):
        now = group(page, 'هلق')
        self._gauges = {name: Gauge(title) for name, title in (('heat', 'الحرارة'), ('speed', 'السرعة'), ('fan', 'المروحة'), ('battery', 'البطارية'))}
        row = Gtk.Box(spacing=8, homogeneous=True)
        for gauge in self._gauges.values():
            row.append(gauge)
        now.add(row)

        self._chart = HeatChart()
        self._chart_box = group(page, 'حرارة المعالج بآخر 3 دقايق')
        card = Gtk.Box(css_classes=['card'], overflow=Gtk.Overflow.HIDDEN)
        card.append(self._chart)
        self._chart_box.add(card)

    def _add_programs(self, page):
        self._busy = group(page, 'مين عم يشغّل المعالج', 'النسبة من قوة المعالج كلها')
        self._busy_rows = []
        for _ in range(4):
            bar = Bar()
            share = Gtk.Label(css_classes=['numeric', 'dim-label'], width_chars=5, xalign=1)
            line = Adw.ActionRow(visible=False, use_markup=False)
            line.add_suffix(bar)
            line.add_suffix(share)
            self._busy.add(line)
            self._busy_rows.append((line, bar, share))

    def _start(self):
        if not self._timer:
            self._programs.busiest()    # forget what happened while the page was hidden
            self._read()
            self._timer = GLib.timeout_add_seconds(EVERY, self._read)

    def _stop(self):
        if self._timer:
            GLib.source_remove(self._timer)
            self._timer = 0

    def _read(self):
        in_background(self._sensors.read, self._show_reading, urgent=False)     # the fan sensor can take 0.1 s
        self._ticks += 1
        if self._ticks % 2 == 0:
            in_background(self._programs.busiest, self._show_busy, urgent=False)
        return True

    def _show_reading(self, now):
        accent = accent_in_use()
        heat, speed, fan, battery = now['heat'], now['speed'], now['fan'], now['battery']
        if heat is not None:
            word = 'سخن كتير' if heat >= HOT else 'دافي' if heat >= WARM else 'تمام'
            self._gauges['heat'].show(f'{heat:.0f}°', heat / 100, heat_colour(heat), word)
            self._chart.add(heat)
            self._chart_box.set_description('' if not now['throttled'] else f'من لما فتحت الصفحة، خفّف سرعته {now["throttled"]} مرة ليبرد')
        if speed is not None:
            self._gauges['speed'].show(f'{speed:.1f}', speed / (device.top_speed() or 5), accent, 'GHz، أسرع نواة')
        if fan is not None:
            self._gauges['fan'].show(f'{fan}%', fan / 100, accent, f'كرت الشاشة {now["card_heat"]}°' if now['card_heat'] else '')
        if battery is not None:
            self._gauges['battery'].show(f'{battery}%', battery / 100, RED if battery < 20 else accent, f'صحتها {now["health"]}%' if now['health'] else '')

    def _show_busy(self, programs):
        for i, (line, bar, share) in enumerate(self._busy_rows):
            line.set_visible(i < len(programs))
            if i < len(programs):
                line.set_title(programs[i][0])
                bar.show(programs[i][1] / 100)
                share.set_label(f'{programs[i][1]:.0f}%')

    # ---- power mode: no password needed ----

    def _add_power(self, page):
        box = group(page, 'وضع الطاقة', 'بيتغير فوراً وبدون كلمة سر')
        self._modes = Adw.ToggleGroup(homogeneous=True)
        for name, label in PROFILES.items():
            self._modes.add(Adw.Toggle(name=name, label=label))
        box.add(self._modes)
        try:
            self._power = Gio.DBusProxy.new_for_bus_sync(Gio.BusType.SYSTEM, Gio.DBusProxyFlags.NONE, None, *POWER_BUS, None)
        except GLib.Error:
            self._power = None
        if not self._power or not self._power.get_cached_property('ActiveProfile'):
            box.set_visible(False)
            return
        self._show_mode()
        self._power.connect('g-properties-changed', lambda *_: self._show_mode())
        self._modes.connect('notify::active-name', self._mode_chosen)

    def _mode(self):
        return self._power.get_cached_property('ActiveProfile').get_string()

    def _show_mode(self):
        if self._modes.get_active_name() != self._mode():
            self._modes.set_active_name(self._mode())

    def _mode_chosen(self, *_):
        name = self._modes.get_active_name()
        if name == self._mode():
            return

        def answered(proxy, result):
            try:
                proxy.call_finish(result)
                self.window.toast(f'وضع الطاقة: {PROFILES[name]}')
            except GLib.Error as error:
                self._show_mode()
                self.window.problem(error.message)
        self._power.call('org.freedesktop.DBus.Properties.Set', GLib.Variant('(ssv)', (POWER_BUS[2], 'ActiveProfile', GLib.Variant('s', name))),
                         Gio.DBusCallFlags.NONE, 5000, None, answered)

    # ---- limits: one password for all of them ----

    def _add_limits(self, page):
        box = self._limits = group(page, 'التبريد والبطارية')
        self._apply = Gtk.Button(label='طبّق', css_classes=['suggested-action'], valign=Gtk.Align.CENTER, sensitive=False)
        self._apply.connect('clicked', lambda *_: self._send(self._chosen()))
        box.set_header_suffix(self._apply)

        self._speed = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 40, 100, 5)
        self._speed.set_size_request(260, -1)
        self._speed.set_valign(Gtk.Align.CENTER)
        self._speed.connect('value-changed', lambda *_: self._changed())
        self._speed_row = Adw.ActionRow(title='سقف سرعة المعالج')
        self._speed_row.add_suffix(self._speed)
        box.add(self._speed_row)

        self._battery = Adw.ToggleGroup(valign=Gtk.Align.CENTER)
        for value in (60, 80, 100):
            self._battery.add(Adw.Toggle(name=str(value), label=f'{value}%'))
        self._battery.connect('notify::active-name', lambda *_: self._changed())
        self._battery_row = Adw.ActionRow(title='وقّف الشحن عند')
        self._battery_row.add_suffix(self._battery)
        box.add(self._battery_row)

        self._fans = Adw.SwitchRow(title='المراوح على الأخير', subtitle='صوتها عالي. مفيدة وقت الرندر والألعاب، وما بتضل بعد إعادة التشغيل.')
        self._fans.connect('notify::active', lambda *_: self._changed())
        box.add(self._fans)

        reset = Adw.ButtonRow(title='رجّع التلاتة متل ما إجوا مع اللابتوب')
        reset.connect('activated', lambda *_: self._send({key: None if value is None else {'speed': 100, 'battery': 100, 'fans': False}[key]
                                                          for key, value in self._current.items()}))
        box.add(reset)

    def _load_limits(self):
        """Shows what the laptop really has set."""
        self._current = now = device.limits()
        self._speed_row.set_visible(now['speed'] is not None)
        self._battery_row.set_visible(now['battery'] is not None)
        self._fans.set_visible(now['fans'] is not None)
        self._speed.set_value(now['speed'] or 100)
        if now['battery'] is not None:
            self._battery.set_active_name(str(now['battery']))      # a limit set elsewhere, such as 70, selects nothing
        self._fans.set_active(bool(now['fans']))
        self._changed()

    def _chosen(self):
        now, battery = self._current, self._battery.get_active_name()
        return {'speed': None if now['speed'] is None else round(self._speed.get_value()),
                'battery': int(battery) if now['battery'] is not None and battery else now['battery'],
                'fans': None if now['fans'] is None else self._fans.get_active()}

    def _changed(self):
        percent = round(self._speed.get_value())
        limit = device.top_speed() * percent / 100
        self._speed_row.set_subtitle('بلا سقف: أسرع، وأسخن' if percent == 100 else f'لحد {limit:.1f} GHz' + ('، أبرد بكتير والفرق بالسرعة بسيط' if percent == 80 else ''))
        battery = self._battery.get_active_name()
        self._battery_row.set_subtitle({'60': 'إذا اللابتوب دايماً عالكهربا', '80': 'بيطوّل عمرها. إذا مشحونة أكتر، بتنزل بس لما تفصل الكهربا.',
                                        '100': 'شحن كامل، لما بدك تطلع فيه'}.get(battery, f'هلق {self._current["battery"]}%'))
        chosen = self._chosen()
        kept = device.kept_after_restart(chosen['speed'], chosen['battery'])
        self._apply.set_sensitive(chosen != self._current or not kept)
        self._limits.set_description('غيّر اللي بدك ياه، وبعدين اكبس طبّق. بيطلب كلمة السر مرة وحدة.' if kept or chosen != self._current
                                     else 'هالإعدادات شغالة هلق، بس بتروح مع إعادة التشغيل. اكبس طبّق لتثبت.')

    def _send(self, wanted):
        self._apply.set_sensitive(False)
        process = Gio.Subprocess.new(device.limits_command(**wanted), Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_MERGE)

        def finished(process, result):
            _, output, _ = process.communicate_utf8_finish(result)
            status = process.get_exit_status()
            self._load_limits()
            if status in (126, 127):
                self.window.toast('انلغت، وما تغير شي')
            elif status or self._current != wanted:
                self.window.problem(f'ما تطبّق كل شي. الأرقام اللي بالصفحة هي الموجودة فعلاً.\n{(output or "").strip()[-300:]}')
            else:
                limited = any(value not in (None, 100) for value in (wanted['speed'], wanted['battery']))
                self.window.toast('تطبّق. السقف وحد الشحن بيضلوا بعد إعادة التشغيل.' if limited else 'تطبّق')
        process.communicate_utf8_async(None, None, finished)
