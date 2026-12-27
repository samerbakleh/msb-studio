// title: ماسح ضوئي
// main
vec2 uv = cogl_tex_coord_in[0].st;
float power = 1.0 - uProgress;
float line = uProgress * 1.15 - 0.05;
vec4 c = window(uv);
vec2 grid = abs(fract(uv * uSize / 26.0) - 0.5);
float mesh = smoothstep(0.44, 0.5, max(grid.x, grid.y));
float solid = smoothstep(0.0, 0.22, line - uv.x);
float ahead = exp(-max(uv.x - line, 0.0) * 5.0) * step(line, uv.x);
float bar = exp(-abs(uv.x - line) * 90.0) * step(0.001, power);
float wire = mesh * (1.0 - solid) * (step(uv.x, line) + ahead * 0.5) * 0.8;
cogl_color_out = min(c * solid + vec4(uAccent, 1.0) * (wire + bar) * window(vec2(0.5, uv.y)).a, vec4(1.0));
