# Runs INSIDE UE 5.8 Editor via Tools/RoutePlanning/uepy.
# Upgrades the player character from low-poly AI mesh SKM_Climber_Rigged to high-poly SK_Survival_Character:
#   1. Tints MI_Survival_Character_Jacket to high-visibility expedition orange.
#   2. Updates CharacterMesh0 (and FirstPersonMesh) on BP_FirstPersonCharacter to SK_Survival_Character + ABP_Manny_C.
#   3. Compiles, saves, and verifies the CDO + saves base_map.
import unreal

ME = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary

# 1. Tint MI_Survival_Character_Jacket to expedition orange
mj = unreal.load_asset("/Game/Survival_Character/Materials/MI_Survival_Character_Jacket")
assert mj, "Missing MI_Survival_Character_Jacket"
ME.set_material_instance_vector_parameter_value(mj, "Tint", unreal.LinearColor(1.0, 0.36, 0.06, 1.0))
ME.set_material_instance_scalar_parameter_value(mj, "Desaturation", 0.85)
ME.set_material_instance_scalar_parameter_value(mj, "Intensity", 1.55)
ME.update_material_instance(mj)
EAL.save_loaded_asset(mj, False)
print("JACKET_TINT_SAVED:", [(p.parameter_info.name, p.parameter_value) for p in mj.vector_parameter_values])

# 2. Update BP_FirstPersonCharacter subobjects + compile
bp = unreal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter")
assert bp, "Missing BP_FirstPersonCharacter"
sk_surv = unreal.load_asset("/Game/Survival_Character/Meshes/SK_Survival_Character")
abp_manny = unreal.load_asset("/Game/Survival_Character/Demo/Characters/Mannequins/Animations/ABP_Manny")
assert sk_surv and abp_manny, "Missing SK_Survival_Character or ABP_Manny"
abp_cls = abp_manny.generated_class()

sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
updated = []
for h in sub.k2_gather_subobject_data_for_blueprint(bp):
    obj = unreal.SubobjectDataBlueprintFunctionLibrary.get_associated_object(unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h))
    if isinstance(obj, unreal.SkeletalMeshComponent):
        obj.modify()
        obj.set_skinned_asset_and_update(sk_surv)
        obj.set_editor_property("anim_class", abp_cls)
        if obj.get_name() == "CharacterMesh0":
            obj.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, -89.0))
            obj.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0))
        updated.append(obj.get_name())

unreal.BlueprintEditorLibrary.compile_blueprint(bp)
EAL.save_loaded_asset(bp, False)

# Verify compiled CDO
cdo = unreal.get_default_object(bp.generated_class())
for mc in cdo.get_components_by_class(unreal.SkeletalMeshComponent):
    print("VERIFIED_CDO:", mc.get_name(), "mesh=", mc.get_skinned_asset().get_path_name() if mc.get_skinned_asset() else None,
          "anim=", mc.get_editor_property("anim_class"),
          "loc=", mc.get_editor_property("relative_location"),
          "rot=", mc.get_editor_property("relative_rotation"))

print("UPDATED_SUBOBJECTS:", updated)
print("SAVE_ALL_DIRTY:", unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True))
print("SAVE_CURRENT_LEVEL:", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
