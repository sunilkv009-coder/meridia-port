"""Close-up audit: custom camera views (phase, target m, distance m, yaw, pitch in Blender axes)."""
import unreal, os, base64
OUT = r"E:\port_demo\art\closeups"; os.makedirs(OUT, exist_ok=True)
V = {"sts": (5, (90, 20, 25), 75, 130, -8), "ship": (5, (215, -20, 26), 70, 115, -10), "boxes": (5, (0, 164, 6), 42, 60, -12), "rtg": (5, (-440, 120, 9), 45, 55, -8),
     "shed": (5, (-310, 385, 7), 50, 75, -10), "office": (5, (-60, 402, 18), 65, 70, -8), "quay": (4, (150, 8, 4), 38, 130, -14), "piling": (2, (150, 48, 12), 45, 125, -8),
     "excav": (1, (-300, 200, 4), 20, 70, -14), "dredger": (0, (-60, -150, 6), 90, 100, -10), "camp": (0, (180, 420, 6), 40, 112, -12), "town": (4, (1450, 640, 20), 140, 60, -16)}
A, S = "EditorToolset.EditorAppToolset.", "SceneCaptureToolset.SceneCaptureToolset."
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
if await call_tool(A + "IsPIERunning"): await call_tool(A + "StopPIE")
if "L_Port" not in UES.get_editor_world().get_name(): LES.load_level("/Game/Port/Maps/L_Port")
cdo = unreal.get_default_object(unreal.EditorAssetLibrary.load_blueprint_class("/Game/Port/Blueprints/BP_PortRig")); K = ("AreaLoc", "AreaRot", "AreaDist"); keep = [list(cdo.get_editor_property(k)) for k in K]; cur = [list(x) for x in keep]; used = {}; plan = []
for n, (ph, t, d, y, pi) in V.items():
    a = used.get(ph, 0); used[ph] = a + 1; plan.append((n, ph, a)); j = ph * 6 + a
    cur[0][j] = unreal.Vector(t[0] * 100, -t[1] * 100, t[2] * 100); cur[1][j] = unreal.Rotator(roll=0, pitch=pi, yaw=-y); cur[2][j] = d * 100.0
try:
    for k, v in zip(K, cur): cdo.set_editor_property(k, v)
    await call_tool(A + "StartPIE"); gw = UES.get_game_world(); p = unreal.GameplayStatics.get_player_pawn(gw, 0); await asyncio.sleep(12)
    p.get_editor_property("UI").set_visibility(unreal.SlateVisibility.HIDDEN); done = []
    for n, ph, a in plan:
        p.call_method("SetPhase", (ph,)); p.call_method("SetArea", (a,)); await asyncio.sleep(4.5)
        r = await call_tool(S + "CaptureGameViewport", world=gw, maxResolution=1600); open(os.path.join(OUT, n + ".png"), "wb").write(base64.b64decode(r["image"]["data"])); done.append(n)
    await call_tool(A + "StopPIE")
finally:
    for k, v in zip(K, keep): cdo.set_editor_property(k, v)
str(done)
