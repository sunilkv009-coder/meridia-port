"""5.6 only draws a material on Nanite / instanced meshes when it is flagged for it. Also sets the overview cameras."""
import unreal
EAL, MEL, U = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialUsage; out = []
for a in EAL.list_assets("/Game/Port", recursive=True):
    o = EAL.load_asset(a)
    if isinstance(o, unreal.Material):
        r = [MEL.set_material_usage(o, u) for u in (U.MATUSAGE_NANITE, U.MATUSAGE_INSTANCED_STATIC_MESHES)]; MEL.recompile_material(o); EAL.save_loaded_asset(o, False); out.append((a.split("/")[4], o.get_name(), r))
    elif isinstance(o, unreal.MaterialInstance) and not o.get_base_material().get_path_name().startswith("/Game"): out.append(("ENGINE BASE", a, o.get_base_material().get_path_name()))
    elif isinstance(o, unreal.StaticMesh):
        for s in o.get_editor_property("static_materials"):
            mi = s.get_editor_property("material_interface")
            if not mi or not mi.get_path_name().startswith("/Game"): out.append(("OUTSIDE", a, str(mi and mi.get_path_name())))
        if o.get_name() in ("SM_BroadleafTree", "SM_PalmTree", "SM_Bush"):
            n = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).get_nanite_settings(o); out.append((o.get_name(), n.export_text()[:600]))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/Port/Maps/L_Port")
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if isinstance(a, unreal.PortSetup):
        vw = list(a.get_editor_property("views"))
        for k in (): q = unreal.PortView(); q.set_editor_property("target", unreal.Vector(3000, -9000, 0)); q.set_editor_property("rotation", unreal.Rotator(roll=0, pitch=-29, yaw=-101)); q.set_editor_property("distance", 108000.0); vw[k] = q
        a.set_editor_property("views", vw); a.modify()
    if isinstance(a, unreal.InstancedFoliageActor):
        for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent): out.append((c.get_class().get_name(), c.static_mesh.get_name(), c.get_instance_count(), c.get_editor_property("instance_start_cull_distance"), c.get_editor_property("instance_end_cull_distance")))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
str(out)
