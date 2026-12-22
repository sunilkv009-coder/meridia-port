import unreal
EAL = unreal.EditorAssetLibrary; RIG = "/Game/Port/Blueprints/BP_PortRig"
cdo = unreal.get_default_object(EAL.load_blueprint_class(RIG)); L, D, R = [list(cdo.get_editor_property(n)) for n in ("AreaLoc", "AreaDist", "AreaRot")]
for p in range(6): L[p * 6] = unreal.Vector(17000, -3000, 0); D[p * 6] = 105000.0; R[p * 6] = unreal.Rotator(roll=0, pitch=-23, yaw=-103)
cdo.set_editor_property("AreaLoc", L); cdo.set_editor_property("AreaDist", D); cdo.set_editor_property("AreaRot", R); EAL.save_loaded_asset(EAL.load_asset(RIG))
A = "EditorToolset.EditorAppToolset."; await call_tool(A + "StartPIE")
gw = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); p = unreal.GameplayStatics.get_player_pawn(gw, 0); ui = p.get_editor_property("UI"); g = lambda: (p.get_editor_property("Phase"), p.get_editor_property("Area")); res = [("start", g())]; ok = []
for i in range(6): ui.get_editor_property("PhaseBtn_%d" % i).on_clicked.broadcast(); await asyncio.sleep(.2); ok.append(g()[0] == i)
for i in range(6): ui.get_editor_property("AreaBtn_%d" % i).on_clicked.broadcast(); await asyncio.sleep(.2); ok.append(g()[1] == i)
res.append(("buttons ok", sum(ok), "of 12")); sch = str(await call_tool("editor_toolset.toolsets.python_scripting.PythonScriptingTools.get_symbol", name="InputToolset.InputToolset.ApplyInput"))[:2600]
await call_tool(A + "StopPIE")
str(res) + "\n" + sch
