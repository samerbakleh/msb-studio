// title: ويندوز 7: زجاج Aero
// main
// Leans back like a pane of glass, with a light that runs over it.
vec2 uv = cogl_tex_coord_in[0].st;
float left = 1.0 - arrived();
vec2 p = (uv - 0.5) / (1.0 - left * 0.12);
float angle = left * 0.9;
float y = p.y / (cos(angle) + p.y * sin(angle) * 0.9);
float x = p.x * (1.0 - y * sin(angle) * 0.9);
vec4 c = window(vec2(x, y) + 0.5);
float light = smoothstep(0.16, 0.0, abs(x + y * 0.5 - mix(0.9, -0.9, uProgress)));
c.rgb += light * 0.35 * left * c.a + light * 0.1 * c.a * smoothstep(1.0, 0.8, uProgress);
cogl_color_out = min(c, vec4(1.0)) * smoothstep(0.0, 0.5, uProgress);
