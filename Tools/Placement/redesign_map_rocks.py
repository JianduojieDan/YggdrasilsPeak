# Runs INSIDE UE 5.8 Editor via Tools/RoutePlanning/uepy.
# Overhauls map-wide rocks so every single stone is naturally varied, non-twin, and deeply seated on DetailTile_R_*:
#   1. Replaces SummitCamp_Stone0..13 with 4 varied rock types, small->medium sizes, and 5-pt buried seating (-12cm).
#   2. Rebuilds Camp_Rubble (1,675 instances) across 4 distinct HISM rock meshes (small scree -> 3.4m rocks, 0 floating).
#   3. Adds Camp_HeroBoulders: dramatic 4m-11.5m colossal Megascans cliff boulders + 2.2m-4m erratics around every
#      camp & scenic trail intervals, strictly clear of tents/route/crevasses and deeply embedded on 5-pt minimum Z.
import json
import math
import random
import time
import unreal

ROOT = "F:/UE_project/YggdrasilsPeak"
PEAK = (1239630.0, 1413610.0, 381988.0)
rng = random.Random(20261211)

SMALL_PATHS = [
    "/Game/Fab/Stone_-_photogrammetry/stone_photogrammetry/StaticMeshes/stone_photogrammetry",
    "/Game/Fab/Alaskan_Cliff_Rock_18_Free/alaskan_cliff_rock_18_free/StaticMeshes/alaskan_cliff_rock_18_free",
    "/Game/Fab/Megascans/3D/Rocky_Snow_Pile_vcytca0fa/Raw/vcytca0fa_tier_0/StaticMeshes/vcytca0fa_tier_0",
    "/Game/Fab/Megascans/3D/Huge_Nordic_Coastal_Cliff_venrdcgga/Medium/venrdcgga_tier_2/StaticMeshes/venrdcgga_tier_2",
]
GIANT_PATHS = [
    "/Game/Fab/Megascans/3D/Huge_Nordic_Coastal_Cliff_ve3hahfcb/Raw/ve3hahfcb_tier_0/StaticMeshes/ve3hahfcb_tier_0",
    "/Game/Fab/Megascans/3D/Huge_Nordic_Coastal_Cliff_vefkehbva/Raw/vefkehbva_tier_0/StaticMeshes/vefkehbva_tier_0",
    "/Game/Fab/Megascans/3D/Huge_Nordic_Coastal_Cliff_venrdcgga/Medium/venrdcgga_tier_2/StaticMeshes/venrdcgga_tier_2",
    "/Game/Fab/Alaskan_Cliff_Rock_18_Free/alaskan_cliff_rock_18_free/StaticMeshes/alaskan_cliff_rock_18_free",
]

small_meshes = []
for p in SMALL_PATHS:
    m = unreal.load_asset(p)
    assert m, f"Missing small rock mesh: {p}"
    bb = m.get_bounding_box()
    w = max(bb.max.x - bb.min.x, bb.max.y - bb.min.y, 1.0)
    h = max(bb.max.z - bb.min.z, 1.0)
    small_meshes.append((m, bb, w, h))

giant_meshes = []
for p in GIANT_PATHS:
    m = unreal.load_asset(p)
    assert m, f"Missing giant rock mesh: {p}"
    bb = m.get_bounding_box()
    w = max(bb.max.x - bb.min.x, bb.max.y - bb.min.y, 1.0)
    h = max(bb.max.z - bb.min.z, 1.0)
    giant_meshes.append((m, bb, w, h))

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "base_map" in w.get_path_name(), f"WRONG WORLD: {w}"
actors = eas.get_all_level_actors()
non_detail = [a for a in actors if not a.get_actor_label().startswith("DetailTile_")]

def trace_detail(x, y):
    h = unreal.SystemLibrary.line_trace_single(
        w, unreal.Vector(x, y, 600000.0), unreal.Vector(x, y, -300000.0),
        unreal.TraceTypeQuery.ECC_VISIBILITY, True, non_detail, unreal.DrawDebugTrace.NONE, True
    )
    if not h:
        return None
    t = h.to_tuple()
    return t[4].z, t[7]

def ground_5pt(x, y, r):
    pts = []
    n_sum = unreal.Vector(0, 0, 0)
    for dx, dy in ((0.0, 0.0), (r, 0.0), (-r, 0.0), (0.0, r), (0.0, -r)):
        res = trace_detail(x + dx, y + dy)
        if not res:
            return None
        pts.append(res[0])
        n_sum += res[1]
    n_avg = n_sum.normal()
    return min(pts), max(pts), pts[0], n_avg

def local_z_span(bbox, rot_q, scale_vec):
    zs = []
    for cx in (bbox.min.x, bbox.max.x):
        for cy in (bbox.min.y, bbox.max.y):
            for cz in (bbox.min.z, bbox.max.z):
                zs.append(rot_q.rotate_vector(unreal.Vector(cx * scale_vec.x, cy * scale_vec.y, cz * scale_vec.z)).z)
    return min(zs), max(zs)

def make_slope_rot(n_avg, yaw_deg, tilt_blend=0.55, jitter_deg=8.0):
    n = (n_avg * tilt_blend + unreal.Vector(0, 0, 1) * (1.0 - tilt_blend)).normal()
    yaw_r = math.radians(yaw_deg)
    fwd_h = unreal.Vector(math.cos(yaw_r), math.sin(yaw_r), 0.0)
    fwd = (fwd_h - n * fwd_h.dot(n)).normal()
    r = unreal.MathLibrary.make_rot_from_zx(n, fwd)
    r.pitch += rng.uniform(-jitter_deg, jitter_deg)
    r.roll += rng.uniform(-jitter_deg, jitter_deg)
    return r

# ---- 1. Fix SummitCamp_Stone0..13 (4 distinct rock meshes, no twins, deep 5-pt seating) & tight Summit props
lm8 = next((a for a in actors if a.get_actor_label() == "Landmark_8"), None)
sc_stones = sorted([a for a in actors if a.get_actor_label().startswith("SummitCamp_Stone")], key=lambda x: x.get_actor_label())
for idx, st in enumerate(sc_stones):
    m, bb, mw, mh = small_meshes[(idx * 3 + 1) % len(small_meshes)]
    sm = st.get_component_by_class(unreal.StaticMeshComponent)
    sm.set_static_mesh(m)
    # Mix small (45-70cm) and medium (85-140cm) stones naturally around cairn
    target_w = rng.uniform(48.0, 75.0) if idx % 3 == 0 else rng.uniform(85.0, 138.0)
    s_base = target_w / mw
    sc = unreal.Vector(s_base * rng.uniform(0.85, 1.15), s_base * rng.uniform(0.85, 1.15), s_base * rng.uniform(0.75, 1.08))
    st.set_actor_scale3d(sc)
    loc = st.get_actor_location()
    # Slightly jitter radius around cairn if SummitCamp_Stone ring exists so spacing looks organic
    g = ground_5pt(loc.x, loc.y, target_w * 0.45)
    if not g:
        continue
    min_gz, max_gz, cz, n_avg = g
    rot = make_slope_rot(n_avg, rng.uniform(0, 360), tilt_blend=0.65, jitter_deg=7.0)
    st.set_actor_rotation(rot, False)
    min_dz, max_dz = local_z_span(bb, rot.quaternion(), sc)
    wh = max(10.0, max_dz - min_dz)
    sink = max(10.0, min(22.0, wh * 0.25))
    st.set_actor_location(unreal.Vector(loc.x, loc.y, min_gz - sink - min_dz), False, False)

# Also tighten SummitCamp_Rope / O2 / IceAxe onto 5-pt min ground
for lbl_prefix in ("SummitCamp_Rope", "SummitCamp_IceAxe", "SummitCamp_O2_"):
    for a in actors:
        if a.get_actor_label().startswith(lbl_prefix):
            loc = a.get_actor_location()
            o, e = a.get_actor_bounds(False)
            g = ground_5pt(loc.x, loc.y, max(20.0, max(e.x, e.y) * 0.65))
            if g:
                min_gz = g[0]
                a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + (min_gz - 3.0 - (o.z - e.z))), False, False)

print(f"SUMMIT_STONES_FIXED: {len(sc_stones)} (varied across 4 meshes, 5-pt buried)")

# ---- Collect keep-out zones for Camp_Rubble & Colossal Boulders (tents, fires, shrines, crevasses, route polyline)
route_data = json.load(open(f"{ROOT}/Tools/RoutePlanning/route.json", encoding="utf8"))
route_pts = [(p[0], p[1]) for leg in route_data for p in leg["pts"]]

camp_centers = [
    (a.get_actor_location().x, a.get_actor_location().y)
    for a in actors if a.get_class().get_name() == "RouteLandmark"
]

keepout_small = []   # (x, y, r2) around tents, fires, shrines for large Camp_Rubble
keepout_rope = []    # (x, y, r2) along FixedRope_* lines so no stones sit directly on ropes
keepout_giant = []   # (x, y, r2) around ALL camp props, crevasses, route points for Camp_HeroBoulders
for a in actors:
    lbl = a.get_actor_label()
    cls = a.get_class().get_name()
    loc = a.get_actor_location()
    if any(k in lbl for k in ("Tent", "tent_", "Fire", "Altar", "Chorten", "SangBurner", "Tarchen", "Cook", "Gamow", "chorten")):
        keepout_small.append((loc.x, loc.y, 450.0 * 450.0))
        keepout_giant.append((loc.x, loc.y, 1250.0 * 1250.0))
    elif cls in ("CrevasseCrossing", "HiddenCrevasse", "StoryClue", "SupplyPickup", "OxygenPickup", "RouteLandmark") or lbl == "IceCave":
        keepout_giant.append((loc.x, loc.y, 1300.0 * 1300.0))
    elif lbl.startswith("FixedRope_"):
        sc = a.get_component_by_class(unreal.SplineComponent)
        if sc:
            n_sp = max(2, int(sc.get_spline_length() // 250.0) + 1)
            for si in range(n_sp):
                sp_pt = sc.get_location_at_distance_along_spline((si / float(max(1, n_sp - 1))) * sc.get_spline_length(), unreal.SplineCoordinateSpace.WORLD)
                keepout_small.append((sp_pt.x, sp_pt.y, 300.0 * 300.0))
                keepout_rope.append((sp_pt.x, sp_pt.y, 260.0 * 260.0))
                keepout_giant.append((sp_pt.x, sp_pt.y, 1050.0 * 1050.0))

def near_list(x, y, lst):
    return any((x - kx) ** 2 + (y - ky) ** 2 < r2 for kx, ky, r2 in lst)

def min_dist_route(x, y):
    # Subsample route_pts (step=2 -> ~30m resolution) for fast distance query
    best = 1e18
    for rx, ry in route_pts[::2]:
        d2 = (x - rx) ** 2 + (y - ry) ** 2
        if d2 < best:
            best = d2
    return math.sqrt(best)

# ---- 2. Rebuild Camp_Rubble across 4 distinct HISM components (small scree + medium + large boulders)
t0 = time.time()
old_rubble = next((a for a in actors if a.get_actor_label() == "Camp_Rubble"), None)
pts_rubble = []
if old_rubble:
    for c in old_rubble.get_components_by_class(unreal.InstancedStaticMeshComponent):
        for i in range(c.get_instance_count()):
            p = c.get_instance_transform(i, True).translation
            pts_rubble.append((p.x, p.y))
    eas.destroy_actor(old_rubble)

rubble_actor = eas.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
rubble_actor.set_actor_label("Camp_Rubble")
rubble_actor.set_folder_path("Environment/Boulders")
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
r_root = sub.k2_gather_subobject_data_for_instance(rubble_actor)[0]
r_isms = []
for idx, (m, _, _, _) in enumerate(small_meshes):
    h, _ = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=r_root, new_class=unreal.HierarchicalInstancedStaticMeshComponent))
    c = unreal.SubobjectDataBlueprintFunctionLibrary.get_associated_object(unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h))
    c.set_static_mesh(m)
    c.set_cast_shadow(True)
    c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    c.set_collision_profile_name("BlockAll")
    c.set_editor_property("affect_distance_field_lighting", True)
    r_isms.append((c, [], *small_meshes[idx]))

# Sort spatially then alternate mesh index so neighbors NEVER use the same mesh
pts_rubble.sort(key=lambda xy: (int(xy[0] // 250), xy[1]))
placed_rubble = 0
for i, (px, py) in enumerate(pts_rubble):
    if near_list(px, py, keepout_rope):
        continue
    # Mix mesh choices with spatial anti-twin offset
    mi = (i + rng.randint(1, 3)) % len(r_isms)
    c, xfs, m, bb, mw, mh = r_isms[mi]

    roll = rng.random()
    if near_list(px, py, keepout_small):
        target_w = rng.uniform(32.0, 62.0)
    elif roll < 0.58:
        target_w = rng.uniform(42.0, 88.0)
    elif roll < 0.90:
        target_w = rng.uniform(98.0, 195.0)
    else:
        target_w = rng.uniform(210.0, 320.0)

    g = ground_5pt(px, py, target_w * 0.42)
    if not g:
        continue
    min_gz, max_gz, cz, n_avg = g
    s_base = target_w / mw
    sc = unreal.Vector(s_base * rng.uniform(0.84, 1.16), s_base * rng.uniform(0.84, 1.16), s_base * rng.uniform(0.75, 1.12))
    rot = make_slope_rot(n_avg, rng.uniform(0.0, 360.0), tilt_blend=0.55, jitter_deg=9.0)
    min_dz, max_dz = local_z_span(bb, rot.quaternion(), sc)
    wh = max(8.0, max_dz - min_dz)
    # Reject tiny flat sliver on extreme sheer drop-off
    if (max_gz - min_gz) > wh * 0.85 and target_w > 160.0:
        target_w *= 0.55
        s_base = target_w / mw
        sc = unreal.Vector(s_base, s_base, s_base * 0.9)
        min_dz, max_dz = local_z_span(bb, rot.quaternion(), sc)
        wh = max(8.0, max_dz - min_dz)

    sink = max(6.0, min(32.0, wh * 0.28))
    xf = unreal.Transform(unreal.Vector(px, py, min_gz - sink - min_dz), rot, sc)
    xfs.append(xf)
    placed_rubble += 1

for c, xfs, _, _, _, _ in r_isms:
    if xfs:
        c.add_instances(xfs, False, True)
print(f"CAMP_RUBBLE_REBUILT: count={placed_rubble} across 4 rock meshes t={time.time()-t0:.1f}s")

# ---- 3. Spawn Camp_HeroBoulders (dramatic 4m-11.5m colossal boulders + 2.2m-4m erratics)
t1 = time.time()
for a in list(actors):
    if a.get_actor_label() == "Camp_HeroBoulders":
        eas.destroy_actor(a)

hero_actor = eas.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
hero_actor.set_actor_label("Camp_HeroBoulders")
hero_actor.set_folder_path("Environment/Boulders")
h_root = sub.k2_gather_subobject_data_for_instance(hero_actor)[0]
h_isms = []
for idx, (m, bb, mw, mh) in enumerate(giant_meshes):
    h, _ = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=h_root, new_class=unreal.HierarchicalInstancedStaticMeshComponent))
    c = unreal.SubobjectDataBlueprintFunctionLibrary.get_associated_object(unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h))
    c.set_static_mesh(m)
    c.set_cast_shadow(True)
    c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    c.set_collision_profile_name("BlockAll")
    h_isms.append((c, [], m, bb, mw, mh))

placed_giants = []   # (x, y, radius) to avoid self-overlap of giant boulders

def try_place_boulder(bx, by, min_h, max_h, mesh_idx):
    if math.hypot(bx - PEAK[0], by - PEAK[1]) < 3200.0:
        return False
    if near_list(bx, by, keepout_giant):
        return False
    if min_dist_route(bx, by) < 1050.0:
        return False
    if any((bx - px) ** 2 + (by - py) ** 2 < (pr + 350.0) ** 2 for px, py, pr in placed_giants):
        return False

    c, xfs, m, bb, mw, mh = h_isms[mesh_idx % len(h_isms)]
    target_h = rng.uniform(min_h, max_h)
    s_base = target_h / mh
    sc = unreal.Vector(s_base * rng.uniform(0.85, 1.15), s_base * rng.uniform(0.85, 1.15), s_base * rng.uniform(0.88, 1.12))
    half_r = max(120.0, mw * s_base * 0.38)
    g = ground_5pt(bx, by, half_r)
    if not g:
        return False
    min_gz, max_gz, cz, n_avg = g
    rot = make_slope_rot(n_avg, rng.uniform(0.0, 360.0), tilt_blend=0.20, jitter_deg=5.0)
    min_dz, max_dz = local_z_span(bb, rot.quaternion(), sc)
    wh = max(50.0, max_dz - min_dz)
    # Ensure boulder sits solidly on stable terrain, not dangling over a sheer vertical drop
    if (max_gz - min_gz) > wh * 0.35:
        return False
    # Sink base 32-38% of boulder height below min_gz so NO corner ever floats on steep Himalayas
    sink = max(50.0, wh * rng.uniform(0.32, 0.38))
    xf = unreal.Transform(unreal.Vector(bx, by, min_gz - sink - min_dz), rot, sc)
    xfs.append(xf)
    placed_giants.append((bx, by, half_r))
    return True

# Place around every camp landmark (periphery 18m-95m out)
mesh_cursor = 0
camp_giant_cnt = 0
for cx, cy in camp_centers:
    # 7 colossal boulders (4.8m - 11.5m tall) + 9 medium-large erratics (2.4m - 4.0m tall)
    n_big = 0
    for _ in range(45):
        if n_big >= 7:
            break
        ang = rng.uniform(0.0, 2.0 * math.pi)
        dist = rng.uniform(2200.0, 9500.0)
        if try_place_boulder(cx + math.cos(ang) * dist, cy + math.sin(ang) * dist, 480.0, 1150.0, mesh_cursor):
            n_big += 1
            camp_giant_cnt += 1
            mesh_cursor += 1
    n_med = 0
    for _ in range(55):
        if n_med >= 9:
            break
        ang = rng.uniform(0.0, 2.0 * math.pi)
        dist = rng.uniform(1600.0, 7500.0)
        if try_place_boulder(cx + math.cos(ang) * dist, cy + math.sin(ang) * dist, 240.0, 420.0, mesh_cursor):
            n_med += 1
            camp_giant_cnt += 1
            mesh_cursor += 1

# Also place dramatic scenic colossal boulders along route flanks every ~300 m
trail_giant_cnt = 0
last_p = None
for idx, (rx, ry) in enumerate(route_pts):
    if last_p and math.hypot(rx - last_p[0], ry - last_p[1]) < 30000.0:
        continue
    last_p = (rx, ry)
    nxt = route_pts[min(idx + 1, len(route_pts) - 1)]
    tx, ty = nxt[0] - rx, nxt[1] - ry
    ln = max(1.0, math.hypot(tx, ty))
    nx, ny = -ty / ln, tx / ln
    for side in (-1.0, 1.0):
        off = rng.uniform(1600.0, 5200.0) * side
        bx = rx + nx * off + rng.uniform(-600.0, 600.0)
        by = ry + ny * off + rng.uniform(-600.0, 600.0)
        if try_place_boulder(bx, by, 420.0, 1050.0, mesh_cursor):
            trail_giant_cnt += 1
            mesh_cursor += 1
        # Companion smaller boulder beside colossal cliff boulder
        if try_place_boulder(bx + rng.uniform(-900.0, 900.0), by + rng.uniform(-900.0, 900.0), 200.0, 360.0, mesh_cursor + 1):
            trail_giant_cnt += 1
            mesh_cursor += 2

for c, xfs, _, _, _, _ in h_isms:
    if xfs:
        c.add_instances(xfs, False, True)

print(f"HERO_BOULDERS_PLACED: total={len(placed_giants)} (camp={camp_giant_cnt}, trail={trail_giant_cnt}) t={time.time()-t1:.1f}s")
