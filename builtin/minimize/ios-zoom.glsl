// title: آيفون: من الأيقونة
float roundedBox(vec2 p, vec2 half_, float radius) {
    vec2 q = abs(p) - half_ + radius;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
}
// main
// The window grows out of its icon and has round corners on the way.
vec2 at = spin(cogl_tex_coord_in[0].st);
float t = 1.0 - arrived();
vec2 size = canvasSize();
vec4 box = mix(uWindow, uIcon, t);
vec2 p = vec2((at.x - box.x) / box.z, (at.y - box.y) / (box.z * uWindow.w / uWindow.z));
vec2 half_ = box.zw * size * 0.5;
float radius = min(mix(14.0, 60.0, smoothstep(0.0, 0.3, t)), min(half_.x, half_.y) * 0.5);
float inside = smoothstep(0.8, -0.8, roundedBox((at - box.xy) * size - half_, half_, radius));
// The shadow is outside of the box, so it only fades in at the very end.
inside = mix(1.0, inside, smoothstep(0.0, 0.04, t));
cogl_color_out = pane(p) * inside * (1.0 - smoothstep(0.75, 1.0, t));
