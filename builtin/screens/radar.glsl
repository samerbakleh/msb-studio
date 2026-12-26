// title: رادار
// main
vec2 p = (cogl_tex_coord_in[0].st - 0.5) * vec2(uSize.x / uSize.y, 1.0);
float r = length(p);
float sweep = fract((atan(p.y, p.x) / 6.2831853) - uTime * 0.18);
float disc = step(r, 0.45);
float rings = smoothstep(0.004, 0.0, abs(fract(r * 10.0 + 0.5) - 0.5) / 10.0) * step(r, 0.455);
float trail = pow(1.0 - fract(-sweep), 6.0) * disc;
vec2 cell = floor(p * 22.0);
float target = step(0.965, hash(cell)) * smoothstep(0.35, 0.1, length(fract(p * 22.0) - 0.5)) * disc;
float axes = smoothstep(0.0025, 0.0, min(abs(p.x), abs(p.y))) * disc;
vec3 ink = uAccent * (rings * 0.5 + axes * 0.35 + trail * 0.6) + vec3(1.0, 0.4, 0.4) * target * (0.25 + trail * 2.0);
cogl_color_out = vec4(min(ink, vec3(1.0)) * uProgress, uProgress);
