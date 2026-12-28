// Plays the shaders on windows when they open, close, get minimized and come back.
import Clutter from 'gi://Clutter';
import Cogl from 'gi://Cogl';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import Shell from 'gi://Shell';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

import {iconPlace} from './dock.js';
import {COMMON, names, shader} from './library.js';

const EFFECT_NAME = 'msb-studio';
const PROGRESS = `@effects.${EFFECT_NAME}.progress`;
const classes = new Map();

// The shell keeps one compiled shader per class, so every effect needs its own class.
function createEffectClass({functions, body}) {
    return GObject.registerClass({
        GTypeName: `MsbStudioEffect${classes.size}`,
        Properties: {
            'progress': GObject.ParamSpec.double('progress', '', '', GObject.ParamFlags.READWRITE, 0, 1, 0),
        },
    }, class extends Shell.GLSLEffect {
        _init(accent) {
            super._init();
            this._progress = 0;
            this.setFloats('uAccent', accent);
            this.setFloats('uSeed', [Math.random()]);
            this.setFloats('uOpening', [1]);
        }

        vfunc_build_pipeline() {
            this.add_glsl_snippet(Cogl.SnippetHook.FRAGMENT, `${COMMON}\n${functions}`, body, false);
        }

        // size is the number of parts of each value, for lists of points.
        setFloats(uniform, values, size = values.length) {
            this.set_uniform_float(this.get_uniform_location(uniform), size, values);
        }

        get progress() {
            return this._progress;
        }

        set progress(value) {
            this._progress = value;
            this.setFloats('uProgress', [value]);
            const actor = this.get_actor();
            if (actor)
                this.setFloats('uSize', [actor.width, actor.height]);
            this.queue_repaint();
        }

        setTime(seconds) {
            this.setFloats('uTime', [seconds]);
        }
    });
}

// Finds the class for an effect in the library. A changed file gets a new class.
export function effectClass(kind, name) {
    const code = shader(kind, name);
    if (!code)
        return null;
    const key = `${code.functions}${code.body}`;
    if (!classes.has(key))
        classes.set(key, createEffectClass(code));
    return classes.get(key);
}

// The method of the window manager that asks for the animation: [setting, whether the window comes]
const MOMENTS = {
    '_mapWindow@': ['open', true],
    '_destroyWindow@': ['close', false],
    '_minimizeWindow@': ['minimize', false],
    '_unminimizeWindow@': ['minimize', true],
};
const RESUME_WITHIN = 100000;   // microseconds

export class WindowAnimator {
    constructor(settings, getAccent, isPaused) {
        this._settings = settings;
        this._getAccent = getAccent;
        this._isPaused = isPaused;
        this._flights = new Map();      // window actor: its flight
        this._last = null;              // the flight that was stopped last, so its opposite can go on from there
    }

    enable() {
        // The window manager asks _shouldAnimateActor right before each animation and then
        // calls actor.ease(). Swapping that single call keeps all its bookkeeping intact.
        this._original = Main.wm._shouldAnimateActor;
        const animator = this;
        Main.wm._shouldAnimateActor = function (actor, types) {
            const animate = animator._original.call(this, actor, types);
            if (animate)
                animator._prepare(actor, new Error().stack);
            return animate;
        };
        // The shell ends its animation by itself when another one has to start.
        this._killHandler = global.window_manager.connect('kill-window-effects', (_wm, actor) => this._stop(actor));
    }

    disable() {
        // Deleting our own property uncovers the original method again.
        delete Main.wm._shouldAnimateActor;
        global.window_manager.disconnect(this._killHandler);
        [...this._flights.keys(), ...global.get_window_actors()].forEach(actor => this._stop(actor));
    }

    // Shows an effect on a window that is already open. It goes first, when the effect is for leaving.
    preview(window, moment = 'open') {
        const effect = this._pick(this._settings.get_string(`${moment}-effect`), moment);
        const actor = window?.get_compositor_private();
        if (!effect || !actor)
            return;
        const come = () => this._play(actor, effect, true, moment);
        if (moment === 'open')
            come();
        else
            this._play(actor, effect, false, moment, finished => finished && come());
    }

    _prepare(actor, stack) {
        if (this._isPaused())
            return;
        const caller = Object.keys(MOMENTS).find(name => stack.includes(name));
        if (!caller)
            return;
        const [moment, opening] = MOMENTS[caller];
        const effect = this._pick(this._settings.get_string(`${moment}-effect`), moment);
        if (!effect)
            return;

        actor.ease = options => {
            delete actor.ease;
            try {
                this._play(actor, effect, opening, moment, options.onStopped);
            } catch (e) {
                console.warn(`MSB Studio: effect failed, using the normal animation: ${e.message}`);
                this._stop(actor);
                actor.ease(options);
            }
        };
    }

    // Effects that fly to the dock can be used for opening and closing too.
    _pick(name, moment) {
        if (name === 'random') {
            const all = names(moment === 'minimize' ? 'minimize' : 'animations', '.glsl');
            name = all[Math.floor(Math.random() * all.length)];
        }
        const flying = effectClass('minimize', name);
        const EffectClass = flying ?? effectClass('animations', name);
        return EffectClass ? {EffectClass, flies: !!flying} : null;
    }

    // Removing an effect while its animation still runs crashes the whole shell, so the animation always goes first.
    _stop(actor) {
        const flight = this._flights.get(actor);
        if (flight) {
            this._last = {actor, time: GLib.get_monotonic_time(), progress: flight.effect.progress,
                EffectClass: flight.effect.constructor, curve: flight.curve};
            flight.canvas.remove_transition(PROGRESS);
        }
        actor.remove_transition(PROGRESS);
        actor.remove_effect_by_name(EFFECT_NAME);
    }

    _play(actor, {EffectClass, flies}, opening, moment, onStopped) {
        this._stop(actor);
        actor.set({scale_x: 1, scale_y: 1});
        const duration = this._settings.get_int(moment === 'minimize' ? 'minimize-duration' : 'effect-duration');
        if (flies) {
            this._fly(actor, EffectClass, opening, duration, onStopped);
            return;
        }
        const effect = new EffectClass(this._getAccent());
        effect.setFloats('uOpening', [opening ? 1 : 0]);
        actor.add_effect_with_name(EFFECT_NAME, effect);
        effect.progress = opening ? 0 : 1;
        actor.opacity = 255;
        this._run(actor, opening, duration, finished => {
            actor.remove_effect_by_name(EFFECT_NAME);
            onStopped?.(finished);
        });
    }

    _run(target, opening, duration, onStopped) {
        target.ease_property(PROGRESS, opening ? 1 : 0, {
            duration,
            mode: opening ? Clutter.AnimationMode.EASE_OUT_SINE : Clutter.AnimationMode.EASE_IN_SINE,
            onStopped,
        });
    }

    // The window itself becomes invisible. A picture of it flies over a canvas as large as the monitor.
    _fly(actor, EffectClass, opening, duration, onStopped) {
        const window = actor.meta_window;
        const {monitors, primaryMonitor} = Main.layoutManager;
        const monitor = monitors[window.get_monitor()] ?? primaryMonitor;
        const frame = window.get_frame_rect();
        const buffer = window.get_buffer_rect();
        const {rect, side} = iconPlace(window, monitor);

        const canvas = new Clutter.Actor({
            x: monitor.x, y: monitor.y, width: monitor.width, height: monitor.height, clip_to_allocation: true,
        });
        canvas.add_child(new Clutter.Clone({
            source: actor, x: buffer.x - monitor.x, y: buffer.y - monitor.y, width: actor.width, height: actor.height,
        }));
        const effect = new EffectClass(this._getAccent());
        effect.setFloats('uWindow', place(frame, monitor, side));
        effect.setFloats('uIcon', place(rect, monitor, side));
        effect.setFloats('uSide', [side]);
        canvas.add_effect_with_name(EFFECT_NAME, effect);

        // A window that is called back halfway turns around where it is.
        const last = this._last;
        const resumes = last?.actor === actor && last.EffectClass === EffectClass &&
            GLib.get_monotonic_time() - last.time < RESUME_WITHIN;
        this._last = null;
        const curve = resumes ? last.curve : opening ? 1 : 0;
        effect.setFloats('uOpening', [curve]);
        effect.progress = resumes ? last.progress : opening ? 0 : 1;

        actor.set({opacity: 0, x: buffer.x, y: buffer.y});
        global.window_group.add_child(canvas);
        const gone = actor.connect('destroy', () => this._stop(actor));
        this._flights.set(actor, {canvas, effect, curve});
        const left = opening ? 1 - effect.progress : effect.progress;
        this._run(canvas, opening, Math.max(duration * left, 1), finished => {
            this._flights.delete(actor);
            actor.disconnect(gone);
            actor.opacity = 255;
            onStopped?.(finished);
            canvas.destroy();
        });
    }
}

// A rectangle as parts of the monitor, turned so that the dock is at the bottom. See spin() in common.glsl.
function place(rect, monitor, side) {
    const x = (rect.x - monitor.x) / monitor.width;
    const y = (rect.y - monitor.y) / monitor.height;
    const w = rect.width / monitor.width;
    const h = rect.height / monitor.height;
    return [[x, y, w, h], [x, 1 - y - h, w, h], [y, 1 - x - w, h, w], [y, x, h, w]][side];
}
