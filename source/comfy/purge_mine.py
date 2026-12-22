import json,urllib.request
C="http://127.0.0.1:8188"; old=set(json.load(open(r"E:\port_demo\art\gen\jobs.json")).values()); q=json.load(urllib.request.urlopen(C+"/queue"))
def post(p,d): urllib.request.urlopen(urllib.request.Request(C+p,json.dumps(d).encode(),{"Content-Type":"application/json"})).read()
post("/queue",{"delete":[x[1] for x in q["queue_pending"] if x[1] in old]})
for x in q["queue_running"]:
    if x[1] in old: post("/interrupt",{"prompt_id":x[1]})
q=json.load(urllib.request.urlopen(C+"/queue")); print("running",len(q["queue_running"]),"pending",len(q["queue_pending"]))
