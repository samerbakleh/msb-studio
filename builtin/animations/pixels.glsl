// title: بكسلات
// main
vec2 uv = cogl_tex_coord_in[0].st;
float size = max(1.0, floor(56.0 * pow(1.0 - uProgress, 1.5)));
vec2 block = floor(uv * uSize / size);
vec4 c = size > 1.0 ? window((block + 0.5) * size / uSize) : window(uv);
float seen = step(hash(floor(uv * uSize / 28.0)), uProgress * 1.5);
c.rgb += uAccent * c.a * 0.35 * (1.0 - uProgress);
cogl_color_out = min(c, vec4(c.a)) * seen;
