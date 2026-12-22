"""Queue textures and vehicle reference images on the local ComfyUI (FLUX.2 Klein base 4B, 20 steps)."""
import json, urllib.request, urllib.parse, time, os, sys
C = "http://127.0.0.1:8188"; OUT = r"E:\port_demo\art\gen"; os.makedirs(OUT, exist_ok=True)
def get(p): return urllib.request.urlopen(C + p, timeout=120).read()
def post(g): return json.loads(urllib.request.urlopen(urllib.request.Request(C + "/prompt", json.dumps({"prompt": g}).encode(), {"Content-Type": "application/json"}), timeout=60).read())["prompt_id"]
TEX = "seamless tileable PBR texture scan, perfectly flat top-down orthographic view, even diffuse overcast lighting, no shadows, no perspective, no objects, uniform detail edge to edge, photorealistic, "
OBJ = "studio product photo of a single %s, three-quarter front view from slightly above, whole vehicle fully in frame and centered, plain pure white background, soft even lighting, no text, no logos, no people, sharp focus, photorealistic"
TREE = "studio photo of a single complete %s, whole plant from trunk base to crown fully in frame, isolated on plain pure white background, soft even lighting, no pot, no ground, photorealistic"
BLD = "photograph-quality architectural model of %s, whole building in frame, three-quarter aerial view, isolated on plain pure white background, soft even lighting, no text, no logos, realistic weathered materials, photorealistic"
W = "full body studio photo of one adult port worker, whole figure from boots to helmet in frame, plain pure white background, soft even lighting, arms slightly away from the body, faces turned slightly down, no text, no logos, sharp focus, photorealistic, wearing "
P = {
 "obj_WorkerA": W + "white safety helmet, orange high visibility vest with silver reflective stripes over dark blue coveralls, black boots, standing straight with both hands on hips, front three-quarter view",
 "obj_WorkerB": W + "yellow safety helmet, yellow high visibility jacket with silver reflective stripes, navy work trousers, black boots, standing and holding a walkie-talkie radio near the mouth, front three-quarter view",
 "obj_WorkerC": W + "blue safety helmet, orange high visibility coveralls with reflective stripes, brown boots, walking mid stride, side three-quarter view",
 "obj_WorkerD": W + "white safety helmet, yellow high visibility vest over a grey shirt, dark trousers, standing and pointing forward with one arm outstretched, front three-quarter view",
 "obj_Pickup": OBJ % "white four door pickup truck with orange beacon light bar on the roof and ladder rack, worksite vehicle",
 "obj_ReachStacker": OBJ % "large yellow container reach stacker vehicle with telescopic boom raised and red spreader, big tyres",
 "obj_Forklift": OBJ % "orange diesel forklift truck with mast and forks, driver cage, empty seat",
 "obj_Generator": OBJ.replace("whole vehicle", "whole object") % "white towable diesel generator trailer with louvred panels and control box, worksite equipment",
}
ids = {}
for i, (n, t) in enumerate(P.items()):
    g = {"70": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux-2-klein-base-4b-fp8.safetensors", "weight_dtype": "default"}},
         "71": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_4b.safetensors", "type": "flux2", "device": "default"}},
         "72": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
         "74": {"class_type": "CLIPTextEncode", "inputs": {"text": t, "clip": ["71", 0]}},
         "76": {"class_type": "CLIPTextEncode", "inputs": {"text": "text, logo, watermark, cropped, two people, nude, cartoon", "clip": ["71", 0]}},
         "63": {"class_type": "CFGGuider", "inputs": {"model": ["70", 0], "positive": ["74", 0], "negative": ["76", 0], "cfg": 5.0}},
         "61": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
         "62": {"class_type": "Flux2Scheduler", "inputs": {"steps": 20, "width": 1024, "height": 1024}},
         "66": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": 1024, "height": 1024, "batch_size": 1}},
         "73": {"class_type": "RandomNoise", "inputs": {"noise_seed": 4200 + i}},
         "64": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["73", 0], "guider": ["63", 0], "sampler": ["61", 0], "sigmas": ["62", 0], "latent_image": ["66", 0]}},
         "65": {"class_type": "VAEDecode", "inputs": {"samples": ["64", 0], "vae": ["72", 0]}},
         "9": {"class_type": "SaveImage", "inputs": {"images": ["65", 0], "filename_prefix": "port_demo/" + n}}}
    try: ids[post(g)] = n
    except urllib.error.HTTPError as e: print(n, e.code, e.read().decode()[:600]); sys.exit(1)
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
