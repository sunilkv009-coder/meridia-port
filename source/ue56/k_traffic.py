"""Puts the vehicle routes of traffic.json on the movers: clear of buildings and of each other, rounded bends, realistic speeds, trucks wait for the train."""
import unreal, json, math
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); LES.load_level("/Game/Port/Maps/L_Port"); V = unreal.Vector
T = json.load(open(r"E:\port_demo\source\ue56\traffic.json")); GR = json.load(open(r"E:\port_demo\art\ground.json"))
A = {a.get_actor_label(): a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()}
def ground(ph, x, y):
    fx, fy = (x - GR["x0"]) / GR["s"], (y - GR["y0"]) / GR["s"]; i, j = int(fx), int(fy)
    if not (0 <= i < GR["nx"] - 1 and 0 <= j < GR["ny"] - 1): return 4.05
    H = GR["z"][str(ph)]; u, v = fx - i, fy - j; a = [H[j][i], H[j][i + 1], H[j + 1][i], H[j + 1][i + 1]]
    return 4.05 if min(a) < 2 else (a[0] * (1 - u) + a[1] * u) * (1 - v) + (a[2] * (1 - u) + a[3] * u) * v
EARLY = json.load(open(r"E:\port_demo\source\ue56\traffic_phase.json")); n = 0; miss = []
z = T["zone"]; box = unreal.Box(V(z[0] * 100, -z[3] * 100, 0), V(z[2] * 100, -z[1] * 100, 2000))
for r in T["routes"]:
    for k, i in enumerate(r["ids"]):
        a = A.get(i)
        if not a: miss.append(i); continue
        if "pts" in r:
            z0 = a.get_actor_location().z / 100; ph = EARLY.get(i)
            if ph: h = [ground(ph, x, y) - .05 for x, y in r["pts"]]; m = len(h) - 1; h = [sum(h[(q + o) % m] for o in range(-2, 3)) / 5 for q in range(m)]; h.append(h[0])   # gentle over bumps
            else: h = [z0] * len(r["pts"])
            pts = [V(x * 100, -y * 100, q * 100) for (x, y), q in zip(r["pts"], h)]
            a.set_editor_property("points", pts); a.set_editor_property("offset", k / len(r["ids"]) + r["shift"]); a.set_actor_location(pts[0], False, False)
        else: pts = a.get_editor_property("points")
        a.set_editor_property("period", sum(math.hypot(q.x - p.x, q.y - p.y) for p, q in zip(pts, pts[1:])) / 100 / r["speed"])
        a.set_editor_property("crossings", [box] if r.get("crossing") else []); n += 1
tr = [a for k, a in A.items() if isinstance(a, unreal.PortMover) and k.startswith(("Locomotive", "RailWagon"))]
for a in tr: a.set_editor_property("train", True)
for i, (x, y) in T["move"].items(): p = A[i].get_actor_location(); A[i].set_actor_location(V(x * 100, -y * 100, p.z), False, False)
LES.save_current_level(); str((n, "movers", len(tr), "train", miss))
