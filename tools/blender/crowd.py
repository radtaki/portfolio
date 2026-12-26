"""Everyone who lives on the street. python crowd.py <name>... -> out/ch_<name>.npz + a test picture; clothes are cut from the body, so they move with it."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
from lib import *; import human, numpy as np
from mathutils import kdtree, noise as N
from PIL import Image, ImageDraw
BONES = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"] + [f"{b}_{s}" for s in "lr" for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")]
PAR = {"spine_01": "pelvis", "spine_02": "spine_01", "spine_03": "spine_02", "neck_01": "spine_03", "head": "neck_01"}
for s in "lr": PAR.update({f"clavicle_{s}": "spine_03", f"upperarm_{s}": f"clavicle_{s}", f"lowerarm_{s}": f"upperarm_{s}", f"hand_{s}": f"lowerarm_{s}", f"thigh_{s}": "pelvis", f"calf_{s}": f"thigh_{s}", f"foot_{s}": f"calf_{s}", f"ball_{s}": f"foot_{s}"})
IX = {b: i for i, b in enumerate(BONES)}
# atlas: skin top left, cloth A top right, cloth B bottom left, hair / shoes / eyes / plain bottom right
SZ = 1024; Q = dict(skin=(0, .5, .5), A=(.5, .5, .5), B=(0, 0, .5), hair=(.5, .25, .25), shoes=(.75, .25, .25), eyes=(.5, 0, .25), plain=(.75, 0, .25))
# who:      skin, macro, hair, shoes, garments
WHO = dict(
    lungi=("middleage_asian_male", dict(age=.62, weight=.35, muscle=.55), "short04", None, [("shirt", "A", dict(sleeve=.55)), ("lungi", "B", {})]),
    seller=("middleage_asian_male", dict(age=.7, weight=.5, muscle=.5), "short02", None, [("vest", "A", {}), ("lungi", "B", {}), ("gamcha", "A", {})]),
    panjabi=("old_asian_male", dict(age=.85, weight=.5), None, None, [("trousers", "B", {}), ("kurta", "A", dict(long=.52, sleeve=1.0)), ("cap", "plain", {})]),
    panjabi2=("young_asian_male", dict(age=.5, weight=.38), "short02", None, [("trousers", "B", {}), ("kurta", "A", dict(long=.5, sleeve=1.0))]),
    jeans=("young_asian_male", dict(age=.5, weight=.4), "short01", "shoes02", "male_casualsuit03"),
    shirt=("middleage_asian_male", dict(age=.6, weight=.55), "short04", "shoes04", "male_casualsuit06"),
    saree=("middleage_asian_female", dict(gender=0., age=.6, weight=.5, height=.36), "ponytail01", None, [("shirt", "B", dict(sleeve=.42, short=1)), ("lungi", "A", dict(pleat=1)), ("pallu", "A", {})]),
    salwar=("young_asian_female", dict(gender=0., age=.5, weight=.38, height=.36), "long01", None, [("trousers", "B", dict(loose=.022)), ("kurta", "A", dict(long=.56, sleeve=.8, flare=.05)), ("orna", "B", {})]),
    hijab=("young_asian_female", dict(gender=0., age=.52, weight=.45, height=.36), None, None, [("trousers", "B", dict(loose=.02)), ("kurta", "A", dict(long=.8, sleeve=1.0, flare=.08)), ("scarf", "B", {})]),
    boy=("young_asian_male", dict(age=.19, weight=.4, muscle=.4, height=.5), "short02", None, [("shorts", "B", {}), ("shirt", "A", dict(sleeve=.45))]),
)
def cloth_art(kind, seed=1):
    """brightness of the cloth, 512 square; the colour is chosen on the street"""
    r = np.random.default_rng(seed); y, x = np.mgrid[0:512, 0:512].astype(np.float32); a = np.full((512, 512), .86, np.float32)
    if kind == "check":
        for p, w, d in ((64, 26, .24), (64, 6, .2), (32, 2, .14)): a -= d * ((x % p) < w) + d * ((y % p) < w)
        a[:18] = .5; a[-18:] = .5
    if kind == "print":
        for j in range(16):
            for i in range(16): cx, cy = (i + (j % 2) / 2 + .3) * 32, (j + .5) * 32; q = np.hypot((x - cx + 256) % 512 - 256, y - cy); t = np.arctan2(y - cy, (x - cx + 256) % 512 - 256); a = np.where(q < 9 * (.72 + .28 * np.cos(5 * t)), .5 if (i + j) % 2 else 1.25, a)
    if kind == "border": a[:70] = 1.22; a[14:22] = .5; a[52:58] = .5; a[-90:] = 1.22; a[-80:-70] = .5; a[-24:-16] = .5; a = np.where(((x + (y // 32 % 2) * 32) % 64 - 32) ** 2 + (y % 64 - 32) ** 2 < 26, 1.2, a)
    if kind == "stripe": a -= .16 * ((x % 24) < 3)
    a *= 1 + .05 * np.sin(x * 1.57) * np.sin(y * 1.57) + r.normal(0, .025, a.shape); return np.clip(a * .78, 0, 1)
KIND = dict(lungi=("stripe", "check"), seller=("none", "check"), panjabi=("none", "none"), panjabi2=("print", "none"), saree=("border", "none"), salwar=("print", "none"), hijab=("none", "print"), boy=("none", "none"))
class Body:
    def __init__(s, name):
        skin, mac, hair, shoes, gar = WHO[name]; suit = gar if isinstance(gar, str) else None
        s.r, b = human.person(name, skin, (suit,) if suit else (), hair, shoes, mac); bpy.context.view_layer.update(); s.name, s.parts, s.tex = name, [], {}; mw = s.r.matrix_world
        s.head = {k: np.array(mw @ s.r.data.bones[k].head_local) for k in BONES}; s.tail = {k: np.array(mw @ s.r.data.bones[k].tail_local) for k in BONES}
        up = {}  # fingers follow the hand
        for bo in s.r.data.bones:
            q = bo
            while q and q.name not in IX: q = q.parent
            up[bo.name] = IX[q.name] if q else 0
        for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(name)]:
            for m in [m for m in o.modifiers if m.type == "ARMATURE"]: o.modifiers.remove(m)
            apply(o); d = o.data; M = o.matrix_world; d.calc_loop_triangles(); W_ = np.zeros((len(d.vertices), len(BONES)), np.float32); names = {g.index: g.name for g in o.vertex_groups}
            for v in d.vertices:
                for g in v.groups:
                    if names[g.group] in up: W_[v.index, up[names[g.group]]] += g.weight
            W_ /= np.maximum(W_.sum(1, keepdims=True), 1e-6); co = np.array([M @ v.co for v in d.vertices], np.float32); F = np.array([p.vertices[:] if len(p.vertices) == 4 else (*p.vertices, p.vertices[-1]) for p in d.polygons], np.int32); uv = np.zeros((len(F), 4, 2), np.float32); u = d.uv_layers[0].data
            for i, p in enumerate(d.polygons): L = list(p.loop_indices); uv[i] = [u[k].uv[:] for k in (L if len(L) == 4 else L + L[-1:])]
            im = next((n.image for m in d.materials if m for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.colorspace_settings.name == "sRGB"), None)
            k = "skin" if o is b else "A" if suit and suit in o.name else "shoes" if "shoes" in o.name else "eyes" if any(q in o.name.lower() for q in ("poly", "eye")) and "brow" not in o.name.lower() and "lash" not in o.name.lower() else "hair"
            if "lash" in o.name.lower() or "brow" in o.name.lower(): continue
            if im and k not in s.tex: a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); s.tex[k] = Image.fromarray((np.clip(a.reshape(im.size[1], im.size[0], 4)[::-1], 0, 1) * 255).astype(np.uint8))
            if o is b: s.co, s.F, s.W, s.uv = co, F, W_, uv; s.dom = W_.argmax(1); s.kill = np.zeros(len(F), bool)
            else: s.parts.append([co, F, W_, uv, k, 1 if k == "A" else 0])
        s.n = s.normals(s.co, s.F); s.kd = kdtree.KDTree(len(s.co)); [s.kd.insert(p, i) for i, p in enumerate(s.co)]; s.kd.balance(); used = np.unique(s.F); s.floor = s.co[used][:, 2].min(); s.top = s.co[used][:, 2].max(); s.H = s.top - s.floor
        s.nfit = {}
        if not suit:
            for g, k, o in gar: getattr(s, g)(k, **o)
    @staticmethod
    def normals(co, F):
        n = np.zeros_like(co); fn = np.cross(co[F[:, 2]] - co[F[:, 0]], co[F[:, 3]] - co[F[:, 1]])
        for i in range(4): np.add.at(n, F[:, i], fn)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    def cut(s, sel, k, off, uvf, hide=True, relax=6, m=1):
        """lift a patch of skin off the body and let it hang: this is a garment"""
        fs = sel[s.F].all(1); F = s.F[fs]; ids, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 4); co = s.co[ids] + s.n[ids] * (off(s.co[ids])[:, None] if callable(off) else off); nb = [set() for _ in ids]
        for f in F:
            for i in range(4): nb[f[i]].update((f[i - 1], f[(i + 1) % 4]))
        for _ in range(relax): co = co * .45 + .55 * np.array([co[list(q)].mean(0) if q else co[i] for i, q in enumerate(nb)])
        # never let the cloth sink into the skin
        d = ((co - s.co[ids]) * s.n[ids]).sum(1); mn = .006; co += s.n[ids] * np.maximum(0, mn - d)[:, None]
        for i in range(len(co)): p = co[i]; w = .0035 * N.noise(V((p[0] * 16, p[1] * 16, p[2] * 9))) + .002 * N.noise(V((p[0] * 40, p[1] * 40, p[2] * 24))); co[i] += s.n[ids][i] * w
        if hide:  # skin well inside the garment is never seen
            ins = sel.copy(); 
            for _ in range(2): bad = np.zeros(len(s.co), bool); f2 = s.F[~ins[s.F].all(1)]; bad[f2.ravel()] = True; ins &= ~bad
            s.kill |= ins[s.F].any(1) & fs
        s.parts.append([co, F, s.W[ids], uvf(co)[F], k, m]); return co, ids
    def cyl(s, co, rep=1, z0=None, z1=None): z0, z1 = (co[:, 2].min(), co[:, 2].max()) if z0 is None else (z0, z1); return np.stack([np.abs(np.arctan2(co[:, 0], -co[:, 1]) / np.pi) * rep % 1.0001, np.clip((co[:, 2] - z0) / (z1 - z0 + 1e-6), 0, 1)], 1)
    def arm(s, frac):
        """which skin a sleeve covers. frac: 1 = to the wrist, .5 = half way to the elbow and a bit"""
        ok = np.zeros(len(s.co), bool)
        for q in "lr":
            a, b, c = s.head["upperarm_" + q], s.head["lowerarm_" + q], s.head["hand_" + q]; L1 = np.linalg.norm(b - a); L2 = np.linalg.norm(c - b); t = np.where(np.isin(s.dom, [IX["upperarm_" + q]]), ((s.co - a) @ ((b - a) / L1)) / (L1 + L2), np.where(s.dom == IX["lowerarm_" + q], (L1 + (s.co - b) @ ((c - b) / L2)) / (L1 + L2), 9)); ok |= (t < frac * .97)
        return ok
    def torso(s, lo): 
        d = np.isin(s.dom, [IX[x] for x in ("spine_01", "spine_02", "spine_03", "pelvis", "clavicle_l", "clavicle_r", "thigh_l", "thigh_r", "neck_01")]); nk = s.head["neck_01"]; return d & (s.co[:, 2] > lo) & ~((s.co[:, 2] > nk[2] + .012 * s.H + .35 * (s.co[:, 1] - nk[1])))
    def shirt(s, k, sleeve=.55, short=0, loose=.014):
        hip = s.head["thigh_l"][2]; lo = s.head["spine_02"][2] - .02 if short else hip - .035 * s.H; sel = s.torso(lo) | (s.arm(sleeve) & (s.co[:, 2] > 0)); s.cut(sel, k, loose if not short else .006, lambda c: s.cyl(c, 2))
    def vest(s, k): sel = s.torso(s.head["thigh_l"][2] - .02) & ~((s.co[:, 2] > s.head["neck_01"][2] - .045 * s.H) & (np.abs(s.co[:, 0]) < .045)) & ~np.isin(s.dom, [IX["neck_01"]]); s.cut(sel, k, .007, lambda c: s.cyl(c, 1), m=0 if 0 else 1)
    def trousers(s, k, loose=.016, to=.93): kn = s.head["calf_l"][2]; an = s.head["foot_l"][2]; d = np.isin(s.dom, [IX[x + q] for x in ("thigh_", "calf_") for q in "lr"] + [IX["pelvis"]]) & (s.co[:, 2] < s.head["spine_01"][2] + .02) & (s.co[:, 2] > an + (kn - an) * (1 - to) + .01); s.cut(d, k, loose, lambda c: s.cyl(c, 2), relax=9)
    def shorts(s, k): d = np.isin(s.dom, [IX["thigh_l"], IX["thigh_r"], IX["pelvis"]]) & (s.co[:, 2] < s.head["spine_01"][2] + .02) & (s.co[:, 2] > s.head["calf_l"][2] + .03); s.cut(d, k, .018, lambda c: s.cyl(c, 2), relax=8)
    def skirt(s, k, z1, z0, flare, folds, amp, ease=.012, pleat=0, tuck=0, m=1, seg=56, rows=16):
        """a tube of cloth from the waist down, hung round both legs"""
        used = np.unique(s.F); P = s.co[used]; leg = P[np.isin(s.dom[used], [IX[x] for x in ("pelvis", "spine_01", "spine_02", "thigh_l", "thigh_r", "calf_l", "calf_r")])]; co, W_ = [], []; hip = s.head["thigh_l"][2]; kn = s.head["calf_l"][2]; prev = None
        for j in range(rows + 1):
            t = j / rows; z = z1 + (z0 - z1) * t; R = leg[np.abs(leg[:, 2] - z) < .022]; R = R if len(R) > 6 else leg[np.argsort(np.abs(leg[:, 2] - z))[:40]]; cx, cy = 0, (R[:, 1].min() + R[:, 1].max()) / 2; rx, ry = np.abs(R[:, 0]).max() + ease, (R[:, 1].max() - R[:, 1].min()) / 2 + ease
            if prev: rx, ry, cy = max(rx, prev[0] * .985), max(ry, prev[1] * .985), cy * .3 + prev[2] * .7
            prev = (rx, ry, cy); rx += flare * t; ry += flare * t; hug = max(0, 1 - t / .22); hug = hug * hug * (3 - 2 * hug)
            if hug: ang = np.arctan2(R[:, 1] - cy, R[:, 0]); rad = np.hypot(R[:, 0], R[:, 1] - cy)
            for i in range(seg):
                a = 2 * pi * i / seg; f = amp * t ** .7 * (sin(folds * a + 1.3 * sin(2 * a)) + .5 * sin(folds * 1.7 * a + 2)); 
                if pleat: q = max(0, 1 - abs(((a + pi / 2 + pi) % (2 * pi)) - pi) / .55); f += .012 * q * sin(a * 40) + .012 * q * t  # front pleats of a saree
                n = 2.5; c_, s_ = cos(a), sin(a); g = (abs(c_) ** n + abs(s_) ** n) ** (-1 / n); x, y = (rx + f) * c_ * g, (ry + f) * s_ * g
                if hug: q = np.abs((ang - a + pi) % (2 * pi) - pi) < .3; rr = (rad[q].max() if q.any() else rad.max()) + .017; l = hypot(x, y); x, y = [e * ((1 - hug) + hug * rr / l) for e in (x, y)]
                y += cy; co.append((cx + x, y, z)); w = np.zeros(len(BONES), np.float32); lr = np.clip(.5 + x / (rx * 1.15) * .5, 0, 1); lr = lr * lr * (3 - 2 * lr); h = np.clip((hip + .05 - z) / .2, 0, 1); c = np.clip((kn + .05 - z) / .22, 0, 1) * .62
                w[IX["pelvis"]] = 1 - h; w[IX["thigh_l"]] = h * lr * (1 - c); w[IX["thigh_r"]] = h * (1 - lr) * (1 - c); w[IX["calf_l"]] = h * lr * c; w[IX["calf_r"]] = h * (1 - lr) * c; W_.append(w)
        co = np.array(co, np.float32); F = np.array([(j * seg + i, (j + 1) * seg + i, (j + 1) * seg + (i + 1) % seg, j * seg + (i + 1) % seg) for j in range(rows) for i in range(seg)]); uv = np.array([[((i + (e in (2, 3))) / seg * 1.0, 1 - (j + (e in (1, 2))) / rows) for e in range(4)] for j in range(rows) for i in range(seg)], np.float32); s.parts.append([co, F, np.array(W_), uv, k, m])
        fz = s.co[s.F][:, :, 2]; d = np.isin(s.dom[s.F], [IX[x] for x in ("pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r", "spine_01")]).all(1); s.kill |= d & (fz.max(1) < z1 - .02) & (fz.min(1) > z0 + .06); return co
    def lungi(s, k, pleat=0): an = s.head["foot_l"][2]; z1 = s.head["spine_01"][2] + .035 * s.H * (1 if pleat else .6); s.skirt(k, z1, an - .015 if pleat else an + .05, .03 if pleat else .045, 7, .006 if pleat else .011, pleat=pleat); 
    def kurta(s, k, long=.5, sleeve=1.0, flare=.03):
        w = s.head["spine_01"][2] + .03; sel = s.torso(w - .06) | s.arm(sleeve); s.cut(sel, k, .013, lambda c: s.cyl(c, 2) * (1, .5) + (0, .5)); lo = w - long * (w - s.head["foot_l"][2]) * 1.0; s.skirt(k, w + .015, lo, flare, 6, .007, ease=.02)
    def cap(s, k): h = s.head["head"]; P = s.co[np.unique(s.F)]; hd = P[P[:, 2] > s.top - .05 * s.H]; cy = (hd[:, 1].min() + hd[:, 1].max()) / 2 + .004; s.dome(k, (0, cy, s.top - .047 * s.H), .0585 * s.H, .054 * s.H)
    def dome(s, k, c, r, h):
        co, F = [], []; n = 24; pr = [(1.0, 0), (1.01, .5), (.98, .86), (.86, .98), (.5, 1.03), (.02, 1.05)]
        for q, z in pr: co += [(c[0] + r * .92 * q * cos(2 * pi * i / n), c[1] + r * 1.12 * q * sin(2 * pi * i / n), c[2] + h * z) for i in range(n)]
        F = np.array([(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(pr) - 1) for i in range(n)]); W_ = np.zeros((len(co), len(BONES)), np.float32); W_[:, IX["head"]] = 1; s.parts.append([np.array(co, np.float32), F, W_, np.full((len(F), 4, 2), .5, np.float32) if 0 else np.full((len(F), 4, 2), (.2, .5), np.float32), k, 0])
    def strip(s, k, path, width, off=.022, uvr=(0, 1), folds=3, m=2, tail=0):
        """a length of cloth laid along the body: pallu, orna, gamcha"""
        P_ = catmull(path, 10); co, W_, uv = [], [], []; nw = 9; L = len(P_)
        for i, p in enumerate(P_):
            d = (P_[min(L - 1, i + 1)] - P_[max(0, i - 1)]).normalized(); _, ix, _ = s.kd.find(p); n = V(s.n[ix].tolist()); sd = d.cross(n).normalized(); wd = width(i / (L - 1)) if callable(width) else width
            for j in range(nw):
                u = j / (nw - 1); q = p + sd * ((u - .5) * wd); c, ix, dist = s.kd.find(q); nn = V(s.n[ix].tolist()); hang = max(0, dist - .03); pos = (V(c) + nn * off) if dist < .05 else q; pos = pos + nn * (.006 * sin(u * folds * 2 * pi + i * .12)); co.append(pos); w = s.W[ix].copy(); 
                for a in ("upperarm", "lowerarm", "hand"): 
                    for z in "lr": w[IX["spine_03"]] += w[IX[f"{a}_{z}"]] * .8; w[IX[f"{a}_{z}"]] *= .2
                W_.append(w / w.sum()); uv.append((u if 0 else uvr[0] + (uvr[1] - uvr[0]) * i / (L - 1), u))
        F = np.array([(i * nw + j, i * nw + j + 1, (i + 1) * nw + j + 1, (i + 1) * nw + j) for i in range(L - 1) for j in range(nw - 1)]); s.parts.append([np.array(co, np.float32), F, np.array(W_), np.array(uv, np.float32)[F], k, m])
    def at(s, b, x=0, y=0, z=0): p = s.head[b]; return V((p[0] + x * s.H, p[1] + y * s.H, p[2] + z * s.H))
    def pallu(s, k): c = s.at("spine_03"); sh = s.at("upperarm_l"); h = s.at("spine_01"); s.strip(k, [(-.09 * s.H, h.y - .05 * s.H, h.z), (-.02 * s.H, h.y - .085 * s.H, h.z + .06 * s.H), (.035 * s.H, c.y - .085 * s.H, c.z), (sh.x * .62, sh.y - .035 * s.H, sh.z + .035 * s.H), (sh.x * .66, sh.y + .05 * s.H, sh.z + .01 * s.H), (sh.x * .6, sh.y + .085 * s.H, sh.z - .12 * s.H), (sh.x * .55, sh.y + .1 * s.H, h.z - .02 * s.H), (sh.x * .55, sh.y + .11 * s.H, h.z - .13 * s.H)], lambda t: (.17 if t < .35 else .1 + .1 * max(0, t - .6)) * s.H, m=1)
    def orna(s, k):
        sh = s.at("upperarm_l"); c = s.at("spine_03"); h = s.at("spine_01"); f = lambda x: x
        s.strip(k, [(-sh.x * .72, sh.y + .09 * s.H, c.z - .1 * s.H), (-sh.x * .72, sh.y + .06 * s.H, sh.z + .0), (-sh.x * .6, sh.y - .03 * s.H, sh.z + .03 * s.H), (-.045 * s.H, c.y - .085 * s.H, c.z + .035 * s.H), (0, c.y - .095 * s.H, c.z + .005 * s.H), (.045 * s.H, c.y - .085 * s.H, c.z + .035 * s.H), (sh.x * .6, sh.y - .03 * s.H, sh.z + .03 * s.H), (sh.x * .72, sh.y + .06 * s.H, sh.z), (sh.x * .72, sh.y + .1 * s.H, c.z - .12 * s.H)], .1 * s.H)
    def gamcha(s, k): sh = s.at("upperarm_l"); c = s.at("spine_03"); s.strip("B", [(sh.x * .62, c.y - .1 * s.H, c.z - .09 * s.H), (sh.x * .62, c.y - .085 * s.H, c.z + .02 * s.H), (sh.x * .62, sh.y - .02 * s.H, sh.z + .04 * s.H), (sh.x * .62, sh.y + .06 * s.H, sh.z + .01 * s.H), (sh.x * .6, sh.y + .09 * s.H, c.z - .06 * s.H)], .075 * s.H, m=3)
    def scarf(s, k):
        h, nk = s.head["head"], s.head["neck_01"]; hd = np.isin(s.dom, [IX["head"], IX["neck_01"]]) | ((s.co[:, 2] > s.head["upperarm_l"][2] - .02 * s.H) & (np.hypot(s.co[:, 0], s.co[:, 1] - nk[1]) < .12 * s.H)); zc = s.top - .066 * s.H; yf = s.co[(s.dom == IX["head"])][:, 1].min(); face = (((s.co[:, 0]) / (.036 * s.H)) ** 2 + ((s.co[:, 2] - zc + .012 * s.H) / (.052 * s.H)) ** 2 < 1) & (s.co[:, 1] < h[1] - .012 * s.H); s.cut(hd & ~face, k, lambda c: np.where(c[:, 2] > nk[2] + .02, .011, .02), lambda c: s.cyl(c, 1), relax=5, m=2)
        ear = np.isin(s.dom, [IX["head"]]) & (np.abs(s.co[:, 0]) > .036 * s.H); s.kill |= ear[s.F].any(1)
    def finish(s):
        F = s.F[~s.kill]; P = [[s.co, F, s.W, s.uv[~s.kill], "skin", 0]] + s.parts; V_, T_, U_, W_, K_ = [], [], [], [], []
        if not any(p[4] == "shoes" for p in s.parts):  # rubber sandals
            for sd in "lr":
                ft = s.co[np.isin(s.dom, [IX["foot_" + sd], IX["ball_" + sd]]) & (s.co[:, 2] < s.head["foot_" + sd][2])]; x0, x1, y0, y1 = ft[:, 0].min(), ft[:, 0].max(), ft[:, 1].min(), ft[:, 1].max(); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; n = 20; co = []
                a0 = (ft[ft[:, 1] < cy - .06][:, 0].mean() - ft[ft[:, 1] > cy + .06][:, 0].mean()) / (y1 - y0) * 1.4
                for z in (.004, -.012): co += [(cx - a0 * sin(2 * pi * i / n) * (y1 - y0) / 2 + cos(2 * pi * i / n) * .042 * s.H / 1.65, cy + sin(2 * pi * i / n) * (y1 - y0 + .016) / 2, s.floor + z) for i in range(n)]
                co += [(cx, cy, s.floor + .004), (cx, cy, s.floor - .012)]; F = np.array([(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(2 * n, (i + 1) % n, i, i) for i in range(n)] + [(2 * n + 1, n + i, n + (i + 1) % n, n + (i + 1) % n) for i in range(n)]); w = np.zeros((len(co), len(BONES)), np.float32); tt = np.clip((cy - .03 - np.array(co)[:, 1]) / .05, 0, 1); w[:, IX["ball_" + sd]] = tt; w[:, IX["foot_" + sd]] = 1 - tt; P.append([np.array(co, np.float32), F, w, np.full((len(F), 4, 2), (.8, .5), np.float32), "plain", 0])
            s.floor -= .012
        s.floor = min(p[0][np.unique(p[1])][:, 2].min() for p in P)
        for co, F, W1, uv, k, m in P:
            x, y, z = Q[k]; ids, inv = np.unique(np.concatenate([F.reshape(-1, 1).astype(np.float64), np.round(uv.reshape(-1, 2), 4)], 1), axis=0, return_inverse=True); inv = inv.ravel() + sum(len(v) for v in V_); vi = ids[:, 0].astype(int); V_.append(co[vi]); u = np.clip(ids[:, 1:] % 1.00001, .004, .996); U_.append(u * z + (x, y)); W_.append(W1[vi]); K_.append(np.full(len(vi), m, np.uint8)); q = inv.reshape(-1, 4); T_ += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
        V_, U_, W_, K_ = map(np.concatenate, (V_, U_, W_, K_)); T_ = np.concatenate(T_); T_ = T_[(T_[:, 0] != T_[:, 1]) & (T_[:, 1] != T_[:, 2]) & (T_[:, 0] != T_[:, 2])]; V_ = V_ - (0, 0, s.floor); return V_.astype(np.float32), T_, U_.astype(np.float32), W_, K_
    def atlas(s):
        im = np.zeros((SZ, SZ, 4), np.uint8); im[..., 3] = 255; h = SZ // 2; a, b = KIND.get(s.name, ("none", "none"))
        def put(k, pic): x, y, z = Q[k]; n = int(z * SZ); X, Y = int(x * SZ), int((1 - y - z) * SZ); im[Y:Y + n, X:X + n] = np.asarray(pic.convert("RGBA").resize((n, n), Image.LANCZOS))
        g = lambda c: Image.fromarray((np.repeat(c[..., None], 3, 2) * 255).astype(np.uint8)); put("A", g(cloth_art(a, 1))); put("B", g(cloth_art(b, 2))); pl = Image.new("RGB", (256, 256), (236, 230, 216)); pl.paste((58, 40, 30), (128, 0, 256, 256)); put("plain", pl)
        for k, t in s.tex.items(): put(k, t)
        return im
def lighten(o, V_, T_, U_, W_, K_, cap, protect=.0):
    """the same person with fewer triangles; faces and hands keep more of theirs"""
    d = bpy.data.meshes.new("l"); d.from_pydata(V_.tolist(), [], T_.tolist()); q = bpy.data.objects.new("l", d); link(q); uv = d.uv_layers.new(name="UVMap"); li = np.empty(len(d.loops), np.int32); d.loops.foreach_get("vertex_index", li); uv.data.foreach_set("uv", U_[li].ravel())
    gs = [q.vertex_groups.new(name=f"b{i}") for i in range(W_.shape[1])] + [q.vertex_groups.new(name=f"k{i}") for i in range(4)]
    for i in range(W_.shape[1]):
        for v in np.nonzero(W_[:, i] > .01)[0]: gs[i].add([int(v)], float(W_[v, i]), "REPLACE")
    for v, k in enumerate(K_): gs[W_.shape[1] + int(k)].add([v], 1.0, "REPLACE")
    pg = q.vertex_groups.new(name="p"); hd = W_[:, IX["head"]] + .5 * (W_[:, IX["hand_l"]] + W_[:, IX["hand_r"]]); [pg.add([int(v)], float(1 - .75 * min(1, hd[v])), "REPLACE") for v in range(len(V_))]
    bm = bmesh.new(); bm.from_mesh(d); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(d); bm.free(); m = q.modifiers.new("d", "DECIMATE"); m.ratio = min(1, cap / len(d.polygons)); m.use_collapse_triangulate = True
    if protect: m.vertex_group = "p"; m.vertex_group_factor = protect
    apply(q); d = q.data; d.polygons.foreach_set("use_smooth", np.ones(len(d.polygons), bool)); nl = len(d.loops); vi = np.empty(nl, np.int32); d.loops.foreach_get("vertex_index", vi); uvs = np.empty(nl * 2, np.float32); d.uv_layers[0].data.foreach_get("uv", uvs); uvs = uvs.reshape(-1, 2); co = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get("co", co); co = co.reshape(-1, 3); nm = np.array([v.normal[:] for v in d.vertices], np.float32); nb = W_.shape[1]; w = np.zeros((len(co), nb + 4), np.float32)
    for v in d.vertices:
        for g in v.groups:
            if g.group < nb + 4: w[v.index, g.group] = g.weight
    from mathutils.bvhtree import BVHTree; B_ = BVHTree.FromPolygons(co.tolist(), [p.vertices[:] for p in d.polygons]); r = random.Random(1); dirs = [V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(.35, 1))).normalized() for _ in range(26)]; ao = np.array([sum(1 for x in dirs if x.dot(V(n.tolist())) > .05 and not B_.ray_cast(V(c.tolist()) + V(n.tolist()) * .004, x, .35)[0]) / max(1, sum(1 for x in dirs if x.dot(V(n.tolist())) > .05)) for c, n in zip(co, nm)], np.float32)
    ids, inv = np.unique(np.concatenate([vi[:, None].astype(np.float64), np.round(uvs, 3)], 1), axis=0, return_inverse=True); v0 = ids[:, 0].astype(int); W2 = w[v0, :nb]; ix = np.argsort(-W2, 1)[:, :4]; w4 = np.take_along_axis(W2, ix, 1); w4 /= np.maximum(w4.sum(1, keepdims=True), 1e-6); T2 = inv.ravel().reshape(-1, 3); bpy.data.objects.remove(q)
    # number the points in the order they are used: it packs smaller
    fl = T2.ravel(); _, fi = np.unique(fl, return_index=True); od = fl[np.sort(fi)]; rn = np.empty(len(ids), np.int64); rn[od] = np.arange(len(od)); return dict(V=co[v0][od], N=nm[v0][od], U=ids[od, 1:].astype(np.float32), I=ix[od].astype(np.uint8), W=np.round(w4[od] * 255).astype(np.uint8), K=w[v0][od][:, nb:].argmax(1).astype(np.uint8), A=np.round(np.clip(ao[v0][od], 0, 1) * 255).astype(np.uint8), T=rn[fl])
def build(name):
    reset(); s = Body(name); V_, T_, U_, W_, K_ = s.finish(); im = s.atlas(); d = bpy.data.meshes.new("c"); d.from_pydata(V_.tolist(), [], T_.tolist()); [setattr(p, "use_smooth", True) for p in d.polygons]; o = bpy.data.objects.new("CH", d); link(o); uv = d.uv_layers.new(name="UVMap"); li = np.empty(len(d.loops), np.int32); d.loops.foreach_get("vertex_index", li); uv.data.foreach_set("uv", U_[li].ravel())
    ix = np.argsort(-W_, 1)[:, :4]; w4 = np.take_along_axis(W_, ix, 1); w4 /= w4.sum(1, keepdims=True); H = np.array([s.head[b] - (0, 0, s.floor) for b in BONES], np.float32); TL = np.array([s.tail[b] - (0, 0, s.floor) for b in BONES], np.float32); Image.fromarray(im).save(f"{W}/out/ch_{name}.png"); L = [lighten(o, V_, T_, U_, W_, K_, c, p) for c, p in ((7000, 1.0), (1500, .6))]; np.savez(f"{W}/out/ch_{name}.npz", H=H, TL=TL, **{f"{k}{i}": v for i, l in enumerate(L) for k, v in l.items()}); print("## char", name, len(T_), [(len(l["V"]), len(l["T"]) // 3) for l in L], round(float(s.H), 2), flush=True); bpy.data.objects.remove(o); l = L[0]; d = bpy.data.meshes.new("c2"); d.from_pydata(l["V"].tolist(), [], l["T"].reshape(-1, 3).tolist()); [setattr(p, "use_smooth", True) for p in d.polygons]; o = bpy.data.objects.new("CH", d); link(o); uv = d.uv_layers.new(name="UVMap"); li = np.empty(len(d.loops), np.int32); d.loops.foreach_get("vertex_index", li); uv.data.foreach_set("uv", l["U"][li].ravel()); return o, im
if __name__ == "__main__":
    for n in sys.argv[1:]:
        try: o, im = build(n)
        except Exception as e:
            import traceback; traceback.print_exc(); continue
        for x in [x for x in bpy.data.objects if x is not o]: x.hide_render = True
        m = mat("chm" + n, rough=.8, art=f"{W}/out/ch_{n}.png", alpha="art"); o.data.materials.append(m); world(color="#aab4c0", strength=.8); light("SUN", (0, 0, 5), 3, "#fff0dd", .1, (radians(50), radians(10), radians(-30)))
        shot(W + f"/int/ch_{n}.jpg", (1.0, -3.4, 1.35), (0, 0, .84), 32, 300, 460, 10); shot(W + f"/int/ch_{n}_b.jpg", (-1.6, 3.0, 1.35), (0, 0, .84), 32, 300, 460, 10)
