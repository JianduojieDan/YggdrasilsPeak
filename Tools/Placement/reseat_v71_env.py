# Runs inside UE 5.8 Editor via uepy.
# Targeted re-seat of Rocks_Route, Rocks_Baked, Icefall_S01..S11/TestPatch onto v7.1 DetailTile heights,
# enables solid collision on SM_IceR_01..06 off-route (clearing 3.5m around route.json),
# and prunes ForestStreamer trees above 4,380m (realistic Khumbu treeline).
import array, glob, io, json, math, os, struct, zipfile
import unreal

ROOT = "F:/UE_project/YggdrasilsPeak"
HDIR = f"{ROOT}/Saved/DetailTiles/route/v71_heights"
ROUTE_JSON = f"{ROOT}/Tools/RoutePlanning/route.json"
SURVIVAL_REF_ELEV = 6326.3
SURVIVAL_REF_Z = 129770.0
MAX_TREE_ELEV = 4380.0
MAX_TREE_Z = SURVIVAL_REF_Z + (MAX_TREE_ELEV - SURVIVAL_REF_ELEV) * 100.0  # -64860 cm

def load_npy_array(buf):
    # Minimal pure-Python .npy parser for float32 2D or scalar
    assert buf[:6] == b'\x93NUMPY'
    ver = buf[6]
    hlen = struct.unpack('<H' if ver == 1 else '<I', buf[8:10 if ver == 1 else 12])[0]
    hdr_end = (10 if ver == 1 else 12) + hlen
    hdr = buf[10 if ver == 1 else 12:hdr_end].decode('latin1')
    # parse shape
    s0 = hdr.split("'shape':")[1].split('(')[1].split(')')[0]
    dims = [int(p.strip()) for p in s0.split(',') if p.strip()]
    arr = array.array('f')
    arr.frombytes(buf[hdr_end:])
    return dims, arr

tiles = {}
for path in glob.glob(f"{HDIR}/R_*.npz"):
    name = os.path.basename(path)[:-4]
    parts = name.split('_')
    tx, ty = int(parts[1]), int(parts[2])
    with zipfile.ZipFile(path, 'r') as zf:
        _, x0a = load_npy_array(zf.read('x0.npy'))
        _, y0a = load_npy_array(zf.read('y0.npy'))
        dims, za = load_npy_array(zf.read('Z.npy'))
        tiles[(tx, ty)] = (float(x0a[0]), float(y0a[0]), dims[0], dims[1], za)
print(f"Loaded {len(tiles)} v7.1 height tiles")

def ground_cm(x_cm, y_cm):
    xm = x_cm * 0.01
    ym = y_cm * 0.01
    tx = int(math.floor(xm / 500.0))
    ty = int(math.floor(ym / 500.0))
    t = tiles.get((tx, ty))
    if not t:
        return None
    x0, y0, ny, nx, za = t
    fx = xm - x0
    fy = ym - y0
    if fx < 0.0 or fy < 0.0 or fx > nx - 1.0001 or fy > ny - 1.0001:
        return None
    ix = min(nx - 2, max(0, int(math.floor(fx))))
    iy = min(ny - 2, max(0, int(math.floor(fy))))
    ux = fx - ix
    uy = fy - iy
    z00 = za[iy * nx + ix]
    z10 = za[iy * nx + ix + 1]
    z01 = za[(iy + 1) * nx + ix]
    z11 = za[(iy + 1) * nx + ix + 1]
    z_m = (z00 * (1.0 - ux) + z10 * ux) * (1.0 - uy) + (z01 * (1.0 - ux) + z11 * ux) * uy
    gx = ((z10 - z00) * (1.0 - uy) + (z11 - z01) * uy)
    gy = ((z01 - z00) * (1.0 - ux) + (z11 - z10) * ux)
    return z_m * 100.0, math.hypot(gx, gy)

# Load route polyline segments (2D XY in cm) bucketed into 2000 cm grid cells for fast distance checks
route_segs = []
seg_grid = {}
GRID_CELL = 2000.0
for leg in json.load(open(ROUTE_JSON)):
    pts = leg["pts"]
    for i in range(0, len(pts) - 1):
        ax, ay = pts[i][0], pts[i][1]
        bx, by = pts[i + 1][0], pts[i + 1][1]
        sid = len(route_segs)
        route_segs.append((ax, ay, bx, by))
        x0_c = int(math.floor((min(ax, bx) - 500.0) / GRID_CELL))
        x1_c = int(math.floor((max(ax, bx) + 500.0) / GRID_CELL))
        y0_c = int(math.floor((min(ay, by) - 500.0) / GRID_CELL))
        y1_c = int(math.floor((max(ay, by) + 500.0) / GRID_CELL))
        for cx in range(x0_c, x1_c + 1):
            for cy in range(y0_c, y1_c + 1):
                seg_grid.setdefault((cx, cy), []).append(sid)

def dist_to_route_xy(x, y):
    cx = int(math.floor(x / GRID_CELL))
    cy = int(math.floor(y / GRID_CELL))
    cand = seg_grid.get((cx, cy))
    if not cand:
        return 1e9
    best2 = 1e18
    for sid in cand:
        ax, ay, bx, by = route_segs[sid]
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        t = 0.0 if l2 < 1e-6 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / l2))
        px, py = ax + t * dx, ay + t * dy
        d2 = (x - px) ** 2 + (y - py) ** 2
        if d2 < best2:
            best2 = d2
    return math.sqrt(best2)

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = eas.get_all_level_actors()

# Sanity check height grid vs DetailTile_R_* at 3 camp landmarks
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
for a in actors:
    if a.get_class().get_name() == 'RouteLandmark':
        loc = a.get_actor_location()
        g = ground_cm(loc.x, loc.y)
        if g:
            print(f"Height sanity {a.get_actor_label()}: grid_z={g[0]:.1f}cm actor_z={loc.z:.1f}cm diff={g[0]-loc.z:.1f}cm")

def world_bbox_z_and_rad(sm, tr):
    b = sm.get_bounding_box()
    q = tr.rotation
    s = tr.scale3d
    zs = []
    xs = []
    ys = []
    for bx in (b.min.x, b.max.x):
        for by in (b.min.y, b.max.y):
            for bz in (b.min.z, b.max.z):
                v = q.rotate_vector(unreal.Vector(bx * s.x, by * s.y, bz * s.z))
                xs.append(v.x); ys.append(v.y); zs.append(v.z)
    rad_xy = 0.5 * math.hypot(max(xs) - min(xs), max(ys) - min(ys))
    return tr.translation.z + min(zs), tr.translation.z + max(zs), max(zs) - min(zs), rad_xy

# 1. Re-seat Rocks_Route and Rocks_Baked
for lbl in ('Rocks_Route', 'Rocks_Baked'):
    act = next((a for a in actors if a.get_actor_label() == lbl), None)
    if not act:
        continue
    isms = act.get_components_by_class(unreal.InstancedStaticMeshComponent)
    total_moved = 0
    total_inst = 0
    for c in isms:
        sm = c.static_mesh
        cnt = c.get_instance_count()
        if not sm or cnt == 0:
            continue
        total_inst += cnt
        trs = [c.get_instance_transform(i, True) for i in range(cnt)]
        moved = 0
        for tr in trs:
            g = ground_cm(tr.translation.x, tr.translation.y)
            if not g:
                continue
            gz, slope = g
            z_bot, z_top, h_w, rad_xy = world_bbox_z_and_rad(sm, tr)
            if h_w < 1.0:
                continue
            # Ensure lowest bbox corner sits below slope-adjusted ground so nothing floats even on steep terrain
            slope_drop = min(rad_xy * slope * 0.55, h_w * 0.45)
            sink = max(8.0, min(65.0, 0.25 * h_w)) + slope_drop
            target_bot = gz - sink
            # Move if floating (z_bot > gz - 4) OR buried completely below ground (z_top < gz + 6)
            if z_bot > gz - 4.0 or z_top < gz + 6.0:
                tr.translation.z += (target_bot - z_bot)
                moved += 1
        if moved > 0:
            c.batch_update_instances_transforms(0, trs, True, True, True)
            total_moved += moved
        print(f"  {lbl} [{sm.get_name()}]: {cnt} total, reseated {moved}")
    print(f"RESEAT {lbl}: {total_moved}/{total_inst} updated")

# 2. Fix SM_IceR_01..06 collision & re-seat Icefall_S01..S11 + Icefall_TestPatch
ice_assets_fixed = set()
ice_actors = [a for a in actors if a.get_actor_label().startswith('Icefall_')]
for a in ice_actors:
    isms = a.get_components_by_class(unreal.InstancedStaticMeshComponent)
    act_moved = 0
    act_cleared = 0
    for c in isms:
        sm = c.static_mesh
        cnt = c.get_instance_count()
        if not sm or cnt == 0:
            continue
        sm_name = sm.get_name()
        is_ice_r = sm_name.startswith('SM_IceR_')
        if is_ice_r:
            if sm_name not in ice_assets_fixed:
                bs = sm.get_editor_property('body_setup')
                if bs:
                    bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
                unreal.EditorAssetLibrary.save_loaded_asset(sm, False)
                ice_assets_fixed.add(sm_name)
            c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)

        trs = [c.get_instance_transform(i, True) for i in range(cnt)]
        remove_idx = []
        moved = 0
        for i, tr in enumerate(trs):
            # Clear SM_IceR_* mounds directly blocking the walkable route polyline (within 350cm)
            if is_ice_r and dist_to_route_xy(tr.translation.x, tr.translation.y) < 350.0:
                remove_idx.append(i)
                continue
            g = ground_cm(tr.translation.x, tr.translation.y)
            if not g:
                continue
            gz, slope = g
            z_bot, z_top, h_w, rad_xy = world_bbox_z_and_rad(sm, tr)
            if h_w < 1.0:
                continue
            slope_drop = min(rad_xy * slope * 0.55, h_w * 0.45)
            sink = max(12.0, min(140.0, 0.25 * h_w)) + slope_drop
            target_bot = gz - sink
            if z_bot > gz - 5.0 or z_top < gz + 10.0:
                tr.translation.z += (target_bot - z_bot)
                moved += 1
        if moved > 0:
            c.batch_update_instances_transforms(0, trs, True, True, True)
            act_moved += moved
        if remove_idx:
            if hasattr(c, 'remove_instances'):
                c.remove_instances(remove_idx)
            else:
                for idx_r in sorted(remove_idx, reverse=True):
                    c.remove_instance(idx_r)
            act_cleared += len(remove_idx)
    print(f"ICEFALL {a.get_actor_label()}: reseated={act_moved}, cleared_on_route={act_cleared}")

# 3. Prune ForestStreamer trees above 4,380m & re-seat remaining valley trees onto v7.1
fs = next((a for a in actors if a.get_class().get_name() == 'ForestStreamer'), None)
if fs:
    sets = list(fs.get_editor_property('sets'))
    tot_before = 0
    tot_after = 0
    tot_seated = 0
    for si, s in enumerate(sets):
        insts = list(s.get_editor_property('instances'))
        tot_before += len(insts)
        kept = []
        for tr in insts:
            if tr.translation.z > MAX_TREE_Z:
                continue
            g = ground_cm(tr.translation.x, tr.translation.y)
            if g:
                gz, _ = g
                if abs(tr.translation.z - (gz - 20.0)) > 25.0:
                    tr.translation.z = gz - 20.0
                    tot_seated += 1
            kept.append(tr)
        s.set_editor_property('instances', kept)
        tot_after += len(kept)
    fs.set_editor_property('sets', sets)
    print(f"FOREST_PRUNED: {tot_before} -> {tot_after} (removed {tot_before - tot_after} trees >{MAX_TREE_ELEV:.0f}m, reseated {tot_seated})")

saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("RESEAT_V71_ENV_DONE: saved_map=", saved)
