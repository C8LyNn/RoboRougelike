# RoboRougelike six-style library, series 2 - NEUTRAL BOARD renders: every part imported from its exported GLB, the same rig
# (s7rig), the same view, the same orthographic scale per category -> parts of all 6 styles are directly comparable.
# usage: blender -b --factory-startup --python s7board.py -- OUT_DIR SPEC_JSON
#   SPEC = {"items": [[tag, glb], ...], "ortho": 1.6, "res": 640, "view": [1, -1.25, 0.85], "frame": 1}
import sys, os, json, math
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s7rig
a = sys.argv[sys.argv.index("--") + 1:]; OUT, SPEC = a[0], json.load(open(a[1]))
os.makedirs(OUT, exist_ok=True); done = []
for tag, glb in SPEC["items"]:
    dst = os.path.join(OUT, tag + ".jpg")
    if not os.path.exists(glb): done.append([tag, "MISSING"]); continue
    bpy.ops.wm.read_factory_settings(use_empty=True); scn = bpy.context.scene
    try:
        bpy.ops.import_scene.gltf(filepath=glb)
    except Exception as ex:
        done.append([tag, "IMPORT_ERROR " + str(ex)[:120]]); continue
    scn.frame_set(SPEC.get("frame", 1)); bpy.context.view_layer.update()
    ms = [o for o in scn.objects if o.type == 'MESH' and "Outline" not in o.name and not o.name.startswith(("UCX", "COL_"))]
    for o in scn.objects:
        if o.type == 'MESH' and (o.name.startswith(("UCX", "COL_")) or "LOD1" in o.name): o.hide_render = True
        if o.type == 'MESH' and max(o.matrix_world.to_scale()) < 0.01: o.hide_render = True          # hidden FX (scaled to 0.001)
    vs = [o.matrix_world @ v.co for o in ms if not o.hide_render for v in o.data.vertices]
    if not vs: done.append([tag, "NO_MESH"]); continue
    lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
    ctr = (lo + hi)/2 if not SPEC.get("center") else Vector(SPEC["center"])
    cam = s7rig.setup(scn, SPEC.get("res", 640), SPEC.get("res", 640), ground_z=None)
    s7rig.shoot(scn, cam, ctr, SPEC.get("view", s7rig.V34F), 12.0, dst, ortho=SPEC.get("ortho", 1.6))
    done.append([tag, "OK", [round(x, 3) for x in lo], [round(x, 3) for x in hi]])
json.dump(done, open(os.path.join(OUT, "_board_%s.json" % os.path.basename(a[1]).replace(".json", "")), "w"), indent=1)
print("S7BOARD_DONE", sum(1 for d in done if d[1] == "OK"), "/", len(done))
