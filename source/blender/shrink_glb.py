"""Shrink the textures inside the generated GLBs: colour 2K, normal and roughness 1K, JPEG. Originals in art/hq stay as they are."""
import json, struct, glob, os, io
from PIL import Image
S, D = r"E:\port_demo\art\hq", r"E:\port_demo\art\hq_small"; os.makedirs(D, exist_ok=True); a = b = 0
SKIP = {"SM_Bollard"}; BIG = {"SM_Operations_Stage3", "SM_Warehouse_Stage3", "SM_Dredger", "SM_SupportShip", "SM_BroadleafTree"}
for f in sorted(glob.glob(S + r"\*.glb")):
    n = os.path.basename(f)[:-4]; a += os.path.getsize(f)
    if n in SKIP or (os.path.exists(os.path.join(D, n + ".glb")) and os.path.getmtime(os.path.join(D, n + ".glb")) > os.path.getmtime(f)): continue
    d = open(f, "rb").read(); L = struct.unpack("<I", d[12:16])[0]; j = json.loads(d[20:20 + L]); B = d[28 + L:]; role = {}
    def src(t): x = j["textures"][t["index"]]; return x.get("source", x.get("extensions", {}).get("EXT_texture_webp", {}).get("source"))
    for m in j["materials"]:
        p = m.get("pbrMetallicRoughness", {})
        if "baseColorTexture" in p: role[src(p["baseColorTexture"])] = "c"
        if "metallicRoughnessTexture" in p: role.setdefault(src(p["metallicRoughnessTexture"]), "m")
        if "normalTexture" in m: role[src(m["normalTexture"])] = "n"
    im = {x["bufferView"]: (i, x) for i, x in enumerate(j["images"])}; out = bytearray()
    for k, v in enumerate(j["bufferViews"]):
        c = B[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]
        if k in im:
            i, x = im[k]; q = Image.open(io.BytesIO(c)); r = role.get(i, "m"); s = (1024 if "Worker" in n else 2048) if r == "c" else 512 if "Worker" in n else 1024
            if r == "c" and n in BIG: s = 3072 if min(q.size) >= 4096 and n != "SM_BroadleafTree" else 2048
            if min(q.size) > s: q = q.resize((s, s), Image.LANCZOS)
            o = io.BytesIO(); q.convert("RGB").save(o, "JPEG", quality=93, subsampling=0); c = o.getvalue(); x["mimeType"] = "image/jpeg"
        while len(out) % 4: out += b"\0"
        v["byteOffset"] = len(out); v["byteLength"] = len(c); out += c
    for t in j["textures"]:
        e = t.get("extensions", {}).pop("EXT_texture_webp", None)
        if e: t["source"] = e["source"]
        if not t.get("extensions", 1): t.pop("extensions")
    for k in ("extensionsUsed", "extensionsRequired"):
        if k in j:
            j[k] = [e for e in j[k] if e != "EXT_texture_webp"]
            if not j[k]: j.pop(k)
    while len(out) % 4: out += b"\0"
    j["buffers"][0]["byteLength"] = len(out); J = json.dumps(j, separators=(",", ":")).encode(); J += b" " * (-len(J) % 4); g = os.path.join(D, n + ".glb")
    open(g, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(J) + len(out)) + struct.pack("<II", len(J), 0x4E4F534A) + J + struct.pack("<II", len(out), 0x004E4942) + out); b += os.path.getsize(g)
print("GLB MB", a >> 20, "->", b >> 20)
