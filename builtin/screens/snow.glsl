// title: تلج
// main
vec2 uv = cogl_tex_coord_in[0].st;
vec2 p = vec2(uv.x * uSize.x / uSize.y, uv.y);
vec3 ink = mix(uAccent * 0.05, uAccent * 0.22, uv.y);
for (int i = 0; i < 6; i++) {
    float layer = float(i);
    float scale = 5.0 + layer * 3.5;
    vec2 q = p * scale + vec2(sin(uTime * 0.4 + layer * 2.0) * 0.6, -uTime * (1.5 - layer * 0.1));
    vec2 cell = floor(q);
    vec2 flake = vec2(hash(cell + layer), hash(cell + 5.0 + layer)) * 0.7 + 0.15;
    float size = 0.035 + 0.055 * hash(cell + 9.0);
    ink += vec3(1.0) * smoothstep(size, size * 0.3, length(fract(q) - flake)) * step(0.45, hash(cell + 2.0)) * (0.95 - layer * 0.12);
}
cogl_color_out = vec4(min(ink, vec3(1.0)) * uProgress, uProgress);
