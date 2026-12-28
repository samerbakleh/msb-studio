// Gives every movement of the desktop another feeling: maximizing, workspaces, the overview, menus.
import Clutter from 'gi://Clutter';
import St from 'gi://St';

const {AnimationMode} = Clutter;
const FEELINGS = {
    mac: {mode: AnimationMode.EASE_OUT_QUINT, stretch: 1.7},        // fast start, very soft landing
    quick: {mode: AnimationMode.EASE_OUT_EXPO, stretch: 1.0},
    bouncy: {mode: AnimationMode.EASE_OUT_QUINT, stretch: 1.6, resize: AnimationMode.EASE_OUT_BACK},
};
// Only the everyday curves are replaced. Fades and special movements keep their own.
const EVERYDAY = [AnimationMode.EASE_OUT_QUAD, AnimationMode.EASE_OUT_CUBIC, AnimationMode.EASE_IN_OUT_QUAD, AnimationMode.EASE_IN_OUT_CUBIC];
const SHORTEST = 100;     // milliseconds
const OLD_PICTURE = 90;
const METHODS = ['ease', 'easeAsync', 'ease_property', 'ease_property_async'];

export class Motion {
    constructor(name) {
        this._undo = [];
        this._active = true;
        const feeling = FEELINGS[name];
        if (!feeling)
            return;
        for (const prototype of [Clutter.Actor.prototype, St.Adjustment.prototype]) {
            for (const method of METHODS.filter(m => Object.hasOwn(prototype, m)))
                this._wrap(prototype, method, feeling);
        }
    }

    destroy() {
        this._active = false;
        this._undo.forEach(undo => undo());
        this._undo = [];
    }

    _wrap(prototype, method, feeling) {
        const motion = this;
        const original = prototype[method];
        const wrapped = function (...args) {
            const options = args.at(-1);
            if (!motion._active || !EVERYDAY.includes(options?.mode) || !(options.duration >= SHORTEST))
                return original.apply(this, args);
            const changed = {...options, mode: feeling.mode, duration: Math.round(options.duration * feeling.stretch)};
            // Only a window that changes its size moves and scales at once.
            const resizes = method === 'ease' && 'scale_x' in options && ('translation_x' in options || 'x' in options);
            if (resizes) {
                changed.mode = feeling.resize ?? feeling.mode;
                if ('opacity' in changed) {     // the old picture leaves quickly, or its text would be seen twice
                    original.call(this, {opacity: changed.opacity, duration: OLD_PICTURE, mode: options.mode});
                    delete changed.opacity;
                }
            }
            return original.call(this, ...args.slice(0, -1), changed);
        };
        prototype[method] = wrapped;
        this._undo.push(() => {
            // Somebody else may have wrapped it again. Then ours stays below, and only passes the call on.
            if (prototype[method] === wrapped)
                prototype[method] = original;
        });
    }
}
