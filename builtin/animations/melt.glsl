// title: ذوبان
// main
vec2 uv = cogl_tex_coord_in[0].st;
float column = floor(uv.x * uSize.x / 14.0);
float wait = noise(vec2(column * 0.35, 3.0)) * 0.45;
float t = clamp((uProgress - wait) / 0.55, 0.0, 1.0);
float drop = (1.0 - t) * (1.0 - t);
vec4 c = window(vec2(uv.x, uv.y + drop));
float edge = exp(-abs(1.0 - uv.y - drop) * 60.0) * step(0.001, drop) * step(uv.y + drop, 1.0);
cogl_color_out = c + vec4(uAccent, 1.0) * edge * c.a;
