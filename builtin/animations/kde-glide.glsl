// title: KDE: انزلاق
// main
// Swings in from its upper edge.
vec2 uv = cogl_tex_coord_in[0].st;
float left = 1.0 - arrived();
float angle = left * 1.1;
vec2 p = vec2(uv.x - 0.5, uv.y - left * 0.06);
float y = p.y / max(cos(angle) - p.y * sin(angle) * 0.7, 0.05);
float x = p.x * (1.0 + y * sin(angle) * 0.7);
cogl_color_out = window(vec2(x + 0.5, y)) * smoothstep(0.0, 0.45, uProgress);
