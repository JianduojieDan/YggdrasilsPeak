# Runs INSIDE the editor (Tools/RoutePlanning/uepy). Art pass for the look in Docs/ArtDirection:
# layered blue distance haze, blue (not black) shadows, gentle spherical-Earth aerial perspective without a hard 90km
# fog cutoff circle, low valley cloud sea + patchy moving shadows, cirrus wisps. Instance settings on UDS only.
import unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
uds = [a for a in eas.get_all_level_actors() if a.get_class().get_name() == "Ultra_Dynamic_Sky_C"][0]
LC = unreal.LinearColor
S = dict(globals().get("OVERRIDES", {}))
V = {
    # haze: spherical-Earth SkyAtmosphere aerial perspective handles 0-300km blue ridges smoothly without planar
    # ExponentialHeightFog blowing up below Z=-245150 cm on Earth-curved FarBackground. Keep component alive for RealmSky storms.
    "Control Sky Atmosphere Settings": False,
    "Render Exponential Height Fog": True,
    "Base Fog Density": 0.0,
    "Cloudy Density Contribution": 0.0,
    "Base Height Fog Falloff": 0.012,
    "Cloudy Height Fog Falloff": 0.02,
    "Max Fog Start Distance": 25000.0,
    "Fog Color Intensity Scale": 0.5,
    "Fog Shadows": 0.25,
    "Sky Atmosphere Fog Influence Sun": 1.15,
    "Sky Atmosphere Fog Influence None": 1.0,
    # shadows lit by the blue sky and the snow around them
    "Sky Light Intensity": 1.6,
    "Sky Light Lower Hemisphere Tint (Capture Based)": LC(0.75, 0.80, 0.88, 1.0),
    "Ambient Light from Sky Atmosphere": 0.6,
    # clouds: one broken layer at ~5.6-6.3 km (UDS planet top sits at 2.58 km). From the summit and South Col you look
    # down on a cloud sea; from the Cwm and Base Camp sunlight comes through the gaps and sweeps across the faces.
    "Bottom Altitude": 3.0,
    "Layer Height Scale": 0.085,       # UDS default layer is ~9 km thick (summit would sit inside it): ~0.8 km
    "Two Layers": False,
    "Cloud Coverage": 0.9,
    "Cloud Speed": 0.6,
    "Clouds Move with Time of Day": True,
    "Use Cloud Shadows": True,
    "Cloud Shadows Intensity When Sunny": 0.9,
    # cirrus
    "Cloud Wisps Opacity (Clear)": 0.35,
    "Cloud Wisps Color Intensity": 1.2,
}
V.update(S)
for k, v in V.items():
    try:
        uds.set_editor_property(k, v)
    except Exception as e:
        print("SKIP", k, str(e)[:80])
sa = uds.get_components_by_class(unreal.SkyAtmosphereComponent)[0]
sa.modify()
sa.set_editor_property("aerial_pespective_view_distance_scale", float(V.get("AP", 1.0)))
sa.set_editor_property("height_fog_contribution", 1.0)
# Disable hard fog_cutoff_distance circle (0 = infinite); keep HeightFog opacity/density/falloff driven by UDS's own
# properties above so UDS does not revert them on tick.
hf = uds.get_components_by_class(unreal.ExponentialHeightFogComponent)[0]
hf.modify()
hf.set_editor_property("fog_cutoff_distance", 0.0)
uds.modify()
try:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_invalidate_viewports()
except Exception:
    pass
# the old HorizonSkirt / FarHazeFloor (black-band patches from 2026-10-10) drew a hard edge across the sky - off
for a in eas.get_all_level_actors():
    if a.get_actor_label() in ("HorizonSkirt", "FarHazeFloor"):
        a.static_mesh_component.set_editor_property("visible", False); a.set_actor_hidden_in_game(True)
print("AP", sa.get_editor_property("aerial_pespective_view_distance_scale"))
print("HF_CUTOFF", hf.get_editor_property("fog_cutoff_distance"),
      "MAX_OP", round(hf.get_editor_property("fog_max_opacity"), 4),
      "DENS", round(hf.get_editor_property("fog_density"), 6),
      "FALLOFF", round(hf.get_editor_property("fog_height_falloff"), 5),
      "START", hf.get_editor_property("start_distance"))
print("HF_DIR_EXP", hf.get_editor_property("directional_inscattering_exponent"),
      "DIR_LUM", hf.get_editor_property("directional_inscattering_luminance"),
      "FOG_LUM", hf.get_editor_property("fog_inscattering_luminance"))
print("UDS", "BASE_DENS", uds.get_editor_property("Base Fog Density"),
      "BASE_FALLOFF", uds.get_editor_property("Base Height Fog Falloff"),
      "FOG_SHAD", uds.get_editor_property("Fog Shadows"),
      "SUN_INF", uds.get_editor_property("Sky Atmosphere Fog Influence Sun"),
      "SKY", uds.get_editor_property("Sky Light Intensity"),
      "AMB", uds.get_editor_property("Ambient Light from Sky Atmosphere"),
      "FOG_SCALE", uds.get_editor_property("Fog Color Intensity Scale"))
