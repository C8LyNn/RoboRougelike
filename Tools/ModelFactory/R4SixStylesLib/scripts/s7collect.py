"""RoboRougelike six-style library, series 2 - INVENTORY + parts x styles MATRIX from the real QA files (no bpy needed).
usage: python s7collect.py W7 [OUT_JSON]
For every catalogue part (149) and every style: where the model is, QA status + failures, triangles, files present, contract source,
integration readiness. 06 = R41: blocks re-built without face couplings, modules re-built in the R41 vocabulary, the other
categories are the accepted R41 originals (source libraries, unchanged)."""
import os, sys, json, glob, csv
W7 = sys.argv[1]; OUTJ = sys.argv[2] if len(sys.argv) > 2 else os.path.join(W7, "qa", "matrix.json")
ST = ["1", "2", "3", "4", "5", "6"]
LAB = {"1": "01_CleanFuturistic", "2": "02_BrutalIndustrial", "3": "03_ArcadeLowPoly", "4": "04_GrittyIndustrial", "5": "05_ComicOutline", "6": "06_R41ModularTech"}


def jl(p):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return None


def files_of(d, base):
    have = {}
    for ext in (".fbx", ".glb", ".blend", "_colliders.glb", "_LOD1.fbx", "_LOD1.glb"):
        p = os.path.join(d, base + ext); have[ext] = os.path.exists(p)
    return have


rows = []
# ---- catalogue from the source libraries
src = os.path.join(W7, "src")
blocks = sorted(os.path.basename(p) for p in glob.glob(os.path.join(src, "R4Blocks", "R4B_*")) if os.path.isdir(p))
conns = sorted(os.path.basename(p) for p in glob.glob(os.path.join(src, "R4ConnectorRods1182", "R4C_*")) if os.path.isdir(p))
weps = sorted(os.path.basename(p) for p in glob.glob(os.path.join(src, "R4Weapons938", "R4W_*")) if os.path.isdir(p))
movs = sorted(os.path.basename(p) for p in glob.glob(os.path.join(src, "R4Movement940", "R4M_*")) if os.path.isdir(p))
whls = sorted(os.path.basename(p) for p in glob.glob(os.path.join(src, "R4Wheels", "R4M_*")) if os.path.isdir(p))
mods = sorted(os.path.basename(p) for p in glob.glob(os.path.join(src, "R4ModulesSleek1x1", "modules", "R4*")) + glob.glob(os.path.join(src, "R4ModulesSleek1x1", "world_traps", "R4*")) if os.path.isdir(p))
CAT = [("P0_block", b, "blocks") for b in blocks] + [("P0_connector", c, "connectors") for c in conns] + [("P1_weapon", w, "weapons") for w in weps] + \
      [("P2_movement", m, "movement") for m in movs] + [("P2_wheel", w, "wheels") for w in whls] + \
      [("P4_trap" if m.startswith("R4D_") else ("P4_deployer" if "Deployer" in m else "P3_module"), m, "modules") for m in mods]


def qa_entry(lib, pid, st):
    """-> dict(state, path, status, failures, tris, files)"""
    if lib in ("blocks", "connectors"):
        d = os.path.join(W7, "out", "s" + st, lib, pid)
        if st == "6" and lib == "connectors": d = os.path.join(src, "R4ConnectorRods1182", pid)
    elif lib == "modules":
        d = os.path.join(W7, "out", "s" + st, "modules", pid)
    else:
        d = os.path.join(W7, "out", "s" + st, lib, pid)
        if st == "6": d = os.path.join(src, {"weapons": "R4Weapons938", "movement": "R4Movement940", "wheels": "R4Wheels"}[lib], pid)
    q = jl(os.path.join(d, pid + "_QA.json"))
    if q is None: return dict(state="MISSING", path=os.path.relpath(d, W7))
    tris = q.get("triangles_total") or q.get("triangles") or (q.get("mesh") or {}).get("triangles")
    origin = "R41 original (source library, unchanged)" if (st == "6" and lib in ("connectors", "weapons", "movement", "wheels")) else "S7 build"
    if st == "6" and lib == "blocks": origin = "R41 rebuilt without face couplings (owner rule 2026-11-25)"
    if st == "6" and lib == "modules": origin = "S7 build in the R41 vocabulary (source modules were A_Sleek)"
    return dict(state="BUILT", origin=origin, path=os.path.relpath(d, W7), status=q.get("status"), failures=q.get("failures", []), tris=tris,
                tris_lod1=q.get("triangles_lod1") or (q.get("lod1") or {}).get("triangles"), files=files_of(d, pid), style=q.get("s7_style") or q.get("style"))


out = {"styles": LAB, "parts": []}
for (cat, pid, lib) in CAT:
    src_q = None
    for p in (os.path.join(src, {"blocks": "R4Blocks", "connectors": "R4ConnectorRods1182", "weapons": "R4Weapons938", "movement": "R4Movement940", "wheels": "R4Wheels"}.get(lib, "x"), pid, pid + "_QA.json"),
              os.path.join(src, "R4ModulesSleek1x1", "modules", pid, pid + "_QA.json"), os.path.join(src, "R4ModulesSleek1x1", "world_traps", pid, pid + "_QA.json")):
        src_q = src_q or jl(p)
    st_ = {st: qa_entry(lib, pid, st) for st in ST}
    src_t = (src_q or {}).get("triangles_total") or (src_q or {}).get("triangles") or ((src_q or {}).get("mesh") or {}).get("triangles")
    out["parts"].append(dict(category=cat, id=pid, lib=lib, source_tris=src_t, styles=st_))
# ---- summary per style
summ = {}
for st in ST:
    s = dict(total=0, built=0, passed=0, hold=0, missing=0)
    for p in out["parts"]:
        e = p["styles"][st]; s["total"] += 1
        if e["state"] == "MISSING": s["missing"] += 1; continue
        s["built"] += 1
        if e["status"] == "BLENDER_PASS": s["passed"] += 1
        else: s["hold"] += 1
    s["coverage_pct"] = round(100.0*s["passed"]/max(1, s["total"]), 1); summ[LAB[st]] = s
out["summary"] = summ
os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
json.dump(out, open(OUTJ, "w", encoding="utf-8"), indent=1)
with open(OUTJ.replace(".json", ".csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["category", "id", "source_tris"] + [f"{LAB[s]}_{k}" for s in ST for k in ("status", "tris", "failures")])
    for p in out["parts"]:
        r = [p["category"], p["id"], p["source_tris"]]
        for s in ST:
            e = p["styles"][s]; r += [e.get("status") or e["state"], e.get("tris"), ";".join(e.get("failures") or [])]
        w.writerow(r)
print("S7COLLECT", json.dumps(summ))
