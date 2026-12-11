# Multiprocessing 1m-resolution route-aware RTIN collision builder for ALL 185 v7.1 DetailTiles.
# Reads Saved/DetailTiles/route/<name>.obj (exact 1m v7.1 visual surface & rock UV)
# Writes Saved/DetailTiles/route_col/<name>_col.obj with:
#   - <= 2.5 cm accuracy within 35 m of walkable route/ropes/camps (zero floating/sinking feet!)
#   - <= 0.25 m at 100 m, <= 1.5 m beyond 250 m (keeps Chaos trimesh RAM low!)
#   - exact two-material split (a_snow / b_rock at ROCK_U=0.25) for SnowTrailComponent::IsRock()
import os, sys, json, time, numpy as np
from concurrent.futures import ProcessPoolExecutor, as_completed
from scipy.spatial import cKDTree

ROOT = r'F:\UE_project\YggdrasilsPeak'
SRC = os.path.join(ROOT, 'Saved/DetailTiles/route')
OUT = os.path.join(ROOT, 'Saved/DetailTiles/route_col')
os.makedirs(OUT, exist_ok=True)

WALK_M, EXACT_ERR, MID_M, MID_ERR, FAR_M, FAR_ERR = 35.0, 0.025, 110.0, 0.25, 260.0, 1.50
ROCK_U = 0.25
TILE, STEP = 500, 1
N = TILE // STEP + 1   # 501
SIZE = 513             # 2^9 + 1
TS = SIZE - 1          # 512

_G = {}

def _init_worker():
    route = np.array([p[:2] for l in json.load(open(os.path.join(ROOT, 'Tools/RoutePlanning/route.json'))) for p in l['pts']]) / 100.0
    dense = np.concatenate([np.linspace(p, q, max(2, int(np.hypot(*(q - p)) / 3)), endpoint=False) for p, q in zip(route[:-1], route[1:])] + [route[-1:]])
    info = json.load(open(os.path.join(ROOT, 'Saved/Compare/ygg_info.json')))
    extra = [np.array(r) / 100.0 for r in info.get('ropes', []) if len(r) > 1]
    pts = [dense] + [np.concatenate([np.linspace(p, q, max(2, int(np.hypot(*(q - p)))), endpoint=False) for p, q in zip(r[:-1], r[1:])]) for r in extra]
    pts.append(np.array([(x / 100, y / 100) for _, x, y in info['camps']]))
    walk_tree = cKDTree(np.concatenate(pts))

    nT = TS * TS * 2 - 2
    nParent = nT - TS * TS
    tri = np.zeros((nT, 4), np.int32)
    for i in range(nT):
        tid = i + 2; ax = ay = bx = by = cx = cy = 0
        if tid & 1: bx = by = cx = TS
        else: ax = ay = cy = TS
        tid >>= 1
        while tid > 1:
            mx, my = (ax + bx) >> 1, (ay + by) >> 1
            if tid & 1: bx, by, ax, ay = ax, ay, cx, cy
            else: ax, ay, bx, by = bx, by, cx, cy
            cx, cy = mx, my; tid >>= 1
        tri[i] = ax, ay, bx, by
    level = np.array([(i + 2).bit_length() for i in range(nT)])
    ax_, ay_, bx_, by_ = tri.T
    mx_, my_ = (ax_ + bx_) >> 1, (ay_ + by_) >> 1
    cx_, cy_ = mx_ + my_ - ay_, my_ + ax_ - mx_
    mid = my_ * SIZE + mx_
    lch = ((ay_ + cy_) >> 1) * SIZE + ((ax_ + cx_) >> 1)
    rch = ((by_ + cy_) >> 1) * SIZE + ((bx_ + cx_) >> 1)
    levels = sorted(set(level.tolist()), reverse=True)
    by_level = {L: np.nonzero(level == L)[0] for L in levels}
    _G.update(walk_tree=walk_tree, nParent=nParent, ay_=ay_, ax_=ax_, by_=by_, bx_=bx_,
              mid=mid, lch=lch, rch=rch, levels=levels, by_level=by_level)

def rtin_errors(H, allow, force):
    h = H.ravel(); err = np.zeros(SIZE * SIZE)
    ay_, ax_, by_, bx_ = _G['ay_'], _G['ax_'], _G['by_'], _G['bx_']
    mid, lch, rch, nParent = _G['mid'], _G['lch'], _G['rch'], _G['nParent']
    own = np.abs((h[ay_ * SIZE + ax_] + h[by_ * SIZE + bx_]) * 0.5 - h[mid]) / allow.ravel()[mid]
    own[force.ravel()[mid]] = np.inf
    for L in _G['levels']:
        ix = _G['by_level'][L]
        v = own[ix]
        par = ix[ix < nParent]
        if len(par):
            vp = np.maximum(err[lch[par]], err[rch[par]])
            v = v.copy(); v[ix < nParent] = np.maximum(v[ix < nParent], vp)
        np.maximum.at(err, mid[ix], v)
    return err

def rtin_mesh(err):
    out = []; stack = [(0, 0, TS, TS, TS, 0), (TS, TS, 0, 0, 0, TS)]
    while stack:
        ax, ay, bx, by, cx, cy = stack.pop()
        mx, my = (ax + bx) >> 1, (ay + by) >> 1
        if abs(ax - cx) + abs(ay - cy) > 1 and err[my * SIZE + mx] > 1.0:
            stack.append((cx, cy, ax, ay, mx, my)); stack.append((bx, by, cx, cy, mx, my))
        else:
            out.append((ay * SIZE + ax, by * SIZE + bx, cy * SIZE + cx))
    return np.array(out, np.int64)

def read_1m_obj(path):
    H = np.full((N, N), np.nan); U = np.zeros((N, N))
    vs, us = [], []
    with open(path, 'r') as f:
        for line in f:
            if line[0] == 'v':
                if line[1] == ' ':
                    vs.append(line[2:].split())
                elif line[1] == 't':
                    us.append(float(line[3:].split()[0]))
            elif line[0] == 'f':
                break
    v = np.array(vs, np.float64)
    i = np.rint(v[:, 0] / 100.0 + TILE / 2.0).astype(int)
    j = np.rint(TILE / 2.0 - v[:, 1] / 100.0).astype(int)
    H[j, i] = v[:, 2]
    U[j, i] = np.array(us[:len(v)], np.float64)
    return H, U

def write_col_obj(path, H, U, tris, used):
    jj, ii = np.nonzero(used)
    idx = np.full(used.shape, -1, np.int64); idx[jj, ii] = np.arange(len(jj)) + 1
    x = (ii * STEP - TILE / 2.0) * 100.0; y = (TILE / 2.0 - jj * STEP) * 100.0
    with open(path, 'w') as f:
        f.write(''.join('v %.1f %.1f %.1f\n' % t for t in zip(x, y, H[jj, ii])))
        f.write(''.join('vt %.4f 0\n' % u for u in U[jj, ii]))
        r, c = np.divmod(tris, SIZE)
        A, B, C = idx[r[:, 0], c[:, 0]], idx[r[:, 1], c[:, 1]], idx[r[:, 2], c[:, 2]]
        rock = (U[r[:, 0], c[:, 0]] + U[r[:, 1], c[:, 1]] + U[r[:, 2], c[:, 2]]) / 3.0 > ROCK_U
        for uname, sel in (('a_snow', ~rock), ('b_rock', rock)):
            if sel.any():
                f.write('usemtl %s\n' % uname)
                f.write(''.join('f %d/%d %d/%d %d/%d\n' % (p, p, q, q, s, s) for p, q, s in zip(A[sel], B[sel], C[sel])))
        return int(rock.sum()), int((~rock).sum())

def build_one_col(item):
    name, piv = item
    H0, U0 = read_1m_obj(os.path.join(SRC, name + '.obj'))
    have = ~np.isnan(H0)
    H = np.zeros((SIZE, SIZE)); H[:N, :N] = np.where(have, H0, 0.0) / 100.0
    jj, ii = np.mgrid[0:N, 0:N]
    X = piv[0] - TILE / 2.0 + ii * STEP
    Y = piv[1] - TILE / 2.0 + jj * STEP
    d = _G['walk_tree'].query(np.c_[X.ravel(), Y.ravel()])[0].reshape(N, N)
    t1 = np.clip((d - WALK_M) / (MID_M - WALK_M), 0.0, 1.0); t1 = t1 * t1 * (3.0 - 2.0 * t1)
    t2 = np.clip((d - MID_M) / (FAR_M - MID_M), 0.0, 1.0); t2 = t2 * t2 * (3.0 - 2.0 * t2)
    allow = np.full((SIZE, SIZE), 1e9)
    allow[:N, :N] = np.where(d <= MID_M, EXACT_ERR + (MID_ERR - EXACT_ERR) * t1, MID_ERR + (FAR_ERR - MID_ERR) * t2)

    force = np.zeros((SIZE, SIZE), bool)
    force[N:, :] = True; force[:, N:] = True
    border = np.zeros((N, N), bool); border[0, :] = border[-1, :] = border[:, 0] = border[:, -1] = True
    hole = ~have
    near_hole = hole.copy()
    near_hole[1:, :] |= hole[:-1, :]; near_hole[:-1, :] |= hole[1:, :]; near_hole[:, 1:] |= hole[:, :-1]; near_hole[:, :-1] |= hole[:, 1:]
    f2 = near_hole.copy()
    f2[1:, :] |= near_hole[:-1, :]; f2[:-1, :] |= near_hole[1:, :]; f2[:, 1:] |= near_hole[:, :-1]; f2[:, :-1] |= near_hole[:, 1:]
    force[:N, :N] = border | f2

    err = rtin_errors(H, allow, force)
    tris = rtin_mesh(err)
    r, c = np.divmod(tris, SIZE)
    inside = (r < N).all(1) & (c < N).all(1)
    tris = tris[inside]; r, c = r[inside], c[inside]
    ok = have[r, c].all(1); tris = tris[ok]
    used = np.zeros((N, N), bool); rr, cc = np.divmod(tris.ravel(), SIZE); used[rr, cc] = True
    nrock, nsnow = write_col_obj(os.path.join(OUT, name + '_col.obj'), np.where(have, H0, 0.0), U0, tris, used)
    return name, len(tris), nrock, nsnow

if __name__ == '__main__':
    t0 = time.time()
    tiles = json.load(open(os.path.join(SRC, 'tiles.json')))
    items = sorted(tiles.items())
    print(f'=== BUILDING 185 1m-RTIN COLLISION MESHES (6 WORKERS) ===', flush=True)
    tot_tris = 0
    max_tris = 0
    worst_tile = ''
    done = 0
    with ProcessPoolExecutor(max_workers=6, initializer=_init_worker) as ex:
        futs = [ex.submit(build_one_col, it) for it in items]
        for fut in as_completed(futs):
            name, ntris, nrock, nsnow = fut.result()
            done += 1
            tot_tris += ntris
            if ntris > max_tris: max_tris, worst_tile = ntris, name
            if done % 25 == 0 or done == len(items):
                print(f'  [{done:3d}/{len(items)}] elapsed={time.time()-t0:5.1f}s last={name} tris={ntris} (snow={nsnow}, rock={nrock})', flush=True)
    print(f'COL_1M_RTIN_DONE: total_tris={tot_tris:,} (avg {tot_tris//len(items):,}/tile, max={max_tris:,} on {worst_tile}) in {time.time()-t0:.1f}s', flush=True)
