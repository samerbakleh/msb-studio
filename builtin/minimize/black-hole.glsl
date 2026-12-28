// title: ثقب أسود
// main
vec2 at = spin(cogl_tex_coord_in[0].st);
float t = 1.0 - uProgress;
vec2 size = canvasSize();
vec2 goal = uIcon.xy + uIcon.zw * 0.5;
vec2 way = (at - goal) * size;
vec2 corner = max(abs(uWindow.xy - goal), abs(uWindow.xy + uWindow.zw - goal)) * size;
float pull = smoothly(t);
float far = length(way);
float turn = pull * 5.0 * exp(-far / (0.3 * size.y));
way = mat2(cos(turn), sin(turn), -sin(turn), cos(turn)) * way;
float from = sqrt(far * far + pull * pull * dot(corner, corner));
vec2 p = (goal + way / max(far, 0.5) * from / size - uWindow.xy) / uWindow.zw;
vec4 c = pane(p);
c.rgb += uAccent * c.a * pull * 0.7 * exp(-far / (0.12 * size.y));
cogl_color_out = min(c, vec4(1.0)) * (1.0 - smoothstep(0.92, 1.0, t));
