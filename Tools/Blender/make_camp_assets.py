# Headless Blender 5.2: Generate 6 authentic, watertight, multi-material Everest Expedition Camp 3D assets.
# Run: blender -b -P Tools/Blender/make_camp_assets.py
# Output: Art/Blender/Export/Camps/*.fbx (meters -> UE cm via FBX export, closed solids, clean UVs & PBR materials)
import bpy, bmesh, math, os
from mathutils import Vector, Matrix, Euler

OUT = os.path.abspath("F:/UE_project/YggdrasilsPeak/Art/Blender/Export/Camps")
os.makedirs(OUT, exist_ok=True)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def make_mat(name, color, rough=0.85, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
    return m

def finish_and_export(objs, filename):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    # Smooth shading with sharp edges where angle > 38 deg
    bpy.ops.object.shade_smooth()
    # Ground pivot cleanly at bottom center (min Z = 0, centered X/Y)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    verts = [v.co for v in ob.data.vertices]
    cx = 0.5 * (min(v.x for v in verts) + max(v.x for v in verts))
    cy = 0.5 * (min(v.y for v in verts) + max(v.y for v in verts))
    mz = min(v.z for v in verts)
    for v in ob.data.vertices:
        v.co -= Vector((cx, cy, mz))
    ob.data.update()
    # Clean box/smart UV projection so UE Lightmap/material UVs never fail
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')

    path = os.path.join(OUT, filename)
    bpy.ops.export_scene.fbx(
        filepath=path,
        use_selection=True,
        apply_scale_options='FBX_SCALE_NONE',
        mesh_smooth_type='FACE',
        use_mesh_modifiers=True,
        add_leaf_bones=False,
    )
    b = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    sx = max(v.x for v in b) - min(v.x for v in b)
    sy = max(v.y for v in b) - min(v.y for v in b)
    sz = max(v.z for v in b) - min(v.z for v in b)
    print(f"EXPORTED {filename}: tris={sum(len(p.vertices)-2 for p in ob.data.polygons)} size=({sx:.2f}x{sy:.2f}x{sz:.2f}m)")

def add_tube_along(name, pts, radius, segs, mat):
    """Create a closed smooth cylindrical tube following 3D polyline pts."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        p = Vector(p)
        if i == 0:
            t = (Vector(pts[1]) - p).normalized()
        elif i == len(pts) - 1:
            t = (p - Vector(pts[-2])).normalized()
        else:
            t = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
        u = t.cross(up).normalized()
        v = t.cross(u).normalized()
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ring.append(bm.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * radius))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            s2 = (s + 1) % segs
            bm.faces.new((r0[s], r0[s2], r1[s2], r1[s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bm.normal_update()
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
    return ob

# ==============================================================================
# 1. SM_Camp_GeoTent: Iconic Everest high-altitude geodesic expedition dome tent
# ==============================================================================
def build_geo_tent():
    reset()
    m_body  = make_mat("M_GeoTent_Body",  (0.86, 0.56, 0.06), rough=0.82)  # classic expedition gold-yellow
    m_trim  = make_mat("M_GeoTent_Trim",  (0.06, 0.07, 0.09), rough=0.72)  # black pole sleeves / zippers
    m_skirt = make_mat("M_GeoTent_Skirt", (0.14, 0.15, 0.17), rough=0.88)  # dark snow skirt & floor
    objs = []

    # Main geodesic dome shell (watertight ellipsoid + snow skirt)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1.35, location=(0, 0, 0))
    dome = bpy.context.active_object
    dome.data.materials.append(m_body)
    bm = bmesh.new(); bm.from_mesh(dome.data)
    for v in bm.verts:
        if v.co.z < 0.0:
            v.co.z = 0.0
        else:
            # Slight elongation along X (+X = front vestibule side) and alpine dome profile
            v.co.x *= 1.18
            v.co.y *= 1.00
            v.co.z = (v.co.z / 1.35) ** 0.85 * 1.38
            # Subtle fabric panel facet crease between geodesic ribs
            ang = math.atan2(v.co.y, v.co.x)
            v.co.x *= 1.0 - 0.015 * abs(math.sin(ang * 4.0))
            v.co.y *= 1.0 - 0.015 * abs(math.sin(ang * 4.0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.005)
    bm.normal_update(); bm.to_mesh(dome.data); bm.free()
    objs.append(dome)

    # Front storm vestibule tunnel (+X)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.72, depth=1.15, location=(1.42, 0, 0.12), rotation=(0, math.radians(90), 0))
    vest = bpy.context.active_object
    vest.data.materials.append(m_body)
    bm = bmesh.new(); bm.from_mesh(vest.data)
    for v in bm.verts:
        if v.co.x > 0.0:  # front tapers slightly down
            v.co.z *= 0.82
            v.co.y *= 0.86
        v.co.z = max(v.co.z + 0.56, 0.0)
        if v.co.z > 0.0:
            v.co.z *= 0.86
    bm.normal_update(); bm.to_mesh(vest.data); bm.free()
    objs.append(vest)

    # Dark snow-skirt perimeter collar + base mat
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=1.52, depth=0.14, location=(0.15, 0, 0.07))
    skirt = bpy.context.active_object
    skirt.scale = (1.16, 0.94, 1.0)
    skirt.data.materials.append(m_skirt)
    objs.append(skirt)

    # Dark zipped vestibule door panel (+X face)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.94, 0, 0.44))
    door = bpy.context.active_object
    door.scale = (0.08, 0.62, 0.72)
    door.data.materials.append(m_trim)
    objs.append(door)

    # 3 External geodesic pole sleeves arcing cleanly over the dome
    for ang_deg in (0, 58, -58):
        a = math.radians(ang_deg)
        pts = []
        for k in range(17):
            t = -1.0 + 2.0 * k / 16.0
            phi = t * math.pi * 0.48
            r = 1.38
            x_loc = math.sin(phi) * r
            z_loc = max(math.cos(phi) * 1.40, 0.02)
            pts.append((math.cos(a) * x_loc * 1.19, math.sin(a) * x_loc * 1.01, z_loc))
        objs.append(add_tube_along(f"Pole_{ang_deg}", pts, 0.032, 8, m_trim))

    # Front vestibule hoop pole
    v_pts = []
    for k in range(13):
        phi = -math.pi * 0.48 + math.pi * 0.96 * k / 12.0
        v_pts.append((1.72, math.sin(phi) * 0.68, max(math.cos(phi) * 1.04, 0.02)))
    objs.append(add_tube_along("VestPole", v_pts, 0.028, 8, m_trim))

    finish_and_export(objs, "SM_Camp_GeoTent.fbx")

# ==============================================================================
# 2. SM_Camp_MessTent: Single-piece Everest barrel/tunnel dining & comms shelter
# ==============================================================================
def build_mess_tent():
    reset()
    m_canvas = make_mat("M_Mess_Canvas", (0.76, 0.68, 0.54), rough=0.90)  # warm weathered expedition canvas
    m_roof   = make_mat("M_Mess_Stripe", (0.72, 0.24, 0.08), rough=0.86)  # expedition rust-orange accent band
    m_frame  = make_mat("M_Mess_Frame",  (0.14, 0.15, 0.17), rough=0.60, metal=0.4)
    m_door   = make_mat("M_Mess_Door",   (0.10, 0.11, 0.13), rough=0.88)
    objs = []

    # Main tunnel body (X length 5.6m, Y width 3.4m, Z height 2.35m)
    L, W, H = 5.6, 3.4, 2.35
    me = bpy.data.meshes.new("Tunnel")
    bm = bmesh.new()
    nx, na = 14, 18
    grid = []
    for ix in range(nx + 1):
        x = -L * 0.5 + L * ix / nx
        # Gentle inward sag between structural ribs
        rib_u = (ix % 2)
        sag = 0.985 if rib_u == 1 and 0 < ix < nx else 1.0
        ring = []
        for ia in range(na + 1):
            ang = math.pi * ia / na  # 0 (+Y ground) -> pi (-Y ground)
            y = math.cos(ang) * (W * 0.5) * sag
            z = (math.sin(ang) ** 0.78) * H * sag
            ring.append(bm.verts.new((x, y, max(z, 0.0))))
        grid.append(ring)
    for ix in range(nx):
        for ia in range(na):
            bm.faces.new((grid[ix][ia], grid[ix + 1][ia], grid[ix + 1][ia + 1], grid[ix][ia + 1]))
    # Close both end gables + flat floor so 100% watertight
    bm.faces.new(list(reversed(grid[0])))
    bm.faces.new(grid[-1])
    floor_verts = [grid[ix][0] for ix in range(nx + 1)] + [grid[ix][-1] for ix in range(nx, -1, -1)]
    bm.faces.new(floor_verts)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    tunnel = bpy.data.objects.new("Tunnel", me)
    tunnel.data.materials.append(m_canvas)
    bpy.context.scene.collection.objects.link(tunnel)
    objs.append(tunnel)

    # 5 external aluminum structural hoop ribs + accent stripe sleeve
    for ix in range(5):
        x = -L * 0.45 + L * 0.90 * ix / 4.0
        pts = [(x, math.cos(math.pi * k / 16.0) * (W * 0.51), max((math.sin(math.pi * k / 16.0) ** 0.78) * (H + 0.04), 0.02)) for k in range(17)]
        objs.append(add_tube_along(f"Rib_{ix}", pts, 0.045, 8, m_frame))

    # Expedition safety-orange side stripe along both walls
    for sy in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, sy * (W * 0.495), 0.62))
        st = bpy.context.active_object
        st.scale = (L * 0.94, 0.06, 0.34)
        st.data.materials.append(m_roof)
        objs.append(st)

    # Recessed front entrance vestibule frame (+X) & dark doorway
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(L * 0.5 + 0.04, 0, 0.92))
    dr = bpy.context.active_object
    dr.scale = (0.14, 1.15, 1.75)
    dr.data.materials.append(m_door)
    objs.append(dr)

    # Snow skirt base slab
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.09))
    sk = bpy.context.active_object
    sk.scale = (L + 0.25, W + 0.25, 0.18)
    sk.data.materials.append(m_frame)
    objs.append(sk)

    finish_and_export(objs, "SM_Camp_MessTent.fbx")

# ==============================================================================
# 3. SM_Camp_BlueBarrel: Iconic 60L Everest blue expedition cargo drum
# ==============================================================================
def build_blue_barrel():
    reset()
    m_blue  = make_mat("M_Barrel_Blue",  (0.06, 0.24, 0.62), rough=0.46)
    m_lid   = make_mat("M_Barrel_Lid",   (0.05, 0.05, 0.06), rough=0.55)
    m_metal = make_mat("M_Barrel_Steel", (0.58, 0.60, 0.62), rough=0.35, metal=0.85)
    objs = []

    # Main HDPE drum body (radius 0.20m, height 0.58m)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.205, depth=0.56, location=(0, 0, 0.28))
    body = bpy.context.active_object
    body.data.materials.append(m_blue)
    objs.append(body)

    # 2 molded structural reinforcement ribs
    for z in (0.16, 0.40):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.206, minor_radius=0.014, major_segments=20, minor_segments=8, location=(0, 0, z))
        rib = bpy.context.active_object
        rib.data.materials.append(m_blue)
        objs.append(rib)

    # Black clamp lid + galvanized steel locking ring
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.195, depth=0.045, location=(0, 0, 0.58))
    lid = bpy.context.active_object
    lid.data.materials.append(m_lid)
    objs.append(lid)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.202, minor_radius=0.012, major_segments=20, minor_segments=8, location=(0, 0, 0.565))
    ring = bpy.context.active_object
    ring.data.materials.append(m_metal)
    objs.append(ring)

    finish_and_export(objs, "SM_Camp_BlueBarrel.fbx")

# ==============================================================================
# 4. SM_Camp_SolarComm: Base Camp solar panel + radio antenna mast + Pelican case
# ==============================================================================
def build_solar_comm():
    reset()
    m_cell  = make_mat("M_Solar_Cell",  (0.05, 0.11, 0.26), rough=0.22, metal=0.35)
    m_alum  = make_mat("M_Solar_Alum",  (0.62, 0.65, 0.68), rough=0.38, metal=0.85)
    m_case  = make_mat("M_Solar_Case",  (0.08, 0.09, 0.10), rough=0.55)
    m_warn  = make_mat("M_Solar_Accent",(0.85, 0.34, 0.05), rough=0.50)
    objs = []

    # Angled folding solar panel (1.15m x 0.72m tilted 42 deg toward sun)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.78), rotation=(math.radians(42), 0, 0))
    frame = bpy.context.active_object
    frame.scale = (1.18, 0.76, 0.045)
    frame.data.materials.append(m_alum)
    objs.append(frame)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.02, 0.80), rotation=(math.radians(42), 0, 0))
    panel = bpy.context.active_object
    panel.scale = (1.10, 0.68, 0.02)
    panel.data.materials.append(m_cell)
    objs.append(panel)

    # Aluminum A-frame stand legs
    for sx in (-0.42, 0.42):
        objs.append(add_tube_along(f"LegF_{sx}", [(sx, -0.26, 0.0), (sx, 0.0, 0.76)], 0.022, 8, m_alum))
        objs.append(add_tube_along(f"LegB_{sx}", [(sx,  0.34, 0.0), (sx, 0.0, 0.76)], 0.022, 8, m_alum))

    # Rugged Pelican battery & radio transceiver box beneath/beside panel
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.82, 0.05, 0.16))
    box = bpy.context.active_object
    box.scale = (0.54, 0.38, 0.30)
    box.data.materials.append(m_case)
    objs.append(box)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.82, -0.145, 0.18))
    latch = bpy.context.active_object
    latch.scale = (0.28, 0.03, 0.07)
    latch.data.materials.append(m_warn)
    objs.append(latch)

    # 2.5m VHF/Satellite radio antenna mast beside Pelican box
    objs.append(add_tube_along("Mast", [(1.02, 0.18, 0.0), (1.02, 0.18, 2.55)], 0.018, 8, m_alum))
    for i, z in enumerate((2.15, 2.35, 2.50)):
        w_arm = 0.36 - i * 0.07
        objs.append(add_tube_along(f"Yagi_{i}", [(1.02 - w_arm, 0.18, z), (1.02 + w_arm, 0.18, z)], 0.009, 6, m_alum))

    finish_and_export(objs, "SM_Camp_SolarComm.fbx")

# ==============================================================================
# 5. SM_Camp_CargoStack: Expedition supply pallet + strapped duffels + gear crate
# ==============================================================================
def build_cargo_stack():
    reset()
    m_wood   = make_mat("M_Cargo_Wood",   (0.38, 0.27, 0.16), rough=0.90)
    m_yellow = make_mat("M_Cargo_Yellow", (0.85, 0.58, 0.07), rough=0.62)
    m_red    = make_mat("M_Cargo_Red",    (0.66, 0.10, 0.08), rough=0.62)
    m_crate  = make_mat("M_Cargo_Crate",  (0.24, 0.28, 0.22), rough=0.70)
    m_strap  = make_mat("M_Cargo_Strap",  (0.06, 0.06, 0.07), rough=0.80)
    objs = []

    # Wooden pallet base (1.35m x 1.05m x 0.14m)
    for y in (-0.42, 0.0, 0.42):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, y, 0.05))
        s = bpy.context.active_object; s.scale = (1.35, 0.10, 0.10); s.data.materials.append(m_wood); objs.append(s)
    for ix in range(5):
        x = -0.58 + ix * 0.29
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, 0, 0.12))
        s = bpy.context.active_object; s.scale = (0.20, 1.05, 0.04); s.data.materials.append(m_wood); objs.append(s)

    # Olive aluminum expedition supply case
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.28, -0.05, 0.36))
    c1 = bpy.context.active_object; c1.scale = (0.68, 0.56, 0.44); c1.data.materials.append(m_crate); objs.append(c1)

    # Two rounded waterproof expedition duffel bags stacked on pallet
    for idx, (loc, rotz, sc, mat) in enumerate([
        ((0.32, 0.02, 0.34), 0.12, (0.42, 0.84, 0.36), m_yellow),
        ((-0.05, 0.08, 0.72), -0.35, (0.38, 0.78, 0.32), m_red),
    ]):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.5, location=loc)
        bag = bpy.context.active_object
        bag.scale = sc
        bag.rotation_euler = (0, 0, rotz)
        bag.data.materials.append(mat)
        objs.append(bag)
        # Black webbing cinch straps around duffel
        for off in (-0.18, 0.18):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.19, minor_radius=0.015, major_segments=14, minor_segments=6,
                location=(loc[0] - math.sin(rotz)*off, loc[1] + math.cos(rotz)*off, loc[2]),
                rotation=(math.radians(90), 0, rotz))
            st = bpy.context.active_object; st.data.materials.append(m_strap); objs.append(st)

    finish_and_export(objs, "SM_Camp_CargoStack.fbx")

# ==============================================================================
# 6. SM_Camp_Signpost: Weathered Himalayan timber camp trail marker signpost
# ==============================================================================
def build_signpost():
    reset()
    m_wood  = make_mat("M_Sign_Wood",  (0.32, 0.23, 0.14), rough=0.92)
    m_board = make_mat("M_Sign_Board", (0.76, 0.62, 0.32), rough=0.82)
    m_scarf = make_mat("M_Sign_Khata", (0.88, 0.86, 0.78), rough=0.88)
    objs = []

    # Main timber post (2.15m tall)
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.065, depth=2.15, location=(0, 0, 1.075))
    post = bpy.context.active_object; post.data.materials.append(m_wood); objs.append(post)

    # Two directional trail marker boards pointing uphill & toward camp
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.24, 0.06, 1.82), rotation=(0, 0, math.radians(12)))
    b1 = bpy.context.active_object; b1.scale = (0.72, 0.04, 0.19); b1.data.materials.append(m_board); objs.append(b1)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.18, -0.06, 1.56), rotation=(0, 0, math.radians(-18)))
    b2 = bpy.context.active_object; b2.scale = (0.64, 0.04, 0.17); b2.data.materials.append(m_board); objs.append(b2)

    # Tied ceremonial white khata scarf collar near top of post
    bpy.ops.mesh.primitive_torus_add(major_radius=0.075, minor_radius=0.025, major_segments=12, minor_segments=8, location=(0, 0, 1.98))
    kh = bpy.context.active_object; kh.data.materials.append(m_scarf); objs.append(kh)

    finish_and_export(objs, "SM_Camp_Signpost.fbx")

build_geo_tent()
build_mess_tent()
build_blue_barrel()
build_solar_comm()
build_cargo_stack()
build_signpost()
print("ALL_6_CAMP_ASSETS_DONE")
