# diagnostic: which parts of a weapon overlap at a given yaw / elevation (same matrices as r4qa.sweep_report)
import sys, os, math, json
import bpy, bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; BL, OUT = a[0], a[1]; poses = json.loads(a[2])
bpy.ops.wm.open_mainfile(filepath=BL); P = 0.135
def Ryaw(d): return Matrix.Translation((0, 0, P)) @ Matrix.Rotation(math.radians(d), 4, 'Z') @ Matrix.Translation((0, 0, -P))
def Rpit(u): return Matrix.Translation((0, 0, P)) @ Matrix.Rotation(math.radians(-u), 4, 'X') @ Matrix.Translation((0, 0, -P))
bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
ms = [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() and "Outline" not in o.name and "Flash" not in o.name and not o.name.startswith(("UCX", "SWEEP", "QA"))]
def role(o):
    n = o.name
    if "_Base" in n: return "static"
    if n.endswith("_Yaw"): return "yaw"
    return "gun"
def tree(o, M):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(M @ o.matrix_world); t = BVHTree.FromBMesh(bm)
    cs = [f.calc_center_median().copy() for f in bm.faces]; bm.free(); return t, cs
res = []
for (yd, e) in poses:
    T = {}
    for o in ms:
        r = role(o); M = Ryaw(yd) if r == "yaw" else (Ryaw(yd) @ Rpit(e) if r == "gun" else Matrix())
        T[o.name] = (r,) + tree(o, M)
    for na, (ra, ta, ca) in T.items():
        if ra == "gun": continue
        for nb, (rb, tb, cb) in T.items():
            if rb != "gun": continue
            ov = ta.overlap(tb)
            if ov:
                pts = [tuple(round(x, 4) for x in ca[i]) for i, j in ov[:4]]
                res.append(dict(yaw=yd, elev=e, a=na, b=nb, n=len(ov), at=pts))
json.dump(res, open(OUT, "w"), indent=1)
print("DIAG_DONE", len(res))
