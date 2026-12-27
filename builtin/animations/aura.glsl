// title: هالة
// main
// Coloured light runs around the frame and the window grows out of it.
vec2 uv = cogl_tex_coord_in[0].st;
float power = 1.0 - uProgress;
vec2 d = min(uv, 1.0 - uv) * uSize / min(uSize.x, uSize.y);
float rim = min(d.x, d.y);
float n = noise(uv * 5.0 + uProgress * 3.0) * 0.12;
float front = uProgress * 0.72;
float shown = smoothstep(0.0, 0.10, front - rim + n * power);
float angle = atan(uv.y - 0.5, uv.x - 0.5);
vec3 rainbow = 0.5 + 0.5 * cos(angle * 2.0 + uProgress * 9.0 + vec3(0.0, 2.1, 4.2));
vec3 ink = mix(uAccent, rainbow, 0.45);
vec4 c = window(uv);
float glow = exp(-abs(front - rim + n) * 16.0) * smoothstep(0.0, 0.3, power) * c.a;
cogl_color_out = min(c * mix(shown, 1.0, step(0.999, uProgress)) + vec4(ink, 1.0) * glow, vec4(1.0));
