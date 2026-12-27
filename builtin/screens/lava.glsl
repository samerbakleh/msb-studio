// title: لافا لامب
// main
vec2 uv = cogl_tex_coord_in[0].st;
vec2 p = (uv - 0.5) * vec2(uSize.x / uSize.y, 1.0);
float field = 0.0;
for (int i = 0; i < 9; i++) {
    float n = float(i);
    vec2 blob = vec2(sin(uTime * (0.21 + n * 0.03) + n * 2.4) * 0.62, cos(uTime * (0.27 + n * 0.021) + n * 1.7) * 0.46);
    field += (0.009 + 0.0022 * n) / (dot(p - blob, p - blob) + 0.002);
}
float body = smoothstep(0.92, 1.0, field);
float rim = smoothstep(0.55, 1.0, field) * (1.0 - body);
vec3 ink = mix(uAccent * 0.10, uAccent.zxy * 0.16, uv.y) + uAccent * rim * 0.45;
ink = mix(ink, mix(uAccent, vec3(1.0), clamp((field - 1.0) * 0.16, 0.0, 0.6)), body);
cogl_color_out = vec4(min(ink, vec3(1.0)) * uProgress, uProgress);
