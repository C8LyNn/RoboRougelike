# RoboRougelike six-style library, series 2 - ASSEMBLY TEST of the construction blocks (dozens of blocks on the 0.55 m grid).
# Same method as the approved R4Blocks/scripts/compat_assembly.py: import the REAL exported GLBs, place them on grid cells,
# pair every port (faces 30 mm apart, centres aligned), check that no two parts overlap, render with the one neutral rig.
# usage: blender -b --factory-startup --python s7wall.py -- OUT_DIR TAG BLOCK_ROOT LAYOUT_JSON
import sys, os, math, json
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s7rig
a = sys.argv[sys.argv.index("--") + 1:]; OUT, TAG, ROOT, LAY = a[0], a[1], a[2], a[3]
G = 0.55; os.makedirs(OUT, exist_ok=True)
lay = json.load(open(LAY))
bpy.ops.wm.read_factory_settings(use_empty=True); scn = bpy.context.scene
parts = {}; missing = []
for (lab, kind, cell, q) in lay["parts"]:
    glb = os.path.join(ROOT, "R4B_" + kind, "R4B_" + kind + ".glb")
    if not os.path.exists(glb): missing.append(kind); continue
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=glb); new = [o for o in bpy.data.objects if o not in before]
    holder = bpy.data.objects.new("PART_" + lab, None); scn.collection.objects.link(holder)
    for r_ in [o for o in new if o.parent is None]: r_.parent = holder
    holder.location = Vector(cell)*G; holder.rotation_euler = (0, 0, q*math.pi/2)
    parts[lab] = {"objs": new, "cell": cell, "turns": q, "kind": kind}
scn.frame_set(1); bpy.context.view_layer.update()
ports = []
for lab, p in parts.items():
    for o in p["objs"]:
        if o.type == 'EMPTY' and o.name.split(".")[0].startswith("Port_"):
            ports.append((lab, o.name.split(".")[0], o.matrix_world.translation.copy()))
cent = {lab: Vector(p["cell"])*G for lab, p in parts.items()}
fixed = []
for (lab, nm, pos) in ports:
    rel = (pos - cent[lab])/G; own = cent[lab] + Vector([round(c) for c in rel])*G
    d = pos - own; ax = max(range(3), key=lambda i: abs(d[i])); nn = Vector((0, 0, 0)); nn[ax] = 1 if d[ax] > 0 else -1
    fixed.append((lab, nm, pos, nn))
pairs = []
for i, (la, na, pa, nA) in enumerate(fixed):
    for (lb, nb, pb, nB) in fixed[i + 1:]:
        if la == lb or nA.dot(nB) > -0.99: continue
        d = pb - pa; along = d.dot(nA); tang = (d - nA*along).length
        if abs(along - 0.03) < 0.01 and tang < 0.30:
            pairs.append({"a": f"{la}:{na}", "b": f"{lb}:{nb}", "gap_mm": round(along*1000, 3), "tangential_mm": round(tang*1000, 3),
                          "PASS": abs(along - 0.03) <= 0.0005})


def tree(objs, outline):
    bm = bmesh.new()
    for o in objs:
        if o.type != 'MESH' or (("Outline" in o.name) != outline): continue
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); me = bpy.data.meshes.new("t"); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return BVHTree.FromBMesh(bm) if len(bm.verts) else None


labs = list(parts); body = {l: tree(parts[l]["objs"], False) for l in labs}; ink = {l: tree(parts[l]["objs"], True) for l in labs}
overlaps = []; ink_overlaps = []
for i in range(len(labs)):
    for j in range(i + 1, len(labs)):
        a_, b_ = body[labs[i]], body[labs[j]]
        if a_ and b_ and a_.overlap(b_): overlaps.append((labs[i], labs[j]))
        a_, b_ = ink[labs[i]], ink[labs[j]]
        if a_ and b_ and a_.overlap(b_): ink_overlaps.append((labs[i], labs[j]))
tris = sum(sum(len(p_.vertices) - 2 for p_ in o.data.polygons) for p in parts.values() for o in p["objs"] if o.type == 'MESH' and "Outline" not in o.name)
tris_ink = sum(sum(len(p_.vertices) - 2 for p_ in o.data.polygons) for p in parts.values() for o in p["objs"] if o.type == 'MESH' and "Outline" in o.name)
res = {"tag": TAG, "block_root": ROOT, "n_parts": len(parts), "missing_kinds": sorted(set(missing)), "n_pairs": len(pairs), "pairs_pass": all(p["PASS"] for p in pairs),
       "overlaps": overlaps, "outline_overlaps": ink_overlaps, "triangles": tris, "triangles_outline": tris_ink, "pairs": pairs}
res["PASS"] = res["pairs_pass"] and not overlaps and not ink_overlaps and len(pairs) > 0 and not missing
json.dump(res, open(os.path.join(OUT, f"assembly_{TAG}.json"), "w"), indent=1)
# ---- renders (identical rig / cameras for every style)
lo = Vector((min(c[0] for _, _, c, _ in lay["parts"]), min(c[1] for _, _, c, _ in lay["parts"]), min(c[2] for _, _, c, _ in lay["parts"])))*G
hi = Vector((max(c[0] for _, _, c, _ in lay["parts"]), max(c[1] for _, _, c, _ in lay["parts"]), max(c[2] for _, _, c, _ in lay["parts"])))*G
ctr = (lo + hi)/2; ext = max((hi - lo).length, 1.0)
cam = s7rig.setup(scn, 1600, 1000, ground_z=lo.z - 0.262, scale=2.2)
for tag, d, dist, lens in (("34front", s7rig.V34F, lay.get("dist", 9.0), 50), ("34rear", s7rig.V34R, lay.get("dist", 9.0), 50), ("gameplay", s7rig.VGAME, lay.get("game_dist", 16.0), 50)):
    s7rig.shoot(scn, cam, ctr + Vector(lay.get("aim", (0, 0, 0))), d, dist, os.path.join(OUT, f"assembly_{TAG}_{tag}.jpg"), lens=lens)
if lay.get("close"):
    c = lay["close"]; s7rig.shoot(scn, cam, Vector(c["at"])*G, c["dir"], c["dist"], os.path.join(OUT, f"assembly_{TAG}_close.jpg"), lens=c.get("lens", 60))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"assembly_{TAG}.blend"), compress=True)
print("S7WALL_DONE", TAG, res["PASS"], len(pairs), overlaps, ink_overlaps)
