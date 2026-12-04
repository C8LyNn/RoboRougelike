# RoboRougelike six-style library, series 2 - P5 TIER CONCEPT T1 / T2 / T3 (Mk I / Mk II / Mk III).
# A tier never changes geometry, nodes, pivots or dimensions: it is a MATERIAL SET over the same mesh (shared by every part of the
# style), so tiers cost no extra meshes and swap per vehicle in one material remap:
#   T2 = "lit seams": the style's groove / chamfer colour becomes its energy colour (Comic: accent colour), worn repaints cleaned;
#   T3 = T2 + premium trim on metal / edges (style-specific) and a stronger glow.
# usage: blender -b --factory-startup --python s7tiers.py -- OUT_DIR SPEC_JSON   (SPEC: {"style": "2", "items": [[tag, glb], ...], "ortho": 1.6})
import sys, os, json
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s7rig
from s7pal import S7ZONES, GLOW_K
a = sys.argv[sys.argv.index("--") + 1:]; OUT, SPEC = a[0], json.load(open(a[1])); ST = str(SPEC["style"]); os.makedirs(OUT, exist_ok=True)
GLOW = S7ZONES[ST]["glow"][0]
GOLD = ((0.80, 0.58, 0.22), 1.0, 0.20); CHROME = ((0.75, 0.76, 0.78), 1.0, 0.10); BRASS = ((0.66, 0.45, 0.16), 1.0, 0.25)
E = lambda rgb, k=1.0: (rgb, 0.0, 0.3, k)          # emissive zone (rgb, metal, rough, strength factor)
TIERS = {
 "1": {"T2": {"groove": E(GLOW)}, "T3": {"groove": E(GLOW, 1.5), "metal": GOLD, "dark": ((0.02, 0.022, 0.026), 0.9, 0.10), "glow": E(GLOW, 1.6)}},
 "2": {"T2": {"groove": E(GLOW)}, "T3": {"groove": E(GLOW, 1.5), "edge": BRASS, "base": ((0.035, 0.036, 0.04), 1.0, 0.22), "glow": E(GLOW, 1.6)}},
 "3": {"T2": {"dark": ((0.30, 0.62, 0.02), 0.0, 0.6)}, "T3": {"dark": ((0.30, 0.62, 0.02), 0.0, 0.6), "base": ((0.95, 0.70, 0.15), 0.8, 0.25), "glow": E(GLOW, 1.6)}},
 "4": {"T2": {"alt": S7ZONES["4"]["base"], "olive": S7ZONES["4"]["base"], "primer": S7ZONES["4"]["base"], "rust": S7ZONES["4"]["groove"]},
       "T3": {"alt": S7ZONES["4"]["base"], "olive": S7ZONES["4"]["base"], "primer": S7ZONES["4"]["base"], "rust": E(GLOW), "groove": E(GLOW), "bare": CHROME,
              "base": ((0.30, 0.035, 0.022), 0.4, 0.45)}},
 "5": {"T2": {"sec": S7ZONES["5"]["team"]}, "T3": {"sec": S7ZONES["5"]["team"], "metal": ((0.95, 0.65, 0.10), 0.9, 0.25), "glow": E(GLOW, 1.6)}},
 "6": {"T2": {"plate": ((0.55, 0.62, 0.68), 0.9, 0.25)}, "T3": {"plate": ((0.55, 0.62, 0.68), 0.9, 0.25), "metal": GOLD, "glow": E(GLOW, 2.0)}},
}
R41Z = {"Armor_Gunmetal": "base", "Armor_Dark": "dark", "Armor_Plate_Light": "plate", "Steel_Light": "metal", "TeamColor_Red": "team", "Hazard_Yellow": "hazard", "Energy_Hot": "glow"}


def zone_of(m):
    n = m.name.split(".")[0]
    if n.startswith("S%s_" % ST): return n.split("_", 1)[1]
    return R41Z.get(n)


def setmat(m, v):
    b = m.node_tree.nodes.get("Principled BSDF") if m.use_nodes else None
    if b is None: return
    rgb, met, rou = v[0], v[1], v[2]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Metallic"].default_value = met; b.inputs["Roughness"].default_value = rou
    if len(v) > 3:
        b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = GLOW_K[ST]*v[3]


man = {"style": ST, "rule": "tiers = material sets over the same meshes; geometry, nodes, pivots, dimensions unchanged", "remaps": TIERS[ST], "renders": []}
for tag, glb in SPEC["items"]:
    if not os.path.exists(glb): continue
    for tier in ("T1", "T2", "T3"):
        bpy.ops.wm.read_factory_settings(use_empty=True); scn = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=glb); scn.frame_set(1)
        if tier != "T1":
            for m in bpy.data.materials:
                z = zone_of(m)
                if z in TIERS[ST][tier]: setmat(m, TIERS[ST][tier][z])
        ms = [o for o in scn.objects if o.type == 'MESH' and "Outline" not in o.name and max(o.matrix_world.to_scale()) > 0.01]
        for o in scn.objects:
            if o.type == 'MESH' and max(o.matrix_world.to_scale()) <= 0.01: o.hide_render = True
        vs = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
        lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
        cam = s7rig.setup(scn, 560, 560); p = os.path.join(OUT, f"{tag}_s{ST}_{tier}.jpg")
        s7rig.shoot(scn, cam, (lo + hi)/2, s7rig.V34F, 12.0, p, ortho=SPEC.get("ortho", 1.6)); man["renders"].append(os.path.basename(p))
json.dump(man, open(os.path.join(OUT, f"tiers_s{ST}.json"), "w"), indent=1, default=str)
print("S7TIERS_DONE", ST, len(man["renders"]))
