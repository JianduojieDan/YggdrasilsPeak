# Runs INSIDE UE 5.8 Editor on /Game/LevelPrototyping/base_map.
# Grounds all buried and floating non-frozen route/story/hazard/checkpoint actors onto true DetailTile_R_* terrain,
# re-lifts FixedRope_2/3/4 handrails over CrevasseCrossing ladders after fixed rope re-lay,
# audits every CampProp tent/wall corner + Outliner actor + FixedRope point, and saves base_map.
import math
import unreal

exec(open("F:/UE_project/YggdrasilsPeak/Tools/Placement/ground_lib.py", encoding="utf8").read())

w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "base_map" in w.get_path_name(), f"WRONG WORLD: {w}"
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
acts = eas.get_all_level_actors()

def gz_at(x, y):
    g = ground(x, y)
    return g[0] if g else None

# 1. Lift TrailCheckpoints, HiddenCrevasses, Serac Warning Pickets, Story props/clues, Summit Landmark_8, Pickups
lifted = {"Checkpoint": 0, "HiddenCrevasse": 0, "HazardPicket": 0, "RouteStory": 0, "Pickup": 0, "Landmark": 0, "Ch1FireFuel": 0}

for a in acts:
    cls = a.get_class().get_name()
    lbl = a.get_actor_label()
    fld = str(a.get_folder_path())
    loc = a.get_actor_location()

    # Keep Chapter 1 Dingboche frozen per GEMINI.md; only unbury CampFire_Fuel if needed
    if fld.startswith("Story/Ch1"):
        continue
    if lbl == "CampFire_Fuel" and loc.y > 2000000.0:
        gz = gz_at(loc.x, loc.y)
        if gz is not None and loc.z < gz:
            a.set_actor_location(unreal.Vector(loc.x, loc.y, gz + 2.0), False, False)
            lifted["Ch1FireFuel"] += 1
        continue

    gz = gz_at(loc.x, loc.y)
    if gz is None:
        continue

    if cls == "TrailCheckpoint":
        if abs(loc.z - (gz + 5.0)) > 3.0:
            a.set_actor_location(unreal.Vector(loc.x, loc.y, gz + 5.0), False, False)
            lifted["Checkpoint"] += 1

    elif cls == "HiddenCrevasse":
        if abs(loc.z - (gz + 2.0)) > 3.0:
            a.set_actor_location(unreal.Vector(loc.x, loc.y, gz + 2.0), False, False)
            lifted["HiddenCrevasse"] += 1

    elif fld == "Route/Hazards" and lbl.startswith("SM_SnowPicket"):
        o, e = a.get_actor_bounds(False)
        cur_bot = o.z - e.z
        target_bot = gz - 18.0
        if abs(cur_bot - target_bot) > 4.0:
            a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + (target_bot - cur_bot)), False, False)
            lifted["HazardPicket"] += 1

    elif fld == "Route/Story":
        if cls == "StaticMeshActor":
            if "WoodFibre" in lbl:
                continue  # half-buried fallen beam in ice
            o, e = a.get_actor_bounds(False)
            cur_bot = o.z - e.z
            target_bot = gz - 2.0
            if cur_bot < gz - 12.0 or cur_bot > gz + 12.0:
                a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + (target_bot - cur_bot)), False, False)
                lifted["RouteStory"] += 1
        elif cls == "StoryClue":
            if lbl == "Clue_ParentsCamp":
                if loc.z < gz - 25.0 or loc.z > gz + 15.0:
                    a.set_actor_location(unreal.Vector(loc.x, loc.y, gz - 10.0), False, False)
                    lifted["RouteStory"] += 1
            elif lbl == "Clue_SouthColPage":
                if abs(loc.z - (gz + 3.0)) > 5.0:
                    a.set_actor_location(unreal.Vector(loc.x, loc.y, gz + 3.0), False, False)
                    lifted["RouteStory"] += 1
            elif loc.z < gz - 15.0:
                a.set_actor_location(unreal.Vector(loc.x, loc.y, gz), False, False)
                lifted["RouteStory"] += 1

    elif cls in ("OxygenPickup", "SupplyPickup"):
        if loc.x < 500000 and loc.y > 2000000:
            continue
        dz = 4.0 if cls == "SupplyPickup" else 2.0
        if abs((gz + dz) - loc.z) > 3.0:
            a.set_actor_location(unreal.Vector(loc.x, loc.y, gz + dz), False, False)
            lifted["Pickup"] += 1

    elif cls == "RouteLandmark" and lbl == "Landmark_8":
        if abs(loc.z - gz) > 3.0:
            a.set_actor_location(unreal.Vector(loc.x, loc.y, gz), False, False)
            lifted["Landmark"] += 1

print("LIFTED COUNTS:", lifted)

# 2. Lift FixedRope handrails over CrevasseCrossing ladders (mirrors place_crevasses.py lines 177-198)
# and clamp any stray buried rope_points up onto DetailTile surface.
crossings = sorted([a for a in acts if a.get_class().get_name() == "CrevasseCrossing"], key=lambda a: a.get_actor_label())
ropes = {a.get_actor_label(): a for a in acts if a.get_class().get_name() == "FixedRope"}

def top_z_comp(x, y, comps):
    best = gz_at(x, y)
    for comp in comps:
        r = comp.line_trace_component(unreal.Vector(x, y, 600000.0), unreal.Vector(x, y, -200000.0), True, False, False)
        if r and r[1].length() > 0.5:
            z = r[0].z
            best = z if best is None else max(best, z)
    return best

crev_lifted = 0
for cc in crossings:
    lbl = cc.get_actor_label()
    # label e.g. Crevasse_0_leg2
    leg = int(lbl.split("_leg")[-1])
    rope = ropes.get(f"FixedRope_{leg}")
    if not rope:
        continue
    cloc = cc.get_actor_location()
    crot = cc.get_actor_rotation()
    fwd = unreal.MathLibrary.get_forward_vector(crot)
    side = unreal.MathLibrary.get_right_vector(crot)
    ln = cc.get_editor_property("lip_near")
    lf = cc.get_editor_property("lip_far")
    lad = cc.get_editor_property("ladder")
    bo_n, be_n, _ = unreal.SystemLibrary.get_component_bounds(ln)
    bo_f, be_f, _ = unreal.SystemLibrary.get_component_bounds(lf)
    lo, le, _ = unreal.SystemLibrary.get_component_bounds(lad)

    def local_xy(p):
        dx, dy = p.x - cloc.x, p.y - cloc.y
        return dx * fwd.x + dy * fwd.y, dx * side.x + dy * side.y

    # span covered by both lips
    pts_all = [bo_n - be_n, bo_n + be_n, bo_f - be_f, bo_f + be_f]
    xs_local = [local_xy(v)[0] for v in pts_all]
    x0, x1 = min(xs_local) - 200.0, max(xs_local) + 200.0
    rp = list(rope.get_editor_property("rope_points"))
    inside = [k for k, p in enumerate(rp) if x0 <= local_xy(p)[0] <= x1 and abs(local_xy(p)[1]) < 1900.0]
    if inside:
        k0, k1 = min(inside), max(inside)
        new_pts = []
        lx = x0
        while lx <= x1:
            wx, wy = cloc.x + fwd.x * lx, cloc.y + fwd.y * lx
            if abs(lx) < 420.0:
                z = (lo.z + le.z) + 95.0
            else:
                z = (top_z_comp(wx, wy, [ln, lf]) or cloc.z) + 30.0
            new_pts.append(unreal.Vector(wx, wy, z))
            lx += 200.0
        rp = rp[:k0] + new_pts + rp[k1 + 1:]
        rope.set_editor_property("rope_points", rp)
        crev_lifted += 1

# Clamp any remaining buried points inside rope_points (> 2 cm below ground) up onto surface
clamped_rope_pts = 0
bad_ropes_after = []
for rname, rope in sorted(ropes.items()):
    rp = list(rope.get_editor_property("rope_points"))
    changed = False
    for idx, p in enumerate(rp):
        gz = gz_at(p.x, p.y)
        if gz is not None and p.z < gz + 0.3:
            rp[idx] = unreal.Vector(p.x, p.y, gz + 0.6)
            clamped_rope_pts += 1
            changed = True
    if changed:
        rope.set_editor_property("rope_points", rp)
        rope.set_editor_property("lay_points", rp)
    sub = sum(1 for p in rp[::10] if (gz := gz_at(p.x, p.y)) is not None and p.z < gz - 5.0)
    if sub > 0:
        bad_ropes_after.append((rname, sub))

print(f"ROPES: crevasse_handrails_lifted={crev_lifted}/{len(crossings)}, clamped_pts={clamped_rope_pts}, bad_ropes_after={bad_ropes_after}")

# 3. Full Self-Audit of CampProp Tents/Walls AND Non-Ch1 Outliner Actors
floating_camp_big = []
for a in eas.get_all_level_actors():
    if "CampProp" in [str(t) for t in a.tags]:
        lbl = a.get_actor_label()
        if any(k in lbl for k in ("Tent", "WindWall", "Altar", "SangBurner", "Chorten")):
            if "Glow" in lbl:
                continue
            o, e = a.get_actor_bounds(False)
            gz = gz_at(o.x, o.y)
            if gz is not None and (o.z - e.z) > gz + 15.0:
                floating_camp_big.append((lbl, round((o.z - e.z) - gz, 1)))

SKIP_CLS = {
    "WorldSettings","GameModeBase","YggdrasilsPeakGameMode","Brush","AtmosphericFog","ExponentialHeightFog",
    "SkyAtmosphere","SkyLight","DirectionalLight","VolumetricCloud","PostProcessVolume","PlanarReflection",
    "CameraActor","CineCameraActor","AudioVolume","AmbientSound","NavigationData","RecastNavMesh",
    "AbstractNavData","Landscape","LandscapeStreamingProxy","InstancedFoliageActor","ParticleEventManager",
    "DefaultPhysicsVolume","GameplayDebuggerCategoryReplicator","LevelBounds","GameplayNotificationManager",
}
rem_buried, rem_floating = [], []
for a in eas.get_all_level_actors():
    cls = a.get_class().get_name(); lbl = a.get_actor_label(); fld = str(a.get_folder_path())
    if fld.startswith("Story/Ch1") or cls in SKIP_CLS or cls.startswith("Landscape"): continue
    if lbl.startswith(("DetailTile_","Ultra_Dynamic_","Sky","WorldTree","Realm","Icefall_","Rocks_","Forest","Snow_","PlayerStart","Cam_","Fog_","Light","Volume")): continue
    if any(k in cls for k in ("Volume","Light","Controller")) or "UDS" in lbl or "CampProp" in [str(x) for x in a.tags] or "FixedRope" in cls: continue
    if fld == "Route/Crevasses" or "WoodFibre" in lbl: continue
    loc = a.get_actor_location()
    o, e = a.get_actor_bounds(False)
    if e.x > 10000 or e.y > 10000: continue
    gz = gz_at(loc.x, loc.y)
    if gz is None: continue
    bot = o.z - e.z if e.z >= 1.0 else loc.z
    top = o.z + e.z if e.z >= 1.0 else loc.z
    if top < gz + 5.0:
        rem_buried.append((lbl, cls, fld, round(bot - gz, 1), round(top - gz, 1)))
    elif bot > gz + 18.0 and cls not in ("SeracCollapseZone",):
        rem_floating.append((lbl, cls, fld, round(bot - gz, 1)))

saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print(f"AUDIT_FINAL: floating_camp_big={len(floating_camp_big)} {floating_camp_big}")
print(f"AUDIT_FINAL: rem_buried={len(rem_buried)} {rem_buried}")
print(f"AUDIT_FINAL: rem_floating={len(rem_floating)} {rem_floating}")
print(f"AUDIT_FINAL: saved_map={saved}")
