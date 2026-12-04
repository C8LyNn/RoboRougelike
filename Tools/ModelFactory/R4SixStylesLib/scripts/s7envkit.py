"""RoboRougelike six-style library, series 2 - P7 (optional experiment): modular ENEMY BASE KIT, industrial first.
Recipes in the mkit API (built in every style by s7mkit, exactly like the modules). Pure set dressing: no ports, no mechanics,
no new arena rules - footprints on the 0.55 m grid (origin on the ground at the centre of the footprint, +Z up, -Y forward).
Pieces tile: floors / walls / ramps meet at grid lines with a 1 mm gap."""
import math
import numpy as np
import mkit as K
from mkit import box, sbox, prism, srev, hull, lathe, cyl, rod, tube, torus, ball, cone, rot, R_to, arc2

G = 0.55; Z = np.array([0, 0, 1.0]); X = np.array([1.0, 0, 0]); Y = np.array([0, 1.0, 0])
ALL = {}
AMBER = (1.00, 0.62, 0.10); RED = (1.00, 0.18, 0.12); CYAN = (0.20, 0.80, 1.00)


def piece(num, name, pl, func, env, glow=AMBER):
    def deco(fn):
        ALL[name] = dict(fn=fn, id=num, name=name, group="E", pl=pl, function=func, glow=glow, wave=1, env=env,
                         notes=["P7 environment kit piece (experiment): set dressing only, no ports, no mechanics"]); return fn
    return deco


def E(nx, ny, h): return [[-nx*G/2, -ny*G/2, 0.0], [nx*G/2, ny*G/2, h]]


@piece(901, "EnvFloor2x2", "Plyta podlogi 2x2", "Modul podlogi bazy (kafel 2x2 komorki).", E(2, 2, 0.12))
def env_floor():
    a = G - 0.001
    box(-a, a, -a, a, 0.0, 0.10, faces="Z")
    for s in (-1, 1):
        sbox(-a + 0.02, a - 0.02, s*0.004 - 0.003, s*0.004 + 0.003, 0.095, 0.1005, "dark", b=0.001)
    for (x, y) in ((-0.40, -0.40), (0.40, -0.40), (0.40, 0.40), (-0.40, 0.40)): cyl(0.03, 0.098, 0.106, "metal", 0.002, 8, at=(x, y, 0))


@piece(902, "EnvWall2x2", "Sciana 2x2", "Prosty segment muru bazy (2 komorki dlugosci, 2 wysokosci).", E(2, 1, 1.10))
def env_wall():
    a = G - 0.001
    box(-a, a, -0.11, 0.11, 0.0, 1.0, faces="yY")
    box(-a, a, -0.16, 0.16, 0.0, 0.14, faces="yYZ")
    box(-a, a, -0.13, 0.13, 1.0, 1.08, faces="yYZ")
    for x in (-0.30, 0.30): sbox(x - 0.05, x + 0.05, -0.135, -0.11, 0.25, 0.85, "dark", b=0.004)
    sbox(-0.20, 0.20, -0.125, -0.11, 0.90, 0.94, "glow", b=0.002)


@piece(903, "EnvWallCorner", "Naroznik muru", "Naroznik 90 stopni laczacy dwa segmenty muru.", E(1, 1, 1.10))
def env_corner():
    prism([(-0.16, -0.16), (0.27, -0.16), (0.27, 0.16), (0.16, 0.27), (-0.16, 0.27)], 0.0, 1.08, "z", s=0.7)
    cyl(0.07, 1.08, 1.098, "dark", 0.006, 12)                      # cap stays inside the 2-cell wall height (1.10 m)
    sbox(-0.17, -0.155, -0.05, 0.05, 0.3, 0.8, "glow", b=0.002)


@piece(904, "EnvRamp2x2", "Rampa 2x2", "Podjazd na wysokosc jednej komorki (2x2 komorki).", E(2, 2, 0.57))
def env_ramp():
    a = G - 0.001; th = math.degrees(math.atan2(0.55, 2*a))
    prism([(-a, 0.0), (a, 0.0), (a, 0.55)], -a, a, (Y, Z, X), s=0.8)
    for k in range(5):
        y = -0.40 + k*0.20; z = 0.55*(y + a)/(2*a)
        sbox(-a + 0.08, a - 0.08, -0.016, 0.016, -0.006, 0.006, "dark", b=0.002, R=rot(X, th), at=(0, y, z))
    for s in (-1, 1): box(s*(a - 0.06) - 0.03, s*(a - 0.06) + 0.03, -a, a, 0.0, 0.05, faces="Z")


@piece(905, "EnvPlatform2x2", "Platforma 2x2", "Podest na nogach (2x2 komorki, wysokosc 1 komorki).", E(2, 2, 0.58))
def env_platform():
    a = G - 0.001
    box(-a, a, -a, a, 0.44, 0.56, faces="Zz")
    for (x, y) in ((-0.45, -0.45), (0.45, -0.45), (0.45, 0.45), (-0.45, 0.45)):
        box(x - 0.06, x + 0.06, y - 0.06, y + 0.06, 0.0, 0.44, faces="xXyY")
        sbox(x - 0.09, x + 0.09, y - 0.09, y + 0.09, 0.0, 0.03, "dark", b=0.004)
    for s in (-1, 1): rod((-0.45, s*0.45, 0.10), (0.45, s*0.45, 0.36), 0.02, "metal", 0.003, 8)


@piece(906, "EnvColumn", "Kolumna", "Slup nosny bazy (1x1, 3 komorki wysokosci).", E(1, 1, 1.65))
def env_column():
    prism(K.ngon(8, 0.21, 22.5), 0.0, 1.55, "z", s=0.7)
    box(-0.26, 0.26, -0.26, 0.26, 0.0, 0.12, faces="xXyYZ")
    box(-0.25, 0.25, -0.25, 0.25, 1.50, 1.62, faces="xXyYZ")
    for z in (0.5, 1.0): torus(0.205, 0.02, "dark", 16, 6, at=(0, 0, z))


@piece(907, "EnvBarrier", "Bariera", "Przeszkoda / bariera betonowa (2 komorki).", E(2, 1, 0.62))
def env_barrier():
    a = G - 0.004
    prism([(-0.25, 0.0), (0.25, 0.0), (0.12, 0.18), (0.07, 0.60), (-0.07, 0.60), (-0.12, 0.18)], -a, a, (Y, Z, X), s=0.8)
    for x in (-0.30, 0.30): sbox(x - 0.06, x + 0.06, -0.22, -0.16, 0.05, 0.09, "dark", b=0.003)
    sbox(-0.35, 0.35, -0.105, -0.095, 0.40, 0.46, "glow", b=0.002, R=rot(X, -7), at=(0, 0, 0))


@piece(908, "EnvGate3x3", "Brama", "Rama bramy / przejscia (3 komorki szerokosci, 3 wysokosci).", E(3, 1, 1.65), RED)
def env_gate():
    for s in (-1, 1):
        box(s*0.69 - 0.12, s*0.69 + 0.12, -0.20, 0.20, 0.0, 1.50, faces="xXyY")          # post plinths stay inside the
        sbox(s*0.69 - 0.13, s*0.69 + 0.13, -0.21, 0.21, 0.0, 0.10, "dark", b=0.006)      # 3-cell footprint (+-0.825 m)
    box(-0.82, 0.82, -0.22, 0.22, 1.40, 1.62, faces="yYZ")
    for x in (-0.45, -0.15, 0.15, 0.45): sbox(x - 0.06, x + 0.06, -0.225, -0.21, 1.46, 1.56, "glow", b=0.002)


@piece(909, "EnvCrate", "Skrzynia", "Skrzynia transportowa (przeszkoda, 1x1x1).", E(1, 1, 0.52))
def env_crate():
    box(-0.25, 0.25, -0.25, 0.25, 0.0, 0.50)
    for z in (0.06, 0.44): sbox(-0.255, 0.255, -0.255, 0.255, z - 0.02, z + 0.02, "dark", b=0.004)


@piece(910, "EnvFuelTank", "Zbiornik paliwa", "Pionowy zbiornik (dekoracja przemyslowa, 1x1x2).", E(1, 1, 1.10))
def env_tank():
    srev([(0, 0.0), (0.24, 0.0), (0.24, 0.95), (0.16, 1.06), (0, 1.08)], 24, 0.8)
    for z in (0.20, 0.75): torus(0.242, 0.016, "dark", 24, 6, at=(0, 0, z))
    cyl(0.05, 1.05, 1.10, "metal", 0.006, 12)
    sbox(-0.04, 0.04, -0.245, -0.235, 0.35, 0.60, "glow", b=0.002)


@piece(911, "EnvPipeRun3", "Ciag rur", "Ciag rur na wspornikach (3 komorki).", E(3, 1, 0.56))
def env_pipes():
    for (y, z, r) in ((-0.08, 0.36, 0.07), (0.10, 0.30, 0.05)):
        cyl(r, -0.80, 0.80, "sec", 0.006, 16, R=R_to(X), at=(0, y, z))
    for x in (-0.55, 0.0, 0.55):
        box(x - 0.04, x + 0.04, -0.20, 0.20, 0.0, 0.26, faces="xX")
        tube(0.072, 0.090, -0.02, 0.02, "dark", 0.003, 16, R=R_to(X), at=(x, -0.08, 0.36))


@piece(912, "EnvLightMast", "Maszt oswietleniowy", "Maszt z lampami (dekoracja, 1x1x4).", E(1, 1, 2.20), CYAN)
def env_mast():
    box(-0.20, 0.20, -0.20, 0.20, 0.0, 0.10, faces="Zxy")
    cyl(0.05, 0.10, 2.0, "sec", 0.004, 12)
    box(-0.22, 0.22, -0.06, 0.06, 1.98, 2.06, faces="yYZ")
    for x in (-0.15, 0.15): sbox(x - 0.06, x + 0.06, -0.08, -0.06, 2.0, 2.05, "glow", b=0.002)
