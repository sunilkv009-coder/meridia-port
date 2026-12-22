import json,urllib.request,urllib.parse,os
C="http://127.0.0.1:8188"; O=r"E:\port_demo\art\gen"
q=json.load(urllib.request.urlopen(C+"/queue")); print("running",len(q["queue_running"]),"pending",len(q["queue_pending"]))
for h in json.load(urllib.request.urlopen(C+"/history?max_items=40")).values():
    for v in h["outputs"].values():
        for x in v.get("images",[]):
            if x.get("subfolder")=="port_demo":
                p=os.path.join(O,x["filename"].split("_000")[0]+".png")
                if not os.path.exists(p): open(p,"wb").write(urllib.request.urlopen(C+"/view?"+urllib.parse.urlencode({k:x[k] for k in ("filename","subfolder","type")})).read())
print(sorted(os.listdir(O)))
