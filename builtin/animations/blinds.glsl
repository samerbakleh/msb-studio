// title: شرائح
// main
vec2 uv = cogl_tex_coord_in[0].st;
float strip = floor(uv.x * 16.0);
float t = clamp((uProgress - strip / 16.0 * 0.5) / 0.5, 0.0, 1.0);
t = 1.0 - pow(1.0 - t, 3.0);
float side = mod(strip, 2.0) * 2.0 - 1.0;
vec2 at = vec2(uv.x, uv.y + side * (1.0 - t));
vec4 c = window(at);
c.rgb += uAccent * c.a * (1.0 - t) * 0.6;
cogl_color_out = min(c, vec4(c.a)) * step(0.001, t);
