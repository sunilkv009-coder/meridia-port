"""Final touches: plant Nanite settings, sea size, locomotive refresh."""
import unreal
EAL = unreal.EditorAssetLibrary; SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); out = []
for k in ("PalmTree", "BroadleafTree", "Bush"):
    p = "/Game/Port/HQ/%s" % ("SM_" + k)
    for a in (EAL.list_assets(p) if EAL.does_directory_exist(p) else []):
        m = EAL.load_asset(a)
        if isinstance(m, unreal.StaticMesh):
            s = SMS.get_nanite_settings(m)
            try: s.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA)
            except Exception as e: out.append(str(e)[:120])
            SMS.set_nanite_settings(m, s, True); EAL.save_loaded_asset(m); out.append((k, str(SMS.get_nanite_settings(m).get_editor_property("shape_preservation"))))
str(out)
