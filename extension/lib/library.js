// Reads themes, effects and texts from the studio's library.
// The user's own files win over the built-in ones with the same name.
import GLib from 'gi://GLib';

import {readFile} from './stats.js';

const DATA = GLib.get_user_data_dir();
const FOLDERS = [`${DATA}/msb-studio-library`, `${DATA}/msb-studio/builtin`];
const MAIN_MARK = '\n// main\n';

export const STUDIO = `${DATA}/msb-studio/bin`;
export const COMMON = readFile(`${FOLDERS[1]}/common.glsl`) ?? '';

const FALLBACK_THEME = {title: 'MSB', accent: '#38B4C5', second: '#7FE0B4', surface: '#0F1720', text: '#E6EDF1'};

const isColour = text => /^#[0-9a-f]{6}$/i.test(text ?? '');

export function toRgb(hex) {
    return [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
}

function find(file) {
    for (const folder of FOLDERS) {
        const text = readFile(`${folder}/${file}`);
        if (text)
            return text;
    }
    return null;
}

export function names(kind, suffix) {
    const found = new Set();
    for (const folder of FOLDERS) {
        try {
            const dir = GLib.Dir.open(`${folder}/${kind}`, 0);
            let name;
            while ((name = dir.read_name()) !== null) {
                if (name.endsWith(suffix))
                    found.add(name.slice(0, -suffix.length));
            }
            dir.close();
        } catch {
            // The user has not added anything of this kind yet.
        }
    }
    return [...found].sort();
}

export function currentTheme(settings) {
    try {
        const theme = JSON.parse(find(`themes/${settings.get_string('theme')}.json`));
        if (['accent', 'second', 'surface', 'text'].every(key => isColour(theme[key])))
            return theme;
    } catch {
        // Missing or broken file: use the built-in colours.
    }
    return FALLBACK_THEME;
}

export function title(kind, name) {
    try {
        return JSON.parse(find(`${kind}/${name}.json`)).title;
    } catch {
        return name;
    }
}

// Returns {functions, body}, or null when there is no such effect.
export function shader(kind, name) {
    const text = find(`${kind}/${name}.glsl`);
    const at = text ? `\n${text}`.indexOf(MAIN_MARK) : -1;
    return at < 0 ? null : {functions: `\n${text}`.slice(0, at), body: `\n${text}`.slice(at + MAIN_MARK.length)};
}

export function textLines(name) {
    return (find(`texts/${name}.txt`) ?? '').split('\n').filter(line => line.trim());
}

export function randomLine(name) {
    const lines = textLines(name);
    return lines[Math.floor(Math.random() * lines.length)] ?? '';
}
