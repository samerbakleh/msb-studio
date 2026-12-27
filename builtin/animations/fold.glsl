// title: طية ورق
// main
// The window opens like a folded map.
vec2 uv = cogl_tex_coord_in[0].st;
float left = 1.0 - uProgress;
float angle = left * left * 1.5;
float narrow = max(cos(angle), 0.001);
float x = (uv.x - 0.5) / narrow + 0.5;
float part = fract(x * 4.0);
float even = mod(floor(x * 4.0), 2.0);
float lift = (even < 0.5 ? part : 1.0 - part) * sin(angle) * 0.09;
vec4 c = window(vec2(x, (uv.y - 0.5) * (1.0 + lift) + 0.5 + lift * 0.3));
float shade = 1.0 - sin(angle) * (even < 0.5 ? 0.15 + 0.3 * part : 0.55 - 0.3 * part);
cogl_color_out = vec4(c.rgb * shade, c.a) * smoothstep(0.0, 0.2, uProgress);
