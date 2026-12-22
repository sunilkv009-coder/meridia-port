"""Stage 2: level, lighting, placed actors, six phase variants. Re-runnable."""
import unreal, json, math
LAY = json.load(open(r"E:\port_demo\art\layout.json"))
EAL, EAS = unreal.EditorAssetLibrary, unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
VM = unreal.VariantManagerLibrary
MAP, LVS = "/Game/Port/Maps/L_Port", "/Game/Port/LVS_Port"
if EAL.does_asset_exist(MAP): LES.load_level(MAP)
else: LES.new_level(MAP)
for a in EAS.get_all_level_actors(): EAS.destroy_actor(a)
await asyncio.sleep(0)
V, R = unreal.Vector, unreal.Rotator
def spawn(c, loc=V(0, 0, 0), rot=None, label=None, folder=None):
    a = EAS.spawn_actor_from_class(c, loc, rot or R(0, 0, 0))
    if label: a.set_actor_label(label)
    if folder: a.set_folder_path(folder)
    return a
# ---- light
sun = spawn(unreal.DirectionalLight, V(0, 0, 50000), R(roll=0, pitch=-38, yaw=-125), "Sun", "Lighting")
sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
sc.set_mobility(unreal.ComponentMobility.MOVABLE); sc.set_intensity(8.0); sc.set_editor_property("atmosphere_sun_light", True)
sc.set_editor_property("dynamic_shadow_distance_movable_light", 300000.0)
spawn(unreal.SkyAtmosphere, label="SkyAtmosphere", folder="Lighting")
sk = spawn(unreal.SkyLight, V(0, 0, 20000), None, "SkyLight", "Lighting").get_component_by_class(unreal.SkyLightComponent)
sk.set_mobility(unreal.ComponentMobility.MOVABLE); sk.set_editor_property("real_time_capture", True)
fog = spawn(unreal.ExponentialHeightFog, V(0, 0, 0), None, "HeightFog", "Lighting").get_component_by_class(unreal.ExponentialHeightFogComponent)
fog.set_editor_property("fog_density", .0025); fog.set_editor_property("fog_height_falloff", .05)
pp = spawn(unreal.PostProcessVolume, label="PostProcess", folder="Lighting"); pp.set_editor_property("unbound", True)
s = pp.get_editor_property("settings")
for k, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_HISTOGRAM, auto_exposure_bias=.3, auto_exposure_speed_up=20.0, auto_exposure_speed_down=20.0, bloom_intensity=.25, vignette_intensity=.2, motion_blur_amount=0.0).items():
    s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
pp.set_editor_property("settings", s)
# ---- actors
HQ = {}
for x in (EAL.list_assets('/Game/Port/HQ') if EAL.does_directory_exist('/Game/Port/HQ') else []):
    q = EAL.load_asset(x)
    if isinstance(q, unreal.StaticMesh): HQ[q.get_name()] = q
mover = EAL.load_blueprint_class("/Game/Port/Blueprints/BP_PortMover") if EAL.does_asset_exist("/Game/Port/Blueprints/BP_PortMover") else None
actors, fails = {}, []
def UEV(p): return V(p[0] * 100, -p[1] * 100, (p[2] if len(p) > 2 else 0) * 100)
KIND = dict(path=1, yaw=2, slide=3)
for i, it in enumerate(LAY["items"]):
    m, loc, yaw = it["motion"], UEV(it["loc"]), -it["yaw"]
    if it["asset"] == "PilingRig_Hammer": loc = V(270, 0, 2400)
    if m and m["type"] == "line":                        # train shunts back and forth
        mid = [(a + b) / 2 for a, b in zip(m["a"], m["b"])]; loc = V(mid[0] * 100, -mid[1] * 100, it["loc"][2] * 100)
        m = dict(type="slide", axis="x", dist=abs(m["b"][0] - m["a"][0]) / 2, period=220, offset=0)
    if m and m["type"] == "path" and not m["closed"]:     # passing ship: far lane, clear of the breakwater
        m = dict(m, pts=[[-3600, -680], [0, -700], [3600, -680]], offset=.42)
    alias = {'House_1': 'HouseB', 'House_2': 'HouseA', 'House_3': 'HouseA', 'House_4': 'Apartment'}[it['asset']] if it['asset'].startswith('House_') else 'ContainerTruck' if it['asset'].startswith('ContainerTruck') else ('WheelLoader' if it['asset'] == 'Bulldozer' and i % 2 else it['asset'])
    mesh = HQ.get('SM_' + alias) or HQ.get('SM_' + it['asset']) or EAL.load_asset("/Game/Port/Meshes/SM_" + it["asset"])
    if m and mover:
        if m["type"] == "path": loc = V(m["pts"][0][0] * 100, -m["pts"][0][1] * 100, it["loc"][2] * 100)
        a = spawn(mover, loc, R(0, 0, yaw)); c = a.get_component_by_class(unreal.StaticMeshComponent)
        a.set_editor_property("Kind", KIND[m["type"]]); a.set_editor_property("Period", float(m["period"])); a.set_editor_property("Offset", float(m.get("offset", 0)))
        if m["type"] == "path":
            pts = [V(p[0] * 100, -p[1] * 100, it["loc"][2] * 100) for p in m["pts"]] + ([V(m["pts"][0][0] * 100, -m["pts"][0][1] * 100, it["loc"][2] * 100)] if m["closed"] else [])
            cum = [0.0]
            for p, q in zip(pts, pts[1:]): cum.append(cum[-1] + math.hypot(q.x - p.x, q.y - p.y))
            a.set_editor_property("Points", pts); a.set_editor_property("Cum", cum)
        elif m["type"] == "yaw": a.set_editor_property("Amp", V(0, 0, m["amp"]))
        else: a.set_editor_property("Amp", V(*[m["dist"] * 100 * (ax == m["axis"]) for ax in "xyz"]))
    else:
        a = spawn(unreal.StaticMeshActor, loc, R(0, 0, yaw)); c = a.static_mesh_component
    c.set_static_mesh(mesh); c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.set_actor_scale3d(V(it["scale"], it["scale"], it["scale"]))
    if it['asset'] == 'Sea': a.set_actor_scale3d(V(14, 14, 1))
    a.set_actor_label(it["id"]); a.set_folder_path("Port/" + it["area"])
    if it["parent"]:
        a.attach_to_actor(actors[it["parent"]], "", unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE, False)
        a.set_actor_relative_location(loc, False, False); a.set_actor_relative_rotation(R(0, 0, yaw), False, False)
    actors[it["id"]] = a
    if i % 60 == 0: await asyncio.sleep(0)
# ---- variants
if EAL.does_asset_exist(LVS): lvs = EAL.load_asset(LVS); [VM.remove_variant_set(lvs, lvs.get_variant_set(k)) for k in reversed(range(lvs.get_num_variant_sets()))]
else: lvs = VM.create_level_variant_sets_asset("LVS_Port", "/Game/Port")
vs = unreal.VariantSet(); vs.set_display_text("Phase"); VM.add_variant_set(lvs, vs)
sw = [it for it in LAY["items"] if len(it["phases"]) < 6]
VIS = None
for p, name in enumerate(LAY["phases"], 1):
    v = unreal.Variant(); v.set_display_text("%d %s" % (p, name)); VM.add_variant(vs, v)
    for i, it in enumerate(sw):
        a = actors[it["id"]]; VM.add_actor_binding(v, a)
        if VIS is None: VIS = [x for x in VM.get_capturable_properties(a) if x.split("/")[-1].strip().lower() == "visible"]
        done = False
        for path in [x for x in VM.get_capturable_properties(a) if x.split("/")[-1].strip().lower() == "visible"][:1]:
            pv = VM.capture_property(v, a, path)
            if pv: VM.set_value_bool(pv, p in it["phases"]); done = True
        if not done: fails.append((p, it["id"]))
        if i % 40 == 0: await asyncio.sleep(0)
la = VM.create_level_variant_sets_actor(lvs); la.set_actor_label("PortVariants")
EAL.save_loaded_asset(lvs)
unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings().set_editor_property('default_game_mode', EAL.load_blueprint_class('/Game/Port/Blueprints/BP_PortGameMode'))
vs.get_variant(5).switch_on(); LES.save_current_level()
str(("actors", len(actors), "switched", len(sw), "movers", bool(mover), "visible path", VIS, "fails", len(fails), fails[:3], "variants", vs.get_num_variants()))
