import unreal
A = "EditorToolset.EditorAppToolset."; await call_tool(A + "StartPIE")
gw = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); p = unreal.GameplayStatics.get_player_pawn(gw, 0); G = p.get_editor_property; res = []
async def key(*ks, dur=0.0):
    await call_tool("InputToolset.InputToolset.ApplyInput", request={"entries": [{"key": {"keyName": k}, "value": {"x": v, "y": 0, "z": 0}} for k, v in ks], "durationSeconds": dur}); await asyncio.sleep(.25)
for i, k in enumerate("One Two Three Four Five Six".split()): await key((k, 1)); res.append((k, G("Phase") == i))
await key(("Left", 1)); res.append(("Left", G("Phase") == 4)); await key(("Right", 1)); res.append(("Right", G("Phase") == 5))
d = G("TDist"); await key(("MouseScrollUp", 1)); res.append(("wheel in", G("TDist") < d)); d = G("TDist"); await key(("MouseScrollDown", 1)); res.append(("wheel out", G("TDist") > d))
y = G("TRot").yaw; await key(("RightMouseButton", 1), ("MouseX", 4), dur=.4); res.append(("right-drag orbit", round(G("TRot").yaw - y, 1)))
y = G("TRot").yaw; await key(("MouseX", 4), dur=.3); res.append(("no orbit without button", round(G("TRot").yaw - y, 1)))
await call_tool(A + "StopPIE")
str(res)
