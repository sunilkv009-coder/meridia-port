"""Textured materials + water. Needs an editor with a renderer."""
import unreal, json, glob, os
LAY = json.load(open(r"E:\port_demo\art\layout.json")); TEX = r"E:\port_demo\art\textures"
EAL, MEL, AT = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
M, TP, P = "/Game/Port/Materials", "/Game/Port/Textures", unreal.MaterialProperty
ts = []
for f in glob.glob(os.path.join(TEX, "*.png")):
    if EAL.does_asset_exist(TP + "/" + os.path.basename(f)[:-4]): continue
    t = unreal.AssetImportTask(); t.filename, t.destination_path, t.automated, t.replace_existing, t.save = f, TP, True, True, True; ts.append(t)
if ts: AT.import_asset_tasks(ts)
for a in EAL.list_assets(TP):
    t = EAL.load_asset(a); n = t.get_name()
    if n.endswith("_N"): t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP); t.set_editor_property("srgb", False)
    if n.endswith("_R"): t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS); t.set_editor_property("srgb", False)
    EAL.save_loaded_asset(t)
pass
tex = lambda n: EAL.load_asset(TP + "/T_" + n)
C = MEL.connect_material_expressions
def mat(name):
    m = EAL.load_asset(M + "/" + name) if EAL.does_asset_exist(M + "/" + name) else AT.create_asset(name, M, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m); return m
def node(m, c, x, y, **kw):
    e = MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), x, y)
    for k, v in kw.items(): e.set_editor_property(k, v)
    return e
m = mat("M_Port"); N = lambda c, x, y, **k: node(m, c, x, y, **k)
F1, F2, F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT2, unreal.CustomMaterialOutputType.CMOT_FLOAT3
def sp(n, v, x, y): return N("ScalarParameter", x, y, parameter_name=n, default_value=v)
def mul(a, b, x, y, ao="", bo=""): e = N("Multiply", x, y); C(a, ao, e, "A"); C(b, bo, e, "B"); return e
def cust(name, code, inputs, x, y, t):
    e = N("Custom", x, y, code=code, description=name, output_type=t); ii = []
    for n, _ in inputs: i = unreal.CustomInput(); i.set_editor_property("input_name", n); ii.append(i)
    e.set_editor_property("inputs", ii)
    for n, src in inputs: C(src, "", e, n)
    return e
def rgb(e, x, y, out="RGB"): k = N("ComponentMask", x, y, r=True, g=True, b=True, a=False); C(e, out, k, ""); return k
ST = unreal.MaterialSamplerType
uv = mul(N("TextureCoordinate", -2300, 0), sp("Tiling", 1, -2300, 120), -2100, 0); uv2 = mul(uv, N("Constant", -2100, 160, r=.137), -1950, 160)
lp, wp, nv = N("LocalPosition", -2300, 400), N("WorldPosition", -2300, 520), N("VertexNormalWS", -2300, 640)
W, G, Rst = sp("Weather", .8, -2300, 760), sp("Ground", 0, -2300, 840), sp("Rust", .6, -2300, 920)
proj = "float3 p=lerp(L,P,step(.5,G)); float3 a=abs(N); float2 h=(a.z>.6)?p.xy:((a.x>a.y)?p.yz:p.xz);"
pin = [("L", lp), ("P", wp), ("N", nv), ("G", G)]
u_b = cust("blotch uv", proj + " return h/lerp(520,1900,step(.5,G));", pin, -1950, 400, F2)
u_s = cust("streak uv", proj + " return (G>.5)? P.xy/float2(3100,2300)+.37 : float2(h.x/420,h.y/1700);", pin, -1950, 600, F2)
def samp(t, u, x, y, **k): e = N("TextureSample", x, y, texture=tex(t), **k); C(u, "", e, "UVs"); return e
d = N("TextureSampleParameter2D", -1600, -300, parameter_name="Detail", texture=tex("paint_D")); C(uv, "", d, "UVs")
d2 = N("TextureSampleParameter2D", -1600, -60, parameter_name="Detail", texture=tex("paint_D")); C(uv2, "", d2, "UVs")
B1, S1 = samp("grunge_D", u_b, -1600, 200), samp("runs_D", u_s, -1600, 440)
rt = N("TextureSampleParameter2D", -1600, 680, parameter_name="RoughMap", texture=tex("paint_R"), sampler_type=ST.SAMPLERTYPE_MASKS); C(uv, "", rt, "UVs")
col = N("VectorParameter", -1600, -480, parameter_name="Color", default_value=unreal.LinearColor(.5, .5, .5, 1)); vc = N("VertexColor", -1600, 900)
crgb = rgb(col, -1350, -480, "")
ins = [("Col", crgb), ("D1", rgb(d, -1350, -300)), ("D2", rgb(d2, -1350, -60)), ("B1", rgb(B1, -1350, 200)), ("S1", rgb(S1, -1350, 440)), ("V", rgb(vc, -1350, 900, "")), ("N", nv), ("W", W), ("G", G), ("Rst", Rst), ("DS", sp("DetailStrength", .4, -1600, 1000)), ("P", wp), ("Cam", N("CameraPositionWS", -1600, 1050)), ("Slab", sp("Slab", 0, -1600, 1060)), ("Patch", sp("Patch", 0, -1600, 1070)), ("L", lp), ("Plates", sp("Plates", 0, -1600, 1080))]
WET = "float wet=g*W*up*smoothstep(.15,1.15,b*.35+mac*1.15); "
MASK = """float b=B1.g*4-1; float s=S1.g*4-1; float g=step(.5,G); float vert=1-abs(N.z); float up=saturate(N.z*4-3);
float rust=(1-g)*W*saturate(Rst*1.4)*smoothstep(1.12-Rst*.25,1.55-Rst*.2,b*1.05+s*.55+V.g*.95); float mac=0; [unroll] for(int o=0;o<3;o++){ float2 q0=P.xy/(14500.0/(1<<o))+o*7.3; float2 i0=floor(q0); float2 f0=frac(q0); f0=f0*f0*(3-2*f0); float4 hh=frac(sin(float4(dot(i0,float2(12.99,78.23)),dot(i0+float2(1,0),float2(12.99,78.23)),dot(i0+float2(0,1),float2(12.99,78.23)),dot(i0+1,float2(12.99,78.23))))*43758.5453); mac+=(lerp(lerp(hh.x,hh.y,f0.x),lerp(hh.z,hh.w,f0.x),f0.y)*2-1)/(1<<o); } mac*=.75; float pud=g*W*up*smoothstep(.98,1.22,b*.75+mac*1.25); """
base = cust("weathered colour", MASK + """float3 c=Col*lerp(1,(D1*.6+D2*.4)*4,DS); float l=dot(c,float3(.3,.6,.1));
c=lerp(c, l*.7+c*.45+.02, V.r*.18*W*(1-g)); c*=lerp(1,lerp(.72,1.18,V.r),W*(1-g*.7));
c*=1-W*(1-g)*vert*.42*saturate(s*1.3+.25); c=lerp(c,float3(.085,.072,.055),W*(1-g)*.38*saturate(b*1.6+.15));
c=lerp(c,lerp(float3(.17,.062,.022),float3(.06,.024,.012),saturate(s+.55)),rust);
c*=1-g*W*(.20*saturate(b)*saturate(.5+mac)+.10*mac); c=lerp(c,c*1.35+.012,g*W*.55*saturate(-b*2.2-.1));  if(Plates>.5 && abs(N.z)<.6){ float2 u=float2(L.x/1150+.5*fmod(floor(L.z/265),2),L.z/265); float2 id=floor(u); float hs=frac(sin(dot(id,float2(12.9898,78.233)))*43758.5453); float2 q=(.5-abs(frac(u)-.5))*float2(1150,265); float w=2.5+length(P-Cam)*.0009; c*=lerp(.88,1.14,hs); c*=1-.5*saturate(1-min(q.x,q.y)/w)*saturate(8/w); c=lerp(c,float3(.16,.062,.026),.42*smoothstep(.55,1.15,s*1.25+b*.45)*smoothstep(1500,500,L.z)); c=lerp(c,float3(.03,.045,.025),smoothstep(150,20,L.z)*smoothstep(-160,0,L.z)*.6); } c*=1-.55*pud; """ + WET + """c*=1-.24*wet; if(Slab>1 && N.z>.6){ float2 u=P.xy/Slab; float2 id=floor(u); float hs=frac(sin(dot(id,float2(12.9898,78.233)))*43758.5453); c*=lerp(.86,1.12,hs); float w=3.5+length(P-Cam)*.0011; float2 q=(.5-abs(frac(u)-.5))*Slab; float jn=saturate(1-min(q.x,q.y)/w)*saturate(9/w); c*=1-.6*jn; float2 u2=P.xy/float2(1350,820); float2 i2=floor(u2); float h2=frac(sin(dot(i2,float2(39.346,11.135)))*24634.6345); float h3=frac(h2*91.7); float2 f2=frac(u2); float ins=step(.08,f2.x)*step(f2.x,.35+.55*h3)*step(.12,f2.y)*step(f2.y,.4+.5*frac(h3*7)); c=lerp(c,c*lerp(.55,1.5,h3),Patch*ins*step(.80,h2)); } return saturate(c);""", ins, -900, -200, F3)
MEL.connect_material_property(base, "", P.MP_BASE_COLOR)
rin = [("B1", ins[3][1]), ("S1", ins[4][1]), ("V", ins[5][1]), ("N", nv), ("W", W), ("G", G), ("Rst", Rst), ("P", wp), ("R0", sp("Roughness", .6, -1600, 1100)), ("RT", rgb(rt, -1350, 680))]
rough = cust("weathered roughness", MASK + "float r=R0+(RT.r-.6)*.35+W*(1-g)*.22*saturate(b+.3); r=lerp(r,.92,rust); " + WET + "r=lerp(r,.30+.10*s,wet*.85); return saturate(lerp(r,.04,pud));", rin, -900, 300, F1)
MEL.connect_material_property(rough, "", P.MP_ROUGHNESS)
met = cust("weathered metal", MASK + "return M*(1-rust);", rin[:7] + [("P", wp), ("M", sp("Metallic", 0, -1600, 1200))], -900, 520, F1); MEL.connect_material_property(met, "", P.MP_METALLIC)
nt = N("TextureSampleParameter2D", -1600, 1300, parameter_name="NormalMap", texture=tex("paint_N"), sampler_type=ST.SAMPLERTYPE_NORMAL); C(uv, "", nt, "UVs")
nrm = cust("normal", MASK + "return normalize(lerp(float3(0,0,1),NT,NS*(1-pud*.92)));", rin[:7] + [("P", wp), ("NT", rgb(nt, -1350, 1300)), ("NS", sp("NormalStrength", .6, -1600, 1500))], -900, 740, F3)
MEL.connect_material_property(nrm, "", P.MP_NORMAL); MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NANITE); MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES); MEL.recompile_material(m); EAL.save_loaded_asset(m)
# water
m = mat("M_Sea"); m.set_editor_property("tangent_space_normal", False)
wp = N("WorldPosition", -1000, 0); tm = N("Time", -1000, 120); cp = N("CameraPositionWS", -1000, 240)
cu = N("Custom", -650, 100, code="""float2 p = WP.xy*0.01; float2 g = 0; float dist = length(WP-Cam)*0.01; float2 D[8]={float2(.8,.6),float2(-.35,.94),float2(.99,-.12),float2(.2,-.98),float2(-.7,-.71),float2(.5,.87),float2(-.95,.3),float2(.6,-.8)}; float L[8]={61,37,23,14.3,8.7,5.1,3.1,1.9};
for(int i=0;i<8;i++){ float k=6.2832/L[i]; float w=sqrt(9.8*k); float f=saturate(1-dist/(L[i]*70)); float a=0.028*f; float ph=k*dot(D[i],p)+w*T+1.7*sin(dot(p,D[(i+3)%8])*k*.31+i); g+=D[i]*a*cos(ph);} return normalize(float3(-g,1));""", output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3)
ins = []
for n in ("WP", "T", "Cam"): ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
cu.set_editor_property("inputs", ins); C(wp, "", cu, "WP"); C(tm, "", cu, "T"); C(cp, "", cu, "Cam"); MEL.connect_material_property(cu, "", P.MP_NORMAL)
fr = N("Fresnel", -650, -200, exponent=4.0); lp = N("LinearInterpolate", -350, -200); C(N("Constant3Vector", -650, -400, constant=unreal.LinearColor(.006, .055, .072, 1)), "", lp, "A"); C(N("Constant3Vector", -650, -300, constant=unreal.LinearColor(.03, .11, .14, 1)), "", lp, "B"); C(fr, "", lp, "Alpha")
MEL.connect_material_property(lp, "", P.MP_BASE_COLOR); MEL.connect_material_property(N("Constant", -350, 0, r=.11), "", P.MP_ROUGHNESS); MEL.connect_material_property(N("Constant", -350, 60, r=.35), "", P.MP_SPECULAR)
MEL.recompile_material(m); EAL.save_loaded_asset(m)
# instances: texture, tiling (1 = 4 m), detail, normal
S = dict(Sand=("sand", .8, .8, .6), WetSand=("sand", .4, .7, .6), Grass=("grass", .07, .9, .8), Rock=("rock", .55, .9, 1), Gravel=("gravel", 2.2, .75, .7), Asphalt=("asphalt", .5, .6, .7), Concrete=("concrete", .5, .7, .6), ConcreteDark=("concrete", .5, .7, .6))
ribs = {"Cladding", "RoofBlue"} | {k for k in LAY["materials"] if k.startswith("Box")}
par = EAL.load_asset(M + "/M_Port"); done = 0
LAY["materials"].update(Blind=(.42, .42, .39, .6, 0), Timber=(.33, .21, .10, .85, 0), Net=(.04, .16, .07, .8, 0), CraneBlue=(.012,.085,.235,.42,0), HullNavy=(.016,.040,.105,.5,0), Concrete=(.315,.31,.295,.8,0), SteelGrey=(.30,.31,.32,.5,.35), MachineYellow=(.70,.30,.008,.45,0), Asphalt=(.055,.060,.068,.85,0))
for n, (r, g, b, ro, me) in LAY["materials"].items():
    p = M + "/MI_" + n; mi = EAL.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset("MI_" + n, M, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, par); t, ti, de, no = S.get(n, ("paint", .5, .45, .4))
    MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(r, g, b, 1))
    for k, v in dict(Roughness=ro, Metallic=me, Tiling=1.0 if n in ribs else ti, DetailStrength=de, NormalStrength=1.0 if n in ribs else no if n in S else .12).items(): MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    wx = {'Asphalt': (1, 1, 0), 'Concrete': (.8, 1, 0), 'ConcreteDark': (.8, 0, .1), 'Gravel': (.6, 1, 0), 'Glass': (.15, 0, 0), 'Rubber': (.5, 0, 0), 'White': (.38, 0, .12), 'Blind': (.2, 0, 0), 'Net': (.3, 0, 0), 'Timber': (.6, 0, 0), 'Cladding': (.55, 0, .12), 'RoofBlue': (.55, 0, .15), 'LineWhite': (.9, 0, .1), 'LineYellow': (.9, 0, .6), 'SteelGrey': (.9, 0, .8), 'HullNavy': (.85, 0, .08), 'HullRed': (1, 0, .4), 'CraneBlue': (.75, 0, .22), 'CraneRed': (.75, 0, .25), 'MachineYellow': (.75, 0, .3), 'Orange': (.7, 0, .15), 'Rust': (1, 0, 1)}.get(n, (.95, 0, .85) if n in ribs else (.8, 0, .55))
    for k, v in zip(('Weather', 'Ground', 'Rust'), wx): MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    MEL.set_material_instance_scalar_parameter_value(mi, 'Plates', 1.0 if n in ('HullNavy', 'HullRed') else 0.0)
    for k, v in dict(Asphalt=(1200, 1), Concrete=(600, .25), ConcreteDark=(600, .25)).items():
        if k == n: MEL.set_material_instance_scalar_parameter_value(mi, 'Slab', v[0]); MEL.set_material_instance_scalar_parameter_value(mi, 'Patch', v[1])
    for k, v in dict(Detail=t + "_D", RoughMap=t + "_R", NormalMap="ribs_N" if n in ribs else t + "_N").items(): MEL.set_material_instance_texture_parameter_value(mi, k, tex(v))
    MEL.update_material_instance(mi); EAL.save_loaded_asset(mi); done += 1
BND = json.load(open(r"E:\port_demo\art\bounds.json")); bad = []
for n, (lo, hi) in BND.items():
    if not EAL.does_asset_exist("/Game/Port/Meshes/SM_" + n): continue
    me = EAL.load_asset("/Game/Port/Meshes/SM_" + n)
    for i, s in enumerate(me.get_editor_property("static_materials")):
        slot = str(s.get_editor_property("material_slot_name")).split(".")[0]
        if slot == "Sea": me.set_material(i, EAL.load_asset(M + "/M_Sea"))
        elif slot in LAY["materials"]: me.set_material(i, EAL.load_asset(M + "/MI_" + slot))
        else: bad.append((n, "slot", slot))
    bb = me.get_bounding_box(); want = (lo[0] * 100, -hi[1] * 100, lo[2] * 100, hi[0] * 100, -lo[1] * 100, hi[2] * 100); got = (bb.min.x, bb.min.y, bb.min.z, bb.max.x, bb.max.y, bb.max.z)
    if max(abs(a - c) for a, c in zip(want, got)) > max(5, .002 * max(map(abs, want))): bad.append((n, [round(v) for v in want], [round(v) for v in got]))
    EAL.save_loaded_asset(me)
str(("instances", done, "meshes", len(BND), "problems", len(bad), bad[:6]))
