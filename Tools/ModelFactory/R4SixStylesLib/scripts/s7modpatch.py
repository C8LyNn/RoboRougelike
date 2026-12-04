# RoboRougelike six-style library, series 2 - style materials for the source module builder (exec'd in a COPY of build_modules.py).
# Paint zones of the style mesh sources are the style material names (S<n>_<zone>, 06: the locked R41 names) + one glow material
# per function colour; everything else in build_modules.py (QA, exports, LOD1, renders, re-import) runs unchanged.
import json as _j, os as _o, sys as _s
_s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
from s7pal import S7ZONES as _Z7, LABEL as _LAB, GLOW_TAGS as _GT, GLOW_K as _GK
import mkit as _K7
_ST = _K7.ST; S7LABEL = _LAB[_ST]
_zones = sorted(_Z7[_ST]) + ["outline"]
_ZONE_OF = {_K7.mname(z): z for z in _zones}; _ZONE_OF.update({_K7.mname("glow_" + t): "glow_" + t for t in _GT})
ZONE_ORDER = sorted(_ZONE_OF)


def make_zone_material(zone, src):
    z = _ZONE_OF[zone]; m = bpy.data.materials.new(zone); m.use_nodes = True; b = m.node_tree.nodes.get("Principled BSDF")
    if z.startswith("glow_"):
        gl = _GT[z[5:]]; rgb = [c*0.55 for c in gl]; metal, rough = 0.0, 0.40
        b.inputs["Emission Color"].default_value = (*gl, 1.0); b.inputs["Emission Strength"].default_value = _GK[_ST]; m["emissive_default"] = gl
    else:
        v = _Z7[_ST].get(z, ((0.006, 0.006, 0.012), 0.0, 1.0)); rgb, metal, rough = v[0], v[1], v[2]
        if len(v) > 3: b.inputs["Emission Color"].default_value = (*v[0], 1.0); b.inputs["Emission Strength"].default_value = v[3]
        if z == "outline": m.use_backface_culling = True
    m.diffuse_color = (*rgb, 1.0); m.metallic = metal; m.roughness = rough
    b.inputs["Base Color"].default_value = (*rgb, 1.0); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    m["paint_zone"] = z; m["s7_style"] = S7LABEL
    return m

# style variants: one source render view (3/4 front); the neutral boards render every part in all styles with one rig (s7board.py)
VIEWS = (("34front", (1.0, -1.25, 0.85)),)
