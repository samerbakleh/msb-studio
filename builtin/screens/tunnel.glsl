// title: نفق الشبكة
// main
vec2 p = (cogl_tex_coord_in[0].st - 0.5) * vec2(uSize.x / uSize.y, 1.0);
p += 0.08 * vec2(sin(uTime * 0.6), cos(uTime * 0.8));
float r = max(length(p), 0.001);
vec2 wall = vec2(atan(p.y, p.x) / 6.2831853 * 16.0, 0.6 / r + uTime * 2.0);
vec2 inside = abs(fract(wall) - 0.5);
float line = smoothstep(0.42, 0.5, max(inside.x, inside.y));
float packet = step(0.93, hash(vec2(floor(wall.x), floor(wall.y))));
float depth = smoothstep(0.02, 0.6, r);
vec3 ink = uAccent * line * depth + mix(uAccent, vec3(1.0), 0.5) * packet * depth * 0.8;
cogl_color_out = vec4(min(ink, vec3(1.0)) * uProgress, uProgress);
