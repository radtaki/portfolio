"""Cane webbing, jamdani and nakshi kantha, drawn stitch by stitch. python textiles.py -> $B3D/int/"""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
O = os.environ["B3D"] + "/int/"; rnd = random.Random(8)
def cane(N=1024, n=6):
    """six-way chair cane: pairs up and across, one strand each diagonal"""
    S = N / n; h = np.zeros((N, N), np.float32); y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    def strand(d, w, z, along):
        global_ = np.clip(1 - (np.abs(d) / w) ** 2, 0, 1) ** .5; return global_ * (z + .16 * np.sin(along * 2 * np.pi / S))
    w = lambda v: (v + S / 2) % S - S / 2
    for o in (-.085, .085):
        h = np.maximum(h, strand(w(x - o * S), S * .055, .62, y)); h = np.maximum(h, strand(w(y - o * S), S * .055, .62, x + S / 2))
    for s in (1, -1): h = np.maximum(h, strand(w(x + s * y - S / 2) / 1.414, S * .06, .8, (x - s * y) / 2))
    a = (h > .02).astype(np.float32); fib = np.random.default_rng(1).normal(0, 1, (N, N)); fib = np.asarray(Image.fromarray(((fib - fib.min()) / np.ptp(fib) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)), np.float32); fib = (fib - fib.mean()) / fib.std()
    c = np.array([214, 172, 108], np.float32) * (.62 + .5 * h[..., None]) * (1 + .05 * fib[..., None]); im = np.concatenate([np.clip(c, 0, 255), a[..., None] * 255], 2).astype(np.uint8); Image.fromarray(im).filter(ImageFilter.GaussianBlur(.7)).save(O + "cane.png")
def buti(d, cx, cy, r, f, k=0):
    """a jamdani flower: woven in small steps, so it is all little blocks"""
    q = r / 9; pat = ["....#....", "...###...", ".#.###.#.", "###.#.###", ".#######.", "###.#.###", ".#.###.#.", "...###...", "....#...."] if k == 0 else ["....#....", "...#.#...", "..#.#.#..", ".#.###.#.", "#.#####.#", ".#.###.#.", "..#.#.#..", "...#.#...", "....#...."]
    for j, l in enumerate(pat):
        for i, ch in enumerate(l):
            if ch == "#": d.rectangle([cx + (i - 4.5) * 2 * q, cy + (j - 4.5) * 2 * q, cx + (i - 3.5) * 2 * q - 1, cy + (j - 3.5) * 2 * q - 1], fill=f)
def jamdani(N=1536):
    a = Image.new("L", (N, N), 105); d = ImageDraw.Draw(a); n = 6; s = N / n
    for j in range(n * 2):
        for i in range(n): buti(d, (i + (j % 2) / 2 + .25) * s, (j + .5) * s / 2, s * .115, 250, j % 2)
    A = np.asarray(a, np.float32); y, x = np.mgrid[0:N, 0:N]; A += 16 * np.sin(x * np.pi / 2) + 16 * np.sin(y * np.pi / 2) + np.random.default_rng(3).normal(0, 9, (N, 1)) + np.random.default_rng(4).normal(0, 9, (1, N)); Image.fromarray(np.clip(A, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6)).save(O + "jamdani.png")
def kantha(name, base, inks, W=2048, H=2600, seed=1):
    """running stitch everywhere: rows of small dashes that follow the shapes"""
    r = random.Random(seed); im = Image.new("RGB", (W, H), base); d = ImageDraw.Draw(im); hm = Image.new("L", (W, H), 128); dh = ImageDraw.Draw(hm)
    def run(pts, col, w=5, on=15, off=9):
        """dashes along a line"""
        L = 0; seg = []; 
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            l = math.hypot(x1 - x0, y1 - y0); n = max(1, int(l / 3))
            for i in range(n):
                t = i / n; p = (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t); L += l / n
                if L % (on + off) < on: seg.append(p)
                elif seg:
                    if len(seg) > 1: d.line(seg, fill=col, width=w); dh.line(seg, fill=205, width=w)
                    seg = []
    def shape(cx, cy, f, rings, step, cols, w=5):
        for k in range(rings):
            pts = []
            for i in range(181): a = i * 2 * math.pi / 180; q = f(a); s = max(0, (q - k * step) / q); pts.append((cx + math.cos(a) * q * s, cy + math.sin(a) * q * s))
            run(pts, cols[k % len(cols)], w)
    pale = tuple(int(c * .9) for c in base)
    for y in range(20, H, 26): run([(0, y + 5 * math.sin(x * .004 + y)) if 0 else (x, y + 4 * math.sin(x * .006 + y * .01)) for x in range(0, W + 1, 32)], pale, 4, 13, 11)
    def lotus(cx, cy, R, m=8):
        for i in range(m):  # petals
            a0 = i * 2 * math.pi / m
            for k in range(9):
                t = 1 - k * .105; P = []
                for j in range(41): u = j / 40 * 2 * math.pi; px, py = R * (.62 + .38 * math.cos(u) * t), R * .2 * math.sin(u) * t * (1 - .35 * math.cos(u)); P.append((cx + px * math.cos(a0) - py * math.sin(a0), cy + px * math.sin(a0) + py * math.cos(a0)))
                run(P, inks[(i % 2) * 1] if k < 7 else inks[2 % len(inks)])
        shape(cx, cy, lambda a: R * .22, 6, R * .035, [inks[2 % len(inks)], inks[0]])
        shape(cx, cy, lambda a: R * (1.13 + .05 * math.cos(m * a)), 3, R * .045, [inks[0], inks[1], inks[1]])
    def kolka(cx, cy, R, rot, fl):
        for k in range(8):
            t = 1 - k * .115; P = []
            for j in range(61):
                u = j / 60 * 2 * math.pi; q = R * t; x = q * .5 * math.sin(u) * (1 + .1 * math.cos(u)); y = -q * .85 * math.cos(u); x += .42 * q * max(0, -y / q) ** 2 * 1.4; x *= fl; P.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
            run(P, inks[0] if k in (0, 1, 5) else inks[1])
    lotus(W / 2, H / 2, W * .27, 12)
    for sx in (-1, 1):
        for sy in (-1, 1): kolka(W / 2 + sx * W * .31, H / 2 + sy * H * .315, W * .13, math.radians(35 * sx * -sy) + (math.pi if sy > 0 else 0), sx * -sy)
    for sx in (-1, 1): lotus(W / 2 + sx * W * .335, H / 2, W * .075, 8)
    for sy in (-1, 1): lotus(W / 2, H / 2 + sy * H * .33, W * .1, 8)
    for q, c in ((60, inks[0]), (76, inks[0]), (92, inks[1]), (210, inks[1]), (226, inks[0]), (242, inks[0])): run([(q, q), (W - q, q), (W - q, H - q), (q, H - q), (q, q)], c)
    for ax in (0, 1):  # border of small leaves
        L = (W, H)[ax] - 240; n = round(L / 92)
        for i in range(n + 1):
            for e in (150, (H, W)[ax] - 150):
                t = 120 + L * i / n; cx, cy = (t, e) if ax == 0 else (e, t)
                for k in range(3): z = 34 - k * 10; run([(cx, cy - z), (cx + z, cy), (cx, cy + z), (cx - z, cy), (cx, cy - z)], inks[(i + k) % 2], 5, 12, 7)
    y, x = np.mgrid[0:H, 0:W]; A = np.asarray(im, np.float32) * (1 + .018 * np.sin(x * 2.1) + .018 * np.sin(y * 2.1) + np.random.default_rng(5).normal(0, .02, (H, W)))[..., None]; Image.fromarray(np.clip(A, 0, 255).astype(np.uint8)).save(O + name + ".jpg", quality=93); hm.filter(ImageFilter.GaussianBlur(1.6)).save(O + name + "_h.jpg", quality=92)
cane(); jamdani(); kantha("kantha", (236, 227, 208), [(150, 38, 34), (34, 62, 96), (196, 132, 40)]); kantha("kantha2", (38, 56, 78), [(232, 220, 196), (206, 120, 70), (224, 178, 90)], seed=4)
