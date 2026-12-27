// title: زجاج مكسور
float zigzag(float x) {
    return abs(fract(x) * 2.0 - 1.0) - 0.5;
}
// Bends a square grid into crooked pieces with straight edges.
vec2 crooked(vec2 p) {
    return p + 0.85 * vec2(zigzag(p.y * 0.57 + p.x * 0.13 + 0.2), zigzag(p.x * 0.61 - p.y * 0.17 + 0.6));
}
// main
// Pieces of glass fly in and fit together.
vec2 uv = cogl_tex_coord_in[0].st;
vec2 grid = vec2(9.0 * uSize.x / uSize.y, 9.0);
float left = 1.0 - uProgress;
// The whole pane comes from further apart. That costs nothing, so each pixel only has to look at nine pieces.
float apart = 1.0 + 0.9 * left * left;
float size = (1.0 - 0.45 * left) / apart;
vec2 p = (uv - 0.5) * grid / apart + 0.5 * grid - vec2(0.0, left * left * 1.5);
vec2 home = floor(crooked(p));
vec2 found = vec2(-1.0);
float best = 1.4 * size * size;
float edge = 0.0;
for (int i = 0; i < 9; i++) {
    vec2 cell = home + vec2(float(i % 3), float(i / 3)) - 1.0;
    vec3 luck = fract(hash(cell) * vec3(17.0, 131.0, 47.0)) - 0.5;
    vec2 middle = cell + 0.5;
    vec2 q = p - middle - luck.xy * 1.5 * left;
    float far = dot(q, q);
    if (far > best)
        continue;
    float turn = luck.z * 4.0 * left;
    float s = sin(turn), k = cos(turn);
    vec2 from = middle + vec2(k * q.x + s * q.y, k * q.y - s * q.x) / size;
    vec2 inside = crooked(from) - cell;
    vec2 border = min(inside, 1.0 - inside);
    float near = min(border.x, border.y);
    if (near >= 0.0) {
        best = far;
        found = from / grid;
        edge = near;
    }
}
vec4 c = window(found);
c += vec4(mix(uAccent, vec3(1.0), 0.5), 1.0) * smoothstep(0.06, 0.0, edge) * smoothstep(0.0, 0.25, left) * 0.6 * c.a;
cogl_color_out = min(c, vec4(1.0)) * smoothstep(0.0, 0.3, uProgress);
