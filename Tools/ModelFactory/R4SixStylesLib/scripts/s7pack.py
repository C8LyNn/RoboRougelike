"""RoboRougelike six-style library, series 2 - packs the deliverables of one style / category for the repository (<= ~95 MB per zip).
Kept per part: FBX (Unity path), GLB (preview), *_colliders.glb, *_LOD1.fbx/.glb, .blend (editable source), *_QA.json, *_manifest.json,
renders: the workbench 3/4 front, the EEVEE hero and (blocks / modules) the source build renders. Skipped: wireframes, poses, silhouettes, videos.
usage: python s7pack.py W7 STYLE LIB [PREFIX]"""
import os, sys, zipfile, json, fnmatch
W7, ST, LIB = sys.argv[1], sys.argv[2], sys.argv[3]; PREFIX = sys.argv[4] if len(sys.argv) > 4 else "pack"
SRC = os.path.join(W7, "out", "s" + ST, LIB); CAP = 95e6
KEEP = ["*.fbx", "*.glb", "*.blend", "*_QA.json", "*_manifest.json"]
KEEP_R = ["*_34front.png", "*_34front.jpg", "*_HERO_eevee.png", "*_34rear.jpg"]
files = []
for pid in sorted(os.listdir(SRC)):
    d = os.path.join(SRC, pid)
    if not os.path.isdir(d) or not pid.startswith("R4"): continue
    for f in sorted(os.listdir(d)):
        if any(fnmatch.fnmatch(f, k) for k in KEEP): files.append(os.path.join(d, f))
    rd = os.path.join(d, "renders")
    if os.path.isdir(rd):
        for f in sorted(os.listdir(rd)):
            if any(fnmatch.fnmatch(f, k) for k in KEEP_R) and "wireframe" not in f: files.append(os.path.join(rd, f))
for f in sorted(os.listdir(SRC)):
    if f.endswith(".json") and os.path.isfile(os.path.join(SRC, f)): files.append(os.path.join(SRC, f))
out = []; cur = None; size = 0; k = 0
for p in files:
    s = os.path.getsize(p)
    if cur is None or size + s > CAP:
        if cur: cur.close()
        k += 1; zp = os.path.join(W7, "rf", "%s_s%s_%s_%02d.zip" % (PREFIX, ST, LIB, k)); cur = zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED); out.append(zp); size = 0
    cur.write(p, os.path.relpath(p, os.path.join(W7, "out"))); size += s
if cur: cur.close()
print(json.dumps({"zips": [(os.path.basename(z), os.path.getsize(z)) for z in out], "files": len(files)}))
