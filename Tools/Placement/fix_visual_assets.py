# Runs INSIDE UE 5.8 Editor via Tools/RoutePlanning/uepy.
# 1. Disables Distance Field shadow/lighting contribution on all SM_FireCard and translucent billboard cards.
# 2. Replaces broken AI-baked NormalTexture on tent_mess Material_0 and MI_tent_mess_warm with FlatNormal.
import unreal

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = eas.get_all_level_actors()

fixed_cards = 0
for a in actors:
    for sm in a.get_components_by_class(unreal.StaticMeshComponent):
        mesh_name = sm.static_mesh.get_name() if sm.static_mesh else ""
        is_translucent = False
        for i in range(sm.get_num_materials()):
            m = sm.get_material(i)
            if not m:
                continue
            bm = m.get_editor_property("blend_mode") if isinstance(m, unreal.Material) else (
                m.get_base_material().get_editor_property("blend_mode") if m.get_base_material() else None
            )
            if bm in (unreal.BlendMode.BLEND_TRANSLUCENT, unreal.BlendMode.BLEND_ADDITIVE, unreal.BlendMode.BLEND_MODULATE):
                is_translucent = True
                break
        if mesh_name == "SM_FireCard" or is_translucent:
            sm.modify()
            sm.set_editor_property("cast_shadow", False)
            sm.set_editor_property("affect_distance_field_lighting", False)
            sm.set_editor_property("cast_distance_field_indirect_shadow", False)
            try:
                sm.set_editor_property("cast_contact_shadow", False)
            except Exception:
                pass
            fixed_cards += 1

print("FIXED_TRANSLUCENT_DF_CARDS:", fixed_cards)

flat = unreal.load_asset("/Engine/EngineMaterials/FlatNormal")
assert flat, "FlatNormal missing!"
ML = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary

for mat_path in (
    "/Game/Story/AI/tent_mess/tent_mess/Materials/Material_0",
    "/Game/Story/AI/tent_mess/tent_mess/MI_tent_mess_warm",
):
    mi = unreal.load_asset(mat_path)
    assert mi, f"Missing material: {mat_path}"
    ML.set_material_instance_texture_parameter_value(mi, "NormalTexture", flat)
    ML.update_material_instance(mi)
    EAL.save_loaded_asset(mi, False)
    cur = [
        (p.parameter_info.name, p.parameter_value.get_path_name() if p.parameter_value else None)
        for p in mi.texture_parameter_values
    ]
    print("UPDATED_MAT:", mat_path, cur)
