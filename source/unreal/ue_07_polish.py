import unreal, json
EAL = unreal.EditorAssetLibrary; EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
out = []; kinds = {}
BPC = EAL.load_blueprint_class("/Game/Port/Blueprints/BP_PortMover")
for a in EAS.get_all_level_actors():
    n = a.get_actor_label()
    if n.startswith("Sea_"): a.set_actor_scale3d(unreal.Vector(30, 30, 1)); out.append("sea")
    if n == "HeightFog":
        c = a.get_component_by_class(unreal.ExponentialHeightFogComponent); c.set_editor_property("fog_density", .006); c.set_editor_property("fog_height_falloff", .02); c.set_editor_property("start_distance", 150000.0); out.append("fog")
    if a.get_class() == BPC: k = a.get_editor_property("Kind"); kinds[k] = kinds.get(k, 0) + 1
rig = EAL.load_asset("/Game/Port/Blueprints/BP_PortRig"); cdo = unreal.get_default_object(EAL.load_blueprint_class("/Game/Port/Blueprints/BP_PortRig"))
d = list(cdo.get_editor_property("AreaDist")); d[0] = 112000.0; cdo.set_editor_property("AreaDist", d); EAL.save_loaded_asset(rig)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
str((out, "movers by kind", kinds, "tick default", str(unreal.get_default_object(BPC).get_editor_property("primary_actor_tick").get_editor_property("start_with_tick_enabled"))))
