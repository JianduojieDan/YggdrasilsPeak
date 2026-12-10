# Runs inside the editor. Rebuilds expedition camps around RouteLandmark actors (v2, 2026-12-10):
#  - Ground-traces DetailTile_R_* FIRST (falling back to Landscape), eliminating all buried/half-buried tents (#7).
#  - Uses upright realistic SM_O2_Bottle with brass regulator & pressure gauge (#8), plus expedition camp vignettes:
#    stove + gas canister + thermos + ration pouches, climbing ropes, ice axes, snow pickets, medkits, ladders,
#    bamboo route wands, windbreak stone arcs, puja cairns, and subtle warm non-shadowing interior tent lantern glow (#9).
#  - Leaves Dingboche (idx 0, Chapter 1) untouched per GEMINI.md hard freeze unless ONLY explicitly includes 0.
import json, math, random
import unreal

ROOT = "F:/UE_project/YggdrasilsPeak"
A = {
    "tent_modern": "/Game/Fab/Modern_Camping_Tent/modern_camping_tent__GLTF_/StaticMeshes/modern_camping_tent__GLTF_",
    "tent_green":  "/Game/Fab/Camping_Tent/camping_tent/StaticMeshes/camping_tent",
    "mess":        "/Game/Fab/Camp_Props/Camp_props/StaticMeshes/Camp_props",
    "fire":        "/Game/Fab/Stone_fireplace/stone_fireplace/StaticMeshes/stone_fireplace",
    "o2":          "/Game/Props/Blender/SM_O2_Bottle",
    "o2_mask":     "/Game/Props/Blender/SM_O2_Mask",
    "stove":       "/Game/Props/Blender/SM_Food_Stove",
    "canister":    "/Game/Props/Blender/SM_Food_GasCanister",
    "thermos":     "/Game/Props/Blender/SM_Food_Thermos",
    "ration":      "/Game/Props/Blender/SM_Food_RationPouch",
    "picket":      "/Game/Props/Blender/SM_SnowPicket",
    "ladder":      "/Game/Props/Blender/SM_IcefallLadder_Section",
    "axe":         "/Game/Fab/Climbing_Axe_for_Blender/climbing_axe_422_packed/StaticMeshes/climbing_axe_422_packed",
    "rope":        "/Game/Fab/Free_2026_11_21/rope_coil/Rope_Coil_vcsoddfs_Mid",
    "bamboo":      "/Game/Fab/Free_2026_11_21/bamboo/Bamboo_Stick_ue3oaemga_Mid",
    "ifak":        "/Game/Fab/Free_2026_11_21/ifak/individual_first_aid_kit_ifakblack_color/StaticMeshes/individual_first_aid_kit_ifakblack_color",
    "stone":       "/Game/Fab/Stone_-_photogrammetry/stone_photogrammetry/StaticMeshes/stone_photogrammetry",
}

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

meshes, bounds = {}, {}
for k, path in A.items():
    m = unreal.load_asset(path)
    if m:
        meshes[k] = m
        bounds[k] = m.get_bounding_box()
    else:
        print("  WARN missing mesh:", k, path)

FABRIC = {n: unreal.load_asset(f"/Game/Environment/Camps/MI_Camp{n}") for n in ("Rust", "Ochre", "Slate", "Canvas")}
FIRE_UP = unreal.MathLibrary.make_rot_from_xz(unreal.Vector(0.8212, 0.5537, 0.1379), unreal.Vector(0.5106, -0.6052, -0.6108))
all_level_actors = eas.get_all_level_actors()
landmarks = sorted([a for a in all_level_actors if a.get_class().get_name() == "RouteLandmark"], key=lambda a: a.get_actor_label())
# Trace ONLY terrain surfaces (DetailTile_R_* and Landscape), ignoring all props/landmarks/trees/ropes!
ignore_non_terrain = [a for a in all_level_actors if not (a.get_actor_label().startswith("DetailTile_") or a.get_class().get_name().startswith("Landscape"))]

TENT_SCALE = 2.0
ROW_GAP = 760.0
ROW_DEPTH = 800.0
FIRST_ROW = 920.0

KITS = {
    0: dict(tents=3, layout="rows", row=3, fire=True, o2=0, stones=2, altar=False, lead="Ochre", second="Rust"),
    1: dict(tents=4, layout="rows", row=2, fire=True, o2=3, axe=True, stones=3, altar=True, cook=True, wands=True, glow=2, lead="Rust", second="Slate"),
    2: dict(tents=10, layout="arc", mess=True, stores=True, o2=8, axe=True, stones=4, altar=True, cook=True, ladder=True, wands=True, glow=4, lead="Ochre", second="Rust"),
    3: dict(tents=2, layout="rows", row=2, o2=3, axe=True, stones=0, altar=False, cook=True, ladder=True, wands=True, glow=1, lead="Rust", second="Ochre"),
    4: dict(tents=4, layout="rows", row=2, o2=4, axe=True, stones=0, altar=False, cook=True, ladder=True, wands=True, glow=2, lead="Ochre", second="Slate"),
    5: dict(tents=6, layout="line", mess=True, o2=6, axe=True, stones=3, altar=True, cook=True, wands=True, glow=3, lead="Ochre", second="Rust"),
    6: dict(tents=3, layout="line", o2=5, axe=True, stones=0, altar=False, cook=True, wands=True, glow=2, lead="Rust", second="Ochre"),
    7: dict(tents=6, layout="scatter", o2=8, axe=True, stones=4, altar=True, cook=True, wands=True, glow=3, lead="Ochre", second="Slate"),
    8: None,  # Summit: WorldTree + cairn managed separately
}

ROUTE = [p for leg in json.load(open(f"{ROOT}/Tools/RoutePlanning/route.json")) for p in leg["pts"]]
for rope in [a for a in all_level_actors if a.get_class().get_name() == "FixedRope"]:
    ROUTE += [(p.x, p.y) for p in rope.get_editor_property("rope_points")]

def clear_of_route(x, y, keep=650.0):
    near = min(ROUTE, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)
    d = math.hypot(x - near[0], y - near[1])
    if d >= keep:
        return x, y
    if d < 1.0:
        return near[0] + keep, near[1]
    return near[0] + (x - near[0]) / d * keep, near[1] + (y - near[1]) / d * keep

def RV(rot, v):
    return unreal.MathLibrary.greater_greater_vector_rotator(v, rot)

def ground(x, y, z_ref):
    """Prefer DetailTile_R_* hit (true visible surface) over underground Landscape."""
    hits = unreal.SystemLibrary.line_trace_multi(
        world, unreal.Vector(x, y, z_ref + 40000), unreal.Vector(x, y, z_ref - 40000),
        unreal.TraceTypeQuery.ECC_VISIBILITY, True, ignore_non_terrain, unreal.DrawDebugTrace.NONE, True)
    best_tile, best_land = None, None
    for h in hits or []:
        t = h.to_tuple()
        act = t[9]
        if not act:
            continue
        lab = act.get_actor_label()
        if lab.startswith("DetailTile_"):
            if best_tile is None or t[5].z > best_tile[0].z:
                best_tile = (t[5], t[7])
        elif act.get_class().get_name().startswith("Landscape"):
            if best_land is None or t[5].z > best_land[0].z:
                best_land = (t[5], t[7])
    return best_tile if best_tile is not None else (best_land if best_land is not None else (None, None))

def downhill(base):
    s = {}
    for k, (dx, dy) in {"e": (1500, 0), "w": (-1500, 0), "n": (0, 1500), "s": (0, -1500)}.items():
        p, _ = ground(base.x + dx, base.y + dy, base.z)
        s[k] = p.z if p else base.z
    x, y = s["w"] - s["e"], s["s"] - s["n"]
    n = math.hypot(x, y)
    return (x / n, y / n) if n > 1 else (1.0, 0.0)

def place(camp, key, x, y, yaw, scale=1.0, big=False, align=0.35, sink=8.0, pitch=0.0, roll=0.0, label=None, pre=None, fabric=None):
    if key not in meshes:
        return None
    base = camp.get_actor_location()
    p, n = ground(x, y, base.z)
    if p is None:
        print("  no ground for", key)
        return None
    up = unreal.Vector(n.x * align, n.y * align, 1.0 - align + n.z * align).normal()
    rot = unreal.MathLibrary.make_rot_from_zx(up, unreal.Vector(math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0.0))
    if pitch != 0.0 or roll != 0.0:
        rot = unreal.MathLibrary.compose_rotators(unreal.Rotator(roll=roll, pitch=pitch, yaw=0.0), rot)
    if pre is not None:
        rot = unreal.MathLibrary.compose_rotators(pre, rot)
    b = bounds[key]
    centre = RV(rot, unreal.Vector((b.min.x + b.max.x) * 0.5 * scale, (b.min.y + b.max.y) * 0.5 * scale, (b.min.z + b.max.z) * 0.5 * scale))
    low = min(RV(rot, unreal.Vector(cx * scale, cy * scale, cz * scale)).z
              for cx in (b.min.x, b.max.x) for cy in (b.min.y, b.max.y) for cz in (b.min.z, b.max.z))
    a = eas.spawn_actor_from_object(meshes[key], unreal.Vector(p.x - centre.x, p.y - centre.y, p.z - low - sink), rot)
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    c = a.static_mesh_component
    c.set_collision_profile_name("BlockAll" if big else "NoCollision")
    c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    c.set_editor_property("cast_shadow", big)
    # Small props stay out of Lumen ray tracing to prevent dark halos on bright snow
    c.set_editor_property("visible_in_ray_tracing", big)
    if fabric and fabric in FABRIC and FABRIC[fabric]:
        for slot in range(c.get_num_materials()):
            c.set_material(slot, FABRIC[fabric])
    name = camp.get_editor_property("landmark_name").split(" (")[0]
    a.set_actor_label("%s_%s" % (name.replace(" ", ""), label or key))
    a.set_folder_path("Route/CampProps/" + name)
    a.tags = [unreal.Name("CampProp")]
    ignore_non_terrain.append(a)
    return a

def spawn_tent_glow(camp, x, y, label):
    """Subtle warm amber lantern glow inside hero expedition tents (non-shadowing -> ~0.02 ms GPU)."""
    base = camp.get_actor_location()
    p, _ = ground(x, y, base.z)
    if p is None:
        return None
    lt = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, p.z + 95.0))
    pc = lt.point_light_component
    pc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    pc.set_light_color(unreal.LinearColor(1.0, 0.58, 0.22, 1.0))
    pc.set_intensity(1400.0)
    pc.set_attenuation_radius(520.0)
    pc.set_editor_property("cast_shadows", False)
    pc.set_editor_property("use_inverse_squared_falloff", False)
    pc.set_editor_property("light_falloff_exponent", 3.5)
    name = camp.get_editor_property("landmark_name").split(" (")[0]
    lt.set_actor_label("%s_%s" % (name.replace(" ", ""), label))
    lt.set_folder_path("Route/CampProps/" + name)
    lt.tags = [unreal.Name("CampProp")]
    return lt

STONE_SIZE = (bounds["stone"].max.x - bounds["stone"].min.x) if "stone" in bounds else 100.0

def stone(camp, x, y, rng, size, label, sink=None):
    a = place(camp, "stone", x, y, rng.uniform(0, 360), scale=size / STONE_SIZE, align=0.25, sink=size * 0.32 if sink is None else sink, label=label)
    if a:
        a.static_mesh_component.set_editor_property("cast_shadow", size > 65)

# Default: rebuild all expedition camps 1..7 (skip 0 Dingboche Chapter 1 freeze)
TARGET_INDICES = globals().get("ONLY") or [1, 2, 3, 4, 5, 6, 7]

for idx, camp in enumerate(landmarks):
    if idx not in TARGET_INDICES:
        continue
    name = camp.get_editor_property("landmark_name").split(" (")[0]
    folder = "Route/CampProps/" + name
    # Re-seat the landmark pole itself onto true DetailTile surface first!
    cloc = camp.get_actor_location()
    cp, _ = ground(cloc.x, cloc.y, cloc.z)
    if cp is not None and abs(cp.z - cloc.z) > 3.0:
        camp.set_actor_location(unreal.Vector(cloc.x, cloc.y, cp.z), False, True)
    camp.set_editor_property("num_tents", 0)
    camp.set_editor_property("seed", camp.get_editor_property("seed"))

    old = [a for a in eas.get_all_level_actors() if a.actor_has_tag("CampProp") and str(a.get_folder_path()) == folder]
    for a in old:
        eas.destroy_actor(a)
    kit = KITS.get(idx)
    print(f"Camp {idx} ({name}): cleared {len(old)} old props")
    if not kit:
        continue

    rng = random.Random(2026 + idx * 17)
    base = camp.get_actor_location()
    dx, dy = downhill(base)
    door = math.degrees(math.atan2(dy, dx))
    along = (-dy, dx)
    def at(a_off, u_off):
        return base.x + along[0] * a_off - dx * u_off, base.y + along[1] * a_off - dy * u_off

    lead, second = kit["lead"], kit["second"]
    n = kit["tents"]
    spots = []
    for i in range(n):
        if kit["layout"] == "arc":
            ang = math.radians(-78 + 156.0 * i / max(n - 1, 1))
            rad = 1850.0 + (i % 2) * 320.0
            a_off, u_off = math.sin(ang) * rad, math.cos(ang) * rad
            turn = math.degrees(math.atan2(-a_off * along[1] + u_off * dy, -a_off * along[0] + u_off * dx))
        elif kit["layout"] == "line":
            a_off, u_off = (i - (n - 1) / 2.0) * ROW_GAP, FIRST_ROW + (i % 2) * 180.0
            turn = door + rng.uniform(-12, 12)
        elif kit["layout"] == "scatter":
            a_off, u_off = rng.uniform(-1600, 1600), FIRST_ROW + rng.uniform(-100, 1500)
            for _ in range(24):
                if all(math.hypot(a_off - p, u_off - q) > 740 for p, q, _t in spots):
                    break
                a_off, u_off = rng.uniform(-1600, 1600), FIRST_ROW + rng.uniform(-100, 1500)
            turn = door + rng.uniform(-45, 45)
        else:
            row, col = i // kit["row"], i % kit["row"]
            count = min(kit["row"], n - row * kit["row"])
            a_off = (col - (count - 1) / 2.0) * ROW_GAP + (ROW_GAP * 0.45 if row % 2 else 0.0) + rng.uniform(-50, 50)
            u_off = FIRST_ROW + row * ROW_DEPTH + rng.uniform(-60, 60)
            turn = door + rng.uniform(-10, 10)
        spots.append((a_off, u_off, turn))

    placed_tents = []
    glow_budget = kit.get("glow", 2)
    for i, (a_off, u_off, turn) in enumerate(spots):
        x, y = clear_of_route(*at(a_off, u_off))
        fab = second if i % 3 == 2 else lead
        # Keep tents nearly level (align=0.20) with generous base sink (14 cm) so no edge ever hovers on a slope
        place(camp, "tent_modern", x, y, turn, scale=TENT_SCALE, big=True, align=0.20, sink=14.0, label="Tent%d" % i, fabric=fab)
        placed_tents.append((x, y, turn))
        if i < glow_budget:
            spawn_tent_glow(camp, x, y, "TentGlow%d" % i)
        # Windbreak stone arc behind windward edge of tent
        for k in range(kit["stones"]):
            sa = 115 + (130.0 * k / max(kit["stones"] - 1, 1)) + rng.uniform(-12, 12)
            sx = x + math.cos(math.radians(turn + sa)) * rng.uniform(300.0, 360.0)
            sy = y + math.sin(math.radians(turn + sa)) * rng.uniform(300.0, 360.0)
            stone(camp, sx, sy, rng, rng.uniform(45, 82), "Stone%d_%d" % (i, k))
        # Snow pickets anchoring guy-lines on snow camps
        if kit["stones"] == 0 or i % 2 == 0:
            for side in (-1, 1):
                px = x + math.cos(math.radians(turn + side * 65)) * 280.0
                py = y + math.sin(math.radians(turn + side * 65)) * 280.0
                place(camp, "picket", px, py, turn + side * 90, scale=1.2, align=0.0, pitch=18.0, sink=18.0, label="Picket%d_%d" % (i, 0 if side < 0 else 1))

    if kit.get("altar"):
        # Proper stone puja altar ringing the prayer flag pole
        for k in range(8):
            ang = k * 2 * math.pi / 8
            stone(camp, base.x + math.cos(ang) * 105, base.y + math.sin(ang) * 105, rng, rng.uniform(75, 115), "Altar%d" % k)
        for k in range(4):
            ang = k * 2 * math.pi / 4 + 0.4
            stone(camp, base.x + math.cos(ang) * 42, base.y + math.sin(ang) * 42, rng, rng.uniform(62, 78), "AltarTop%d" % k, sink=-42)

    if kit.get("mess"):
        mx, my = clear_of_route(*at(1550, -850 if kit["layout"] == "arc" else FIRST_ROW + 260), keep=1250.0)
        place(camp, "mess", mx, my, door + 90, scale=0.88, big=True, align=0.20, sink=22.0, label="DiningTent", fabric="Canvas")
        spawn_tent_glow(camp, mx, my, "DiningGlow")

    if kit.get("stores"):
        sx, sy = clear_of_route(*at(-1700, -680), keep=1250.0)
        place(camp, "mess", sx, sy, door + 75, scale=0.65, big=True, align=0.20, sink=22.0, label="Stores", fabric="Canvas")

    if kit.get("fire"):
        fx, fy = at(rng.uniform(-150, 150), -420)
        place(camp, "fire", fx, fy, rng.uniform(0, 360), scale=0.12, align=0.8, sink=8.0, label="FireRing", pre=FIRE_UP)

    # Realistic upright O2 bottle depot right beside lead tent door (5-material SM_O2_Bottle!)
    tx0, ty0, t0_yaw = placed_tents[0]
    fwd0 = (math.cos(math.radians(t0_yaw)), math.sin(math.radians(t0_yaw)))
    rgt0 = (-fwd0[1], fwd0[0])
    ox_base = tx0 + fwd0[0] * 280.0 - rgt0[0] * 170.0
    oy_base = ty0 + fwd0[1] * 280.0 - rgt0[1] * 170.0
    for i in range(kit["o2"]):
        ox = ox_base + rgt0[0] * ((i % 4) * 28.0) + fwd0[0] * ((i // 4) * 28.0) + rng.uniform(-4, 4)
        oy = oy_base + rgt0[1] * ((i % 4) * 28.0) + fwd0[1] * ((i // 4) * 28.0) + rng.uniform(-4, 4)
        # Last bottle resting horizontally on snow for natural lived-in detail
        if i == kit["o2"] - 1 and kit["o2"] >= 4:
            place(camp, "o2", ox + fwd0[0] * 35, oy + fwd0[1] * 35, rng.uniform(0, 360), scale=1.35, align=0.5, pitch=90.0, sink=3.0, label="O2_%d" % i)
        else:
            place(camp, "o2", ox, oy, rng.uniform(0, 360), scale=1.35, align=0.15, pitch=0.0, sink=4.0, label="O2_%d" % i)
    if kit["o2"] > 0:
        place(camp, "o2_mask", ox_base + rgt0[0] * 115, oy_base + rgt0[1] * 115, rng.uniform(0, 360), scale=1.35, align=0.5, sink=2.0, label="O2Mask")

    # Cooking / snow-melting vignette right outside tent 0/1 door
    if kit.get("cook"):
        cx = tx0 + fwd0[0] * 260.0 + rgt0[0] * 140.0
        cy = ty0 + fwd0[1] * 260.0 + rgt0[1] * 140.0
        place(camp, "stove", cx, cy, rng.uniform(0, 360), scale=1.45, align=0.25, sink=2.0, label="Stove")
        place(camp, "canister", cx + rgt0[0] * 36, cy + rgt0[1] * 36, rng.uniform(0, 360), scale=1.45, align=0.25, sink=2.0, label="GasCanister")
        place(camp, "thermos", cx - fwd0[0] * 32 + rgt0[0] * 18, cy - fwd0[1] * 32 + rgt0[1] * 18, rng.uniform(0, 360), scale=1.45, align=0.20, sink=2.0, label="Thermos")
        place(camp, "ration", cx + fwd0[0] * 34 - rgt0[0] * 18, cy + fwd0[1] * 34 - rgt0[1] * 18, rng.uniform(0, 360), scale=1.4, align=0.6, sink=1.5, label="Ration0")
        place(camp, "ifak", cx + fwd0[0] * 55 + rgt0[0] * 48, cy + fwd0[1] * 55 + rgt0[1] * 48, rng.uniform(0, 360), scale=1.2, align=0.5, sink=2.0, label="MedKit")

    # Climbing gear cluster beside last tent
    tx1, ty1, t1_yaw = placed_tents[-1]
    fwd1 = (math.cos(math.radians(t1_yaw)), math.sin(math.radians(t1_yaw)))
    rgt1 = (-fwd1[1], fwd1[0])
    if kit.get("axe"):
        place(camp, "axe", tx1 + fwd1[0] * 250 + rgt1[0] * 130, ty1 + fwd1[1] * 250 + rgt1[1] * 130, t1_yaw, scale=1.5, align=0.0, pitch=-65.0, sink=18.0, label="IceAxe")
    place(camp, "rope", tx1 + fwd1[0] * 240 - rgt1[0] * 130, ty1 + fwd1[1] * 240 - rgt1[1] * 130, rng.uniform(0, 360), scale=1.5, align=0.4, sink=3.0, label="Rope")

    # Spare aluminum icefall ladder stacked near lower expedition camps (EBC, Icefall, Camp 1)
    if kit.get("ladder"):
        lx, ly = clear_of_route(*at(-850, 380), keep=750.0)
        place(camp, "ladder", lx, ly, door + 35, scale=1.0, big=True, align=0.6, sink=4.0, label="SpareLadder")

    # Bamboo route-marker wands flanking camp entrance
    if kit.get("wands"):
        for k, (ao, uo) in enumerate([(-360, -480), (360, -480), (-520, -950), (520, -950)]):
            wx, wy = at(ao, uo)
            place(camp, "bamboo", wx, wy, rng.uniform(0, 360), scale=1.35, align=0.0, pitch=rng.uniform(-6, 6), sink=22.0, label="Wand%d" % k)

# Re-seat ALL OxygenPickup and SupplyPickup actors onto true DetailTile ground!
seated_pickups = 0
for a in eas.get_all_level_actors():
    cn = a.get_class().get_name()
    if cn in ("OxygenPickup", "SupplyPickup"):
        loc = a.get_actor_location()
        # Skip Dingboche (< 500000 X and > 2000000 Y)
        if loc.x < 500000 and loc.y > 2000000:
            continue
        p, _ = ground(loc.x, loc.y, loc.z)
        if p is not None:
            dz = 4.0 if cn == "SupplyPickup" else 2.0
            if abs((p.z + dz) - loc.z) > 3.0:
                a.set_actor_location(unreal.Vector(loc.x, loc.y, p.z + dz), False, True)
                seated_pickups += 1

print(f"CAMP_REDESIGN_DONE: props={len([a for a in eas.get_all_level_actors() if a.actor_has_tag('CampProp')])}, reseated_pickups={seated_pickups}")
