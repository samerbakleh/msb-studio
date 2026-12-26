// title: Matrix
// main
vec2 uv = cogl_tex_coord_in[0].st;
vec2 grid = uv * uSize / vec2(12.0, 16.0);
vec2 cell = floor(grid);
float delay = hash(vec2(cell.x, 1.0)) * 0.45;
float passed = (uProgress - delay) / 0.5 * 1.25 - uv.y;
vec4 c = window(uv);
float reveal = smoothstep(0.12, 0.34, passed);
float here = step(0.0, passed);
float on = glyph(cell, fract(grid), floor(uProgress * 12.0));
vec3 ink = mix(uAccent, vec3(1.0), smoothstep(0.06, 0.0, passed)) * on * exp(-max(passed, 0.0) * 3.0);
vec4 code = vec4(ink + uAccent * 0.05, 0.9) * here * c.a;
cogl_color_out = mix(code, c, reveal);
