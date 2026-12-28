// Knows where the icons of the dock are, and lets them jump while an app starts.
import Clutter from 'gi://Clutter';
import Shell from 'gi://Shell';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

const DOCK = 'dashtodockContainer';     // Ubuntu Dock and Dash to Dock
const FALLBACK_SIZE = 48;
const JUMP_HEIGHT = 0.42;               // of the icon
const JUMP_TIME = 260;
const MAX_JUMPS = 8;

function findIcon(actor, app, depth = 0) {
    if (actor.app === app && actor.mapped)
        return actor;
    if (depth > 14)
        return null;
    for (const child of actor.get_children()) {
        const icon = findIcon(child, app, depth + 1);
        if (icon)
            return icon;
    }
    return null;
}

function dockIcon(app) {
    if (!app)
        return null;
    for (const actor of Main.uiGroup.get_children()) {
        const icon = actor.name === DOCK ? findIcon(actor, app) : null;
        if (icon)
            return icon;
    }
    return null;
}

// Returns the icon's rectangle, and the side of the monitor that it is on: 0 bottom, 1 top, 2 left, 3 right.
export function iconPlace(window, monitor) {
    let [known, rect] = window.get_icon_geometry();
    if (!known || !rect.width || !rect.height) {
        const icon = dockIcon(Shell.WindowTracker.get_default().get_window_app(window));
        if (icon) {
            const [x, y] = icon.get_transformed_position();
            const [width, height] = icon.get_transformed_size();
            rect = {x, y, width, height};
        } else {
            rect = {x: monitor.x + (monitor.width - FALLBACK_SIZE) / 2, y: monitor.y + monitor.height - FALLBACK_SIZE,
                width: FALLBACK_SIZE, height: FALLBACK_SIZE};
        }
    }
    // A hidden dock waits outside of the monitor. Its icons are used as if they were at the edge.
    const {width, height} = rect;
    const x = Math.min(Math.max(rect.x, monitor.x), monitor.x + monitor.width - width);
    const y = Math.min(Math.max(rect.y, monitor.y), monitor.y + monitor.height - height);
    const gaps = [monitor.y + monitor.height - y - height, y - monitor.y, x - monitor.x, monitor.x + monitor.width - x - width];
    return {rect: {x, y, width, height}, side: gaps.indexOf(Math.min(...gaps))};
}

// Works for apps that have their place in the dock before they run.
export class DockBounce {
    constructor() {
        this._jumping = new Map();      // app: {picture, copy, gone}
        this._apps = Shell.AppSystem.get_default();
        this._handler = this._apps.connect('app-state-changed', (_system, app) => {
            if (app.state === Shell.AppState.STARTING)
                this._start(app);
        });
    }

    destroy() {
        this._apps.disconnect(this._handler);
        [...this._jumping.keys()].forEach(app => this._end(app));
    }

    // The dock would cut off an icon that leaves it, so a copy jumps above everything.
    _start(app) {
        const picture = dockIcon(app)?.get_first_child();
        if (!picture || this._jumping.has(app))
            return;
        const [x, y] = picture.get_transformed_position();
        const copy = new Clutter.Clone({source: picture, x, y, width: picture.width, height: picture.height});
        Main.uiGroup.add_child(copy);
        picture.opacity = 0;
        this._jumping.set(app, {picture, copy, gone: picture.connect('destroy', () => this._end(app, true))});
        this._jump(app, 0);
    }

    _jump(app, count) {
        const {copy} = this._jumping.get(app);
        const step = (translation_y, mode, next) => copy.ease({
            translation_y, mode, duration: JUMP_TIME, onStopped: finished => finished && this._jumping.has(app) && next(),
        });
        step(-copy.height * JUMP_HEIGHT, Clutter.AnimationMode.EASE_OUT_SINE, () =>
            step(0, Clutter.AnimationMode.EASE_IN_SINE, () => {
                if (app.state === Shell.AppState.STARTING && count < MAX_JUMPS)
                    this._jump(app, count + 1);
                else
                    this._end(app);
            }));
    }

    _end(app, pictureGone = false) {
        const {picture, copy, gone} = this._jumping.get(app);
        this._jumping.delete(app);
        if (!pictureGone) {
            picture.disconnect(gone);
            picture.opacity = 255;
        }
        copy.destroy();
    }
}
