// title: بلازما
// main
vec2 p = (cogl_tex_coord_in[0].st - 0.5) * vec2(uSize.x / uSize.y, 1.0) * 5.0;
float t = uTime * 0.7;
float v = sin(p.x + t) + sin(p.y * 1.3 - t) + sin((p.x + p.y) * 0.8 + t * 1.4) + sin(length(p) * 2.2 - t * 2.0);
float bands = 0.5 + 0.5 * sin(v * 2.6);
vec3 ink = uAccent * pow(bands, 3.0) + vec3(1.0) * pow(bands, 24.0) * 0.5 + uAccent.zxy * pow(1.0 - bands, 4.0) * 0.35;
cogl_color_out = vec4(min(ink, vec3(1.0)) * uProgress, uProgress);
