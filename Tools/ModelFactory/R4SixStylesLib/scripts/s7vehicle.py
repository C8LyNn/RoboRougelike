# RoboRougelike six-style library, series 2 - DEMO VEHICLES: the same layout (part kinds, cells, turns) in every style, assembled
# from the REAL exported GLBs of the library (method of the approved R4Blocks/scripts/compat_assembly.py):
#   * port pairing: every Port_* / Socket_* pair 30 mm apart and centred (block-block, block-module, block-weapon, block-wheel),
#   * every weapon / module / movement part sits on a paired port,
#   * no two parts overlap (rest pose; render-only *_Outline shells and hidden FX are left out),
#   * all ground-contact parts touch the same ground plane (GroundProbe),
#   * renders with the one neutral rig: 3/4 front, 3/4 rear, side, gameplay camera, close-up.
# usage: blender -b --factory-startup --python s7vehicle.py -- OUT_DIR TAG LAYOUT_JSON REGISTRY_JSON
import sys, os, math, json
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s7rig
a = sys.argv[sys.argv.index("--") + 1:]; OUT, TAG, LAY, REG = a[0], a[1], json.load(open(a[2])), json.load(open(a[3]))
G = 0.55; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); scn = bpy.context.scene
parts = {}; missing = []
for (lab, kind, cell, q) in LAY["parts"]:
    glb = REG.get(kind)
    if not glb or not os.path.exists(glb): missing.append(kind); continue
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=glb); new = [o for o in bpy.data.objects if o not in before]
    holder = bpy.data.objects.new("PART_" + lab, None); scn.collection.objects.link(holder)
    for r_ in [o for o in new if o.parent is None]: r_.parent = holder
    holder.location = Vector(cell)*G; holder.rotation_euler = (0, 0, q*math.pi/2)
    parts[lab] = {"objs": new, "cell": cell, "turns": q, "kind": kind, "holder": holder}
free = {}
for (lab, kind, loc, q) in LAY.get("free", []):          # free-standing (in flight / deployed) objects: overlap-checked, not port-paired
    glb = REG.get(kind)
    if not glb or not os.path.exists(glb): missing.append(kind); continue
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=glb); new = [o for o in bpy.data.objects if o not in before]
    holder = bpy.data.objects.new("FREE_" + lab, None); scn.collection.objects.link(holder)
    for r_ in [o for o in new if o.parent is None]: r_.parent = holder
    holder.location = Vector(loc); holder.rotation_euler = (0, 0, q*math.pi/2); free[lab] = {"objs": new, "kind": kind}
scn.frame_set(1); bpy.context.view_layer.update()


def base(n): return n.split(".")[0]


ports = []
for lab, p in parts.items():
    for o in p["objs"]:
        if o.type == 'EMPTY' and (base(o.name).startswith("Port_") or base(o.name) in ("Socket_Mount", "Socket_Mount_Bottom")):
            ports.append((lab, base(o.name), o.matrix_world.translation.copy()))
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
            pairs.append({"a": f"{la}:{na}", "b": f"{lb}:{nb}", "gap_mm": round(along*1000, 3), "tangential_mm": round(tang*1000, 3), "PASS": abs(along - 0.03) <= 0.0006})
mounted = [lab for lab, p in parts.items() if not p["kind"].startswith("R4B_")]
on_port = {m: any(((pr["a"].startswith(m + ":") and "Socket" in pr["a"]) or (pr["b"].startswith(m + ":") and "Socket" in pr["b"])) and pr["PASS"] for pr in pairs) for m in mounted}


def visible_mesh(o):
    return o.type == 'MESH' and "Outline" not in o.name and max(o.matrix_world.to_scale()) > 0.01 and not base(o.name).startswith(("UCX", "COL_"))


def tree(objs):
    bm = bmesh.new()
    for o in objs:
        if not visible_mesh(o): continue
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); me = bpy.data.meshes.new("t"); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return BVHTree.FromBMesh(bm) if len(bm.verts) else None


allp = dict(parts); allp.update(free)
labs = list(allp); T = {l: tree(allp[l]["objs"]) for l in labs}; overlaps = []
for i in range(len(labs)):
    for j in range(i + 1, len(labs)):
        if T[labs[i]] and T[labs[j]] and T[labs[i]].overlap(T[labs[j]]): overlaps.append((labs[i], labs[j]))
ground = {}
for lab, p in parts.items():
    for o in p["objs"]:
        if o.type == 'EMPTY' and base(o.name) == "GroundProbe": ground[lab] = round(o.matrix_world.translation.z, 4)
gz = sorted(set(ground.values())); ground_ok = (max(gz) - min(gz) <= 0.006) if gz else True
tris = sum(sum(len(f.vertices) - 2 for f in o.data.polygons) for p in allp.values() for o in p["objs"] if visible_mesh(o))
res = {"tag": TAG, "vehicle": LAY.get("name"), "n_parts": len(parts), "n_free": len(free), "missing_kinds": sorted(set(missing)), "n_pairs": len(pairs), "pairs_pass": all(p["PASS"] for p in pairs),
       "mounted_on_port": on_port, "overlaps": overlaps, "ground_probe_z": ground, "ground_ok": ground_ok, "triangles": tris, "pairs": pairs}
res["PASS"] = res["pairs_pass"] and all(on_port.values()) and not overlaps and not missing and ground_ok
json.dump(res, open(os.path.join(OUT, f"{LAY['name']}_{TAG}.json"), "w"), indent=1)
# ---- renders (same cameras for every style of this vehicle)
cells = [c for _, _, c, _ in LAY["parts"]]
lo = Vector([min(c[i] for c in cells) for i in range(3)])*G; hi = Vector([max(c[i] for c in cells) for i in range(3)])*G
ctr = (lo + hi)/2 + Vector(LAY.get("aim", (0, 0, 0))); gz0 = (min(gz) if gz else lo.z - 0.26) + LAY.get("ground_offset", 0.0)
cam = s7rig.setup(scn, 1600, 1000, ground_z=gz0, scale=LAY.get("light_scale", 2.5))
dist = LAY.get("dist", 9.0)
for tag, d, ds, lens in (("34front", s7rig.V34F, dist, 50), ("34rear", s7rig.V34R, dist, 50), ("side", s7rig.VSIDE, dist, 50), ("gameplay", s7rig.VGAME, LAY.get("game_dist", 16.0), 50)):
    s7rig.shoot(scn, cam, ctr, d, ds, os.path.join(OUT, f"{LAY['name']}_{TAG}_{tag}.jpg"), lens=lens)
if LAY.get("close"):
    c = LAY["close"]; s7rig.shoot(scn, cam, Vector(c["at"])*G, c["dir"], c["dist"], os.path.join(OUT, f"{LAY['name']}_{TAG}_close.jpg"), lens=c.get("lens", 50))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{LAY['name']}_{TAG}.blend"), compress=True)
print("S7VEHICLE_DONE", LAY["name"], TAG, res["PASS"], len(pairs), overlaps[:6], missing, ground)
