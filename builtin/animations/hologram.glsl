// title: هولوغرام
// main
vec2 uv = cogl_tex_coord_in[0].st;
float power = 1.0 - uProgress;
float beam = uProgress * 1.2 - 0.05;
float distance_ = beam - uv.y;
float wobble = sin(uv.y * 90.0 + uProgress * 40.0) * 0.012 * power;
vec4 c = window(uv + vec2(wobble, 0.0));
float shown = step(0.0, distance_);
float fresh = exp(-max(distance_, 0.0) * 9.0) * power;
float lines = 0.75 + 0.25 * sin(uv.y * uSize.y * 1.5);
vec3 tint = uAccent * c.a * (0.35 + dot(c.rgb, vec3(0.33)));
c.rgb = mix(c.rgb, tint * lines, clamp(power * 0.8 + fresh, 0.0, 1.0));
float glow = exp(-abs(distance_) * 120.0) * step(0.001, power) * window(vec2(uv.x, 0.5)).a;
cogl_color_out = c * shown + vec4(uAccent, 1.0) * glow;
