// title: موجة
// main
vec2 uv = cogl_tex_coord_in[0].st;
vec2 stretch = vec2(uSize.x / uSize.y, 1.0);
vec2 d = (uv - 0.5) * stretch;
float r = length(d);
float front = uProgress * (length(stretch * 0.5) + 0.12) - r;
float power = 1.0 - uProgress;
vec2 push = d / max(r, 0.001) * sin(front * 45.0) * 0.05 * exp(-abs(front) * 6.0) * power;
vec4 c = window(uv + push) * smoothstep(0.0, 0.02, front);
cogl_color_out = c + vec4(uAccent, 1.0) * exp(-abs(front) * 70.0) * power * window(uv).a;
