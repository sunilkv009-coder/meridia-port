"""Writes every actor's footprint to art/level_dump.json, for the traffic check."""
import unreal, json
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/Port/Maps/L_Port")
out = []
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    t = a.get_actor_transform(); L, Q = t.translation, a.get_actor_rotation(); par = a.get_attach_parent_actor()
    d = dict(id=a.get_actor_label(), cls=a.get_class().get_name(), loc=[L.x, L.y, L.z], yaw=Q.yaw, scale=t.scale3d.x, parent=par.get_actor_label() if par else None)
    if isinstance(a, unreal.PortStack):
        c = a.get_component_by_class(unreal.InstancedStaticMeshComponent); m = c.static_mesh; b = m.get_bounding_box() if m else None; d["inst"] = []
        for i in range(c.get_instance_count()):
            r = c.get_instance_transform(i, True); r = r[1] if isinstance(r, tuple) else r
            if r.translation.z < 900: d["inst"].append([round(r.translation.x), round(r.translation.y), round(r.translation.z), round(r.rotation.rotator().yaw, 1)])
    elif isinstance(a, unreal.StaticMeshActor):
        m = a.static_mesh_component.static_mesh; b = m.get_bounding_box() if m else None
    else: continue
    if b: d["mesh"] = m.get_name(); d["min"] = [b.min.x, b.min.y, b.min.z]; d["max"] = [b.max.x, b.max.y, b.max.z]
    if isinstance(a, unreal.PortMover):
        d.update(motion=str(a.get_editor_property("motion")), period=a.get_editor_property("period"), offset=a.get_editor_property("offset")); v = a.get_editor_property("amplitude"); d["amp"] = [v.x, v.y, v.z]; d["pts"] = [[p.x, p.y, p.z] for p in a.get_editor_property("points")]
    out.append(d)
json.dump(out, open(r"E:\port_demo\art\level_dump.json", "w")); str(len(out))
