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
