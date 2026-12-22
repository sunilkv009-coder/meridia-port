"""Import the generated high-poly models with Nanite."""
import unreal, glob, os
EAL = unreal.EditorAssetLibrary; SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); out = []
for f in sorted(glob.glob(r"E:\port_demo\art\hq_small\*.glb")):
    n = os.path.basename(f)[:-4]; d = "/Game/Port/HQ/" + n
    if EAL.does_directory_exist(d) and EAL.list_assets(d): out.append((n, "kept")); continue
    t = unreal.AssetImportTask(); t.filename, t.destination_path, t.automated, t.replace_existing, t.save = f, d, True, True, True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]); pass
    for a in EAL.list_assets(d):
        m = EAL.load_asset(a)
        if isinstance(m, unreal.StaticMesh):
            if m.get_name() != n: EAL.rename_asset(a, os.path.dirname(a.split(".")[0]) + "/" + n); 
            s = SMS.get_nanite_settings(m); s.set_editor_property("enabled", True); s.set_editor_property("fallback_percent_triangles", .1)
            if n[3:] in ("PalmTree", "BroadleafTree", "Bush"):
                try: s.set_editor_property("preserve_area", True)
                except Exception: s.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA)
            SMS.set_nanite_settings(m, s, True); EAL.save_loaded_asset(m)
            b = m.get_bounding_box(); out.append((n, [round(v) for v in (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)], m.get_num_triangles(0)))
        elif isinstance(m, unreal.Texture2D): EAL.save_loaded_asset(m)
str(out)
