# Runs INSIDE UE 5.8 Editor via Tools/RoutePlanning/uepy.
# Upgrades the World Tree visuals:
#   1. Rebuilds M_Yggdrasil_Heartwood with WorldAlignedTexture + WorldAlignedNormal (kills vertical barcode UV stripes).
#   2. Rebuilds M_Yggdrasil_ResinGold & M_Yggdrasil_ResinPale with rich golden-amber veined living sap + gentle pulse.
#   3. Adds warm golden sanctuary PointLights around roots, trunk fissures & crown + eye-level & canopy Niagara VFX.
import math
import unreal

ME = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
LC = unreal.LinearColor
PEAK = (1239630.0, 1413610.0, 381988.0)
SUMMIT_CAMP = (1237880.0, 1416641.0, 381605.0)

# ---- 1. M_Yggdrasil_Heartwood -> World-Aligned Triplanar Bark
hw = unreal.load_asset("/Game/world_tree/M_Yggdrasil_Heartwood")
assert hw, "Missing M_Yggdrasil_Heartwood"
ME.delete_all_material_expressions(hw)
hw.set_editor_property("used_with_nanite", True)
hw.set_editor_property("tangent_space_normal", True)
hw.set_editor_property("displacement_scaling", unreal.DisplacementScaling(magnitude=2.0, center=0.5))

mf_tex = unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedTexture")
mf_nrm = unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedNormal")
t_bc = unreal.load_asset("/Game/world_tree/T_Yggdrasil_Bark_BaseColor")
t_nm = unreal.load_asset("/Game/world_tree/T_Yggdrasil_Bark_Normal")
t_rg = unreal.load_asset("/Game/world_tree/T_Yggdrasil_Bark_Roughness")

def tex_obj(mat, tex, x, y):
    n = ME.create_material_expression(mat, unreal.MaterialExpressionTextureObject, x, y)
    n.set_editor_property("texture", tex)
    return n

sz_node = ME.create_material_expression(hw, unreal.MaterialExpressionConstant, -900, 150)
sz_node.set_editor_property("r", 650.0)

bc_obj = tex_obj(hw, t_bc, -900, -200)
wa_bc = ME.create_material_expression(hw, unreal.MaterialExpressionMaterialFunctionCall, -500, -200)
wa_bc.set_material_function(mf_tex)
ME.connect_material_expressions(bc_obj, "", wa_bc, "TextureObject")
ME.connect_material_expressions(sz_node, "", wa_bc, "TextureSize")
ME.connect_material_property(wa_bc, "XYZ Texture", unreal.MaterialProperty.MP_BASE_COLOR)

rg_obj = tex_obj(hw, t_rg, -900, 300)
wa_rg = ME.create_material_expression(hw, unreal.MaterialExpressionMaterialFunctionCall, -500, 260)
wa_rg.set_material_function(mf_tex)
ME.connect_material_expressions(rg_obj, "", wa_rg, "TextureObject")
ME.connect_material_expressions(sz_node, "", wa_rg, "TextureSize")
rg_scale = ME.create_material_expression(hw, unreal.MaterialExpressionConstant, -500, 420)
rg_scale.set_editor_property("r", 0.95)
rg_mul = ME.create_material_expression(hw, unreal.MaterialExpressionMultiply, -220, 300)
ME.connect_material_expressions(wa_rg, "XYZ Texture", rg_mul, "A")
ME.connect_material_expressions(rg_scale, "", rg_mul, "B")
ME.connect_material_property(rg_mul, "", unreal.MaterialProperty.MP_ROUGHNESS)

nm_obj = tex_obj(hw, t_nm, -900, 560)
wa_nm = ME.create_material_expression(hw, unreal.MaterialExpressionMaterialFunctionCall, -500, 540)
wa_nm.set_material_function(mf_nrm)
ME.connect_material_expressions(nm_obj, "", wa_nm, "TextureObject")
ME.connect_material_expressions(sz_node, "", wa_nm, "TextureSize")
ME.connect_material_property(wa_nm, "XYZ Texture", unreal.MaterialProperty.MP_NORMAL)

ME.recompile_material(hw)
EAL.save_loaded_asset(hw, False)
print("REBUILT M_Yggdrasil_Heartwood (WorldAligned Triplanar)")

# ---- 2. M_Yggdrasil_ResinGold & M_Yggdrasil_ResinPale -> Living Amber-Gold Sap
def build_resin_mat(path, base_rgb, edge_rgb, core_rgb):
    m = unreal.load_asset(path)
    assert m, f"Missing {path}"
    ME.delete_all_material_expressions(m)
    m.set_editor_property("used_with_nanite", True)

    bc = ME.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, -350)
    bc.set_editor_property("constant", LC(*base_rgb, 1.0))
    ME.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)

    ro = ME.create_material_expression(m, unreal.MaterialExpressionConstant, -400, -220)
    ro.set_editor_property("r", 0.25)
    ME.connect_material_property(ro, "", unreal.MaterialProperty.MP_ROUGHNESS)

    fres = ME.create_material_expression(m, unreal.MaterialExpressionFresnel, -950, 0)
    fres.set_editor_property("exponent", 2.2)

    c_core = ME.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -950, 140)
    c_core.set_editor_property("constant", LC(*core_rgb, 1.0))
    c_edge = ME.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -950, 280)
    c_edge.set_editor_property("constant", LC(*edge_rgb, 1.0))

    lerp = ME.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -650, 100)
    ME.connect_material_expressions(c_core, "", lerp, "A")
    ME.connect_material_expressions(c_edge, "", lerp, "B")
    ME.connect_material_expressions(fres, "", lerp, "Alpha")

    # Gentle slow breathing pulse: 1.0 + 0.18 * sin(Time * 0.22)
    tm = ME.create_material_expression(m, unreal.MaterialExpressionTime, -1100, 460)
    spd = ME.create_material_expression(m, unreal.MaterialExpressionConstant, -1100, 560)
    spd.set_editor_property("r", 0.22)
    t_mul = ME.create_material_expression(m, unreal.MaterialExpressionMultiply, -900, 480)
    ME.connect_material_expressions(tm, "", t_mul, "A")
    ME.connect_material_expressions(spd, "", t_mul, "B")
    sin_n = ME.create_material_expression(m, unreal.MaterialExpressionSine, -760, 480)
    ME.connect_material_expressions(t_mul, "", sin_n, "")
    amp = ME.create_material_expression(m, unreal.MaterialExpressionConstant, -760, 580)
    amp.set_editor_property("r", 0.18)
    s_mul = ME.create_material_expression(m, unreal.MaterialExpressionMultiply, -600, 500)
    ME.connect_material_expressions(sin_n, "", s_mul, "A")
    ME.connect_material_expressions(amp, "", s_mul, "B")
    one = ME.create_material_expression(m, unreal.MaterialExpressionConstant, -600, 600)
    one.set_editor_property("r", 1.0)
    pulse = ME.create_material_expression(m, unreal.MaterialExpressionAdd, -450, 520)
    ME.connect_material_expressions(s_mul, "", pulse, "A")
    ME.connect_material_expressions(one, "", pulse, "B")

    # Organic vein modulation via WorldAlignedTexture on Bark_Roughness: 0.65 + 0.50 * vein
    v_obj = tex_obj(m, t_rg, -1150, 740)
    v_sz = ME.create_material_expression(m, unreal.MaterialExpressionConstant, -1150, 880)
    v_sz.set_editor_property("r", 900.0)
    v_wa = ME.create_material_expression(m, unreal.MaterialExpressionMaterialFunctionCall, -850, 760)
    v_wa.set_material_function(mf_tex)
    ME.connect_material_expressions(v_obj, "", v_wa, "TextureObject")
    ME.connect_material_expressions(v_sz, "", v_wa, "TextureSize")
    v_sc = ME.create_material_expression(m, unreal.MaterialExpressionConstant, -850, 900)
    v_sc.set_editor_property("r", 0.50)
    v_m = ME.create_material_expression(m, unreal.MaterialExpressionMultiply, -620, 780)
    ME.connect_material_expressions(v_wa, "XYZ Texture", v_m, "A")
    ME.connect_material_expressions(v_sc, "", v_m, "B")
    v_base = ME.create_material_expression(m, unreal.MaterialExpressionConstant, -620, 880)
    v_base.set_editor_property("r", 0.65)
    v_add = ME.create_material_expression(m, unreal.MaterialExpressionAdd, -450, 800)
    ME.connect_material_expressions(v_m, "", v_add, "A")
    ME.connect_material_expressions(v_base, "", v_add, "B")

    em1 = ME.create_material_expression(m, unreal.MaterialExpressionMultiply, -320, 260)
    ME.connect_material_expressions(lerp, "", em1, "A")
    ME.connect_material_expressions(pulse, "", em1, "B")
    em2 = ME.create_material_expression(m, unreal.MaterialExpressionMultiply, -180, 320)
    ME.connect_material_expressions(em1, "", em2, "A")
    ME.connect_material_expressions(v_add, "", em2, "B")
    ME.connect_material_property(em2, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    ME.recompile_material(m)
    EAL.save_loaded_asset(m, False)
    print("REBUILT", path)

build_resin_mat("/Game/world_tree/M_Yggdrasil_ResinGold", (0.42, 0.16, 0.02), (0.605, 0.176, 0.011), (2.40, 1.152, 0.144))
build_resin_mat("/Game/world_tree/M_Yggdrasil_ResinPale", (0.62, 0.30, 0.05), (0.72, 0.24, 0.02), (2.00, 1.28, 0.32))

# ---- 3. Upgrade World Tree Lights & Eye-Level + Canopy Niagara VFX
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "base_map" in w.get_path_name()
actors = eas.get_all_level_actors()
non_detail = [a for a in actors if not a.get_actor_label().startswith("DetailTile_")]

def gz_detail(x, y):
    h = unreal.SystemLibrary.line_trace_single(
        w, unreal.Vector(x, y, 600000.0), unreal.Vector(x, y, -300000.0),
        unreal.TraceTypeQuery.ECC_VISIBILITY, True, non_detail, unreal.DrawDebugTrace.NONE, True
    )
    return h.to_tuple()[4].z if h else PEAK[2]

for a in list(actors):
    lbl = a.get_actor_label()
    if lbl.startswith(("WorldTree_Glow", "WorldTree_RootLight", "WorldTree_Motes", "WorldTree_Aura", "WorldTree_FissureLight", "WorldTree_Embers")):
        eas.destroy_actor(a)

def spawn_pt_light(label, x, y, z, rgb, intensity, radius):
    lt = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z))
    lt.set_actor_label(label)
    lt.set_folder_path("Environment/WorldTree")
    pl = lt.point_light_component
    pl.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    pl.set_intensity(intensity)
    pl.set_light_color(LC(*rgb, 1.0))
    pl.set_attenuation_radius(radius)
    pl.set_cast_shadows(False)
    return lt

spawn_pt_light("WorldTree_Glow", PEAK[0], PEAK[1], PEAK[2] + 24000.0, (1.0, 0.60, 0.16), 350.0, 22000.0)

for i in range(6):
    ang = math.radians(30.0 + i * 60.0)
    r = 3200.0 if i % 2 == 0 else 4100.0
    lx = PEAK[0] + math.cos(ang) * r
    ly = PEAK[1] + math.sin(ang) * r
    lz = gz_detail(lx, ly) + (450.0 if i % 2 == 0 else 600.0)
    spawn_pt_light(f"WorldTree_RootLight{i}", lx, ly, lz, (1.0, 0.64, 0.20), 85.0, 7500.0)

for i, (ang_deg, dz) in enumerate(((125.0, 1800.0), (165.0, 4200.0), (245.0, 7500.0), (45.0, 12000.0))):
    ang = math.radians(ang_deg)
    lx = PEAK[0] + math.cos(ang) * 2200.0
    ly = PEAK[1] + math.sin(ang) * 2200.0
    spawn_pt_light(f"WorldTree_FissureLight{i}", lx, ly, PEAK[2] + dz, (1.0, 0.56, 0.12), 140.0, 9000.0)

ns_gold = unreal.load_asset("/Game/Environment/Realms/NS_RealmGold")
ns_embers = unreal.load_asset("/Game/Environment/Realms/NS_RealmEmbers")
ns_motes = unreal.load_asset("/Game/Environment/Realms/NS_RealmMotes")

def spawn_vfx(label, ns, x, y, z, scale):
    if not ns:
        return
    m = eas.spawn_actor_from_class(unreal.NiagaraActor, unreal.Vector(x, y, z))
    m.set_actor_label(label)
    m.set_folder_path("Environment/WorldTree")
    m.niagara_component.set_asset(ns)
    m.set_actor_scale3d(unreal.Vector(scale, scale, scale))

# Eye-level golden spirit motes right around SummitCamp & root arches
spawn_vfx("WorldTree_Motes_Eye0", ns_gold, SUMMIT_CAMP[0], SUMMIT_CAMP[1], gz_detail(SUMMIT_CAMP[0], SUMMIT_CAMP[1]) + 280.0, 2.5)
for idx, (dx, dy) in enumerate(((-2600.0, 2200.0), (2400.0, 2600.0))):
    vx, vy = PEAK[0] + dx, PEAK[1] + dy
    spawn_vfx(f"WorldTree_Motes_Eye{idx+1}", ns_gold, vx, vy, gz_detail(vx, vy) + 350.0, 3.5)

# Rising amber embers along glowing trunk fissures
for idx, dz in enumerate((600.0, 3500.0, 8500.0)):
    spawn_vfx(f"WorldTree_Embers_Fissure{idx}", ns_embers, PEAK[0] - 900.0, PEAK[1] + 900.0, PEAK[2] + dz, 4.0 + idx * 1.5)

# Crown & mid-air golden aura visible from afar
for idx, (ns, dz, sc) in enumerate(((ns_gold, 16000.0, 18.0), (ns_motes or ns_gold, 30000.0, 26.0), (ns_gold, 48000.0, 35.0))):
    spawn_vfx(f"WorldTree_Motes_Canopy{idx}", ns, PEAK[0], PEAK[1], PEAK[2] + dz, sc)

print("WORLD_TREE_V1_LIGHTS_AND_VFX_COMPLETE")
