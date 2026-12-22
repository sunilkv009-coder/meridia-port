"""Import the close-up kit, its container paint shader and materials. Folder /Game/Port/Hero."""
import unreal, json, os, glob
ART = r"E:\port_demo\art"; LAY = json.load(open(ART + r"\layout.json")); LAY["materials"].update(Blind=(.42, .42, .39, .6, 0), Timber=(.33, .21, .10, .85, 0), Net=(.04, .16, .07, .8, 0)); BND = json.load(open(ART + r"\bounds_hero.json")); H = "/Game/Port/Hero"; M = "/Game/Port/Materials"; TP = "/Game/Port/Textures"
EAL, MEL, AT = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools(); P, ST, U = unreal.MaterialProperty, unreal.MaterialSamplerType, unreal.MaterialUsage
SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); bad = []; tris = {}
tasks = []
for f in sorted(glob.glob(ART + r"\models_hero\*.fbx")):
    ui = unreal.FbxImportUI(); ui.import_mesh, ui.import_materials, ui.import_textures, ui.import_as_skeletal = True, False, False, False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH; d = ui.static_mesh_import_data
    d.set_editor_property('vertex_color_import_option', unreal.VertexColorImportOption.REPLACE); d.set_editor_property('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS); d.combine_meshes, d.auto_generate_collision, d.generate_lightmap_u_vs = True, False, False
    t = unreal.AssetImportTask(); t.filename, t.destination_path, t.automated, t.replace_existing, t.save, t.options = f, H, True, True, True, ui; tasks.append(t)
t = unreal.AssetImportTask(); t.filename, t.destination_path, t.automated, t.replace_existing, t.save = ART + r"\textures\T_livery.png", TP, True, True, True; tasks.append(t); AT.import_asset_tasks(tasks)
lv = EAL.load_asset(TP + "/T_livery"); lv.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_GRAYSCALE); lv.set_editor_property("srgb", False); EAL.save_loaded_asset(lv)
# ---- container paint
p = M + "/M_Container"; m = EAL.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset("M_Container", M, unreal.Material, unreal.MaterialFactoryNew()); MEL.delete_all_material_expressions(m); C = MEL.connect_material_expressions
def N(c, x, y, **kw):
    e = MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), x, y); [e.set_editor_property(k, v) for k, v in kw.items()]; return e
F1, F2, F3 = [getattr(unreal.CustomMaterialOutputType, "CMOT_FLOAT%d" % i) for i in (1, 2, 3)]
def cust(n, code, ins, x, y, t):
    e = N("Custom", x, y, code=code, description=n, output_type=t); ii = []
    for a, _ in ins: i = unreal.CustomInput(); i.set_editor_property("input_name", a); ii.append(i)
    e.set_editor_property("inputs", ii); [C(s, "", e, a) for a, s in ins]; return e
def rgb(e, y): k = N("ComponentMask", -900, y, r=True, g=True, b=True, a=False); C(e, "RGB", k, ""); return k
R, L, NV, U1 = N("PerInstanceRandom", -2000, 0), N("LocalPosition", -2000, 100), N("VertexNormalWS", -2000, 200), N("TextureCoordinate", -2000, 300, coordinate_index=1); LN = N("Transform", -1800, 200, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL); C(NV, "", LN, "")
b = [("R", R), ("L", L), ("N", LN)]
S = lambda t, u, y, **k: (lambda e: (C(u, "", e, "UVs"), e)[1])(N("TextureSample", -1200, y, texture=EAL.load_asset(TP + "/" + t), **k))
W = "float2 h=(abs(N.z)>.6)?L.xy:((abs(N.x)>.7)?L.yz:L.xz); float o=frac(R*57.31)*37; "
liv = S("T_livery", cust("livery uv", "float id=floor(min(R,.9999)*8); return float2(U.x,(id+clamp(U.y,.004,.996))/8);", [("R", R), ("U", U1)], -1500, 0, F2), 0, sampler_type=ST.SAMPLERTYPE_LINEAR_GRAYSCALE)
B1 = S("T_grunge_D", cust("blotch", W + "return h/430+o;", b, -1500, 200, F2), 200); S1 = S("T_runs_D", cust("streak", W + "return float2(h.x/260,h.y/1100)+o;", b, -1500, 400, F2), 400); G1 = S("T_chips_D", cust("chips", W + "return h/115+o*3;", b, -1500, 600, F2), 600)
ins = b + [("A", N("ComponentMask", -900, 0, r=True, g=False, b=False, a=False)), ("B1", rgb(B1, 200)), ("S1", rgb(S1, 400)), ("G1", rgb(G1, 600))]; C(liv, "R", ins[3][1], "")
K = """float f=frac(min(R,.9999)*8); int id=(int)floor(min(R,.9999)*8); float age=frac(R*913.7); age*=age; float b=B1.g*4-1, s=S1.g*4-1, g=G1.g*4-1; float z=L.z; float side=1-smoothstep(.5,.8,abs(N.z)); float top=smoothstep(.5,.8,N.z);
float edge=max(smoothstep(238,256,z),smoothstep(26,4,z)); edge=max(edge,smoothstep(592,608,abs(L.x))*side); float rust=smoothstep(.62,1.0,g*.75+b*.55+edge*.42+age*.62-.34+s*edge*.35); rust=max(rust,top*smoothstep(.55,1.0,b+g*.5+age*.8-.15)*.8); float run=side*smoothstep(.25,.9,s*1.2+age*.5-.1)*smoothstep(120,255,z)*(.35+age*.6);"""
col = cust("paint", K + """float3 pal[8]={float3(.020,.060,.165),float3(.205,.022,.026),float3(.018,.135,.120),float3(.420,.125,.018),float3(.500,.505,.480),float3(.155,.048,.026),float3(.135,.150,.160),float3(.035,.095,.045)}; float3 c=pal[id]; if(f>.72 && id!=4) c=lerp(c,dot(c,.333)*float3(1.35,.8,.62),.55);
c*=lerp(.80,1.25,frac(R*211.3)); c=lerp(c,dot(c,.34)*.8+c*.45+.03,age*.62*(.6+.4*top)); c*=1+.22*b; float3 ink=(id==4)?float3(.02,.05,.16):float3(.72,.72,.69); float a=A*saturate(1.25-age*.45-smoothstep(.3,.9,g)*.8); c=lerp(c,ink,a*.93);
c=lerp(c,float3(.20,.085,.035),run*.55); c*=1-side*.45*smoothstep(55,0,z)*saturate(.6+b); c=lerp(c,float3(.115,.098,.075),top*(.16+.26*saturate(b+.1))); c=lerp(c,lerp(float3(.16,.058,.022),float3(.055,.022,.012),saturate(g+.4)),rust); return saturate(c);""", ins, -500, 0, F3)
MEL.connect_material_property(col, "", P.MP_BASE_COLOR); MEL.connect_material_property(cust("rough", K + "return saturate(lerp(.42+.25*age+.12*b+.12*run+top*.1,.93,rust));", ins, -500, 300, F1), "", P.MP_ROUGHNESS); MEL.connect_material_property(N("Constant", -500, 500, r=.42), "", P.MP_SPECULAR)
for u in (U.MATUSAGE_NANITE, U.MATUSAGE_INSTANCED_STATIC_MESHES): MEL.set_material_usage(m, u)
MEL.recompile_material(m); EAL.save_loaded_asset(m, False)
for n, (lo, hi) in BND.items():
    me = EAL.load_asset(H + "/SM_" + n); s = SMS.get_nanite_settings(me); s.set_editor_property("enabled", True); s.set_editor_property("fallback_percent_triangles", .12 if n != "Container" else .25); s.set_editor_property("position_precision", 4); SMS.set_nanite_settings(me, s, True)
    for i, q in enumerate(me.get_editor_property("static_materials")):
        slot = str(q.get_editor_property("material_slot_name")).split(".")[0]; mt = m if n == "Container" and slot == "BoxRed" else EAL.load_asset(M + "/MI_" + slot) if slot in LAY["materials"] else None
        me.set_material(i, mt) if mt else bad.append((n, slot))
    bb = me.get_bounding_box(); want = (lo[0] * 100, -hi[1] * 100, lo[2] * 100, hi[0] * 100, -lo[1] * 100, hi[2] * 100); got = (bb.min.x, bb.min.y, bb.min.z, bb.max.x, bb.max.y, bb.max.z)
    if max(abs(a - c) for a, c in zip(want, got)) > max(6, .002 * max(map(abs, want))): bad.append((n, [round(v) for v in want], [round(v) for v in got]))
    tris[n] = (me.get_num_triangles(0), len(me.get_editor_property("static_materials"))); EAL.save_loaded_asset(me, False)
str((tris, "problems", bad))
