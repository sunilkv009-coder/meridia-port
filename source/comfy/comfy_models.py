"""Reference image -> game-ready GLB with local Trellis 2. Usage: py comfy_models.py queue|collect"""
import json, urllib.request, urllib.parse, os, sys, uuid
C = "http://127.0.0.1:8188"; GEN = r"E:\port_demo\art\gen"; ST = os.path.join(GEN, "jobs.json")
FACES = {"DumpTruck": 200000, "Excavator": 200000, "ContainerTruck": 200000, "WheelLoader": 200000, "Bulldozer": 200000, "PalmTree": 60000, "BroadleafTree": 90000, "ConcreteMixer": 200000, "Tug": 250000, "Locomotive": 200000, "RoadRoller": 150000, "Bush": 30000, "Warehouse": 150000, "SurveyBoat": 150000}
def get(p): return urllib.request.urlopen(C + p, timeout=120).read()
def upload(path):
    b = uuid.uuid4().hex; name = "port_demo_" + os.path.basename(path)
    body = ("--%s\r\nContent-Disposition: form-data; name=\"image\"; filename=\"%s\"\r\nContent-Type: image/png\r\n\r\n" % (b, name)).encode() + open(path, "rb").read() + ("\r\n--%s\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--%s--\r\n" % (b, b)).encode()
    return json.loads(urllib.request.urlopen(urllib.request.Request(C + "/upload/image", body, {"Content-Type": "multipart/form-data; boundary=" + b})).read())["name"]
def n(t, **i): return {"class_type": t, "inputs": i}
def ks(m, pos, neg, lat, seed, steps, cfg, sch="normal"): return n("KSampler", model=m, positive=pos, negative=neg, latent_image=lat, seed=seed, steps=steps, cfg=cfg, sampler_name="euler", scheduler=sch, denoise=1.0)
RES = 1536
if sys.argv[1] == "retry":          # retry 1024 BroadleafTree Bush : requeue named models at another detail level
    RES = int(sys.argv[2]); FACES = {k: FACES[k] for k in sys.argv[3:]}; keep = json.load(open(ST)); q = json.loads(get("/queue")); drop = [keep[k] for k in list(FACES) + ["Warehouse"] if k in keep]
    urllib.request.urlopen(urllib.request.Request(C + "/queue", json.dumps({"delete": [x[1] for x in q["queue_pending"] if x[1] in drop]}).encode(), {"Content-Type": "application/json"})).read(); keep = {k: v for k, v in keep.items() if k not in FACES and k != "Warehouse"}
if sys.argv[1] in ("queue", "retry"):
    if sys.argv[1] == "queue":
        old = set(json.load(open(ST)).values()) if os.path.exists(ST) else set(); q = json.loads(get("/queue"))   # drop only our own earlier jobs
        def post(p, d): urllib.request.urlopen(urllib.request.Request(C + p, json.dumps(d).encode(), {"Content-Type": "application/json"})).read()
        post("/queue", {"delete": [x[1] for x in q["queue_pending"] if x[1] in old]})
        for x in q["queue_running"]:
            if x[1] in old: post("/interrupt", {"prompt_id": x[1]})
    # defaults for widgets not set here come from the node definitions
    info = json.loads(get("/object_info")); jobs = keep if sys.argv[1] == "retry" else {}
    def fill(g):
        for nd in g.values():
            for f, spec in info[nd["class_type"]]["input"].get("required", {}).items():
                o = spec[1] if len(spec) > 1 else {}
                if f in nd["inputs"] and spec[0] != "COMFY_DYNAMICCOMBO_V3": continue
                if spec[0] == "COMFY_DYNAMICCOMBO_V3":
                    k = nd["inputs"].get(f) or o.get("default") or o["options"][0]["key"]; nd["inputs"][f] = k
                    for op in o["options"]:
                        if op["key"] == k:
                            for sf, ss in op["inputs"].get("required", {}).items(): nd["inputs"].setdefault(f + "." + sf, ss[1].get("default"))
                elif "default" in o: nd["inputs"][f] = o["default"]
                elif isinstance(spec[0], list): nd["inputs"][f] = spec[0][0]
        return g
    for name, faces in FACES.items():
        p = os.path.join(GEN, "obj_%s.png" % name)
        if not os.path.exists(p): print("no image", name); continue
        g = {"img": n("LoadImage", image=upload(p)), "bgm": n("LoadBackgroundRemovalModel", bg_removal_name="birefnet.safetensors"),
             "bg": n("RemoveBackground", bg_removal_model=["bgm", 0], image=["img", 0]),
             "crop": n("ImageCropToMask", images=["img", 0], masks=["bg", 0], width=1024, height=1024, pad_factor=1.0, grow_mask=0, background="#000000"),
             "dino": n("CLIPVisionLoader", clip_name="dino_v3_L_naf_fp32.safetensors"), "cond": n("Trellis2Conditioning", clip_vision_model=["dino", 0], image=["crop", 0]),
             "u": n("UNETLoader", unet_name="trellis_2_int8_convrot.safetensors", weight_dtype="default"),
             "sv": n("VAELoader", vae_name="trellis_2_shape_vae_bf16.safetensors"), "tv": n("VAELoader", vae_name="trellis_2_texture_vae_bf16.safetensors"),
             "c1": n("CFGOverride", model=["u", 0], cfg=1.0, start_percent=.667, end_percent=1.0), "r1": n("RescaleCFG", model=["c1", 0], multiplier=.7), "m1": n("ModelSamplingSD3", model=["r1", 0], shift=5.0),
             "c2": n("CFGOverride", model=["u", 0], cfg=1.0, start_percent=.769, end_percent=1.0), "r2": n("RescaleCFG", model=["c2", 0], multiplier=.5),
             "l": n("EmptyTrellis2LatentStructure", batch_size=1), "k1": ks(["m1", 0], ["cond", 0], ["cond", 1], ["l", 0], 56, 12, 7.5),
             "vox": n("VaeDecodeStructureTrellis2", samples=["k1", 0], vae=["sv", 0], resolution="32"),
             "s": n("Trellis2ShapeStage", positive=["cond", 0], negative=["cond", 1], voxel=["vox", 0]), "k2": ks(["r2", 0], ["s", 0], ["s", 1], ["s", 2], 42, 20, 7.5),
             "up": n("Trellis2UpsampleStage", positive=["s", 0], negative=["s", 1], shape_latent=["k2", 0], vae=["sv", 0], target_resolution=RES), "k3": ks(["r2", 0], ["up", 0], ["up", 1], ["up", 2], 42, 12, 7.5, "simple"),
             "shape": n("VaeDecodeShapeTrellis", samples=["k3", 0], vae=["sv", 0]), "t": n("Trellis2TextureStage", positive=["up", 0], negative=["up", 1], shape_latent=["k3", 0]),
             "k4": ks(["u", 0], ["t", 0], ["t", 1], ["t", 2], 43, 12, 1.0), "tex": n("VaeDecodeTextureTrellis", samples=["k4", 0], vae=["tv", 0], shape_subdivides=["shape", 1]),
             "rem": n("RemeshMesh", mesh=["shape", 0], resolution=768, sign_mode="solid"), "dec": n("DecimateMesh", mesh=["rem", 0], target_face_count=faces), "sm": n("MeshSmoothNormals", mesh=["dec", 0]),
             "uv": n("UnwrapMesh", mesh=["sm", 0], segmenter="pec", resolution=4096, padding=2), "bake": n("BakeTextureFromVoxel", mesh=["uv", 0], voxel_colors=["tex", 0], texture_size=4096, reference_mesh=["shape", 0]),
             "nrm": n("BakeNormalMapFromMesh", low_poly=["uv", 0], high_poly=["rem", 0]), "app": n("ApplyTextureToMesh", mesh=["uv", 0], base_color=["bake", 0], metallic=["bake", 1], roughness=["bake", 2], normal_map=["nrm", 0]),
             "out": n("SaveGLB", mesh=["app", 0], filename_prefix="port_demo/" + name)}
        try: jobs[name] = json.loads(urllib.request.urlopen(urllib.request.Request(C + "/prompt", json.dumps({"prompt": fill(g)}).encode(), {"Content-Type": "application/json"})).read())["prompt_id"]; print("queued", name)
        except urllib.error.HTTPError as e: print(name, e.read().decode()[:1800]); break
    json.dump(jobs, open(ST, "w"))
else:
    for name, pid in json.load(open(ST)).items():
        h = json.loads(get("/history/" + pid)).get(pid)
        if not h: print(name, "pending"); continue
        fs = [x for v in h["outputs"].values() for l in v.values() if isinstance(l, list) for x in l if isinstance(x, dict) and str(x.get("filename", "")).endswith(".glb")]
        if not fs: print(name, "FAILED", [m[1].get("exception_message") or m[0] for m in h["status"]["messages"]][-2:], [m[1].get("node_type") for m in h["status"]["messages"]][-1:]); continue
        d = get("/view?" + urllib.parse.urlencode({k: fs[0].get(k, "output") for k in ("filename", "subfolder", "type")})); open(os.path.join(GEN, name + ".glb"), "wb").write(d); print(name, "ok", len(d))
