// title: شعاع نقل
// main
// Sparkling columns of light carry the window here.
vec2 uv = cogl_tex_coord_in[0].st;
float power = sin(uProgress * 3.14159);
vec4 c = window(uv);
float column = floor(uv.x * uSize.x / 5.0);
float speed = 0.6 + hash(vec2(column, 1.0));
float spark = pow(noise(vec2(column * 1.7, uv.y * 16.0 + uProgress * 14.0 * speed)), 5.0) * 3.2;
float shaft = pow(noise(vec2(uv.x * 26.0, uProgress * 5.0)), 2.0);
float ends = smoothstep(0.0, 0.25, uv.y) * smoothstep(1.0, 0.75, uv.y);
float light = clamp((spark + shaft * 0.8) * power * mix(ends, 1.0, 0.4), 0.0, 1.0) * c.a;
float solid = smoothstep(0.35, 0.95, uProgress + (noise(uv * uSize / 9.0) - 0.5) * 0.25);
solid = mix(solid, 1.0, step(0.999, uProgress));
cogl_color_out = c * solid + vec4(mix(uAccent, vec3(1.0), spark * 0.35), 1.0) * light * (1.0 - solid * 0.75);
cogl_color_out = min(cogl_color_out, vec4(1.0));
