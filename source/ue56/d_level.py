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
pass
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
HERO = {}
for x in EAL.list_assets('/Game/Port/Hero'):
    q = EAL.load_asset(x)
    if isinstance(q, unreal.StaticMesh): HERO[q.get_name()] = q
import random as RN; RN.seed(5); BOX = HERO["SM_Container"]
def child(pid, kind, loc, phases, area): LAY["items"].append(dict(id="%s_of_%s" % (kind, pid), asset=kind, loc=loc, yaw=0, scale=1, phases=phases, area=area, motion=None, parent=pid))
def boxes(kind):
    if kind == "One": return [(0, 0, 0)]
    if kind == "Pair": return [(-6.35, 0, 0), (6.35, 0, 0)]
    if kind == "ShipLoad":
        o = []
        for i in range(18):
            x = 118 - i * 13.4
            if -118 < x < -75: continue
            w, top = (5 if x > 100 else 7), (4 if x < 60 else 3)
            for j in range(-w + 1, w): o += [(x, j * 2.55, 14.2 + h * 2.6) for h in range(max(1, top - (RN.random() < .35) - (RN.random() < .12)))]
        return o
    dens = dict(A=.85, B=.6, C=.35)[kind[-1]]; return [(-58.5 + i * 13, -6.75 + j * 2.7, .2 + h * 2.6) for i in range(10) for j in range(6) for h in range(4 if RN.random() < dens else RN.randint(0, 3))]
n_t = 0
for it in list(LAY["items"]):
    a = it["asset"]
    if a == "ContainerShip": child(it["id"], "ShipLoad", [0, 0, 0], it["phases"], it["area"])
    elif a == "STS_Trolley":
        it["loc"] = [0, -10, 40.1]; n_t += 1
        if n_t % 3: child(it["id"], "One", [0, 0, -13.05], it["phases"], it["area"])
    elif a == "RTG_Trolley":
        it["loc"] = [0, 0, 20.34]; it["motion"]["dist"] = 6; n_t += 1
        if n_t % 2: child(it["id"], "One", [0, 0, -8.05], it["phases"], it["area"])
    elif a.startswith("RailWagon"): child(it["id"], "Pair", [0, 0, 1.28], it["phases"], it["area"])
    elif a.startswith("ContainerTruck") and it["area"] == "quay":
        it["asset"] = "TerminalTruck"; it["motion"]["pts"] = [[p[0], 23.4 if p[1] == 62 else p[1]] for p in it["motion"]["pts"]]; n_t += 1
        if n_t % 4: child(it["id"], "One", [-3.1, 0, 1.36], it["phases"], it["area"])
for k, (x, y, yw, a) in enumerate([(x + q, y, yw, a) for x in (-460, -330, -200, 90, 220, 350) for q, y, yw, a in ((-30, 12.6, 8, "LashCage"), (-27, 12.4, -4, "LashCage"), (-33, 26.5, 90, "LashCage"), (-24, 16.6, 0, "Cone"), (-21, 16.7, 0, "Cone"), (-18, 16.6, 0, "Cone"), (-15, 16.8, 0, "Cone"))]): LAY["items"].append(dict(id="Prop_%d" % k, asset=a, loc=[x, y, 4.0], yaw=yw, scale=1, phases=[6], area="quay", motion=None, parent=None))
def add(asset, x, y, z, yaw, phases, area="yard", motion=None): LAY["items"].append(dict(id="X%03d_%s" % (len(LAY["items"]), asset), asset=asset, loc=[x, y, z], yaw=yaw, scale=1, phases=phases, area=area, motion=motion, parent=None))
def route(pts, period, offset=0): return dict(type="path", pts=[list(p) for p in pts], period=period, closed=True, offset=offset)
near = lambda it, x, y, r: (it["loc"][0] - x) ** 2 + (it["loc"][1] - y) ** 2 < r * r
LAY["items"] = [it for it in LAY["items"] if not (it["asset"] in ("YardClutter", "MaterialStacks", "PileStack", "LightTower") and (3 in it["phases"] or 4 in it["phases"]) and (near(it, 300, 300, 34) or near(it, -20, 300, 26)))]
add("BatchPlant", 300, 300, 4.02, 0, [3, 4]); add("RebarYard", -20, 300, 4.02, 12, [3]); add("RebarYard", 330, 250, 4.12, 80, [4])
for x, y, w, ph in ((100, 408, 20, [1]), (-40, 392, 200, [1]), (285, 402, 90, [1]), (-430, 118, 40, [2]), (-260, 218, 120, [2]), (40, 372, 10, [2]), (255, 395, 80, [2]), (118, 66, 5, [3]), (330, 262, 85, [3]), (150, 398, 15, [3]), (20, 282, 160, [3]), (402, 62, 30, [4]), (-120, 172, 60, [4]), (-288, 370, 5, [4]), (420, 402, 80, [4]), (175, 62, 175, [5]), (-262, 150, 40, [5]), (-108, 372, 20, [5]), (420, 404, 95, [5]), (240, 27, 4, [6]), (-150, 362, 5, [6])): add("Pickup", x, y, 4.02 if min(ph) < 4 else 4.18, w, ph)
for x, y, w, ph in ((92, 400, 0, [1]), (-300, 205, 30, [2]), (96, 70, 90, [3]), (8, 284, 100, [3]), (140, 404, 0, [3]), (-350, 372, 0, [4]), (450, 404, 90, [4]), (-90, 370, 10, [5]), (128, 70, 0, [5])): add("Generator", x, y, 4.02 if min(ph) < 4 else 4.18, w, ph)
add("Forklift", 0, 0, 4.0, 0, [6], "warehouses", route([(-250, 371), (-165, 371), (-160, 366), (-165, 361), (-250, 361), (-255, 366)], 42)); add("Forklift", 0, 0, 4.0, 0, [5, 6], "warehouses", route([(-540, 371), (-430, 371), (-425, 366), (-430, 361), (-540, 361), (-545, 366)], 50, .4)); add("Forklift", -232, 374, 4.0, 200, [5, 6], "warehouses"); add("Forklift", 18, 292, 4.02, 40, [3])
for ph, pts in ((1, [(-300, 384), (300, 384), (310, 379), (300, 374), (-300, 374), (-310, 379)]), (2, [(-500, 340), (300, 402), (310, 396), (-490, 332)]), (3, [(-540, 140), (540, 136), (556, 128), (540, 120), (-540, 124), (-556, 132)]), (4, [(20, 226), (540, 226), (552, 218), (540, 210), (20, 210), (8, 218)]), (5, [(-560, 214), (560, 214), (572, 207), (560, 200), (-560, 200), (-572, 207)]), (6, [(-560, 340), (560, 340), (570, 333), (560, 326), (-560, 326), (-570, 333)])): add("Pickup", 0, 0, 4.0 if ph < 4 else 4.18, 0, [ph], "yard", route(pts, 95))
for x, y in ((-116, 384), (150, 404), (292, 384)): add("Tripod", x, y, 4.0, 40, [1])
add("Tripod", -20, 372, 4.0, 0, [2]); add("Tripod", 70, 48, 4.0, 0, [3]); add("Tripod", 430, 408, 4.05, 0, [4])
# people: (x, y, how many) per phase
CREW = {1: ((-116, 386, 3), (-104, 398, 2), (100, 402, 3), (150, 406, 3), (176, 412, 4), (286, 386, 3), (302, 398, 2), (-378, 376, 2), (62, 377, 2)), 2: ((-436, 112, 3), (-470, 104, 2), (-300, 208, 4), (-280, 224, 2), (0, 372, 3), (30, 366, 3), (180, 410, 4), (262, 386, 3), (280, 398, 2)),
 3: ((96, 46, 4), (70, 47, 3), (140, 47, 3), (-60, 47, 3), (-10, 288, 5), (-26, 306, 4), (6, 296, 3), (296, 288, 4), (312, 306, 3), (284, 296, 2), (180, 412, 5), (140, 400, 3), (120, 392, 2)), 4: ((430, 47, 4), (400, 46, 3), (520, 47, 3), (-120, 176, 4), (-90, 200, 3), (-150, 215, 3), (-330, 376, 4), (-300, 372, 3), (-415, 376, 3), (438, 414, 4), (420, 420, 3), (455, 434, 3), (-60, 385, 4)),
 5: ((130, 30, 4), (96, 26, 3), (170, 32, 3), (-240, 150, 4), (-300, 185, 3), (-60, 384, 5), (-100, 378, 3), (-205, 374, 4), (438, 412, 3), (450, 424, 3)), 6: ((196, 11.4, 3), (184, 17.0, 2), (232, 10.8, 2), (252, 27, 2), (120, 11.6, 3), (-200, 12, 3), (-330, 11.6, 3), (-215, 376, 4), (-190, 373, 3), (-170, 375, 2), (-250, 374, 2), (-66, 382, 4), (420, 421, 2), (437, 420, 2), (455, 421, 2), (-262, 141, 2))}
PEOPLE = {}
for ph, groups in CREW.items():
    by = {k: [] for k in "ABCD"}
    for x, y, n in groups:
        a0 = RN.uniform(0, 360)
        for i in range(n): r = 0 if n == 1 else RN.uniform(.8, 1.7); an = math.radians(a0 + i * 360 / n + RN.uniform(-25, 25)); by["ABCD"[RN.randrange(4)]].append((x + r * math.cos(an), y + r * math.sin(an), 4.0 if ph < 4 or y < 40 else 4.18 if y < 352 else 4.12, RN.uniform(0, 360), RN.uniform(.96, 1.05)))
    for k, v in by.items():
        if v: PEOPLE["People_%d%s" % (ph, k)] = v; add("People_%d%s" % (ph, k), 0, 0, 0, 0, [ph], "people"); LAY["items"][-1]["id"] = "People_%d%s" % (ph, k)
mover = unreal.PortMover
GR = json.load(open(r"E:\\port_demo\\art\\ground.json"))
def lift(it, x, y):
    ph = [p for p in it["phases"] if p <= 3]; z0 = it["loc"][2]
    if not ph or it["parent"] or y < 41 or it["area"] == "channel" or not 3.5 <= z0 <= 6: return 0.0
    fx, fy = (x - GR["x0"]) / GR["s"], (y - GR["y0"]) / GR["s"]; i, j = int(fx), int(fy)
    if not (0 <= i < GR["nx"] - 1 and 0 <= j < GR["ny"] - 1): return 0.0
    H = GR["z"][str(max(ph))]; u, v = fx - i, fy - j; a = [H[j][i], H[j][i + 1], H[j + 1][i], H[j + 1][i + 1]]
    return 0.0 if min(a) < 2 else (a[0] * (1 - u) + a[1] * u) * (1 - v) + (a[2] * (1 - u) + a[3] * u) * v - 4.05
def fine(pts, closed, it):
    pts = [tuple(p[:2]) for p in pts] + ([tuple(pts[0][:2])] if closed else []); out = [pts[0]]
    for p, q in zip(pts, pts[1:]): n = max(1, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 9)); out += [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(1, n + 1)]
    return [V(x * 100, -y * 100, (it["loc"][2] + lift(it, x, y)) * 100) for x, y in out]
actors, fails = {}, []
def UEV(p): return V(p[0] * 100, -p[1] * 100, (p[2] if len(p) > 2 else 0) * 100)
KIND = dict(path=unreal.PortMotion.ROUTE, yaw=unreal.PortMotion.SLEW, slide=unreal.PortMotion.SLIDE)
for i, it in enumerate(LAY["items"]):
    m, loc, yaw = it["motion"], UEV(it["loc"]), -it["yaw"]; loc.z += lift(it, it["loc"][0], it["loc"][1]) * 100
    if it["asset"] == "PilingRig_Hammer": loc = V(270, 0, 2400)
    if m and m["type"] == "line":                        # train shunts back and forth
        mid = [(a + b) / 2 for a, b in zip(m["a"], m["b"])]; loc = V(mid[0] * 100, -mid[1] * 100, it["loc"][2] * 100)
        m = dict(type="slide", axis="x", dist=abs(m["b"][0] - m["a"][0]) / 2, period=220, offset=0)
    if m and m["type"] == "path" and not m["closed"]:     # passing ship: far lane, clear of the breakwater
        m = dict(m, pts=[[-3600, -680], [0, -700], [3600, -680]], offset=.42)
    alias = {'House_1': 'HouseB', 'House_2': 'HouseA', 'House_3': 'HouseA', 'House_4': 'Apartment'}[it['asset']] if it['asset'].startswith('House_') else 'ContainerTruck' if it['asset'].startswith('ContainerTruck') else ('WheelLoader' if it['asset'] == 'Bulldozer' and i % 2 else it['asset'])
    mesh = HERO.get('SM_BollardLite' if it['asset'] == 'Bollard' else 'SM_' + it['asset']) or HQ.get('SM_' + alias) or HQ.get('SM_' + it['asset']) or EAL.load_asset("/Game/Port/Meshes/SM_" + it["asset"])
    if it["asset"] in ("One", "Pair", "ShipLoad") or it["asset"].startswith("ContainerBlock") or it["asset"] in PEOPLE:
        a = spawn(unreal.PortStack, loc, R(0, 0, yaw)); pv = PEOPLE.get(it["asset"])
        if pv: a.fill(HQ["SM_Worker" + it["asset"][-1]], [unreal.Transform(V(x * 100, -y * 100, (z + lift(dict(it, loc=[x, y, 4.0]), x, y)) * 100), R(0, 0, w), V(s, s, s)) for x, y, z, w, s in pv], 7)
        else: a.fill(BOX, [unreal.Transform(V(x * 100 + RN.uniform(-2, 2), -y * 100 + RN.uniform(-1.5, 1.5), z * 100), R(0, 0, 180 * (RN.random() < .5) + RN.uniform(-.12, .12)), V(1, 1, 1)) for x, y, z in boxes(it["asset"])], RN.randint(1, 99999)); a.set_actor_label(it["id"]); a.set_folder_path("Port/" + it["area"])
        if it["parent"]:
            a.attach_to_actor(actors[it["parent"]], "", unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE, False); a.set_actor_relative_location(V(loc.x, loc.y, loc.z), False, False); a.set_actor_relative_rotation(R(0, 0, yaw), False, False)
        actors[it["id"]] = a; continue
    if m and mover:
        if m["type"] == "path": loc = V(m["pts"][0][0] * 100, -m["pts"][0][1] * 100, it["loc"][2] * 100)
        a = spawn(mover, loc, R(0, 0, yaw)); c = a.get_component_by_class(unreal.StaticMeshComponent)
        a.set_editor_property("motion", KIND[m["type"]]); a.set_editor_property("period", float(m["period"])); a.set_editor_property("offset", float(m.get("offset", 0)))
        if m["type"] == "path":
            pts = fine(m["pts"], m["closed"], it)
            cum = [0.0]
            for p, q in zip(pts, pts[1:]): cum.append(cum[-1] + math.hypot(q.x - p.x, q.y - p.y))
            a.set_editor_property("points", pts)
        elif m["type"] == "yaw": a.set_editor_property("amplitude", V(0, 0, m["amp"]))
        else: a.set_editor_property("amplitude", V(*[m["dist"] * 100 * (ax == m["axis"]) for ax in "xyz"]))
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
    if i % 60 == 0: pass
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
        if i % 40 == 0: pass
la = VM.create_level_variant_sets_actor(lvs); la.set_actor_label("PortVariants")
EAL.save_loaded_asset(lvs)
unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings().set_editor_property('default_game_mode', unreal.PortGameMode)
st = spawn(unreal.PortSetup, label="PortSetup"); st.set_editor_property("phase_names", LAY["phases"]); st.set_editor_property("area_names", [a["label"] for a in LAY["areas"].values()]); vw = []
for k, (t, d, y, p) in enumerate(LAY["views"]):
    if k % 6 == 0: t, d, y, p = [30, 90, 0], 1080, 101, -29
    if k == 31: t, d, y, p = [215, 9, 16], 66, -8, 8.4
    VO = {5: ([-20, -185, 4], 300, 70, -11), 2: ([-116, 390, 5], 58, 65, -8), 3: ([150, 410, 5], 66, 112, -8), 4: ([292, 392, 5], 52, 100, -8), 7: ([-452, 108, 5], 82, 70, -10), 8: ([-295, 214, 6], 80, 78, -9), 9: ([8, 378, 5], 84, 112, -9), 10: ([270, 388, 5], 74, 118, -9), 13: ([95, 42, 9], 96, 128, -8), 14: ([-20, 298, 3], 62, 70, -10), 15: ([150, 405, 5], 82, 112, -8), 16: ([298, 299, 9], 78, 115, -8), 19: ([440, 34, 8], 112, 122, -9), 20: ([-120, 192, 5], 112, 42, -13), 21: ([-335, 402, 9], 122, 62, -9), 22: ([438, 426, 5], 74, 118, -8), 25: ([150, 20, 20], 130, 128, -7), 26: ([-290, 172, 8], 126, 55, -11), 27: ([-100, 402, 14], 122, 62, -8), 28: ([438, 424, 5], 78, 118, -7), 32: ([-245, 188, 7], 128, 58, -13), 33: ([-186, 384, 8], 76, 55, -9), 34: ([438, 424, 5], 78, 118, -7)}
    if VO.get(k): t, d, y, p = VO[k]
    q = unreal.PortView(); q.set_editor_property("target", V(t[0] * 100, -t[1] * 100, t[2] * 100)); q.set_editor_property("rotation", R(roll=0, pitch=p, yaw=-y)); q.set_editor_property("distance", d * 100.0); q.set_editor_property("sun", R(roll=0, pitch=-24, yaw=24) if k == 31 else R(roll=0, pitch=(-20, -30, -38, -40, -32, -29)[k // 6], yaw=(-62, -48, -36, -30, -42, -38)[k // 6])); vw.append(q)
st.set_editor_property("views", vw)
vs.get_variant(5).switch_on(); LES.save_current_level()
str(("actors", len(actors), "switched", len(sw), "movers", bool(mover), "visible path", VIS, "fails", len(fails), fails[:3], "variants", vs.get_num_variants()))
