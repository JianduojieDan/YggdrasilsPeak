# Runs INSIDE the editor (Tools/RoutePlanning/uepy). 2026-11-11 user: the summit camp is swallowed by the World Tree -> a new summit camp
# next to the tree, the end point of the climb (Landmark_8, Kind Summit, ends the expedition: end screen), and the tree
# decorated: long lines of prayer flags strung from the trunk down to the snow all round it, golden motes drifting in
# the crown, warm light at the roots.
import unreal, math, random, json
rng = random.Random(8849)
ROOT = "F:/UE_project/YggdrasilsPeak"
ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
PEAK = (1239630.0, 1413610.0, 381988.0)
for a in ea.get_all_level_actors():
    if a.get_actor_label().startswith(("SummitCamp_", "WorldTree_Flags", "WorldTree_Motes", "WorldTree_RootLight")):
        ea.destroy_actor(a)
acts = ea.get_all_level_actors()
tree = [a for a in acts if a.get_actor_label() == "WorldTree_Yggdrasil"][0]
non_detail = [a for a in acts if not a.get_actor_label().startswith("DetailTile_")]
def hit(x, y, with_tree):
    ig = [a for a in non_detail if not (with_tree and a == tree)]
    h = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 900000), unreal.Vector(x, y, -300000),
        unreal.TraceTypeQuery.ECC_VISIBILITY, True, ig, unreal.DrawDebugTrace.NONE, True)
    if not h: return None
    t = h.to_tuple()
    return t[4].z, t[7].z, (t[9].get_actor_label() if t[9] else "")

# ---- the camp: the flattest open ground 35-130 m from the trunk, preferring the side the route arrives from
route = [p for l in json.load(open(f"{ROOT}/Tools/RoutePlanning/route.json")) for p in l["pts"]]
ax, ay = route[-12][0] - PEAK[0], route[-12][1] - PEAK[1]
arrive = math.atan2(ay, ax)
best = None
for r in range(3500, 13001, 700):
    for k in range(48):
        a = k / 48 * 2 * math.pi
        x, y = PEAK[0] + math.cos(a) * r, PEAK[1] + math.sin(a) * r
        g = hit(x, y, True)
        if not g or g[2].startswith("WorldTree"): continue            # roots or trunk there
        z, nz, _ = g
        hs = [hit(x + dx, y + dy, False) for dx, dy in ((600, 0), (-600, 0), (0, 600), (0, -600))]
        if any(h is None for h in hs): continue
        rough = max(abs(h[0] - z) for h in hs)
        score = rough / 100.0 + (1.0 - nz) * 40.0 + abs(math.atan2(math.sin(a - arrive), math.cos(a - arrive))) * 1.5 + r / 10000.0
        if best is None or score < best[0]: best = (score, x, y, z, nz, rough, a)
print("camp spot", [round(v, 2) for v in best])
_, cx, cy, cz, _, _, ca = best
face = math.degrees(ca) + 180.0     # tents face the tree
def seat(x, y):
    g = hit(x, y, False)
    return g[0] if g else cz

def ground_actor_bbox(a, x, y, sink=2.0):
    gz = seat(x, y)
    o, e = a.get_actor_bounds(False)
    cur_bot = o.z - e.z
    p = a.get_actor_location()
    a.set_actor_location(unreal.Vector(x, y, p.z + (gz - sink - cur_bot)), False, False)

# the summit landmark (prayer-flag cairn; reaching it ends the climb) and the two oxygen bottles move here
for a in acts:
    lab = a.get_actor_label()
    if lab == "Landmark_8":
        ground_actor_bbox(a, cx, cy, sink=2.0)
    elif lab.startswith("Summit_O2Pickup_"):
        i = int(lab[-1]); x, y = cx + 350 + i * 120, cy - 250
        ground_actor_bbox(a, x, y, sink=1.0)

TENT = unreal.load_asset("/Game/Fab/Modern_Camping_Tent/modern_camping_tent__GLTF_/StaticMeshes/modern_camping_tent__GLTF_")
O2 = unreal.load_asset("/Game/Fab/Oxygen_Tank/oxygen_tank/StaticMeshes/oxygen_tank")
STONE = unreal.load_asset("/Game/Fab/Stone_-_photogrammetry/stone_photogrammetry/StaticMeshes/stone_photogrammetry")
AXE = unreal.load_asset("/Game/Fab/Climbing_Axe_for_Blender/climbing_axe_422_packed/StaticMeshes/climbing_axe_422_packed")
ROPE = unreal.load_asset("/Game/Fab/Megascans/3D/Bundled_Rope_Coil_vhnmbdcs/Raw/vhnmbdcs_tier_0/StaticMeshes/vhnmbdcs_tier_0")
def prop(label, mesh, x, y, yaw, s, dz=0.0, pitch=0.0, five_pt=False):
    a = ea.spawn_actor_from_object(mesh, unreal.Vector(x, y, seat(x, y)), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
    a.set_actor_label("SummitCamp_" + label); a.set_folder_path("Camps/SummitCamp"); a.tags = ["CampProp"]
    a.set_actor_scale3d(unreal.Vector(s, s, s))
    o, e = a.get_actor_bounds(False)
    if five_pt:
        zs = [seat(x + ddx, y + ddy) for ddx, ddy in ((0, 0), (e.x * 0.72, 0), (-e.x * 0.72, 0), (0, e.y * 0.72), (0, -e.y * 0.72))]
        tg = min(zs)
    else:
        tg = seat(x, y)
    p = a.get_actor_location()
    a.set_actor_location(unreal.Vector(x, y, p.z + (tg + dz - (o.z - e.z))), False, False)
    return a
for i, (dx, dy) in enumerate(((-900, 600), (-500, -900), (700, 900))):
    rx = cx + dx * math.cos(ca) - dy * math.sin(ca); ry = cy + dx * math.sin(ca) + dy * math.cos(ca)
    t = prop(f"Tent{i}", TENT, rx, ry, face + rng.uniform(-25, 25), 2.0, dz=-3.0, five_pt=True)
    # the camps' muted fabric (Tools/Materials/make_camp_canvas.py), as place_camps.py does: the Fab tent's own
    # material is a bright green ripstop that read as a checkerboard at the summit (2026-11-20)
    fab = unreal.load_asset("/Game/Environment/Camps/MI_Camp" + ("Rust" if i == 1 else "Ochre"))
    for slot in range(t.static_mesh_component.get_num_materials()):
        t.static_mesh_component.set_material(slot, fab)
for i in range(4):
    prop(f"O2_{i}", O2, cx + 200 + i * 45, cy + 120 + rng.uniform(-30, 30), rng.uniform(0, 360), 1.3, dz=-2.0, pitch=rng.choice((0, 80)), five_pt=True)
prop("IceAxe", AXE, cx - 150, cy + 220, rng.uniform(0, 360), 1.5, dz=-2.0, pitch=70, five_pt=True)
prop("Rope", ROPE, cx + 80, cy - 200, rng.uniform(0, 360), 1.8, dz=-3.0, five_pt=True)
STONES = [
    unreal.load_asset(p) for p in (
        "/Game/Fab/Stone_-_photogrammetry/stone_photogrammetry/StaticMeshes/stone_photogrammetry",
        "/Game/Fab/Alaskan_Cliff_Rock_18_Free/alaskan_cliff_rock_18_free/StaticMeshes/alaskan_cliff_rock_18_free",
        "/Game/Fab/Megascans/3D/Rocky_Snow_Pile_vcytca0fa/Raw/vcytca0fa_tier_0/StaticMeshes/vcytca0fa_tier_0",
        "/Game/Fab/Megascans/3D/Huge_Nordic_Coastal_Cliff_venrdcgga/Medium/venrdcgga_tier_2/StaticMeshes/venrdcgga_tier_2",
    )
]
for i in range(14):   # varied low windbreak stones seated cleanly via 5-pt minimum ground
    a = i / 14 * 2 * math.pi
    smesh = STONES[(i * 3 + 1) % len(STONES)] or STONE
    bb_s = smesh.get_bounding_box()
    tw = rng.uniform(48.0, 75.0) if i % 3 == 0 else rng.uniform(85.0, 138.0)
    sc = tw / max(bb_s.max.x - bb_s.min.x, bb_s.max.y - bb_s.min.y, 1.0)
    prop(f"Stone{i}", smesh, cx + math.cos(a) * 420, cy + math.sin(a) * 420, rng.uniform(0, 360), sc, dz=-12.0, five_pt=True)

# ---- prayer flags strung from the trunk down to the snow all round the tree
FLAG = unreal.load_asset("/Game/Environment/Landmarks/SM_PrayerFlag")
CORD = unreal.load_asset("/Engine/BasicShapes/Cylinder")
cols = [unreal.load_asset(f"/Game/Environment/Landmarks/MI_PrayerFlag_{c}") for c in ("Blue", "White", "Red", "Green", "Yellow")]
white = unreal.load_asset("/Game/Environment/Landmarks/MI_Landmark_White")
flags_actor = ea.spawn_actor_from_class(unreal.Actor, unreal.Vector(*PEAK))
flags_actor.set_actor_label("WorldTree_Flags"); flags_actor.set_folder_path("Environment/WorldTree")
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); root = sub.k2_gather_subobject_data_for_instance(flags_actor)[0]
def ism(mesh, mat):
    h, _ = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.InstancedStaticMeshComponent))
    c = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h))
    c.set_static_mesh(mesh); c.set_material(0, mat); c.set_cast_shadow(True)
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); c.set_editor_property("visible_in_ray_tracing", False)
    return c
flag_x = [[] for _ in cols]; cord_x = []
# Natural Himalayan prayer-flag lines tied low to the tree roots down to the summit snow (clear of snow surface)
STRINGS = 12
for s in range(STRINGS):
    a = s / STRINGS * 2 * math.pi + rng.uniform(-0.14, 0.14)
    r0, r1 = rng.uniform(2200, 3100), rng.uniform(4400, 6600)
    x0, y0 = PEAK[0] + math.cos(a) * r0, PEAK[1] + math.sin(a) * r0
    g0 = hit(x0, y0, False)
    if not g0: continue
    z0 = g0[0] + rng.uniform(380, 620)
    x1, y1 = PEAK[0] + math.cos(a) * r1, PEAK[1] + math.sin(a) * r1
    g1 = hit(x1, y1, False)
    if not g1: continue
    z1 = g1[0] + 105
    length = math.dist((x0, y0, z0), (x1, y1, z1))
    n = max(4, int(length / 95))
    pts = []
    for i in range(n + 1):
        t = i / n
        # sag gracefully toward the snow so cords hug the mountain without burying hanging flags
        gx = x0 + (x1 - x0) * t; gy = y0 + (y1 - y0) * t
        gz = z0 + (z1 - z0) * t - math.sin(t * math.pi) * length * 0.10
        g_mid = hit(gx, gy, False)
        if g_mid:
            gz = max(gz, g_mid[0] + 105)
        pts.append(unreal.Vector(gx, gy, gz))
    yaw = math.degrees(a) + 90.0
    for i in range(n):
        p0, p1 = pts[i], pts[i + 1]
        d = p1 - p0
        cord_x.append(unreal.Transform((p0 + p1) * 0.5, unreal.MathLibrary.make_rot_from_z(d), unreal.Vector(0.014, 0.014, d.length() / 100.0)))
        if i > 0:
            flag_x[i % len(cols)].append(unreal.Transform(p0 - unreal.Vector(0, 0, 32), unreal.Rotator(roll=90, pitch=0, yaw=yaw), unreal.Vector(0.42, 0.55, 1.0)))
for c, xs in zip(cols, flag_x):
    ism(FLAG, c).add_instances(xs, False, True)
ism(CORD, white).add_instances(cord_x, False, True)
print("flags", sum(len(x) for x in flag_x), "cord segments", len(cord_x))

# ---- golden motes drifting in the crown and round the trunk, warm light at the roots
ns = unreal.load_asset("/Game/Environment/Realms/NS_RealmGold")
for i, (dz, s) in enumerate(((20000, 30.0), (45000, 40.0), (8000, 15.0))):
    m = ea.spawn_actor_from_class(unreal.NiagaraActor, unreal.Vector(PEAK[0], PEAK[1], PEAK[2] + dz))
    m.set_actor_label(f"WorldTree_Motes{i}"); m.set_folder_path("Environment/WorldTree")
    m.niagara_component.set_asset(ns); m.set_actor_scale3d(unreal.Vector(s, s, s))
for i in range(4):
    a = i / 4 * 2 * math.pi + 0.4
    x, y = PEAK[0] + math.cos(a) * 2500, PEAK[1] + math.sin(a) * 2500
    l = ea.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, seat(x, y) + 600))
    l.set_actor_label(f"WorldTree_RootLight{i}"); l.set_folder_path("Environment/WorldTree")
    pl = l.point_light_component
    pl.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    pl.set_intensity(60.0); pl.set_light_color(unreal.LinearColor(1.0, 0.72, 0.4, 1.0)); pl.set_attenuation_radius(6000.0); pl.set_cast_shadows(False)
print("saved", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
