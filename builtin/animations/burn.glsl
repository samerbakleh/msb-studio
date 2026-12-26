// title: تفكك
// main
vec2 uv = cogl_tex_coord_in[0].st;
float n = noise(uv * uSize / 60.0) * 0.6 + noise(uv * uSize / 18.0) * 0.3 + uv.y * 0.1;
float left = uProgress * 1.25 - n;
vec4 c = window(uv);
float shown = smoothstep(0.0, 0.02, left);
float ember = exp(-max(left, 0.0) * 16.0) * (1.0 - uProgress) * 1.6;
c.rgb = mix(c.rgb, mix(uAccent, vec3(1.0), 0.25) * c.a, clamp(ember, 0.0, 1.0));
cogl_color_out = c * shown;
