"""RoboRougelike six-style library, series 2 - writes the per-style REGISTRY (part kind -> exported GLB) and the BOARD specs.
usage: python s7prep.py W7 W6"""
import os, sys, json, glob
W7, W6 = sys.argv[1], sys.argv[2]
LAB = {"1": "01_CleanFuturistic", "2": "02_BrutalIndustrial", "3": "03_ArcadeLowPoly", "4": "04_GrittyIndustrial", "5": "05_ComicOutline", "6": "06_R41ModularTech"}
SRC = {"connectors": "R4ConnectorRods1182", "weapons": "R4Weapons938", "movement": "R4Movement940", "wheels": "R4Wheels"}
ORTHO = {"blocks": 2.3, "connectors": 3.6, "weapons": 1.5, "movement": 1.9, "wheels": 2.4, "modules": 1.0, "env": 3.8}
os.makedirs(os.path.join(W7, "qa", "board_specs"), exist_ok=True)
summary = {}
for st in LAB:
    reg = {}
    for lib in ("blocks", "connectors", "weapons", "movement", "wheels", "modules", "env"):
        root = os.path.join(W7, "out", "s" + st, lib)
        if st == "6" and lib in SRC: root = os.path.join(W7, "src", SRC[lib])
        items = []
        for d in sorted(glob.glob(os.path.join(root, "R4*"))):
            pid = os.path.basename(d); g = os.path.join(d, pid + ".glb")
            if os.path.isdir(d) and os.path.exists(g): reg[pid] = g; items.append([pid, g])
        json.dump({"items": items, "ortho": ORTHO[lib], "res": 640}, open(os.path.join(W7, "qa", "board_specs", "s%s_%s.json" % (st, lib)), "w"), indent=0)
        summary["s%s_%s" % (st, lib)] = len(items)
    for hid in ("R4W_Basic", "R4M_Wheel", "R4X_FlyingDroneDeployer", "FlyingDrone"):
        g = os.path.join(W6, "f1", "models", LAB[st], hid, hid + ".glb")
        if os.path.exists(g): reg["HERO_" + hid] = g
    json.dump(reg, open(os.path.join(W7, "qa", "registry_s%s.json" % st), "w"), indent=0)
    summary["reg_s" + st] = len(reg)
# sources ("before"): R4Blocks originals (with the face couplings) and the A_Sleek modules
for lib, roots in (("blocks", [os.path.join(W7, "src", "R4Blocks")]), ("modules", [os.path.join(W7, "src", "R4ModulesSleek1x1", "modules"), os.path.join(W7, "src", "R4ModulesSleek1x1", "world_traps")])):
    items = []
    for root in roots:
        for d in sorted(glob.glob(os.path.join(root, "R4*"))):
            pid = os.path.basename(d); g = os.path.join(d, pid + ".glb")
            if os.path.isdir(d) and os.path.exists(g): items.append([pid, g])
    json.dump({"items": items, "ortho": ORTHO[lib], "res": 640}, open(os.path.join(W7, "qa", "board_specs", "s0_%s.json" % lib), "w"), indent=0)
    summary["s0_" + lib] = len(items)
print(json.dumps(summary))
