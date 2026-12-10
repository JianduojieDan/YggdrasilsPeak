import unreal, json, math

D = 'F:/UE_project/YggdrasilsPeak/Saved/DetailTiles/route'
DC = 'F:/UE_project/YggdrasilsPeak/Saved/DetailTiles/route_col'
DEST = '/Game/Environment/DetailTiles/Route'
NAMES = [f'R_{tx}_{ty}' for ty in (29, 30, 31, 32) for tx in (23, 24, 25, 26)]

idx = json.load(open(D + '/tiles.json'))
at = unreal.AssetToolsHelpers.get_asset_tools()
ss = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
mat = unreal.load_asset('/Game/Materials/M_EverestDetailTile')

# Preserve physical material slots on existing _col meshes (e.g. a_snow / b_rock)
sample_col = unreal.load_asset(f'{DEST}/SM_R_25_31_col')
col_mats = {}
if sample_col:
    for i, sm in enumerate(sample_col.static_materials):
        col_mats[str(sm.material_slot_name)] = sample_col.get_material(i)
    print('Preserved _col material map:', {k: (v.get_name() if v else None) for k, v in col_mats.items()})

# Record original ground-relative Z offsets for props inside the 4x4 patch BEFORE replacing tiles
all_acts_pre = eas.get_all_level_actors()
ignore_pre = [a for a in all_acts_pre if not a.get_actor_label().startswith(('DetailTile_', 'Landscape'))]
def ground_z(x, y, ign):
    h = unreal.SystemLibrary.line_trace_single_for_objects(world, unreal.Vector(x, y, 500000), unreal.Vector(x, y, 100000),
        [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1], True, ign, unreal.DrawDebugTrace.NONE, True)
    return h.to_tuple()[4].z if h else None

prop_offsets = {}
other_in_box = []
for a in all_acts_pre:
    lab = a.get_actor_label()
    loc = a.get_actor_location()
    if not (1150000 <= loc.x <= 1350000 and 1450000 <= loc.y <= 1650000):
        continue
    if lab.startswith('DetailTile_'):
        continue
    if lab.startswith(('SouthCol', 'Landmark_7', 'Clue_SouthCol')):
        ogz = ground_z(loc.x, loc.y, ignore_pre)
        if ogz is not None:
            prop_offsets[lab] = (loc.z - ogz, ogz)
    else:
        other_in_box.append((lab, a.get_class().get_name(), round(loc.x), round(loc.y), round(loc.z)))
print(f'Recorded {len(prop_offsets)} South Col props before swap; {len(other_in_box)} other actors in 4x4 box:')
for item in other_in_box[:25]:
    print('  other:', item)

# Batch import in small chunks of 4 tiles to keep laptop RAM peak low!
AU, NRM = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_Normals
have = {a.get_actor_label(): a for a in eas.get_all_level_actors() if a.get_actor_label().startswith('DetailTile_R_')}

for chunk_start in range(0, len(NAMES), 4):
    chunk = NAMES[chunk_start:chunk_start + 4]
    ts = []
    for name in chunk:
        for f, dest_name in ((f'{D}/{name}.obj', f'SM_{name}'), (f'{DC}/{name}_col.obj', f'SM_{name}_col')):
            t = unreal.AssetImportTask()
            t.filename = f
            t.destination_path = DEST
            t.destination_name = dest_name
            t.automated = True
            t.save = False
            t.replace_existing = True
            ts.append(t)
    at.import_asset_tasks(ts)

    for name in chunk:
        m = unreal.load_asset(f'{DEST}/SM_{name}')
        c = unreal.load_asset(f'{DEST}/SM_{name}_col')
        # Smooth per-vertex normals on render mesh (eliminates 1m triangle facet lines on snow!)
        dm = unreal.DynamicMesh()
        ro = unreal.GeometryScriptCopyMeshFromAssetOptions()
        ro.set_editor_property('apply_build_settings', False)
        ro.set_editor_property('request_tangents', False)
        dm, out_r = AU.copy_mesh_from_static_mesh(m, dm, ro, unreal.GeometryScriptMeshReadLOD())
        if out_r == unreal.GeometryScriptOutcomePins.SUCCESS:
            NRM.set_per_vertex_normals(dm)
            wo = unreal.GeometryScriptCopyMeshToAssetOptions()
            wo.set_editor_property('enable_recompute_normals', False)
            wo.set_editor_property('enable_recompute_tangents', True)
            wo.set_editor_property('replace_materials', False)
            wo.set_editor_property('apply_nanite_settings', False)
            wo.set_editor_property('defer_mesh_post_edit_change', False)
            AU.copy_mesh_to_static_mesh(dm, m, wo, unreal.GeometryScriptMeshWriteLOD(), True)
        dm = None

        # Restore _col materials (snow/rock physmats)
        for i, sm in enumerate(c.static_materials):
            sn = str(sm.material_slot_name)
            if sn in col_mats and col_mats[sn]:
                c.set_material(i, col_mats[sn])
        cs = c.get_editor_property('nanite_settings')
        if cs.enabled:
            cs.enabled = False
            ss.set_nanite_settings(c, cs, True)
        c.set_editor_property('has_navigation_data', False)

        # Configure render mesh Nanite + material + complex collision
        sm_list = list(m.static_materials)
        if len(sm_list) > 1:
            m.set_editor_property('static_materials', sm_list[:1])
        m.set_material(0, mat)
        m.set_editor_property('has_navigation_data', False)
        ns = m.get_editor_property('nanite_settings')
        ns.enabled = True
        ss.set_nanite_settings(m, ns, True)
        m.get_editor_property('body_setup').set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        m.set_editor_property('complex_collision_mesh', None)
        m.set_editor_property('complex_collision_mesh', c)

        unreal.EditorAssetLibrary.save_loaded_asset(c, False)
        unreal.EditorAssetLibrary.save_loaded_asset(m, False)

        # Atomically replace DetailTile actor at its exact new tiles.json pivot!
        piv = idx[name]
        lab = 'DetailTile_' + name
        if lab in have and have[lab]:
            eas.destroy_actor(have[lab])
        a = eas.spawn_actor_from_object(m, unreal.Vector(piv[0] * 100.0, piv[1] * 100.0, piv[2] * 100.0))
        a.set_actor_label(lab)
        a.set_folder_path('Environment/DetailTiles/Route')
        a.static_mesh_component.set_editor_property('visible_in_ray_tracing', False)
        print(f'  Imported & placed {lab} at pivot=({piv[0]*100:.0f},{piv[1]*100:.0f},{piv[2]*100:.0f})')
    unreal.SystemLibrary.collect_garbage()

# ---- Re-seat South Col props cleanly onto the new DetailTile surface inside the 4x4 patch ----
print('\n=== RE-SEATING PROPS INSIDE 4x4 PATCH (South Col) ===')
all_acts = eas.get_all_level_actors()
ignore_props = [a for a in all_acts if not a.get_actor_label().startswith(('DetailTile_', 'Landscape'))]

reseated = 0
for a in all_acts:
    lab = a.get_actor_label()
    if lab not in prop_offsets:
        continue
    loc = a.get_actor_location()
    old_dz, old_gz = prop_offsets[lab]
    gz = ground_z(loc.x, loc.y, ignore_props)
    if gz is None:
        continue
    new_z = gz + old_dz
    if abs(new_z - loc.z) > 1.0:
        a.set_actor_location(unreal.Vector(loc.x, loc.y, new_z), False, True)
        if lab == 'Landmark_7':
            a.set_editor_property('seed', a.get_editor_property('seed'))
            a.post_edit_change()
        print(f'  Re-seated {lab}: old_gz={old_gz:.1f} -> new_gz={gz:.1f} (delta={gz-old_gz:+.1f}cm, preserved dz={old_dz:+.1f}cm)')
        reseated += 1
print(f'Re-seated {reseated} South Col props cleanly onto new 4x4 surface!')

saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print('base_map saved:', saved)
