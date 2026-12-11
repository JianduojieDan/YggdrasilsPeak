# Runs INSIDE the UE 5.8 Editor via remote execution.
# Zeroes SnowDisplacementCm / TileRubbleCm / RockDisplacementCm on M_EverestDetailTile & M_EverestLandscape
# and updates TrailDisp / TrailShade Custom nodes in-place with aligned GlacierHard().
import unreal

MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
ROOT = "F:/UE_project/YggdrasilsPeak"

disp_hlsl = open(f"{ROOT}/Tools/Materials/M_EverestLandscape_TrailDisp.hlsl", encoding="utf8").read()
shade_hlsl = open(f"{ROOT}/Tools/Materials/M_EverestLandscape_TrailShade.hlsl", encoding="utf8").read()
detail_c0_hlsl = open(f"{ROOT}/Tools/Materials/M_EverestDetailTile_Custom0.hlsl", encoding="utf8").read()
detail_c1_hlsl = open(f"{ROOT}/Tools/Materials/M_EverestDetailTile_Displacement.hlsl", encoding="utf8").read()

for path, is_detail in [("/Game/Materials/M_EverestDetailTile", True), ("/Game/Materials/M_EverestLandscape", False)]:
    m = unreal.load_asset(path)
    if not m:
        print("MISSING MATERIAL:", path)
        continue
    exprs = [e for e in unreal.ObjectIterator(unreal.MaterialExpression) if e.get_outer() == m]
    for e in exprs:
        if isinstance(e, unreal.MaterialExpressionScalarParameter):
            pn = str(e.get_editor_property("parameter_name"))
            if pn in ("SnowDisplacementCm", "TileRubbleCm", "RockDisplacementCm"):
                old_v = e.get_editor_property("default_value")
                e.set_editor_property("default_value", 0.0)
                print(f"{path}: {pn} {old_v} -> 0.0")
            elif pn == "RockSoftness":
                old_v = e.get_editor_property("default_value")
                e.set_editor_property("default_value", 0.15)
                print(f"{path}: {pn} {old_v} -> 0.15")
    for e in exprs:
        if isinstance(e, unreal.MaterialExpressionCustom):
            name = e.get_name()
            if is_detail and name == "MaterialExpressionCustom_0":
                e.set_editor_property("code", detail_c0_hlsl)
                print(f"{path}: updated {name} (DetailTile Custom0)")
            elif is_detail and name == "MaterialExpressionCustom_1":
                e.set_editor_property("code", detail_c1_hlsl)
                print(f"{path}: updated {name} (DetailTile Displacement)")
            elif name == "MaterialExpressionCustom_2":
                code = disp_hlsl
                if is_detail:
                    code = code.replace("normalize(float3(vn.xy, vn.z * 1.774)).z", "normalize(vn).z")
                e.set_editor_property("code", code)
                print(f"{path}: updated {name} (TrailDisp, detail={is_detail})")
            elif name == "MaterialExpressionCustom_3":
                code = shade_hlsl
                if is_detail:
                    code = code.replace("normalize(float3(vn.xy, vn.z * 1.774)).z", "normalize(vn).z")
                e.set_editor_property("code", code)
                print(f"{path}: updated {name} (TrailShade, detail={is_detail})")
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, False)
    print(f"{path}: recompiled and saved")
