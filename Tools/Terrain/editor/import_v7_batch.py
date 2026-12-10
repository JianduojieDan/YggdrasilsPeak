# Runs INSIDE UE 5.8 Editor via uepy. Resumable low-RAM batch importer for seamless v7 DetailTiles.
# Reads tile queue from Saved/DetailTiles/v7_import_queue.txt (or all tiles.json keys if absent),
# tracks completed names in Saved/DetailTiles/v7_import_done.txt, imports up to 18 tiles per call,
# smooths per-vertex normals, preserves _col physmats, builds Nanite, atomically replaces DetailTile_R_* actors,
# saves assets + base_map cleanly, and runs GC every 4 tiles for strict laptop RAM safety!
import unreal, json, os

D = 'F:/UE_project/YggdrasilsPeak/Saved/DetailTiles/route'
DC = 'F:/UE_project/YggdrasilsPeak/Saved/DetailTiles/route_col'
QUEUE_FILE = 'F:/UE_project/YggdrasilsPeak/Saved/DetailTiles/v7_import_queue.txt'
DONE_FILE = 'F:/UE_project/YggdrasilsPeak/Saved/DetailTiles/v7_import_done.txt'
DEST = '/Game/Environment/DetailTiles/Route'
BATCH_SIZE = 18

idx = json.load(open(D + '/tiles.json'))
if os.path.exists(QUEUE_FILE):
    all_names = [l.strip() for l in open(QUEUE_FILE) if l.strip() and l.strip() in idx]
else:
    all_names = sorted(idx.keys())
done = set(l.strip() for l in open(DONE_FILE) if l.strip()) if os.path.exists(DONE_FILE) else set()
todo = [n for n in all_names if n not in done]

if not todo:
    print('V7_BATCH_STATUS: ALL_DONE (0 remaining)')
else:
    batch = todo[:BATCH_SIZE]
    print(f'V7_BATCH_START: importing {len(batch)} tiles ({len(done)}/{len(all_names)} done, {len(todo)-len(batch)} left after)')

    at = unreal.AssetToolsHelpers.get_asset_tools()
    ss = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    mat = unreal.load_asset('/Game/Materials/M_EverestDetailTile')
    AU, NRM = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_Normals

    sample_col = unreal.load_asset(f'{DEST}/SM_R_25_31_col')
    col_mats = {}
    if sample_col:
        for i, sm in enumerate(sample_col.static_materials):
            col_mats[str(sm.material_slot_name)] = sample_col.get_material(i)

    have = {a.get_actor_label(): a for a in eas.get_all_level_actors() if a.get_actor_label().startswith('DetailTile_R_')}

    for cs in range(0, len(batch), 4):
        chunk = batch[cs:cs + 4]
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
            if not m or not c:
                print('  WARN missing loaded mesh for', name)
                continue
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

            for i, sm in enumerate(c.static_materials):
                sn = str(sm.material_slot_name)
                if sn in col_mats and col_mats[sn]:
                    c.set_material(i, col_mats[sn])
            cs_n = c.get_editor_property('nanite_settings')
            if cs_n.enabled:
                cs_n.enabled = False
                ss.set_nanite_settings(c, cs_n, True)
            c.set_editor_property('has_navigation_data', False)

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

            piv = idx[name]
            lab = 'DetailTile_' + name
            if lab in have and have[lab]:
                eas.destroy_actor(have[lab])
            a = eas.spawn_actor_from_object(m, unreal.Vector(piv[0] * 100.0, piv[1] * 100.0, piv[2] * 100.0))
            a.set_actor_label(lab)
            a.set_folder_path('Environment/DetailTiles/Route')
            a.static_mesh_component.set_editor_property('visible_in_ray_tracing', False)
            have[lab] = a
            open(DONE_FILE, 'a').write(name + '\n')
        unreal.SystemLibrary.collect_garbage()

    saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    rem = len(todo) - len(batch)
    print(f'V7_BATCH_DONE: saved_map={saved}, remaining={rem}')
