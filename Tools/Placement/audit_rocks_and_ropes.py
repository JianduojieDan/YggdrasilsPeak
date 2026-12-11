# Runs INSIDE UE 5.8 Editor via Tools/RoutePlanning/uepy.
# Audits & grounds near-camp Rocks_Route instances, FixedRope_0..7, and WorldTree_Roots strictly onto DetailTile_R_*.
import math
import time
import unreal

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "base_map" in w.get_path_name(), f"WRONG WORLD: {w}"
actors = eas.get_all_level_actors()
non_detail = [a for a in actors if not a.get_actor_label().startswith("DetailTile_")]

def gz_detail(x, y):
    h = unreal.SystemLibrary.line_trace_single(
        w, unreal.Vector(x, y, 600000.0), unreal.Vector(x, y, -300000.0),
        unreal.TraceTypeQuery.ECC_VISIBILITY, True, non_detail, unreal.DrawDebugTrace.NONE, True
    )
    return h.to_tuple()[4].z if h else None

def local_z_span(bbox, xf):
    q = xf.rotation
    s = xf.scale3d
    zs = []
    for cx in (bbox.min.x, bbox.max.x):
        for cy in (bbox.min.y, bbox.max.y):
            for cz in (bbox.min.z, bbox.max.z):
                zs.append(q.rotate_vector(unreal.Vector(cx * s.x, cy * s.y, cz * s.z)).z)
    return min(zs), max(zs)

# 1. Rocks_Route near camps (120 m radius = 12,000 cm)
t0 = time.time()
camps = [(a.get_actor_location().x, a.get_actor_location().y) for a in actors if a.get_class().get_name() == "RouteLandmark"]
r2 = 12000.0 * 12000.0
rr = next((a for a in actors if a.get_actor_label() == "Rocks_Route"), None)
if rr:
    checked = 0; fixed = 0; bad_after = 0
    for c in rr.get_components_by_class(unreal.InstancedStaticMeshComponent):
        n = c.get_instance_count()
        if n == 0 or not c.static_mesh:
            continue
        bb = c.static_mesh.get_bounding_box()
        new_xfs = []
        changed = False
        for i in range(n):
            xf = c.get_instance_transform(i, True)
            p = xf.translation
            near = any((p.x - cx) ** 2 + (p.y - cy) ** 2 <= r2 for cx, cy in camps)
            if near:
                gz = gz_detail(p.x, p.y)
                if gz is not None:
                    checked += 1
                    mn, mx = local_z_span(bb, xf)
                    bot_z = p.z + mn
                    top_z = p.z + mx
                    if top_z < gz or bot_z > gz + 15.0:
                        xf.translation = unreal.Vector(p.x, p.y, gz - 5.0 - mn)
                        fixed += 1
                        changed = True
            new_xfs.append(xf)
        if changed:
            c.clear_instances()
            c.add_instances(new_xfs, False, True)
    print(f"ROCKS_ROUTE_NEAR_CAMPS: checked={checked} fixed={fixed} t={time.time()-t0:.1f}s")

# 2. FixedRope_0..7 audit
for a in sorted([x for x in actors if x.get_actor_label().startswith("FixedRope_")], key=lambda x: x.get_actor_label()):
    lbl = a.get_actor_label()
    r_chk = r_buried = r_high = 0
    st_chk = st_buried = st_float = 0
    for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        cname = c.get_name()
        n = c.get_instance_count()
        step = 10 if cname == "Rope" else 1
        for i in range(0, n, step):
            p = c.get_instance_transform(i, True).translation
            gz = gz_detail(p.x, p.y)
            if gz is None:
                continue
            dz = p.z - gz
            if cname == "Rope":
                r_chk += 1
                if dz < -15.0: r_buried += 1
                elif dz > 120.0: r_high += 1
            elif cname in ("Stakes", "Screws"):
                st_chk += 1
                if dz < -35.0: st_buried += 1
                elif dz > 60.0: st_float += 1
    print(f"ROPE {lbl:12s}: rope_chk={r_chk} buried={r_buried} high={r_high} | anchors_chk={st_chk} buried={st_buried} float={st_float}")

# 3. WorldTree_Roots audit & lift if any completely buried
wr = next((a for a in actors if a.get_actor_label() == "WorldTree_Roots"), None)
if wr:
    tot = 0; lifted = 0
    for c in wr.get_components_by_class(unreal.InstancedStaticMeshComponent):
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
            gz = gz_detail(p.x, p.y)
            if gz is not None:
                mn, mx = local_z_span(bb, xf)
                top_z = p.z + mx
                bot_z = p.z + mn
                if top_z < gz + 35.0:
                    xf.translation = unreal.Vector(p.x, p.y, gz + 80.0 - mx)
                    lifted += 1
                    changed = True
                elif bot_z > gz + 25.0:
                    xf.translation = unreal.Vector(p.x, p.y, gz - 25.0 - mn)
                    lifted += 1
                    changed = True
            new_xfs.append(xf)
        if changed:
            c.clear_instances()
            c.add_instances(new_xfs, False, True)
    print(f"WORLDTREE_ROOTS: total={tot} fixed={lifted}")
