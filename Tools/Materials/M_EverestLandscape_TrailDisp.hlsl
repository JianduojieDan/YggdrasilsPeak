// Pushes the snow down where the trail map says something went through it (Ghost of Yotei / Wukong-style displacement).
// Base = existing displacement output (0.5 = none, 1 unit = 200 cm), Rock = rock mask (no trench in rock),
// Area = (centre X, centre Y, side cm, on/off), Trail = softened trail map (R: print depth, G: wide spread),
// Mask = T_GlacierMask: no trench in glacier rubble or bare ice either (same rule as the Glacier node and
// USnowTrailComponent::GlacierHardness - keep the three in step).
struct TrailHelpers {
  uint IH(float2 p){ int2 i = int2(floor(p)); uint h = asuint(i.x) * 0x8da6b343u + asuint(i.y) * 0xd8163841u;
    h ^= h >> 15; h *= 0x2c1b3c6du; h ^= h >> 12; h *= 0x297a2d39u; h ^= h >> 15; return h; }
  float H(float2 p){ return float(IH(p) & 0xffffffu) / 16777216.0; }
  float N(float2 p){ float2 i = floor(p), f = frac(p); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y); }
  float Fbm(float2 p){ return 0.5 * N(p) + 0.3 * N(p * 2.13 + 17.3) + 0.2 * N(p * 4.71 + 5.1); }
  // Height (cm) of the trail at world xy from the softened trail map (R = print, G = wide spread).
  // Deep holes with smooth, scooped walls; the snow they pushed out lies beside them in soft, rounded banks.
  // Only large, gentle variation (20-30 cm) - fine noise here turned into slabs and spikes at this depth.
  float Height(Texture2D T, SamplerState S, float2 uv, float2 wp, float MaxCm, float RimCm){
    float2 s = T.SampleLevel(S, uv, 0).rg;
    float d = smoothstep(0.0, 1.0, s.r);
    float bank = saturate(s.g * 1.5 - s.r * 1.3);
    bank = bank * bank * (3.0 - 2.0 * bank);
    float hole = -MaxCm * d * (0.93 + 0.07 * N(wp / 18.0 + 41.0));
    return hole + bank * RimCm * (0.75 + 0.5 * N(wp / 25.0));
  }
  // 1 where the glacier is rubble or bare ice (no snow to sink into), 0 on snow (synced with Glacier.hlsl)
  float GlacierHard(Texture2D M, SamplerState MS, float3 wp, float3 vn){
    float g = M.SampleLevel(MS, (wp.xy + 504000.0) / (3374.24 * 1009.0), 0).r;
    if (g < 0.005) return 0.0;
    float elev = 6326.3 + (wp.z - 129770.0) / 100.0;
    float wob = (Fbm(wp.xy / 9000.0) - 0.5) * 300.0;
    float debris = 1.0 - smoothstep(5050.0, 5230.0, elev + wob);
    float bare = (1.0 - debris) * (1.0 - smoothstep(6450.0, 6800.0, elev + wob));
    float nz = normalize(float3(vn.xy, vn.z * 1.774)).z;   // landscape normal arrives unscaled (2x landscape ratio)
    float patchN = Fbm(wp.xy / 3600.0 + 11.0) + (Fbm(wp.xy / 420.0 + 3.0) - 0.5) * 0.06;
    float keepD = smoothstep(0.68, 0.74, patchN + (nz - 0.9) * 0.6);
    float keepB = smoothstep(0.54, 0.64, patchN + (nz - 0.85) * 0.8);
    float floorOnly = smoothstep(0.55, 0.75, nz);
    float aD = g * debris * (1.0 - keepD) * floorOnly;
    float aB = g * bare * (1.0 - keepB) * lerp(0.35, 1.0, floorOnly);
    return saturate(aD + aB * 0.45);
  }
};
TrailHelpers th;
if (Area.w < 0.5) return saturate(Base);
float2 uv = (WP.xy - Area.xy) / Area.z + 0.5;
float2 edge = abs(uv - 0.5);
float fade = 1.0 - smoothstep(0.40, 0.48, max(edge.x, edge.y));
if (fade <= 0.0) return saturate(Base);
float h = th.Height(Trail, TrailSampler, uv, WP.xy, 18.0, 7.0) * fade * (1.0 - smoothstep(0.03, 0.2, Rock)) * (1.0 - th.GlacierHard(Mask, MaskSampler, WP, VN));
return saturate(Base + h / 400.0);
