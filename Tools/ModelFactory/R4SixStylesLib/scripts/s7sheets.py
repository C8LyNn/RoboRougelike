"""RoboRougelike six-style library, series 2 - composes the board sheets (PIL) from the neutral per-part renders (s7board.py)
and the vehicle / assembly renders (s7vehicle.py). Every tile of one sheet comes from the same camera, light, background and
orthographic scale. usage: python3 s7sheets.py RENDERS_ROOT OUT_DIR MATRIX_JSON"""
import os, sys, json, glob
from PIL import Image, ImageDraw, ImageFont
R, OUT, MX = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
LAB = {"1": "01 Clean Futuristic", "2": "02 Brutal Industrial", "3": "03 Arcade Low-Poly", "4": "04 Gritty Industrial", "5": "05 Comic Outline", "6": "06 R41 Modular Tech"}
ST = list("123456")
try:
    F = ImageFont.truetype("DejaVuSans.ttf", 15); FB = ImageFont.truetype("DejaVuSans-Bold.ttf", 22); FS = ImageFont.truetype("DejaVuSans.ttf", 12)
except Exception:
    F = FB = FS = ImageFont.load_default()
mx = json.load(open(MX))
status = {(p["id"], s): (p["styles"][s].get("status") or p["styles"][s]["state"]) for p in mx["parts"] for s in ST}
CATS = [("P0_block", "blocks", "Klocki konstrukcyjne"), ("P0_connector", "connectors", "Laczniki (prety i dzwigary)"), ("P1_weapon", "weapons", "Uzbrojenie"),
        ("P2_movement", "movement", "Naped i ruch"), ("P2_wheel", "wheels", "Kola"), ("P3_module", "modules", "Moduly"), ("P4_deployer", "modules", "Wyrzutnie i generatory (deployery)"),
        ("P4_trap", "modules", "Pulapki (obiekty w swiecie)")]


def tile(path, w, h):
    if path and os.path.exists(path):
        im = Image.open(path).convert("RGB"); s = min(w/im.width, h/im.height); im = im.resize((int(im.width*s), int(im.height*s)))
        t = Image.new("RGB", (w, h), (51, 54, 59)); t.paste(im, ((w - im.width)//2, (h - im.height)//2)); return t
    t = Image.new("RGB", (w, h), (70, 30, 30)); ImageDraw.Draw(t).text((8, h//2 - 8), "brak", fill=(255, 200, 200), font=F); return t


def mark(d, x, y, st):
    col = (60, 200, 90) if st == "BLENDER_PASS" else ((230, 170, 40) if st in ("HOLD",) else (220, 60, 60))
    d.rectangle([x + 4, y + 4, x + 14, y + 14], fill=col)


def part_render(lib, pid, s): return os.path.join(R, "parts", "s" + s, lib, pid + ".jpg")


# ---- 1. category x 6 styles (rows = parts); blocks and modules get the source ("przed") as the first column
for cat, lib, title in CATS:
    ids = [p["id"] for p in mx["parts"] if p["category"] == cat]
    if not ids: continue
    cols = (["0"] if os.path.isdir(os.path.join(R, "parts", "s0", lib)) else []) + ST
    TW, TH, HW = 230, 230, 230
    for page in range(0, len(ids), 12):
        chunk = ids[page:page + 12]
        img = Image.new("RGB", (HW + TW*len(cols), 60 + TH*len(chunk)), (38, 40, 44)); d = ImageDraw.Draw(img)
        d.text((10, 14), f"{title}  -  {len(ids)} typow x 6 stylow  (ta sama kamera, swiatlo, tlo i skala w kategorii)", fill=(255, 255, 255), font=FB)
        for c, s in enumerate(cols): d.text((HW + c*TW + 8, 42), "zrodlo (przed)" if s == "0" else LAB[s], fill=(220, 220, 220), font=FS)
        for r, pid in enumerate(chunk):
            y = 60 + r*TH; d.text((8, y + TH//2 - 10), pid, fill=(240, 240, 240), font=F)
            for c, s in enumerate(cols):
                img.paste(tile(part_render(lib, pid, s), TW - 4, TH - 4), (HW + c*TW + 2, y + 2))
                if s != "0": mark(d, HW + c*TW, y, status.get((pid, s)))
        img.save(os.path.join(OUT, f"board_{cat}_{page//12 + 1:02d}.jpg"), quality=86)
# ---- 2. atlas per style (all parts of one style)
for s in ST:
    items = [(p["category"], {"P0_block": "blocks", "P0_connector": "connectors", "P1_weapon": "weapons", "P2_movement": "movement", "P2_wheel": "wheels"}.get(p["category"], "modules"), p["id"]) for p in mx["parts"]]
    TW = 150; cols = 14; rows = (len(items) + cols - 1)//cols
    img = Image.new("RGB", (TW*cols, 50 + TW*rows), (38, 40, 44)); d = ImageDraw.Draw(img)
    d.text((10, 12), f"Atlas stylu {LAB[s]}  -  {len(items)} czesci katalogu", fill=(255, 255, 255), font=FB)
    for i, (cat, lib, pid) in enumerate(items):
        x, y = (i % cols)*TW, 50 + (i//cols)*TW
        img.paste(tile(part_render(lib, pid, s), TW - 2, TW - 2), (x + 1, y + 1)); mark(d, x, y, status.get((pid, s)))
        d.text((x + 4, y + TW - 16), pid.replace("R4B_", "").replace("R4C_", "").replace("R4W_", "").replace("R4M_", "").replace("R4X_", "").replace("R4D_", "")[:20], fill=(230, 230, 230), font=FS)
    img.save(os.path.join(OUT, f"atlas_style_{s}.jpg"), quality=86)
# ---- 3. vehicles: each vehicle in 6 styles (3/4 front + gameplay)
vroot = os.path.join(R, "vehicles")
names = sorted({os.path.basename(p).rsplit("_s", 1)[0] for p in glob.glob(os.path.join(vroot, "s*", "V*_s*_34front.jpg"))})
for v in names:
    TW, TH = 520, 325
    img = Image.new("RGB", (TW*3, 50 + TH*2*2 + 10), (38, 40, 44)); d = ImageDraw.Draw(img)
    d.text((10, 12), f"{v} - ten sam uklad, te same czesci i funkcje w 6 stylach", fill=(255, 255, 255), font=FB)
    for i, s in enumerate(ST):
        for j, view in enumerate(("34front", "gameplay")):
            x = (i % 3)*TW; y = 50 + ((i//3)*2 + j)*TH
            img.paste(tile(os.path.join(vroot, f"s{s}", f"{v}_s{s}_{view}.jpg"), TW - 4, TH - 4), (x + 2, y + 2))
            d.text((x + 10, y + 8), f"{LAB[s]}  {view}", fill=(255, 255, 255), font=F)
    img.save(os.path.join(OUT, f"vehicle_{v}.jpg"), quality=86)
# ---- 4. all 8 vehicles x 6 styles on one sheet per view (3/4 front, gameplay, close-up)
for view in ("34front", "gameplay", "close"):
    if not names: break
    TW = 300; img = Image.new("RGB", (130 + TW*len(names), 50 + TW*6), (38, 40, 44)); d = ImageDraw.Draw(img)
    d.text((10, 12), f"Pojazdy demonstracyjne P6 - 8 ukladow x 6 stylow ({view})", fill=(255, 255, 255), font=FB)
    for j, v in enumerate(names): d.text((130 + j*TW + 6, 34), v, fill=(220, 220, 220), font=FS)
    for i, s in enumerate(ST):
        d.text((8, 50 + i*TW + TW//2), LAB[s][:12], fill=(230, 230, 230), font=FS)
        for j, v in enumerate(names):
            img.paste(tile(os.path.join(vroot, f"s{s}", f"{v}_s{s}_{view}.jpg"), TW - 4, TW - 4), (130 + j*TW + 2, 50 + i*TW + 2))
    img.save(os.path.join(OUT, f"vehicles_all_{view}.jpg"), quality=86)
# ---- 5. P7 environment kit (experiment) x 6 styles
env = sorted({os.path.basename(p)[:-4] for p in glob.glob(os.path.join(R, "parts", "s1", "env", "R4E_*.jpg"))})
if env:
    TW = 230; img = Image.new("RGB", (230 + TW*6, 60 + TW*len(env)), (38, 40, 44)); d = ImageDraw.Draw(img)
    d.text((10, 14), f"P7 zestaw srodowiska (eksperyment) - {len(env)} elementow x 6 stylow", fill=(255, 255, 255), font=FB)
    for c, s in enumerate(ST): d.text((230 + c*TW + 8, 42), LAB[s], fill=(220, 220, 220), font=FS)
    for r, pid in enumerate(env):
        d.text((8, 60 + r*TW + TW//2 - 10), pid, fill=(240, 240, 240), font=F)
        for c, s in enumerate(ST): img.paste(tile(os.path.join(R, "parts", "s" + s, "env", pid + ".jpg"), TW - 4, TW - 4), (230 + c*TW + 2, 60 + r*TW + 2))
    img.save(os.path.join(OUT, "board_P7_env_01.jpg"), quality=86)
# ---- 6. P0 assembly test (dozens of blocks on the grid) x 6 styles
wa = [os.path.join(R, "walls", f"assembly_s{s}_34front.jpg") for s in ST]
if any(os.path.exists(p) for p in wa):
    TW, TH = 600, 375; img = Image.new("RGB", (TW*3, 50 + TH*2), (38, 40, 44)); d = ImageDraw.Draw(img)
    d.text((10, 12), "P0 test montazu - ten sam uklad dziesiatek blokow w 6 stylach", fill=(255, 255, 255), font=FB)
    for i, s in enumerate(ST):
        x, y = (i % 3)*TW, 50 + (i//3)*TH; img.paste(tile(wa[i], TW - 4, TH - 4), (x + 2, y + 2)); d.text((x + 10, y + 8), LAB[s], fill=(255, 255, 255), font=F)
    img.save(os.path.join(OUT, "board_P0_assembly.jpg"), quality=86)
# ---- 7. P5 tiers T1 / T2 / T3 (material sets, same meshes)
for s in ST:
    tl = sorted({os.path.basename(p).rsplit(f"_s{s}_", 1)[0] for p in glob.glob(os.path.join(R, "tiers", "s" + s, f"*_s{s}_T1.jpg"))})
    if not tl: continue
    TW = 260; img = Image.new("RGB", (200 + TW*3, 60 + TW*len(tl)), (38, 40, 44)); d = ImageDraw.Draw(img)
    d.text((10, 14), f"P5 tiery {LAB[s]} - T1 / T2 / T3 = zestawy materialow na tych samych siatkach", fill=(255, 255, 255), font=FB)
    for c, t in enumerate(("T1", "T2", "T3")): d.text((200 + c*TW + 8, 42), t, fill=(220, 220, 220), font=F)
    for r, it in enumerate(tl):
        d.text((8, 60 + r*TW + TW//2 - 10), it, fill=(240, 240, 240), font=F)
        for c, t in enumerate(("T1", "T2", "T3")): img.paste(tile(os.path.join(R, "tiers", "s" + s, f"{it}_s{s}_{t}.jpg"), TW - 4, TW - 4), (200 + c*TW + 2, 60 + r*TW + 2))
    img.save(os.path.join(OUT, f"board_P5_tiers_s{s}.jpg"), quality=86)
print("SHEETS_DONE", len(os.listdir(OUT)))
