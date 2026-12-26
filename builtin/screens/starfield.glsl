// title: سرعة الضوء
// main
vec2 p = (cogl_tex_coord_in[0].st - 0.5) * vec2(uSize.x / uSize.y, 1.0);
float angle = atan(p.y, p.x);
float r = length(p);
vec3 ink = vec3(0.0);
for (int i = 0; i < 4; i++) {
    float layer = float(i);
    float ray = floor(angle * (30.0 + layer * 14.0));
    float seed = hash(vec2(ray, layer + 1.0));
    float z = fract(seed * 7.0 + uTime * (0.25 + 0.5 * seed));
    float at = z * z * 1.2;
    float streak = smoothstep(0.10 * z + 0.004, 0.0, abs(r - at)) * z * step(0.35, seed);
    ink += mix(uAccent, vec3(1.0), z * 0.7) * streak;
}
float alpha = uProgress;
cogl_color_out = vec4(min(ink + uAccent * 0.05 * exp(-r * 3.0), vec3(1.0)) * alpha, alpha);
