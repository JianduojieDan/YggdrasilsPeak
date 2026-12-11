# Runs INSIDE UE 5.8 Editor via Tools/RoutePlanning/uepy.
# Full Outliner + ISM/HISM per-instance grounding audit and fix strictly against V7 DetailTile_R_* terrain.
import math
import time
import unreal

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "base_map" in w.get_path_name(), f"WRONG WORLD: {w}"
actors = eas.get_all_level_actors()

non_detail = [a for a in actors if not a.get_actor_label().startswith("DetailTile_")]
non_terrain = [a for a in actors if not (a.get_actor_label().startswith("DetailTile_") or a.get_actor_label() in ("FarRing", "FarBackground"))]

def gz_detail(x, y):
    h = unreal.SystemLibrary.line_trace_single(
        w, unreal.Vector(x, y, 600000.0), unreal.Vector(x, y, -300000.0),
        unreal.TraceTypeQuery.ECC_VISIBILITY, True, non_detail, unreal.DrawDebugTrace.NONE, True
    )
    return h.to_tuple()[4].z if h else None

def gz_any_terrain(x, y):
    gz = gz_detail(x, y)
    if gz is not None:
        return gz, "Detail"
    h = unreal.SystemLibrary.line_trace_single(
        w, unreal.Vector(x, y, 600000.0), unreal.Vector(x, y, -300000.0),
        unreal.TraceTypeQuery.ECC_VISIBILITY, True, non_terrain, unreal.DrawDebugTrace.NONE, True
    )
    return (h.to_tuple()[4].z, "Far") if h else (None, None)

def local_z_span(bbox, xf):
    # Compute exact min/max relative Z offset of transformed local AABB corners around xf.translation
    q = xf.rotation
    s = xf.scale3d
    zs = []
    for cx in (bbox.min.x, bbox.max.x):
        for cy in (bbox.min.y, bbox.max.y):
            for cz in (bbox.min.z, bbox.max.z):
                v = q.rotate_vector(unreal.Vector(cx * s.x, cy * s.y, cz * s.z))
                zs.append(v.z)
    return min(zs), max(zs)

# 1. Fix Camp_Rubble (1,675 HISM instances) onto DetailTile_*
t0 = time.time()
rubble = next((a for a in actors if a.get_actor_label() == "Camp_Rubble"), None)
if rubble:
    tot = 0; fixed_r = 0; dropped_r = 0
    for c in rubble.get_components_by_class(unreal.InstancedStaticMeshComponent):
        n = c.get_instance_count()
        if n == 0 or not c.static_mesh:
            continue
        bb = c.static_mesh.get_bounding_box()
        new_xfs = []
        for i in range(n):
            tot += 1
            xf = c.get_instance_transform(i, True)
            p = xf.translation
            gz = gz_detail(p.x, p.y)
            if gz is None:
                dropped_r += 1
                continue
            min_dz, max_dz = local_z_span(bb, xf)
            h = max(0.5, max_dz - min_dz)
            sink = min(3.0, h * 0.25)
            target_z = gz - sink - min_dz
            if abs(p.z - target_z) > 0.5:
                xf.translation = unreal.Vector(p.x, p.y, target_z)
                fixed_r += 1
            new_xfs.append(xf)
        c.clear_instances()
        if new_xfs:
            c.add_instances(new_xfs, False, True)
    print(f"CAMP_RUBBLE: total={tot} fixed={fixed_r} dropped_off_detail={dropped_r} t={time.time()-t0:.1f}s")

# 2. Audit & Fix Icefall_* and Glacier_Pinnacles_* seracs (using actual world AABB bottom/top vs DetailTile)
serac_tot = 0; serac_fixed = 0; serac_float = 0; serac_buried = 0
for a in actors:
    lbl = a.get_actor_label()
    if not (lbl.startswith("Icefall_") or lbl.startswith("Glacier_Pinnacles")):
        continue
    for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        n = c.get_instance_count()
        if n == 0 or not c.static_mesh:
            continue
        bb = c.static_mesh.get_bounding_box()
        new_xfs = []
        changed = False
        for i in range(n):
            serac_tot += 1
            xf = c.get_instance_transform(i, True)
            p = xf.translation
            gz = gz_detail(p.x, p.y)
            if gz is not None:
                min_dz, max_dz = local_z_span(bb, xf)
                bot_z = p.z + min_dz
                top_z = p.z + max_dz
                if bot_z > gz + 25.0:
                    serac_float += 1
                    xf.translation = unreal.Vector(p.x, p.y, gz - 20.0 - min_dz)
                    serac_fixed += 1
                    changed = True
                elif top_z < gz + 20.0:
                    serac_buried += 1
                    xf.translation = unreal.Vector(p.x, p.y, gz - 15.0 - min_dz)
                    serac_fixed += 1
                    changed = True
            new_xfs.append(xf)
        if changed:
            c.clear_instances()
            c.add_instances(new_xfs, False, True)
print(f"ICEFALL_SERACS: total={serac_tot} float_was={serac_float} buried_was={serac_buried} fixed={serac_fixed}")

# 3. Audit Rocks_Baked against Far terrain
rb = next((a for a in actors if a.get_actor_label() == "Rocks_Baked"), None)
if rb:
    tot = 0; fixed_rb = 0; nohit = 0
    for c in rb.get_components_by_class(unreal.InstancedStaticMeshComponent):
        n = c.get_instance_count()
        if n == 0 or not c.static_mesh:
            continue
        bb = c.static_mesh.get_bounding_box()
        new_xfs = []
        changed = False
        for i in range(n):
            tot += 1
            xf = c.get_instance_transform(i, True)
            p = xf.translation
            gz, src = gz_any_terrain(p.x, p.y)
            if gz is None:
                nohit += 1
                new_xfs.append(xf)
                continue
            min_dz, max_dz = local_z_span(bb, xf)
            bot_z = p.z + min_dz
            top_z = p.z + max_dz
            if top_z < gz + 2.0 or bot_z > gz + 20.0:
                xf.translation = unreal.Vector(p.x, p.y, gz - 6.0 - min_dz)
                fixed_rb += 1
                changed = True
            new_xfs.append(xf)
        if changed:
            c.clear_instances()
            c.add_instances(new_xfs, False, True)
    print(f"ROCKS_BAKED: total={tot} fixed={fixed_rb} nohit={nohit}")

# 4. Ground remaining floating/buried individual actors across ALL folders (including PlayerStart, SummitCamp, Crevasses, Route/*)
skip_cls = {
    "DetailTile", "Sky", "Weather", "PostProcess", "Volume", "Camera", "DirectionalLight", "SkyLight",
    "PointLight", "SpotLight", "RectLight", "Niagara", "Sound", "Audio", "SphereReflection",
    "Navigation", "WorldSettings", "Brush", "ExponentialHeightFog", "TextRender",
    "MountainRumble", "SeracCollapseZone"
}
# Actors intentionally positioned relative to sky, smoke plume, or terrain mounds
skip_labels = {
    "FarRing", "FarBackground", "HorizonSkirt", "FarHazeFloor", "WorldTree_Yggdrasil",
    "Plane2", "Realm_AsgardPillar", "Realm_AlfheimBow", "WoodFibre_Fallen"
}

actor_fixed = []
actor_remaining_bad = []
for a in actors:
    lbl = a.get_actor_label()
    cls = a.get_class().get_name()
    fld = str(a.get_folder_path())
    if lbl in skip_labels or lbl.startswith(("DetailTile_", "WorldTree_", "FixedRope_", "Icefall_", "Glacier_Pinnacles", "Rocks_", "Camp_Rubble", "SnowDrifts", "Ch1_Kharka", "Ch1_PrayerFlags")):
        continue
    if any(k in cls for k in skip_cls) or a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        continue
    if "Flame" in lbl or "Smoke" in lbl:
        continue
    if lbl.startswith("Cylinder") and fld == "Story/Ch1/Camp":
        continue  # already handled in clean_dingboche_and_ch1

    # Restore Story/Ch1/Tent interior items relative to tent_dome5 and skip flattening them to exterior snow
    tent5 = next((x for x in actors if str(x.get_folder_path()) == "Story/Ch1/Tent" and x.get_actor_label() == "tent_dome5"), None)
    if fld == "Story/Ch1/Tent" and lbl != "tent_dome5" and tent5:
        rel_offsets = {
            "duffel8": 30.3, "Cube": 3.9, "Cube2": 3.8, "Cube3": 3.8,
            "Plane": 67.3, "climbing_helmet": 83.2, "knit_beanie": 16.3, "glacier_glasses": 65.3,
        }
        if lbl in rel_offsets:
            want_z = tent5.get_actor_location().z + rel_offsets[lbl]
            if abs(loc.z - want_z) > 1.0:
                a.set_actor_location(unreal.Vector(loc.x, loc.y, want_z), False, False)
                actor_fixed.append((lbl, f"restore_tent_interior->z={want_z:.1f}"))
        continue

    loc = a.get_actor_location()
    gz = gz_detail(loc.x, loc.y)
    if gz is None:
        continue

    # Use StaticMeshComponent bounds (avoid giant USphereComponent interaction colliders on pickups/clues/landmarks!)
    if cls in ("OxygenPickup", "SupplyPickup", "StoryClue", "RouteLandmark") or lbl == "IceCave":
        sm = a.get_component_by_class(unreal.StaticMeshComponent)
        if lbl == "Clue_WoodFibre":
            want_z = gz + 2.0
        elif lbl == "IceCave":
            want_z = gz - 5.0
        elif lbl == "Clue_ParentsCamp":
            want_z = gz - 6.0
        elif sm and sm.static_mesh and cls != "RouteLandmark":
            bb = sm.static_mesh.get_bounding_box()
            sc = sm.get_world_scale()
            mn_z = bb.min.z * sc.z
            want_z = gz + (2.0 if cls in ("OxygenPickup", "SupplyPickup") else 0.0) - mn_z
        elif cls == "RouteLandmark":
            want_z = gz - 2.0
        else:
            want_z = gz + 2.0
        if abs(loc.z - want_z) > 3.0:
            a.set_actor_location(unreal.Vector(loc.x, loc.y, want_z), False, False)
            actor_fixed.append((lbl, f"mesh_ground->z={want_z:.1f} (was {loc.z-gz:+.0f})"))
        continue

    o, e = a.get_actor_bounds(False)
    bot_z = o.z - e.z
    top_z = o.z + e.z
    height = top_z - bot_z

    # CrevasseCrossings & their 4 SM_SnowPickets sit on the raised crevasse snow mound (~4m high) -> keep mound intact!
    if cls == "CrevasseCrossing" or (fld == "Route/Crevasses" and lbl.startswith("SM_SnowPicket")):
        continue

    if cls == "PlayerStart":
        if abs(loc.z - (gz + 100.0)) > 15.0:
            a.set_actor_location(unreal.Vector(loc.x, loc.y, gz + 100.0), False, False)
            actor_fixed.append((lbl, "PlayerStart->gz+100"))
        continue

    if cls == "HiddenCrevasse":
        if abs(loc.z - (gz + 2.0)) > 12.0:
            a.set_actor_location(unreal.Vector(loc.x, loc.y, gz + 2.0), False, False)
            actor_fixed.append((lbl, f"gz+2 (was dZ={loc.z-gz:.0f})"))
        continue

    if cls == "DecalActor":
        if abs(loc.z - (gz + 2.0)) > 5.0:
            a.set_actor_location(unreal.Vector(loc.x, loc.y, gz + 2.0), False, False)
            actor_fixed.append((lbl, f"Decal->gz+2"))
        continue

    # Check 5-pt grounding for tents/large meshes, height-aware sink for normal & flat meshes
    is_big = "Tent" in lbl or "tent_" in lbl or "SnowDrift" in lbl
    need_fix = False
    sink = min(2.0, height * 0.25)
    target_bot = gz - sink

    if lbl.endswith("_FireRing") or lbl == "CampFire_Ring":
        # stone_fireplace has a tilted rotated AABB whose corner dips ~70cm below the visible ring; check pivot vs gz
        if loc.z < gz + 2.0 or loc.z > gz + 18.0:
            a.set_actor_location(unreal.Vector(loc.x, loc.y, gz + 9.0), False, False)
            actor_fixed.append((lbl, f"FireRing->gz+9 (was {loc.z-gz:+.0f})"))
        continue
    elif lbl.endswith("_FireFuel") or lbl == "CampFire_Fuel":
        need_fix = top_z < gz + 5.0 or bot_z > gz + 10.0
        target_bot = gz - min(3.0, height * 0.25)
    elif "Stone" in lbl or "Wall" in lbl or "WindWall" in lbl or "SnowDrift" in lbl:
        need_fix = top_z < gz + min(5.0, height * 0.5) or bot_z > gz + 12.0
        target_bot = gz - min(6.0, height * 0.25)
    else:
        min_exp = min(2.0, height * 0.5)
        need_fix = top_z < gz + min_exp or bot_z > gz + 12.0 or (is_big and bot_z < gz - 45.0)
        target_bot = gz - (min(3.0, height * 0.25) if is_big else sink)

    if need_fix:
        if is_big:
            zs = [gz]
            for dx, dy in ((e.x * 0.72, 0), (-e.x * 0.72, 0), (0, e.y * 0.72), (0, -e.y * 0.72)):
                z2 = gz_detail(loc.x + dx, loc.y + dy)
                if z2 is not None:
                    zs.append(z2)
            target_bot = min(zs) - 3.0
        dz = target_bot - bot_z
        a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + dz), False, False)
        actor_fixed.append((lbl, f"dZ={dz:+.0f}cm (old_bot={bot_z-gz:+.0f}, old_top={top_z-gz:+.0f})"))

print(f"ACTOR_FIXED_COUNT: {len(actor_fixed)}")
for x in actor_fixed[:40]:
    print("  FIX:", x[0], x[1])
if len(actor_fixed) > 40:
    print(f"  ... ({len(actor_fixed)-40} more)")

# 5. Final Full Verification Sweep across ALL actors and ALL ISM/HISM instances
rem_actors = []
for a in actors:
    lbl = a.get_actor_label()
    cls = a.get_class().get_name()
    fld = str(a.get_folder_path())
    if lbl in skip_labels or lbl.startswith(("DetailTile_", "WorldTree_", "FixedRope_", "Icefall_", "Glacier_Pinnacles", "Rocks_", "Camp_Rubble", "SnowDrifts", "Ch1_Kharka", "Ch1_PrayerFlags")):
        continue
    if any(k in cls for k in skip_cls) or a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        continue
    if "Flame" in lbl or "Smoke" in lbl or (lbl.startswith("Cylinder") and fld == "Story/Ch1/Camp"):
        continue
    if cls == "CrevasseCrossing" or (fld == "Route/Crevasses" and lbl.startswith("SM_SnowPicket")):
        continue
    loc = a.get_actor_location()
    gz = gz_detail(loc.x, loc.y)
    if gz is None:
        continue
    if fld == "Story/Ch1/Tent" and lbl != "tent_dome5":
        continue
    if cls in ("OxygenPickup", "SupplyPickup", "StoryClue", "RouteLandmark") or lbl == "IceCave":
        sm = a.get_component_by_class(unreal.StaticMeshComponent)
        if sm and sm.static_mesh and cls != "RouteLandmark" and lbl not in ("Clue_WoodFibre", "IceCave"):
            bb = sm.static_mesh.get_bounding_box(); sc = sm.get_world_scale()
            b_z = loc.z + bb.min.z * sc.z; t_z = loc.z + bb.max.z * sc.z
            if t_z < gz + 2.0 or b_z > gz + 15.0:
                rem_actors.append((lbl, fld, round(b_z - gz, 1), round(t_z - gz, 1)))
        continue
    o, e = a.get_actor_bounds(False)
    bot_z = o.z - e.z
    top_z = o.z + e.z
    h = top_z - bot_z
    if cls in ("DecalActor", "HiddenCrevasse"):
        if abs(loc.z - (gz + 2.0)) > 15.0:
            rem_actors.append((lbl, fld, round(loc.z - gz, 1)))
    elif top_z < gz + min(2.0, h * 0.4) or bot_z > gz + 15.0:
        rem_actors.append((lbl, fld, round(bot_z - gz, 1), round(top_z - gz, 1)))

print(f"FINAL_AUDIT_REMAINING_BAD_ACTORS: {len(rem_actors)} {rem_actors[:20]}")

# Verify ISM/HISM after fix
for target in ("Camp_Rubble", "WorldTree_Flags", "Ch1_PrayerFlags"):
    a = next((x for x in actors if x.get_actor_label() == target), None)
    if not a:
        continue
    tot = 0; bad_low = 0
    for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        for i in range(c.get_instance_count()):
            p = c.get_instance_transform(i, True).translation
            gz = gz_detail(p.x, p.y)
            if gz is None:
                continue
            tot += 1
            if target == "Camp_Rubble":
                bb = c.static_mesh.get_bounding_box()
                mn, mx = local_z_span(bb, c.get_instance_transform(i, True))
                if (p.z + mx) < gz + min(2.0, (mx - mn) * 0.4) or (p.z + mn) > gz + 15.0:
                    bad_low += 1
            else:
                if p.z < gz + 15.0:
                    bad_low += 1
    print(f"FINAL_ISM_VERIFY {target}: checked={tot} bad={bad_low}")
