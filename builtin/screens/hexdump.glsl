// title: ذاكرة مكشوفة
// main
vec2 grid = cogl_tex_coord_in[0].st * uSize / vec2(18.0, 26.0);
vec2 cell = floor(grid);
float row = cell.y + floor(uTime * 6.0);
float space = step(0.5, mod(cell.x, 3.0));
float on = glyph(vec2(cell.x, row), fract(grid), 0.0) * space;
float hot = step(0.985, hash(vec2(floor(cell.x / 3.0), row + floor(uTime * 2.0))));
float scan = exp(-abs(fract(uTime * 0.25) * uSize.y / 26.0 - cell.y) * 0.5);
vec3 ink = uAccent * on * (0.28 + scan) + vec3(1.0) * on * hot;
cogl_color_out = vec4(min(ink, vec3(1.0)) * uProgress, uProgress);
