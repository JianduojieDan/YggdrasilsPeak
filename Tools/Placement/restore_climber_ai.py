# Runs inside UE 5.8 Editor via Tools/RoutePlanning/uepy
# Restores BP_FirstPersonCharacter from free SK_Survival_Character back to the original high-res mountaineer
# SKM_Climber_AI (SK_Mannequin skeleton) + native ABP_Unarmed, and calibrates CameraComponent_0 to SK_Mannequin head-bone eye space.
import unreal

EAL = unreal.EditorAssetLibrary

bp = unreal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter")
sk_ai = unreal.load_asset("/Game/Characters/Climber_AI/SKM_Climber_AI")
abp_unarmed = unreal.load_asset("/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed")
assert bp and sk_ai and abp_unarmed, f"Missing assets: bp={bp} sk_ai={sk_ai} abp={abp_unarmed}"
abp_cls = abp_unarmed.generated_class()

sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
updated = []
for h in sub.k2_gather_subobject_data_for_blueprint(bp):
    d = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h)
    obj = unreal.SubobjectDataBlueprintFunctionLibrary.get_associated_object(d)
    if isinstance(obj, unreal.SkeletalMeshComponent):
        obj.modify()
        obj.set_skinned_asset_and_update(sk_ai)
        obj.set_editor_property("anim_class", abp_cls)
        if obj.get_name() == "CharacterMesh0":
            obj.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, -89.0))
            obj.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0))
        updated.append(f"{obj.get_name()}->SKM_Climber_AI+ABP_Unarmed")
    elif isinstance(obj, unreal.CameraComponent):
        # SK_Mannequin head bone is at CS (0, 0.66, 162.58) with pitch=90 (+X=up, +Y=fwd).
        # Local (8.0, 8.0, 0.0) places eyes at CS (0.0, 8.66, 170.58) — clean eye level in front of face.
        obj.modify()
        obj.set_editor_property("relative_location", unreal.Vector(8.0, 8.0, 0.0))
        updated.append(f"{obj.get_name()}->loc(8,8,0)")

unreal.BlueprintEditorLibrary.compile_blueprint(bp)
EAL.save_loaded_asset(bp, False)

# Verify compiled CDO
cdo = unreal.get_default_object(bp.generated_class())
for mc in cdo.get_components_by_class(unreal.SkeletalMeshComponent):
    sk = mc.get_skinned_asset()
    print("VERIFIED_CDO_MESH:", mc.get_name(), "mesh=", sk.get_path_name() if sk else None,
          "anim=", mc.get_editor_property("anim_class"),
          "loc=", mc.get_editor_property("relative_location"))

print("UPDATED:", updated)
print("SAVE_DIRTY:", unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True))
print("SAVE_LEVEL:", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
