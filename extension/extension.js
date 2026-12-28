// Connects the parts: settings -> theme, window effects, top bar, alerts and toys.
import Gio from 'gi://Gio';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

import {SmartAlerts} from './lib/alerts.js';
import {DeckIndicator} from './lib/bar.js';
import {DockBounce} from './lib/dock.js';
import {WindowAnimator} from './lib/effects.js';
import {Motion} from './lib/motion.js';
import {WobblyWindows} from './lib/wobbly.js';
import {STUDIO, currentTheme, names, title, toRgb} from './lib/library.js';
import {showIntro, showScreen} from './lib/show.js';
import {Styler} from './lib/styler.js';

// The shell also enables extensions after unlocking the screen. The intro is for login only.
let introPlayed = false;

const next = (list, current) => list[(list.indexOf(current) + 1) % list.length];

export default class MsbStudio extends Extension {
    enable() {
        this._settings = this.getSettings();
        this._actions = {
            rain: () => this._playOverlay(() => showScreen(this._settings.get_string('screen-effect'), this._accent())),
            intro: () => this._playOverlay(showIntro),
            look: name => this._deck('look', name, 'looks'),
            nextLook: () => this._deck('look', next(names('looks', '.json'), this._settings.get_string('look')), 'looks'),
            nextTheme: () => this._deck('theme', next(names('themes', '.json'), this._settings.get_string('theme')), 'themes'),
            settings: () => this._start(`${STUDIO}/msb-studio`),
            preview: () => this._animator.preview(global.display.focus_window),
            'preview-close': () => this._animator.preview(global.display.focus_window, 'close'),
            'preview-minimize': () => this._animator.preview(global.display.focus_window, 'minimize'),
            reload: () => this._styler.reload(),
        };

        this._styler = new Styler(this._settings);
        this._styler.enable();
        this._alerts = new SmartAlerts(this._settings);
        this._animator = new WindowAnimator(this._settings, () => this._accent(), () => this._alerts.savingPower);
        this._animator.enable();
        this._addIndicator();
        this._setMotion();
        this._setExtras();

        this._handlers = [
            this._settings.connect('changed::motion', () => this._setMotion()),
            this._settings.connect('changed::wobbly', () => this._setExtras()),
            this._settings.connect('changed::dock-bounce', () => this._setExtras()),
            this._settings.connect('changed::bar-side', () => this._addIndicator()),
            this._settings.connect('changed::command', () => this._runCommand()),
        ];
        // A wallpaper chosen in the system settings can recolour the desktop too.
        this._background = new Gio.Settings({schema_id: 'org.gnome.desktop.background'});
        this._backgroundHandler = this._background.connect('changed::picture-uri-dark', () => {
            if (this._settings.get_boolean('auto-colour'))
                this._start(`${STUDIO}/deck`, 'colours');
        });
        this._keys = {
            'key-next-theme': this._actions.nextTheme,
            'key-rain': this._actions.rain,
            'key-next-scene': this._actions.nextLook,
            'key-settings': this._actions.settings,
        };
        for (const [key, action] of Object.entries(this._keys)) {
            Main.wm.addKeybinding(key, this._settings, Meta.KeyBindingFlags.IGNORE_AUTOREPEAT,
                Shell.ActionMode.NORMAL | Shell.ActionMode.OVERVIEW, action);
        }
        this._introAfterLogin();
    }

    disable() {
        if (this._startupHandler)
            Main.layoutManager.disconnect(this._startupHandler);
        this._startupHandler = null;
        Object.keys(this._keys).forEach(key => Main.wm.removeKeybinding(key));
        this._handlers.forEach(id => this._settings.disconnect(id));
        this._background.disconnect(this._backgroundHandler);
        this._overlay?.close(false);
        this._indicator?.destroy();
        this._wobbly?.destroy();
        this._bounce?.destroy();
        this._animator.disable();
        this._motion.destroy();
        this._wobbly = this._bounce = this._motion = null;
        this._alerts.destroy();
        this._styler.disable();
        this._indicator = this._animator = this._alerts = this._styler = this._background = this._settings = null;
    }

    _accent() {
        return toRgb(currentTheme(this._settings).accent).map(value => value / 255);
    }

    _setMotion() {
        this._motion?.destroy();
        this._motion = new Motion(this._settings.get_string('motion'));
    }

    _setExtras() {
        this._wobbly?.destroy();
        this._wobbly = this._settings.get_boolean('wobbly') ? new WobblyWindows(() => this._accent()) : null;
        this._bounce?.destroy();
        this._bounce = this._settings.get_boolean('dock-bounce') ? new DockBounce() : null;
    }

    _addIndicator() {
        this._indicator?.destroy();
        this._indicator = new DeckIndicator(this._settings, this._actions, sample => this._alerts.check(sample));
        const side = this._settings.get_string('bar-side') === 'right' ? 'right' : 'left';
        Main.panel.addToStatusArea(this.uuid, this._indicator, side === 'left' ? 1 : 0, side);
    }

    // The studio writes "rain|123" to run actions.rain. The number makes every request a change.
    _runCommand() {
        const name = this._settings.get_string('command').split('|')[0];
        if (['rain', 'intro', 'settings', 'preview', 'preview-close', 'preview-minimize', 'reload'].includes(name))
            this._actions[name]();
    }

    _deck(command, name, kind) {
        this._start(`${STUDIO}/deck`, command, name);
        Main.osdWindowManager.showAll(Gio.ThemedIcon.new('preferences-desktop-appearance-symbolic'), title(kind, name));
    }

    _start(...command) {
        try {
            const launcher = Gio.SubprocessLauncher.new(Gio.SubprocessFlags.NONE);
            launcher.spawnv(command);
        } catch (e) {
            Main.notifyError('MSB Studio', e.message);
        }
    }

    _introAfterLogin() {
        if (introPlayed)
            return;
        introPlayed = true;
        if (!this._settings.get_boolean('login-show'))
            return;
        if (!Main.layoutManager._startingUp) {
            this._actions.intro();
            return;
        }
        this._startupHandler = Main.layoutManager.connect('startup-complete', () => {
            Main.layoutManager.disconnect(this._startupHandler);
            this._startupHandler = null;
            this._actions.intro();
        });
    }

    _playOverlay(create) {
        if (this._overlay) {
            this._overlay.close();
            return;
        }
        Main.overview.hide();
        this._overlay = create();
        if (this._overlay) {
            this._overlay.onClosed = () => {
                this._overlay = null;
            };
        }
    }
}
