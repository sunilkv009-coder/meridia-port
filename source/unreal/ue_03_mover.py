"""Stage 3 (run before level): BP_PortMover, one actor for routes, slewing and sliding."""
import unreal
EAL, BEL = unreal.EditorAssetLibrary, unreal.BlueprintEditorLibrary
P = "/Game/Port/Blueprints/BP_PortMover"
if not EAL.does_asset_exist(P):
    f = unreal.BlueprintFactory(); f.set_editor_property("parent_class", unreal.StaticMeshActor)
    bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset("BP_PortMover", "/Game/Port/Blueprints", unreal.Blueprint, f)
else: bp = EAL.load_asset(P)
vec = BEL.get_struct_type(unreal.Vector.static_struct()); rot = BEL.get_struct_type(unreal.Rotator.static_struct())
flt = BEL.get_basic_type_by_name("real"); integer = BEL.get_basic_type_by_name("int")
for n, t in dict(Kind=integer, Period=flt, Offset=flt, Amp=vec, Points=BEL.get_array_type(vec), Cum=BEL.get_array_type(flt), Dist=flt, Wave=flt, BaseLoc=vec, BaseRot=rot).items():
    BEL.add_member_variable(bp, n, t); BEL.set_blueprint_variable_instance_editable(bp, n, True)
BEL.compile_blueprint(bp)
refs = {}
for q in ("Get (a copy)", "Array Get", "LastIndex", "Last Index", "GetGameTimeInSeconds", "Fraction", "VLerp", "RInterpTo", "MakeRotFromX", "SetActorRelativeLocation", "SetActorRelativeRotation", "RelativeTransform", "IsVisible", "StaticMeshComponent", "SetActorTickEnabled", "SetActorLocationAndRotation"):
    refs[q] = str(await call_tool("BlueprintToolsets.BlueprintDslToolset.FindNodeReferences", assetPath=P + ".BP_PortMover", query=q))[:900]
await call_tool("EditorToolset.AssetToolset.SaveAsset", assetPath=P) if False else EAL.save_loaded_asset(bp)
"\n".join("## %s\n%s" % kv for kv in refs.items())
