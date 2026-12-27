// title: طريق نيون
// main
vec2 uv = cogl_tex_coord_in[0].st;
vec2 p = vec2((uv.x - 0.5) * uSize.x / uSize.y, 0.52 - uv.y);
vec3 ink = vec3(0.0);
if (p.y > 0.0) {
    ink = mix(uAccent * 0.30, vec3(0.02, 0.0, 0.06), smoothstep(0.0, 0.45, p.y));
    float r = length(p - vec2(0.0, 0.17));
    float cut = step(0.0, sin(p.y * 95.0) + (p.y - 0.10) * 9.0);
    ink = mix(ink, mix(uAccent, vec3(1.0, 0.85, 0.35), smoothstep(0.02, 0.35, p.y)), smoothstep(0.175, 0.17, r) * cut);
    ink += uAccent * exp(-max(r - 0.17, 0.0) * 9.0) * 0.35;
    ink += vec3(1.0) * step(0.9985, hash(floor(uv * uSize / 3.0))) * step(0.2, r);
} else {
    float depth = 0.12 / (-p.y + 0.004);
    vec2 ground = vec2(p.x * depth * 3.2, depth * 2.0 + uTime * 1.6);
    vec2 line = abs(fract(ground) - 0.5);
    float wide = 0.02 + depth * 0.012;
    float grid = max(smoothstep(0.5 - wide * 2.0, 0.5, line.x), smoothstep(0.5 - wide * 2.0, 0.5, line.y));
    ink = uAccent * 0.05 + mix(uAccent, vec3(1.0), 0.15) * grid * exp(-depth * 0.16);
}
cogl_color_out = vec4(min(ink, vec3(1.0)) * uProgress, uProgress);
