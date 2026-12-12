# Runs inside the editor. Rebuilds realistic Everest expedition camps around RouteLandmark actors (v4, 2026-12-11):
#  - ZERO cartoon low-poly tents: uses ALL 6 realistic downloaded/AI tents (tent_dome orange/red/yellow,
#    35.8k-tri modern_camping_tent, 6k-tri camping_tent upright, tent_mess, tent_kitchen, tent_toilet).
#  - Includes lit stone campfires (stone_fireplace + dung_heap + SM_FireCard flames/smoke + flicker PointLight),
#    Tibetan Puja hubs (lhapso_altar + sang_burner + chorten + tarchen), snow-dusted photogrammetry stone
#    windbreak walls (MI_wall_*_Snow), Megascans Snow_Embankment / Snow_Pile / Rocky_Snow_Pile drifts,
#    and realistic expedition props (barrel_blue, duffel, porter_load, load_pack, stove_set, cook_set, gamow_bag).
#  - True 5-point perimeter slope alignment + 4-corner minimum-ground seating (zero floating corners on slopes).
#  - Leaves Dingboche (idx 0, Chapter 1) untouched per GEMINI.md hard freeze unless ONLY explicitly includes 0.
import json, math, random
import unreal

ROOT = "F:/UE_project/YggdrasilsPeak"
A = {
    "tent_dome":    "/Game/Story/AI/tent_dome/tent_dome/StaticMeshes/tent_dome",
    "tent_mess":    "/Game/Story/AI/tent_mess/tent_mess/StaticMeshes/tent_mess",
    "tent_kitchen": "/Game/Story/AI/tent_kitchen/tent_kitchen/StaticMeshes/tent_kitchen",
    "tent_toilet":  "/Game/Story/AI/tent_toilet/tent_toilet/StaticMeshes/tent_toilet",
    "tent_modern":  "/Game/Fab/Modern_Camping_Tent/modern_camping_tent__GLTF_/StaticMeshes/modern_camping_tent__GLTF_",
    "tent_green":   "/Game/Fab/Camping_Tent/camping_tent/StaticMeshes/camping_tent",
    "fire_ring":    "/Game/Fab/Stone_fireplace/stone_fireplace/StaticMeshes/stone_fireplace",
    "dung":         "/Game/Story/AI/dung_heap/dung_heap/StaticMeshes/dung_heap",
    "fire_card":    "/Game/Environment/Fire/SM_FireCard",
    "barrel":       "/Game/Story/AI/barrel_blue/barrel_blue/StaticMeshes/barrel_blue",
    "duffel":       "/Game/Story/AI/duffel/duffel/StaticMeshes/duffel",
    "porter_load":  "/Game/Story/AI/porter_load/porter_load/StaticMeshes/porter_load",
    "load_pack":    "/Game/Story/AI/load_pack/load_pack/StaticMeshes/load_pack",
    "stove_set":    "/Game/Story/AI/stove_set/stove_set/StaticMeshes/stove_set",
    "cook_set":     "/Game/Story/AI/cook_set/cook_set/StaticMeshes/cook_set",
    "gamow_bag":    "/Game/Story/AI/gamow_bag/gamow_bag/StaticMeshes/gamow_bag",
    "lhapso":       "/Game/Story/AI/lhapso_altar/lhapso_altar/StaticMeshes/lhapso_altar",
    "sang_burner":  "/Game/Story/AI/sang_burner/sang_burner/StaticMeshes/sang_burner",
    "chorten_a":    "/Game/Story/AI/chorten_a/chorten_a/StaticMeshes/chorten_a",
    "chorten_b":    "/Game/Story/AI/chorten_b/chorten_b/StaticMeshes/chorten_b",
    "chorten_c":    "/Game/Story/AI/chorten_c/chorten_c/StaticMeshes/chorten_c",
    "tarchen":      "/Game/Story/AI/tarchen/tarchen/StaticMeshes/tarchen",
    "wall_jp1":     "/Game/Fab/Free_2026_11_21/wall_jp1/Japanese_Stone_Wall_vfvndg3cb_High",
    "wall_jp2":     "/Game/Fab/Free_2026_11_21/wall_jp2/Japanese_Stone_Wall_ud0sdajfa_High",
    "wall_mossy1":  "/Game/Fab/Free_2026_11_21/wall_mossy1/Mossy_Stone_Wall_ukhgdfyga_High",
    "wall_mossy2":  "/Game/Fab/Free_2026_11_21/wall_mossy2/Mossy_Stone_Wall_uh1rbecfa_High",
    "snow_embank":  "/Game/Fab/Megascans/3D/Snow_Embankment_uhvjae0fa/Raw/uhvjae0fa_tier_0/StaticMeshes/uhvjae0fa_tier_0",
    "snow_pile":    "/Game/Fab/Megascans/3D/Snow_Pile_xgxhcjxqx/Raw/xgxhcjxqx_tier_0/StaticMeshes/xgxhcjxqx_tier_0",
    "rocky_snow":   "/Game/Fab/Megascans/3D/Rocky_Snow_Pile_vcytca0fa/Raw/vcytca0fa_tier_0/StaticMeshes/vcytca0fa_tier_0",
    "o2":           "/Game/Props/Blender/SM_O2_Bottle",
    "o2_mask":      "/Game/Props/Blender/SM_O2_Mask",
    "stove":        "/Game/Props/Blender/SM_Food_Stove",
    "canister":     "/Game/Props/Blender/SM_Food_GasCanister",
    "thermos":      "/Game/Props/Blender/SM_Food_Thermos",
    "ration":       "/Game/Props/Blender/SM_Food_RationPouch",
    "picket":       "/Game/Props/Blender/SM_SnowPicket",
    "ladder":       "/Game/Props/Blender/SM_IcefallLadder_Section",
    "axe":          "/Game/Fab/Climbing_Axe_for_Blender/climbing_axe_422_packed/StaticMeshes/climbing_axe_422_packed",
    "rope":         "/Game/Fab/Free_2026_11_21/rope_coil/Rope_Coil_vcsoddfs_Mid",
    "bamboo":       "/Game/Fab/Free_2026_11_21/bamboo/Bamboo_Stick_ue3oaemga_Mid",
    "ifak":         "/Game/Fab/Free_2026_11_21/ifak/individual_first_aid_kit_ifakblack_color/StaticMeshes/individual_first_aid_kit_ifakblack_color",
    "stone":        "/Game/Fab/Stone_-_photogrammetry/stone_photogrammetry/StaticMeshes/stone_photogrammetry",
}

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert world and "base_map" in world.get_path_name(), f"WRONG WORLD: {world}"

meshes, bounds = {}, {}
for k, path in A.items():
    m = unreal.load_asset(path)
    if m:
        meshes[k] = m
        bounds[k] = m.get_bounding_box()
    else:
        print("  WARN missing mesh:", k, path)

FABRIC = {n: unreal.load_asset(f"/Game/Environment/Camps/MI_Camp{n}") for n in ("Rust", "Ochre", "Slate", "Canvas")}
DOME_MATS = [None] + [unreal.load_asset(f"/Game/Story/AI/tent_dome/tent_dome/MI_tent_dome_{c}") for c in ("orange", "red", "yellow")]
MESS_WARM = unreal.load_asset("/Game/Story/AI/tent_mess/tent_mess/MI_tent_mess_warm")
FLAME_MAT = unreal.load_asset("/Game/Environment/Fire/M_CampFireFlame2")
SMOKE_MAT = unreal.load_asset("/Game/Environment/Fire/M_CampFireSmoke2")
FLICKER_MAT = unreal.load_asset("/Game/Environment/Fire/M_CampFireFlicker")

FIRE_UP = unreal.MathLibrary.make_rot_from_xz(unreal.Vector(0.8212, 0.5537, 0.1379), unreal.Vector(0.5106, -0.6052, -0.6108))
UPRIGHT_FLIP = unreal.Rotator(roll=180.0, pitch=0.0, yaw=0.0)  # camping_tent asset has Tent_Bottom at Z=0 and roof at Z=-104

all_level_actors = eas.get_all_level_actors()
landmarks = sorted([a for a in all_level_actors if a.get_class().get_name() == "RouteLandmark"], key=lambda a: a.get_actor_label())
ignore_non_terrain = [a for a in all_level_actors if not (a.get_actor_label().startswith("DetailTile_") or a.get_class().get_name().startswith("Landscape"))]

# Remove old non-Dingboche CampFire actors (e.g., Gorak Shep) so our placed campfires are clean & unique
for a in list(all_level_actors):
    if "CampFire" in str(a.get_folder_path()) and a.get_actor_location().y < 2000000.0:
        eas.destroy_actor(a)

ROW_GAP = 1080.0
ROW_DEPTH = 1080.0
FIRST_ROW = 1040.0

KITS = {
    0: dict(tents=3, layout="rows", row=3, fire=True, o2=0, stones=2, altar=False, lead="Ochre", second="Rust"),
    1: dict(tents=4, layout="arc", mess=True, kitchen=True, fire=True, walls=4, snow=5, o2=4, axe=True, stones=3, altar=True, tarchen=True, cook=True, barrels=4, duffel=3, porter=2, sign=True, wands=True, glow=2, lead="Ochre", second="Rust"),
    2: dict(tents=9, layout="arc", mess=True, kitchen=True, toilet=True, gamow=True, fire=True, walls=6, snow=8, barrels=7, duffel=5, porter=3, sign=True, o2=8, axe=True, stones=4, altar=True, tarchen=True, cook=True, ladder=True, wands=True, glow=4, lead="Ochre", second="Rust"),
    3: dict(tents=2, layout="rows", row=2, snow=2, o2=3, axe=True, stones=0, altar=False, cook=True, barrels=2, duffel=1, ladder=True, wands=True, glow=1, lead="Rust", second="Ochre"),
    4: dict(tents=4, layout="rows", row=2, walls=2, snow=3, o2=4, axe=True, stones=0, altar=False, cook=True, barrels=3, duffel=2, porter=1, ladder=True, wands=True, glow=2, lead="Ochre", second="Slate"),
    5: dict(tents=6, layout="line", mess=True, kitchen=True, toilet=True, gamow=True, fire=True, walls=5, snow=6, barrels=6, duffel=4, porter=2, sign=True, o2=6, axe=True, stones=3, altar=True, cook=True, wands=True, glow=3, lead="Ochre", second="Rust"),
    6: dict(tents=3, layout="line", walls=2, snow=2, o2=5, axe=True, stones=0, altar=False, cook=True, barrels=2, duffel=2, wands=True, glow=2, lead="Rust", second="Ochre"),
    7: dict(tents=6, layout="tight_arc", walls=4, snow=5, o2=8, axe=True, stones=4, altar=True, cook=True, barrels=3, duffel=3, porter=2, sign=True, wands=True, glow=3, lead="Ochre", second="Slate"),
    8: None,
}

ROUTE = [p for leg in json.load(open(f"{ROOT}/Tools/RoutePlanning/route.json")) for p in leg["pts"]]
for rope in [a for a in all_level_actors if a.get_class().get_name() == "FixedRope"]:
    ROUTE += [(p.x, p.y) for p in rope.get_editor_property("rope_points")]

def clear_of_route(x, y, keep=720.0):
    near = min(ROUTE, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)
    d = math.hypot(x - near[0], y - near[1])
    if d >= keep:
        return x, y
    if d < 1.0:
        return near[0] + keep, near[1]
    return near[0] + (x - near[0]) / d * keep, near[1] + (y - near[1]) / d * keep

def mesh_radius_xy(key, scale=1.0):
    if key not in bounds:
        return 100.0 * scale
    b = bounds[key]
    return 0.5 * math.hypot(b.max.x - b.min.x, b.max.y - b.min.y) * scale

def find_non_overlapping_spot(x, y, radius, footprints, route_keep=720.0, pad=180.0):
    cx, cy = clear_of_route(x, y, keep=route_keep)
    def ok(px, py):
        return all(math.hypot(px - fx, py - fy) >= (radius + fr + pad) for fx, fy, fr in footprints)
    if ok(cx, cy):
        return cx, cy
    for ring in (300, 580, 900, 1280, 1700, 2150):
        for k in range(14):
            ang = k * (2.0 * math.pi / 14.0)
            tx, ty = clear_of_route(x + math.cos(ang) * ring, y + math.sin(ang) * ring, keep=route_keep)
            if ok(tx, ty):
                return tx, ty
    return cx, cy

def RV(rot, v):
    return unreal.MathLibrary.greater_greater_vector_rotator(v, rot)

def ground(x, y, z_ref):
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

def place(camp, key, x, y, yaw, scale=1.0, big=False, align=0.30, sink=8.0, pitch=0.0, roll=0.0,
          label=None, pre=None, fabric=None, fabric_slot=None, mat_override=None, scale_vec=None, multi_point=False):
    if key not in meshes:
        return None
    base = camp.get_actor_location()
    p, n = ground(x, y, base.z)
    if p is None:
        print("  no ground for", key)
        return None

    b = bounds[key]
    sx, sy, sz = (scale_vec if scale_vec is not None else (scale, scale, scale))
    fwd_2d = unreal.Vector(math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0.0)
    rgt_2d = unreal.Vector(-fwd_2d.y, fwd_2d.x, 0.0)

    # Multi-point perimeter slope fitting for large structures so tents/walls follow slopes tightly
    if big or multi_point:
        rx = max(70.0, min(260.0, 0.42 * (b.max.x - b.min.x) * sx))
        ry = max(70.0, min(260.0, 0.42 * (b.max.y - b.min.y) * sy))
        ppx, _ = ground(x + fwd_2d.x * rx, y + fwd_2d.y * rx, p.z)
        pnx, _ = ground(x - fwd_2d.x * rx, y - fwd_2d.y * rx, p.z)
        ppy, _ = ground(x + rgt_2d.x * ry, y + rgt_2d.y * ry, p.z)
        pny, _ = ground(x - rgt_2d.x * ry, y - rgt_2d.y * ry, p.z)
        if ppx and pnx and ppy and pny:
            df = (ppx.z - pnx.z) / (2.0 * rx)
            dr = (ppy.z - pny.z) / (2.0 * ry)
            fitted = unreal.Vector(-df * fwd_2d.x - dr * rgt_2d.x, -df * fwd_2d.y - dr * rgt_2d.y, 1.0).normal()
            n = fitted

    up = unreal.Vector(n.x * align, n.y * align, 1.0 - align + n.z * align).normal()
    rot = unreal.MathLibrary.make_rot_from_zx(up, fwd_2d)
    if pitch != 0.0 or roll != 0.0:
        rot = unreal.MathLibrary.compose_rotators(unreal.Rotator(roll=roll, pitch=pitch, yaw=0.0), rot)
    if pre is not None:
        rot = unreal.MathLibrary.compose_rotators(pre, rot)

    cx_m = (b.min.x + b.max.x) * 0.5 * sx
    cy_m = (b.min.y + b.max.y) * 0.5 * sy
    cz_m = (b.min.z + b.max.z) * 0.5 * sz
    centre = RV(rot, unreal.Vector(cx_m, cy_m, cz_m))
    corners = [RV(rot, unreal.Vector(cx * sx, cy * sy, cz * sz))
               for cx in (b.min.x, b.max.x) for cy in (b.min.y, b.max.y) for cz in (b.min.z, b.max.z)]
    low = min(c.z for c in corners)

    z_actor = p.z - low - sink
    if big or multi_point:
        # Check rotated bottom corners against real ground Z, capped to keep sleeping tents from sinking deep
        low_corners = sorted(corners, key=lambda c: c.z)[:4]
        ax, ay = p.x - centre.x, p.y - centre.y
        max_z_drop = 18.0 if "Tent" in (label or "") else 36.0
        for c in low_corners:
            gc, _ = ground(ax + c.x, ay + c.y, p.z)
            if gc is not None:
                req_z = gc.z - c.z - sink
                if req_z < z_actor:
                    z_actor = max(req_z, (p.z - low - sink) - max_z_drop)

    a = eas.spawn_actor_from_object(meshes[key], unreal.Vector(p.x - centre.x, p.y - centre.y, z_actor), rot)
    a.set_actor_scale3d(unreal.Vector(sx, sy, sz))
    c = a.static_mesh_component
    c.set_collision_profile_name("BlockAll" if big else "NoCollision")
    c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    c.set_editor_property("cast_shadow", big)
    c.set_editor_property("visible_in_ray_tracing", big)
    if mat_override is not None:
        c.set_material(0, mat_override)
    elif fabric and fabric in FABRIC and FABRIC[fabric]:
        if fabric_slot is not None and fabric_slot < c.get_num_materials():
            c.set_material(fabric_slot, FABRIC[fabric])
        else:
            for slot in range(c.get_num_materials()):
                c.set_material(slot, FABRIC[fabric])
    name = camp.get_editor_property("landmark_name").split(" (")[0]
    a.set_actor_label("%s_%s" % (name.replace(" ", ""), label or key))
    a.set_folder_path("Route/CampProps/" + name)
    a.tags = [unreal.Name("CampProp")]
    ignore_non_terrain.append(a)
    return a

def spawn_tent_glow(camp, x, y, label, z_off=85.0):
    base = camp.get_actor_location()
    p, _ = ground(x, y, base.z)
    if p is None:
        return None
    lt = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, p.z + z_off))
    pc = lt.point_light_component
    pc.set_editor_property("mobility", unreal.ComponentMobility.STATIONARY)
    pc.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    pc.set_editor_property("light_color", unreal.Color(r=255, g=138, b=48, a=255))
    pc.set_editor_property("intensity", 1.8)
    pc.set_editor_property("attenuation_radius", 240.0)
    pc.set_editor_property("source_radius", 16.0)
    pc.set_editor_property("cast_shadows", False)
    pc.set_editor_property("use_inverse_squared_falloff", True)
    name = camp.get_editor_property("landmark_name").split(" (")[0]
    lt.set_actor_label("%s_%s" % (name.replace(" ", ""), label))
    lt.set_folder_path("Route/CampProps/" + name)
    lt.tags = [unreal.Name("CampProp")]
    return lt

def spawn_campfire(camp, x, y, rng):
    """Spawn a realistic grounded stone fire ring + dung fuel + animated flame/smoke cards + warm flicker light."""
    name = camp.get_editor_property("landmark_name").split(" (")[0]
    folder = "Route/CampProps/" + name
    base = camp.get_actor_location()
    p, _ = ground(x, y, base.z)
    if p is None:
        return
    if "fire_ring" in meshes:
        ring = eas.spawn_actor_from_object(meshes["fire_ring"], unreal.Vector(p.x, p.y, p.z),
                                           unreal.MathLibrary.compose_rotators(FIRE_UP, unreal.Rotator(0, 0, rng.uniform(0, 360))))
        ring.set_actor_scale3d(unreal.Vector(0.10, 0.10, 0.10))
        o, e = ring.get_actor_bounds(False)
        k = 128.0 / max(2.0 * e.x, 2.0 * e.y, 1.0)
        ring.set_actor_scale3d(unreal.Vector(0.10 * k, 0.10 * k, 0.10 * k))
        # Seat actual stone ring geometry (5th-percentile lowest vertex Z, NOT tilted AABB corner!) 6 cm into snow
        tr_r = ring.get_actor_transform()
        zs = []
        sm_r = meshes["fire_ring"]
        for s_i in range(sm_r.get_num_sections(0)):
            sec = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(sm_r, 0, s_i)
            for v in list(sec[0])[::4]:
                zs.append(unreal.MathLibrary.transform_location(tr_r, v).z)
        zs.sort()
        bot_real = zs[max(0, int(len(zs) * 0.05))] if zs else (ring.get_actor_bounds(False)[0].z - ring.get_actor_bounds(False)[1].z)
        o, _ = ring.get_actor_bounds(False)
        cur = ring.get_actor_location()
        ring.set_actor_location(unreal.Vector(p.x + (cur.x - o.x), p.y + (cur.y - o.y), cur.z + (p.z - 6.0) - bot_real), False, False)
        rc = ring.static_mesh_component
        rc.set_collision_profile_name("BlockAll")
        rc.set_editor_property("cast_shadow", True)
        ring.set_actor_label(f"{name.replace(' ', '')}_FireRing")
        ring.set_folder_path(folder)
        ring.tags = [unreal.Name("CampProp")]
        ignore_non_terrain.append(ring)
        rloc = ring.get_actor_location()
        print(f"  FireRing_{idx} ({name}) at ({rloc.x:.0f}, {rloc.y:.0f}, {p.z:.0f})")

    if "dung" in meshes:
        db = bounds["dung"]
        ds = 54.0 / max(db.max.x - db.min.x, db.max.y - db.min.y, 1.0)
        place(camp, "dung", x, y, rng.uniform(0, 360), big=False, align=0.4, sink=0.5,
              scale_vec=(ds, ds, ds * 0.55), label="FireFuel")

    if "fire_card" in meshes:
        card = meshes["fire_card"]
        for i in range(3):
            fa = eas.spawn_actor_from_object(
                card,
                unreal.Vector(p.x + rng.uniform(-5, 5), p.y + rng.uniform(-5, 5), p.z + 2.0),
                unreal.Rotator(0.0, 0.0, i * 60.0 + rng.uniform(-10, 10)))
            fa.set_actor_scale3d(unreal.Vector(0.42 + rng.uniform(-0.04, 0.04), 1.0, 0.58 + rng.uniform(-0.05, 0.05)))
            fc = fa.static_mesh_component
            if FLAME_MAT:
                fc.set_material(0, FLAME_MAT)
            fc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            fc.set_editor_property("cast_shadow", False)
            fc.set_editor_property("affect_distance_field_lighting", False)
            fc.set_editor_property("cast_distance_field_indirect_shadow", False)
            fa.set_actor_label(f"{name.replace(' ', '')}_FireFlame{i}")
            fa.set_folder_path(folder)
            fa.tags = [unreal.Name("CampProp")]
        for i in range(2):
            sa = eas.spawn_actor_from_object(
                card,
                unreal.Vector(p.x, p.y, p.z + 36.0),
                unreal.Rotator(0.0, 0.0, 45.0 + i * 90.0))
            sa.set_actor_scale3d(unreal.Vector(0.85, 1.0, 2.3))
            sc_c = sa.static_mesh_component
            if SMOKE_MAT:
                sc_c.set_material(0, SMOKE_MAT)
            sc_c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            sc_c.set_editor_property("cast_shadow", False)
            sc_c.set_editor_property("affect_distance_field_lighting", False)
            sc_c.set_editor_property("cast_distance_field_indirect_shadow", False)
            sa.set_actor_label(f"{name.replace(' ', '')}_FireSmoke{i}")
            sa.set_folder_path(folder)
            sa.tags = [unreal.Name("CampProp")]

    lt = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(p.x, p.y, p.z + 42.0))
    pc = lt.point_light_component
    pc.set_editor_property("mobility", unreal.ComponentMobility.STATIONARY)
    pc.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    pc.set_editor_property("intensity", 3.2)
    pc.set_editor_property("light_color", unreal.Color(r=255, g=110, b=32, a=255))
    pc.set_editor_property("attenuation_radius", 380.0)
    pc.set_editor_property("source_radius", 18.0)
    pc.set_editor_property("cast_shadows", False)
    if FLICKER_MAT:
        pc.set_editor_property("light_function_material", FLICKER_MAT)
    pc.set_editor_property("max_draw_distance", 7000.0)
    lt.set_actor_label(f"{name.replace(' ', '')}_FireLight")
    lt.set_folder_path(folder)
    lt.tags = [unreal.Name("CampProp")]

STONE_SIZE = (bounds["stone"].max.x - bounds["stone"].min.x) if "stone" in bounds else 100.0

def stone(camp, x, y, rng, size, label, sink=None):
    a = place(camp, "stone", x, y, rng.uniform(0, 360), scale=size / STONE_SIZE, align=0.25,
              sink=size * 0.34 if sink is None else sink, label=label)
    if a:
        a.static_mesh_component.set_editor_property("cast_shadow", size > 65)

TARGET_INDICES = globals().get("ONLY") or [1, 2, 3, 4, 5, 6, 7]

for idx, camp in enumerate(landmarks):
    if idx not in TARGET_INDICES:
        continue
    name = camp.get_editor_property("landmark_name").split(" (")[0]
    folder = "Route/CampProps/" + name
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

    rng = random.Random(2027 + idx * 31)
    base = camp.get_actor_location()
    dx, dy = downhill(base)
    door = math.degrees(math.atan2(dy, dx))
    along = (-dy, dx)
    def at(a_off, u_off):
        return base.x + along[0] * a_off - dx * u_off, base.y + along[1] * a_off - dy * u_off

    # Reserve central Puja pole footprint
    footprints = [(base.x, base.y, 260.0)]

    # 1. Central Tibetan Puja Shrine Hub (lhapso_altar + sang_burner + incense smoke + chortens + tarchen)
    if kit.get("altar"):
        if "lhapso" in meshes:
            lx, ly = find_non_overlapping_spot(*at(210, 80), 95.0, footprints, route_keep=520.0, pad=100.0)
            place(camp, "lhapso", lx, ly, door, scale=1.0, big=True, align=0.25, sink=10.0, label="LhapsoAltar")
            footprints.append((lx, ly, 105.0))
        if "sang_burner" in meshes:
            sx, sy = find_non_overlapping_spot(*at(-210, 70), 70.0, footprints, route_keep=520.0, pad=100.0)
            sb = place(camp, "sang_burner", sx, sy, door + 15, scale=0.95, big=True, align=0.15, sink=10.0, label="SangBurner")
            footprints.append((sx, sy, 85.0))
            if sb and "fire_card" in meshes and SMOKE_MAT:
                sp, _ = ground(sx, sy, base.z)
                if sp:
                    wisp = eas.spawn_actor_from_object(meshes["fire_card"], unreal.Vector(sp.x, sp.y, sp.z + 108.0), unreal.Rotator(0, 0, rng.uniform(0, 180)))
                    wisp.set_actor_scale3d(unreal.Vector(0.45, 1.0, 1.3))
                    wc = wisp.static_mesh_component
                    wc.set_material(0, SMOKE_MAT)
                    wc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
                    wc.set_editor_property("cast_shadow", False)
                    wc.set_editor_property("affect_distance_field_lighting", False)
                    wc.set_editor_property("cast_distance_field_indirect_shadow", False)
                    wisp.set_actor_label(f"{name.replace(' ', '')}_IncenseSmoke")
                    wisp.set_folder_path(folder)
                    wisp.tags = [unreal.Name("CampProp")]
        if "chorten_a" in meshes and idx in (1, 2, 5):
            cx, cy = find_non_overlapping_spot(*at(340, -140), 95.0, footprints, route_keep=550.0, pad=110.0)
            place(camp, "chorten_a" if idx != 2 else "chorten_c", cx, cy, door - 20, scale=0.9, big=True, align=0.2, sink=12.0, label="Chorten")
            footprints.append((cx, cy, 105.0))
        if kit.get("tarchen") and "tarchen" in meshes:
            tx, ty = find_non_overlapping_spot(*at(-340, -160), 90.0, footprints, route_keep=550.0, pad=110.0)
            place(camp, "tarchen", tx, ty, door + 10, scale=1.0, big=True, align=0.05, sink=18.0, label="Tarchen")
            footprints.append((tx, ty, 100.0))

    # 2. Central Lit Campfire Ring (Gorak Shep, Base Camp, Camp 2)
    if kit.get("fire"):
        fx, fy = find_non_overlapping_spot(*at(0, -480), 150.0, footprints, route_keep=560.0, pad=140.0)
        spawn_campfire(camp, fx, fy, rng)
        footprints.append((fx, fy, 175.0))

    # 3. Large Expedition Mess & Kitchen & Toilet Tents (scaled for 172cm FP standing eye height)
    if kit.get("mess") and "tent_mess" in meshes:
        sc_m = 1.25 if idx == 2 else (1.15 if idx == 5 else 1.05)
        r_mess = mesh_radius_xy("tent_mess", sc_m)
        mx, my = find_non_overlapping_spot(*at(1420, -680 if kit["layout"] == "arc" else FIRST_ROW + 280), r_mess, footprints, route_keep=1000.0, pad=240.0)
        place(camp, "tent_mess", mx, my, door + 95, scale=sc_m, big=True, align=0.50, sink=14.0, label="MessTent",
              mat_override=MESS_WARM if (idx == 2 and MESS_WARM) else None)
        spawn_tent_glow(camp, mx, my, "MessGlow", z_off=115.0)
        footprints.append((mx, my, r_mess))

    if kit.get("kitchen") and "tent_kitchen" in meshes:
        sc_k = 1.22 if idx in (2, 5) else 1.15
        r_kit = mesh_radius_xy("tent_kitchen", sc_k)
        kx, ky = find_non_overlapping_spot(*at(-1480, -640 if kit["layout"] == "arc" else FIRST_ROW + 220), r_kit, footprints, route_keep=950.0, pad=220.0)
        place(camp, "tent_kitchen", kx, ky, door - 75, scale=sc_k, big=True, align=0.50, sink=16.0, label="KitchenTent")
        footprints.append((kx, ky, r_kit))

    if kit.get("toilet") and "tent_toilet" in meshes:
        sc_tl = 1.15
        r_tl = mesh_radius_xy("tent_toilet", sc_tl)
        tlx, tly = find_non_overlapping_spot(*at(-1850, 950), r_tl, footprints, route_keep=900.0, pad=200.0)
        place(camp, "tent_toilet", tlx, tly, door + 30, scale=sc_tl, big=True, align=0.45, sink=12.0, label="ToiletTent")
        footprints.append((tlx, tly, r_tl))

    # 4. Realistic Expedition Sleeping Tents (rotating all 3 sleeping families: tent_dome, modern_camping_tent, camping_tent)
    lead, second = kit["lead"], kit["second"]
    n = kit["tents"]
    placed_tents = []
    glow_budget = kit.get("glow", 2)
    WALL_ANCHORS = []
    for i in range(n):
        if kit["layout"] == "arc":
            ang = math.radians(-76 + 152.0 * i / max(n - 1, 1))
            rad = 1780.0 + (i % 2) * 340.0
            a_off, u_off = math.sin(ang) * rad, math.cos(ang) * rad
            turn = math.degrees(math.atan2(-a_off * along[1] + u_off * dy, -a_off * along[0] + u_off * dx))
        elif kit["layout"] == "tight_arc":
            ang = math.radians(-82 + 164.0 * i / max(n - 1, 1))
            rad = 1120.0 + (i % 2) * 280.0
            a_off, u_off = math.sin(ang) * rad, math.cos(ang) * rad
            turn = math.degrees(math.atan2(-a_off * along[1] + u_off * dy, -a_off * along[0] + u_off * dx))
        elif kit["layout"] == "line":
            a_off, u_off = (i - (n - 1) / 2.0) * ROW_GAP, FIRST_ROW + (i % 2) * 220.0
            turn = door + rng.uniform(-12, 12)
        else:
            row, col = i // kit["row"], i % kit["row"]
            count = min(kit["row"], n - row * kit["row"])
            a_off = (col - (count - 1) / 2.0) * ROW_GAP + (ROW_GAP * 0.45 if row % 2 else 0.0) + rng.uniform(-40, 40)
            u_off = FIRST_ROW + row * ROW_DEPTH + rng.uniform(-50, 50)
            turn = door + rng.uniform(-10, 10)

        fam = i % 3
        big_variant = (i // 3) % 2 == 1
        if fam == 0 and "tent_dome" in meshes:
            # Native dz=93.7cm -> 2.05/2.25 gives 192-211cm tall (above 172cm FP eye height!)
            key = "tent_dome"; sc = 2.25 if big_variant else 2.05; pre = None
            dm = DOME_MATS[(i // 3 + idx) % len(DOME_MATS)]
            fab = None
        elif fam == 1 and "tent_modern" in meshes:
            # Native dz=118.9cm -> 1.65/1.82 gives 196-216cm tall
            key = "tent_modern"; sc = 1.82 if big_variant else 1.65; pre = None; dm = None
            fab = None if (i % 2 == 0) else (second if i % 4 == 3 else lead)
        elif "tent_green" in meshes:
            # Native dz=107.5cm -> 2.05/2.22 gives 220-239cm tall A-frame ridge tent
            key = "tent_green"; sc = 2.22 if big_variant else 2.05; pre = UPRIGHT_FLIP; dm = None; fab = None
        else:
            key = "tent_dome"; sc = 2.10; pre = None; dm = DOME_MATS[1]; fab = None

        r_t = mesh_radius_xy(key, sc)
        x, y = find_non_overlapping_spot(*at(a_off, u_off), r_t, footprints, route_keep=720.0, pad=190.0)
        footprints.append((x, y, r_t))
        place(camp, key, x, y, turn, scale=sc, big=True, align=0.55, sink=6.0, label="Tent%d" % i,
              pre=pre, fabric=fab, mat_override=dm)
        placed_tents.append((x, y, turn, r_t))
        if i % 2 == 0:
            WALL_ANCHORS.append((x, y, turn, r_t))
        if i < glow_budget:
            spawn_tent_glow(camp, x, y, "TentGlow%d" % i, z_off=72.0)

        # Wind-anchoring perimeter boulders + snow pickets
        for k in range(kit["stones"]):
            sa = 115 + (130.0 * k / max(kit["stones"] - 1, 1)) + rng.uniform(-12, 12)
            dist = r_t + rng.uniform(50.0, 95.0)
            stone(camp, x + math.cos(math.radians(turn + sa)) * dist, y + math.sin(math.radians(turn + sa)) * dist, rng, rng.uniform(45, 78), "Stone%d_%d" % (i, k))
        if kit["stones"] == 0 or i % 2 == 0:
            for side in (-1, 1):
                px = x + math.cos(math.radians(turn + side * 62)) * (r_t + 40.0)
                py = y + math.sin(math.radians(turn + side * 62)) * (r_t + 40.0)
                place(camp, "picket", px, py, turn + side * 90, scale=0.85, align=0.0, pitch=18.0, sink=22.0, label="Picket%d_%d" % (i, 0 if side < 0 else 1))

    # 5. Solid 360-deg Snow-Dusted Photogrammetry Stone Windbreak Walls (wall_jp1/2 excluded: 1-sided hollow facades)
    WALL_KEYS = [k for k in ("wall_mossy1", "wall_mossy2") if k in meshes]
    SNOW_KEYS = [k for k in ("snow_embank", "rocky_snow") if k in meshes]
    nw = kit.get("walls", 0)
    wall_spots = []
    if WALL_KEYS and nw > 0:
        outer_rad = 2220.0 if idx in (2, 5) else (1550.0 if idx == 7 else 1950.0)
        for wi in range(nw):
            wkey = WALL_KEYS[wi % len(WALL_KEYS)]
            wsc = 0.90 if wkey == "wall_jp2" else 1.00
            ang = math.radians(-78 + 156.0 * wi / max(nw - 1, 1))
            bx, by = at(math.sin(ang) * outer_rad, math.cos(ang) * outer_rad)
            # Tangent perpendicular to radial outward vector (facing into the camp center)
            rad_vx = bx - base.x; rad_vy = by - base.y
            wyaw = math.degrees(math.atan2(-rad_vx, rad_vy)) + rng.uniform(-8, 8)
            r_w = mesh_radius_xy(wkey, wsc) * 0.65
            wx, wy = find_non_overlapping_spot(bx, by, r_w, footprints, route_keep=760.0, pad=110.0)
            place(camp, wkey, wx, wy, wyaw, scale=wsc, big=True, align=0.65, sink=18.0, label="WindWall%d" % wi)
            footprints.append((wx, wy, r_w))
            wall_spots.append((wx, wy, wyaw))

    ns = kit.get("snow", 0)
    if SNOW_KEYS and ns > 0:
        for si in range(ns):
            skey = SNOW_KEYS[si % len(SNOW_KEYS)]
            ssc = 0.68 if skey == "snow_embank" else 0.56
            if wall_spots:
                wx, wy, wyaw = wall_spots[si % len(wall_spots)]
                out_ang = math.atan2(wy - base.y, wx - base.x)
                sx = wx + math.cos(out_ang) * 95.0
                sy = wy + math.sin(out_ang) * 95.0
                syaw = wyaw + rng.uniform(-15, 15)
            elif placed_tents:
                tx, ty, tyaw, rt = placed_tents[si % len(placed_tents)]
                sx = tx + math.cos(math.radians(tyaw + 135.0)) * (rt + 120.0)
                sy = ty + math.sin(math.radians(tyaw + 135.0)) * (rt + 120.0)
                syaw = rng.uniform(0, 360)
            else:
                continue
            sx, sy = clear_of_route(sx, sy, keep=700.0)
            place(camp, skey, sx, sy, syaw, scale=ssc, big=False, multi_point=True, align=0.65, sink=18.0, label="SnowDrift%d" % si)

    # 6. Realistic Everest Cargo, Barrels, Duffels, Porter Loads & Gamow Bag
    nb = kit.get("barrels", 0)
    if nb > 0 and "barrel" in meshes:
        bx0, by0 = find_non_overlapping_spot(*at(-540, 260), 150.0, footprints, route_keep=650.0, pad=130.0)
        footprints.append((bx0, by0, 150.0))
        for bi in range(nb):
            ox = bx0 + (bi % 4) * 58.0 + rng.uniform(-6, 6)
            oy = by0 + (bi // 4) * 58.0 + rng.uniform(-6, 6)
            place(camp, "barrel", ox, oy, rng.uniform(0, 360), scale=1.25, big=True, align=0.25, sink=5.0, label="BlueBarrel%d" % bi)

    nd = kit.get("duffel", 0)
    for di in range(nd):
        if "duffel" in meshes:
            dx_p, dy_p = find_non_overlapping_spot(*at(-640 + di * 130, -340 - (di % 2) * 90), 55.0, footprints, route_keep=620.0, pad=60.0)
            place(camp, "duffel", dx_p, dy_p, door + rng.uniform(-45, 45), scale=1.05, big=True, align=0.35, sink=4.0, label="Duffel%d" % di)
            footprints.append((dx_p, dy_p, 55.0))

    np_ = kit.get("porter", 0)
    for pi in range(np_):
        pk = "porter_load" if (pi % 2 == 0 and "porter_load" in meshes) else "load_pack"
        if pk in meshes:
            px_p, py_p = find_non_overlapping_spot(*at(520 + pi * 120, -360), 50.0, footprints, route_keep=620.0, pad=60.0)
            place(camp, pk, px_p, py_p, door + rng.uniform(-30, 30), scale=1.0, big=True, align=0.25, sink=4.0, label="PackLoad%d" % pi)
            footprints.append((px_p, py_p, 50.0))

    if kit.get("gamow") and "gamow_bag" in meshes:
        gx, gy = find_non_overlapping_spot(*at(820, -140), 125.0, footprints, route_keep=650.0, pad=120.0)
        place(camp, "gamow_bag", gx, gy, door + 40, scale=1.0, big=True, align=0.45, sink=5.0, label="GamowBag")
        footprints.append((gx, gy, 125.0))

    # 7. Camp Trail Signpost
    if kit.get("sign") and "lhapso" not in meshes:
        pass
    sign_p = "/Game/Environment/Camps/Custom/SM_Camp_Signpost"
    sign_m = unreal.load_asset(sign_p)
    if kit.get("sign") and sign_m:
        meshes["signpost"] = sign_m; bounds["signpost"] = sign_m.get_bounding_box()
        sgx, sgy = find_non_overlapping_spot(*at(-380, -440), 85.0, footprints, route_keep=520.0, pad=110.0)
        place(camp, "signpost", sgx, sgy, door + 25, scale=1.05, big=True, align=0.0, sink=18.0, label="Signpost")

    # 8. O2 Bottle Depot + O2 Mask beside lead tent (real Poisk 4L O2 bottle = ~55cm tall)
    tx0, ty0, t0_yaw, r0 = placed_tents[0]
    fwd0 = (math.cos(math.radians(t0_yaw)), math.sin(math.radians(t0_yaw)))
    rgt0 = (-fwd0[1], fwd0[0])
    ox_base = tx0 + fwd0[0] * (r0 + 85.0) - rgt0[0] * 140.0
    oy_base = ty0 + fwd0[1] * (r0 + 85.0) - rgt0[1] * 140.0
    for i in range(kit["o2"]):
        ox = ox_base + rgt0[0] * ((i % 4) * 26.0) + fwd0[0] * ((i // 4) * 26.0) + rng.uniform(-3, 3)
        oy = oy_base + rgt0[1] * ((i % 4) * 26.0) + fwd0[1] * ((i // 4) * 26.0) + rng.uniform(-3, 3)
        if i == kit["o2"] - 1 and kit["o2"] >= 4:
            place(camp, "o2", ox + fwd0[0] * 48 + rgt0[0] * 18, oy + fwd0[1] * 48 + rgt0[1] * 18, rng.uniform(0, 360), scale=0.92, align=0.5, pitch=90.0, sink=2.0, label="O2_%d" % i)
        else:
            place(camp, "o2", ox, oy, rng.uniform(0, 360), scale=0.92, align=0.15, pitch=0.0, sink=3.0, label="O2_%d" % i)
    if kit["o2"] > 0:
        place(camp, "o2_mask", ox_base + rgt0[0] * 115, oy_base + rgt0[1] * 115, rng.uniform(0, 360), scale=0.55, align=0.5, sink=1.5, label="O2Mask")

    # 9. Cooking / Snow-Melting Vignette (real human-scale props relative to 180cm climber)
    if kit.get("cook"):
        cx = tx0 + fwd0[0] * (r0 + 80.0) + rgt0[0] * 130.0
        cy = ty0 + fwd0[1] * (r0 + 80.0) + rgt0[1] * 130.0
        place(camp, "stove_set" if "stove_set" in meshes else "stove", cx, cy, rng.uniform(0, 360), scale=0.72, align=0.35, sink=2.5, label="StoveSet")
        if "cook_set" in meshes:
            place(camp, "cook_set", cx + rgt0[0] * 60, cy + rgt0[1] * 60, rng.uniform(0, 360), scale=0.55, align=0.35, sink=2.5, label="CookSet")
        place(camp, "thermos", cx - fwd0[0] * 36 + rgt0[0] * 18, cy - fwd0[1] * 36 + rgt0[1] * 18, rng.uniform(0, 360), scale=0.95, align=0.25, sink=1.5, label="Thermos")
        place(camp, "ration", cx + fwd0[0] * 36 - rgt0[0] * 22, cy + fwd0[1] * 36 - rgt0[1] * 22, rng.uniform(0, 360), scale=1.00, align=0.6, sink=1.0, label="Ration0")
        place(camp, "ifak", cx + fwd0[0] * 55 + rgt0[0] * 48, cy + fwd0[1] * 55 + rgt0[1] * 48, rng.uniform(0, 360), scale=0.42, align=0.5, sink=1.5, label="MedKit")

    tx1, ty1, t1_yaw, r1 = placed_tents[-1]
    fwd1 = (math.cos(math.radians(t1_yaw)), math.sin(math.radians(t1_yaw)))
    rgt1 = (-fwd1[1], fwd1[0])
    if kit.get("axe"):
        place(camp, "axe", tx1 + fwd1[0] * (r1 + 60.0) + rgt1[0] * 105, ty1 + fwd1[1] * (r1 + 60.0) + rgt1[1] * 105, t1_yaw, scale=1.5, align=0.0, pitch=-65.0, sink=18.0, label="IceAxe")
    place(camp, "rope", tx1 + fwd1[0] * (r1 + 58.0) - rgt1[0] * 105, ty1 + fwd1[1] * (r1 + 58.0) - rgt1[1] * 105, rng.uniform(0, 360), scale=1.5, align=0.4, sink=3.0, label="Rope")

    if kit.get("ladder"):
        lx, ly = find_non_overlapping_spot(*at(-920, 420), 220.0, footprints, route_keep=750.0, pad=180.0)
        place(camp, "ladder", lx, ly, door + 35, scale=0.95, big=True, align=0.65, sink=8.0, label="SpareLadder")

    if kit.get("wands") and "bamboo" in meshes:
        bb_b = bounds["bamboo"]
        bx_s = bb_b.max.x - bb_b.min.x; by_s = bb_b.max.y - bb_b.min.y; bz_s = bb_b.max.z - bb_b.min.z
        b_pre = unreal.Rotator(0.0, 90.0, 0.0) if bx_s > bz_s else (unreal.Rotator(90.0, 0.0, 0.0) if by_s > bz_s else None)
        for k, (ao, uo) in enumerate([(-360, -520), (360, -520), (-540, -1020), (540, -1020)]):
            wx, wy = at(ao, uo)
            place(camp, "bamboo", wx, wy, rng.uniform(0, 360), scale=1.35, align=0.0, pitch=rng.uniform(-6, 6), sink=22.0, pre=b_pre, label="Wand%d" % k)

    c_final = camp.get_actor_location()
    print(f"  Landmark_{idx} ({name}) at ({c_final.x:.0f}, {c_final.y:.0f}, {c_final.z:.0f}), door_yaw={door:.1f}")

# Re-seat ALL OxygenPickup and SupplyPickup actors onto true DetailTile ground
seated_pickups = 0
for a in eas.get_all_level_actors():
    cn = a.get_class().get_name()
    if cn in ("OxygenPickup", "SupplyPickup"):
        loc = a.get_actor_location()
        if loc.x < 500000 and loc.y > 2000000:
            continue
        p, _ = ground(loc.x, loc.y, loc.z)
        if p is not None:
            dz = 4.0 if cn == "SupplyPickup" else 2.0
            if abs((p.z + dz) - loc.z) > 3.0:
                a.set_actor_location(unreal.Vector(loc.x, loc.y, p.z + dz), False, True)
                seated_pickups += 1

print(f"CAMP_V4_DONE: props={len([a for a in eas.get_all_level_actors() if a.actor_has_tag('CampProp')])}, reseated_pickups={seated_pickups}")
