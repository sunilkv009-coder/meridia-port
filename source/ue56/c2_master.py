"""Own master material for the generated models (flagged for Nanite + instancing) and light copies of the plants for the far hills."""
import unreal
EAL, MEL, AT = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
P, ST, TC, U = unreal.MaterialProperty, unreal.MaterialSamplerType, unreal.TextureCompressionSettings, unreal.MaterialUsage
SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); out = []; H = "/Game/Port/HQ"
mis = [o for o in (EAL.load_asset(a) for a in EAL.list_assets(H, recursive=True)) if isinstance(o, unreal.MaterialInstanceConstant)]
info = {}
for mi in mis:
    t = {}
    for n in MEL.get_texture_parameter_names(mi):
        s = str(n).lower(); r = "Normal" if "normal" in s else "MR" if s == "mr" or ("metallic" in s and "rough" in s) else "Base" if "basecolor" in s or "diffuse" in s or s == "base" else None
        x = MEL.get_material_instance_texture_parameter_value(mi, n)
        if r and x and x.get_path_name().startswith("/Game"): t[r] = x
    fold = mi.get_path_name().rsplit("/Materials/", 1)[0] + "/Textures"          # own folder wins, so a re-run can never lose a texture
    for q in (EAL.list_assets(fold) if EAL.does_directory_exist(fold) else []):
        x = EAL.load_asset(q); c = x.get_editor_property("compression_settings"); r = "Normal" if c == TC.TC_NORMALMAP else "MR" if c == TC.TC_MASKS else "Base"
        if r not in t or not t[r].get_path_name().startswith(fold): t[r] = x
    info[mi] = t
    for r, x in t.items():
        c, sr = dict(Normal=(TC.TC_NORMALMAP, False), MR=(TC.TC_MASKS, False), Base=(TC.TC_DEFAULT, True))[r]
        if x.get_editor_property("compression_settings") != c or x.get_editor_property("srgb") != sr: x.set_editor_property("compression_settings", c); x.set_editor_property("srgb", sr); EAL.save_loaded_asset(x)
out.append([(m.get_path_name().split("/")[4], sorted(t)) for m, t in info.items() if len(t) < 3])
full = next(t for t in info.values() if len(t) == 3)
p = "/Game/Port/Materials/M_HQ"; m = EAL.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset("M_HQ", "/Game/Port/Materials", unreal.Material, unreal.MaterialFactoryNew())
MEL.delete_all_material_expressions(m)
def N(c, x, y, **kw):
    e = MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), x, y)
    for k, v in kw.items(): e.set_editor_property(k, v)
    return e
C = MEL.connect_material_expressions
b = N("TextureSampleParameter2D", -900, -200, parameter_name="Base", texture=full["Base"]); mr = N("TextureSampleParameter2D", -900, 100, parameter_name="MR", texture=full["MR"], sampler_type=ST.SAMPLERTYPE_MASKS); nm = N("TextureSampleParameter2D", -900, 400, parameter_name="Normal", texture=full["Normal"], sampler_type=ST.SAMPLERTYPE_NORMAL)
k = N("ComponentMask", -650, -200, r=True, g=True, b=True, a=False); C(b, "RGB", k, "")
cu = N("Custom", -400, -200, code="float3 v=lerp(float3(.70,.80,.62),float3(1.35,1.18,.82),R); return saturate(lerp(dot(B,float3(.3,.59,.11)).xxx,B,Sat)*lerp(1,v,Vary)*Bright);", output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3)
src = [("B", k), ("R", N("PerInstanceRandom", -650, -60)), ("Vary", N("ScalarParameter", -650, 0, parameter_name="Vary", default_value=0.0)), ("Bright", N("ScalarParameter", -650, 60, parameter_name="Bright", default_value=1.0)), ("Sat", N("ScalarParameter", -650, 120, parameter_name="Sat", default_value=1.0))]; ii = []
for n, _ in src: i = unreal.CustomInput(); i.set_editor_property("input_name", n); ii.append(i)
cu.set_editor_property("inputs", ii)
for n, s in src: C(s, "", cu, n)
MEL.connect_material_property(cu, "", P.MP_BASE_COLOR); MEL.connect_material_property(mr, "G", P.MP_ROUGHNESS); MEL.connect_material_property(mr, "B", P.MP_METALLIC); MEL.connect_material_property(nm, "RGB", P.MP_NORMAL)
for u in (U.MATUSAGE_NANITE, U.MATUSAGE_INSTANCED_STATIC_MESHES): MEL.set_material_usage(m, u)
MEL.recompile_material(m); EAL.save_loaded_asset(m, False)
for mi, t in info.items():
    MEL.set_material_instance_parent(mi, m); q = mi.get_path_name()
    for r in ("Base", "MR", "Normal"): MEL.set_material_instance_texture_parameter_value(mi, r, t.get(r) or EAL.load_asset(dict(Normal="/Game/Port/Textures/T_paint_N", MR="/Game/Port/Textures/T_paint_R", Base="/Game/Port/Textures/T_paint_D")[r]))
    if any(z in q for z in ("PalmTree", "BroadleafTree", "Bush")): MEL.set_material_instance_scalar_parameter_value(mi, "Vary", .8); MEL.set_material_instance_scalar_parameter_value(mi, "Bright", 1.12); MEL.set_material_instance_scalar_parameter_value(mi, "Sat", .74)
    if "ContainerTruck" in q: MEL.set_material_instance_scalar_parameter_value(mi, "Sat", .5); MEL.set_material_instance_scalar_parameter_value(mi, "Bright", .85)
    MEL.update_material_instance(mi); EAL.save_loaded_asset(mi, False)
for n, keep in (("BroadleafTree", .025), ("Bush", .05), ("PalmTree", .1)):
    s = next(a for a in EAL.list_assets(H + "/SM_" + n, recursive=True) if a.endswith(".SM_" + n)); d = H + "/Far/SM_" + n + "_Far"
    f = EAL.load_asset(d) if EAL.does_asset_exist(d) else EAL.duplicate_asset(s.split(".")[0], d)
    z = SMS.get_nanite_settings(f); z.set_editor_property("keep_percent_triangles", keep); z.set_editor_property("fallback_percent_triangles", .5); SMS.set_nanite_settings(f, z, True); EAL.save_loaded_asset(f, False); out.append((n, "far tris", f.get_num_triangles(0)))
str((len(mis), out))
