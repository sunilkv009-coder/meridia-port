"""Terrain blend material, Nanite, physical sun, clouds, forest. Run after import + materials + level."""
import unreal, json, os, math
LAY = json.load(open(r"E:\port_demo\art\layout.json"))
EAL, MEL, AT = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); P = unreal.MaterialProperty; M = "/Game/Port/Materials"
tex = lambda n: EAL.load_asset("/Game/Port/Textures/T_" + n); C = MEL.connect_material_expressions; ST = unreal.MaterialSamplerType
m = EAL.load_asset(M + "/M_Terrain") if EAL.does_asset_exist(M + "/M_Terrain") else AT.create_asset("M_Terrain", M, unreal.Material, unreal.MaterialFactoryNew())
MEL.delete_all_material_expressions(m)
def N(c, x, y, **kw):
    e = MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), x, y)
    for k, v in kw.items(): e.set_editor_property(k, v)
    return e
wp = N("WorldPosition", -2200, 0); nv = N("VertexNormalWS", -2200, 400)
def cust(name, code, inputs, x, y, t):
    e = N("Custom", x, y, code=code, description=name, output_type=t); ii = []
    for n, _ in inputs: i = unreal.CustomInput(); i.set_editor_property("input_name", n); ii.append(i)
    e.set_editor_property("inputs", ii)
    for n, s in inputs: C(s, "", e, n)
    return e
F2, F3, F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT2, unreal.CustomMaterialOutputType.CMOT_FLOAT3, unreal.CustomMaterialOutputType.CMOT_FLOAT1
def uv(scale, y): return cust("uv%g" % scale, "return P.xy/%g;" % (scale * 100), [("P", wp)], -1900, y, F2)
def smp(t, u, x, y, normal=False): e = N("TextureSample", x, y, texture=tex(t)); normal and e.set_editor_property("sampler_type", ST.SAMPLERTYPE_NORMAL); C(u, "", e, "UVs"); return e
u_s, u_g, u_m, u_l = uv(9, 0), uv(14, 200), uv(160, 400), uv(610, 600)
u_r = cust("cliff", "float3 a=abs(N); return (a.x>a.y ? P.yz : P.xz)/2200.0;", [("P", wp), ("N", nv)], -1900, 800, F2)
S, G, R, GM, GL = smp("sand_D", u_s, -1500, 0), smp("grass_D", u_g, -1500, 250), smp("rock_D", u_r, -1500, 500), smp("grass_D", u_m, -1500, 750), smp("rock_D", u_l, -1500, 1000)
def rgb(e): k = N("ComponentMask", -1250, 0, r=True, g=True, b=True, a=False); C(e, "RGB", k, ""); return k
ins = [("P", wp), ("N", nv), ("S", rgb(S)), ("G", rgb(G)), ("R", rgb(R)), ("GM", rgb(GM)), ("GL", rgb(GL)), ("GO", N("ScalarParameter", -1250, 900, parameter_name="GrassOn", default_value=1.0))]
W = """float h=P.z*0.01; float v=GL.g*4-1; float dummy=0; float gr=GO*smoothstep(4.6,8.5,h+v*1.6); float sl=smoothstep(.80,.62,N.z+(GM.g*4-1)*.10); float pk=smoothstep(210,300,h+v*30)*.75; float rk=saturate(max(sl,pk));"""
col = cust("blend", W + """float3 sand=float3(.47,.385,.27)*lerp(1,S*4,.8)*lerp(float3(.42,.38,.34),1,smoothstep(.1,2.2,h)); float3 grA=float3(.045,.085,.022), grB=float3(.11,.12,.040); float3 grass=lerp(grA,grB,saturate(GM.g*4-.45+v*.4))*lerp(1,G*4,.75); float3 rock=float3(.20,.18,.155)*lerp(1,R*4,.85)*lerp(.8,1.2,GL.g*2); float2 m2=P.xy*0.01; float wob=(GM.g*4-1)*9; float site=max(1-GO, step(abs(m2.x),620)*step(abs(-m2.y-430),75)); float dens=saturate(v*2.2+.45);
float q1=abs(frac((m2.y+wob+3*sin(m2.x*.021))/17)-.5)*17; float q2=abs(frac((m2.x+wob*1.3+5*sin(m2.y*.03))/41)-.5)*41; float tk=max(smoothstep(.62,.38,abs(q1-1.15)),smoothstep(.62,.38,abs(q2-1.15)));
float mac=0; [unroll] for(int o=0;o<4;o++){ float2 q0=P.xy/(6200.0/(1<<o))+o*5.7; float2 i0=floor(q0); float2 f0=frac(q0); f0=f0*f0*(3-2*f0); float4 hh=frac(sin(float4(dot(i0,float2(12.99,78.23)),dot(i0+float2(1,0),float2(12.99,78.23)),dot(i0+float2(0,1),float2(12.99,78.23)),dot(i0+1,float2(12.99,78.23))))*43758.5453); mac+=(lerp(lerp(hh.x,hh.y,f0.x),lerp(hh.z,hh.w,f0.x),f0.y)*2-1)/(1<<o); } float2 mm=P.xy*.01; float zone=max(1-GO, step(abs(mm.x),620)*step(abs(-mm.y-430),75))*step(.97,N.z); float damp=zone*smoothstep(-.15,.75,mac); float pool=zone*smoothstep(.98,1.16,mac+(S.g*4-1)*.10); float tread=.72+.28*step(.5,frac((m2.x+m2.y*.31)*2.6)); sand*=lerp(1,.64,damp); sand*=1-.45*pool; sand*=1-site*dens*tk*tread*.62*lerp(.6,1.3,saturate(S.g*3)); sand=lerp(sand,float3(.30,.215,.125),site*.45*saturate(GL.r*5-1.15)); return lerp(lerp(sand,grass,gr),rock,rk);""", ins, -900, 200, F3)
MEL.connect_material_property(col, "", P.MP_BASE_COLOR); MEL.connect_material_property(cust("rough", "float mac=0; [unroll] for(int o=0;o<4;o++){ float2 q0=P.xy/(6200.0/(1<<o))+o*5.7; float2 i0=floor(q0); float2 f0=frac(q0); f0=f0*f0*(3-2*f0); float4 hh=frac(sin(float4(dot(i0,float2(12.99,78.23)),dot(i0+float2(1,0),float2(12.99,78.23)),dot(i0+float2(0,1),float2(12.99,78.23)),dot(i0+1,float2(12.99,78.23))))*43758.5453); mac+=(lerp(lerp(hh.x,hh.y,f0.x),lerp(hh.z,hh.w,f0.x),f0.y)*2-1)/(1<<o); } float2 mm=P.xy*.01; float zone=max(1-GO, step(abs(mm.x),620)*step(abs(-mm.y-430),75))*step(.97,N.z); float damp=zone*smoothstep(-.15,.75,mac); float pool=zone*smoothstep(.98,1.16,mac+(S.g*4-1)*.10); return lerp(lerp(.94,.62,damp),.05,pool);", ins, -900, 420, F1), "", P.MP_ROUGHNESS); MEL.connect_material_property(N("Constant", -600, 460, r=.25), "", P.MP_SPECULAR)
nm = smp("grass_N", u_g, -900, 600, True); MEL.connect_material_property(nm, "RGB", P.MP_NORMAL)
MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NANITE); MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES); MEL.recompile_material(m); EAL.save_loaded_asset(m)
fi = EAL.load_asset(M + "/MI_Fill"); MEL.set_material_instance_parent(fi, m); MEL.set_material_instance_scalar_parameter_value(fi, "GrassOn", 0.0); MEL.update_material_instance(fi); EAL.save_loaded_asset(fi)
for nme, mt in (("Coast", m), ("Fill_Partial", fi), ("Fill_Full", fi)): c = EAL.load_asset("/Game/Port/Meshes/SM_" + nme); c.set_material(0, mt); EAL.save_loaded_asset(c)
# foliage
W_ = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); made = {}
for a in EAS.get_all_level_actors():
    if isinstance(a, unreal.InstancedFoliageActor): EAS.destroy_actor(a)
SC = {}
for k, pts in LAY["scatter"].items(): lim = 760; SC[k] = [q for q in pts if q[1] < lim]; SC[k + "_Far"] = [q for q in pts if q[1] >= lim]
for k, pts in SC.items():
    if not pts: continue
    mp = "/Game/Port/HQ/SM_" + k; mesh = next((EAL.load_asset(x) for x in (EAL.list_assets("/Game/Port/HQ") if EAL.does_directory_exist("/Game/Port/HQ") else []) if x.split("/")[-1].split(".")[0] == "SM_" + k and isinstance(EAL.load_asset(x), unreal.StaticMesh)), None)
    if not mesh: made[k] = "no mesh yet"; continue
    ft = "/Game/Port/HQ/FT_" + k; f = EAL.load_asset(ft) if EAL.does_asset_exist(ft) else AT.create_asset("FT_" + k, "/Game/Port/HQ", unreal.FoliageType_InstancedStaticMesh, unreal.FoliageType_InstancedStaticMeshFactory())
    f.set_editor_property("mesh", mesh); f.set_editor_property("mobility", unreal.ComponentMobility.STATIC); f.set_editor_property("collision_with_world", False);
    for pn, pv in (("visible_in_ray_tracing", False), ("affect_dynamic_indirect_lighting", False)):
        try: f.set_editor_property(pn, pv)
        except Exception as ex: made[k + "_" + pn] = str(ex)[:80]
    EAL.save_loaded_asset(f)
    T = [unreal.Transform(unreal.Vector(x * 100, -y * 100, z * 100), unreal.Rotator(0, 0, yw), unreal.Vector(s, s, s)) for x, y, z, yw, s in pts]
    for i in range(0, len(T), 3000): unreal.InstancedFoliageActor.add_instances(W_, f, T[i:i + 3000]); pass
    made[k] = len(T)
# sky
have = {a.get_actor_label(): a for a in EAS.get_all_level_actors()}
sc = have["Sun"].get_component_by_class(unreal.DirectionalLightComponent); sc.set_intensity(9.0); sc.set_editor_property("light_source_angle", .7)
have["Sun"].set_actor_rotation(unreal.Rotator(roll=0, pitch=-34, yaw=-52), False)
if "Clouds" not in have: k = EAS.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 0)); k.set_actor_label("Clouds"); k.set_folder_path("Lighting")
fg = have["HeightFog"].get_component_by_class(unreal.ExponentialHeightFogComponent); fg.set_editor_property("fog_density", .012); fg.set_editor_property("fog_height_falloff", .035); fg.set_editor_property("start_distance", 180000.0); fg.set_editor_property("sky_atmosphere_ambient_contribution_color_scale", unreal.LinearColor(1, 1, 1, 1))
for pn in ("fog_inscattering_luminance", "fog_inscattering_color"):
    try: fg.set_editor_property(pn, unreal.LinearColor(.62, .82, 1.0, 1)); made[pn] = "set"; break
    except Exception: pass
pp = have["PostProcess"]; s = pp.get_editor_property("settings")
for k in ('auto_exposure_min_brightness', 'auto_exposure_max_brightness'): s.set_editor_property('override_' + k, False)
for k, v in dict(auto_exposure_bias=0.0, white_temp=6400.0, color_contrast=unreal.Vector4(1.06, 1.06, 1.06, 1), color_saturation=unreal.Vector4(1.04, 1.04, 1.04, 1), ambient_occlusion_intensity=.6).items(): s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
pp.set_editor_property("settings", s)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
str(("foliage", made))
