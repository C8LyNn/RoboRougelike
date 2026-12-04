"""RoboRougelike six-style library, series 2 - style-aware replacement of R4ModulesSleek1x1/scripts/mkit.py.
Same API as mkit: the 67 module recipes of modules.py (61 modules + 6 traps) run UNCHANGED - same volumes, envelopes, nodes,
pivots, preview clips, ports and FX empties. Every primitive becomes a closed bmesh solid finished in the construction language
of the style: edge treatment (bevel width / segments / edge zone), facet counts, shading, palette, and face panels that are
applied AFTER the recipe has declared its ports, so every declared contact face stays flat and flush.
Runs inside Blender (bpy / bmesh). Style id from s7cfg.json next to this file (copied in as mkit.py of a per-style folder)."""
import math, os, json, sys
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from s7pal import S7ZONES, LABEL, GLOW_TAGS, GLOW_K, EDGE, GROOVE, glow_tag
ST = str(json.load(open(os.path.join(HERE, "s7cfg.json")))["style"])
STYLE_LABEL = LABEL[ST]

G, H = 0.55, 0.26
X = np.array([1.0, 0, 0]); Y = np.array([0, 1.0, 0]); Z = np.array([0, 0, 1.0]); O3 = np.zeros(3)
DIRS = {"right": X, "left": -X, "up": Z, "down": -Z, "forward": -Y, "back": Y}
ZONE = {"plate": "base", "plate_wall": "dark", "frame": "sec", "bevel": "sec", "corner": "sec", "base": "base", "sec": "sec", "dark": "dark", "metal": "metal", "glow": "glow"}
AXES = {"z": (X, Y, Z), "x": (Y, Z, X), "y": (X, Z, -Y)}
LOD = False
SP = {"1": dict(bk=1.25, bseg=2, smooth=40.0, nk=1.0), "2": dict(bk=1.5, bseg=1, smooth=25.0, nk=1.0), "3": dict(bk=1.6, bseg=1, smooth=None, nk=0.5),
      "4": dict(bk=1.0, bseg=1, smooth=30.0, nk=1.0), "5": dict(bk=1.2, bseg=1, smooth=35.0, nk=1.0), "6": dict(bk=1.0, bseg=1, smooth=35.0, nk=1.0)}[ST]
R41N = {"base": "Armor_Gunmetal", "plate": "Armor_Plate_Light", "dark": "Armor_Dark", "metal": "Steel_Light", "team": "TeamColor_Red",
        "hazard": "Hazard_Yellow", "glow": "Energy_Hot"}


def mname(zone):
    """material name of a style zone (06 keeps the locked R41 names of the source libraries)"""
    if zone.startswith("glow_"): return ("Glow_" if ST == "6" else "S%s_glow_" % ST) + zone[5:]
    if ST == "6": return R41N.get(zone, "S6_" + zone)
    return "S%s_%s" % (ST, zone)


def zmap(z):
    """module paint zone -> style zone. 06: plates light / frames gunmetal (the zone defaults of the source modules);
    01-05: plates in the style's main colour, secondary parts in its plate colour"""
    z = ZONE.get(z, z)
    if z == "glow": return "glow_" + CUR.glow
    if ST == "6": return {"base": "plate", "sec": "base"}.get(z, z)
    if ST == "1": return {"sec": "dark"}.get(z, z)            # white shells, charcoal mechanics
    if ST == "2": return {"sec": "sec"}.get(z, z)             # graphite armour, safety-orange machinery
    return {"sec": "plate"}.get(z, z)


def hsh(*a):
    s = 0
    for x in a:
        for ch in str(x): s = (s*131 + ord(ch)) % 1000003
    return (s*2654435761 % 4294967296)/4294967296.0


# ------------------------------------------------------------------------------------------------ numpy helpers of the mkit API
def style(s=1.0, **kw): return dict(s=s, **kw)
def auto_s(*dims): return max(0.2, min(1.0, min(dims)/0.16))


def rot(axis, deg):
    a = np.asarray(axis, float); a = a/np.linalg.norm(a); c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    K_ = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + s*K_ + (1 - c)*(K_ @ K_)


def R_to(axis):
    n = np.asarray(axis, float); n = n/np.linalg.norm(n)
    if abs(n[2]) > 0.999999: return np.eye(3) if n[2] > 0 else np.diag([1.0, -1.0, -1.0])
    u = np.cross(Z, n); u /= np.linalg.norm(u); v = np.cross(n, u); return np.stack([u, v, n], axis=1)


def frame(n):
    n = np.asarray(n, float); u = np.cross(Z, n) if abs(n[2]) < 0.9 else np.cross(X, n); u = u/np.linalg.norm(u); return u, np.cross(n, u), n


def arc2(c, r, a0, a1, n):
    return [(c[0] + r*math.cos(math.radians(a0 + (a1 - a0)*i/n)), c[1] + r*math.sin(math.radians(a0 + (a1 - a0)*i/n))) for i in range(n + 1)]


def ngon(n, r, phase=0.0): return [(r*math.cos(math.radians(phase) + 2*math.pi*i/n), r*math.sin(math.radians(phase) + 2*math.pi*i/n)) for i in range(n)]


def _flat(pts):
    out = []
    for p in pts:
        if isinstance(p, list) and p and isinstance(p[0], (tuple, list, np.ndarray)): out += [tuple(float(c) for c in q[:2]) for q in p]
        elif isinstance(p, dict): out.append(tuple(float(c) for c in p["p"][:2]))
        else: out.append((float(p[0]), float(p[1])))
    return out


def _mat4(R=None, at=None, s=1.0):
    m = Matrix.Identity(4)
    if R is not None:
        R = np.asarray(R, float); m = Matrix([list(R[0]) + [0.0], list(R[1]) + [0.0], list(R[2]) + [0.0], [0, 0, 0, 1]])
    if s != 1.0: m = m @ Matrix.Diagonal((s, s, s, 1.0))
    if at is not None: m = Matrix.Translation(Vector([float(c) for c in at])) @ m
    return m


def _frame3(axis):
    if isinstance(axis, str): a, b, t = AXES[axis]
    else: a, b, t = [np.asarray(x, float) for x in axis]
    return Vector(a), Vector(b), Vector(t)


# ------------------------------------------------------------------------------------------------ module under construction
class Module:
    def __init__(self): self.parts = []; self.ports = []; self.empties = []; self.nodes = {}; self.node = "Body"; self.glow = "cyan"; self.zones = []
    def zi(self, zone):
        if zone not in self.zones: self.zones.append(zone)
        return self.zones.index(zone)


CUR = None


def begin(glow=(0.2, 0.8, 1.0)):
    global CUR
    CUR = Module(); CUR.glow = glow_tag(glow); return CUR


class Part:
    def __init__(self, bm, node, zone, deco=None, crease=None, kind="solid"):
        self.bm = bm; self.node = node; self.zone = zone; self.deco = deco; self.crease = crease; self.kind = kind


def _sound(bm):
    for e in bm.edges:
        if len(e.link_faces) != 2: return False
    for f in bm.faces:
        if f.calc_area() < 1e-11: return False
    return True


def _bevel(bm, edges_fn, w, seg):
    if w <= 1e-5: return bm, []
    for sg in ([seg, 1] if seg > 1 else [seg]):
        wk = bm.copy(); es = edges_fn(wk)
        if not es: wk.free(); return bm, []
        try:
            r = bmesh.ops.bevel(wk, geom=es, offset=w, offset_type='OFFSET', segments=sg, profile=0.5, affect='EDGES', clamp_overlap=True)
            if _sound(wk): bm.free(); return wk, list(r.get("faces", []))
        except Exception:
            pass
        wk.free()
    return bm, []


def _thin(bm):
    best = 1e9; vs = [v.co for v in bm.verts]
    for f in bm.faces:
        n = f.normal
        if n.length < 0.5: continue
        d = [v.dot(n) for v in vs]; best = min(best, max(d) - min(d))
    return best if best < 1e8 else 0.05


def _edge_zone(zone):
    ez = EDGE[ST]
    if not ez or zone.startswith("glow") or zone in ("metal", "groove", "ink", "edge", "bare"): return None
    if ST == "4" and zone not in ("base", "plate", "alt", "olive", "primer"): return None
    if ST == "2" and zone not in ("base", "plate", "dark"): return None
    return ez


def _finish(bm, zone, bevel=None, seg=None, angle=25.0):
    """paint + style edge treatment of a closed solid"""
    zi = CUR.zi(zone)
    for f in bm.faces: f.material_index = zi
    if bevel is None:
        d = _thin(bm); bevel = min(0.010, max(0.002, 0.06*d))
    w = bevel*(SP["bk"] if (bevel >= 0.003 and _thin(bm) >= 0.03) else 1.0)
    w = min(w, 0.30*_thin(bm))
    if LOD: seg = 1
    bm, bf = _bevel(bm, lambda b: [e for e in b.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(angle)], w,
                    seg or (SP["bseg"] if ST in ("1", "5") else 1))
    ez = _edge_zone(zone)
    if ez:
        ei = CUR.zi(ez)
        for f in bf:
            if f.is_valid: f.material_index = ei
    return bm


def _rot_deco(deco, R):
    if not isinstance(deco, dict) or R is None: return deco
    Rm = np.asarray(R, float); return {k: [tuple(Rm @ np.asarray(n, float)) for n in v] for k, v in deco.items()}


def _add(bm, zone, R=None, at=None, deco=None, crease=None, kind="solid"):
    m = _mat4(R, at)
    if m != Matrix.Identity(4): bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    deco = _rot_deco(deco, R)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    p = Part(bm, CUR.node, zone, deco, crease, kind); CUR.parts.append(p); return p


def nseg(N, r=0.05):
    if ST == "3": return max(6, int(round(N*SP["nk"]/2.0))*2) if N >= 10 else N   # already the low-poly count: LOD1 keeps it
    if LOD: N = max(6, N//2) if N > 8 else N
    return N


# ------------------------------------------------------------------------------------------------ bmesh solids
def _prism_bm(P, t0, t1, axis="z", org=(0, 0, 0)):
    a, b, t = _frame3(axis); o = Vector([float(c) for c in org])
    ar = sum(P[i][0]*P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0]*P[i][1] for i in range(len(P)))
    if ar < 0: P = P[::-1]
    bm = bmesh.new()
    lo = [bm.verts.new(o + a*x + b*y + t*t0) for (x, y) in P]; hi = [bm.verts.new(o + a*x + b*y + t*t1) for (x, y) in P]; n = len(P)
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for i in range(n): bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def _revolve_bm(prof, N, closed=False, phase=0.0):
    bm = bmesh.new(); rings = []
    for (r, z) in prof:
        if r < 1e-7 and not closed: rings.append([bm.verts.new((0.0, 0.0, z))])
        else: rings.append([bm.verts.new((r*math.cos(phase + 2*math.pi*i/N), r*math.sin(phase + 2*math.pi*i/N), z)) for i in range(N)])
    seq = list(range(len(rings))) + ([0] if closed else []); fz = []
    for k in range(len(seq) - 1):
        A, B = rings[seq[k]], rings[seq[k + 1]]; made = []
        for i in range(N):
            j = (i + 1) % N
            try:
                if len(A) == 1 and len(B) == 1: continue
                if len(A) == 1: made.append(bm.faces.new((A[0], B[j], B[i])))
                elif len(B) == 1: made.append(bm.faces.new((A[i], A[j], B[0])))
                else: made.append(bm.faces.new((A[i], A[j], B[j], B[i])))
            except ValueError: pass
        fz.append(made)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm, fz


def _hull_bm(points):
    bm = bmesh.new()
    for p in points: bm.verts.new(Vector([float(c) for c in p]))
    r = bmesh.ops.convex_hull(bm, input=bm.verts[:], use_existing_faces=False)
    bmesh.ops.delete(bm, geom=[g for g in r["geom_interior"] + r["geom_unused"] if isinstance(g, bmesh.types.BMVert) and g.is_valid], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts[:], edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm


def _main_zone(grp, default="plate"):
    if grp is None: return zmap(default)
    if isinstance(grp, str): return zmap(grp)
    return zmap(grp.get("plate", grp.get(default, default)))


# ------------------------------------------------------------------------------------------------ the mkit primitives
def prism(pts, t0, t1, axis="z", s=None, org=(0, 0, 0), plates=None, caps=("auto", "auto"), grp=None, R=None, at=None, **kw):
    P = _flat(pts); bm = _prism_bm(P, t0, t1, axis, org); z = _main_zone(grp)
    bm = _finish(bm, z)
    a, b, t = _frame3(axis); deny = []
    if caps[0] == "none": deny.append(tuple(-t))
    if caps[1] == "none": deny.append(tuple(t))
    deco = {"deny": deny} if deny else None
    if plates is not None and not len(plates):
        deco = {"allow": [tuple(t)]*(caps[1] != "none") + [tuple(-t)]*(caps[0] != "none")} if (caps[0] != "none" or caps[1] != "none") else "none"
    return _add(bm, z, R, at, deco)


def box(x0, x1, y0, y1, z0, z1, s=None, faces=None, grp=None, R=None, at=None, **kw):
    bm = _prism_bm([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, "z"); z = _main_zone(grp); bm = _finish(bm, z)
    deco = None
    if faces is not None:
        deco = {"allow": [tuple(v) for c, v in (("x", -X), ("X", X), ("y", -Y), ("Y", Y), ("z", -Z), ("Z", Z)) if c in faces]}
    return _add(bm, z, R, at, deco)


def srev(pts, N=24, s=1.0, plate_ok=None, grp=None, R=None, at=None, **kw):
    P = _flat(pts); rmax = max(p[0] for p in P); n = nseg(N, rmax); bm, _ = _revolve_bm(P, n, phase=(math.pi/n if ST in ("3", "6") else 0.0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
    z = _main_zone(grp); bm = _finish(bm, z, angle=max(30.0, 360.0/n + 8.0))      # profile corners only, never the facet edges
    return _add(bm, z, R, at, deco={"allow": [(0.0, 0.0, 1.0), (0.0, 0.0, -1.0)]}, kind="rev")


def hull(points, s=1.0, plates=True, grp=None, R=None, at=None, **kw):
    bm = _hull_bm(points); z = _main_zone(grp); bm = _finish(bm, z)
    return _add(bm, z, R, at, deco=None if plates is not False else "none")


def sbox(x0, x1, y0, y1, z0, z1, grp="dark", b=None, R=None, at=None):
    b = b if b is not None else min(0.006, 0.2*min(x1 - x0, y1 - y0, z1 - z0))
    bm = _prism_bm([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, "z"); z = zmap(grp)
    bm = _finish(bm, z, bevel=b, seg=1)
    return _add(bm, z, R, at, deco="none")


def lathe(pts, grp="sec", N=20, closed=False, crease=32.0, R=None, at=None, phase=0.0):
    P = [(float(p[0]), float(p[1])) for p in pts]; rmax = max(p[0] for p in P); n = nseg(N, rmax)
    bm, fz = _revolve_bm(P, n, closed, phase if phase else (math.pi/n if ST in ("3", "6") else 0.0))
    zs = grp if isinstance(grp, (list, tuple)) else [grp]*len(fz)
    for k, fs in enumerate(fz):
        zi = CUR.zi(zmap(zs[min(k, len(zs) - 1)]))
        for f in fs:
            if f.is_valid: f.material_index = zi
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
    return _add(bm, zmap(zs[0]), R, at, deco="none", crease=crease, kind="lathe")


def _chamfer_prof(r, z0, z1, b):
    """cylinder profile with the style's edge (01 / 05 rounded, others chamfered); returns points + per-segment edge flags"""
    if b <= 1e-4: return [(0, z0), (r, z0), (r, z1), (0, z1)], [False, False, False]
    if ST in ("1", "5") and not LOD:
        c45 = 1 - math.cos(math.radians(45))
        pts = [(0, z0), (r - b, z0), (r - b*c45, z0 + b*(1 - math.sin(math.radians(45)))), (r, z0 + b), (r, z1 - b),
               (r - b*c45, z1 - b*(1 - math.sin(math.radians(45)))), (r - b, z1), (0, z1)]
        return pts, [False, True, True, False, True, True, False]
    return [(0, z0), (r - b, z0), (r, z0 + b), (r, z1 - b), (r - b, z1), (0, z1)], [False, True, False, True, False]


def cyl(r, z0, z1, grp="sec", b=0.004, N=20, R=None, at=None):
    b = min(b*(SP["bk"] if b >= 0.003 else 1.0), r*0.5, (z1 - z0)*0.4)
    P, ed = _chamfer_prof(r, z0, z1, b); z = zmap(grp); ez = _edge_zone(z)
    return lathe(P, [ez if (e and ez) else grp for e in ed] if ez else grp, N, R=R, at=at)


def rod(p0, p1, r, grp="metal", b=0.003, N=10):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); d = p1 - p0; ln = float(np.linalg.norm(d))
    return cyl(r, 0.0, ln, grp, b, N, R=R_to(d), at=p0)


def tube(r0, r1, z0, z1, grp="sec", b=0.004, N=20, R=None, at=None):
    b = min(b*(SP["bk"] if b >= 0.003 else 1.0), (r1 - r0)*0.4, (z1 - z0)*0.4)
    P = [(r0, z0 + b), (r0 + b, z0), (r1 - b, z0), (r1, z0 + b), (r1, z1 - b), (r1 - b, z1), (r0 + b, z1), (r0, z1 - b)]
    z = zmap(grp); ez = _edge_zone(z)
    zs = [grp if not ez else (ez if k in (0, 2, 4, 6) else grp) for k in range(8)] if ez else grp
    return lathe(P, zs, N, closed=True, R=R, at=at)


def torus(Rm, r, grp="sec", N=24, n=8, R=None, at=None):
    n = max(4, n//2) if (LOD or ST == "3") else n
    return lathe([(Rm + r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n)) for i in range(n)], grp, N, closed=True, crease=80.0, R=R, at=at)


def ball(r, grp="glow", N=16, n=8, R=None, at=None, squash=1.0):
    n = max(4, n//2) if (LOD or ST == "3") else n
    return lathe([(r*math.cos(a), squash*r*math.sin(a)) for a in np.linspace(-math.pi/2, math.pi/2, n + 1)], grp, N, crease=80.0, R=R, at=at)


def cone(r0, r1, z0, z1, grp="sec", N=20, b=0.003, R=None, at=None):
    pts = [(0, z0)] + ([(r0 - b, z0), (r0, z0 + b)] if r0 > 2*b else [(max(r0, 1e-4), z0)]) + ([(r1, z1 - b), (r1 - b, z1)] if r1 > 2*b else [(max(r1, 1e-4), z1)]) + [(0, z1)]
    return lathe(pts, grp, N, R=R, at=at)


def _fix_slivers(bm, t, o):
    """flat caps only: a zero-area triangle (three collinear outline points) is removed by rotating its longest INNER cap edge
    (both faces of the edge lie in one cap plane - an outline edge, shared with a side face, is never touched)"""
    def cap(g): return len({round((v.co - o).dot(t), 6) for v in g.verts}) == 1
    for _ in range(8):
        bad = [f for f in bm.faces if f.is_valid and len(f.verts) == 3 and f.calc_area() < 1e-9]
        if not bad: return
        for f in bad:
            if not f.is_valid: continue
            for e in sorted(f.edges, key=lambda e: -e.calc_length()):
                if len(e.link_faces) != 2 or not all(cap(g) for g in e.link_faces): continue
                try:
                    if bmesh.utils.edge_rotate(e, True): break
                except Exception: pass


def slab(pts, t0, t1, axis="z", grp="glow", org=(0, 0, 0), R=None, at=None):
    """extruded (possibly concave) polygon, hard edges, one zone: glyphs, fins, blades"""
    P = _flat(pts); a, b, t = _frame3(axis); o = Vector([float(c) for c in org])
    ar = sum(P[i][0]*P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0]*P[i][1] for i in range(len(P)))
    if ar < 0: P = P[::-1]
    bm = bmesh.new(); lo = [bm.verts.new(o + a*x + b*y + t*t0) for (x, y) in P]; hi = [bm.verts.new(o + a*x + b*y + t*t1) for (x, y) in P]; n = len(P)
    fl = bm.faces.new(lo[::-1]); fh = bm.faces.new(hi)
    for i in range(n): bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
    bmesh.ops.triangulate(bm, faces=[fl, fh], quad_method='BEAUTY', ngon_method='BEAUTY')
    _fix_slivers(bm, t, o)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); z = zmap(grp); zi = CUR.zi(z)
    for f in bm.faces: f.material_index = zi
    return _add(bm, z, R, at, deco="none", crease=1.0, kind="slab")


# ------------------------------------------------------------------------------------------------ nodes, ports, groups
def node(name="Body", pivot=(0, 0, 0), anim=None):
    CUR.node = name
    if name != "Body": CUR.nodes[name] = dict(pivot=[float(x) for x in pivot], anim=anim)


class group:
    def __init__(self, R=None, s=1.0, at=(0, 0, 0), lod=False): self.R = R; self.s = s; self.at = at; self.lod = lod
    def __enter__(self):
        global LOD
        self.i0 = len(CUR.parts); self.was = LOD; LOD = LOD or self.lod; return self
    def __exit__(self, *a):
        global LOD
        LOD = self.was; m = _mat4(self.R, self.at, self.s)
        for p in CUR.parts[self.i0:]:
            bmesh.ops.transform(p.bm, matrix=m, verts=p.bm.verts)
            p.deco = "none" if self.lod else _rot_deco(p.deco, self.R)


def port(d, kind="full", half=None, c=(0.0, 0.0, 0.0)):
    u, v, n = frame(DIRS[d]); c = np.asarray(c, float)
    CUR.ports.append(dict(dir=d, cell=[0, 0, 0], kind=kind, half=[half or (0.47 if kind == "full" else 0.24)]*2, offset=[round(float(c @ u)/G, 5), round(float(c @ v)/G, 5)]))


def empty(name, pos, d=(0, 0, 1)): CUR.empties.append(dict(name=name, pos=[float(x) for x in pos], dir=[float(x) for x in d]))


# ------------------------------------------------------------------------------------------------ face panels (deferred: ports known)
def _ins(bm, f, t, d, zone=None):
    r = bmesh.ops.inset_region(bm, faces=[f], thickness=t, depth=d, use_even_offset=True)
    if zone is not None:
        zi = CUR.zi(zone)
        for g in r["faces"]: g.material_index = zi
    return r["faces"]


def _groove(bm, f, at, w, dep, zone):
    """V-groove ring `at` inside the face edge: the face keeps its plane (contact stays flush)"""
    _ins(bm, f, at, 0.0); _ins(bm, f, w, -dep, zone); _ins(bm, f, w, dep, zone)


def _stud(node, c, n, r, h, zone, seg=6, top=None):
    """bolt / rivet standing on a (recessed) plate: closed solid of its own"""
    n = Vector(n).normalized(); bm, _ = _revolve_bm([(0, 0), (r, 0), (top if top is not None else r, h), (0, h)], seg)
    m = Vector((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4(); m.translation = Vector(c)
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
    zi = CUR.zi(zone)
    for f in bm.faces: f.material_index = zi
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); CUR.parts.append(Part(bm, node, zone, "none", 25.0, "stud"))


def _convex(f):
    vs = [v.co for v in f.verts]; n = f.normal; s = 0
    for i in range(len(vs)):
        c = (vs[(i + 1) % len(vs)] - vs[i]).cross(vs[(i + 2) % len(vs)] - vs[(i + 1) % len(vs)]).dot(n)
        if abs(c) < 1e-12: continue
        if s == 0: s = 1 if c > 0 else -1
        elif (c > 0) != (s > 0): return False
    return True


def _contact(c, n):
    for p in CUR.ports:
        D = Vector(DIRS[p["dir"]])
        if n.dot(D) > 0.999 and abs(c.dot(D) - H) < 0.002: return True
    return False


def _thick(bm, n):
    d = [v.co.dot(n) for v in bm.verts]; return max(d) - min(d)


def _inr(f):
    """distance from the face centre to its nearest edge (convex face, conservative inradius)"""
    n = f.normal; c = f.calc_center_median(); vs = [v.co for v in f.verts]; r = 1e9
    for i in range(len(vs)):
        a, b = vs[i], vs[(i + 1) % len(vs)]; e = b - a
        if e.length < 1e-9: continue
        r = min(r, abs((c - a).dot(n.cross(e).normalized())))
    return r


def _inside(f, p, margin):
    """p (on the face plane) lies inside the convex face, at least `margin` from every edge"""
    n = f.normal; vs = [v.co for v in f.verts]
    for i in range(len(vs)):
        a, b = vs[i], vs[(i + 1) % len(vs)]; e = b - a
        if e.length < 1e-9: continue
        if (p - a).dot(n.cross(e).normalized()) < margin: return False
    return True


def _strict(bm):
    """closed solid that survives the 1e-6 m vertex rounding of pack_node and the QA (area >= 1e-10)"""
    for e in bm.edges:
        if len(e.link_faces) != 2 or e.calc_length() < 5e-5: return False
    for f in bm.faces:
        if f.calc_area() < 1e-9: return False
    return True


def _decorate(part):
    """face panels; if the part is no longer a sound closed solid: retry grooves-only, else leave it plain"""
    if part.deco == "none": return
    for safe in ((False, True) if ST in ("2", "4", "6") else (False,)):
        keep = part.bm.copy(); nstud = len(CUR.parts)
        _decorate_faces(part, safe)
        if _strict(part.bm):
            keep.free(); return
        part.bm.free(); part.bm = keep; del CUR.parts[nstud:]
        print("[S7M] panels reverted on", part.node, "(safe)" if safe else "")


GRV7 = {"1": (0.022, 0.0014, 0.0016, "groove"), "2": (0.020, 0.0025, 0.006, "groove"), "3": (0.040, 0.0015, 0.0015, "dark"),
        "4": (0.022, 0.0012, 0.0015, "groove"), "5": (0.022, 0.0020, 0.0020, "ink"), "6": (0.020, 0.0016, 0.0015, "dark")}


def _edge_dist(f, p):
    """signed distance of p (face plane) to the nearest edge line of the convex face f (> 0 inside)"""
    n = f.normal; vs = [v.co for v in f.verts]; d = 1e9
    for i in range(len(vs)):
        a, b = vs[i], vs[(i + 1) % len(vs)]; e = b - a
        if e.length < 1e-9: continue
        d = min(d, (p - a).dot(n.cross(e).normalized()))
    return d


def _patch_pts(n, c):
    """the 9 x 9 sample points of the contact-patch QA (build_modules.patch_test) of every port whose plane holds this face"""
    pts = []
    for p in CUR.ports:
        D = Vector(DIRS[p["dir"]])
        if n.dot(D) < 0.999 or abs(c.dot(D) - H) > 0.002: continue
        u, v, _ = frame(DIRS[p["dir"]]); u = Vector(u); v = Vector(v); o = D*H
        for i in range(9):
            for j in range(9):
                a = (p["offset"][0] - p["half"][0]*0.85 + 2*p["half"][0]*0.85*i/8)*G; b = (p["offset"][1] - p["half"][1]*0.85 + 2*p["half"][1]*0.85*j/8)*G
                pts.append(o + u*a + v*b)
    return pts


def _groove_ok(f, pts, at, w, dep):
    """no patch sample falls where the V-groove is 0.9 mm deep or more (the QA counts > 1 mm as recessed)"""
    if dep <= 0.0009: return True
    band = w*(1.0 - 0.0009/dep)
    for p in pts:
        d = _edge_dist(f, p)
        if d > -1e-6 and abs(d - (at + w)) <= band + 1e-5: return False
    return True


def _decorate_faces(part, safe=False):
    bm = part.bm; node = part.node; cands = []
    if part.deco == "none": return
    allow = part.deco.get("allow") if isinstance(part.deco, dict) else None
    deny = part.deco.get("deny", []) if isinstance(part.deco, dict) else []
    for f in bm.faces:
        if not f.is_valid or len(f.verts) < 3 or f.calc_area() < 0.010: continue
        n = f.normal.copy(); c = f.calc_center_median()
        if allow is not None and not any(n.dot(Vector(a)) > 0.999 for a in allow): continue
        if any(n.dot(Vector(a)) > 0.999 for a in deny): continue
        vs = [v.co for v in f.verts]; u = (vs[1] - vs[0]).normalized(); v = n.cross(u).normalized()
        us = [(p - c).dot(u) for p in vs]; ws = [(p - c).dot(v) for p in vs]; ext = min(max(us) - min(us), max(ws) - min(ws))
        if ext < 0.12 or not _convex(f): continue
        cands.append((f, n, c, u, v, ext))
    at0, gw, gd, gz = GRV7[ST]
    for (f, n, c, u, v, ext) in cands:
        if not f.is_valid: continue
        k = hsh(CUR.glow, node, round(c.x, 3), round(c.y, 3), round(c.z, 3)); cz = _contact(c, n); z0 = CUR.zones[f.material_index]
        ri = _inr(f)
        if ri < at0 + 2*gw + 0.012: continue                       # too narrow for the groove ring of the style
        if safe or ri < 0.056 or _thick(bm, n) < 0.024: cz = True  # grooves only: never a recess that could cut through
        pts = _patch_pts(n, c)

        def groove():
            """the style groove; on a contact face moved outwards (or left out) so no patch sample lands in it"""
            for a_ in sorted({at0, min(at0, 0.020), min(at0, 0.012)}, reverse=True):
                if not pts or _groove_ok(f, pts, a_, gw, gd):
                    _groove(bm, f, a_, gw, gd, gz); return True
            return False
        try:
            if ST == "1":
                groove()
            elif ST == "2":
                if cz: groove()
                else:
                    _ins(bm, f, 0.030, 0.0); _ins(bm, f, 0.004, -0.008, "dark")
                    if k < 0.5: f.material_index = CUR.zi("plate" if z0 == "base" else z0)
                    if ext > 0.22:
                        cc = f.calc_center_median(); a = ext/2 - 0.060
                        for (x, y) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                            p = cc + u*(x*a) + v*(y*a)
                            if _inside(f, p, 0.016): _stud(node, p, n, 0.010, 0.006, "metal", 6)
            elif ST == "3":
                groove()
                if z0 == "base": f.material_index = CUR.zi("sec")
            elif ST == "4":
                groove()
                if z0 in ("base", "plate"): f.material_index = CUR.zi(["base", "alt", "olive", "primer", "base", "plate"][int(k*6) % 6])
                if not cz and ext > 0.18 and _inr(f) > 0.050:
                    # rivet rows ON the recessed plate (0.010 inside its edges), visible below the face plane
                    _ins(bm, f, 0.004, -0.003, "groove"); cc = f.calc_center_median(); a = ext/2 - (at0 + 2*gw + 0.004 + 0.010)
                    for i in range(5):
                        t = -a + 2*a*i/4
                        if hsh(k, i) < 0.12: continue
                        for p in (cc + u*t + v*a, cc + u*t - v*a):
                            if _inside(f, p, 0.008): _stud(node, p, n, 0.0045, 0.0025, "bare", 6, top=0.0022)
            elif ST == "5":
                groove()
            elif ST == "6":
                if cz: groove()
                else:
                    _ins(bm, f, 0.020, 0.0); _ins(bm, f, 0.004, -0.003, "dark")
                    if ext > 0.22:
                        cc = f.calc_center_median(); a = ext/2 - 0.040
                        for (x, y) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                            p = cc + u*(x*a) + v*(y*a)
                            if _inside(f, p, 0.012): _stud(node, p, n, 0.008, 0.0022, "metal", 6)
        except Exception as ex:
            print("[S7M] panel skipped:", ex)


# ------------------------------------------------------------------------------------------------ build: recipe -> per node bmesh
def build(fn, lod=False, glow=(0.2, 0.8, 1.0)):
    global LOD
    LOD = lod; M = begin(glow)
    try: fn()
    finally: LOD = False
    if not lod:
        for p in list(M.parts):
            if p.kind != "stud" and p.deco != "none": _decorate(p)
    by_node = {}
    for p in M.parts:
        ang = (p.crease if p.crease is not None else (SP["smooth"] or 0.0))
        flat = SP["smooth"] is None and p.kind not in ("lathe",)
        if SP["smooth"] is None: ang = 0.0 if p.kind != "lathe" else min(p.crease or 0.0, 32.0)
        for f in p.bm.faces: f.smooth = not flat and ang > 0
        for e in p.bm.edges:
            e.smooth = len(e.link_faces) == 2 and ang > 0 and e.calc_face_angle(0.0) <= math.radians(ang)
        b = by_node.setdefault(p.node, bmesh.new())
        me = bpy.data.meshes.new("_s7tmp"); p.bm.to_mesh(me); b.from_mesh(me); bpy.data.meshes.remove(me)
    out = dict(by_node=by_node, ports=M.ports, empties=M.empties, nodes=M.nodes, zones=list(M.zones), shells=len(M.parts))
    for p in M.parts: p.bm.free()
    return out


def pack_node(bm, zones, pivot=(0, 0, 0)):
    """bmesh -> mesh-source dict of build_modules.py (verts, faces[v, n per corner, uv per corner, zone = material name])"""
    me = bpy.data.meshes.new("_s7pack"); bm.to_mesh(me)
    try: cn = [tuple(c.vector) for c in me.corner_normals]
    except Exception:
        me.calc_normals_split(); cn = [tuple(l.normal) for l in me.loops]
    pv = Vector(pivot); V = [tuple(round(c, 6) for c in (v.co - pv)) for v in me.vertices]; F = []
    for poly in me.polygons:
        n = poly.normal; ax = max(range(3), key=lambda i: abs(n[i])); uv = []; nn = []
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.append([round({0: co.y, 1: co.x, 2: co.x}[ax], 5), round({0: co.z, 1: co.z, 2: co.y}[ax], 5)])
            nn.append([round(x, 5) for x in cn[li]])
        F.append(dict(v=list(poly.vertices), n=nn, uv=uv, zone=mname(zones[poly.material_index])))
    tris = sum(len(p.vertices) - 2 for p in me.polygons); bpy.data.meshes.remove(me)
    return dict(verts=V, faces=F), tris
