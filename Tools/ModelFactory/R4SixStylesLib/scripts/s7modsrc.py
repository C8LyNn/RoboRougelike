"""RoboRougelike six-style library, series 2 - module MESH SOURCES in the style (step 1 of the source module pipeline).
Runs the unchanged module recipes (modules.py) with the style kit (this folder's mkit.py = s7mkit.py) inside Blender and writes
mesh_source/<ID>.json in exactly the format of gen_mesh_source.py, so the source build_modules.py (step 2) builds, checks and exports.
usage: blender -b --factory-startup --python s7modsrc.py -- OUT_SRC_DIR [Name,Name,...]"""
import sys, os, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, bmesh
import importlib
import mkit as K
a = sys.argv[sys.argv.index("--") + 1:]; OUT = a[0]
MD = importlib.import_module(a[2] if len(a) > 2 else "modules")          # recipe library: modules (default) or s7envkit (P7)
names = a[1].split(",") if len(a) > 1 and a[1] != "ALL" else list(MD.ALL)
os.makedirs(OUT, exist_ok=True); log = {}


def merge(by_node, nodes):
    bm = bmesh.new()
    for n, b in by_node.items():
        me = bpy.data.meshes.new("_m"); b.to_mesh(me); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return bm


for name in names:
    t0 = time.time(); d = MD.ALL[name]; ENV = MD.__name__ == "s7envkit"
    ID = ("R4E_" if ENV else "R4D_" if d["group"] == "T" else "R4X_") + name     # as gen_mesh_source.prefix; R4E_ = P7 env kit only
    try:
        m = K.build(d["fn"], glow=d["glow"]); l = K.build(d["fn"], True, glow=d["glow"])
        meshes = {}; tris = 0
        for n, b in m["by_node"].items():
            pv = (0, 0, 0) if n == "Body" else m["nodes"][n]["pivot"]
            meshes[n], t = K.pack_node(b, m["zones"], pv); tris += t
        lb = merge(l["by_node"], l["nodes"]); lod1, ltris = K.pack_node(lb, l["zones"]); lb.free()
        for b in list(m["by_node"].values()) + list(l["by_node"].values()): b.free()
        src = dict(id=ID, name=name, number=d["id"], group=d["group"], wave=d["wave"], name_pl=d["pl"], function_pl=d["function"], glow=list(d["glow"]),
                   zone_default={}, ports=m["ports"], mount=d.get("mount") or (m["ports"][0]["dir"] if m["ports"] else "down"), empties=m["empties"], nodes=m["nodes"],
                   world_object=ENV or d["group"] == "T", envelope=d.get("env", [[-K.H]*3, [K.H]*3]), meshes=meshes, lod1=lod1,
                   stats=dict(triangles=tris, shells=m["shells"], lod1_triangles=ltris), notes=list(d.get("notes", [])) + [K.STYLE_LABEL + " - recipe of R4ModulesSleek1x1/modules.py (unchanged) built with the style kit s7mkit"],
                   s7_style=K.STYLE_LABEL)
        json.dump(src, open(os.path.join(OUT, ID + ".json"), "w"), separators=(",", ":"))
        log[ID] = ["OK", tris, ltris, m["shells"], round(time.time() - t0, 2)]
    except Exception as ex:
        import traceback; traceback.print_exc(); log[ID] = ["ERROR", repr(ex)[:300]]
    print("S7SRC", ID, log[ID], flush=True)
json.dump(log, open(os.path.join(os.path.dirname(OUT.rstrip("\\/")), "_s7src_log_%s_%s.json" % (os.path.basename(OUT.rstrip("\\/")), names[0])), "w"), indent=1)
print("S7SRC_DONE", sum(1 for v in log.values() if v[0] == "OK"), "/", len(log))
