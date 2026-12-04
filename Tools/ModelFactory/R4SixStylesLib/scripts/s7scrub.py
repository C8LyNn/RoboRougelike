"""RoboRougelike six-style library, series 2 - removes the build machine's user folder from every .blend under ROOT, also from the
zstd-compressed ones: each C string holding the user name is overwritten in place by '//' padded with NUL bytes to its original
length (no DNA block size or offset changes, as sanitize_blend_paths.py of R4Weapons938), compressed files are decompressed,
patched and written back as one zstd frame (Blender reads it). Needs the 'zstandard' module (bundled with Blender's Python).
usage: <blender python> s7scrub.py ROOT USERNAME"""
import os, re, sys, json
import zstandard

ROOT, USER = sys.argv[1], sys.argv[2].encode()
ZMAGIC = b"\x28\xb5\x2f\xfd"


def dez(b):
    out = []; rest = b
    while rest:
        d = zstandard.ZstdDecompressor().decompressobj(); out.append(d.decompress(rest)); rest = d.unused_data
    return b"".join(out)


def patch(b):
    b = bytearray(b); n = 0
    for m in list(re.finditer(re.escape(USER), b)):
        s = b.rfind(b"\0", 0, m.start()) + 1; e = b.find(b"\0", m.start())
        if e < 0: continue
        old = bytes(b[s:e]); new = b"//"
        if len(old) < len(new): continue
        b[s:e] = new + b"\0"*(len(old) - len(new)); n += 1
    return bytes(b), n


res = {"files": 0, "patched_files": 0, "strings": 0, "left": []}
for d, _, fs in os.walk(ROOT):
    for f in fs:
        if not f.endswith(".blend"): continue
        p = os.path.join(d, f); b = open(p, "rb").read(); z = b[:4] == ZMAGIC
        raw = dez(b) if z else b
        if not raw.startswith(b"BLENDER"): res["left"].append([f, "not a blend"]); continue
        res["files"] += 1
        if USER not in raw: continue
        fixed, n = patch(raw)
        if USER in fixed: res["left"].append([f, "name left"]); continue
        out = zstandard.ZstdCompressor(level=6).compress(fixed) if z else fixed
        open(p + ".tmp", "wb").write(out); os.replace(p + ".tmp", p)
        res["patched_files"] += 1; res["strings"] += n
json.dump(res, open(os.path.join(os.path.dirname(ROOT.rstrip("\\/")), "_s7_scrub_%s.json" % os.path.basename(ROOT.rstrip("\\/"))), "w"), indent=1)
print("S7SCRUB_DONE", res["files"], res["patched_files"], res["strings"], len(res["left"]))
