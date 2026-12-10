// M_IcefallIce - the solid icefall blocks (Tools/Blender/icefall_blocks.py), v1 2026-11-10.
// Reference: Downloads/icefall_refs (walking height "Atravesando el Khumbu Icefall"): snow pillows on every upward face,
// broken faces white-cyan with pale blue-green where the ice is clear, bluer low down and in the shade, never grey stone.
// World-space everywhere (blocks are tilted and scaled at random): triplanar Ice004 crack detail, snow by world normal.
// Inputs: WP world pos (cm), VN vertex normal (world), Obj object pivot (block base, cm), IceC/IceN Ice004 colour/normal,
//         SnowC/SnowN the terrain's ClumpSnow colour/normal (so block snow matches the ground snow).
// Outputs: return = base colour, Rough, Nrm (WORLD space normal: material Tangent Space Normal is off), Glow (emissive).
struct IceFx {
  float H(float3 p){ p=frac(p*0.3183099+0.1); p*=17.0; return frac(p.x*p.y*p.z*(p.x+p.y+p.z)); }
  float VN3(float3 p){ float3 i=floor(p), f=frac(p); f=f*f*(3.0-2.0*f);
    return lerp(lerp(lerp(H(i),H(i+float3(1,0,0)),f.x),lerp(H(i+float3(0,1,0)),H(i+float3(1,1,0)),f.x),f.y),
                lerp(lerp(H(i+float3(0,0,1)),H(i+float3(1,0,1)),f.x),lerp(H(i+float3(0,1,1)),H(i+1.0),f.x),f.y),f.z); }
  float3 W(float3 n){ float3 w = pow(abs(n), 4.0); return w / (w.x + w.y + w.z); }
  // triplanar colour and a UDN-blended world normal
  float3 TriC(Texture2D T, SamplerState S, float3 p, float3 w){
    return Texture2DSample(T, S, p.yz).rgb * w.x + Texture2DSample(T, S, p.xz).rgb * w.y + Texture2DSample(T, S, p.xy).rgb * w.z; }
  float3 TriN(Texture2D T, SamplerState S, float3 p, float3 n, float3 w, float k){
    float3 tx = Texture2DSample(T, S, p.yz).xyz * 2 - 1, ty = Texture2DSample(T, S, p.xz).xyz * 2 - 1, tz = Texture2DSample(T, S, p.xy).xyz * 2 - 1;
    float3 nx = float3(0, tx.y, tx.x) * sign(n.x), ny = float3(ty.x, 0, ty.y) * sign(n.y), nz = float3(tz.x, tz.y, 0) * sign(n.z);
    return normalize(n + (nx * w.x + ny * w.y + nz * w.z) * k); }
};
IceFx f;
float3 n = normalize(VN);
float3 w = f.W(n);
float3 pIce = WP / 650.0;           // Ice004 every ~6.5 m: broad milky / clear variation, not a cell pattern
float3 pSnow = WP / 180.0;
// snow only on upward faces flatter than ~35 deg (cos 35 = 0.82), edge broken organically in world space
float edge = f.VN3(WP / 85.0) * 0.6 + f.VN3(WP / 21.0) * 0.4;
float snow = smoothstep(0.75, 0.89, n.z + (edge - 0.5) * 0.14);
// subtle wind-crusted snow only on upper sloping shoulders, leaving steep fracture walls crisp blue ice
float plaster = smoothstep(0.62, 0.86, f.VN3(WP / 130.0) * 0.65 + f.VN3(WP / 35.0) * 0.35) * smoothstep(0.32, 0.72, n.z);
snow = max(snow, plaster * 0.22);
// --- fractured glacier blue ice
float3 crack = f.TriC(IceC, IceCSampler, pIce, w);
float l = dot(crack, float3(0.3, 0.59, 0.11));
float vein = f.VN3(WP / 55.0) * 0.55 + f.VN3(WP / 16.0) * 0.45;
float milky = saturate(smoothstep(0.08, 0.52, l) * 0.58 + smoothstep(0.55, 0.85, vein) * 0.24);
float3 deepBlue = float3(0.11, 0.38, 0.62);                       // compressed deep glacial blue
float3 clearIce = float3(0.28, 0.62, 0.80);                       // clear cyan-blue fracture wall
float3 frostIce = float3(0.76, 0.88, 0.94);                       // weathered white-blue fracture skin
float3 ice = lerp(clearIce, frostIce, milky);
// steep fracture faces expose deeper translucent blue ice with internal banding
float steep = 1.0 - smoothstep(0.12, 0.68, abs(n.z));
float patch = smoothstep(0.28, 0.72, f.VN3(WP / 260.0));
ice = lerp(ice, deepBlue, steep * (0.42 + 0.36 * patch) * (1.0 - milky * 0.45));
// dense old glacier ice & subtle moraine dust strata low on the block
float h = saturate((WP.z - Obj.z) / 850.0);
ice = lerp(ice, float3(0.08, 0.28, 0.48), (1.0 - smoothstep(0.0, 0.42, h)) * 0.45);
float strata = smoothstep(0.68, 0.88, f.VN3(float3(WP.xy / 320.0, WP.z / 28.0))) * (1.0 - smoothstep(0.0, 0.28, h));
ice = lerp(ice, float3(0.34, 0.38, 0.42), strata * 0.22);
float s = frac(sin(dot(Obj.xy, float2(0.0129898, 0.078233))) * 43758.5453);   // neighbours differ slightly
ice *= lerp(0.92, 1.05, s);
// --- snow (matches ground ClumpSnow)
float3 snowC = f.TriC(SnowC, SnowCSampler, pSnow, w) * float3(0.96, 0.99, 1.03);
snowC = lerp(float3(0.86, 0.90, 0.94), snowC, 0.65);
// --- crisp fracture normals & glassy specular vs matte snow
float3 nIce = f.TriN(IceN, IceNSampler, pIce, n, w, 0.72);
float3 nSnow = f.TriN(SnowN, SnowNSampler, pSnow, n, w, 0.40);
Nrm = normalize(lerp(nIce, nSnow, snow));
Rough = lerp(lerp(0.12, 0.34, milky), 0.84, snow);
// internal blue scatter in shade so shadowed ice cliffs read as translucent glacier ice, never grey rock
Glow = float3(0.010, 0.042, 0.082) * (1.0 - milky * 0.55) * (1.0 - snow) * (0.45 + 0.55 * steep);
return lerp(ice, snowC, snow);
