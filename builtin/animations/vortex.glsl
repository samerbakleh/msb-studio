// title: دوامة
// main
vec2 uv = cogl_tex_coord_in[0].st;
float left = 1.0 - uProgress;
vec2 stretch = vec2(uSize.x / uSize.y, 1.0);
vec2 d = (uv - 0.5) * stretch;
float r = length(d);
float turn = left * left * 7.0 * exp(-r * 1.8);
d = mat2(cos(turn), -sin(turn), sin(turn), cos(turn)) * d / max(1.0 - left * left, 0.02);
vec4 c = window(d / stretch + 0.5);
float glow = exp(-r * 9.0) * left * uProgress * 2.2;
cogl_color_out = min(c * smoothstep(0.0, 0.25, uProgress) + vec4(uAccent, 1.0) * glow, vec4(1.0));
