// Turns the chosen theme into shell CSS. The studio takes care of apps, icons and the wallpaper.
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';

import {currentTheme, toRgb} from './library.js';

const STYLE_KEYS = ['theme', 'surface-opacity', 'corner-radius'];

function buildCss(theme, opacity, radius) {
    const accent = alpha => `rgba(${toRgb(theme.accent).join(', ')}, ${alpha})`;
    const surface = `rgba(${toRgb(theme.surface).join(', ')}, ${opacity})`;
    return `
#panel { background-color: ${surface}; }
#panel .panel-button { color: ${theme.text}; border-radius: 10px; }
/* Yaru paints the button state with an inset shadow, so that is what has to change. */
#panel .panel-button:hover { box-shadow: inset 0 0 0 100px ${accent(0.16)}; }
#panel .panel-button:active, #panel .panel-button:checked { box-shadow: inset 0 0 0 100px ${accent(0.26)}; }

.popup-menu-content, .quick-settings {
  background-color: ${surface}; border: 1px solid ${accent(0.35)}; border-radius: ${radius}px;
}
.popup-menu-item { border-radius: ${Math.min(radius, 10)}px; }
#dashtodockContainer.bottom #dash .dash-background, .switcher-list {
  background-color: ${surface}; border: 1px solid ${accent(0.35)}; border-radius: ${radius + 2}px;
}
.osd-window { background-color: ${surface}; border: 1px solid ${accent(0.35)}; }

.deck-panel, .deck-menu, .deck-login { font-family: JetBrainsMono Nerd Font, monospace; }
.deck-panel { font-size: 12px; font-weight: 600; }
.deck-cell { padding: 0 7px; spacing: 5px; }
.deck-tag, .deck-name, .deck-dim { color: ${mixWithText(theme)}; }
.deck-tag-down { color: ${theme.accent}; }
.deck-tag-up { color: ${theme.second}; }
.deck-ok { color: ${theme.text}; }
.deck-warn { color: #FFC14D; }
.deck-high { color: #FF5C6C; }

.deck-menu { font-size: 12px; min-width: 420px; }
.deck-title { color: ${theme.accent}; font-weight: 700; }
.deck-row { padding-top: 2px; padding-bottom: 2px; }
.deck-name { min-width: 120px; }
.deck-graph { height: 56px; background-color: ${accent(0.07)}; border-radius: 6px; }
.deck-chips { spacing: 6px; }
.deck-chip {
  padding: 5px 12px; border-radius: 99px; color: ${theme.text};
  background-color: ${accent(0.12)}; border: 1px solid ${accent(0.3)};
}
.deck-chip:hover, .deck-chip:focus { background-color: ${accent(0.35)}; }

.deck-login { background-color: ${surface}; }
.deck-login-text { font-size: 17px; color: ${theme.accent}; }
`;
}

function mixWithText(theme) {
    const text = toRgb(theme.text);
    const surface = toRgb(theme.surface);
    return `rgb(${text.map((value, i) => Math.round(value * 0.6 + surface[i] * 0.4)).join(', ')})`;
}

export class Styler {
    constructor(settings) {
        this._settings = settings;
        this._version = 0;
    }

    enable() {
        this.reload();
        this._handlers = STYLE_KEYS.map(key => this._settings.connect(`changed::${key}`, () => this.reload()));
    }

    disable() {
        this._handlers.forEach(id => this._settings.disconnect(id));
        this._unloadCss();
    }

    reload() {
        this._unloadCss();
        const css = buildCss(currentTheme(this._settings),
            this._settings.get_int('surface-opacity') / 100, this._settings.get_int('corner-radius'));
        const folder = GLib.build_filenamev([GLib.get_user_cache_dir(), 'msb-studio']);
        GLib.mkdir_with_parents(folder, 0o700);
        // Two names in turn, because the shell remembers a stylesheet by its file name.
        this._version = 1 - this._version;
        this._file = Gio.File.new_for_path(`${folder}/style-${this._version}.css`);
        GLib.file_set_contents(this._file.get_path(), css);
        this._shellTheme().load_stylesheet(this._file);
    }

    _unloadCss() {
        if (this._file)
            this._shellTheme().unload_stylesheet(this._file);
        this._file = null;
    }

    _shellTheme() {
        return St.ThemeContext.get_for_stage(global.stage).get_theme();
    }
}
