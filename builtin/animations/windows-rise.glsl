// title: ويندوز 11: طلعة
// main
vec2 uv = cogl_tex_coord_in[0].st;
float left = 1.0 - arrived();
vec2 from = (uv - vec2(0.5, 0.5 + left * 0.05)) / (1.0 - left * 0.1) + 0.5;
cogl_color_out = window(from) * smoothstep(0.0, uOpening > 0.5 ? 0.35 : 0.8, uProgress);
