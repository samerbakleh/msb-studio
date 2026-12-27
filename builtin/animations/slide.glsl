// title: انزلاق
// main
// The window rises in, with a soft trail behind it while it is fast.
vec2 uv = cogl_tex_coord_in[0].st;
float left = pow(1.0 - uProgress, 3.0);
vec4 c = vec4(0.0);
for (int i = 0; i < 16; i++)
    c += window(vec2(uv.x, uv.y - left * (0.55 + float(i) * 0.012)));
cogl_color_out = c / 16.0 * smoothstep(0.0, 0.35, uProgress);
