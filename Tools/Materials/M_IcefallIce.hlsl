// M_IcefallIce v3 (2026-12-10) - Photorealistic Khumbu Icefall using real Megascans photo-scanned ice cliff
// textures (T_veipbcmcb_2K_B / N / ORM) via seamless world-space triplanar projection on closed 360-deg solid SM_Ice* blocks.
// Palette calibrated directly to Downloads/icefall_refs (Inside_Khumbu-Icefall.jpg & Atravesando_el_Khumbu_Icefall):
// clean matte compacted white-grey glacier firn & pale ice, smooth broad shadow/basal glacier blue, crisp snow pillows on top,
// ZERO Voronoi tiles, ZERO procedural waffle grid, ZERO blue polka-dots, ZERO plastic gloss.
// Inputs: WP (world pos cm), VN (world vertex normal), Obj (object pivot cm), IceC, IceN, IceORM, SnowC, SnowN.
// Outputs: return = base colour, Rough, Nrm (WORLD space normal), Glow (subtle internal blue scatter).
struct IceTri {
  float H(float3 p){ p=frac(p*0.3183099+0.1); p*=17.0; return frac(p.x*p.y*p.z*(p.x+p.y+p.z)); }
  float VN3(float3 p){ float3 i=floor(p), f=frac(p); f=f*f*(3.0-2.0*f);
    return lerp(lerp(lerp(H(i),H(i+float3(1,0,0)),f.x),lerp(H(i+float3(0,1,0)),H(i+float3(1,1,0)),f.x),f.y),
                lerp(lerp(H(i+float3(0,0,1)),H(i+float3(1,0,1)),f.x),lerp(H(i+float3(0,1,1)),H(i+1.0),f.x),f.y),f.z); }
  float3 W(float3 n){ float3 w = pow(abs(n), 5.0); return w / max(w.x + w.y + w.z, 1e-5); }
  float3 TriRGB(Texture2D T, SamplerState S, float3 p, float3 w){
    return Texture2DSample(T, S, p.yz).rgb * w.x
         + Texture2DSample(T, S, p.xz).rgb * w.y
         + Texture2DSample(T, S, p.xy).rgb * w.z; }
  float3 TriNrm(Texture2D T, SamplerState S, float3 p, float3 n, float3 w, float k){
    float3 tx = Texture2DSample(T, S, p.yz).xyz * 2.0 - 1.0;
    float3 ty = Texture2DSample(T, S, p.xz).xyz * 2.0 - 1.0;
    float3 tz = Texture2DSample(T, S, p.xy).xyz * 2.0 - 1.0;
    float3 nx = float3(0.0, tx.y, tx.x) * (n.x < 0.0 ? -1.0 : 1.0);
    float3 ny = float3(ty.x, 0.0, ty.y) * (n.y < 0.0 ? -1.0 : 1.0);
    float3 nz = float3(tz.x, tz.y, 0.0) * (n.z < 0.0 ? -1.0 : 1.0);
    return normalize(n + (nx * w.x + ny * w.y + nz * w.z) * k); }
};
IceTri f;
float3 n = normalize(VN);
float3 w = f.W(n);

// Per-block random UV offset so neighboring seracs never repeat the same scanned ice patch
float3 blkOff = float3(
  frac(sin(dot(Obj.xy, float2(12.9898, 78.233))) * 43758.5453),
  frac(sin(dot(Obj.xy, float2(39.3468, 11.135))) * 24634.6345),
  frac(sin(dot(Obj.xy, float2(73.1560, 52.235))) * 19283.4712)
);
float3 pIce = WP / 460.0 + blkOff;       // ~4.6 m Megascans scan scale (natural macro fractures)
float3 pIceFine = WP / 165.0 + blkOff * 1.7;
float3 pSnow = WP / 190.0;

// 1. Sample real Megascans photo-scanned ice cliff albedo, normal, and ORM (AO=r, Rough=g)
float3 scanC = f.TriRGB(IceC, IceCSampler, pIce, w);
float3 scanORM = f.TriRGB(IceORM, IceORMSampler, pIce, w);
float scanAO = saturate(scanORM.r);
float scanRough = saturate(scanORM.g);
float scanLum = dot(scanC, float3(0.299, 0.587, 0.114));

// 2. Soft snow pillow cap on upward faces (< ~38 deg) matching real Khumbu serac pillows
float broad = f.VN3(WP / 260.0 + 3.7) * 0.65 + f.VN3(WP / 90.0 + 11.2) * 0.35;
float snow = smoothstep(0.64, 0.85, n.z + (broad - 0.5) * 0.16);

// 3. Clean Himalayan glacier colour grading (matches Inside_Khumbu-Icefall.jpg: mostly crisp white-grey/pale ice,
//    broad smooth pale-to-deep glacier blue ONLY in natural scan AO crevices, overhangs, and lower basal ice)
float h = saturate((WP.z - Obj.z) / 900.0);
float overhang = saturate(smoothstep(0.25, -0.35, n.z));
float steep = 1.0 - smoothstep(0.15, 0.72, abs(n.z));
// Soft horizontal annual snowfall strata (broad 80 cm bands, subtle contrast)
float strata = 0.5 + 0.5 * sin((WP.z + WP.x * 0.08 - WP.y * 0.06) / 42.0 + broad * 2.4);

float3 whiteFirn = float3(0.86, 0.90, 0.94);     // bright compacted white glacier firn
float3 paleIce   = float3(0.66, 0.78, 0.86);     // clean weathered pale glacier ice
float3 deepIce   = float3(0.30, 0.52, 0.68);     // muted deep glacier blue (shadows/crevices/overhangs/base)

// Blend smoothly from paleIce to whiteFirn using the real scanned luminance (never hard spotty thresholds!)
float tBright = smoothstep(0.16, 0.68, scanLum * 0.75 + strata * 0.25);
float3 ice = lerp(paleIce, whiteFirn, tBright);
// Deepen gently only in real scanned crevices (low scanAO), overhangs, and lower 35% of tall blocks
float depthBlue = saturate((1.0 - smoothstep(0.25, 0.80, scanAO)) * 0.45
                         + (1.0 - smoothstep(0.0, 0.38, h)) * 0.38
                         + overhang * 0.42);
ice = lerp(ice, deepIce, depthBlue * 0.72);
// Very subtle per-block luminance variety
ice *= lerp(0.94, 1.04, blkOff.x);

// 4. Snow cap matching ground ClumpSnow
float3 snowC = f.TriRGB(SnowC, SnowCSampler, pSnow, w) * float3(0.95, 0.98, 1.02);
snowC = lerp(float3(0.88, 0.91, 0.95), snowC, 0.62);

// 5. Real Megascans ice normal (broad + fine) blended cleanly with SnowN - ZERO procedural grid noise!
float3 nIceBroad = f.TriNrm(IceN, IceNSampler, pIce, n, w, 0.62);
float3 nIce = f.TriNrm(IceN, IceNSampler, pIceFine, nIceBroad, w, 0.18);
float3 nSnow = f.TriNrm(SnowN, SnowNSampler, pSnow, n, w, 0.36);
Nrm = normalize(lerp(nIce, nSnow, snow));

// 6. Authentic matte/frosted crystalline glacier roughness (0.50..0.78 on ice, 0.87 on snow) - zero plastic shine!
float rIce = lerp(0.48, 0.78, saturate(scanRough * 0.65 + tBright * 0.35));
Rough = lerp(rIce, 0.87, snow);

// Ultra-subtle internal glacier scatter in deep shaded bases/overhangs so shade stays airy cool-blue, never muddy grey
Glow = float3(0.012, 0.032, 0.052) * depthBlue * (1.0 - snow) * (0.4 + 0.6 * steep);
return lerp(ice, snowC, snow);
