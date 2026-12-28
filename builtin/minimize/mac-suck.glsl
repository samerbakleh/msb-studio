// title: ماك: شفط
// main
// A hidden effect of the Mac: everything flows into the icon, the closest part first.
vec2 at = spin(cogl_tex_coord_in[0].st);
float t = 1.0 - uProgress;
vec2 size = canvasSize();
vec2 goal = uIcon.xy + uIcon.zw * 0.5;
vec2 way = (at - goal) * size;
vec2 corner = max(abs(uWindow.xy - goal), abs(uWindow.xy + uWindow.zw - goal)) * size;
float pull = smoothly(t);
float far = length(way);
// The stream gets narrow close to the icon.
float from = sqrt(far * far + pull * pull * dot(corner, corner));
vec2 to = way / max(far, 0.5);
to.x *= 1.0 + pull * 1.5 * exp(-far / (0.25 * size.y));
vec2 p = (goal + to * from / size - uWindow.xy) / uWindow.zw;
cogl_color_out = pane(p) * (1.0 - smoothstep(0.92, 1.0, t));
