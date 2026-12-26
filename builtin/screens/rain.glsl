// title: مطر Matrix
// main
vec2 uv = cogl_tex_coord_in[0].st;
vec2 grid = uv * uSize / vec2(16.0, 22.0);
vec2 cell = floor(grid);
float rows = uSize.y / 22.0;
vec3 ink = vec3(0.0);
for (int i = 0; i < 2; i++) {
    float layer = float(i);
    float speed = 7.0 + 16.0 * hash(vec2(cell.x, 2.0 + layer));
    float length_ = 10.0 + 22.0 * hash(vec2(cell.x, 5.0 + layer));
    float head = mod(uTime * speed + hash(vec2(cell.x, 9.0 + layer)) * 200.0, rows + length_);
    float behind = head - cell.y;
    if (behind >= 0.0 && behind < length_) {
        float fade = 1.0 - behind / length_;
        float on = glyph(cell, fract(grid), floor(uTime * 3.0 + hash(cell) * 9.0));
        ink += mix(uAccent, vec3(1.0), step(behind, 1.0) * 0.8) * on * fade * fade;
    }
}
float alpha = 0.93 * uProgress;
cogl_color_out = vec4(min(ink + uAccent * 0.02, vec3(1.0)) * alpha, alpha);
