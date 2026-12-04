# RoboRougelike six-style library, series 2 - creates the per-style COPIES of the existing build scripts (experimental folder only).
#   W7/lib/<lib>/s<n>/scripts/  = copy of W7/src/<Library>/scripts/*.py
#        + r4lib.py  appendix: exec s7layer.py   (palette + primitives in the style)
#        + r4qa.py   appendix: exec s7qa.py      (05 contour objects, style label)            [weapons, movement, wheels]
#        + build_blocks.py / build_connectors.py: exec s7face.py before the main loop, palette rule = style-locked materials
#        + s7cfg.json {style, lib}
# The source scripts are never modified. Writes W7/lib/_setup_log.json (every textual patch with its hit count).
import os, sys, json, shutil, hashlib
W7 = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else sys.argv[1]
SCR = os.path.join(W7, "scr")
LIBS = {"blocks": "R4Blocks", "connectors": "R4ConnectorRods1182", "weapons": "R4Weapons938", "movement": "R4Movement940", "wheels": "R4Wheels"}
STYLES = ["1", "2", "3", "4", "5"]
APP_LIB = '\n\n# ---- S7 style library (copy for the experimental series 2): style layer\nimport os as _o7\nexec(compile(open(_o7.path.join(_o7.path.dirname(_o7.path.abspath(__file__)), "s7layer.py"), encoding="utf-8").read(), "s7layer.py", "exec"))\n'
APP_QA = '\n\n# ---- S7 style library: QA hook\nimport os as _o7\nexec(compile(open(_o7.path.join(_o7.path.dirname(_o7.path.abspath(__file__)), "s7qa.py"), encoding="utf-8").read(), "s7qa.py", "exec"))\n'
FACE = 'exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "s7face.py"), encoding="utf-8").read(), "s7face.py", "exec"))\n'
ALLOWED = 'allowed = {"Armor_Dark", "Armor_Gunmetal", "Armor_Plate_Light", "Steel_Light", "TeamColor_Red", "Hazard_Yellow", "Energy_Hot"}'
MAIN = "# ------------------------------------------------------------------------------------------------ main"
log = {"w7": W7, "libs": {}}


def md5(p): return hashlib.md5(open(p, "rb").read()).hexdigest()


def patch_text(path, subs):
    t = open(path, encoding="utf-8").read(); hits = []
    for old, new, cnt in subs:
        k = t.count(old); hits.append({"old": old[:70], "hits": k, "expected": cnt})
        if k != cnt: raise RuntimeError("patch %s: %r found %d x (expected %d)" % (os.path.basename(path), old[:60], k, cnt))
        t = t.replace(old, new)
    open(path, "w", encoding="utf-8").write(t); return hits


for lib, src_name in LIBS.items():
    src = os.path.join(W7, "src", src_name, "scripts")
    for st in (STYLES + ["6"] if lib == "blocks" else STYLES):        # 06 blocks: R41 originals re-built without the face coupling marks
        dst = os.path.join(W7, "lib", lib, "s" + st, "scripts")
        if os.path.isdir(dst): shutil.rmtree(dst)
        os.makedirs(dst)
        for f in sorted(os.listdir(src)):
            if f.endswith(".py"): shutil.copy2(os.path.join(src, f), os.path.join(dst, f))
        for f in ("s7layer.py", "s7qa.py", "s7face.py", "s7pal.py"): shutil.copy2(os.path.join(SCR, f), os.path.join(dst, f))
        json.dump({"style": st, "lib": lib, "outline": 0.010}, open(os.path.join(dst, "s7cfg.json"), "w"))
        rec = {"copied": sorted(f for f in os.listdir(dst) if f.endswith(".py")), "patches": {}}
        open(os.path.join(dst, "r4lib.py"), "a", encoding="utf-8").write(APP_LIB); rec["patches"]["r4lib.py"] = "appendix s7layer"
        if os.path.exists(os.path.join(dst, "r4qa.py")):
            open(os.path.join(dst, "r4qa.py"), "a", encoding="utf-8").write(APP_QA); rec["patches"]["r4qa.py"] = "appendix s7qa"
        if lib == "blocks":
            rec["patches"]["build_blocks.py"] = patch_text(os.path.join(dst, "build_blocks.py"), [
                (MAIN, FACE + MAIN, 1), (ALLOWED, "allowed = set(L.LOCKED)", 1),
                ('"blender": bpy.app.version_string}', '"blender": bpy.app.version_string, "s7_style": L.S7LABEL, "s7_source": "R4Blocks #963 build_blocks.py (geometry, ports, cells, colliders, QA unchanged) + s7layer / s7face"}', 1)])
        if lib == "connectors":
            rec["patches"]["build_connectors.py"] = patch_text(os.path.join(dst, "build_connectors.py"), [(MAIN, FACE + MAIN, 1), (ALLOWED, "allowed = set(L.LOCKED)", 1)])
        rec["md5"] = {f: md5(os.path.join(dst, f)) for f in ("r4lib.py", "s7layer.py", "s7cfg.json")}
        log["libs"]["%s/s%s" % (lib, st)] = rec
# ---- modules (61 + 6 traps): the source recipes with the style kit as mkit.py, the source builder with style materials (all 6 styles)
src = os.path.join(W7, "src", "R4ModulesSleek1x1", "scripts")
for st in STYLES + ["6"]:
    dst = os.path.join(W7, "lib", "modules", "s" + st, "scripts")
    if os.path.isdir(dst): shutil.rmtree(dst)
    os.makedirs(dst)
    for f in sorted(os.listdir(src)):
        if f.endswith(".py"): shutil.copy2(os.path.join(src, f), os.path.join(dst, f))
    os.rename(os.path.join(dst, "mkit.py"), os.path.join(dst, "mkit_sleek_source.py"))
    shutil.copy2(os.path.join(SCR, "s7mkit.py"), os.path.join(dst, "mkit.py"))
    for f in ("s7pal.py", "s7modsrc.py", "s7modpatch.py", "s7mkit.py", "s7envkit.py"): shutil.copy2(os.path.join(SCR, f), os.path.join(dst, f))
    json.dump({"style": st, "lib": "modules"}, open(os.path.join(dst, "s7cfg.json"), "w"))
    rec = {"patches": {"mkit.py": "replaced by s7mkit.py (same API, style kit); source kept as mkit_sleek_source.py"}}
    rec["patches"]["build_modules.py"] = patch_text(os.path.join(dst, "build_modules.py"), [
        ("def mesh_from_source(src, name, mats, col):", 'exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "s7modpatch.py"), encoding="utf-8").read(), "s7modpatch.py", "exec"))\n\n\ndef mesh_from_source(src, name, mats, col):', 1),
        ('"style": "R4 A_Sleek module library 1x1x1"', '"style": S7LABEL', 1)])
    log["libs"]["modules/s%s" % st] = rec
os.makedirs(os.path.join(W7, "lib"), exist_ok=True)
json.dump(log, open(os.path.join(W7, "lib", "_setup_log.json"), "w"), indent=1)
print("S7SETUP_DONE", len(log["libs"]))
