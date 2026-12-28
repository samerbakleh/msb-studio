// title: KDE: مصباح بيتموّج
// main
vec2 at = spin(cogl_tex_coord_in[0].st);
float t = 1.0 - uProgress;
float bend = smoothly(t / 0.55);
float slide = smoothly((t - 0.12) / 0.88);
float top = mix(uWindow.y, uIcon.y, slide);
float bottom = mix(uWindow.y + uWindow.w, uIcon.y + uIcon.w, bend);
// The sides follow a curve that ends in the icon.
float way = smoothstep(0.0, 1.0, (at.y - uWindow.y) / max(uIcon.y - uWindow.y, 0.01)) * bend;
float left = mix(uWindow.x, uIcon.x, way);
float wide = mix(uWindow.z, uIcon.z, way);
left += sin(at.y * 16.0 - t * 14.0) * 0.045 * way * sin(3.14159 * t);
vec2 p = vec2((at.x - left) / wide, (at.y - top) / max(bottom - top, 0.001));
cogl_color_out = pane(p) * (1.0 - smoothstep(0.93, 1.0, t));
