"""Queue textures and vehicle reference images on the local ComfyUI (FLUX.2 Klein base 4B, 20 steps)."""
import json, urllib.request, urllib.parse, time, os, sys
C = "http://127.0.0.1:8188"; OUT = r"E:\port_demo\art\gen"; os.makedirs(OUT, exist_ok=True)
def get(p): return urllib.request.urlopen(C + p, timeout=120).read()
def post(g): return json.loads(urllib.request.urlopen(urllib.request.Request(C + "/prompt", json.dumps({"prompt": g}).encode(), {"Content-Type": "application/json"}), timeout=60).read())["prompt_id"]
TEX = "seamless tileable PBR texture scan, perfectly flat top-down orthographic view, even diffuse overcast lighting, no shadows, no perspective, no objects, uniform detail edge to edge, photorealistic, "
OBJ = "studio product photo of a single %s, three-quarter front view from slightly above, whole vehicle fully in frame and centered, plain pure white background, soft even lighting, no text, no logos, no people, sharp focus, photorealistic"
TREE = "studio photo of a single complete %s, whole plant from trunk base to crown fully in frame, isolated on plain pure white background, soft even lighting, no pot, no ground, photorealistic"
P = {
 "obj_Excavator": OBJ % "yellow crawler excavator with boom and bucket extended forward, closed cab",
 "obj_ContainerTruck": OBJ % "white semi truck tractor pulling a flatbed trailer carrying one blue corrugated forty foot shipping container",
 "obj_SurveyBoat": OBJ % "small white hydrographic survey boat with cabin, radar mast and orange stripe, complete hull visible out of water",
 "obj_Warehouse": "architectural scale model of a modern port warehouse, long rectangular building with blue corrugated gabled roof, grey corrugated metal walls, row of loading dock doors, roof vents, three-quarter aerial view, whole building in frame, plain pure white background, soft lighting, no text, photorealistic",
 "obj_PalmTree": TREE % "tall coconut palm tree with dense crown",
 "obj_BroadleafTree": TREE % "tropical broadleaf tree with dense rounded green crown",
 "obj_Bush": TREE % "dense low tropical green bush",
}
ids = {}
for i, (n, t) in enumerate(P.items()):
    if os.path.exists(os.path.join(OUT, n + ".png")): continue
    g = {"70": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux-2-klein-base-4b-fp8.safetensors", "weight_dtype": "default"}},
         "71": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_4b.safetensors", "type": "flux2", "device": "default"}},
         "72": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
         "74": {"class_type": "CLIPTextEncode", "inputs": {"text": t, "clip": ["71", 0]}},
         "76": {"class_type": "CLIPTextEncode", "inputs": {"text": "text, logo, watermark, person, cropped", "clip": ["71", 0]}},
         "63": {"class_type": "CFGGuider", "inputs": {"model": ["70", 0], "positive": ["74", 0], "negative": ["76", 0], "cfg": 5.0}},
         "61": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
         "62": {"class_type": "Flux2Scheduler", "inputs": {"steps": 20, "width": 1024, "height": 1024}},
         "66": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": 1024, "height": 1024, "batch_size": 1}},
         "73": {"class_type": "RandomNoise", "inputs": {"noise_seed": 2000 + i}},
         "64": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["73", 0], "guider": ["63", 0], "sampler": ["61", 0], "sigmas": ["62", 0], "latent_image": ["66", 0]}},
         "65": {"class_type": "VAEDecode", "inputs": {"samples": ["64", 0], "vae": ["72", 0]}},
         "9": {"class_type": "SaveImage", "inputs": {"images": ["65", 0], "filename_prefix": "port_demo/" + n}}}
    try: ids[post(g)] = n
    except urllib.error.HTTPError as e: print(n, e.code, e.read().decode()[:600]); sys.exit(1)
o = json.loads(get("/object_info"))
for n in ("LoadBackgroundRemovalModel", "LoadMoGeModel"): print(n, json.dumps(o.get(n, {}).get("input", {}).get("required"))[:300])
print("Save3DAdvanced", json.dumps(o["Save3DAdvanced"]["input"])[:900]); print("ImageCropToMask", json.dumps(o["ImageCropToMask"]["input"])[:900])
t0 = time.time()
while ids and time.time() - t0 < 900:
    time.sleep(2)
    for pid in list(ids):
        h = json.loads(get("/history/" + pid)).get(pid)
        if not h: continue
        n = ids.pop(pid)
        im = [x for v in h["outputs"].values() for x in v.get("images", [])]
        if not im: print("FAILED", n, json.dumps(h["status"])[-500:]); continue
        open(os.path.join(OUT, n + ".png"), "wb").write(get("/view?" + urllib.parse.urlencode({k: im[0][k] for k in ("filename", "subfolder", "type")}))); print("ok", n, round(time.time() - t0))
print("left", list(ids.values()))
