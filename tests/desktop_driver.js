// Runs inside a hidden GNOME Shell, started by test_desktop.py. Restarts effects before they end, which once crashed the shell.
import GLib from 'gi://GLib';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

const UUID = 'msb-studio@local';
const EFFECTS = GLib.getenv('EFFECTS').split(' ');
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
    await later(1000);
    const left = global.get_window_actors().filter(actor => actor.get_effect('msb-studio')).length;
    console.log(`RESULT played=${played} left=${left}`);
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
