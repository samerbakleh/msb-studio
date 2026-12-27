// title: نار
// main
vec2 uv = cogl_tex_coord_in[0].st;
vec2 p = vec2(uv.x * uSize.x / uSize.y, 1.0 - uv.y);
float t = uTime * 0.9;
float n = noise(vec2(p.x * 4.0, p.y * 3.0 - t * 2.0)) * 0.55 + noise(vec2(p.x * 9.0 + 3.0, p.y * 6.0 - t * 3.4)) * 0.3
        + noise(vec2(p.x * 20.0, p.y * 13.0 - t * 5.0)) * 0.15;
float heat = clamp(n * 1.5 - p.y * 1.25 + 0.12, 0.0, 1.0);
vec3 ink = uAccent * smoothstep(0.0, 0.45, heat) + vec3(1.0, 0.9, 0.7) * pow(heat, 2.6) * 1.4;
float ember = step(0.9985, hash(floor(vec2(p.x * 90.0, p.y * 90.0 - t * 22.0)))) * smoothstep(1.0, 0.1, p.y);
ink += mix(uAccent, vec3(1.0), 0.4) * ember;
cogl_color_out = vec4(min(ink, vec3(1.0)) * uProgress, uProgress);
