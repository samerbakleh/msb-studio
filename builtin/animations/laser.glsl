// title: شبكة ليزر
// main
vec2 uv = cogl_tex_coord_in[0].st;
vec2 grid = uv * uSize / 48.0;
vec2 cell = floor(grid);
vec2 inside = abs(fract(grid) - 0.5);
float line = smoothstep(0.46, 0.5, max(inside.x, inside.y));
float draw = step(uv.x * 0.5 + uv.y * 0.5, uProgress * 2.2);
float fill = smoothstep(0.0, 0.12, uProgress * 1.3 - 0.35 - hash(cell) * 0.75);
vec4 c = window(uv);
float wire = line * draw * (1.0 - smoothstep(0.6, 1.0, uProgress));
cogl_color_out = c * fill + vec4(uAccent, 1.0) * wire * window(uv).a * (1.0 - fill * 0.6);
