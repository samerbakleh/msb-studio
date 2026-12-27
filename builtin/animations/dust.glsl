// title: غبار
float when(vec2 cell) {
    return (cell.x * 0.65 + noise(cell * 9.0) * 0.35) * 0.62;
}
// main
// Every grain waits for its turn, then flies away with the wind.
vec2 uv = cogl_tex_coord_in[0].st;
vec2 grains = floor(uSize / 5.0);
vec4 c = vec4(0.0);
float gone = 1.0 - uProgress;
for (int i = 0; i < 9; i++) {
    float t = float(i) / 8.0;
    vec2 back = vec2(0.20, -0.13) * t * t + vec2(0.0, 0.05) * sin(uv.x * 14.0 + t * 5.0) * t;
    vec2 cell = floor((uv - back) * grains);
    vec2 middle = (cell + 0.5) / grains;
    float age = clamp((gone - when(middle)) / 0.38, 0.0, 1.0);
    if (abs(age - t) < 0.07 && hash(cell) > t * 0.85)
        c = max(c, window(uv - back) * (1.0 - t));
}
cogl_color_out = c;
