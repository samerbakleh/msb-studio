// title: Jelly windows. The extension uses it while a window is moved.
uniform vec2 uBend[9];      // how far each of nine points lags behind, as a part of the window
uniform vec4 uFrame;        // the window inside the canvas

vec2 bend(vec2 p) {
    p = clamp(p, -0.1, 1.1);
    vec3 a = vec3((1.0 - p.x) * (1.0 - p.x), 2.0 * p.x * (1.0 - p.x), p.x * p.x);
    vec3 b = vec3((1.0 - p.y) * (1.0 - p.y), 2.0 * p.y * (1.0 - p.y), p.y * p.y);
    return b.x * (a.x * uBend[0] + a.y * uBend[1] + a.z * uBend[2])
         + b.y * (a.x * uBend[3] + a.y * uBend[4] + a.z * uBend[5])
         + b.z * (a.x * uBend[6] + a.y * uBend[7] + a.z * uBend[8]);
}
// main
vec2 at = (cogl_tex_coord_in[0].st - uFrame.xy) / uFrame.zw;
// Looks for the point of the window that has moved here.
vec2 p = at;
for (int i = 0; i < 5; i++)
    p = at - bend(p);
cogl_color_out = window(uFrame.xy + p * uFrame.zw);
