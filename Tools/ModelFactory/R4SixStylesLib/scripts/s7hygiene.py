# RoboRougelike six-style library, series 2 - .blend HYGIENE before the repository: removes the build machine's absolute paths
# stored inside the scene (render output path, image / library paths) and re-saves with the file's own compression setting.
# usage: blender -b --factory-startup --python s7hygiene.py -- ROOT_DIR USERNAME
import sys, os, json
import bpy
a = sys.argv[sys.argv.index("--") + 1:]; ROOT = a[0]; USER = a[1]
res = {"files": 0, "fixed": 0, "left": []}
for d, _, fs in os.walk(ROOT):
    for f in fs:
        if not f.endswith(".blend"): continue
        p = os.path.join(d, f); raw = open(p, "rb").read(4)
        comp = raw != b"BLEN"                     # zstd / gzip compressed files do not start with the BLENDER magic
        try: bpy.ops.wm.open_mainfile(filepath=p, load_ui=False)
        except Exception as ex: res["left"].append([p, "open " + str(ex)[:80]]); continue
        n = 0
        for sc in bpy.data.scenes:
            if USER in sc.render.filepath: sc.render.filepath = "//"; n += 1
        for im in bpy.data.images:
            if USER in (im.filepath or ""): im.filepath = "//" + os.path.basename(im.filepath); n += 1
        for lb in bpy.data.libraries:
            if USER in (lb.filepath or ""): lb.filepath = "//" + os.path.basename(lb.filepath); n += 1
        try: bpy.ops.file.make_paths_relative()
        except Exception: pass
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=p, compress=comp, relative_remap=True)
        res["files"] += 1; res["fixed"] += n
        if not comp and USER.encode() in open(p, "rb").read(): res["left"].append([p, "still contains the name"])
json.dump(res, open(os.path.join(ROOT, "_s7_hygiene.json"), "w"), indent=1)
print("S7HYGIENE_DONE", res["files"], res["fixed"], len(res["left"]))
