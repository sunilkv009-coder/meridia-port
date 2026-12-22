"""Stage 1: import the kit and build materials. Runs inside the Unreal editor."""
import unreal, json, os, glob
ART = r"E:\port_demo\art"
LAY = json.load(open(os.path.join(ART, "layout.json")))
BND = json.load(open(os.path.join(ART, "bounds.json")))
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
MESH, MAT = "/Game/Port/Meshes", "/Game/Port/Materials"

# ---- meshes
ONLY = globals().get("ONLY")
tasks = []
for f in sorted(glob.glob(os.path.join(ART, "models", "*.fbx"))):
    if ONLY and os.path.basename(f)[3:-4] not in ONLY: continue
    ui = unreal.FbxImportUI()
    ui.import_mesh, ui.import_materials, ui.import_textures, ui.import_as_skeletal = True, False, False, False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    d = ui.static_mesh_import_data
    d.set_editor_property('vertex_color_import_option', unreal.VertexColorImportOption.REPLACE)
    d.combine_meshes, d.auto_generate_collision, d.generate_lightmap_u_vs = True, False, False
    t = unreal.AssetImportTask()
    t.filename, t.destination_path = f, MESH
    t.automated, t.replace_existing, t.save, t.options = True, True, True, ui
    tasks.append(t)
for i in range(0, len(tasks), 6):
    AT.import_asset_tasks(tasks[i:i + 6])
    await asyncio.sleep(0)

SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); bad = []; nan = 0
for n, (lo, hi) in BND.items():
    if ONLY and n not in ONLY: continue
    m = EAL.load_asset("%s/SM_%s" % (MESH, n))
    if not isinstance(m, unreal.StaticMesh): bad.append((n, "missing")); continue
    s = SMS.get_nanite_settings(m)
    if n != "Sea": s.set_editor_property("enabled", True); s.set_editor_property("fallback_percent_triangles", .3); SMS.set_nanite_settings(m, s, True); nan += 1
    b = m.get_bounding_box(); want = (lo[0] * 100, -hi[1] * 100, lo[2] * 100, hi[0] * 100, -lo[1] * 100, hi[2] * 100); got = (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)
    if max(abs(a - c) for a, c in zip(want, got)) > max(5, .002 * max(map(abs, want))): bad.append((n, [round(v) for v in want], [round(v) for v in got]))
    EAL.save_loaded_asset(m)
    if nan % 8 == 0: await asyncio.sleep(0)
str(("meshes", len(BND), "nanite", nan, "problems", bad[:6]))
