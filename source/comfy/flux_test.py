import json,urllib.request,urllib.parse,time,os,sys
C="http://127.0.0.1:8188"; O=r"E:\port_demo\art\gen\test"; os.makedirs(O,exist_ok=True)
def req(p,d=None):
    r=urllib.request.urlopen(urllib.request.Request(C+p,json.dumps(d).encode() if d is not None else None,{"Content-Type":"application/json"}),timeout=60).read(); return json.loads(r) if r.strip() else None
# cancel only jobs this project queued
mine=set(json.load(open(r"E:\port_demo\art\gen\jobs.json")).values()); q=req("/queue")
req("/queue",{"delete":[j[1] for j in q["queue_pending"] if j[1] in mine]})
for j in q["queue_running"]:
    if j[1] in mine: req("/interrupt",{"prompt_id":j[1]})
T="studio product photo of a single yellow crawler bulldozer with straight front blade and closed cab, three-quarter front view from slightly above, whole vehicle in frame, plain pure white background, soft lighting, photorealistic"
def g(unet,clip,steps,cfg,neg):
    G={"70":("UNETLoader",dict(unet_name=unet,weight_dtype="default")),"71":("CLIPLoader",dict(clip_name=clip,type="flux2",device="default")),"72":("VAELoader",dict(vae_name="flux2-vae.safetensors")),
    "74":("CLIPTextEncode",dict(text=T,clip=["71",0])),"76":("CLIPTextEncode",dict(text="",clip=["71",0])) if neg else ("ConditioningZeroOut",dict(conditioning=["74",0])),
    "63":("CFGGuider",dict(model=["70",0],positive=["74",0],negative=["76",0],cfg=cfg)),"61":("KSamplerSelect",dict(sampler_name="euler")),"62":("Flux2Scheduler",dict(steps=steps,width=1024,height=1024)),
    "66":("EmptyFlux2LatentImage",dict(width=1024,height=1024,batch_size=1)),"73":("RandomNoise",dict(noise_seed=5)),"64":("SamplerCustomAdvanced",dict(noise=["73",0],guider=["63",0],sampler=["61",0],sigmas=["62",0],latent_image=["66",0])),
    "65":("VAEDecode",dict(samples=["64",0],vae=["72",0])),"9":("SaveImage",dict(images=["65",0],filename_prefix="port_demo_test/a"))}
    return {k:{"class_type":a,"inputs":b} for k,(a,b) in G.items()}
J={"b4_20":g("flux-2-klein-base-4b-fp8.safetensors","qwen_3_4b.safetensors",20,5.0,True),"k9_4_long":g("flux-2-klein-9b-fp8.safetensors","Qwen3-8B_fp8.safetensors",20,5.0,True)}
ids={}
for k,v in J.items():
    ids[req("/prompt",{"prompt":v})["prompt_id"]]=k
t=time.time()
while ids and time.time()-t<150:
    time.sleep(2)
    for p in list(ids):
        h=req("/history/"+p).get(p)
        if h:
            n=ids.pop(p); im=[x for v in h["outputs"].values() for x in v.get("images",[])]
            print(n,round(time.time()-t),h["status"]["status_str"])
            if im: open(os.path.join(O,n+".png"),"wb").write(urllib.request.urlopen(C+"/view?"+urllib.parse.urlencode({k:im[0][k] for k in("filename","subfolder","type")})).read())
print("left",ids)
