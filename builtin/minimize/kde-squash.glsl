// title: KDE: كبسة
// main
vec2 at = spin(cogl_tex_coord_in[0].st);
float t = smoothly(1.0 - uProgress);
vec4 box = mix(uWindow, uIcon, vec4(t, t, t, pow(t, 0.6)));
cogl_color_out = pane((at - box.xy) / box.zw) * (1.0 - t * t);
