// title: تشويش تلفزيون
// main
vec2 uv = cogl_tex_coord_in[0].st;
float power = 1.0 - uProgress;
float tick = floor(uProgress * 24.0);
vec2 grain = floor(uv * uSize / 3.0);
float snow = hash(grain + tick * 7.0);
float roll = fract(uv.y + power * power * 1.5);
vec4 c = window(vec2(uv.x, mix(uv.y, roll, step(0.35, power))));
vec3 noise_ = mix(vec3(snow), uAccent * snow, 0.35);
c.rgb = mix(c.rgb, noise_ * c.a, clamp(power * 1.4, 0.0, 1.0) * step(0.02, power));
cogl_color_out = c * smoothstep(0.0, 0.15, uProgress);
