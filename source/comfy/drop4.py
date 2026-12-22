"""Cancel only my own queued jobs named on the command line."""
import json, sys, urllib.request
C = "http://127.0.0.1:8188"; J = r"E:\port_demo\art\gen\jobs4.json"; j = json.load(open(J)); ids = [j.pop(n) for n in sys.argv[1:] if n in j]; q = json.load(urllib.request.urlopen(C + "/queue")); d = [x[1] for x in q["queue_pending"] if x[1] in ids]
urllib.request.urlopen(urllib.request.Request(C + "/queue", json.dumps({"delete": d}).encode(), {"Content-Type": "application/json"})).read(); json.dump(j, open(J, "w")); print("dropped", len(d), "still pending", len(q["queue_pending"]) - len(d))
