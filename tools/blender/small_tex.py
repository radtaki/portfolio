"""python small_tex.py <public/world>  Phones show surfaces at 512 pixels at most, so they get their own smaller files in tex_s"""
import sys, os, json, glob
from PIL import Image
D = sys.argv[1]; T = json.load(open(f"{D}/tex.json")); art, other = set(), set()
for f in glob.glob(f"{D}/seg*.json") + [f"{D}/rickshaw.json"]:
    for n, m in json.load(open(f))["mats"].items():
        if m.get("map") in T["tex"]: (art if n.startswith("art_") else other).add(T["tex"][m["map"]])
        if m.get("nor") in T["tex"]: other.add(T["tex"][m["nor"]])
        if m.get("rough") in T.get("rm", {}): other.add(T["rm"][m["rough"]])
os.makedirs(f"{D}/tex_s", exist_ok=True); [os.remove(f) for f in glob.glob(f"{D}/tex_s/*.webp")]; T["small"] = []
for f in sorted(other):  # signs and posters (art) stay sharp
    i = Image.open(f"{D}/tex/{f}"); k = 512 / max(i.size); o = f"{D}/tex_s/{f}"
    if k >= 1: continue
    i.resize((round(i.width * k), round(i.height * k)), Image.LANCZOS).save(o, quality=80, method=6)
    if os.path.getsize(o) < .8 * os.path.getsize(f"{D}/tex/{f}"): T["small"].append(f)
    else: os.remove(o)
json.dump(T, open(f"{D}/tex.json", "w"), separators=(",", ":")); print(len(T["small"]), "small ones", len(art), "signs", len(other), "surfaces")
