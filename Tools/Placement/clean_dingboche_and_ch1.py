# Runs INSIDE UE 5.8 Editor via Tools/RoutePlanning/uepy.
# Cleans conflicting Dingboche legacy camps & ugly grid walls, and re-grounds ALL Story/Ch1 actors & Ch1_PrayerFlags
# strictly onto V7 DetailTile_R_* collision terrain.
import unreal

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "base_map" in w.get_path_name(), f"WRONG WORLD: {w}"
actors = eas.get_all_level_actors()
non_detail = [a for a in actors if not a.get_actor_label().startswith("DetailTile_")]

def gz_at(x, y):
    h = unreal.SystemLibrary.line_trace_single(
        w, unreal.Vector(x, y, 600000.0), unreal.Vector(x, y, -300000.0),
        unreal.TraceTypeQuery.ECC_VISIBILITY, True, non_detail, unreal.DrawDebugTrace.NONE, True
    )
    return h.to_tuple()[4].z if h else None

def ground_5pt_min(x, y, rx, ry):
    zs = [gz_at(x, y)]
    for dx, dy in ((rx, 0), (-rx, 0), (0, ry), (0, -ry)):
        zs.append(gz_at(x + dx, y + dy))
    zs = [z for z in zs if z is not None]
    return min(zs) if zs else None

removed = {"DingbocheProps": 0, "KharkaWalls": 0, "DupFireRing": 0}
for a in list(actors):
    lbl = a.get_actor_label()
    fld = str(a.get_folder_path())
    if fld == "Route/CampProps/Dingboche":
        eas.destroy_actor(a)
        removed["DingbocheProps"] += 1
    elif lbl in ("Ch1_KharkaWalls", "Ch1_KharkaWallScans"):
        eas.destroy_actor(a)
        removed["KharkaWalls"] += 1
    elif lbl == "stone_fireplace" and fld == "None":
        # Check if GorakShep_FireRing already covers this spot
        loc = a.get_actor_location()
        has_ring = any(
            x.get_actor_label() == "GorakShep_FireRing" and (x.get_actor_location() - loc).length() < 300.0
            for x in actors if x != a
        )
        if has_ring:
            eas.destroy_actor(a)
            removed["DupFireRing"] += 1

print("REMOVED:", removed)

# Re-fetch remaining actors
actors = eas.get_all_level_actors()
fixed = {"Camp": 0, "TentGroup": 0, "Night": 0, "Memorial": 0, "Trail": 0, "Prints": 0, "Flags": 0, "CampFire": 0}

# Shift Story/Ch1/Tent together based on tent_dome5 5-pt grounding
tent5 = next((a for a in actors if str(a.get_folder_path()) == "Story/Ch1/Tent" and a.get_actor_label() == "tent_dome5"), None)
if tent5:
    o, e = tent5.get_actor_bounds(False)
    loc = tent5.get_actor_location()
    tg = ground_5pt_min(loc.x, loc.y, max(60.0, e.x * 0.7), max(60.0, e.y * 0.7))
    if tg is not None:
        dz_tent = (tg - 3.0) - (o.z - e.z)
        if abs(dz_tent) > 2.0:
            for a in actors:
                if str(a.get_folder_path()) == "Story/Ch1/Tent":
                    p = a.get_actor_location()
                    a.set_actor_location(unreal.Vector(p.x, p.y, p.z + dz_tent), False, False)
                    fixed["TentGroup"] += 1
            print("CH1_TENT_GROUP_DZ:", round(dz_tent, 1), "count=", fixed["TentGroup"])

# Ground Story/Ch1/Camp, Story/Ch1/Night, Story/Ch1/Memorial, Story/Ch1/Trail
for a in actors:
    fld = str(a.get_folder_path())
    lbl = a.get_actor_label()
    loc = a.get_actor_location()

    if fld in ("Story/Ch1/Camp", "Story/Ch1/Night"):
        sm = a.get_component_by_class(unreal.StaticMeshComponent)
        if not sm:
            continue
        # Leave overhead cord segments attached to prayer flags slightly lifted to terrain delta if needed, or ground poles
        if lbl.startswith("Cylinder"):
            # Poles (MI_Story_WoodDark) have ground contact; cords stay near poles
            mat = sm.get_material(0)
            if mat and "Wood" in mat.get_name():
                gz = gz_at(loc.x, loc.y)
                if gz is not None:
                    o, e = a.get_actor_bounds(False)
                    dz = (gz - 15.0) - (o.z - e.z)
                    if abs(dz) > 3.0:
                        a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + dz), False, False)
                        fixed["Camp"] += 1
            else:
                gz = gz_at(loc.x, loc.y)
                if gz is not None and loc.z < gz + 120.0:
                    a.set_actor_location(unreal.Vector(loc.x, loc.y, gz + 180.0), False, False)
                    fixed["Camp"] += 1
            continue

        o, e = a.get_actor_bounds(False)
        is_tent = any(k in lbl for k in ("tent_", "dome"))
        if is_tent:
            tg = ground_5pt_min(loc.x, loc.y, max(60.0, e.x * 0.72), max(60.0, e.y * 0.72))
            sink = 4.0
        else:
            tg = gz_at(loc.x, loc.y)
            sink = 3.0
        if tg is None:
            continue
        dz = (tg - sink) - (o.z - e.z)
        if abs(dz) > 2.5:
            a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + dz), False, False)
            fixed["Night" if fld.endswith("Night") else "Camp"] += 1

    elif fld == "Story/Ch1/Memorial":
        sm = a.get_component_by_class(unreal.StaticMeshComponent)
        if not sm:
            continue
        gz = gz_at(loc.x, loc.y)
        if gz is None:
            continue
        o, e = a.get_actor_bounds(False)
        dz = (gz - 5.0) - (o.z - e.z)
        if abs(dz) > 3.0:
            a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + dz), False, False)
            fixed["Memorial"] += 1

    elif fld == "Story/Ch1/Trail":
        gz = gz_at(loc.x, loc.y)
        if gz is None:
            continue
        o, e = a.get_actor_bounds(False)
        dz = (gz - 1.0) - (o.z - e.z)
        if abs(dz) > 2.0:
            a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + dz), False, False)
            fixed["Trail"] += 1

    elif fld == "Story/Ch1/Prints" and a.get_class().get_name() == "DecalActor":
        gz = gz_at(loc.x, loc.y)
        if gz is not None and abs(loc.z - (gz + 2.0)) > 2.0:
            a.set_actor_location(unreal.Vector(loc.x, loc.y, gz + 2.0), False, False)
            fixed["Prints"] += 1

    elif lbl == "Ch1_PrayerFlags":
        for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            n = c.get_instance_count()
            changed = 0
            for i in range(n):
                t = c.get_instance_transform(i, True)
                p = t.translation
                gz = gz_at(p.x, p.y)
                if gz is not None and p.z < gz + 75.0:
                    t.translation = unreal.Vector(p.x, p.y, gz + 75.0)
                    c.update_instance_transform(i, t, True, False, True)
                    changed += 1
                    fixed["Flags"] += 1
            if changed:
                c.update_instance_transform(0, c.get_instance_transform(0, True), True, True, True)

# Ground Environment/CampFire (Dingboche campfire)
cf = {a.get_actor_label(): a for a in actors if str(a.get_folder_path()) == "Environment/CampFire"}
if "CampFire_Fuel" in cf:
    fp = cf["CampFire_Fuel"].get_actor_location()
    gz_cf = gz_at(fp.x, fp.y)
    if gz_cf is not None:
        if "CampFire_Ring" in cf:
            r = cf["CampFire_Ring"]
            rp = r.get_actor_location()
            rgz = gz_at(rp.x, rp.y) or gz_cf
            r.set_actor_location(unreal.Vector(rp.x, rp.y, rgz + 9.0), False, False)
            fixed["CampFire"] += 1
        fl = cf["CampFire_Fuel"]
        o, e = fl.get_actor_bounds(False)
        fl.set_actor_location(unreal.Vector(fp.x, fp.y, fp.z + (gz_cf - 1.0 - (o.z - e.z))), False, False)
        fixed["CampFire"] += 1
        for k, a in cf.items():
            p = a.get_actor_location()
            if k.startswith("CampFire_Flame"):
                a.set_actor_location(unreal.Vector(p.x, p.y, gz_cf + 8.0), False, False)
                fixed["CampFire"] += 1
            elif k.startswith("CampFire_Smoke"):
                a.set_actor_location(unreal.Vector(p.x, p.y, gz_cf + 42.0), False, False)
                fixed["CampFire"] += 1
            elif k == "CampFire_Light":
                a.set_actor_location(unreal.Vector(p.x, p.y, gz_cf + 38.0), False, False)
                fixed["CampFire"] += 1

print("FIXED_CH1:", fixed)
