"""Real ground heights for phases 1-3, read off the terrain meshes. blender -b --python ground.py -- E:\\port_demo\\art"""
import os, json
_H = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(_H, "build_port.py"), encoding="utf-8").read(); exec(compile(_s[:_s.index("# ---------------------------------------------------------------- quay, 50 m bays")], "kit", "exec"))
from mathutils.bvhtree import BVHTree
T = {n: BVHTree.FromPolygons([v.co for v in KIT[n].vertices], [tuple(p.vertices) for p in KIT[n].polygons]) for n in ("Coast", "Fill_Partial", "Fill_Full")}
def h(n, x, y): r = T[n].ray_cast(Vector((x, y, 400)), Vector((0, 0, -1))); return r[0].z if r[0] else -99
X0, Y0, S, NX, NY = -660, 40, 6, 221, 80; out = {}
for p, extra in ((1, None), (2, "Fill_Partial"), (3, "Fill_Full")): out[p] = [[round(max(h("Coast", X0 + i * S, Y0 + j * S), h(extra, X0 + i * S, Y0 + j * S) if extra else -99), 2) for i in range(NX)] for j in range(NY)]
json.dump(dict(x0=X0, y0=Y0, s=S, nx=NX, ny=NY, z=out), open(os.path.join(OUT, "ground.json"), "w"))
for p in out: a = [z for r in out[p] for z in r]; print("GROUND", p, "at camp", out[p][60][136], "yard", out[p][30][60], min(a), max(a), flush=True)
