"""Play the level and capture views. SHOTS = [(phase, area), ...] is prepended by run_play.py"""
import unreal, os, json, base64, glob, shutil
OUT = r"E:\port_demo\art\unreal_shots"; os.makedirs(OUT, exist_ok=True)
A, S = "EditorToolset.EditorAppToolset.", "SceneCaptureToolset.SceneCaptureToolset."
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if await call_tool(A + "IsPIERunning"): await call_tool(A + "StopPIE")
if "L_Port" not in unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name(): LES.load_level("/Game/Port/Maps/L_Port")
await call_tool(A + "StartPIE")
gw = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(gw, 0); info = []
BPC = unreal.EditorAssetLibrary.load_blueprint_class('/Game/Port/Blueprints/BP_PortMover')
mv = [a for a in unreal.GameplayStatics.get_all_actors_of_class(gw, unreal.StaticMeshActor) if 'PortMover' in a.get_class().get_name()]
await asyncio.sleep(SETTLE)
for p, k in SHOTS:
    pawn.call_method("SetPhase", (p,)); pawn.call_method("SetArea", (k,)); await asyncio.sleep(3.2)
    r = await call_tool(S + "CaptureGameViewport", world=gw, maxResolution=1600)
    info.append(str(r)[:300] if not info else "")
    for v in json.loads(json.dumps(r, default=str)).values() if isinstance(r, dict) else []:
        c = v if isinstance(v, dict) else {}
        d = c.get("data") or c.get("Data")
        if d: open(os.path.join(OUT, "p%d_a%d.png" % (p + 1, k)), "wb").write(base64.b64decode(d))
ft = []
for q in ((5, 0), (5, 1), (2, 1)):
    pawn.call_method('SetPhase', (q[0],)); pawn.call_method('SetArea', (q[1],)); await asyncio.sleep(2.5); t0 = unreal.GameplayStatics.get_real_time_seconds(gw); n0 = unreal.SystemLibrary.get_frame_count(); await asyncio.sleep(2.0); ft.append(round((unreal.SystemLibrary.get_frame_count() - n0) / max(.01, unreal.GameplayStatics.get_real_time_seconds(gw) - t0)))
vis = [a for a in mv if a.get_component_by_class(unreal.StaticMeshComponent).is_visible()]; b0 = [a.get_actor_location() for a in vis]; r0 = [a.get_actor_rotation().yaw for a in vis]
await asyncio.sleep(1.0)
moved = sum((a.get_actor_location() - l).length() > 1 or abs(a.get_actor_rotation().yaw - y) > .05 for a, l, y in zip(vis, b0, r0))
await call_tool(A + "StopPIE")
str((type(pawn).__name__, "movers", len(mv), "visible", len(vis), "moving", moved, 'fps overview/quay/piling', ft, info[0][:60]))
