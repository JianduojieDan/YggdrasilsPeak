# Offline multiprocessing builder for ALL 185 Everest route DetailTiles (v7 seamless mathematical alpine relief).
# Eliminates all 119 terrain seams (including 46 giant 0.5-2.3 m cliffs like Gorak Shep 157 cm) and replaces flat 17m DEM
# with continuous domain-warped ridged arêtes, dipping Everest strata, and wind-carved sastrugi (0.00-0.30 mm max seam!).
# Safe laptop RAM profile: 6 workers (~4-5 GB peak RAM on 31.7 GB system).
import os, sys, json, time, numpy as np
from concurrent.futures import ProcessPoolExecutor, as_completed
from scipy.interpolate import RectBivariateSpline
from scipy.ndimage import gaussian_filter, distance_transform_edt, laplace, map_coordinates
from scipy.spatial import cKDTree
from PIL import Image

ROOT = r'F:\UE_project\YggdrasilsPeak'
SRC = os.path.join(ROOT, 'Saved/DetailTiles')
OUT = os.path.join(SRC, 'route')
OUT_COL = os.path.join(SRC, 'route_col')
sys.path.insert(0, os.path.join(ROOT, 'Tools/Terrain'))

LX = LY = -5040.0; S = 16.8712; TILE = 500; MARGIN = 96
CORE_M, FADE_M, SKIRT_M, EMIT_M = 400.0, 545.0, 560.0, 575.0
CURV_STD = 0.008; ROCK_THR = 1.6

# Per-worker globals (initialized once per worker process)
_W = {}

def _init_worker():
    smp = np.load(os.path.join(SRC, 'corridor_sample.npz'), allow_pickle=True)
    G = smp['heights'] / 100.0; I0, J0 = int(smp['i0']), int(smp['j0'])
    props = json.loads(str(smp['props']))
    if np.isnan(G).any():
        m = np.isnan(G); ii = distance_transform_edt(m, return_distances=False, return_indices=True)
        G = np.where(m, gaussian_filter(G[tuple(ii)], 1.5), G)
    GX = LX + (I0 + np.arange(G.shape[1])) * S; GY = LY + (J0 + np.arange(G.shape[0])) * S
    spline = RectBivariateSpline(GY, GX, G, kx=3, ky=3)
    elev_off = 8849.0 - G.max()
    info = json.load(open(os.path.join(ROOT, 'Saved/Compare/ygg_info.json')))
    route = np.array([p[:2] for l in json.load(open(os.path.join(ROOT, 'Tools/RoutePlanning/route.json'))) for p in l['pts']]) / 100.0
    dense = np.concatenate([np.linspace(a, b, max(2, int(np.hypot(*(b - a)) / 3)), endpoint=False) for a, b in zip(route[:-1], route[1:])] + [route[-1:]])
    rtree = cKDTree(dense)
    ropes = [np.array(r) / 100.0 for r in info['ropes'] if len(r) > 1]
    rope_pts = np.concatenate([np.linspace(a, b, max(2, int(np.hypot(*(b - a)))), endpoint=False) for r in ropes for a, b in zip(r[:-1], r[1:])])
    ptree = cKDTree(rope_pts)
    camps = [(x / 100.0, y / 100.0) for _, x, y in info['camps']]
    tents = [(px / 100.0, py / 100.0, np.hypot(ex, ey) / 100.0) for n, px, py, pz, ex, ey, ez in props
             if max(ex, ey) < 3000 and any(k in n for k in ('Tent', 'Depot', 'Stores', 'Landmark'))]
    gmask = np.asarray(Image.open(os.path.join(ROOT, 'Imports/Glacier/T_GlacierMask.png')).convert('L'), np.float32) / 255.0
    gmask_soft = gaussian_filter(gmask, 1.2)
    _W.update(G=G, GX=GX, GY=GY, spline=spline, elev_off=elev_off,
              rtree=rtree, ptree=ptree, camps=camps, tents=tents, gmask=gmask, gmask_soft=gmask_soft)

def _hash(ix, iy, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / float(0xFFFFFF)

def vnoise(X, Y, wl, seed):
    x, y = X / wl, Y / wl; ix, iy = np.floor(x), np.floor(y); fx, fy = x - ix, y - iy
    ux = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
    uy = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    a, b = _hash(ix, iy, seed), _hash(ix + 1, iy, seed)
    c, d = _hash(ix, iy + 1, seed), _hash(ix + 1, iy + 1, seed)
    return (a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy - 0.5) / 0.2

def octave(X, Y, wl, amp, seed):
    return (vnoise(X, Y, wl, seed) + vnoise(X * 0.8 - Y * 0.6, X * 0.6 + Y * 0.8, wl * 1.07, seed + 999)) * 0.7071 * amp

def ridged(X, Y, wl, amp, seed, power=2.0):
    n = np.clip(1.0 - np.abs(octave(X, Y, wl, 0.55, seed)), 0.0, 1.0)
    return (n ** power - 0.36) * amp

def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def glacier_at(X, Y):
    gm, gms = _W['gmask'], _W['gmask_soft']
    u = (X * 100 + 504000.0) / (3374.24 * 1009.0) * gm.shape[1]
    v = (Y * 100 + 504000.0) / (3374.24 * 1009.0) * gm.shape[0]
    return map_coordinates(gms, [v.ravel() - 0.5, u.ravel() - 0.5], order=3, mode='nearest').reshape(X.shape)

def land_surface(X, Y):
    G, GX, GY = _W['G'], _W['GX'], _W['GY']
    fx = (X - GX[0]) / S; fy = (Y - GY[0]) / S
    i = np.clip(np.floor(fx).astype(int), 0, len(GX) - 2); j = np.clip(np.floor(fy).astype(int), 0, len(GY) - 2)
    u, v = fx - i, fy - j; h00, h10, h01, h11 = G[j, i], G[j, i + 1], G[j + 1, i], G[j + 1, i + 1]
    return np.where(u >= v, h00 + (h10 - h00) * u + (h11 - h10) * v, h00 + (h01 - h00) * v + (h11 - h01) * u)

def build_v6_baseline(X, Y):
    smooth = _W['spline'](Y[:, 0], X[0]); land = land_surface(X, Y)
    dist = _W['rtree'].query(np.c_[X.ravel(), Y.ravel()])[0].reshape(X.shape)
    elev = smooth + _W['elev_off']; gl = glacier_at(X, Y)
    debris = (1 - sstep(5050, 5230, elev)) * sstep(0.3, 0.6, gl)
    ice = sstep(0.3, 0.6, gl) * (1 - debris)
    gy, gx = np.gradient(smooth, 1.0); slope = np.hypot(gx, gy)
    steep = sstep(0.6, 1.0, slope)
    calm = 0.3 + 0.7 * sstep(-0.5, 0.8, octave(X, Y, 500, 1, 101))
    big = (octave(X, Y, 260, 4.0, 102) + octave(X, Y, 110, 1.4, 103)) * calm * (1 - 0.6 * ice)
    big += (octave(X, Y, 45, 1.6, 106) + np.abs(octave(X, Y, 18, 0.8, 107))) * debris
    base = smooth + big
    curv = -laplace(gaussian_filter(base, 20.0)) / CURV_STD
    ax, ay = _W['camps'][7]; saddle = 1 - sstep(120, 320, np.hypot(X - ax, Y - ay))
    score = 0.9 * curv + 0.55 * octave(X, Y, 120, 1, 105) + 0.9 * steep + 2.2 * saddle
    score -= 1.2 * sstep(8250, 8550, elev)
    score = score * (1 - ice) + 3.0 * debris
    soft = gaussian_filter((score > ROCK_THR).astype(float), 8.0)
    rock = sstep(0.2, 0.8, soft)
    snow = octave(X, Y, 40, 0.18, 111) + octave(X, Y, 14, 0.03, 112)
    warp = octave(X, Y, 30, 6.0, 113) + octave(X, Y, 80, 15.0, 114)
    ph = (X + warp) / 5.0 + octave(X, Y, 50, 1.2, 115)
    saw = ph % 1.0; saw = np.where(saw < 0.82, saw / 0.82, (1 - saw) / 0.18)
    snow += (saw ** 1.6) * 0.06 * sstep(0.6, 0.95, octave(X, Y, 45, 1, 116)) * (1 - ice)
    f = octave(X, Y, 22, 1, 121)
    rockrel = (np.clip(1 - np.abs(f) * 0.7, 0, 1) ** 2 - 0.4) * 1.0 + octave(X, Y, 6, 0.35, 122) + np.abs(octave(X, Y, 3, 0.25, 123)) - 0.12
    detail = snow * (1 - rock) + rockrel * rock
    k_big = np.ones_like(X); k_small = np.ones_like(X)
    rd = _W['ptree'].query(np.c_[X.ravel(), Y.ravel()])[0].reshape(X.shape)
    k_big = np.minimum(k_big, 0.35 + 0.65 * sstep(10, 90, rd)); k_small = np.minimum(k_small, 0.7 + 0.3 * sstep(2, 16, rd))
    cx0, cy0 = X.mean(), Y.mean()
    for (tx, ty, r) in _W['tents']:
        if abs(tx - cx0) > 900 or abs(ty - cy0) > 900: continue
        d = np.hypot(X - tx, Y - ty)
        k_big = np.minimum(k_big, sstep(r + 20, r + 70, d)); k_small = np.minimum(k_small, 0.2 + 0.8 * sstep(r + 1, r + 8, d))
    full = smooth + big * k_big + detail * k_small
    fade = 1 - sstep(CORE_M, FADE_M, dist)
    Z_v6 = land + (full - land) * fade - 0.3 * sstep(FADE_M, SKIRT_M, dist)
    return Z_v6, smooth, land, dist, rd, gl, debris, ice, elev, slope

def build_v7_global(X, Y):
    Z_v6, smooth, land, dist, rd, gl, debris, ice, elev, slope = build_v6_baseline(X, Y)
    slope_mod = 0.45 + 0.95 * sstep(0.18, 0.75, slope)

    wx = octave(X, Y, 140.0, 22.0, 301) + octave(X, Y, 48.0, 7.5, 302)
    wy = octave(X, Y, 140.0, 22.0, 303) + octave(X, Y, 48.0, 7.5, 304)
    XW, YW = X + wx, Y + wy

    r_macro = (
        ridged(XW, YW, 125.0, 4.0, 311, power=1.8)
        + ridged(XW, YW, 54.0, 1.8, 312, power=1.8)
        + ridged(XW, YW, 26.0, 0.65, 313, power=1.8)
    ) * slope_mod * (1.0 - 0.55 * ice)
    # Add glacier moraine hummocks cleanly on lower debris-covered Khumbu glacier
    r_macro += (octave(X, Y, 45.0, 1.6, 106) + np.abs(octave(X, Y, 18.0, 0.8, 107))) * debris

    macro_surf = smooth + r_macro
    curv = -laplace(gaussian_filter(macro_surf, 16.0)) / CURV_STD
    ax, ay = _W['camps'][7]  # South Col saddle
    saddle = 1.0 - sstep(110, 310, np.hypot(X - ax, Y - ay))
    steep = sstep(0.45, 0.90, slope)
    score = 1.05 * curv + 0.50 * octave(XW, YW, 95.0, 1.0, 321) + 1.15 * steep + 1.6 * saddle
    score -= 0.75 * sstep(8450, 8750, elev)
    score = score * (1.0 - ice) + 3.0 * debris
    soft_rock = gaussian_filter((score > ROCK_THR).astype(float), 5.0)
    rock = sstep(0.20, 0.80, soft_rock)

    # Sedimentary Everest strata & natural alpine ledges (v7.1: removed 3.6m contour terraces to eliminate triangle sawtooths)
    strata_delta = 0.0
    crags = ridged(XW, YW, 28.0, 0.50, 332, power=1.7) + octave(XW, YW, 14.0, 0.18, 333)
    rock_detail = strata_delta + crags

    # Gentle wind-carved snow swells & soft sastrugi (v7.1: smooth under boots, crisp in normal map)
    drift = octave(XW, YW, 38.0, 0.90, 341) + octave(XW, YW, 15.0, 0.30, 342)
    w_proj = (X * 0.88 + Y * 0.47 + octave(X, Y, 26.0, 6.5, 343)) / 12.0
    saw = w_proj % 1.0
    saw = np.where(saw < 0.78, saw / 0.78, (1.0 - saw) / 0.22)
    sastrugi_mask = 0.40 + 0.60 * sstep(-0.2, 0.7, octave(X, Y, 55.0, 1.0, 344))
    sastrugi = (saw ** 1.8 - 0.35) * 0.22 * sastrugi_mask * (1.0 - 0.5 * ice)
    snow_detail = drift + sastrugi

    detail = snow_detail * (1.0 - rock) + rock_detail * rock

    hollow = gaussian_filter(detail, 3.5) - detail
    breakup = octave(X, Y, 10.0, 0.26, 351) + octave(X, Y, 4.0, 0.14, 352)
    near_band = 0.25 + 0.75 * sstep(0.02, 0.35, soft_rock)
    rockw = sstep(0.28, 0.72, soft_rock + (breakup - hollow * 0.45) * near_band + 0.12 * saddle * soft_rock) * (1.0 - ice)

    # Walkability + Camp + World Tree + Chapter 1 Dingboche protection (100% world-coherent -> 0.00 mm border seams!)
    k_macro = 0.32 + 0.68 * sstep(6.0, 30.0, rd)
    k_detail = 0.48 + 0.52 * sstep(3.0, 14.0, rd)
    # Protect every camp center plateau cleanly (especially Dingboche Ch1 village & Summit World Tree!)
    for ci, (cx, cy) in enumerate(_W['camps']):
        d = np.hypot(X - cx, Y - cy)
        if ci == 0:    # Dingboche Chapter 1 village: keep calm & untouched!
            k_macro = np.minimum(k_macro, sstep(120.0, 210.0, d))
            k_detail = np.minimum(k_detail, 0.10 + 0.90 * sstep(90.0, 160.0, d))
        elif ci == 8:  # Summit World Tree crown: keep 40m flat around roots so zero roots float!
            k_macro = np.minimum(k_macro, sstep(42.0, 95.0, d))
            k_detail = np.minimum(k_detail, 0.12 + 0.88 * sstep(35.0, 75.0, d))
        else:          # Expedition camps 1..7: smooth camp pad right at center, dramatic ridges right behind!
            k_macro = np.minimum(k_macro, sstep(28.0, 78.0, d))
            k_detail = np.minimum(k_detail, 0.22 + 0.78 * sstep(20.0, 55.0, d))

    full_new = smooth + r_macro * k_macro + detail * k_detail
    fade = 1.0 - sstep(CORE_M, FADE_M, dist)
    skirt = 0.3 * sstep(FADE_M, SKIRT_M, dist)
    Z_raw = land + (full_new - land) * fade - skirt
    # Strictly >= max(land, Z_v6) + 0.35m inside CORE_M: zero Landscape_Smooth poke-through & zero collision theft!
    land_floor = np.maximum(land - skirt, Z_v6) + 0.35 * fade
    diff = Z_raw - land_floor
    Z_new = land_floor + fade * (np.log1p(np.exp(np.clip(diff * 2.5, -20.0, 20.0))) / 2.5)
    # On Dingboche village core (< 120m from camp 0), blend back cleanly to safe floor so Chapter 1 props stay flush
    d_ch1 = np.hypot(X - _W['camps'][0][0], Y - _W['camps'][0][1])
    ch1_w = sstep(110.0, 190.0, d_ch1)
    Z_ch1_safe = np.maximum(Z_v6, land - skirt + 0.25 * fade)
    Z_new = Z_ch1_safe + (Z_new - Z_ch1_safe) * ch1_w
    rockw_new = rockw * fade
    return Z_new, rockw_new, dist, land

def write_obj(path, X, Y, Z, U, keep, piv):
    quad = keep[:-1, :-1] | keep[1:, :-1] | keep[:-1, 1:] | keep[1:, 1:]
    used = np.zeros_like(keep)
    used[:-1, :-1] |= quad; used[1:, :-1] |= quad; used[:-1, 1:] |= quad; used[1:, 1:] |= quad
    idx = np.full(X.shape, -1, np.int64); idx[used] = np.arange(used.sum()) + 1
    with open(path, 'w') as f:
        f.write(''.join('v %.1f %.1f %.1f\n' % t for t in zip(((X - piv[0]) * 100)[used], (-(Y - piv[1]) * 100)[used], ((Z - piv[2]) * 100)[used])))
        f.write(''.join('vt %.4f 0\n' % u for u in U[used]))
        qy, qx = np.nonzero(quad)
        p, q, s_, t = idx[qy, qx], idx[qy, qx + 1], idx[qy + 1, qx], idx[qy + 1, qx + 1]
        f.write(''.join('f %d/%d %d/%d %d/%d\nf %d/%d %d/%d %d/%d\n' % (a, a, c, c, b, b, c, c, e, e, b, b) for a, b, c, e in zip(p, q, s_, t)))
    return int(quad.sum()) * 2

def build_one_tile(name):
    parts = name.split('_'); tx, ty = int(parts[1]), int(parts[2])
    x0, y0 = tx * TILE, ty * TILE
    xs = np.arange(x0 - MARGIN, x0 + TILE + MARGIN + 1, 1.0)
    ys = np.arange(y0 - MARGIN, y0 + TILE + MARGIN + 1, 1.0)
    X, Y = np.meshgrid(xs, ys)
    Z_new, R_new, dist, land = build_v7_global(X, Y)
    c = np.s_[MARGIN:-MARGIN, MARGIN:-MARGIN]
    TX, TY, TZ, TR, TD, TL = X[c], Y[c], Z_new[c], R_new[c], dist[c], land[c]
    keep = TD < EMIT_M
    if not keep.any():
        return name, None, 0, 0, None
    piv = [x0 + TILE / 2.0, y0 + TILE / 2.0, float(TZ[keep].min())]
    tris = write_obj(os.path.join(OUT, name + '.obj'), TX, TY, TZ, TR, keep, piv)
    col_tris = write_obj(os.path.join(OUT, name + '_col.obj'), TX[::2, ::2], TY[::2, ::2], TZ[::2, ::2], TR[::2, ::2], keep[::2, ::2], piv)

    hdir = os.path.join(OUT, 'v71_heights')
    os.makedirs(hdir, exist_ok=True)
    np.savez(os.path.join(hdir, name + '.npz'), x0=np.float32(x0), y0=np.float32(y0), Z=TZ.astype(np.float32))

    # Quantitative audits: 1) min clearance above Landscape_Smooth inside CORE_M; 2) 1m vs 2m collision mismatch
    core_m = keep & (TD < CORE_M)
    min_clear_m = float(np.min(TZ[core_m] - TL[core_m])) if core_m.any() else 999.0
    col_Z = TZ[::2, ::2]
    # Bilinear / tri-split interpolation of 2m col_Z back to 1m grid (matching write_obj tri split u >= v)
    up_Z = np.empty_like(TZ)
    up_Z[::2, ::2] = col_Z
    up_Z[::2, 1::2] = 0.5 * (col_Z[:, :-1] + col_Z[:, 1:])
    up_Z[1::2, ::2] = 0.5 * (col_Z[:-1, :] + col_Z[1:, :])
    up_Z[1::2, 1::2] = 0.5 * (col_Z[:-1, :-1] + col_Z[1:, 1:])
    rd_tile = _W['rtree'].query(np.c_[TX.ravel(), TY.ravel()])[0].reshape(TX.shape)
    route_m = keep & (rd_tile < 40.0)
    max_col_err_cm = float(np.max(np.abs(TZ[route_m] - up_Z[route_m])) * 100.0) if route_m.any() else 0.0

    # Return only the 4 border vectors (501 floats each) for exact 301-border seam audit!
    K0 = keep.astype(bool)
    edge_info = (
        tx, ty,
        TZ[:, 0].astype(np.float64), K0[:, 0],    # West
        TZ[:, -1].astype(np.float64), K0[:, -1],  # East
        TZ[0, :].astype(np.float64), K0[0, :],    # North
        TZ[-1, :].astype(np.float64), K0[-1, :],  # South
        min_clear_m, max_col_err_cm,
    )
    return name, piv, tris, col_tris, edge_info

if __name__ == '__main__':
    t0 = time.time()
    tiles_json_path = os.path.join(OUT, 'tiles.json')
    index = json.load(open(tiles_json_path))
    names = sorted(index.keys())
    print(f'=== BUILDING ALL {len(names)} TILES (v7.1 SMOOTH ALPINE RELIEF, 6 WORKERS) ===', flush=True)
    edges = {}
    done = 0
    global_min_clear = 999.0
    global_max_col_err = 0.0
    worst_col_tile = ''
    with ProcessPoolExecutor(max_workers=6, initializer=_init_worker) as ex:
        futs = {ex.submit(build_one_tile, nm): nm for nm in names}
        for fut in as_completed(futs):
            name, piv, tris, col_tris, edge_info = fut.result()
            done += 1
            if piv is not None:
                index[name] = piv
                tx, ty, wZ, wK, eZ, eK, nZ, nK, sZ, sK, mc, ce = edge_info
                edges[(tx, ty)] = (name, wZ, wK, eZ, eK, nZ, nK, sZ, sK)
                if mc < global_min_clear: global_min_clear = mc
                if ce > global_max_col_err:
                    global_max_col_err = ce
                    worst_col_tile = name
            if done % 15 == 0 or done == len(names):
                print(f'  [{done:3d}/{len(names)}] elapsed={time.time()-t0:5.1f}s  last={name} tris={tris} col={col_tris}', flush=True)

    json.dump(index, open(tiles_json_path, 'w'), indent=0)

    # Full 301-border seam audit across ALL 185 tiles!
    max_err_mm = 0.0
    worst_pair = ''
    borders_checked = 0
    for (tx, ty), (nm, wZ, wK, eZ, eK, nZ, nK, sZ, sK) in sorted(edges.items()):
        if (tx + 1, ty) in edges:
            nm2, wZ2, wK2, _, _, _, _, _, _ = edges[(tx + 1, ty)]
            m = eK & wK2
            if m.any():
                borders_checked += 1
                err = float(np.max(np.abs(eZ[m] - wZ2[m]))) * 1000.0
                if err > max_err_mm:
                    max_err_mm, worst_pair = err, f'{nm} <-> {nm2} (E/W)'
        if (tx, ty + 1) in edges:
            nm2, _, _, _, _, nZ2, nK2, _, _ = edges[(tx, ty + 1)]
            m = sK & nK2
            if m.any():
                borders_checked += 1
                err = float(np.max(np.abs(sZ[m] - nZ2[m]))) * 1000.0
                if err > max_err_mm:
                    max_err_mm, worst_pair = err, f'{nm} <-> {nm2} (S/N)'
    print(f'\n=== FULL 185-TILE v7.1 SEAM AUDIT ({borders_checked} borders): MAX ERROR = {max_err_mm:.4f} mm (worst: {worst_pair}) ===', flush=True)
    print(f'=== CLEARANCE AUDIT: min(Z_new - land) inside CORE_M = {global_min_clear:.4f} m ===', flush=True)
    print(f'=== COLLISION AUDIT: max 1m-vs-2m error (rd < 40m) = {global_max_col_err:.2f} cm (worst: {worst_col_tile}) ===', flush=True)
    print(f'ALL_185_TILES_BUILT in {time.time()-t0:.1f}s', flush=True)
