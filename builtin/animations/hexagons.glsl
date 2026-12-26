// title: خلايا سداسية
// main
vec2 uv = cogl_tex_coord_in[0].st;
vec2 p = uv * uSize / 52.0;
vec2 r = vec2(1.0, 1.7320508);
vec2 a = mod(p, r) - r * 0.5;
vec2 b = mod(p - r * 0.5, r) - r * 0.5;
vec2 g = dot(a, a) < dot(b, b) ? a : b;
vec2 id = floor((p - g) * 2.0 + 0.5);
float edge = max(dot(abs(g), vec2(0.5, 0.8660254)), abs(g.x));
vec2 centre = (p - g) * 52.0 / uSize;
float delay = length(centre - 0.5) * 0.7 + hash(id) * 0.15;
float t = clamp((uProgress - delay) / 0.35, 0.0, 1.0);
vec4 c = window(uv);
float inside = step(edge, t * 0.51);
float rim = smoothstep(t * 0.51 - 0.09, t * 0.51, edge) * inside * (1.0 - t);
cogl_color_out = c * inside + vec4(uAccent, 1.0) * rim * c.a;
