// title: أندرويد: ستارة لفوق
// main
vec2 uv = cogl_tex_coord_in[0].st;
float left = 1.0 - arrived();
// The visible part opens from the lower half, and the window rises behind it.
float top = left * 0.6;
float bottom = 1.0 - left * 0.1;
float seen = left < 0.003 ? 1.0 : smoothstep(top - 0.003, top + 0.003, uv.y) * smoothstep(bottom + 0.003, bottom - 0.003, uv.y);
cogl_color_out = window(vec2(uv.x, uv.y - left * 0.22)) * seen * smoothstep(0.0, 0.25, uProgress);
