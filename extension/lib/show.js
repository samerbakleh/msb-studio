// Full screen toys: the hacker screens and the intro after login. Any key or click ends them.
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

import {effectClass} from './effects.js';
import {textLines} from './library.js';
import {SystemStats} from './stats.js';

const SCREEN_FRAME_MS = 33;
const SCREEN_MAX_SECONDS = 600;
const TYPE_MS = 9;
const FADE_MS = 350;

// Covers the screen and takes the keyboard until close() is called.
class Overlay {
    constructor(styleClass) {
        this.actor = new St.Widget({
            style_class: styleClass, reactive: true, can_focus: true,
            width: global.stage.width, height: global.stage.height,
        });
        Main.layoutManager.addTopChrome(this.actor);
        this._timers = new Set();
        this._grab = Main.pushModal(this.actor);
        this.actor.connect('key-press-event', () => this._onInput());
        this.actor.connect('button-press-event', () => this._onInput());
        this.actor.connect('touch-event', () => this._onInput());
        this.actor.grab_key_focus();
    }

    _onInput() {
        this.close();
        return Clutter.EVENT_STOP;
    }

    every(milliseconds, callback) {
        const id = GLib.timeout_add(GLib.PRIORITY_DEFAULT, milliseconds, () => {
            if (callback() !== false)
                return GLib.SOURCE_CONTINUE;
            this._timers.delete(id);
            return GLib.SOURCE_REMOVE;
        });
        this._timers.add(id);
    }

    after(milliseconds, callback) {
        this.every(milliseconds, () => {
            callback();
            return false;
        });
    }

    // Gives the keyboard back at once, then fades out.
    close(animate = true) {
        if (this._closed)
            return;
        this._closed = true;
        Main.popModal(this._grab);
        const finish = () => {
            this._timers.forEach(id => GLib.source_remove(id));
            this._timers.clear();
            this.actor.destroy();
            this.onClosed?.();
        };
        if (animate)
            this.actor.ease({opacity: 0, duration: FADE_MS, onStopped: finish});
        else
            finish();
    }
}

// Returns null when the effect does not exist.
export function showScreen(name, accent) {
    const EffectClass = effectClass('screens', name);
    if (!EffectClass)
        return null;
    const overlay = new Overlay('');
    overlay.actor.style = 'background-color: black;';
    const effect = new EffectClass(accent);
    overlay.actor.add_effect_with_name('screen', effect);
    effect.progress = 1;
    const start = GLib.get_monotonic_time();
    overlay.every(SCREEN_FRAME_MS, () => {
        const seconds = (GLib.get_monotonic_time() - start) / 1e6;
        effect.setTime(seconds);
        effect.queue_repaint();
        if (seconds > SCREEN_MAX_SECONDS)
            overlay.close();
    });
    return overlay;
}

// Fills the {places} in the user's intro text with live numbers.
function introText() {
    const stats = new SystemStats();
    const memory = stats.memory();
    const temp = stats.cpuTemp();
    const values = {
        user: GLib.get_user_name(),
        os: GLib.get_os_info('PRETTY_NAME') ?? 'linux',
        ram: ((memory.total - memory.used) / 2 ** 30).toFixed(1),
        temp: temp === null ? '?' : Math.round(temp),
        vpn: stats.vpnNames().join(' + ') || 'none, walking in the open',
    };
    return textLines('intro').join('\n').replace(/\{(\w+)\}/g, (place, key) => values[key] ?? place);
}

export function showIntro() {
    const overlay = new Overlay('deck-login');
    const label = new St.Label({style_class: 'deck-login-text', x: 90, y: 90});
    overlay.actor.add_child(label);
    const text = introText();
    let shown = 0;
    overlay.every(TYPE_MS, () => {
        shown += 2;
        label.text = `${text.slice(0, shown)}█`;
        if (shown < text.length)
            return true;
        overlay.after(700, () => overlay.close());
        return false;
    });
    return overlay;
}
