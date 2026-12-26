"""Reads the laptop's sensors and limits. Changing a limit goes through device.sh, which needs the password."""
import os
from pathlib import Path

from . import paths

ROOT = Path(os.environ.get('STUDIO_TEST_ROOT', '/'))     # only the tests set this
CPU = ROOT / 'sys/devices/system/cpu'
SPEED_LIMIT = CPU / 'intel_pstate/max_perf_pct'
BATTERY = next(iter(sorted(ROOT.glob('sys/class/power_supply/BAT*'))), ROOT / 'sys/class/power_supply/BAT0')     # device.sh picks the same one
BATTERY_LIMIT = BATTERY / 'charge_control_end_threshold'
MSI = ROOT / 'sys/devices/platform/msi-ec'
STRONG_FANS = MSI / 'cooler_boost'
STARTUP_UNIT = ROOT / 'etc/systemd/system/msb-studio-device.service'     # written by device.sh


def _text(path):
    try:
        return path.read_text().strip()
    except OSError:     # this laptop does not have it, or the sensor did not answer
        return ''


def _number(path):
    text = _text(path)
    return int(text) if text.lstrip('-').isdigit() else None


def _processor_sensor():
    for label in ROOT.glob('sys/class/hwmon/hwmon*/temp*_label'):
        if _text(label).startswith(('Package', 'Tctl')):     # Intel, AMD
            return label.with_name(label.name.replace('_label', '_input'))
    return None


class Sensors:
    """One reading at a time. It never asks the NVIDIA driver, because that wakes the card up."""

    def __init__(self):
        self._sensor = _processor_sensor()
        self._clocks = sorted(CPU.glob('cpu[0-9]*/cpufreq/scaling_cur_freq'))
        self._throttled_before = self._throttle_count()

    def _throttle_count(self):
        return _number(CPU / 'cpu0/thermal_throttle/package_throttle_count') or 0

    def read(self):
        heat = _number(self._sensor) if self._sensor else None
        clocks = [clock for clock in map(_number, self._clocks) if clock]
        full, design = _number(BATTERY / 'charge_full'), _number(BATTERY / 'charge_full_design')
        return {
            'heat': heat / 1000 if heat is not None else None,
            'speed': max(clocks) / 1e6 if clocks else None,
            'fan': _number(MSI / 'cpu/realtime_fan_speed'),
            'card_heat': _number(MSI / 'gpu/realtime_temperature'),
            'battery': _number(BATTERY / 'capacity'),
            'health': round(full / design * 100) if full and design else None,
            'throttled': self._throttle_count() - self._throttled_before,
        }


def top_speed():
    """The processor's own maximum, in GHz."""
    return (_number(CPU / 'cpu0/cpufreq/cpuinfo_max_freq') or 0) / 1e6


def limits():
    """What is set now. None means that this laptop does not offer it."""
    battery = _number(BATTERY_LIMIT)
    return {
        'speed': _number(SPEED_LIMIT),
        'battery': 100 if battery == 0 else battery,     # 0 means that no limit was ever set
        'fans': {'on': True, 'off': False}.get(_text(STRONG_FANS)),
    }


def kept_after_restart(speed, battery):
    """Whether device.sh has made these limits permanent. 100 is no limit, so it needs nothing."""
    unit = _text(STARTUP_UNIT)
    return all(value in (None, 100) or f"'echo {value} > /{path.relative_to(ROOT)}'" in unit
               for value, path in ((speed, SPEED_LIMIT), (battery, BATTERY_LIMIT)))


def limits_command(speed, battery, fans):
    """pkexec shows the system's own password window. The studio never sees the password."""
    texts = ['-' if value is None else str(int(value)) for value in (speed, battery)]
    return ['pkexec', 'bash', str(paths.APP / 'device.sh'), *texts, {True: 'on', False: 'off', None: '-'}[fans]]


def _program_name(name):
    """The kernel splits its work over many helpers. One name for all of them says more."""
    if 'wg-crypt' in name:
        return 'تشفير الـVPN'
    return 'نواة النظام' if name.startswith(('kworker', 'ksoftirqd', 'irq/', 'rcu')) else name


class Programs:
    """Which programs use the processor, as a share of the whole processor."""

    def __init__(self):
        self._before, self._total = self._times(), self._all_time()

    @staticmethod
    def _all_time():
        with open('/proc/stat') as stat:
            return sum(map(int, stat.readline().split()[1:9]))

    @staticmethod
    def _times():
        times = {}
        for folder in os.scandir('/proc'):
            if folder.name.isdigit():
                try:
                    with open(f'{folder.path}/stat') as stat:
                        text = stat.read()
                except OSError:     # it ended in the meantime
                    continue
                name, rest = text[text.index('(') + 1:text.rindex(')')], text[text.rindex(')') + 2:].split()
                times[folder.name, name] = int(rest[11]) + int(rest[12])
        return times

    def busiest(self, count=4):
        """[(name, percent)] since the last call. Processes with the same name are added up."""
        now, total = self._times(), self._all_time()
        shares = {}
        for key, ticks in now.items():
            name = _program_name(key[1])
            shares[name] = shares.get(name, 0) + ticks - self._before.get(key, 0)
        passed = max(total - self._total, 1)
        self._before, self._total = now, total
        return [(name, ticks / passed * 100) for name, ticks in sorted(shares.items(), key=lambda item: -item[1])[:count] if ticks > 0]
