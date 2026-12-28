// title: ماك: تصغير ناعم
// main
vec2 at = spin(cogl_tex_coord_in[0].st);
float t = 1.0 - uProgress;
vec4 box = mix(uWindow, landing(), smoothly(t));
cogl_color_out = pane((at - box.xy) / box.zw) * (1.0 - smoothstep(0.8, 1.0, t));
