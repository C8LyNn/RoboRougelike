"""container side: numbers for README / status.json / report from the collected data (matrix, vehicles, assembly, tiers, env).
usage: python3 s7readme.py LIBDIR  (reads LIBDIR/inventory/parts_matrix.json, LIBDIR/vehicles/*.json, LIBDIR/assembly/*.json)"""
import os, sys, json, glob
D = sys.argv[1]
mx = json.load(open(os.path.join(D, "inventory", "parts_matrix.json")))
LAB = mx["styles"]; ST = list("123456")
cats = {}
for p in mx["parts"]:
    c = cats.setdefault(p["category"], {"n": 0, **{s: dict(built=0, passed=0) for s in ST}})
    c["n"] += 1
    for s in ST:
        e = p["styles"][s]
        if e["state"] == "BUILT":
            c[s]["built"] += 1
            if e["status"] == "BLENDER_PASS": c[s]["passed"] += 1
rows = ["| kategoria | typów | " + " | ".join(LAB[s].replace("_", " ") for s in ST) + " |", "|---|---|" + "---|"*6]
for k in sorted(cats):
    c = cats[k]; rows.append(f"| {k} | {c['n']} | " + " | ".join(f"{c[s]['passed']}/{c['n']}" for s in ST) + " |")
tot = {s: sum(c[s]["passed"] for c in cats.values()) for s in ST}; n = sum(c["n"] for c in cats.values())
rows.append(f"| **razem** | **{n}** | " + " | ".join(f"**{tot[s]}/{n} ({100*tot[s]/n:.0f}%)**" for s in ST) + " |")
veh = {}
for f in glob.glob(os.path.join(D, "vehicles", "V*_s*.json")):
    j = json.load(open(f)); veh.setdefault(j["vehicle"], {})[j["tag"]] = j
vrows = ["| pojazd | " + " | ".join(f"s{s}" for s in ST) + " |", "|---|" + "---|"*6]
for v in sorted(veh):
    cells = []
    for s in ST:
        j = veh[v].get("s" + s)
        cells.append("-" if not j else (("PASS" if j["PASS"] else "HOLD") + f" ({j['n_parts']} cz., {j['n_pairs']} par, {j['triangles']//1000}k tri)"))
    vrows.append(f"| {v} | " + " | ".join(cells) + " |")
asm = {}
for f in glob.glob(os.path.join(D, "assembly", "assembly_s*.json")):
    j = json.load(open(f)); asm[j["tag"]] = j
arows = [f"| {t} | {'PASS' if j['PASS'] else 'HOLD'} | {j['n_parts']} | {j['n_pairs']} | {len(j['overlaps'])} | {j['triangles']} |" for t, j in sorted(asm.items())]
out = dict(categories=cats, totals=tot, n_types=n, vehicles={v: {t: j["PASS"] for t, j in d.items()} for v, d in veh.items()}, assembly={t: j["PASS"] for t, j in asm.items()})
json.dump(out, open(os.path.join(D, "inventory", "summary_numbers.json"), "w"), indent=1)
open(os.path.join(D, "inventory", "tables.md"), "w").write("\n".join(rows) + "\n\n" + "\n".join(vrows) + "\n\n| styl | wynik | części | pary portów | kolizje | trójkąty |\n|---|---|---|---|---|---|\n" + "\n".join(arows) + "\n")
print("\n".join(rows)); print(); print("\n".join(vrows)); print(); print("\n".join(arows))
