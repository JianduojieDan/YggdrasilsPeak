// M_CampCanvas v2 (2026-12-10): World-space weathered heavy expedition canvas (no mesh-specific dome UV bleed!).
// Matte ripstop/canvas weave with subtle fold darkening and crisp powdery snow frosting only on near-horizontal tops.
// Inputs: Col (unused legacy pin kept bound), Tint, WP (world position cm), VN (world normal).
float h1 = frac(sin(dot(floor(WP.xy / 3.5), float2(127.1, 311.7))) * 43758.5453);
float weave = 0.94 + 0.06 * sin(WP.x * 1.8) * sin(WP.y * 1.8 + WP.z * 1.8);
float weather = 0.86 + 0.14 * (0.5 + 0.5 * sin(WP.x * 0.019 + WP.y * 0.023) * cos(WP.z * 0.031));
float3 c = Tint * weave * weather * lerp(0.97, 1.03, h1);
float snow = smoothstep(0.84, 0.97, VN.z);
c = lerp(c, float3(0.84, 0.88, 0.93), snow * 0.62);
Rough = lerp(0.88, 0.94, snow);
return c;
