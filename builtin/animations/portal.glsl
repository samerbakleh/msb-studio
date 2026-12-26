// title: بوابة
// main
vec2 uv = cogl_tex_coord_in[0].st;
vec2 stretch = vec2(uSize.x / uSize.y, 1.0);
vec2 d = (uv - 0.5) * stretch;
float power = 1.0 - uProgress;
float r = length(d);
float radius = uProgress * (length(stretch * 0.5) + 0.05);
float turn = power * power * 7.0 * max(0.0, 1.0 - r);
d = mat2(cos(turn), -sin(turn), sin(turn), cos(turn)) * d;
vec4 c = window(d / stretch / mix(0.5, 1.0, uProgress) + 0.5) * smoothstep(radius, radius - 0.02, r);
cogl_color_out = c + vec4(uAccent, 1.0) * exp(-abs(r - radius) * 45.0) * step(0.001, power) * min(1.0, power * 3.0);
