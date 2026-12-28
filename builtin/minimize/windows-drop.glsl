// title: ويندوز 11: نزلة سريعة
// main
vec2 at = spin(cogl_tex_coord_in[0].st);
float t = 1.0 - arrived();
vec4 goal = landing();
vec2 middle = mix(uWindow.xy + uWindow.zw * 0.5, goal.xy + goal.zw * 0.5, t);
vec2 size = uWindow.zw * mix(1.0, 0.3, t);
cogl_color_out = pane((at - middle) / size + 0.5) * (1.0 - smoothstep(0.35, 0.9, t));
