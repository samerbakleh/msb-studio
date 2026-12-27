// title: نفخة
// main
vec2 uv = cogl_tex_coord_in[0].st;
float t = uProgress - 1.0;
float spring = 1.0 + 2.4 * t * t * t + 1.4 * t * t;
float scale = mix(0.72, 1.0, spring);
vec4 c = window((uv - 0.5) / scale + 0.5);
cogl_color_out = c * smoothstep(0.0, 0.45, uProgress);
