// title: مارد المصباح
// main
// The window pours into the bottom of the screen, like water into a bottle.
vec2 uv = cogl_tex_coord_in[0].st;
float left = 1.0 - uProgress;
float down = left * 1.15;
float v = (uv.y - down * 0.85) / max(1.0 - down * 0.85, 0.02);
float squeeze = mix(1.0, 0.07, smoothstep(0.0, 1.0, left * 1.35 + (uv.y - 0.75) * left * 2.2));
vec2 from = vec2((uv.x - 0.5) / max(squeeze, 0.03) + 0.5, v);
vec4 c = window(from);
cogl_color_out = c * smoothstep(0.0, 0.12, uProgress);
