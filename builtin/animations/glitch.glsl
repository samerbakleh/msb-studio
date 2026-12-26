// title: Glitch
// main
vec2 uv = cogl_tex_coord_in[0].st;
float power = 1.0 - uProgress;
float tick = floor(uProgress * 18.0);
float band = floor(uv.y * mix(14.0, 42.0, hash(vec2(tick, 1.0))));
float n = hash(vec2(band, tick));
float shift = n > 0.5 ? (hash(vec2(band, tick + 7.0)) - 0.5) * 0.4 * power : 0.0;
float split = 0.03 * power;
vec4 mid = window(uv + vec2(shift, 0.0));
vec4 left = window(uv + vec2(shift + split, 0.0));
vec4 right = window(uv + vec2(shift - split, 0.0));
vec4 c = vec4(left.r, mid.g, right.b, max(mid.a, max(left.a, right.a)));
c.rgb += uAccent * c.a * power * 0.6 * step(0.8, n);
c.rgb *= 1.0 - 0.35 * power * step(0.5, fract(uv.y * uSize.y / 4.0));
c *= step(hash(vec2(band, 3.0)), uProgress * 1.7);
cogl_color_out = min(c, vec4(c.a)) * smoothstep(0.0, 0.2, uProgress);
