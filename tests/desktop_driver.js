// Runs inside a hidden GNOME Shell, started by test_desktop.py. Restarts effects before they end, which once crashed the shell.
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

const UUID = 'msb-studio@local';
const EFFECTS = GLib.getenv('EFFECTS').split(' ');
const FLIGHTS = GLib.getenv('FLIGHTS').split(' ');
const later = ms => new Promise(resolve => GLib.timeout_add(GLib.PRIORITY_DEFAULT, ms, () => {
    resolve();
    return GLib.SOURCE_REMOVE;
}));

async function until(check) {
    for (let i = 0; i < 100; i++) {
        if (check())
            return;
        await later(100);
    }
    throw new Error(`waited too long for ${check}`);
}

async function run() {
    await until(() => Main.extensionManager.lookup(UUID)?.stateObj?._settings);
    const studio = Main.extensionManager.lookup(UUID).stateObj;
    await later(1500);
    studio._overlay?.close();
    Main.overview.hide();
    GLib.spawn_command_line_async(GLib.getenv('WINDOW'));
    await until(() => global.display.focus_window);

    let played = 0;
    const animator = Object.getPrototypeOf(studio._animator);
    const play = animator._play;
    animator._play = function (...options) {
        played++;
        return play.apply(this, options);
    };
    for (const [i, name] of EFFECTS.entries()) {
        studio._settings.set_string('open-effect', name);
        studio._actions.preview();
        await later([30, 120, 250][i % 3]);
        if (i % 4 === 0) {      // like locking the screen in the middle of an effect
            Main.extensionManager.disableExtension(UUID);
            Main.extensionManager.enableExtension(UUID);
        }
    }
    // Everything else that moves, always interrupted too early.
    const window = global.display.focus_window;
    studio._settings.set_boolean('wobbly', true);
    studio._settings.set_boolean('dock-bounce', true);
    let flown = 0;
    const fly = animator._fly;
    animator._fly = function (...options) {
        flown++;
        return fly.apply(this, options);
    };
    for (const [i, name] of FLIGHTS.entries()) {
        studio._settings.set_string('minimize-effect', name);
        studio._settings.set_string('motion', ['mac', 'bouncy', 'quick', 'system'][i % 4]);
        window.minimize();
        await later([60, 200, 700][i % 3]);
        window.unminimize();
        await later([80, 260][i % 2]);
        [() => window.maximize(), () => window.unmaximize()][i % 2]();
        await later(90);
        studio._wobbly._start(window);
        await later(60);
        window.activate(global.get_current_time());
        studio._actions['preview-minimize']();
        await later(50);
    }
    window.unmaximize();
    await later(2500);
    const actor = window.get_compositor_private();
    const [frame, place] = [window.get_buffer_rect(), [actor.x, actor.y]];
    if (flown < FLIGHTS.length * 2 || actor.opacity !== 255 || actor.scale_x !== 1 || place[0] !== frame.x || place[1] !== frame.y ||
        studio._animator._flights.size || studio._wobbly._jelly && !studio._wobbly._jelly.held)
        throw new Error(`the window was not left as it was: ${[flown, actor.opacity, actor.scale_x, place, frame.x, frame.y]}`);
    Main.extensionManager.disableExtension(UUID);
    if (Clutter.Actor.prototype.ease.name === 'wrapped')
        throw new Error('the motion of the shell was not given back');
    await later(300);
    const left = global.get_window_actors().filter(actor => actor.get_effect('msb-studio')).length;
    console.log(`RESULT effects=${EFFECTS.length} left=${left} fine=${played >= EFFECTS.length}`);
}

export default class {
    enable() {
        if (globalThis.studioTest)
            return;
        globalThis.studioTest = true;
        run().catch(e => console.log(`RESULT ${e}`)).finally(() => global.context.terminate());
    }

    disable() {}
}
