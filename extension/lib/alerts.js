// Watches the machine and speaks up only when something needs attention.
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

import {randomLine} from './library.js';
import {run} from './stats.js';

const HOT_FOR_SECONDS = 20;
const REPEAT_AFTER_SECONDS = 15 * 60;
const RAM_LIMIT = 92;
const LOW_BATTERY = 20;

export class SmartAlerts {
    constructor(settings) {
        this._settings = settings;
        this._hotSeconds = 0;
        this._lastShown = {};
        this._network = Gio.NetworkMonitor.get_default();
        this._online = this._network.network_available;
        this._networkHandler = this._network.connect('network-changed', () => this._checkNetwork());
    }

    destroy() {
        this._network.disconnect(this._networkHandler);
    }

    // On a low battery the window effects step aside to save power.
    get savingPower() {
        return this._lowBattery ?? false;
    }

    check({temp, ram, battery}) {
        this._lowBattery = battery?.status === 'Discharging' && battery.percent <= LOW_BATTERY;

        this._hotSeconds = temp !== null && temp >= this._settings.get_int('heat-limit') ? this._hotSeconds + 1 : 0;
        if (this._hotSeconds >= HOT_FOR_SECONDS)
            this._reportHeat(temp);
        if (ram >= RAM_LIMIT) {
            this._show('ram', 'الرام على آخرها 🧠',
                `${Math.round(ram)}% مشغولة. ${randomLine('ram')}`);
        }
        if (this._lowBattery)
            this._show('battery', 'البطارية جوعانة 🔋', `ضل ${battery.percent}%. وقفت أنيميشن النوافذ للتوفير.`);
        this._checkBedtime();
    }

    async _reportHeat(temp) {
        if (!this._isDue('heat'))
            return;
        this._lastShown.heat = GLib.get_monotonic_time();
        const top = await run(['ps', '-eo', 'comm', '--sort=-%cpu', '--no-headers'], null);
        const culprit = top.split('\n')[0].trim();
        this._show('heat', `المعالج صار ${Math.round(temp)}° 🔥`,
            randomLine('heat') +
            (culprit ? ` المتهم الأول: ${culprit}` : ''), true);
    }

    _checkNetwork() {
        const online = this._network.network_available;
        if (online === this._online)
            return;
        this._online = online;
        if (online)
            this._show('online', 'رجع النت 🌐', 'فيك تكمّل git push.', true);
        else
            this._show('offline', 'راح النت 📡', 'مو DNS هالمرة. يمكن.', true);
    }

    _checkBedtime() {
        const hour = GLib.DateTime.new_now_local().get_hour();
        if (this._settings.get_boolean('bedtime') && hour >= 2 && hour < 5) {
            this._show('bedtime', 'لسا صاحي؟ 🌙', randomLine('bedtime'), false, 3 * 3600);
        }
    }

    _isDue(kind, wait = REPEAT_AFTER_SECONDS) {
        const last = this._lastShown[kind];
        return last === undefined || GLib.get_monotonic_time() - last > wait * 1e6;
    }

    _show(kind, title, body, force = false, wait = REPEAT_AFTER_SECONDS) {
        if (!this._settings.get_boolean('smart-alerts') || !force && !this._isDue(kind, wait))
            return;
        this._lastShown[kind] = GLib.get_monotonic_time();
        Main.notify(title, body);
    }
}
