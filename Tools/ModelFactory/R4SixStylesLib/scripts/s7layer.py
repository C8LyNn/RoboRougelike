# RoboRougelike six-style library, series 2 - the STYLE LAYER of the R41 build scripts.
# It is exec'd at the end of a COPY of r4lib.py (copies live in the experimental folder, the original libraries are untouched).
# The layer re-defines the palette and the primitive builders, so the unchanged build scripts (blocks #963, connectors #1182,
# weapons #939, movement #941, wheels) produce the SAME part - same nodes, pivots, clips, ports, cells, colliders and QA - in
# another construction language:
#   edge treatment (bevel width / segments / edge zone), facet count, shading, palette + zone mapping, bolts / rivets, hazard
#   marks, cutter (groove) colour, replaced plates (04) and the inverted-hull outline (05, separate *_Outline objects).
# Geometry only ever shrinks against the original primitive (bevels, inscribed polygons), so every clearance stays valid.
import os as _os, json as _json, math as _math, bmesh as _bm
from mathutils import Vector as _V, Matrix as _Mx

_CFG = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "s7cfg.json"), encoding="utf-8"))
S7 = str(_CFG["style"]); S7LIB = _CFG.get("lib", "")
S7LABEL = {"1": "S7 01 Clean Futuristic", "2": "S7 02 Brutal Industrial", "3": "S7 03 Arcade Low-Poly", "4": "S7 04 Gritty Industrial",
           "5": "S7 05 Comic Outline", "6": "S7 06 R41 Modular Tech"}[S7]
S7OUTLINE = float(_CFG.get("outline", 0.010)) if S7 == "5" else 0.0

# ------------------------------------------------------------------------------------------------ palettes (rgb, metallic, roughness[, emission])
import sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from s7pal import S7ZONES
S7MAP = {"Armor_Gunmetal": "base", "Armor_Dark": "dark", "Armor_Plate_Light": "plate", "Steel_Light": "metal", "TeamColor_Red": "team",
         "Hazard_Yellow": "hazard", "Energy_Hot": "glow", "Barrel_Heat": "heat", "Sensor_Eye_Red": "eye", "Muzzle_Flash": "flash"}
S7EDGE = {"1": None, "2": "edge", "3": "dark", "4": "bare", "5": "ink", "6": None}           # zone painted on the bevel faces
S7GROOVE = {"1": "groove", "2": "groove", "3": "dark", "4": "groove", "5": "ink", "6": "dark"}  # colour inside cut grooves / slots
S7P = {"1": dict(bk=1.25, bseg=2, smooth=40.0), "2": dict(bk=1.55, bseg=1, smooth=25.0), "3": dict(bk=1.6, bseg=1, smooth=None),
       "4": dict(bk=1.0, bseg=1, smooth=30.0), "5": dict(bk=1.2, bseg=1, smooth=35.0), "6": dict(bk=1.0, bseg=1, smooth=35.0)}
S7M = {}; S7Z = {}
_LOCKED_R41 = dict(LOCKED)


def _s7_mname(z): return "S%s_%s" % (S7, z)


def _s7_def(z):
    v = S7ZONES[S7][z]; d = dict(rgb=v[0], metal=v[1], rough=v[2])
    if len(v) > 3: d.update(emit=v[0], estr=v[3])
    return d


# the QA modules check every material against LOCKED: the locked table of this library copy IS the style palette.
# 06 R41 keeps the original locked R41 materials (Armor_Dark, Armor_Gunmetal, ...) so it stays identical to the source libraries.
if S7 != "6":
    LOCKED = {_s7_mname(z): _s7_def(z) for z in S7ZONES[S7]}
    LOCKED[_s7_mname("outline")] = dict(rgb=(0.006, 0.006, 0.012), metal=0.0, rough=1.0)
    FAMILY = {n: "style_" + n.split("_", 1)[1] for n in LOCKED}
    BANDS = {}      # R41 family-share bands are an R41 rule; the style library enforces "style-locked materials only"


def _s7_make(z):
    name = _s7_mname(z); d = LOCKED[name]; m = bpy.data.materials.new(name); m.use_nodes = True
    m.diffuse_color = (*d["rgb"], 1.0); m.metallic = d["metal"]; m.roughness = d["rough"]
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*d["rgb"], 1.0); b.inputs["Metallic"].default_value = d["metal"]; b.inputs["Roughness"].default_value = d["rough"]
    if d.get("emit"):
        b.inputs["Emission Color"].default_value = (*d["emit"], 1.0); b.inputs["Emission Strength"].default_value = d["estr"]
    if z == "outline": m.use_backface_culling = True
    m["s7_zone"] = z; m["s7_style"] = S7LABEL
    return m


_init_palette_r41 = init_palette


def init_palette():
    if S7 == "6": return _init_palette_r41()
    M.clear(); S7M.clear(); S7Z.clear()
    for z in list(S7ZONES[S7]) + ["outline"]:
        S7M[z] = _s7_make(z); S7Z[S7M[z].name] = z
    for n, z in S7MAP.items(): M[n] = S7M.get(z, S7M["base"])
    return M


def S7MAT(z):
    if z not in S7M: z = {"ink": "dark", "edge": "metal", "bare": "metal", "rust": "dark", "alt": "base", "olive": "base", "primer": "plate",
                          "groove": "dark", "sec": "plate"}.get(z, "base")
    return S7M[z]


def _s7_h(*a):
    s = 0
    for x in a:
        for ch in str(x): s = (s*131 + ord(ch)) % 1000003
    return (s*2654435761 % 4294967296)/4294967296.0


def _s7_role(col):
    """'cut' = difference cutters of a Part, 'part' = union / post-union pieces of a Part, 'body' = the node's base primitive"""
    n = col.name if col is not None else ""
    if n.startswith("_") and n.endswith("D"): return "cut"
    if n.startswith("_") and n[-1:] in ("U", "P"): return "part"
    return "body"


def _s7_pick(mat, col, name, key, size):
    """material actually used for one primitive: cutters get the groove colour, style 04 gets replaced / repainted plates"""
    z = S7Z.get(mat.name) if mat is not None else None
    if z is None: return mat
    if _s7_role(col) == "cut":
        if z == "dark":
            if S7 == "4" and _s7_h(name, key) < 0.16: return S7MAT("rust")
            return S7MAT(S7GROOVE[S7])
        return mat
    if S7 == "4" and size >= 0.05 and _s7_role(col) == "part":
        h = _s7_h(name, key)
        if z == "base": return S7MAT(["base", "base", "base", "alt", "olive", "primer"][int(h*6) % 6])
        if z == "plate": return S7MAT(["plate", "plate", "olive", "primer"][int(h*4) % 4])
    return mat


def _s7_edge_mat(mat, col):
    ez = S7EDGE[S7]
    if not ez or _s7_role(col) == "cut" or mat is None: return None
    z = S7Z.get(mat.name)
    if z in (None, "glow", "eye", "flash", "groove", "ink", "outline", "edge", "bare"): return None
    if S7 == "4" and z not in ("base", "alt", "olive", "primer", "plate", "team", "hazard"): return None
    if S7 == "2" and z not in ("base", "plate", "dark"): return None
    return S7MAT(ez)


def _s7_bw(bevel, dmin):
    """styled bevel width: wider chamfers only on chunky parts (source bevel >= 4 mm, part >= 30 mm thick); thin plates keep the
    source width, so the tuned boolean contacts of the R41 builders stay the same"""
    k = S7P[S7]["bk"]
    if k > 1.0 and (bevel < 0.004 or dmin < 0.030): k = 1.0
    return min(bevel*k, (0.25 if k > 1.0 else 0.45)*dmin)


def _s7_thin(bm):
    """smallest width of a convex solid (over its face normals)"""
    best = 1e9; vs = [v.co for v in bm.verts]
    for f in bm.faces:
        n = f.normal
        if n.length < 0.5: continue
        d = [v.dot(n) for v in vs]; best = min(best, max(d) - min(d))
    return best if best < 1e8 else 0.0


def _s7_bseg(seg, w=1.0, size=1.0):
    """chamfer styles: 1 segment; rounded styles: 2 segments only on wide edges (>= 6 mm) of big parts (>= 0.12 m), so the
    triangle budgets of the source parts hold"""
    if S7 in ("2", "3", "4", "6"): return 1
    # drives: many repeated wheels / rollers under one triangle budget -> the 2-segment rounding only on the big housings
    wmin, smin = (0.008, 0.30) if S7LIB == "movement" else (0.006, 0.12)
    return max(seg, S7P[S7]["bseg"]) if (w >= wmin and size >= smin) else max(seg, 1)


def _s7_seg(seg, r=0.05, col=None, closed=False):
    """03 low-poly facets. Never on difference cutters or rings: an inscribed polygon would make a hole / inner surface SMALLER
    and eat a clearance (outer surfaces only ever get smaller, which is always safe)"""
    if S7 == "3":
        if closed or _s7_role(col) == "cut": return seg
        if S7LIB in ("wheels", "movement") and r >= 0.05: return seg
        return max(6, seg//2) if seg >= 12 else seg
    return seg


def _s7_sound(bm):
    for e in bm.edges:
        if len(e.link_faces) != 2: return False
    for f in bm.faces:
        if f.calc_area() < 1e-10: return False
    return True


def _s7_bevel(bm, edges_fn, w, seg):
    """bevel the edges chosen by edges_fn(bm); falls back to 1 segment, then to no bevel, if the result is not a sound solid.
    Returns (bm, bevel faces) - bm may be a different (fallback) bmesh."""
    if w <= 1e-5: return bm, []
    for sg in ([seg, 1] if seg > 1 else [seg]):
        work = bm.copy(); es = edges_fn(work)
        if not es: work.free(); return bm, []
        try:
            r = _bm.ops.bevel(work, geom=es, offset=w, offset_type='OFFSET', segments=sg, profile=0.5, affect='EDGES', clamp_overlap=True)
            if _s7_sound(work):
                bm.free(); return work, list(r.get("faces", []))
        except Exception:
            pass
        work.free()
    return bm, []


def _s7_finish(bm, name, mat, col, emat=None, bev=()):
    has_e = emat is not None and len(bev) > 0
    if has_e:
        for f in bm.faces: f.material_index = 0
        for f in bev:
            if f.is_valid: f.material_index = 1
    _bm.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    _bm.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    if has_e: me.materials.append(emat)
    ob = bpy.data.objects.new(name, me); col.objects.link(ob); return ob


_o_box, _o_cyl, _o_cone, _o_revolve, _o_hull, _o_hexbolt, _o_hazard, _o_shade = box, cyl, cone, revolve, hull, hexbolt, hazard_strip, shade_and_uv


def _k3(p): return (round(p[0], 3), round(p[1], 3), round(p[2], 3))


def box(name, x0, x1, y0, y1, z0, z1, mat, col, bevel=0.0, seg=1, _raw=False):
    if _raw or S7 == "6": return _o_box(name, x0, x1, y0, y1, z0, z1, mat, col, bevel=bevel, seg=seg)
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    bm = _bm.new(); _bm.ops.create_cube(bm, size=1.0)
    sx, sy, sz = x1 - x0, y1 - y0, z1 - z0; c = ((x0 + x1)/2, (y0 + y1)/2, (z0 + z1)/2)
    _bm.ops.transform(bm, verts=bm.verts, matrix=_Mx.Translation(c) @ _Mx.Diagonal((sx, sy, sz, 1)))
    m2 = _s7_pick(mat, col, name, _k3(c), max(sx, sy, sz)); bev = []; em = None
    if bevel > 0:
        w = _s7_bw(bevel, min(sx, sy, sz))
        bm, bev = _s7_bevel(bm, lambda b: list(b.edges), w, _s7_bseg(seg, w, max(sx, sy, sz)) if _s7_role(col) != "cut" else seg); em = _s7_edge_mat(m2, col)
    return _s7_finish(bm, name, m2, col, em, bev)


def cyl(name, r, p0, p1, mat, col, seg=16, bevel=0.0, _raw=False):
    if _raw or S7 == "6": return _o_cyl(name, r, p0, p1, mat, col, seg=seg, bevel=bevel)
    L_ = (_V(p1) - _V(p0)).length; n = _s7_seg(seg, r, col)
    bm = _bm.new(); _bm.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=r, radius2=r, depth=L_)
    c = (_V(p0) + _V(p1))/2; m2 = _s7_pick(mat, col, name, _k3(c), max(2*r, L_)); bev = []; em = None
    if bevel > 0:
        w = min(_s7_bw(bevel, min(2*r, L_)), 0.4*r, 0.4*L_)
        bm, bev = _s7_bevel(bm, lambda b: [e for e in b.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-7], w, _s7_bseg(1, w, max(2*r, L_)) if _s7_role(col) != "cut" else 1)
        em = _s7_edge_mat(m2, col)
    _orient(bm, p0, p1)
    return _s7_finish(bm, name, m2, col, em, bev)


def cone(name, r0, r1, p0, p1, mat, col, seg=16, _raw=False):
    if _raw or S7 == "6": return _o_cone(name, r0, r1, p0, p1, mat, col, seg=seg)
    c = (_V(p0) + _V(p1))/2
    return _o_cone(name, r0, r1, p0, p1, _s7_pick(mat, col, name, _k3(c), max(r0, r1)*2), col, seg=_s7_seg(seg, max(r0, r1), col))


def revolve(name, prof, mat, col, seg, p0=(0, 0, 0), p1=(0, 0, 1), closed_ring=False, local=False, _raw=False):
    if _raw or S7 == "6": return _o_revolve(name, prof, mat, col, seg, p0, p1, closed_ring, local)
    rmax = max(p[0] for p in prof); c = (_V(p0) + _V(p1))/2 if not local else _V((0, 0, sum(p[1] for p in prof)/len(prof)))
    return _o_revolve(name, prof, _s7_pick(mat, col, name, _k3(c), 2*rmax), col, _s7_seg(seg, rmax, col, closed_ring or min(p[0] for p in prof) > 1e-6), p0, p1, closed_ring, local)


def tube(name, r_out, r_in, p0, p1, mat, col, seg=16, _raw=False):
    L_ = (_V(p1) - _V(p0)).length
    return revolve(name, [(r_in, -L_/2), (r_out, -L_/2), (r_out, L_/2), (r_in, L_/2)], mat, col, seg, p0, p1, closed_ring=True, _raw=_raw)


def hull(name, pts, mat, col, bevel=0.0, seg=1, _raw=False):
    if _raw or S7 == "6": return _o_hull(name, pts, mat, col, bevel=bevel, seg=seg)
    bm = _bm.new(); vs = [bm.verts.new(p) for p in pts]
    res = _bm.ops.convex_hull(bm, input=vs)
    junk = list({g for g in res.get("geom_interior", []) + res.get("geom_unused", []) if isinstance(g, _bm.types.BMVert) and g.is_valid})
    if junk: _bm.ops.delete(bm, geom=junk, context='VERTS')
    _bm.ops.dissolve_limit(bm, angle_limit=_math.radians(0.5), verts=list(bm.verts), edges=list(bm.edges))
    lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]
    c = [(lo[i] + hi[i])/2 for i in range(3)]; m2 = _s7_pick(mat, col, name, _k3(c), max(hi[i] - lo[i] for i in range(3))); bev = []; em = None
    if bevel > 0:
        w = _s7_bw(bevel, _s7_thin(bm))
        bm, bev = _s7_bevel(bm, lambda b: [e for e in b.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > _math.radians(18.0)],
                            w, _s7_bseg(seg, w, max(hi[i] - lo[i] for i in range(3))) if _s7_role(col) != "cut" else seg)
        em = _s7_edge_mat(m2, col)
    return _s7_finish(bm, name, m2, col, em, bev)


def hexbolt(name, p0, p1, mat, col, r=0.005):
    """bolts in the style's vocabulary. Every style bolt fits inside the source bolt (hexagon, circumradius r, same height) and
    starts 1-1.5 mm INSIDE the surface it sits on (welded volume contact instead of a tangent face, which can leave the
    EXACT boolean non-manifold on curved parts)"""
    if S7 == "6": return _o_hexbolt(name, p0, p1, mat, col, r=r)
    a, b = _V(p0), _V(p1); d = b - a; L_ = d.length
    if L_ < 1e-6: return _o_hexbolt(name, p0, p1, mat, col, r=r)
    e = d.normalized()*min(0.0015, 0.3*L_); a0 = tuple(a - e)
    if S7 == "1": return cyl(name, r*0.84, a0, tuple(a + d*0.45), S7MAT("plate"), col, seg=16, _raw=True)              # flush round cap
    if S7 == "2":          # hex flange + hex head as ONE solid (callers may transform the returned object, e.g. rot_z(made, k))
        Lw = (b - _V(a0)).length; c0 = -Lw/2
        return revolve(name, [(0.0, c0), (r*0.86, c0), (r*0.86, c0 + 0.35*Lw), (r*0.72, c0 + 0.35*Lw), (r*0.72, Lw/2), (0.0, Lw/2)],
                       S7MAT("metal"), col, 6, a0, p1, _raw=True)
    if S7 == "3": return cyl(name, r, a0, tuple(a + d*0.55), S7MAT("dark"), col, seg=6, _raw=True)                     # low chunky stud
    if S7 == "4":
        h = _s7_h(name, *_k3(a))
        if h < 0.30: return cone(name, r*0.86, r*0.45, a0, tuple(a + d*0.7), S7MAT("bare"), col, seg=8, _raw=True)      # dome rivet
        if h < 0.38: return cyl(name, r*0.70, a0, tuple(a + d*0.15), S7MAT("dark"), col, seg=8, _raw=True)             # lost bolt (stub)
        return cyl(name, r, a0, p1, S7MAT("metal"), col, seg=6, _raw=True)
    return cone(name, r*0.86, r*0.55, a0, tuple(a + d*0.75), S7MAT("metal"), col, seg=12, _raw=True)                  # 05 round rivet


def hazard_strip(prefix, x0, x1, f0, f1, z0, z1, col_plate, col_cut, n=6):
    if S7 == "6": return _o_hazard(prefix, x0, x1, f0, f1, z0, z1, col_plate, col_cut, n=n)
    if S7 == "1":                                                                                                      # navy plate + one light line
        box(prefix + "_plate", x0, x1, F(f0), F(f1), z0, z1, S7MAT("team"), col_plate, _raw=True); cm = (f0 + f1)/2
        box(prefix + "_line", x0 + 0.004, x1 - 0.004, F(cm - 0.0012), F(cm + 0.0012), z1 - 0.001, z1 + 0.0006, S7MAT("glow"), col_plate, _raw=True)
        return
    if S7 == "3": n = max(2, n//2)
    box(prefix + "_plate", x0, x1, F(f0), F(f1), z0, z1, S7MAT("hazard"), col_plate, _raw=True)
    w = (x1 - x0)/n
    for i in range(n):
        if S7 == "4" and _s7_h(prefix, i, x0) < 0.3: continue                                                          # chipped paint
        xa = x0 + i*w
        hull(prefix + "_chev", [(xx, F(ff), z) for (xx, ff) in ((xa, f0 + 0.0005), (xa + w*0.5, f0 + 0.0005), (xa + w, f1 - 0.0005), (xa + w*0.5, f1 - 0.0005))
                                 for z in (z1 - 0.001, z1 + 0.001)], S7MAT("ink" if S7 == "5" else "dark"), col_plate, _raw=True)


_o_boolean_build = boolean_build
S7BOOL = {"exact": 0, "manifold_fallback": 0, "unsound_kept": 0}


def _s7_unsound(me):
    """non-manifold edges + zero-area faces: an EXACT result full of slivers is no longer taken as sound (the MANIFOLD solver is
    tried for that pass too and the cleaner result is kept)"""
    bm = _bm.new(); bm.from_mesh(me)
    # measured on the TRIANGULATED result: EXACT n-gons with collinear T-junction vertices only show their slivers once split
    _bm.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')
    n = sum(1 for e in bm.edges if len(e.link_faces) != 2) + sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    bm.free(); return n


def boolean_build(target, union_col, diff_col, post_col=None):
    """the R41 three-pass assembly (EXACT solver, material transfer) - if a pass leaves a non-manifold result the same pass is
    redone with the MANIFOLD solver from the state before it (Blender 4.5+), then the source clean-up runs unchanged"""
    if S7 == "6": return _o_boolean_build(target, union_col, diff_col, post_col)
    solvers = [i.identifier for i in bpy.types.BooleanModifier.bl_rna.properties['solver'].enum_items]
    for col, op in ((union_col, 'UNION'), (diff_col, 'DIFFERENCE'), (post_col, 'UNION')):
        if col is None: continue
        if not col.objects:
            bpy.data.collections.remove(col); continue
        pre = target.data.copy(); best = None
        for solver in ['EXACT'] + (['MANIFOLD'] if 'MANIFOLD' in solvers else []):
            if best is not None:
                old = target.data; target.data = pre.copy(); bpy.data.meshes.remove(old)
            mod = target.modifiers.new(op, 'BOOLEAN'); mod.operation = op; mod.operand_type = 'COLLECTION'; mod.collection = col; mod.solver = solver
            if hasattr(mod, "material_mode"): mod.material_mode = 'TRANSFER'
            if solver == 'EXACT' and hasattr(mod, "use_hole_tolerant"): mod.use_hole_tolerant = True
            dg = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(target.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
            target.modifiers.remove(mod); old = target.data; target.data = me; bpy.data.meshes.remove(old)
            bad = _s7_unsound(me)
            if best is None or bad < best[1]:
                if best is not None: bpy.data.meshes.remove(best[0])
                best = (me.copy(), bad, solver)
            if bad == 0: break
        old = target.data; target.data = best[0]; bpy.data.meshes.remove(old); bpy.data.meshes.remove(pre)
        S7BOOL["exact" if best[2] == 'EXACT' else "manifold_fallback"] += 1
        if best[1]: S7BOOL["unsound_kept"] += 1; log("[S7] boolean left %d unsound edges on %s (%s)" % (best[1], target.name, best[2]))
        for o in list(col.objects):
            m = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if m.users == 0: bpy.data.meshes.remove(m)
        bpy.data.collections.remove(col)
    # source clean-up (empty collections -> no boolean pass, only the clean-up below). If it makes a sound mesh unsound (its merge
    # distance can weld two surfaces that pass within 0.01 mm), the pre-clean-up mesh is kept and only triangulated.
    pre = target.data.copy(); bad0 = _s7_unsound(pre)
    e = bpy.data.collections.new("_s7_emptyU"); d = bpy.data.collections.new("_s7_emptyD")
    _o_boolean_build(target, e, d, None)
    if _s7_unsound(target.data) > bad0:
        old = target.data; target.data = pre; bpy.data.meshes.remove(old)
        bm = _bm.new(); bm.from_mesh(target.data)
        _s7_tri_safe(bm)
        _bm.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(target.data); bm.free()
        log("[S7] %s: source clean-up skipped (it welded separate surfaces)" % target.name)
    else:
        bpy.data.meshes.remove(pre)
    _s7_degenerate(target)


def _s7_tri_safe(bm):
    """triangulate the EXACT n-gons (they carry collinear T-junction vertices on their borders) and flip every zero-area
    triangle away INSIDE its own n-gon: only edges between two triangles of the same source face are rotated (coplanar, the
    shape never changes) - the old plain triangulation left thousands of slivers for the collapse fallback"""
    lay = bm.faces.layers.int.get("_s7o") or bm.faces.layers.int.new("_s7o")
    for i, f in enumerate(bm.faces): f[lay] = i
    _bm.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')
    for _ in range(40):
        bad = [f for f in bm.faces if f.is_valid and f.calc_area() < 1e-10]
        if not bad: break
        moved = 0
        for f in bad:
            if not f.is_valid: continue
            for e in sorted(f.edges, key=lambda e: -e.calc_length()):
                lf = list(e.link_faces)
                if len(lf) != 2 or lf[0][lay] != lf[1][lay]: continue
                o = lf[0][lay]
                try:
                    ne = _bm.utils.edge_rotate(e, True)
                except Exception: ne = None
                if ne:
                    for g in ne.link_faces: g[lay] = o
                    moved += 1; break
        if not moved: break
    bm.faces.layers.int.remove(lay)


def _s7_degenerate(target):
    """last resort for needle / zero-area triangles left by the source clean-up: rotate the long edge, else collapse the short one
    (only when it is shorter than 1 mm, so the shape never moves by more than half a millimetre)"""
    bm = _bm.new(); bm.from_mesh(target.data); fixed = 0
    for _ in range(4):
        bad = [f for f in bm.faces if f.is_valid and f.calc_area() < 1e-10]
        if not bad: break
        for f in bad:
            if not f.is_valid: continue
            es = sorted(f.edges, key=lambda e: e.calc_length())
            try:
                if len(es[-1].link_faces) == 2 and _bm.utils.edge_rotate(es[-1], True): fixed += 1; continue
            except Exception: pass
            if es[0].is_valid and es[0].calc_length() < 0.002:
                try: _bm.ops.collapse(bm, edges=[es[0]]); fixed += 1; continue
                except Exception: pass
            if f.is_valid and len(f.verts) == 3:      # long collinear needle: dissolve the vertex that lies on the opposite edge
                vs = list(f.verts)
                def ang(v):
                    o = [w for w in vs if w != v]; a_ = o[0].co - v.co; b_ = o[1].co - v.co
                    return a_.angle(b_) if a_.length > 1e-9 and b_.length > 1e-9 else 0.0
                mid = max(vs, key=ang)
                try: _bm.ops.dissolve_verts(bm, verts=[mid]); fixed += 1
                except Exception: pass
        _bm.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')
    left = [f for f in bm.faces if f.is_valid and f.calc_area() < 1e-10]
    if left:                                  # a triangle collapsed onto one point by the passes above: dissolve it for good
        _bm.ops.dissolve_degenerate(bm, dist=1e-6, edges=list({e for f in left for e in f.edges}))
        _bm.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')
        fixed += len(left)
    wire = [e for e in bm.edges if not e.link_faces]
    if wire: _bm.ops.delete(bm, geom=wire, context='EDGES'); fixed += len(wire)
    bnd = [e for e in bm.edges if len(e.link_faces) == 1]
    if bnd and len(bnd) <= 24:                # a small hole left by a collapse: close it (planar loops of at most 8 edges)
        r = _bm.ops.holes_fill(bm, edges=bnd, sides=8)
        nf = [f for f in r.get("faces", []) if f.is_valid]
        if nf: _bm.ops.triangulate(bm, faces=[f for f in nf if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY'); fixed += len(nf)
    lone = [v for v in bm.verts if not v.link_faces]
    if lone: _bm.ops.delete(bm, geom=lone, context='VERTS')
    _bm.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(target.data); bm.free()
    if fixed: log("[S7] %s: %d degenerate faces / loose edges repaired" % (target.name, fixed))


def _s7_slot(me, mat):
    for i, m in enumerate(me.materials):
        if m == mat: return i
    me.materials.append(mat); return len(me.materials) - 1


def _s7_repaint(ob):
    """04: every large flat face (per grid cell) is a separately replaced / repainted plate"""
    me = ob.data
    if not me.materials: return 0
    zi = {i: S7Z.get(m.name) for i, m in enumerate(me.materials) if m}
    bm = _bm.new(); bm.from_mesh(me); groups = {}
    for f in bm.faces:
        if zi.get(f.material_index) != "base": continue
        n = f.normal; c = f.calc_center_median(); d = n.dot(f.verts[0].co)
        cell = tuple(int(_math.floor(c[i]/0.55 + 0.5)) if abs(n[i]) < 0.5 else 0 for i in range(3))
        groups.setdefault((round(n.x, 2), round(n.y, 2), round(n.z, 2), round(d, 3)) + cell, []).append(f)
    pick = {}
    for k, fs in groups.items():
        if sum(f.calc_area() for f in fs) < 0.012: continue
        fset = set(fs); curved = False
        for f in fs:                                   # a facet of a curved surface (soft edge to a neighbour) is not a plate
            for e in f.edges:
                o = [g for g in e.link_faces if g not in fset]
                if o and len(e.link_faces) == 2 and e.calc_face_angle(0.0) < _math.radians(20.0): curved = True; break
            if curved: break
        if curved: continue
        z = ["base", "base", "alt", "olive", "primer", "alt"][int(_s7_h(ob.name, k)*6) % 6]
        if z != "base": pick[k] = z
    if not pick: bm.free(); return 0
    idx = {z: _s7_slot(me, S7MAT(z)) for z in set(pick.values())}
    for k, z in pick.items():
        for f in groups[k]: f.material_index = idx[z]
    bm.to_mesh(me); bm.free(); return len(pick)


def shade_and_uv(ob):
    if S7 == "4": _s7_repaint(ob)
    _o_shade(ob)
    me = ob.data; sm = S7P[S7]["smooth"]
    if sm is None:
        for p_ in me.polygons: p_.use_smooth = False
    elif abs(sm - 35.0) > 1e-6:
        try: me.set_sharp_from_angle(angle=_math.radians(sm))
        except Exception: pass


def s7_outline(o, width=None, parent_to_self=False):
    """05: inverted-hull contour as a separate object (render-only shell, back-face culled ink material). Returns the object."""
    width = S7OUTLINE if width is None else width
    if width <= 0 or o.type != 'MESH' or not len(o.data.polygons): return None
    src = _bm.new(); src.from_mesh(o.data); _bm.ops.remove_doubles(src, verts=src.verts, dist=1e-5); src.normal_update()
    nrm = {tuple(round(c, 5) for c in v.co): v.normal.copy() for v in src.verts}; src.free()
    bm = _bm.new(); bm.from_mesh(o.data)
    for v in bm.verts:
        v.co += nrm.get(tuple(round(c, 5) for c in v.co), v.normal)*width
    _bm.ops.reverse_faces(bm, faces=bm.faces[:])
    for f in bm.faces: f.material_index = 0; f.smooth = True
    me = bpy.data.meshes.new(o.name + "_Outline"); bm.to_mesh(me); bm.free()
    me.materials.clear(); me.materials.append(S7MAT("outline"))
    ol = bpy.data.objects.new(o.name + "_Outline", me)
    for c_ in o.users_collection: c_.objects.link(ol)
    if parent_to_self:
        ol.parent = o; ol.matrix_parent_inverse = _Mx.Identity(4); ol.matrix_basis = _Mx.Identity(4)
    else:
        ol.parent = o.parent; ol.matrix_parent_inverse = o.matrix_parent_inverse.copy(); ol.matrix_basis = o.matrix_basis.copy()
    ol["s7_role"] = "outline (render-only inverted hull, back-face culled; optional in Unity if a shader outline is used)"
    return ol


log("[S7] style layer active:", S7LABEL, "lib", S7LIB)
