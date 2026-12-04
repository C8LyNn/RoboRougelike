"""container side: unpack the device packs into the repository folder, PNG renders -> JPG (q 88), path hygiene.
usage: python3 s7unpack.py ZIP [ZIP...]   (target: Tools/ModelFactory/R4SixStylesLib)"""
import os, sys, zipfile, re, json, hashlib, subprocess
from PIL import Image
REPO = "/home/claude/roborougelike/Tools/ModelFactory/R4SixStylesLib"
LAB = {"s1": "01_CleanFuturistic", "s2": "02_BrutalIndustrial", "s3": "03_ArcadeLowPoly", "s4": "04_GrittyIndustrial", "s5": "05_ComicOutline", "s6": "06_R41ModularTech"}
done = 0; conv = 0
for zp in sys.argv[1:]:
    with zipfile.ZipFile(zp) as z:
        for n in z.namelist():
            parts = n.replace("\\", "/").split("/")
            if parts[0] in LAB: parts[0] = LAB[parts[0]]
            dst = os.path.join(REPO, *parts); os.makedirs(os.path.dirname(dst), exist_ok=True)
            data = z.read(n)
            if dst.lower().endswith(".png"):
                from io import BytesIO
                im = Image.open(BytesIO(data)).convert("RGB"); dst = dst[:-4] + ".jpg"; im.save(dst, quality=88); conv += 1
            else:
                open(dst, "wb").write(data)
            done += 1
print("unpacked", done, "png->jpg", conv)
