// title: حبر
// main
// Drops of ink spread until the page is full.
vec2 uv = cogl_tex_coord_in[0].st;
vec2 p = uv * vec2(uSize.x / uSize.y, 1.0);
float wet = 9.0;
for (int i = 0; i < 9; i++) {
    float n = float(i);
    vec2 drop = vec2(hash(vec2(n, 2.0)) * uSize.x / uSize.y, hash(vec2(n, 5.0)));
    float start = hash(vec2(n, 8.0)) * 0.35;
    wet = min(wet, length(p - drop) - max(uProgress - start, 0.0) * 1.5);
}
wet += (noise(p * 9.0) - 0.5) * 0.16 + (noise(p * 30.0) - 0.5) * 0.05;
vec4 c = window(uv);
float shown = mix(smoothstep(0.02, -0.01, wet), 1.0, step(0.999, uProgress));
float edge = smoothstep(-0.10, 0.0, wet) * shown * smoothstep(0.0, 0.2, 1.0 - uProgress);
c.rgb = mix(c.rgb, uAccent * 0.55 * c.a, edge * 0.9);
cogl_color_out = c * shown;
