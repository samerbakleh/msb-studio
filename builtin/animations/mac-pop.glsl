// title: ماك: ظهور ناعم
// main
vec2 uv = cogl_tex_coord_in[0].st;
float scale = mix(0.86, 1.0, arrived());
cogl_color_out = window((uv - 0.5) / scale + 0.5) * smoothstep(0.0, uOpening > 0.5 ? 0.3 : 0.9, uProgress);
