# RoboRougelike six-style library, series 2 - FACE LANGUAGE of the blocks (#963) and connectors (#1182) per style.
# exec'd in a COPY of build_blocks.py / build_connectors.py right before their main loop (after the s7layer copy of r4lib is loaded).
# Re-defines port_pattern / seam_frame / panel / full_face_ports and wraps export / reimport_check. Contract kept:
#   * every contact face stays FLAT and FLUSH: only grooves, pockets and flush inlays (top <= 0.4 mm below the face) are cut into it,
#     details (bolts, rivets, glow strips, couplings) sit inside the pockets below the face plane; nothing ever leaves the cells;
#   * every detail is welded into the solid (no floating shells); ports, cells, sockets, colliders are those of the source script.
import math as _m
from mathutils import Vector as _V, Matrix as _X

S7 = L.S7; S7MAT = L.S7MAT; _h = L._s7_h; GRV = L.S7GROOVE[S7]
# owner's rule (2026-11-25): ordinary construction blocks carry NO round coupling marks on their faces - the ports stay logical
# (Port_* empties, contact-patch QA); connectors keep the mark because it shows where a part mounts.
PORT_MARKS = L.S7LIB != "blocks"
if L.S7LIB == "blocks" and "cyl" in globals():
    # same rule (repeated by the owner 2026-12-04): the small round dome cap / cone tip of the source blocks loses its contrast
    # colour and takes the body material - geometry, silhouette, cells and ports unchanged, no round mark left on a block
    _cyl_src = cyl

    def cyl(name, *a, **k):
        if name in ("dome_cap", "cone_tip") and len(a) >= 4:
            a = list(a); a[3] = M["Armor_Gunmetal"]
        return _cyl_src(name, *a, **k)
_seam_r41 = seam_frame
_panel_r41 = globals().get("panel")
if L.S7LIB == "connectors" and S7 != "6":
    # strut node: the source chamfer width (22 mm) - the style factor made the chamfer almost coplanar with the dark edge
    # prisms of the node (02: 34 mm, 03: 35 mm), and the EXACT union of near-coplanar faces left thousands of slivers
    _hull_src = hull

    def hull(name, pts, mat, col, bevel=0.0, seg=1, _raw=False):
        if name == "strut_node" and bevel > 0: bevel = bevel/max(1.0, L.S7P[S7]["bk"])
        return _hull_src(name, pts, mat, col, bevel=bevel, seg=seg, _raw=_raw)


def _k(c, n=(0, 0, 0)): return (round(c[0], 3), round(c[1], 3), round(c[2], 3), round(n[0], 2), round(n[1], 2), round(n[2], 2))


def _off2(P, g):
    """convex CCW 2D polygon offset inwards by g"""
    n = len(P); L_ = []
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]; dx, dy = b[0] - a[0], b[1] - a[1]; l = _m.hypot(dx, dy) or 1.0
        nx, ny = -dy/l, dx/l; L_.append((a[0] + nx*g, a[1] + ny*g, dx, dy))
    out = []
    for i in range(n):
        x1, y1, dx1, dy1 = L_[i - 1]; x2, y2, dx2, dy2 = L_[i]; det = dx1*dy2 - dy1*dx2
        if abs(det) < 1e-12: out.append((x2, y2)); continue
        t = ((x2 - x1)*dy2 - (y2 - y1)*dx2)/det; out.append((x1 + dx1*t, y1 + dy1*t))
    return out


def _ccw(P):
    a = sum(P[i][0]*P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0]*P[i][1] for i in range(len(P)))
    return P if a > 0 else P[::-1]


def _strip(name, p, q, w, z0, z1, mat, col):
    """thin straight bar between 2D points p, q (half width w), z0..z1 along the face normal (local face coordinates)"""
    dx, dy = q[0] - p[0], q[1] - p[1]; l = _m.hypot(dx, dy) or 1.0; nx, ny = -dy/l*w, dx/l*w
    pts = [(x + sx*nx, y + sx*ny, z) for (x, y) in (p, q) for sx in (-1, 1) for z in (z0, z1)]
    return hull(name, pts, mat, col, _raw=True)


def _inlay(name, P, zone, pt, depth=0.0014, gap=0.0006, top=-0.0004, cutzone=None):
    """flush inlay plate: pocket cut + plate (shrunk by the gap, bottom welded into the solid)"""
    P = _ccw(list(P)); Q = _off2(P, gap)
    return [hull(name + "_cut", [(x, y, z) for (x, y) in P for z in (-depth, 0.010)], S7MAT(cutzone or GRV), pt.D, _raw=True),
            hull(name, [(x, y, z) for (x, y) in Q for z in (-depth - 0.0005, top)], S7MAT(zone), pt.Pc, _raw=True)]


def _ring(name, ao, bo, ai, bi, zone, pt, gap=0.0008, depth=0.0014):
    """mitred square frame of four flush trapezoid inlays (the coupling area inside stays body colour)"""
    out = []
    for (P, tag) in (([(-ao, bo), (-ai, bi), (ai, bi), (ao, bo)], "t"), ([(ao, -bo), (ai, -bi), (-ai, -bi), (-ao, -bo)], "b"),
                     ([(ao, bo), (ai, bi), (ai, -bi), (ao, -bo)], "r"), ([(-ao, -bo), (-ai, -bi), (-ai, bi), (-ao, bo)], "l")):
        out += _inlay(name + tag, P, zone, pt, depth=depth, gap=gap)
    return out


def _rect(a0, a1, b0, b1): return [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]


def _offset_poly(P, d):
    """convex CCW polygon offset by d (outwards > 0) with mitred corners"""
    import math as _m
    n = len(P); Q = []
    for i in range(n):
        (x0, y0), (x1, y1), (x2, y2) = P[i - 1], P[i], P[(i + 1) % n]
        e1 = (x1 - x0, y1 - y0); e2 = (x2 - x1, y2 - y1)
        l1 = _m.hypot(*e1); l2 = _m.hypot(*e2)
        n1 = (e1[1]/l1, -e1[0]/l1); n2 = (e2[1]/l2, -e2[0]/l2)          # outward normals of a CCW polygon
        k = 1.0 + n1[0]*n2[0] + n1[1]*n2[1]
        Q.append((x1 + d*(n1[0] + n2[0])/k, y1 + d*(n1[1] + n2[1])/k))
    return Q


def _poly_frame_cut(name, O, I, z0, z1, mat, col):
    """ONE closed frame solid between the outer and inner polygon (same vertex count, local face coordinates)"""
    import bmesh as _b
    bm = _b.new(); k = len(O)
    ol = [bm.verts.new((x, y, z0)) for (x, y) in O]; oh = [bm.verts.new((x, y, z1)) for (x, y) in O]
    il = [bm.verts.new((x, y, z0)) for (x, y) in I]; ih = [bm.verts.new((x, y, z1)) for (x, y) in I]
    for i in range(k):
        j = (i + 1) % k
        bm.faces.new((oh[i], oh[j], ih[j], ih[i])); bm.faces.new((ol[i], il[i], il[j], ol[j]))
        bm.faces.new((ol[i], ol[j], oh[j], oh[i])); bm.faces.new((il[j], il[i], ih[i], ih[j]))
    return L._s7_finish(bm, name, mat, col)


def _frame_cut(name, ao, bo, ai, bi, z0, z1, mat, col):
    """ONE closed rectangular frame solid (outer +-ao x +-bo, inner +-ai x +-bi, z0..z1, local face coordinates): a single cutter
    instead of four overlapping strips - no strip ends inside other strips, no T-junction vertices left on the groove floor"""
    import bmesh as _b
    O = [(-ao, -bo), (ao, -bo), (ao, bo), (-ao, bo)]; I = [(-ai, -bi), (ai, -bi), (ai, bi), (-ai, bi)]
    bm = _b.new()
    ol = [bm.verts.new((x, y, z0)) for (x, y) in O]; oh = [bm.verts.new((x, y, z1)) for (x, y) in O]
    il = [bm.verts.new((x, y, z0)) for (x, y) in I]; ih = [bm.verts.new((x, y, z1)) for (x, y) in I]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((oh[i], oh[j], ih[j], ih[i])); bm.faces.new((ol[i], il[i], il[j], ol[j]))
        bm.faces.new((ol[i], ol[j], oh[j], oh[i])); bm.faces.new((il[j], il[i], ih[i], ih[j]))
    return L._s7_finish(bm, name, mat, col)


# ------------------------------------------------------------------------------------------------ R4 port coupling per style
def port_pattern(pt, c, n, s=1.0, u=None):
    """styled R4 coupling (connectors only; blocks have plain faces). Segment counts are set by the triangle budgets of the
    connector QA (rods 14k, struts 22k: up to 18 couplings on one part); the 0.45 mini coupling of the rods keeps the ring,
    socket, core and pin holes but no second inlay ring"""
    if not PORT_MARKS or S7 == "6": return                 # blocks: plain faces; 06 connectors stay the R41 originals
    m = fmat(c, n, u); made = []; k = max(s, 0.7); key = _k(c, n); full = s >= 0.9
    if S7 == "1":       # precise thin groove, socket with a light ring + steel core, small pin holes, navy two-tone ring
        sg = 16 if full else 12; sh = 8 if full else 6
        made.append(tube("pp_groove", 0.087*s, 0.080*s, (0, 0, -0.0022), (0, 0, 0.010), S7MAT("groove"), pt.D, seg=sg, _raw=True))
        made.append(cyl("pp_socket", 0.034*s, (0, 0, -0.0045), (0, 0, 0.010), S7MAT("dark"), pt.D, seg=sg - 4, _raw=True))
        made.append(tube("pp_glow", 0.0342*s, 0.0290*s, (0, 0, -0.0050), (0, 0, -0.0034), S7MAT("glow"), pt.Pc, seg=sg - 4, _raw=True))
        made.append(cyl("pp_core", 0.020*s, (0, 0, -0.0050), (0, 0, -0.0030), S7MAT("metal"), pt.Pc, seg=sh, _raw=True))
        for (x, y) in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            made.append(cyl("pp_hole", 0.0095*k, (0.150*s*x, 0.150*s*y, -0.0022), (0.150*s*x, 0.150*s*y, 0.010), S7MAT("groove"), pt.D, seg=sh, _raw=True))
        if full:
            made.append(tube("pp_inlay_cut", 0.113*s, 0.093*s, (0, 0, -0.0014), (0, 0, 0.010), S7MAT("groove"), pt.D, seg=sg, _raw=True))
            made.append(tube("pp_inlay", 0.1124*s, 0.0936*s, (0, 0, -0.0019), (0, 0, -0.0004), S7MAT("sec"), pt.Pc, seg=sg, _raw=True))
    elif S7 == "2":     # heavy coupling: deep groove with a thick steel ring, hex-drive core, four bolts in counterbores
        sg = 20 if full else 12
        made.append(tube("pp_groove", 0.099*s, 0.068*s, (0, 0, -0.0080), (0, 0, 0.010), S7MAT("groove"), pt.D, seg=sg, _raw=True))
        made.append(tube("pp_ring", 0.095*s, 0.072*s, (0, 0, -0.0085), (0, 0, -0.0030), S7MAT("metal"), pt.Pc, seg=sg, _raw=True))
        made.append(cyl("pp_socket", 0.037*s, (0, 0, -0.0100), (0, 0, 0.010), S7MAT("groove"), pt.D, seg=12 if full else 8, _raw=True))
        made.append(cyl("pp_core", 0.024*s, (0, 0, -0.0105), (0, 0, -0.0045), S7MAT("metal"), pt.Pc, seg=6, _raw=True))
        for (x, y) in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            p = (0.150*s*x, 0.150*s*y)
            made.append(cyl("pp_cbore", 0.019*k, (p[0], p[1], -0.0065), (p[0], p[1], 0.010), S7MAT("groove"), pt.D, seg=10 if full else 8, _raw=True))
            made.append(cyl("pp_bolt", 0.0125*k, (p[0], p[1], -0.0070), (p[0], p[1], -0.0015), S7MAT("metal"), pt.Pc, seg=6, _raw=True))
    elif S7 == "3":     # toy coupling: octagon groove, octagon socket with a yellow button, no pin holes
        made.append(tube("pp_groove", 0.096*s, 0.074*s, (0, 0, -0.0050), (0, 0, 0.010), S7MAT("dark"), pt.D, seg=8, _raw=True))
        made.append(cyl("pp_socket", 0.040*s, (0, 0, -0.0060), (0, 0, 0.010), S7MAT("dark"), pt.D, seg=8, _raw=True))
        made.append(cyl("pp_button", 0.030*s, (0, 0, -0.0065), (0, 0, -0.0020), S7MAT("plate"), pt.Pc, seg=8, _raw=True))
    elif S7 == "4":     # worn coupling: bare steel ring, rust in some grooves, one locating hole welded shut
        rust = _h("pp", key) < 0.35; plug = int(_h("plug", key)*4) % 4
        sg = 16 if full else 12; sc = 14 if full else 10; sh = 8 if full else 6
        made.append(tube("pp_groove", 0.092*s, 0.072*s, (0, 0, -0.004), (0, 0, 0.010), S7MAT("rust" if rust else "groove"), pt.D, seg=sg, _raw=True))
        made.append(cyl("pp_socket", 0.034*s, (0, 0, -0.006), (0, 0, 0.010), S7MAT("groove"), pt.D, seg=sc, _raw=True))
        for i, (x, y) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
            p = (0.150*s*x, 0.150*s*y)
            if i == plug:
                made.append(cyl("pp_plugcut", 0.017*k, (p[0], p[1], -0.0014), (p[0], p[1], 0.010), S7MAT("groove"), pt.D, seg=sh, _raw=True))
                made.append(cyl("pp_plug", 0.0162*k, (p[0], p[1], -0.0019), (p[0], p[1], -0.0004), S7MAT("bare"), pt.Pc, seg=sh, _raw=True))
            else:
                made.append(cyl("pp_hole", 0.013*k, (p[0], p[1], -0.007), (p[0], p[1], 0.010), S7MAT("groove"), pt.D, seg=sh, _raw=True))
        made.append(tube("pp_ring", 0.0905*s, 0.0735*s, (0, 0, -0.0045), (0, 0, -0.0022), S7MAT("bare"), pt.Pc, seg=sg, _raw=True))
        made.append(cyl("pp_core", 0.0325*s, (0, 0, -0.0065), (0, 0, -0.0040), S7MAT("bare"), pt.Pc, seg=sc, _raw=True))
    elif S7 == "5":     # inked coupling: black ring line, yellow ring inlay, ink socket with a blue core, ink dots
        sg = 20 if full else 12
        made.append(tube("pp_ink", 0.094*s, 0.0845*s, (0, 0, -0.0030), (0, 0, 0.010), S7MAT("ink"), pt.D, seg=sg, _raw=True))
        if full:      # the inlay pocket reaches 1 mm into the ink ring: no cutter shares the ring's cylinder (coincident walls = slivers)
            made.append(tube("pp_inlay_cut", 0.0855*s, 0.062*s, (0, 0, -0.0014), (0, 0, 0.010), S7MAT("ink"), pt.D, seg=sg, _raw=True))
            made.append(tube("pp_inlay", 0.0839*s, 0.0626*s, (0, 0, -0.0019), (0, 0, -0.0004), S7MAT("plate"), pt.Pc, seg=sg, _raw=True))
        made.append(cyl("pp_socket", 0.036*s, (0, 0, -0.0060), (0, 0, 0.010), S7MAT("ink"), pt.D, seg=12 if full else 8, _raw=True))
        made.append(cyl("pp_core", 0.024*s, (0, 0, -0.0065), (0, 0, -0.0025), S7MAT("metal"), pt.Pc, seg=12 if full else 8, _raw=True))
        for (x, y) in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            made.append(cyl("pp_dot", 0.009*k, (0.150*s*x, 0.150*s*y, -0.0030), (0.150*s*x, 0.150*s*y, 0.010), S7MAT("ink"), pt.D, seg=8 if full else 6, _raw=True))
    to_face(made, m)


# ------------------------------------------------------------------------------------------------ panel language of a flat contact face
def seam_frame(pt, c, n, hw, hh, inset=0.034, u=None):
    if S7 == "6": return _seam_r41(pt, c, n, hw, hh, inset, u)            # 06 = R41 seams of the source script
    if u is None:                       # a long face centred between two cells along v but called with the long size as hw: swap
        uu, vv, _ = frame(_V(n)); cu = (_V(c).dot(uu)/G) % 1.0; cv = (_V(c).dot(vv)/G) % 1.0
        hlf = lambda x: abs(x - 0.5) < 0.01
        if (hlf(cv) and not hlf(cu) and hw > hh) or (hlf(cu) and not hlf(cv) and hh > hw): hw, hh = hh, hw
    m = fmat(c, n, u); made = []; key = _k(c, n)
    if L.S7LIB == "connectors": return _seam_conn(pt, m, hw, hh)
    if S7 == "1":       # precise octagonal seam (chamfered corners), navy accent bar with a light slit on most faces
        a, b = hw - 0.024, hh - 0.024; w = 0.0007; kc = 0.030
        # one mitred octagonal frame cutter (eight strips met end-to-end at the chamfer corners and left sub-mm holes)
        P = [(-a + kc, -b), (a - kc, -b), (a, -b + kc), (a, b - kc), (a - kc, b), (-a + kc, b), (-a, b - kc), (-a, -b + kc)]
        made.append(_poly_frame_cut("seam", _offset_poly(P, w), _offset_poly(P, -w), -0.0020, 0.010, S7MAT("groove"), pt.D))
        if _h("acc", key) < 0.6:
            y0 = -(b - 0.022)
            made += _inlay("acc", _rect(-0.060, 0.060, y0 - 0.006, y0 + 0.006), "sec", pt)
            made.append(box("slit_cut", 0.072, 0.112, y0 - 0.0016, y0 + 0.0016, -0.0018, 0.010, S7MAT("groove"), pt.D, _raw=True))
            made.append(box("slit_glow", 0.073, 0.111, y0 - 0.0013, y0 + 0.0013, -0.0024, -0.0008, S7MAT("glow"), pt.Pc, _raw=True))
    elif S7 == "2":     # deep armour frame groove, bolts in counterbores at the frame corners, safety-orange lifting mark
        a, b = hw - 0.032, hh - 0.032; w = 0.003
        for (p, q) in (((-a - w, b), (a + w, b)), ((-a - w, -b), (a + w, -b)), ((a, -b), (a, b)), ((-a, -b), (-a, b))):
            made.append(_strip("frame_groove", p, q, w, -0.0060, 0.010, S7MAT("groove"), pt.D))
        for (x, y) in ((a, b), (-a, b), (a, -b), (-a, -b)):
            made.append(cyl("fr_cbore", 0.017, (x, y, -0.0072), (x, y, 0.010), S7MAT("groove"), pt.D, seg=8, _raw=True))
            made.append(cyl("fr_bolt", 0.0120, (x, y, -0.0078), (x, y, -0.0015), S7MAT("metal"), pt.Pc, seg=6, _raw=True))
        if _h("mark", key) < 0.5:
            y0 = b - 0.030
            made += _inlay("mark", _rect(-0.055, 0.055, y0 - 0.008, y0 + 0.008), "sec", pt)
    elif S7 == "3":     # toy tile: light mitred frame, coupling area in the body colour
        ao, bo, ai, bi = hw - 0.028, hh - 0.028, hw - 0.118, hh - 0.118
        for (P, tag) in ((_rect(-ao, ao, bi, bo), "t"), (_rect(-ao, ao, -bo, -bi), "b"), (_rect(ai, ao, -bi, bi), "r"), (_rect(-ao, -ai, -bi, bi), "l")):
            made += _inlay("tile" + tag, P, "sec", pt, gap=0.0008, depth=0.0016)
    elif S7 == "4":     # replaced plate: weld seam, rivet straps along two edges, a small patch on some faces
        a, b = hw - 0.026, hh - 0.026; w = 0.0012
        # the weld seam is ONE frame cutter: four overlapping strips left zero-area faces at the inner weld corners on the
        # groove floor once the couplings were gone (owner's rule 2026-11-25)
        made.append(_frame_cut("weld", a + w, b + w, a - w, b - w, -0.0018, 0.010, S7MAT("groove"), pt.D))
        horiz = _h("strap", key) < 0.5
        for sgn in ((-1,) if _h("strap2", key) < 0.5 else (1,)):
            if horiz:
                yc = sgn*(hh - 0.026); made.append(box("strap", -a + 0.012, a - 0.012, yc - 0.0068, yc + 0.0068, -0.0030, 0.010, S7MAT("groove"), pt.D, _raw=True))
                xs = [(-a + 0.030) + i*0.055 for i in range(int((2*a - 0.060)/0.055) + 1)]; pts = [(x, yc) for x in xs]
            else:
                xc = sgn*(hw - 0.026); made.append(box("strap", xc - 0.0068, xc + 0.0068, -b + 0.012, b - 0.012, -0.0030, 0.010, S7MAT("groove"), pt.D, _raw=True))
                ys = [(-b + 0.030) + i*0.055 for i in range(int((2*b - 0.060)/0.055) + 1)]; pts = [(xc, y) for y in ys]
            for (x, y) in pts:
                if _h("rv", key, x, y) < 0.10: continue
                made.append(L.cone("rivet", 0.0050, 0.0024, (x, y, -0.0035), (x, y, -0.0006), S7MAT("bare"), pt.Pc, seg=6, _raw=True))
        if _h("patch", key) < 0.45:
            sx = 1 if _h("px", key) < 0.5 else -1; sy = 1 if _h("py", key) < 0.5 else -1
            cx, cy = sx*(a - 0.060), sy*(b - 0.058)
            made += _inlay("patch", _rect(cx - 0.038, cx + 0.038, cy - 0.032, cy + 0.032), "olive" if _h("pc", key) < 0.5 else "primer", pt)
    elif S7 == "5":     # ink panel line + three hatch strokes in one corner
        a, b = hw - 0.026, hh - 0.026; w = 0.0020
        for (p, q) in (((-a - w, b), (a + w, b)), ((-a - w, -b), (a + w, -b)), ((a, -b), (a, b)), ((-a, -b), (-a, b))):
            made.append(_strip("ink", p, q, w, -0.0025, 0.010, S7MAT("ink"), pt.D))
        if _h("hatch", key) < 0.7:
            q_ = int(_h("hc", key)*4) % 4; sx = 1 if q_ in (0, 3) else -1; sy = 1 if q_ in (0, 1) else -1
            for i in range(3):
                d = 0.042 + 0.018*i
                made.append(_strip("hatch", (sx*(a - d), sy*(b - 0.030)), (sx*(a - 0.030), sy*(b - d)), 0.0012, -0.0020, 0.010, S7MAT("ink"), pt.D))
    to_face(made, m)


def _seam_conn(pt, m, hw, hh):
    made = []; a, b = hw - 0.050, hh - 0.050
    w, dep, zone = {"1": (0.0008, 0.0020, "groove"), "2": (0.0025, 0.0050, "groove"), "3": (0.0015, 0.0015, "dark"), "4": (0.0012, 0.0018, "groove"),
                    "5": (0.0020, 0.0025, "ink")}[S7]
    made.append(_frame_cut("cseam", a + w, b + w, a - w, b - w, -dep, 0.010, S7MAT(zone), pt.D))    # one frame cutter (no strip ends)
    to_face(made, m)


def full_face_ports(pt, x0, x1, y0, y1, z0, z1, dirs):
    """ports on full faces; 02 / 03 / 04 frame every CELL face (bonded cells read as separate armour tiles), 01 / 05 the whole face"""
    per_cell = S7 in ("2", "3", "4")
    for d in dirs:
        n = _V(DIRS[d]); ax = [i for i in range(3) if n[i] != 0][0]
        lo, hi = (x0, y0, z0), (x1, y1, z1)
        rng = [[lo[i] + H + G*k for k in range(int(round((hi[i] - lo[i] - 2*H)/G)) + 1)] for i in range(3)]
        rng[ax] = [hi[ax] if n[ax] > 0 else lo[ax]]
        for x in rng[0]:
            for y in rng[1]:
                for z in rng[2]:
                    port_pattern(pt, (x, y, z), n)
                    if per_cell: seam_frame(pt, (x, y, z), n, H, H)
        if not per_cell:
            c = [(lo[i] + hi[i])/2 for i in range(3)]; c[ax] = hi[ax] if n[ax] > 0 else lo[ax]
            u, v, _ = frame(n)
            hw = abs(sum((hi[i] - lo[i])/2*abs(u[i]) for i in range(3))); hh = abs(sum((hi[i] - lo[i])/2*abs(v[i]) for i in range(3)))
            seam_frame(pt, c, n, hw, hh)


def panel(pt, poly, n, inset=0.040):
    """panel on a planar non-port face (slopes, triangles): flush in every style - grooves, inlays and pocketed bolts only"""
    if S7 == "6": return _panel_r41(pt, poly, n, inset)
    n = _V(n).normalized(); P = [_V(p) for p in poly]; c = sum(P, _V())/len(P); m = fmat(c, n); mi = m.inverted()
    Q = _ccw([((mi @ p).x, (mi @ p).y) for p in P]); key = _k(c, n); made = []
    if S7 == "1":
        R = _off2(Q, inset*0.6)
        for i in range(len(R)): made.append(_strip("pseam", R[i], R[(i + 1) % len(R)], 0.0007, -0.0020, 0.010, S7MAT("groove"), pt.D))
    elif S7 == "2":
        R = _off2(Q, inset*0.8)
        for i in range(len(R)): made.append(_strip("pgroove", R[i], R[(i + 1) % len(R)], 0.003, -0.0060, 0.010, S7MAT("groove"), pt.D))
        for p in _off2(Q, inset*0.8 + 0.026):
            made.append(cyl("p_cbore", 0.015, (p[0], p[1], -0.0070), (p[0], p[1], 0.010), S7MAT("groove"), pt.D, seg=16, _raw=True))
            made.append(cyl("p_bolt", 0.0100, (p[0], p[1], -0.0076), (p[0], p[1], -0.0015), S7MAT("metal"), pt.Pc, seg=6, _raw=True))
    elif S7 == "3":
        made += _inlay("pinlay", _off2(Q, inset + 0.010), "sec", pt, gap=0.0015, depth=0.0016)
    elif S7 == "4":
        z = ["base", "alt", "olive", "primer", "plate"][int(_h("pp4", key)*5) % 5]
        R = _off2(Q, inset*0.55)
        made += _inlay("replate", R, z, pt, gap=0.0012)
        for p in _off2(R, 0.020):
            if _h("prv", key, p) < 0.25: continue
            made.append(cyl("p_rvcut", 0.0068, (p[0], p[1], -0.0030), (p[0], p[1], 0.010), S7MAT("groove"), pt.D, seg=8, _raw=True))
            made.append(L.cone("p_rivet", 0.0050, 0.0024, (p[0], p[1], -0.0035), (p[0], p[1], -0.0006), S7MAT("bare"), pt.Pc, seg=8, _raw=True))
    elif S7 == "5":
        R = _off2(Q, inset*0.7)
        for i in range(len(R)): made.append(_strip("pink", R[i], R[(i + 1) % len(R)], 0.0020, -0.0025, 0.010, S7MAT("ink"), pt.D))
    to_face(made, m)


# ------------------------------------------------------------------------------------------------ export: style label + 05 contour objects
_export_src = export
_reimport_src = reimport_check


def export(root, objs, base):
    root["style"] = L.S7LABEL; root["s7_style"] = S7
    objs = list(objs)
    if S7 == "5":
        for o in [o for o in objs if o.type == 'MESH']:
            ol = L.s7_outline(o)
            if ol is not None: objs.append(ol)
    return _export_src(root, objs, base)


def reimport_check(base, ref, *a):
    """source check; for 05 the same check with the body mesh first and the *_Outline contour required next to it"""
    if S7 != "5": return _reimport_src(base, ref, *a)
    out = {}
    for ext, op in ((".fbx", lambda p: bpy.ops.import_scene.fbx(filepath=p)), (".glb", lambda p: bpy.ops.import_scene.gltf(filepath=p))):
        before = set(bpy.data.objects); op(base + ext); new = [o for o in bpy.data.objects if o not in before]
        ms = sorted([o for o in new if o.type == 'MESH'], key=lambda o: ("Outline" in o.name, o.name))
        if not ms: out[ext] = {"PASS": False, "why": "no mesh"}; continue
        bpy.context.view_layer.update()
        v = [o_.matrix_world @ vv.co for o_ in ms[:1] for vv in o_.data.vertices]; lo = [min(p[i] for p in v) for i in range(3)]; hi = [max(p[i] for p in v) for i in range(3)]
        dmm = max(max(abs(lo[i] - ref[0][i]), abs(hi[i] - ref[1][i])) for i in range(3))*1000
        ne = len([o for o in new if o.type == 'EMPTY']); need = a[0] if a else 0
        out[ext] = {"PASS": dmm < 0.05 and ne >= need and len(ms) == 2, "bounds_dev_mm": round(dmm, 4), "verts": len(ms[0].data.vertices), "empties": ne,
                    "meshes": [o.name.split(".")[0] for o in ms]}
        for o in new: bpy.data.objects.remove(o, do_unlink=True)
    return out


print("[S7] face language active:", L.S7LABEL)


# ------------------------------------------------------------------------------------------------ connectors: swept members in the style
if "sweep" in globals():
    _sweep_src = sweep

    def sweep(name, P, prof, up, mat, col):
        if S7 == "3" and len(prof) >= 12: prof = prof[::2]                  # hex rods / octagon collars (low-poly)
        size = max((P[-1] - P[0]).length, 0.05)
        return _sweep_src(name, P, prof, up, L._s7_pick(mat, col, name, L._k3(P[len(P)//2]), size), col)
