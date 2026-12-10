# Builds RTIN collision meshes (Saved/DetailTiles/route_col/<tile>_col.obj) ONLY for the 16 4x4 prototype tiles
# using build_route_collision's exact functions (exact winding, cm->m scaling, UV/material slots, ROCK_U = 0.15).
import os, sys, json, numpy as np
sys.path.insert(0, r'F:\UE_project\YggdrasilsPeak\Tools\Terrain')
import build_route_collision as brc

brc.ROCK_U = 0.15
PATCH_NAMES = [f'R_{tx}_{ty}' for ty in (29, 30, 31, 32) for tx in (23, 24, 25, 26)]
tiles = json.load(open(os.path.join(brc.SRC, 'tiles.json')))

for k, name in enumerate(PATCH_NAMES):
    piv = tiles[name]
    H0, U0 = brc.read_grid(os.path.join(brc.SRC, name + '_col.obj'))
    have = ~np.isnan(H0)
    H = np.zeros((brc.SIZE, brc.SIZE))
    H[:brc.N, :brc.N] = np.where(have, H0, 0.0) / 100.0  # metres for RTIN error check!
    jj, ii = np.mgrid[0:brc.N, 0:brc.N]
    X = piv[0] - brc.TILE / 2 + ii * brc.STEP
    Y = piv[1] - brc.TILE / 2 + jj * brc.STEP
    d = brc.walk_tree.query(np.c_[X.ravel(), Y.ravel()])[0].reshape(brc.N, brc.N)
    t = np.clip((d - brc.WALK_M) / (brc.FAR_M - brc.WALK_M), 0.0, 1.0)
    t = t * t * (3.0 - 2.0 * t)
    allow = np.full((brc.SIZE, brc.SIZE), 1e9)
    allow[:brc.N, :brc.N] = brc.EXACT_ERR + (brc.FAR_ERR - brc.EXACT_ERR) * t
    force = np.zeros((brc.SIZE, brc.SIZE), bool)
    force[brc.N:, :] = True
    force[:, brc.N:] = True
    border = np.zeros((brc.N, brc.N), bool)
    border[0, :] = border[-1, :] = border[:, 0] = border[:, -1] = True
    hole = ~have
    near_hole = hole.copy()
    near_hole[1:, :] |= hole[:-1, :]; near_hole[:-1, :] |= hole[1:, :]; near_hole[:, 1:] |= hole[:, :-1]; near_hole[:, :-1] |= hole[:, 1:]
    f2 = near_hole.copy()
    f2[1:, :] |= near_hole[:-1, :]; f2[:-1, :] |= near_hole[1:, :]; f2[:, 1:] |= near_hole[:, :-1]; f2[:, :-1] |= near_hole[:, 1:]
    force[:brc.N, :brc.N] = border | f2
    err = brc.rtin_errors(H, allow, force)
    tris = brc.rtin_mesh(err)
    r, c = np.divmod(tris, brc.SIZE)
    inside = (r < brc.N).all(1) & (c < brc.N).all(1)
    tris = tris[inside]; r, c = r[inside], c[inside]
    ok = have[r, c].all(1)
    tris = tris[ok]
    used = np.zeros((brc.N, brc.N), bool)
    rr, cc = np.divmod(tris.ravel(), brc.SIZE)
    used[rr, cc] = True
    nrock, nsnow = brc.write_obj(os.path.join(brc.OUT, name + '_col.obj'), np.where(have, H0, 0.0), U0, tris, used)
    print(f'[{k+1:2d}/16] col {name}: tris={len(tris)} (snow={nsnow}, rock={nrock})', flush=True)
print('COL_BUILD_DONE')
