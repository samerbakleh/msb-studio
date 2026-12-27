// The live numbers in the top bar, and the menu under them.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

import {SystemStats, UsageStore, run} from './stats.js';
import {currentTheme, names, title, toRgb} from './library.js';

const TICK_SECONDS = 1;
const SAVE_EVERY = 60;      // ticks
const BATTERY_EVERY = 30;    // ticks
const DETAILS_EVERY = 3;    // ticks, only while the menu is open
const GRAPH_POINTS = 60;
const MAX_LOOKS = 5;
const PING_HOST = '1.1.1.1';
const PANEL_SWITCHES = {down: 'show-net', up: 'show-net', cpu: 'show-cpu', ram: 'show-ram', use: 'show-day'};

function formatBytes(bytes, digits = 1) {
    const units = ['B', 'K', 'M', 'G', 'T'];
    let i = 0;
    while (bytes >= 1000 && i < units.length - 1) {
        bytes /= 1024;
        i++;
    }
    return `${bytes.toFixed(i === 0 || bytes >= 100 ? 0 : digits)}${units[i]}`;
}

// Fixed width, so the bar does not jump when the numbers change.
const pad = (text, width) => String(text).padStart(width, '\u2007');

function formatUptime(seconds) {
    const d = Math.floor(seconds / 86400);
    const h = Math.floor(seconds % 86400 / 3600);
    const m = Math.floor(seconds % 3600 / 60);
    return `${d ? `${d}d ` : ''}${h}h ${m}m`;
}

function level(value, warn, high) {
    return value >= high ? 'deck-high' : value >= warn ? 'deck-warn' : 'deck-ok';
}

function bar(percent, width = 18) {
    const full = Math.round(Math.min(100, Math.max(0, percent)) / 100 * width);
    return '█'.repeat(full) + '░'.repeat(width - full);
}

// onSample(sample) is called every second, actions holds what the buttons do.
export const DeckIndicator = GObject.registerClass(
class DeckIndicator extends PanelMenu.Button {
    _init(settings, actions, onSample) {
        super._init(0.0, 'MSB Studio');
        this._settings = settings;
        this._actions = actions;
        this._onSample = onSample;
        this._stats = new SystemStats();
        this._usage = new UsageStore();
        this._history = [];
        this._ticks = 0;
        this._lastTime = 0;
        this._cancellable = new Gio.Cancellable();

        this._buildPanel();
        this._buildMenu();

        this.menu.connect('open-state-changed', (_menu, open) => {
            if (open) {
                // Read again each time, because the user can add looks in the studio.
                this._fillChips(this._looks, names('looks', '.json').slice(0, MAX_LOOKS)
                    .map(name => [title('looks', name), () => this._actions.look(name)]));
                this._refreshMenu();
                this._refreshDetails();
            }
        });

        this.connect('destroy', () => this._stop());

        this._tick();
        this._timer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, TICK_SECONDS, () => {
            this._tick();
            return GLib.SOURCE_CONTINUE;
        });
    }

    _buildPanel() {
        const box = new St.BoxLayout({style_class: 'deck-panel'});
        this.add_child(box);
        this._panel = {};
        for (const [key, tag] of [['down', '↓'], ['up', '↑'], ['cpu', 'CPU'], ['ram', 'RAM'], ['use', 'DAY']]) {
            const cell = new St.BoxLayout({style_class: 'deck-cell', y_align: Clutter.ActorAlign.CENTER});
            cell.add_child(new St.Label({text: tag, style_class: `deck-tag deck-tag-${key}`, y_align: Clutter.ActorAlign.CENTER}));
            const value = new St.Label({style_class: 'deck-value', y_align: Clutter.ActorAlign.CENTER});
            cell.add_child(value);
            box.add_child(cell);
            this._panel[key] = value;
            this._settings.bind(PANEL_SWITCHES[key], cell, 'visible', Gio.SettingsBindFlags.GET);
        }
    }

    _buildMenu() {
        this.menu.box.add_style_class_name('deck-menu');
        this._rows = {};

        this._addTitle('DECK');
        this._looks = this._addChips();
        this._addChips([
            ['شاشة هكرات', this._actions.rain],
            ['ثيم تاني', this._actions.nextTheme],
            ['الاستوديو', this._actions.settings],
        ]);

        this._addTitle('NETWORK');
        this._graph = new St.DrawingArea({style_class: 'deck-graph', x_expand: true});
        this._graph.connect('repaint', area => this._drawGraph(area));
        const graphItem = new PopupMenu.PopupBaseMenuItem({reactive: false, can_focus: false});
        graphItem.add_child(this._graph);
        this.menu.addMenuItem(graphItem);
        this._addRow('speed', 'speed');
        this._addRow('today', 'today');
        this._addRow('month', 'month');
        this._addRow('link', 'link');
        this._addRow('ip', 'local ip', () => this._copyIp());
        this._addRow('ping', 'ping');
        this._addRow('vpn', 'vpn');

        this._addTitle('SYSTEM');
        this._addRow('cpu', 'cpu');
        this._addRow('ram', 'ram');
        this._addRow('swap', 'swap');
        this._addRow('disk', 'disk');
        this._addRow('gpu', 'gpu');
        this._addRow('load', 'load');
        this._addRow('power', 'battery');
        this._addRow('uptime', 'uptime');

        this._addTitle('TOP PROCESSES');
        for (const i of [0, 1, 2])
            this._addRow(`proc${i}`, '');
    }

    _addTitle(text) {
        const item = new PopupMenu.PopupBaseMenuItem({reactive: false, can_focus: false});
        item.add_child(new St.Label({text: `// ${text}`, style_class: 'deck-title'}));
        this.menu.addMenuItem(item);
    }

    _addChips(buttons = []) {
        const item = new PopupMenu.PopupBaseMenuItem({reactive: false, can_focus: false});
        const box = new St.BoxLayout({style_class: 'deck-chips', x_expand: true});
        item.add_child(box);
        this.menu.addMenuItem(item);
        this._fillChips(box, buttons);
        return box;
    }

    _fillChips(box, buttons) {
        box.destroy_all_children();
        for (const [label, onClick] of buttons) {
            const chip = new St.Button({label, style_class: 'deck-chip', can_focus: true});
            chip.connect('clicked', () => {
                this.menu.close();
                onClick();
            });
            box.add_child(chip);
        }
    }

    _addRow(key, name, onClick = null) {
        const item = new PopupMenu.PopupBaseMenuItem({
            reactive: onClick !== null, can_focus: onClick !== null, style_class: 'deck-row',
        });
        const label = new St.Label({text: name, style_class: 'deck-name'});
        const value = new St.Label({text: '…', style_class: 'deck-value', x_expand: true});
        item.add_child(label);
        item.add_child(value);
        if (onClick)
            item.connect('activate', onClick);
        this.menu.addMenuItem(item);
        this._rows[key] = {label, value};
    }

    _setRow(key, text, style = 'deck-ok') {
        const {value} = this._rows[key];
        value.text = text;
        value.style_class = `deck-value ${style}`;
    }

    _setPanel(key, text, style = 'deck-ok') {
        this._panel[key].text = text;
        this._panel[key].style_class = `deck-value ${style}`;
    }

    _tick() {
        const now = GLib.get_monotonic_time() / 1e6;
        const {rx, tx} = this._usage.update();
        // The first reading has no earlier one to compare with.
        const elapsed = now - this._lastTime;
        this._speed = this._lastTime ? [rx / elapsed, tx / elapsed] : [0, 0];
        this._lastTime = now;
        this._history.push(this._speed);
        if (this._history.length > GRAPH_POINTS)
            this._history.shift();

        this._cpu = this._stats.cpuPercent();
        this._temp = this._stats.cpuTemp();
        this._memory = this._stats.memory();
        const ramPercent = 100 * this._memory.used / this._memory.total;
        const today = this._usage.today();

        this._setPanel('down', pad(formatBytes(this._speed[0]), 5));
        this._setPanel('up', pad(formatBytes(this._speed[1]), 5));
        const hot = this._temp !== null && this._temp >= 90;
        this._setPanel('cpu',
            `${pad(Math.round(this._cpu), 3)}%${this._temp === null ? '' : ` ${Math.round(this._temp)}°`}`,
            hot ? 'deck-high' : level(this._cpu, 60, 85));
        this._setPanel('ram', `${pad(Math.round(ramPercent), 2)}%`, level(ramPercent, 75, 90));
        this._setPanel('use', pad(formatBytes(today[0] + today[1]), 5));

        if (this._ticks % BATTERY_EVERY === 0)
            this._stats.refreshBattery(this._cancellable);
        this._onSample({
            temp: this._temp,
            ram: ramPercent,
            battery: this._stats.battery(),
        });

        this._ticks++;
        if (this._ticks % SAVE_EVERY === 0)
            this._usage.save();
        if (this.menu.isOpen) {
            this._refreshMenu();
            if (this._ticks % DETAILS_EVERY === 0)
                this._refreshDetails();
        }
    }

    // Cheap values, updated every tick while the menu is open.
    _refreshMenu() {
        const [down, up] = this._speed;
        const today = this._usage.today();
        const month = this._usage.month();
        this._setRow('speed', `↓ ${pad(formatBytes(down), 5)}/s   ↑ ${pad(formatBytes(up), 5)}/s`);
        this._setRow('today', `↓ ${pad(formatBytes(today[0]), 5)}     ↑ ${pad(formatBytes(today[1]), 5)}`);
        this._setRow('month', `↓ ${pad(formatBytes(month[0]), 5)}     ↑ ${pad(formatBytes(month[1]), 5)}`);

        this._setRow('cpu', `${bar(this._cpu)} ${pad(Math.round(this._cpu), 3)}%`, level(this._cpu, 60, 85));
        const mem = this._memory;
        const ram = 100 * mem.used / mem.total;
        this._setRow('ram', `${bar(ram)} ${formatBytes(mem.used)} / ${formatBytes(mem.total)}`, level(ram, 75, 90));
        const swap = mem.swapTotal ? 100 * mem.swapUsed / mem.swapTotal : 0;
        this._setRow('swap', mem.swapTotal
            ? `${bar(swap)} ${formatBytes(mem.swapUsed)} / ${formatBytes(mem.swapTotal)}` : 'off', level(swap, 60, 85));
        this._setRow('load', this._stats.load());
        this._setRow('uptime', formatUptime(this._stats.uptime()));

        const battery = this._stats.battery();
        if (battery) {
            const watts = battery.watts > 0.1 ? `   ${battery.watts.toFixed(1)} W` : '';
            this._setRow('power', `${battery.percent}%   ${battery.status.toLowerCase()}${watts}`,
                battery.percent <= 15 ? 'deck-high' : battery.percent <= 30 ? 'deck-warn' : 'deck-ok');
        } else {
            this._setRow('power', 'none');
        }
        const vpns = this._stats.vpnNames();
        this._setRow('vpn', vpns.length ? vpns.join(' + ') : 'none', vpns.length ? 'deck-ok' : 'deck-dim');
        this._graph.queue_repaint();
    }

    // Values that need a command. They run only while the menu is open.
    async _refreshDetails() {
        if (this._busy)
            return;
        this._busy = true;
        const c = this._cancellable;
        const awake = this._stats.gpuAwake();
        const [route, ping, disk, top, gpu, wifi] = await Promise.all([
            run(['ip', '-4', '-j', 'route', 'show', 'default'], c),
            run(['ping', '-n', '-c1', '-W2', PING_HOST], c),
            run(['df', '-B1', '--output=used,size,pcent', '/'], c),
            run(['top', '-b', '-n2', '-d0.5', '-w200', '-o', '%CPU'], c),
            awake ? run(['nvidia-smi', '--query-gpu=utilization.gpu,temperature.gpu,memory.used,memory.total',
                '--format=csv,noheader,nounits'], c) : '',
            run(['nmcli', '-t', '-f', 'NAME,TYPE,DEVICE', 'connection', 'show', '--active'], c),
        ]);
        this._busy = false;
        if (c.is_cancelled())
            return;

        let gateway = null;
        try {
            gateway = JSON.parse(route)[0];
        } catch {
            // No default route: offline.
        }
        this._ip = gateway?.prefsrc ?? null;
        const connection = wifi.split('\n').map(l => l.split(':')).find(f => f.at(-1) === gateway?.dev);
        this._setRow('link', gateway ? `${connection?.[0] ?? '?'}  (${gateway.dev})` : 'offline', gateway ? 'deck-ok' : 'deck-high');
        this._setRow('ip', this._ip ? `${this._ip}   ⧉ copy` : 'none', this._ip ? 'deck-ok' : 'deck-dim');

        const ms = ping.match(/time=([\d.]+)/)?.[1];
        this._setRow('ping', ms ? `${ms} ms   ${PING_HOST}` : 'no reply', ms ? level(Number(ms), 120, 300) : 'deck-high');

        const [used, size, percent] = disk.trim().split('\n').at(-1).trim().split(/\s+/).map(v => parseInt(v));
        if (size)
            this._setRow('disk', `${bar(percent)} ${formatBytes(used)} / ${formatBytes(size)}`, level(percent, 80, 92));

        const [util, temp, vram, vramTotal] = gpu.trim().split(',').map(v => parseInt(v));
        if (!awake)
            this._setRow('gpu', 'asleep', 'deck-dim');
        else if (Number.isNaN(util) || util === undefined)
            this._setRow('gpu', 'unavailable', 'deck-dim');
        else
            this._setRow('gpu', `${util}%   ${temp}°   ${formatBytes(vram * 1048576)} / ${formatBytes(vramTotal * 1048576)}`, level(temp, 75, 87));

        // The second block of top is the live one, the first is since boot.
        const processes = (top.split(/^top - /m).at(-1) ?? '').split('\n')
            .slice(1).map(l => l.trim().split(/\s+/))
            .filter(f => /^\d+$/.test(f[0]) && f.length >= 12 && f[11] !== 'top');
        for (const i of [0, 1, 2]) {
            const p = processes[i];
            this._rows[`proc${i}`].label.text = p ? p[11].slice(0, 15) : '';
            this._setRow(`proc${i}`, p ? `cpu ${pad(p[8], 5)}%   ram ${pad(p[9], 4)}%` : '');
        }
    }

    _copyIp() {
        if (!this._ip)
            return;
        St.Clipboard.get_default().set_text(St.ClipboardType.CLIPBOARD, this._ip);
        Main.notify('MSB Studio', `Copied ${this._ip}`);
    }

    _drawGraph(area) {
        const cr = area.get_context();
        const [width, height] = area.get_surface_size();
        const peak = Math.max(10240, ...this._history.map(([d, u]) => Math.max(d, u)));
        const step = width / (GRAPH_POINTS - 1);
        const start = GRAPH_POINTS - this._history.length;
        const theme = currentTheme(this._settings);
        for (const [index, colour] of [theme.accent, theme.second].entries()) {
            const [r, g, b] = toRgb(colour).map(value => value / 255);
            this._history.forEach((point, i) => {
                cr.lineTo((start + i) * step, height - 2 - (height - 4) * point[index] / peak);
            });
            cr.setSourceRGBA(r, g, b, 1);
            cr.setLineWidth(1.5);
            cr.strokePreserve();
            cr.lineTo(width, height);
            cr.lineTo(start * step, height);
            cr.closePath();
            cr.setSourceRGBA(r, g, b, 0.15);
            cr.fill();
        }
        cr.$dispose();
    }

    // Also runs when the shell itself removes the bar, for example at logout.
    _stop() {
        GLib.source_remove(this._timer);
        this._cancellable.cancel();
        this._usage.save();
    }
});
