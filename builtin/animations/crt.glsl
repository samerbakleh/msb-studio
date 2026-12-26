// title: شاشة قديمة
// main
vec2 uv = cogl_tex_coord_in[0].st;
float wide = smoothstep(0.0, 0.4, uProgress);
float tall = mix(0.006, 1.0, smoothstep(0.35, 1.0, uProgress));
vec4 c = window((uv - 0.5) / vec2(max(wide, 0.001), tall) + 0.5);
float flash = 1.0 - smoothstep(0.3, 0.9, uProgress);
c.rgb = mix(c.rgb, mix(uAccent, vec3(1.0), 0.7) * c.a, flash);
cogl_color_out = c;
