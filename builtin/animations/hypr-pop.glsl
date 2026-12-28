// title: Hyprland: نطة
// main
// Goes a little too far and comes back.
vec2 uv = cogl_tex_coord_in[0].st;
float p = uProgress;
float a = uOpening > 0.5 ? 1.0 - exp(-7.0 * p) * cos(8.5 * p) * (1.0 - p * p * p) : smoothly(p);
float scale = mix(0.72, 1.0, a);
cogl_color_out = window((uv - 0.5) / scale + 0.5) * smoothstep(0.0, uOpening > 0.5 ? 0.25 : 0.7, p);
