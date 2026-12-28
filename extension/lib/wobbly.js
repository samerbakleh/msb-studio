// Windows that are soft like jelly while they are moved.
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';

import {effectClass} from './effects.js';

const EFFECT_NAME = 'msb-studio-wobble';
const MARGIN = 160;         // pixels around the window for the bends
const STIFFNESS = 190;
const FRICTION = 7.5;
const STEP = 1 / 240;       // seconds
const POINTS = [0, 1, 2, 3, 4, 5, 6, 7, 8].map(i => [i % 3 / 2, Math.floor(i / 3) / 2]);

export class WobblyWindows {
    constructor(getAccent) {
        this._getAccent = getAccent;
        this._handlers = [
            global.display.connect('grab-op-begin', (_display, window, op) => {
                if ((op & ~Meta.GrabOp.WINDOW_FLAG_UNCONSTRAINED) === Meta.GrabOp.MOVING)
                    this._start(window);
            }),
            global.display.connect('grab-op-end', () => {
                if (this._jelly)
                    this._jelly.held = false;
            }),
        ];
        this._killHandler = global.window_manager.connect('kill-window-effects', (_wm, actor) => {
            if (this._jelly?.actor === actor)
                this._finish();
        });
    }

    destroy() {
        this._handlers.forEach(id => global.display.disconnect(id));
        global.window_manager.disconnect(this._killHandler);
        this._finish();
    }

    _start(window) {
        const actor = window?.get_compositor_private();
        const EffectClass = effectClass('.', 'wobble');
        if (!actor || !EffectClass || window.is_maximized() || window.is_fullscreen())
            return;
        this._finish();

        const frame = window.get_frame_rect();
        const buffer = window.get_buffer_rect();
        const [mouseX, mouseY] = global.get_pointer();
        const held = [(mouseX - frame.x) / frame.width, (mouseY - frame.y) / frame.height];
        const width = frame.width + 2 * MARGIN;
        const height = frame.height + 2 * MARGIN;

        const canvas = new Clutter.Actor({width, height, clip_to_allocation: true});
        canvas.add_child(new Clutter.Clone({
            source: actor, x: buffer.x - frame.x + MARGIN, y: buffer.y - frame.y + MARGIN, width: actor.width, height: actor.height,
        }));
        const effect = new EffectClass(this._getAccent());
        effect.setFloats('uFrame', [MARGIN / width, MARGIN / height, frame.width / width, frame.height / height]);
        canvas.add_effect_with_name(EFFECT_NAME, effect);
        actor.get_parent().insert_child_above(canvas, actor);

        this._jelly = {
            window, actor, canvas, effect, frame, held: true, time: GLib.get_monotonic_time(),
            // The point under the mouse follows at once. The others follow later, the further away they are.
            points: POINTS.map(([x, y]) => ({loose: Math.min(1, Math.hypot(x - held[0], y - held[1])), x: 0, y: 0, vx: 0, vy: 0})),
            gone: actor.connect('destroy', () => this._finish()),
            clock: new Clutter.Timeline({actor: canvas, duration: 1000, repeat_count: -1}),
        };
        this._tick();
        actor.opacity = 0;
        this._jelly.clock.connect('new-frame', () => this._tick());
        this._jelly.clock.start();
    }

    _tick() {
        const jelly = this._jelly;
        const frame = jelly.window.get_frame_rect();
        if (frame.width !== jelly.frame.width || frame.height !== jelly.frame.height || jelly.window.minimized) {
            this._finish();
            return;
        }
        const now = GLib.get_monotonic_time();
        const steps = Math.min(12, Math.max(1, Math.round((now - jelly.time) / 1e6 / STEP)));
        const moved = [frame.x - jelly.frame.x, frame.y - jelly.frame.y];
        jelly.time = now;
        jelly.frame = frame;

        const limit = MARGIN * 0.9;
        let restless = false;
        for (const point of jelly.points) {
            point.x -= moved[0] * point.loose;
            point.y -= moved[1] * point.loose;
            for (let i = 0; i < steps; i++) {
                point.vx -= (point.x * STIFFNESS + point.vx * FRICTION) * STEP;
                point.vy -= (point.y * STIFFNESS + point.vy * FRICTION) * STEP;
                point.x += point.vx * STEP;
                point.y += point.vy * STEP;
            }
            point.x = Math.max(-limit, Math.min(limit, point.x));
            point.y = Math.max(-limit, Math.min(limit, point.y));
            restless ||= Math.hypot(point.x, point.y) > 0.4 || Math.hypot(point.vx, point.vy) > 6;
        }
        if (!jelly.held && !restless) {
            this._finish();
            return;
        }
        jelly.canvas.set_position(frame.x - MARGIN, frame.y - MARGIN);
        jelly.effect.setFloats('uBend', jelly.points.flatMap(point => [point.x / frame.width, point.y / frame.height]), 2);
        jelly.effect.queue_repaint();
    }

    _finish() {
        const jelly = this._jelly;
        if (!jelly)
            return;
        this._jelly = null;
        jelly.clock.stop();
        jelly.actor.disconnect(jelly.gone);
        jelly.actor.opacity = 255;
        jelly.canvas.destroy();
    }
}
