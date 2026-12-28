"""Puts people, movements, animals and traffic into one file for the website: python pack_life.py <out folder> -> life.json + life_*.webp"""
import sys, os, json, zlib, base64, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from squeeze import planes; from PIL import Image
W, OUT = os.environ["B3D"] + "/out/", sys.argv[1] + "/"; blob = b""; size = {}
def arr(a, kind, tag):
    """kind: how it is unpacked: i16, u16, u8, i8, u32"""
    global blob; a = np.asarray(a); a = a.reshape(len(a), -1); k, b = planes(a); h = [kind, a.shape[1], a.shape[0], len(blob), k]; blob += b; size[tag] = size.get(tag, 0) + len(zlib.compress(b, 6)); return h
web = lambda v: np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1); q16 = lambda v, m: np.round(np.clip(v / m, -1, 1) * 32767).astype(np.int64); oct8 = lambda n: np.round(np.clip(n, -1, 1) * 63).astype(np.int64)
J = dict(clips={}, people={}, animals={}, traffic={}); M = np.load(W + "moves.npz"); qs, ps, row = [], [], 0
for k in [f[:-2] for f in M.files if f.endswith("_q")]:
    q, p, (fps, sp) = M[k + "_q"], M[k + "_p"], M[k + "_i"]; n = len(q); q = np.concatenate([q, q[:1]]).astype(np.int64); p = np.concatenate([p, p[:1]]); J["clips"][k] = [row, n, round(float(fps), 3), round(float(sp), 3)]; row += n + 1; qs.append(q); ps.append(p)
Q = np.concatenate(qs); Q = np.round(Q / 32767 * 2047).astype(np.int64)  # frames, bones, xyzw
for b in range(Q.shape[1]):  # keep the sign steady so the differences stay small
    for t in range(1, len(Q)):
        if (Q[t, b] * Q[t - 1, b]).sum() < 0: Q[t, b] *= -1
J["rows"] = row; J["q"] = arr(Q.reshape(row, -1), "i16", "moves"); J["p"] = arr(np.round(np.concatenate(ps) * 10000), "i16", "moves"); J["ref"] = round(float(np.load(W + "ch_lungi.npz")["H"][0, 2]), 4)
def shape(d, i, tag):
    V = web(d[f"V{i}"]); m = float(np.abs(V).max()); return dict(m=m, pos=arr(q16(V, m), "i16", tag), nor=arr(oct8(web(d[f"N{i}"])), "i8", tag), uv=arr(np.round(np.stack([d[f"U{i}"][:, 0], 1 - d[f"U{i}"][:, 1]], 1) * 2047), "u16", tag), bi=arr(d[f"I{i}"], "u8", tag), bw=arr(d[f"W{i}"], "u8", tag), ex=arr(np.stack([d[f"K{i}"], d[f"A{i}"]], 1), "u8", tag), ix=arr(d[f"T{i}"], "u16", tag))
for n in "lungi seller panjabi panjabi2 jeans shirt saree salwar hijab boy".split():
    d = np.load(W + f"ch_{n}.npz"); J["people"][n] = dict(H=[[round(float(x), 4) for x in r] for r in web(d["H"])], lod=[None, shape(d, 1, "people")]); im = Image.open(W + f"ch_{n}.png").convert("RGBA").resize((1024, 1024), Image.LANCZOS); im.save(OUT + f"life_{n}.webp", quality=84, alpha_quality=60, method=6); Image.open(W + f"ch_{n}_n.png").resize((1024, 1024), Image.BOX).save(OUT + f"life_{n}_n.webp", quality=82, method=6)
for n in "dog dogsit doglie cat cow coweat crow pigeon".split():
    d = np.load(W + f"an_{n}.npz"); Y = web(d["Y"]); N = web(d["N"]); F, C = Y.shape[:2]; Y = np.concatenate([Y, Y[:1]]); N = np.concatenate([N, N[:1]]); m = float(np.abs(Y).max()); t = lambda a: a.transpose(1, 0, 2).reshape(-1, 3)  # every point through time: tiny differences
    J["animals"][n] = dict(m=m, n=C, f=F, fps=round(F / float(d["sec"]), 2), pos=arr(np.round(t(Y) / m * 4095), "i16", n), nor=arr(np.round(t(N) * 31), "i8", n), uv=arr(np.round(d["U"] * [2047, 2047]), "u16", n), ix=arr(d["T"], "u16", n)); Image.open(W + f"an_{n}.png").save(OUT + f"life_{n}.webp", quality=84, method=6)
for n in ("rick", "cng"):
    d = np.load(W + f"tr_{n}.npz"); V = web(d["V"]); m = float(np.abs(V).max()); J["traffic"][n] = dict(m=m, piv=d["P"].tolist(), pos=arr(q16(V, m), "i16", n), nor=arr(oct8(web(d["N"])), "i8", n), uv=arr(np.round(d["U"] * 4095), "u16", n), ex=arr(np.stack([d["K"], d["A"], d["M"]], 1), "u8", n), ix=arr(d["T"], "u16", n)); Image.open(W + f"tr_{n}.png").save(OUT + f"life_{n}.webp", quality=88, method=6)
def save(f, q): q["bin"] = base64.b64encode(zlib.compress(blob, 9)).decode(); json.dump(q, open(OUT + f, "w"), separators=(",", ":")); print(f, "KB", os.path.getsize(OUT + f) // 1024)
# phones get the light bodies only, and one good one: the tea man, whom you stand in front of
fine = lambda n: shape(np.load(W + f"ch_{n}.npz"), 0, "people"); J["people"]["seller"]["lod"][0] = fine("seller"); save("life_s.json", dict(J, people={n: dict(p, lod=[p["lod"][1]] + ([p["lod"][0]] if n == "seller" else [])) for n, p in J["people"].items()}))
for n, p in J["people"].items(): p["lod"][0] = p["lod"][0] or fine(n)
save("life.json", J); print({k: v // 1024 for k, v in size.items()}, "rows", row, "pics", sum(os.path.getsize(OUT + f) for f in os.listdir(OUT) if f.startswith("life_") and f.endswith("webp")) // 1024)
