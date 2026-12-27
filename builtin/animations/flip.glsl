// title: قلبة كرت
// main
vec2 uv = cogl_tex_coord_in[0].st;
float left = 1.0 - uProgress;
float angle = left * left * 1.55;
vec2 p = uv - 0.5;
float depth = 1.0 / max(cos(angle) - p.x * sin(angle) * 0.9, 0.02);
vec2 from = vec2(p.x * depth, p.y * (1.0 + (p.x * depth) * sin(angle) * 0.9)) + 0.5;
vec4 c = window(from);
c.rgb *= 1.0 - sin(angle) * 0.45;
float shine = exp(-abs(from.x - uProgress * 1.4 + 0.2) * 14.0) * left * 0.7 * c.a;
cogl_color_out = min(c + vec4(vec3(shine), 0.0), vec4(c.a)) * smoothstep(0.0, 0.15, uProgress);
