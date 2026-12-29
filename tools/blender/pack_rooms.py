"""python pack_rooms.py <room> ...  Saves the finished room pictures for the site: large, and a smaller one for phones"""
import sys, os, glob, shutil
from PIL import Image
W = os.environ["B3D"]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../public/world"); Image.MAX_IMAGE_PIXELS = None
QUAL = {"tea": (62, 70)}  # so many leaves: a lower setting looks the same and is far lighter
for k in sys.argv[1:]:
    q, qs = QUAL.get(k, (86, 80))
    i = Image.open(f"{W}/out/pano_{k}.png").convert("RGB"); i.save(f"{OUT}/pano_{k}.webp", quality=q, method=5); i.resize((4096, 2048), Image.LANCZOS).save(f"{OUT}/pano_{k}_s.webp", quality=qs, method=5)
    if k.endswith("_d"): continue
    shutil.copy(f"{W}/out/room_{k}.json", OUT)
    for f in glob.glob(f"{W}/out/bd_{k}_*.png"):
        if "_d_" not in f: Image.open(f).convert("RGB").save(f"{OUT}/{os.path.basename(f)[:-3]}webp", quality=88, method=5)
    print(k, [os.path.getsize(f) // 1024 for f in (f"{OUT}/pano_{k}.webp", f"{OUT}/pano_{k}_s.webp", f"{OUT}/room_{k}.json")], sum(os.path.getsize(f) for f in glob.glob(f"{OUT}/bd_{k}_*.webp")) // 1024)
