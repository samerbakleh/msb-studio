// Plays the shaders on windows when they open and close.
import Clutter from 'gi://Clutter';
import Cogl from 'gi://Cogl';
import GObject from 'gi://GObject';
import Shell from 'gi://Shell';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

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
            this._setFloats('uAccent', accent);
            this._setFloats('uSeed', [Math.random()]);
        }

        vfunc_build_pipeline() {
            this.add_glsl_snippet(Cogl.SnippetHook.FRAGMENT, `${COMMON}\n${functions}`, body, false);
        }

        _setFloats(uniform, values) {
            this.set_uniform_float(this.get_uniform_location(uniform), values.length, values);
        }

        get progress() {
            return this._progress;
        }

        set progress(value) {
            this._progress = value;
            this._setFloats('uProgress', [value]);
            const actor = this.get_actor();
            if (actor)
                this._setFloats('uSize', [actor.width, actor.height]);
            this.queue_repaint();
        }

        setTime(seconds) {
            this._setFloats('uTime', [seconds]);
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

export class WindowAnimator {
    constructor(settings, getAccent, isPaused) {
        this._settings = settings;
        this._getAccent = getAccent;
        this._isPaused = isPaused;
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
    }

    disable() {
        // Deleting our own property uncovers the original method again.
        delete Main.wm._shouldAnimateActor;
        global.get_window_actors().forEach(actor => this._stop(actor));
    }

    // Shows the opening effect on a window that is already open.
    preview(window) {
        const EffectClass = this._pick(this._settings.get_string('open-effect'));
        const actor = window?.get_compositor_private();
        if (EffectClass && actor)
            this._play(actor, EffectClass, true);
    }

    _prepare(actor, stack) {
        if (this._isPaused())
            return;
        const opening = stack.includes('_mapWindow@');
        if (!opening && !stack.includes('_destroyWindow@'))
            return;
        const EffectClass = this._pick(this._settings.get_string(opening ? 'open-effect' : 'close-effect'));
        if (!EffectClass)
            return;

        actor.ease = options => {
            delete actor.ease;
            try {
                this._play(actor, EffectClass, opening, options.onStopped);
            } catch (e) {
                console.warn(`MSB Studio: effect failed, using the normal animation: ${e.message}`);
                this._stop(actor);
                actor.ease(options);
            }
        };
    }

    _pick(name) {
        if (name === 'random') {
            const all = names('animations', '.glsl');
            name = all[Math.floor(Math.random() * all.length)];
        }
        return effectClass('animations', name);
    }

    // Removing an effect while its animation still runs crashes the whole shell, so the animation always goes first.
    _stop(actor) {
        actor.remove_transition(PROGRESS);
        actor.remove_effect_by_name(EFFECT_NAME);
    }

    _play(actor, EffectClass, opening, onStopped) {
        this._stop(actor);
        const effect = new EffectClass(this._getAccent());
        actor.add_effect_with_name(EFFECT_NAME, effect);
        effect.progress = opening ? 0 : 1;
        actor.set({opacity: 255, scale_x: 1, scale_y: 1});

        actor.ease_property(PROGRESS, opening ? 1 : 0, {
            duration: this._settings.get_int('effect-duration'),
            mode: opening ? Clutter.AnimationMode.EASE_OUT_SINE : Clutter.AnimationMode.EASE_IN_SINE,
            onStopped: () => {
                actor.remove_effect_by_name(EFFECT_NAME);
                onStopped?.();
            },
        });
    }
}
