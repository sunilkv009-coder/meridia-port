"""Remove meshes, materials and textures nothing in the map uses any more. Only looks inside /Game/Port."""
import unreal
EAL = unreal.EditorAssetLibrary; REG = unreal.AssetRegistryHelpers.get_asset_registry(); unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/Port/Maps/L_Port"); gone = []; opt = unreal.AssetRegistryDependencyOptions(True, True, False, False, False)
REG.scan_paths_synchronous(["/Game/Port"], True); keep = {"/Game/Port/Maps/L_Port", "/Game/Port/LVS_Port"}; todo = list(keep)
while todo:
    for d in REG.get_dependencies(todo.pop(), opt) or []:
        d = str(d)
        if d.startswith("/Game/") and d not in keep: keep.add(d); todo.append(d)
for a in EAL.list_assets("/Game/Port", recursive=True):
    p = a.split(".")[0]
    if p not in keep and not p.startswith("/Game/Port/Materials/"): gone.append(p)
ok = len(keep) > 60
if ok: [EAL.delete_asset(p) for p in gone]
str(("kept", len(keep), "deleted" if ok else "NOT deleted", len(gone), [g.split("/")[-1] for g in gone]))
