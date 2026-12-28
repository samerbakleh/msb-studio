// title: ماك: ورقة بتنزل
// main
// Slides out from under the title bar, like the old Mac dialogs.
vec2 uv = cogl_tex_coord_in[0].st;
float a = arrived();
float pinch = mix(0.9 + 0.1 * uv.y / max(a, 0.01), 1.0, a);
vec2 from = vec2((uv.x - 0.5) / pinch + 0.5, uv.y + 1.0 - a);
cogl_color_out = window(from) * (1.0 - smoothstep(a - 0.004, a + 0.004, uv.y) * step(a, 0.996)) * smoothstep(0.0, 0.12, uProgress);
