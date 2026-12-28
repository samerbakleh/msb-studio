// Shared by every animation and screen. See "How to write one" in the README.
uniform sampler2D uTexture;
uniform float uProgress;
uniform float uTime;
uniform float uSeed;
uniform vec2 uSize;
uniform vec3 uAccent;

// Small factors on purpose: large ones lose precision and make noise() break into blocks on some cards.
float hash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973) + uSeed);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

float noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
               mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

vec4 window(vec2 uv) {
    if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0)
        return vec4(0.0);
    return texture2D(uTexture, uv);
}

// A random 4x5 dot pattern that looks like a letter from far away.
float glyph(vec2 cell, vec2 inside, float change) {
    vec2 dot_ = floor(inside * vec2(6.0, 7.0));
    if (dot_.x < 1.0 || dot_.x > 4.0 || dot_.y < 1.0 || dot_.y > 5.0)
        return 0.0;
    return step(0.5, hash(cell * 3.7 + dot_ * 1.3 + change));
}

// ---- for effects that fly between the window and its icon in the dock ----
// They draw on the whole monitor. The code is always written as if the dock were at the bottom.
uniform vec4 uWindow;       // x, y, width, height
uniform vec4 uIcon;
uniform float uSide;        // where the dock is: 0 bottom, 1 top, 2 left, 3 right
uniform float uOpening;     // 1 when the window comes, 0 when it goes

vec2 spin(vec2 p) {
    return uSide < 0.5 ? p : uSide < 1.5 ? vec2(p.x, 1.0 - p.y) : uSide < 2.5 ? vec2(p.y, 1.0 - p.x) : p.yx;
}

vec2 unspin(vec2 p) {
    return uSide < 0.5 ? p : uSide < 1.5 ? vec2(p.x, 1.0 - p.y) : uSide < 2.5 ? vec2(1.0 - p.y, p.x) : p.yx;
}

vec2 canvasSize() {
    return uSide < 1.5 ? uSize : uSize.yx;
}

// The window's own picture, with 0..1 from its left top corner. Four samples keep it calm when it gets small.
vec4 pane(vec2 p) {
    vec2 u = min(fwidth(p), vec2(0.05)) * 0.25 * uWindow.zw;
    vec2 a = uWindow.xy + p * uWindow.zw;
    if (max(abs(p.x - 0.5), abs(p.y - 0.5)) > 0.75)     // nothing but the desktop
        return vec4(0.0);
    if (max(u.x * canvasSize().x, u.y * canvasSize().y) < 0.3)
        return window(unspin(a));
    return 0.25 * (window(unspin(a + u)) + window(unspin(a - u)) + window(unspin(a + vec2(u.x, -u.y))) + window(unspin(a + vec2(-u.x, u.y))));
}

// The place of the window when it is as small as its icon.
vec4 landing() {
    vec2 size = uWindow.zw * min(uIcon.z / uWindow.z, uIcon.w / uWindow.w);
    return vec4(uIcon.xy + (uIcon.zw - size) * 0.5, size);
}

float smoothly(float x) {
    x = clamp(x, 0.0, 1.0);
    return x * x * x * (x * (x * 6.0 - 15.0) + 10.0);
}

// How much of the way is done: a soft spring on arrival, an even start when leaving.
float arrived() {
    float p = uProgress;
    return uOpening > 0.5 ? 1.0 - (1.0 + 8.0 * p) * exp(-8.0 * p) * (1.0 - p) : smoothly(p);
}
