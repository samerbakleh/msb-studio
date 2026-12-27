// Reads system counters from /proc and /sys. No UI code here.
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

const decoder = new TextDecoder();
const HISTORY_DAYS = 400;

export function readFile(path) {
    try {
        return decoder.decode(GLib.file_get_contents(path)[1]).trim();
    } catch {
        return null;
    }
}

function readInBackground(path, cancellable) {
    return new Promise(resolve => {
        Gio.File.new_for_path(path).load_contents_async(cancellable, (file, result) => {
            try {
                resolve(decoder.decode(file.load_contents_finish(result)[1]).trim());
            } catch {
                resolve(null);
            }
        });
    });
}

function readNumber(path) {
    const text = readFile(path);
    return text === null || text === '' ? null : Number(text);
}

function listDir(path) {
    const names = [];
    try {
        const dir = GLib.Dir.open(path, 0);
        let name;
        while ((name = dir.read_name()) !== null)
            names.push(name);
        dir.close();
    } catch {
        // Missing directory: treat as empty.
    }
    return names;
}

// Only real network cards. VPN tunnels and Docker bridges carry the same
// bytes a second time, so counting them would double the usage.
function physicalCounters() {
    const counters = {};
    for (const name of listDir('/sys/class/net')) {
        const base = `/sys/class/net/${name}`;
        if (!GLib.file_test(`${base}/device`, GLib.FileTest.EXISTS))
            continue;
        const rx = readNumber(`${base}/statistics/rx_bytes`);
        const tx = readNumber(`${base}/statistics/tx_bytes`);
        if (rx !== null && tx !== null)
            counters[name] = [rx, tx];
    }
    return counters;
}

// Daily download/upload totals, kept on disk so they survive reboots.
export class UsageStore {
    constructor() {
        this._dir = GLib.build_filenamev([GLib.get_user_state_dir(), 'netpulse']);
        this._path = GLib.build_filenamev([this._dir, 'usage.json']);
        this._boot = readFile('/proc/sys/kernel/random/boot_id');
        this._data = {boot: null, last: {}, days: {}};
        try {
            this._data = {...this._data, ...JSON.parse(readFile(this._path) ?? '{}')};
        } catch (e) {
            console.warn(`MSB Studio: ignoring unreadable usage file: ${e.message}`);
        }
        this._firstRun = this._data.boot === null;
    }

    // Returns the bytes moved since the previous call.
    update() {
        const now = physicalCounters();
        const sameBoot = this._data.boot === this._boot;
        let rx = 0, tx = 0;

        for (const [name, [curRx, curTx]] of Object.entries(now)) {
            const last = sameBoot ? this._data.last[name] : undefined;
            if (last) {
                // A counter that went backwards means the driver was reloaded.
                rx += curRx >= last[0] ? curRx - last[0] : curRx;
                tx += curTx >= last[1] ? curTx - last[1] : curTx;
            } else if (!this._firstRun) {
                rx += curRx;
                tx += curTx;
            }
        }

        // Keep counters of cards that disappeared, they may come back.
        this._data.last = sameBoot ? {...this._data.last, ...now} : now;
        this._data.boot = this._boot;
        this._firstRun = false;

        const day = GLib.DateTime.new_now_local().format('%Y-%m-%d');
        const total = this._data.days[day] ??= [0, 0];
        total[0] += rx;
        total[1] += tx;
        return {rx, tx};
    }

    today() {
        return this._sum(GLib.DateTime.new_now_local().format('%Y-%m-%d'));
    }

    month() {
        return this._sum(GLib.DateTime.new_now_local().format('%Y-%m'));
    }

    _sum(prefix) {
        const sum = [0, 0];
        for (const [day, [rx, tx]] of Object.entries(this._data.days)) {
            if (day.startsWith(prefix)) {
                sum[0] += rx;
                sum[1] += tx;
            }
        }
        return sum;
    }

    save() {
        const days = Object.keys(this._data.days).sort();
        for (const old of days.slice(0, Math.max(0, days.length - HISTORY_DAYS)))
            delete this._data.days[old];
        try {
            GLib.mkdir_with_parents(this._dir, 0o700);
            GLib.file_set_contents(this._path, JSON.stringify(this._data));
        } catch (e) {
            console.warn(`MSB Studio: could not save usage: ${e.message}`);
        }
    }
}

export class SystemStats {
    constructor() {
        this._cpu = null;
        this._tempPath = this._findCpuTemp();
        this._batteryState = null;
        this._battery = listDir('/sys/class/power_supply').find(n => n.startsWith('BAT'));
    }

    _findCpuTemp() {
        for (const dir of listDir('/sys/class/hwmon')) {
            const base = `/sys/class/hwmon/${dir}`;
            if (['coretemp', 'k10temp', 'zenpower'].includes(readFile(`${base}/name`)))
                return `${base}/temp1_input`;
        }
        return null;
    }

    cpuPercent() {
        const fields = readFile('/proc/stat')?.split('\n')[0].trim().split(/\s+/).slice(1, 9).map(Number);
        if (!fields)
            return 0;
        const total = fields.reduce((a, b) => a + b, 0);
        const idle = fields[3] + fields[4];
        const prev = this._cpu;
        this._cpu = {total, idle};
        if (!prev || total === prev.total)
            return 0;
        return 100 * (1 - (idle - prev.idle) / (total - prev.total));
    }

    cpuTemp() {
        const value = this._tempPath ? readNumber(this._tempPath) : null;
        return value === null ? null : value / 1000;
    }

    memory() {
        const info = {};
        for (const line of (readFile('/proc/meminfo') ?? '').split('\n')) {
            const [key, value] = line.split(':');
            info[key] = parseInt(value) * 1024;
        }
        return {
            total: info.MemTotal,
            used: info.MemTotal - info.MemAvailable,
            swapTotal: info.SwapTotal,
            swapUsed: info.SwapTotal - info.SwapFree,
        };
    }

    load() {
        return (readFile('/proc/loadavg') ?? '').split(' ').slice(0, 3).join('  ');
    }

    uptime() {
        return parseInt(readFile('/proc/uptime') ?? '0');
    }

    // The last known state. Some laptops need a tenth of a second to answer, which would freeze
    // the whole desktop, so the files are read in the background by refreshBattery().
    battery() {
        return this._batteryState;
    }

    async refreshBattery(cancellable) {
        if (!this._battery || this._readingBattery)
            return;
        this._readingBattery = true;
        const files = ['capacity', 'status', 'power_now', 'current_now', 'voltage_now'];
        const [percent, status, power, current, voltage] = await Promise.all(files.map(name =>
            readInBackground(`/sys/class/power_supply/${this._battery}/${name}`, cancellable)));
        this._readingBattery = false;
        if (percent === null || status === null)
            return;
        this._batteryState = {
            percent: Number(percent),
            status,
            watts: (power === null ? current * voltage / 1e6 : Number(power)) / 1e6,
        };
    }

    // The NVIDIA card sleeps when idle, and asking it anything wakes it up.
    gpuAwake() {
        return listDir('/sys/bus/pci/drivers/nvidia')
            .filter(n => n.includes(':'))
            .some(n => readFile(`/sys/bus/pci/drivers/nvidia/${n}/power/runtime_status`) === 'active');
    }

    vpnNames() {
        const known = {wt0: 'NetBird', proton0: 'Proton', tun0: 'OpenVPN', wg0: 'WireGuard', tailscale0: 'Tailscale'};
        return listDir('/sys/class/net').filter(n => n in known).map(n => known[n]);
    }
}

// Runs a command without blocking the shell. Resolves to '' when it fails.
export function run(argv, cancellable) {
    return new Promise(resolve => {
        try {
            const proc = Gio.Subprocess.new(argv,
                Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
            proc.communicate_utf8_async(null, cancellable, (p, res) => {
                try {
                    resolve(p.communicate_utf8_finish(res)[1] ?? '');
                } catch {
                    resolve('');
                }
            });
        } catch {
            resolve('');
        }
    });
}
