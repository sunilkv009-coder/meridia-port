"""Hover highlight: a blue-white outline around whatever is drawn into custom depth. Used by APortRig only while something is highlighted."""
import unreal
EAL, MEL = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary; p = "/Game/Port/Materials/M_Outline"
m = EAL.load_asset(p) if EAL.does_asset_exist(p) else unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Outline", "/Game/Port/Materials", unreal.Material, unreal.MaterialFactoryNew())
MEL.delete_all_material_expressions(m); m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS); m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_DOF)
def N(c, x, y, **kw):
    e = MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), x, y); [e.set_editor_property(k, v) for k, v in kw.items()]; return e
sc = N("SceneTexture", -900, 0, scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0); cd = N("SceneTexture", -900, 250, scene_texture_id=unreal.SceneTextureId.PPI_CUSTOM_DEPTH); ea = N("EyeAdaptation", -900, 500)
c = N("Custom", -400, 0, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description="outline", code="""float2 uv=GetDefaultSceneTextureUV(Parameters,13); float2 px=View.BufferSizeAndInvSize.zw; float in0=step(CD.r,1e6); float ring=0, glow=0;
[unroll] for(int i=0;i<12;i++){ float a=i*.5236; float2 d=float2(cos(a),sin(a))*px; ring=max(ring,step(SceneTextureLookup(uv+d*2.0,13,false).r,1e6)); glow+=step(SceneTextureLookup(uv+d*5.0,13,false).r,1e6)/12; }
float3 k=1/max(EA,1e-4); float3 col=S.rgb; col=lerp(col,float3(.10,.34,1.0)*k*.55,in0*.16); col=lerp(col,float3(.08,.30,1.0)*k*.8,(1-in0)*glow*.75); col=lerp(col,float3(.80,.92,1.0)*k*1.5,(1-in0)*ring); return col;""")
ii = []
for n in ("S", "CD", "EA"): i = unreal.CustomInput(); i.set_editor_property("input_name", n); ii.append(i)
c.set_editor_property("inputs", ii); C = MEL.connect_material_expressions
r = [C(sc, "Color", c, "S"), C(cd, "Color", c, "CD"), C(ea, "", c, "EA"), MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)]
MEL.recompile_material(m); EAL.save_loaded_asset(m, False); str((r, m.get_editor_property("blendable_location")))
