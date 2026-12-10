// M_IcefallIce - photorealistic Khumbu Icefall seracs & glacier ice cliffs (v2, 2026-12-10).
// Replaces Voronoi Ice004 tile pattern and glossy cyan plastic look with authentic Himalayan serac strata:
// compacted white-grey firn, horizontal annual dust/ice strata, vertical ablation flutes/scallops,
// conchoidal fracture normals, and deep glacial blue reserved for fractures, overhangs, and dense basal ice.
// Inputs: WP world pos (cm), VN vertex normal (world), Obj object pivot (block base, cm), IceC/IceN, SnowC/SnowN.
// Outputs: return = base colour, Rough, Nrm (WORLD space normal), Glow (emissive internal blue scatter).
struct IceFx {
  float H(float3 p){ p=frac(p*0.3183099+0.1); p*=17.0; return frac(p.x*p.y*p.z*(p.x+p.y+p.z)); }
  float VN3(float3 p){ float3 i=floor(p), f=frac(p); f=f*f*(3.0-2.0*f);
    return lerp(lerp(lerp(H(i),H(i+float3(1,0,0)),f.x),lerp(H(i+float3(0,1,0)),H(i+float3(1,1,0)),f.x),f.y),
                lerp(lerp(H(i+float3(0,0,1)),H(i+float3(1,0,1)),f.x),lerp(H(i+float3(0,1,1)),H(i+1.0),f.x),f.y),f.z); }
  float Fbm3(float3 p){ return 0.54*VN3(p) + 0.29*VN3(p*2.17 + 13.4) + 0.17*VN3(p*4.63 + 29.1); }
  float Ridge3(float3 p){ float n = abs(VN3(p)*2.0 - 1.0); return (1.0 - n)*(1.0 - n); }
  float3 W(float3 n){ float3 w = pow(abs(n), 4.0); return w / max(w.x + w.y + w.z, 1e-5); }
  float3 TriC(Texture2D T, SamplerState S, float3 p, float3 w){
    return Texture2DSample(T, S, p.yz).rgb * w.x + Texture2DSample(T, S, p.xz).rgb * w.y + Texture2DSample(T, S, p.xy).rgb * w.z; }
  float3 TriN(Texture2D T, SamplerState S, float3 p, float3 n, float3 w, float k){
    float3 tx = Texture2DSample(T, S, p.yz).xyz * 2 - 1, ty = Texture2DSample(T, S, p.xz).xyz * 2 - 1, tz = Texture2DSample(T, S, p.xy).xyz * 2 - 1;
    float3 nx = float3(0, tx.y, tx.x) * sign(n.x), ny = float3(ty.x, 0, ty.y) * sign(n.y), nz = float3(tz.x, tz.y, 0) * sign(n.z);
    return normalize(n + (nx * w.x + ny * w.y + nz * w.z) * k); }
  // 3D glacial relief heightfield: conchoidal fracture shelves + vertical ablation flutes + annual firn strata
  float IceHeight(float3 wp){
    float3 w1 = float3(VN3(wp/180.0 + 3.1), VN3(wp/180.0 + 17.7), VN3(wp/180.0 + 41.3)) - 0.5;
    float3 p = wp + w1 * 55.0;
    // Broad conchoidal shear facets (~1.4 m) & sharp internal fracture cracks (~45 cm)
    float facet = Ridge3(p / 145.0) * 0.55 + Ridge3(p / 52.0 + 9.2) * 0.30;
    // Vertical melt/wind ablation flutes (sun-cups elongated vertically on serac walls)
    float flute = (1.0 - abs(VN3(float3(p.xy / 38.0, p.z / 135.0) + 5.7) * 2.0 - 1.0)) * 0.32;
    // Horizontal annual firn & dust strata (tilted gently as seracs lean)
    float st = sin((p.z + p.x * 0.14 - p.y * 0.11) / 26.0 + Fbm3(p / 240.0) * 5.0);
    float strata = smoothstep(-0.3, 0.7, st) * 0.18;
    // Fine crystalline spall grit (~14 cm)
    float grit = (VN3(wp / 14.0 + 2.3) - 0.5) * 0.14;
    return facet + flute + strata + grit;
  }
};
IceFx f;
float3 n = normalize(VN);
float3 w = f.W(n);
float3 pSnow = WP / 180.0;

// --- 1. Wind-packed snow caps on top faces (< ~34 deg) with organic wind-blown edges
float edge = f.Fbm3(WP / 95.0);
float snow = smoothstep(0.77, 0.90, n.z + (edge - 0.5) * 0.16);
float shoulder = smoothstep(0.58, 0.84, f.Fbm3(WP / 120.0 + 7.4)) * smoothstep(0.38, 0.76, n.z);
snow = max(snow, shoulder * 0.30);

// --- 2. Procedural 3D serac relief & world-space analytical fracture normal
float h0 = f.IceHeight(WP);
float eps = 6.5;
float3 grad = float3(
  f.IceHeight(WP + float3(eps, 0, 0)) - h0,
  f.IceHeight(WP + float3(0, eps, 0)) - h0,
  f.IceHeight(WP + float3(0, 0, eps)) - h0
) / eps;
// Project gradient onto surface tangent plane so normals never invert
float3 tGrad = grad - n * dot(grad, n);
float3 nProc = normalize(n - tGrad * 26.0);
// Blend subtle fine-scale snow/frost crystal normal (skip blocky Voronoi IceC completely)
float3 nIce = f.TriN(SnowN, SnowNSampler, WP / 65.0, nProc, w, 0.24);
// Keep IceC/IceN referenced at tiny micro-grain weight so UE custom inputs stay bound cleanly
float microN = dot(f.TriC(IceN, IceNSampler, WP / 55.0, w), 0.333.xxx);
float microC = dot(f.TriC(IceC, IceCSampler, WP / 40.0, w), 0.333.xxx);

// --- 3. Authentic Khumbu serac colour: frosted white-grey firn + stratified dust + deep blue clefts
float steep = 1.0 - smoothstep(0.10, 0.72, abs(n.z));
float blockH = saturate((WP.z - Obj.z) / 850.0);
float cleft = saturate(smoothstep(0.58, 0.22, h0));                        // deep concave fractures & scallops
float ridgeFrost = saturate(smoothstep(0.62, 0.96, h0));                   // wind-abraded frosted ridges
float strataBand = smoothstep(0.55, 0.88, f.VN3(float3(WP.xy / 380.0, (WP.z + WP.x * 0.14) / 24.0)));
float dustBand = smoothstep(0.66, 0.90, f.Fbm3(float3(WP.xy / 280.0, WP.z / 32.0))) * (1.0 - smoothstep(0.0, 0.55, blockH));

float3 firnWhite = float3(0.78, 0.84, 0.89);      // sun-bleached compacted glacier firn
float3 paleIce   = float3(0.50, 0.66, 0.78);      // fractured pale glacier ice
float3 deepBlue  = float3(0.11, 0.33, 0.54);      // compressed deep glacial blue inside clefts & overhangs
float3 dustGrey  = float3(0.36, 0.40, 0.44);      // thin moraine / wind-blown dust strata

float3 ice = lerp(paleIce, firnWhite, saturate(0.38 + ridgeFrost * 0.48 + (microC - 0.5) * 0.04));
ice = lerp(ice, deepBlue, saturate(cleft * (0.55 + 0.35 * steep) + (1.0 - smoothstep(0.0, 0.38, blockH)) * 0.42));
ice = lerp(ice, float3(0.38, 0.56, 0.70), strataBand * 0.22 * (1.0 - ridgeFrost));
ice = lerp(ice, dustGrey, dustBand * 0.26);
// Slight per-serac hue/value variance
float blkVar = frac(sin(dot(Obj.xy, float2(0.0129898, 0.078233))) * 43758.5453);
ice *= lerp(0.91, 1.05, blkVar);

// --- 4. Snow cap (matches Everest ground snow)
float3 snowC = f.TriC(SnowC, SnowCSampler, pSnow, w) * float3(0.95, 0.98, 1.02);
snowC = lerp(float3(0.86, 0.90, 0.95), snowC, 0.65);
float3 nSnow = f.TriN(SnowN, SnowNSampler, pSnow, n, w, 0.42);

// --- 5. Frosted crystalline roughness (kills glossy plastic specular!)
float iceRough = lerp(0.32, 0.64, saturate(ridgeFrost * 0.65 + (1.0 - cleft) * 0.35 + (microN - 0.5) * 0.08));
iceRough = lerp(iceRough, 0.24, cleft * steep * 0.65); // only deep sheared blue clefts catch glassy glint
Rough = lerp(iceRough, 0.86, snow);
Nrm = normalize(lerp(nIce, nSnow, snow));

// Subtle internal glacial blue scatter ONLY inside deep blue clefts/bases (never flat cyan glow)
Glow = float3(0.008, 0.032, 0.068) * cleft * (1.0 - snow) * (0.35 + 0.65 * steep);
return lerp(ice, snowC, snow);
