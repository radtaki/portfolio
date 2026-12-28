"""Everyone who lives on the street. python crowd.py <name>... -> out/ch_<name>.npz + a test picture; clothes are cut from the body, so they move with it."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
from lib import *; import human, numpy as np
from mathutils import kdtree, noise as N
from PIL import Image, ImageDraw, ImageFilter
BONES = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"] + [f"{b}_{s}" for s in "lr" for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")]
PAR = {"spine_01": "pelvis", "spine_02": "spine_01", "spine_03": "spine_02", "neck_01": "spine_03", "head": "neck_01"}
for s in "lr": PAR.update({f"clavicle_{s}": "spine_03", f"upperarm_{s}": f"clavicle_{s}", f"lowerarm_{s}": f"upperarm_{s}", f"hand_{s}": f"lowerarm_{s}", f"thigh_{s}": "pelvis", f"calf_{s}": f"thigh_{s}", f"foot_{s}": f"calf_{s}", f"ball_{s}": f"foot_{s}"})
IX = {b: i for i, b in enumerate(BONES)}
# one picture per person: everything baked fills the top, the strip below holds hair, shoes, eyes and plain colours
SZ = 1536; TOP = .2; Q = dict(hair=(0, 0, .36, .2), shoes=(.36, 0, .3, .2), eyes=(.66, 0, .2, .2), plain=(.86, 0, .14, .2))
sym = lambda n, w: [(f"{q}-{n}", w) for q in "lr"]
CALM = sym("eye-height2-decr", .55) + sym("eye-height1-decr", .3) + sym("eye-scale-decr", .25)
# who:      skin, macro, hair, shoes, garments, face, beard (moustache, chin, jaw, grey)
WHO = dict(
    lungi=("middleage_asian_male", dict(age=.62, weight=.35, muscle=.55, race=dict(asian=.3, caucasian=.45, african=.25)), "short04", None, [("lungi", "B", {}), ("shirt", "A", dict(sleeve=.55))], [("nose-width3-incr", .5), ("head-rectangular", .4), ("chin-width-incr", .3), ("mouth-laugh-lines-in", .5)], (1, .04, .1, 0)),
    seller=("middleage_asian_male", dict(age=.7, weight=.55, muscle=.45, race=dict(asian=.4, caucasian=.4, african=.2)), "short02", None, [("lungi", "B", {}), ("vest", "A", {}), ("gamcha", "A", {})], [("head-round", .6), ("nose-volume-incr", .5), ("nose-width2-incr", .4), ("mouth-angles-up", .5)] + sym("cheek-volume-incr", .5), (1, .1, .12, .15)),
    panjabi=("old_asian_male", dict(age=.85, weight=.5, race=dict(asian=.2, caucasian=.6, african=.2)), None, None, [("trousers", "B", {}), ("kurta", "A", dict(long=.52, sleeve=1.0)), ("cap", "plain", {})], [("nose-hump-incr", .5), ("head-oval", .5), ("nose-scale-vert-incr", .4)], (.5, 1, 1, .8)),
    panjabi2=("young_asian_male", dict(age=.5, weight=.38, race=dict(asian=.25, caucasian=.55, african=.2)), "short02", None, [("trousers", "B", {}), ("kurta", "A", dict(long=.5, sleeve=1.0))], [("head-oval", .6), ("nose-point-width-decr", .3), ("mouth-angles-up", .6)], (.5, .5, .5, 0)),
    jeans=("young_asian_male", dict(age=.5, weight=.4, race=dict(asian=.45, caucasian=.35, african=.2)), "short01", "shoes02", "male_casualsuit03", [("head-square", .4), ("nose-width2-incr", .3), ("mouth-lowerlip-volume-incr", .4)], (.3, .15, .15, 0)),
    shirt=("middleage_asian_male", dict(age=.6, weight=.55, race=dict(asian=.2, caucasian=.55, african=.25)), "short04", "shoes04", "male_casualsuit06", [("head-diamond", .4), ("nose-hump-incr", .4), ("chin-prominent-incr", .3)], (.9, .8, .75, 0)),
    saree=("middleage_asian_female", dict(gender=0., age=.6, weight=.5, height=.36, race=dict(asian=.3, caucasian=.55, african=.15)), "ponytail01", None, [("lungi", "A", dict(pleat=1)), ("shirt", "B", dict(sleeve=.42, short=1)), ("pallu", "A", {})], [("head-oval", .5), ("nose-width2-decr", .3), ("mouth-angles-up", .5)], None),
    salwar=("young_asian_female", dict(gender=0., age=.5, weight=.38, height=.36, race=dict(asian=.35, caucasian=.5, african=.15)), "long01", None, [("trousers", "B", dict(loose=.022)), ("kurta", "A", dict(long=.56, sleeve=.8, flare=.05)), ("orna", "B", {})], [("head-round", .35), ("mouth-angles-up", .6), ("nose-point-up", .3)], None),
    hijab=("young_asian_female", dict(gender=0., age=.52, weight=.45, height=.36, race=dict(asian=.25, caucasian=.6, african=.15)), None, None, [("trousers", "B", dict(loose=.02)), ("kurta", "A", dict(long=.8, sleeve=1.0, flare=.08)), ("scarf", "B", {})], [("head-oval", .3), ("mouth-angles-up", .5), ("nose-width1-decr", .3)], None),
    boy=("young_asian_male", dict(age=.19, weight=.4, muscle=.4, height=.5, race=dict(asian=.35, caucasian=.4, african=.25)), "short02", None, [("shorts", "B", {}), ("shirt", "A", dict(sleeve=.45))], [("mouth-angles-up", .7)], None),
)
TONE = dict(seller=(.40, .25, .165), panjabi=(.47, .31, .215), panjabi2=(.44, .285, .195), jeans=(.46, .30, .205), saree=(.44, .28, .19), salwar=(.50, .33, .235), hijab=(.52, .35, .25), boy=(.42, .265, .18))
def paint_face(im, name, beard, seed, head):
    """skin colour, scalp, eyebrows, lash lines and beards, painted hair by hair. All bodies share this layout; the face lies on its side, x runs down it"""
    a = np.asarray(im.convert("RGB").resize((2048, 2048), Image.LANCZOS)).astype(np.float32) / 255; g = a.mean(2, keepdims=True); a = g + (a - g) * 1.12; a = np.clip((a - .62) * 1.22 + .60, 0, 1) * np.array([x ** .4545 for x in TONE.get(name, (.40, .255, .175))], np.float32)
    y, x = np.mgrid[0:2048, 0:2048].astype(np.float32); dy = np.abs(y - 1062); ear = np.clip((dy - 130) / 170, 0, 1); line = 1528 + 175 * ear * ear + np.clip((dy - 300) / 90, 0, 1) * 130; r = np.random.default_rng(seed); wob = np.asarray(Image.fromarray((r.random((420, 420)) * 255).astype(np.uint8)).resize((2048, 2048), Image.BICUBIC)).astype(np.float32) / 255
    sc = np.clip((line + wob * 44 - 22 - x) / 46 + .5, 0, 1) * head; a *= (1 - .74 * sc)[..., None]
    lay = Image.new("L", (2048, 2048), 0); d = ImageDraw.Draw(lay); grey = beard[3] if beard else 0
    def hair(px, py, ang, L, v): d.line([(px, py), (px + L * .5 * cos(ang), py + L * .5 * sin(ang)), (px + L * cos(ang + .25), py + L * sin(ang + .25))], fill=int(v), width=1 if v < 150 else 2)
    fem = "female" in WHO[name][0]
    for sd in (-1, 1):
        for _ in range(420 if not fem else 330):
            t = r.random(); w = (13 if not fem else 8) * (1 - .72 * t); hair(1689 - 17 * sin(min(1, t * 1.15) * pi * .62) + r.normal(0, w * .42) + 7 * t * t, 1062 + sd * (24 + 76 * t), sd * (1.15 + .5 * t) + r.normal(0, .18), 13 + 5 * r.random(), 120 + 90 * r.random())
        for k in range(26): t = k / 25; d.line([(1711 - 9 * sin(pi * t) + 3 * t, 1062 + sd * (46 + 54 * t)), (1713 - 9 * sin(pi * t) + 3 * t, 1062 + sd * (47 + 54 * t))], fill=230, width=4 if fem else 3)
    if beard:
        mo, ch, jw = beard[:3]
        for _ in range(int(1500 * mo)): t = r.uniform(-1, 1); hair(1833 + 24 * abs(t) ** 2.2 + r.normal(0, 7), 1062 + t * 68, .1 + t * .75 + r.normal(0, .2), 11 + 6 * r.random(), 90 + 120 * r.random())
        for _ in range(int(2600 * ch)): t = r.normal(0, .5); hair(1908 + r.uniform(-8, 62), 1062 + t * 90, r.normal(0, .25), 9 + 8 * r.random(), 70 + 110 * r.random())
        for _ in range(int(7000 * jw)): sd = r.choice((-1, 1)); t = r.random(); hair(1742 + (1 - t) ** 1.4 * 190 + r.normal(0, 20) + 12, 1062 + sd * (92 + 178 * t ** .8), r.normal(sd * .25, .25), 8 + 7 * r.random(), 50 + 110 * r.random())
        soft = np.clip(1 - np.abs(x - 1920) / 90, 0, 1) * np.clip(1 - dy / 250, 0, 1); a *= (1 - .16 * soft)[..., None] * np.array([1, 1, 1.02])
    k = np.asarray(lay.filter(ImageFilter.GaussianBlur(.7))).astype(np.float32)[..., None] / 255; col = np.array([.075, .055, .05]) * (1 - grey) + np.array([.62, .60, .57]) * grey; brow = np.array([.075, .055, .05]) * (1 - grey * .6) + np.array([.5, .48, .46]) * grey * .6; c = np.where((x < 1716)[..., None], brow, col); a = a * (1 - k) + c * k
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def tidy(k, im):
    """hair nearly black with a brown edge, brown eyes that don't glow"""
    a = np.asarray(im.convert("RGBA")).astype(np.float32) / 255; c = a[..., :3]; l = c.mean(2, keepdims=True)
    if k == "hair": m = l[a[..., 3] > .5].mean(); l = np.clip(l / m, 0, 2.2) ** 1.3; c = l * np.array([.155, .125, .112])
    if k == "eyes": sat = c.max(2, keepdims=True) - c.min(2, keepdims=True); c = np.where(sat > .22, l * np.array([.62, .36, .22]), c * np.array([.74, .69, .65]))
    a[..., :3] = c; return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
LOD0 = 16000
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
        skin, mac, hair, shoes, gar, face, beard = WHO[name]; suit = gar if isinstance(gar, str) else None
        s.r, b = human.person(name, skin, (suit,) if suit else (), hair, shoes, mac, face=CALM + list(face), raw=True); bpy.context.view_layer.update(); s.curl(); s.name, s.parts, s.tex = name, [], {}; mw = s.r.matrix_world
        s.head = {k: np.array(mw @ s.r.data.bones[k].head_local) for k in BONES}; s.tail = {k: np.array(mw @ s.r.data.bones[k].tail_local) for k in BONES}
        up = {}  # fingers follow the hand
        for bo in s.r.data.bones:
            q = bo
            while q and q.name not in IX: q = q.parent
            up[bo.name] = IX[q.name] if q else 0
        for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(name)]:
            apply(o); d = o.data; M = o.matrix_world; d.calc_loop_triangles(); W_ = np.zeros((len(d.vertices), len(BONES)), np.float32); names = {g.index: g.name for g in o.vertex_groups}
            for v in d.vertices:
                for g in v.groups:
                    if names[g.group] in up: W_[v.index, up[names[g.group]]] += g.weight
            W_ /= np.maximum(W_.sum(1, keepdims=True), 1e-6); co = np.array([M @ v.co for v in d.vertices], np.float32); F = np.array([p.vertices[:] if len(p.vertices) == 4 else (*p.vertices, p.vertices[-1]) for p in d.polygons], np.int32); uv = np.zeros((len(F), 4, 2), np.float32); u = d.uv_layers[0].data
            for i, p in enumerate(d.polygons): L = list(p.loop_indices); uv[i] = [u[k].uv[:] for k in (L if len(L) == 4 else L + L[-1:])]
            im = next((n.image for m in d.materials if m for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.colorspace_settings.name == "sRGB"), None)
            k = "skin" if o is b else "A" if suit and suit in o.name else "shoes" if "shoes" in o.name else "eyes" if any(q in o.name.lower() for q in ("poly", "eye")) and "brow" not in o.name.lower() and "lash" not in o.name.lower() else "hair"
            if "lash" in o.name.lower() or "brow" in o.name.lower(): continue
            nm = next((n.image for m in d.materials if m for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and "normal" in n.image.name.lower()), None)
            if nm and k == "A": s.bump = nm
            if im and k not in s.tex: a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); s.tex[k] = Image.fromarray((np.clip(a.reshape(im.size[1], im.size[0], 4)[::-1], 0, 1) * 255).astype(np.uint8))
            if im and k in ("hair", "eyes"): s.tex[k] = tidy(k, s.tex[k])
            if o is b: s.co, s.F, s.W, s.uv = co, F, W_, uv; s.dom = W_.argmax(1); s.kill = np.zeros(len(F), bool); hm = Image.new("L", (2048, 2048), 0); hd = ImageDraw.Draw(hm); [hd.polygon([(float(q[0]) * 2048, (1 - float(q[1])) * 2048) for q in uv[i]], fill=255) for i in np.nonzero((s.dom[F] == IX["head"]).any(1))[0]]; s.tex["skin"] = paint_face(s.tex["skin"], name, beard, len(name), np.asarray(hm.filter(ImageFilter.GaussianBlur(5))).astype(np.float32) / 255)
            else: s.parts.append([co, F, W_, uv, k, 1 if k == "A" else 0])
        s.n = s.normals(s.co, s.F); s.kd = kdtree.KDTree(len(s.co)); [s.kd.insert(p, i) for i, p in enumerate(s.co)]; s.kd.balance(); mid = s.uv.mean(1); s.kill |= ((mid[:, 0] > .755) & (mid[:, 1] < .15)) | ((mid[:, 0] < .17) & (mid[:, 1] > .52) & (mid[:, 1] < .66)); used = np.unique(s.F); s.floor = s.co[used][:, 2].min(); s.top = s.co[used][:, 2].max(); s.H = s.top - s.floor; s.wall = [s.solid("body", s.co, s.F, 1)]
        s.nfit = {}
        if name == "shirt":  # a plain white T-shirt
            a = np.asarray(s.tex["A"].convert("RGB")).astype(np.float32); q = np.zeros(a.shape[:2], bool); q[:int(len(a) * .42)] = True; q &= (a.max(2) - a.min(2) > 14) | (a.mean(2) < 196); q = np.asarray(Image.fromarray((q * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9))) > 0; a[q] = 214; s.tex["A"] = Image.fromarray(a.astype(np.uint8))
        if not suit:
            for g, k, o in gar: getattr(s, g)(k, **o)
    def curl(s):
        """hands at rest are never flat"""
        P = s.r.pose.bones; B = s.r.data.bones
        for q in "lr":
            f = lambda n: V(B[f"{n}_{q}"].head_local); i, p, h = f("index_01"), f("pinky_01"), f("hand"); n = (i - h).cross(p - h).normalized(); n = n if n.dot(f("thumb_03") - (i + p) / 2) > 0 else -n
            for fi, k in (("index", .75), ("middle", .95), ("ring", 1.1), ("pinky", 1.2), ("thumb", .35)):
                for j, a in ((1, 24), (2, 36), (3, 24)):
                    b = P.get(f"{fi}_0{j}_{q}")
                    if not b: continue
                    d = (b.tail - b.head).normalized(); ax = d.cross(n)
                    if ax.length < .05: continue
                    R_ = Matrix.Rotation(radians(a * k), 4, ax.normalized()); T_ = Matrix.Translation(b.head); b.matrix = T_ @ R_ @ T_.inverted() @ b.matrix; bpy.context.view_layer.update()
    def solid(s, n, co, F, sub, uv=None, pin=None):
        d = bpy.data.meshes.new(n); d.from_pydata(co.tolist(), [], [list(dict.fromkeys(f)) for f in F.tolist()]); o = bpy.data.objects.new(n, d); link(o); d.polygons.foreach_set("use_smooth", np.ones(len(d.polygons), bool))
        if uv is not None:
            u = d.uv_layers.new(name="pat").data; i = 0
            for p, f, c in zip(d.polygons, F.tolist(), uv):
                L = list(p.loop_indices); [setattr(u[l], "uv", c[f.index(d.loops[l].vertex_index)]) for l in L]
        if pin is not None: g = o.vertex_groups.new(name="pin"); [g.add([i], float(w), "REPLACE") for i, w in enumerate(pin) if w > 0]
        if sub: m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = sub; m.uv_smooth = "NONE"; m.boundary_smooth = "ALL"; apply(o)
        return o
    def drape(s, co, F, uv, pin, grow=.05, frames=26, sub=2, stiff=.4, inner=False):
        """hang the cloth for real: a little too much of it, over a body, until it settles into folds"""
        o = s.solid("cloth", co, F, sub, uv, pin); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, frames; sc.frame_set(1)
        for w in s.wall:
            if w.modifiers.get("c") and w.type == "MESH" and w is not s.wall[0]: w.collision.use = not inner
            if not any(m.type == "COLLISION" for m in w.modifiers): w.modifiers.new("c", "COLLISION"); w.collision.thickness_outer = .003; w.collision.cloth_friction = 12
        m = o.modifiers.new("c", "CLOTH"); c = m.settings; c.quality = 7; c.mass = .25; c.tension_stiffness = 18; c.compression_stiffness = 12; c.shear_stiffness = 6; c.bending_stiffness = stiff; c.air_damping = 2; c.tension_damping = c.compression_damping = 8; c.shrink_min = -grow; m.collision_settings.distance_min = .003; m.collision_settings.collision_quality = 3; m.point_cache.frame_end = frames
        if pin is not None: c.vertex_group_mass = "pin"
        for f in range(1, frames + 1): sc.frame_set(f)
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", q); o.modifiers.remove(m); q = q.reshape(-1, 3); was = np.empty(len(q) * 3, np.float32); o.data.vertices.foreach_get("co", was); was = was.reshape(-1, 3); far = np.linalg.norm(q - was, axis=1)
        print("## drape", s.name, len(q), "moved", round(float(far.mean()), 4), round(float(far.max()), 3), flush=True)
        if not np.isfinite(q).all() or far.max() > .5: q = was
        o.data.vertices.foreach_set("co", q.ravel()); o.data.update(); s.wall.append(o); return o, q[:len(co)]
    @staticmethod
    def normals(co, F):
        n = np.zeros_like(co); fn = np.cross(co[F[:, 2]] - co[F[:, 0]], co[F[:, 3]] - co[F[:, 1]])
        for i in range(4): np.add.at(n, F[:, i], fn)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    def cut(s, sel, k, off, uvf, hide=True, relax=6, m=1, grow=.05, hold=None, inner=False):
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
            s.kill |= ins[s.F].any(1) & fs & (s.co[s.F][:, :, 2].max(1) < s.head["neck_01"][2] - .03 * s.H if co[:, 2].max() < s.top - .1 * s.H else True)
        w = hold(co) if hold else None; lab = np.array([1 if BONES[b][:-2] in ("upperarm", "lowerarm", "hand") and BONES[b][-1] == "l" else 2 if BONES[b][:-2] in ("upperarm", "lowerarm", "hand") else 3 if BONES[b][:-2] in ("thigh", "calf", "foot") and BONES[b][-1] == "l" else 4 if BONES[b][:-2] in ("thigh", "calf", "foot") else 0 for b in s.dom[ids]]); flat = s.unroll(s.co[ids], F, lab); pat = flat[0] / .5; o, co = s.drape(co, F, pat, w, grow, inner=inner)
        s.parts.append([co, F, s.W[ids], pat, k, m, o, flat]); return co, ids
    def unroll(s, co, F, lab):
        """each sleeve, leg and the trunk opened out flat, in metres; (flat places, which piece)"""
        L = np.array([np.bincount(lab[f], minlength=5).argmax() for f in F]); out = np.zeros((len(F), 4, 2), np.float32)
        for k in np.unique(L):
            f = F[L == k]
            if k: q = "lr"[(k - 1) % 2]; a, b = [s.head[x + q] for x in (("upperarm_", "hand_") if k < 3 else ("thigh_", "foot_"))]; ax = (b - a) / np.linalg.norm(b - a); r0 = .06 if k < 3 else .09
            else: c = co[np.unique(f)]; a = np.array([0, (c[:, 1].min() + c[:, 1].max()) / 2, 0]); ax = np.array([0, 0, 1.]); r0 = .17
            e1 = np.cross(ax, [0, 1, 0] if k else [1, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); d = co - a; t = d @ ax; x, y = d @ e1, d @ e2
            if k:  # follow the bend of the elbow or knee
                J = [s.head[n + q] for n in (("upperarm_", "lowerarm_", "hand_") if k < 3 else ("thigh_", "calf_", "foot_"))]; best = np.full(len(co), 9.); run = 0
                for u0, u1 in zip(J, J[1:]):
                    l = np.linalg.norm(u1 - u0); h = np.clip((co - u0) @ (u1 - u0) / l / l, -.4 if run == 0 else 0, 1 if run == 0 else 1.4); e = co - (u0 + h[:, None] * (u1 - u0)); far = np.linalg.norm(e, axis=1); w = far < best; best = np.where(w, far, best); t = np.where(w, run + h * l, t); x = np.where(w, e @ e1, x); y = np.where(w, e @ e2, y); run += l
            th = np.arctan2(y, x)[f]; th = np.where(th - th[:, :1] > pi, th - 2 * pi, np.where(th - th[:, :1] < -pi, th + 2 * pi, th)); v = (t if k else t - .8 * np.hypot(x, y))[f]; out[L == k] = np.stack([th * r0 * s.H / 1.65, v], -1)
        return out, L
    def cyl(s, co, rep=1, z0=None, z1=None): z0, z1 = (co[:, 2].min(), co[:, 2].max()) if z0 is None else (z0, z1); return np.stack([np.abs(np.arctan2(co[:, 0], -co[:, 1]) / np.pi) * rep % 1.0001, np.clip((co[:, 2] - z0) / (z1 - z0 + 1e-6), 0, 1)], 1)
    def arm(s, frac):
        """which skin a sleeve covers. frac: 1 = to the wrist, .5 = half way to the elbow and a bit"""
        ok = np.zeros(len(s.co), bool)
        for q in "lr":
            a, b, c = s.head["upperarm_" + q], s.head["lowerarm_" + q], s.head["hand_" + q]; L1 = np.linalg.norm(b - a); L2 = np.linalg.norm(c - b); t = np.where(np.isin(s.dom, [IX["upperarm_" + q]]), ((s.co - a) @ ((b - a) / L1)) / (L1 + L2), np.where(s.dom == IX["lowerarm_" + q], (L1 + (s.co - b) @ ((c - b) / L2)) / (L1 + L2), 9)); ok |= (t < frac * .97)
        return ok
    def torso(s, lo): 
        d = np.isin(s.dom, [IX[x] for x in ("spine_01", "spine_02", "spine_03", "pelvis", "clavicle_l", "clavicle_r", "thigh_l", "thigh_r", "neck_01")]); nk = s.head["neck_01"]; return d & (s.co[:, 2] > lo) & ~((s.co[:, 2] > nk[2] + .012 * s.H + .35 * (s.co[:, 1] - nk[1])))
    def under(s, lo, hi):
        """cloth that nobody can see is left out, so it can't poke through what is worn over it"""
        for p in s.parts:
            if len(p) < 8 or p[4] not in ("A", "B"): continue
            z = p[0][p[1]][:, :, 2]; ok = ~((z.min(1) > lo) & (z.max(1) < hi)); p[1], p[3], p[7] = p[1][ok], p[3][ok], (p[7][0][ok], p[7][1][ok])
    def shirt(s, k, sleeve=.55, short=0, loose=.014):
        hip = s.head["thigh_l"][2]; lo = s.head["spine_02"][2] - .02 if short else hip - .035 * s.H; sel = s.torso(lo) | (s.arm(sleeve) & (s.co[:, 2] > 0)); s.under(9 if short else hip - .035 * s.H + .045, 9); s1, s2 = s.head["spine_01"][2], s.head["spine_02"][2]; s.cut(sel, k, (lambda c: loose + .026 * np.clip((s2 + .03 - c[:, 2]) / (s2 - s1 + .05), 0, 1)) if not short else .006, lambda c: s.cyl(c, 2), grow=.055 if not short else .02, inner=bool(short))
    def vest(s, k): sel = s.torso(s.head["spine_01"][2] - .012) & ~((s.co[:, 2] > s.head["neck_01"][2] - .045 * s.H) & (np.abs(s.co[:, 0]) < .045)) & ~np.isin(s.dom, [IX["neck_01"]]); s.cut(sel, k, .007, lambda c: s.cyl(c, 1), grow=.025, inner=True)
    def trousers(s, k, loose=.016, to=.93): kn = s.head["calf_l"][2]; an = s.head["foot_l"][2]; d = np.isin(s.dom, [IX[x + q] for x in ("thigh_", "calf_") for q in "lr"] + [IX["pelvis"]]) & (s.co[:, 2] < s.head["spine_01"][2] + .02) & (s.co[:, 2] > an + (kn - an) * (1 - to) + .01); s.cut(d, k, loose, lambda c: s.cyl(c, 2), relax=9, grow=.045, hold=lambda c: np.clip((c[:, 2] - c[:, 2].max() + .05) / .03, 0, 1))
    def shorts(s, k): d = np.isin(s.dom, [IX["thigh_l"], IX["thigh_r"], IX["pelvis"]]) & (s.co[:, 2] < s.head["spine_01"][2] + .02) & (s.co[:, 2] > s.head["calf_l"][2] + .03); s.cut(d, k, .018, lambda c: s.cyl(c, 2), relax=8, hold=lambda c: np.clip((c[:, 2] - c[:, 2].max() + .05) / .03, 0, 1))
    def skirt(s, k, z1, z0, flare, folds, amp, ease=.012, pleat=0, tuck=0, m=1, seg=56, rows=16, fit=.017, pat=0):
        """a tube of cloth from the waist down, hung round both legs"""
        mid = s.uv.mean(1); s.kill |= ((mid[:, 0] > .755) & (mid[:, 1] < .15)) | ((mid[:, 0] < .17) & (mid[:, 1] > .52) & (mid[:, 1] < .66)); used = np.unique(s.F); P = s.co[used]; leg = P[np.isin(s.dom[used], [IX[x] for x in ("pelvis", "spine_01", "spine_02", "thigh_l", "thigh_r", "calf_l", "calf_r")])]; co, W_ = [], []; hip = s.head["thigh_l"][2]; kn = s.head["calf_l"][2]; prev = None
        for j in range(rows + 1):
            t = j / rows; z = z1 + (z0 - z1) * t; R = leg[np.abs(leg[:, 2] - z) < .022]; R = R if len(R) > 6 else leg[np.argsort(np.abs(leg[:, 2] - z))[:40]]; cx, cy = 0, (R[:, 1].min() + R[:, 1].max()) / 2; rx, ry = np.abs(R[:, 0]).max() + ease, (R[:, 1].max() - R[:, 1].min()) / 2 + ease
            if prev: rx, ry, cy = max(rx, prev[0] * .985), max(ry, prev[1] * .985), cy * .3 + prev[2] * .7
            prev = (rx, ry, cy); rx += flare * t; ry += flare * t; hug = max(0, 1 - t / .22); hug = hug * hug * (3 - 2 * hug)
            if hug: ang = np.arctan2(R[:, 1] - cy, R[:, 0]); rad = np.hypot(R[:, 0], R[:, 1] - cy)
            for i in range(seg):
                a = 2 * pi * i / seg; f = amp * t ** .7 * (sin(folds * a + 1.3 * sin(2 * a)) + .5 * sin(folds * 1.7 * a + 2)); 
                if pleat: q = max(0, 1 - abs(((a + pi / 2 + pi) % (2 * pi)) - pi) / .55); f += .012 * q * sin(a * 40) + .012 * q * t  # front pleats of a saree
                n = 2.5; c_, s_ = cos(a), sin(a); g = (abs(c_) ** n + abs(s_) ** n) ** (-1 / n); x, y = (rx + f) * c_ * g, (ry + f) * s_ * g
                if hug: q = np.abs((ang - a + pi) % (2 * pi) - pi) < .3; rr = (rad[q].max() if q.any() else rad.max()) + fit; l = hypot(x, y); x, y = [e * ((1 - hug) + hug * rr / l) for e in (x, y)]
                y += cy; co.append((cx + x, y, z)); w = np.zeros(len(BONES), np.float32); lr = np.clip(.5 + x / (rx * 1.15) * .5, 0, 1); lr = lr * lr * (3 - 2 * lr); h = np.clip((hip + .05 - z) / .2, 0, 1); c = np.clip((kn + .05 - z) / .22, 0, 1) * .62
                w[IX["pelvis"]] = 1 - h; w[IX["thigh_l"]] = h * lr * (1 - c); w[IX["thigh_r"]] = h * (1 - lr) * (1 - c); w[IX["calf_l"]] = h * lr * c; w[IX["calf_r"]] = h * (1 - lr) * c; W_.append(w)
        co = np.array(co, np.float32); F = np.array([(j * seg + i, (j + 1) * seg + i, (j + 1) * seg + (i + 1) % seg, j * seg + (i + 1) % seg) for j in range(rows) for i in range(seg)]); uv = np.array([[((i + (e in (2, 3))) / seg * 1.0, 1 - (j + (e in (1, 2))) / rows) for e in range(4)] for j in range(rows) for i in range(seg)], np.float32); wide = 2 * pi * max(np.hypot(co[-seg:, 0], co[-seg:, 1]).mean(), .1); hang = uv * (wide, z1 - z0); uv = hang / pat if pat else uv; W_ = np.array(W_); o, co = s.drape(co, F, uv, np.repeat(np.clip(1 - np.arange(rows + 1) / 2.2, 0, 1), seg), .035 if pleat else .022, 34, 1); s.parts.append([co, F, W_, uv, k, m, o, (hang, np.zeros(len(F), int))])
        fz = s.co[s.F][:, :, 2]; d = np.isin(s.dom[s.F], [IX[x] for x in ("pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r", "spine_01")]).all(1); s.kill |= d & (fz.max(1) < z1 - .02) & (fz.min(1) > z0 + .06); return co
    def lungi(s, k, pleat=0): an = s.head["foot_l"][2]; z1 = s.head["spine_01"][2] + .035 * s.H * (1 if pleat else .6); s.skirt(k, z1, an - .015 if pleat else an + .05, .03 if pleat else .045, 7, .006 if pleat else .011, pleat=pleat); 
    def kurta(s, k, long=.5, sleeve=1.0, flare=.03):
        w = s.head["spine_01"][2] + .03; sel = s.torso(w - .025) | s.arm(sleeve); s.cut(sel, k, .013, lambda c: s.cyl(c, 2) * (1, .5) + (0, .5), grow=.04, hold=lambda c: np.clip((w + .035 - c[:, 2]) / .03, 0, 1) * (np.abs(c[:, 0]) < .13 * s.H)); lo = w - long * (w - s.head["foot_l"][2]) * 1.0; tr = s.parts[:-1]; keep = s.parts; s.parts = tr; s.under(lo + .05 * s.H / 1.65, 9); s.parts = keep; s.skirt(k, w + .03, lo, flare, 6, .007, ease=.024, fit=.026, pat=.5)
        # sew it on: the top edge lies flush on the shirt, the rest eases away from it
        from mathutils.bvhtree import BVHTree; up, dn = s.parts[-2][6], s.parts[-1][6]; bt = BVHTree.FromPolygons([v.co[:] for v in up.data.vertices], [p.vertices[:] for p in up.data.polygons]); zt = max(v.co.z for v in dn.data.vertices)
        for v in dn.data.vertices:
            t = min(1, max(0, (zt - v.co.z) / .07)); h = bt.find_nearest(v.co, .08)
            if t < 1 and h[0]: t = t * t * (3 - 2 * t); q = h[0] + h[1] * .0015; v.co = V((q.x, q.y, v.co.z)).lerp(v.co, t)
        dn.data.update(); s.parts[-1][0] = np.array([dn.data.vertices[i].co[:] for i in range(len(s.parts[-1][0]))], np.float32)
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
        F = np.array([(i * nw + j, i * nw + j + 1, (i + 1) * nw + j + 1, (i + 1) * nw + j) for i in range(L - 1) for j in range(nw - 1)]); uv = np.array(uv, np.float32); long = sum((P_[i + 1] - P_[i]).length for i in range(L - 1)); flat = (uv - (uvr[0], 0)) / (uvr[1] - uvr[0], 1) * (long, wd if not callable(width) else .15 * s.H)
        # it lies on top of whatever is worn beneath it
        from mathutils.bvhtree import BVHTree; co = np.array([c[:] for c in co], np.float32); wl = [BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]) for o in s.wall]; nb = [[q for q in (i - nw, i + nw, i - 1 if i % nw else -1, i + 1 if i % nw < nw - 1 else -1) if 0 <= q < len(co)] for i in range(len(co))]
        for it in range(14):
            if it < 11: co = co * .6 + .4 * np.array([co[q].mean(0) for q in nb])
            for i in range(len(co)):
                for b in wl:
                    h, hn, _, dist = b.find_nearest(V(co[i].tolist()), .09)
                    if h is None: continue
                    g = (V(co[i].tolist()) - h).dot(hn)
                    if g < .011: co[i] += np.array(hn[:]) * (.011 - g)
        s.parts.append([np.array(co, np.float32), F, np.array(W_), uv[F], k, m, None, (flat[F].astype(np.float32), np.zeros(len(F), int))])
    def at(s, b, x=0, y=0, z=0): p = s.head[b]; return V((p[0] + x * s.H, p[1] + y * s.H, p[2] + z * s.H))
    def pallu(s, k): c = s.at("spine_03"); sh = s.at("upperarm_l"); h = s.at("spine_01"); s.strip(k, [(-.09 * s.H, h.y - .05 * s.H, h.z), (-.02 * s.H, h.y - .085 * s.H, h.z + .06 * s.H), (.035 * s.H, c.y - .085 * s.H, c.z), (sh.x * .62, sh.y - .035 * s.H, sh.z + .035 * s.H), (sh.x * .66, sh.y + .05 * s.H, sh.z + .01 * s.H), (sh.x * .6, sh.y + .085 * s.H, sh.z - .12 * s.H), (sh.x * .55, sh.y + .1 * s.H, h.z - .02 * s.H), (sh.x * .55, sh.y + .11 * s.H, h.z - .13 * s.H)], lambda t: (.17 if t < .35 else .1 + .1 * max(0, t - .6)) * s.H, m=1)
    def orna(s, k):
        sh = s.at("upperarm_l"); c = s.at("spine_03"); h = s.at("spine_01"); f = lambda x: x
        s.strip(k, [(-sh.x * .72, sh.y + .09 * s.H, c.z - .1 * s.H), (-sh.x * .72, sh.y + .06 * s.H, sh.z + .0), (-sh.x * .6, sh.y - .03 * s.H, sh.z + .03 * s.H), (-.045 * s.H, c.y - .085 * s.H, c.z + .035 * s.H), (0, c.y - .095 * s.H, c.z + .005 * s.H), (.045 * s.H, c.y - .085 * s.H, c.z + .035 * s.H), (sh.x * .6, sh.y - .03 * s.H, sh.z + .03 * s.H), (sh.x * .72, sh.y + .06 * s.H, sh.z), (sh.x * .72, sh.y + .1 * s.H, c.z - .12 * s.H)], .1 * s.H)
    def gamcha(s, k): sh = s.at("upperarm_l"); c = s.at("spine_03"); s.strip("B", [(sh.x * .62, c.y - .1 * s.H, c.z - .09 * s.H), (sh.x * .62, c.y - .085 * s.H, c.z + .02 * s.H), (sh.x * .62, sh.y - .02 * s.H, sh.z + .04 * s.H), (sh.x * .62, sh.y + .06 * s.H, sh.z + .01 * s.H), (sh.x * .6, sh.y + .09 * s.H, c.z - .06 * s.H)], .075 * s.H, m=3)
    def scarf(s, k):
        h, nk = s.head["head"], s.head["neck_01"]; hd = np.isin(s.dom, [IX["head"], IX["neck_01"]]) | ((s.co[:, 2] > s.head["upperarm_l"][2] - .02 * s.H) & (np.hypot(s.co[:, 0], s.co[:, 1] - nk[1]) < .12 * s.H)); zc = s.top - .066 * s.H; yf = s.co[(s.dom == IX["head"])][:, 1].min(); face = (((s.co[:, 0]) / (.036 * s.H)) ** 2 + ((s.co[:, 2] - zc + .012 * s.H) / (.052 * s.H)) ** 2 < 1) & (s.co[:, 1] < h[1] - .012 * s.H); s.cut(hd & ~face, k, lambda c: np.where(c[:, 2] > nk[2] + .02, .011, .02), lambda c: s.cyl(c, 1), relax=5, m=2, grow=.05, hold=lambda c: np.clip((c[:, 2] - nk[2] - .03) / .03, 0, 1))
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
        # every piece gets its own place in the picture; heads get far more room than feet
        P = [p + [None] * (8 - len(p)) for p in P]; baked = [p for p in P if p[4] in ("skin", "A", "B")]; bm = bmesh.new(); lay = bm.loops.layers.uv.new("n"); n = 0
        for p in baked:
            co, F, W1, uv, k = p[:5]; flat, lab = p[7] or (None, None)
            if flat is None:  # skin and tailored clothes already lie flat: keep the pieces, make their scale honest
                key = np.unique(np.round(uv.reshape(-1, 2), 4), axis=0, return_inverse=True)[1].reshape(-1, 4); par = list(range(key.max() + 1))
                def root(i):
                    while par[i] != i: par[i] = par[par[i]]; i = par[i]
                    return i
                for f in key:
                    for q in f[1:]: par[root(int(q))] = root(int(f[0]))
                lab = np.unique([root(int(f[0])) for f in key], return_inverse=True)[1]; flat = uv.copy(); a3 = np.linalg.norm(np.cross(co[F[:, 2]] - co[F[:, 0]], co[F[:, 3]] - co[F[:, 1]]), axis=1); d1, d2 = uv[:, 2] - uv[:, 0], uv[:, 3] - uv[:, 1]; a2 = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0])
                for l in range(lab.max() + 1):
                    q = lab == l; hd = k == "skin" and (s.dom[F[q]] == IX["head"]).mean() > .3; flat[q] = uv[q] * np.sqrt(a3[q].sum() / max(a2[q].sum(), 1e-9)) * (2.7 if hd else 1.25 if k == "skin" else 1)
            seen = {}
            for f, u, l in zip(F, flat, lab):
                vs = []
                for c in range(4 if f[2] != f[3] else 3):
                    key_ = (int(l), round(float(u[c][0]), 5), round(float(u[c][1]), 5)); w = seen.get(key_)
                    if w is None or w in vs: w = seen[key_] = bm.verts.new((*u[c], 0))
                    vs.append(w)
                if bm.faces.get(vs): vs = [bm.verts.new(w.co) for w in vs]
                g = bm.faces.new(vs); g.select = True
                for L, c in zip(g.loops, u): L[lay].uv = c + (n * 9 + int(l)) * 50.0
            n += 1
        d = bpy.data.meshes.new("pk"); bm.to_mesh(d); bm.free(); o = bpy.data.objects.new("pk", d); link(o); bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="ADD", margin=.0035, shape_method="CONCAVE"); bpy.ops.object.mode_set(mode="OBJECT"); u = np.empty(len(d.loops) * 2, np.float32); d.uv_layers[0].data.foreach_get("uv", u); u = u.reshape(-1, 2); print("## packed", u.min(0), u.max(0), flush=True); u = u / max(1e-6, u.max()); c = 0; bpy.data.objects.remove(o)
        for p in baked:
            new = np.zeros((len(p[1]), 4, 2), np.float32)
            for i, f in enumerate(p[1]): m_ = 4 if f[2] != f[3] else 3; new[i, :m_] = u[c:c + m_]; c += m_; new[i, 3] = new[i, 3] if m_ == 4 else new[i, 2]
            p[7] = new * (1, 1 - TOP) + (0, TOP)
        s.bake(baked)
        for co, F, W1, uv, k, m, hi, new in P:
            if k in Q: x, y, zx, zy = Q[k]; uv = np.clip(uv.reshape(-1, 2) % 1.00001, .004, .996) * (zx, zy) + (x, y)
            else: uv = new.reshape(-1, 2)
            m = {"hair": 4, "eyes": 5}.get(k, m)
            ids, inv = np.unique(np.concatenate([F.reshape(-1, 1).astype(np.float64), np.round(uv, 5)], 1), axis=0, return_inverse=True); inv = inv.ravel() + sum(len(v) for v in V_); vi = ids[:, 0].astype(int); V_.append(co[vi]); U_.append(ids[:, 1:]); W_.append(W1[vi]); K_.append(np.full(len(vi), m, np.uint8)); q = inv.reshape(-1, 4); T_ += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
        V_, U_, W_, K_ = map(np.concatenate, (V_, U_, W_, K_)); T_ = np.concatenate(T_); T_ = T_[(T_[:, 0] != T_[:, 1]) & (T_[:, 1] != T_[:, 2]) & (T_[:, 0] != T_[:, 2])]; V_ = V_ - (0, 0, s.floor); return V_.astype(np.float32), T_, U_.astype(np.float32), W_, K_
    def bake(s, parts):
        """the fine version of each piece leaves its colours, folds and creases on the light version"""
        sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.use_denoising = False; b = sc.render.bake; b.use_selected_to_active = True; b.cage_extrusion = .03; b.max_ray_distance = .09; b.margin = 0; b.use_clear = True; b.normal_space = "OBJECT"; world(color="#ffffff", strength=1); sc.world.light_settings.distance = .14
        for o in bpy.data.objects: o.hide_render = o.type == "MESH"
        ka, kb = KIND.get(s.name, ("none", "none")); pic = lambda c: Image.fromarray((np.repeat(c[..., None], 3, 2) * 255).astype(np.uint8)); src = dict(skin=s.tex["skin"], A=s.tex.get("A") or pic(cloth_art(ka, 1)), B=s.tex.get("B") or pic(cloth_art(kb, 2))); his, lows = [], []
        for i, p in enumerate(parts):
            co, F, W1, uv, k = p[:5]; f = f"{W}/int/src_{s.name}_{k}.png"; src[k].convert("RGB").save(f); m = bpy.data.materials.new("hi"); nt = m.node_tree if m.node_tree else (setattr(m, "use_nodes", True), m.node_tree)[1]; nt.nodes.clear(); uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "pat"; t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f, check_existing=False); nt.links.new(uvn.outputs[0], t.inputs[0]); e = nt.nodes.new("ShaderNodeEmission"); nt.links.new(t.outputs[0], e.inputs[0]); out = nt.nodes.new("ShaderNodeOutputMaterial"); df = nt.nodes.new("ShaderNodeBsdfDiffuse"); m["n"] = (e.name, df.name, out.name)
            if k == "A" and getattr(s, "bump", None): a = nt.nodes.new("ShaderNodeTexImage"); a.image = s.bump; nt.links.new(uvn.outputs[0], a.inputs[0]); nm = nt.nodes.new("ShaderNodeNormalMap"); nm.uv_map = "pat"; nm.inputs["Strength"].default_value = 1.3; nt.links.new(a.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], df.inputs["Normal"])
            hi = p[6]
            if hi is None:
                hi = s.solid("hi", co, F, 2 if k == "skin" else 1 if p[5] != 3 else 2, uv); n = len(hi.data.vertices); q = np.empty(n * 3, np.float32); hi.data.vertices.foreach_get("co", q); q = q.reshape(-1, 3)
                if k == "skin": pass
                elif not getattr(s, "bump", None): q += np.array([[.0022 * N.noise(V((v[0] * 45, v[1] * 45, v[2] * 14))), .003 * N.noise(V((v[2] * 38, v[0] * 30, v[1] * 30))), .001] for v in q], np.float32); hi.data.vertices.foreach_set("co", q.ravel())
                p[0] = co = q[:len(co)].copy()
            hi.data.materials.clear(); hi.data.materials.append(m); hi.hide_render = False; his.append(hi); d = bpy.data.meshes.new("lo"); d.from_pydata(co.tolist(), [], [list(dict.fromkeys(f)) for f in F.tolist()]); d.polygons.foreach_set("use_smooth", np.ones(len(d.polygons), bool)); lo = bpy.data.objects.new("lo", d); link(lo); u = d.uv_layers.new(name="UVMap").data
            for pl, f, c in zip(d.polygons, F.tolist(), p[7]):
                for l in pl.loop_indices: u[l].uv = c[f.index(d.loops[l].vertex_index)]
            lo.hide_render = True; lows.append((lo, m))
        res = {}
        for kind, spp in (("EMIT", 4), ("NORMAL", 4), ("AO", 24)):
            tot = np.zeros((SZ, SZ, 4), np.float32); own_ = np.zeros((SZ, SZ), bool)
            for i, (lo, m) in enumerate(lows):
                nt = m.node_tree; e, df, out = [nt.nodes[x] for x in m["n"]]; nt.links.new((e if kind == "EMIT" else df).outputs[0], out.inputs[0]); im = bpy.data.images.new("bk", SZ, SZ, alpha=True, float_buffer=True, is_data=True); im.generated_color = (0, 0, 0, 0); bm_ = bpy.data.materials.new("lo"); nl = bm_.node_tree if bm_.node_tree else (setattr(bm_, "use_nodes", True), bm_.node_tree)[1]; t = nl.nodes.new("ShaderNodeTexImage"); t.image = im; nl.nodes.active = t; lo.data.materials.clear(); lo.data.materials.append(bm_); lo.hide_render = False; sc.cycles.samples = spp; sewn = kind == "AO" and any(g[0] == "kurta" for g in WHO[s.name][4] if not isinstance(WHO[s.name][4], str)); [setattr(h, "hide_render", sewn and h is not his[i] and parts[i][4] == "A" == parts[j][4]) for j, h in enumerate(his)]; bpy.ops.object.select_all(action="DESELECT"); his[i].select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo; bpy.ops.object.bake(type=kind); lo.hide_render = True; a = np.empty(SZ * SZ * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(SZ, SZ, 4); q = a[..., 3] > .5; tot[q] = a[q]; own_[q] = parts[i][4] == "skin"; bpy.data.images.remove(im)
            for _ in range(26):  # bleed over the edges, so no seam shows from afar
                h = tot[..., 3] > .5; acc = np.zeros_like(tot)
                for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)): acc += np.roll(np.where(h[..., None], tot, 0), sh, ax)
                q = ~h & (acc[..., 3] > 0); tot[q] = acc[q] / acc[q][:, 3:]
            res[kind] = tot[::-1]; own = own_[::-1]
        s.res = res; s.own = own; [bpy.data.objects.remove(o) for o, _ in lows]; [bpy.data.objects.remove(o) for o in his if o.name in bpy.data.objects]
    def atlas(s):
        """colour (with creases) and, for the surface, which way every point faces; black there means: as the shape itself"""
        lin = np.clip(s.res["EMIT"][..., :3], 0, 1); srgb_ = np.where(lin < .0031308, lin * 12.92, 1.055 * np.maximum(lin, 1e-6) ** (1 / 2.4) - .055); ao = s.res["AO"][..., :1]; im = np.ones((SZ, SZ, 4), np.float32); im[..., :3] = srgb_ * np.where(s.own[..., None], .72 + .28 * np.clip(ao * 1.08, 0, 1), .58 + .42 * np.clip(ao * 1.08, 0, 1)); im[..., :3] = np.where(s.res["EMIT"][..., 3:] > .5, im[..., :3], .66); im = (np.clip(im, 0, 1) * 255).astype(np.uint8); nm = s.res["NORMAL"][..., :3] * 2 - 1; nm = np.stack([nm[..., 0], nm[..., 2], -nm[..., 1]], -1); nm = np.where(s.res["NORMAL"][..., 3:] > .5, nm * .5 + .5, 0); y0 = int((1 - TOP) * SZ); nm[y0:] = 0; im[y0:] = (0, 0, 0, 255)
        def put(k, pic): x, y, zx, zy = Q[k]; w, h = int(zx * SZ), int(zy * SZ); X, Y = int(x * SZ), int((1 - y - zy) * SZ); im[Y:Y + h, X:X + w] = np.asarray(pic.convert("RGBA").resize((w, h), Image.LANCZOS))
        pl = Image.new("RGB", (256, 256), (236, 230, 216)); pl.paste((58, 40, 30), (128, 0, 256, 256)); put("plain", pl)
        for k, t in s.tex.items():
            if k in Q: put(k, t)
        Image.fromarray((np.clip(nm, 0, 1) * 255).astype(np.uint8)).save(f"{W}/out/ch_{s.name}_n.png"); return im
def lighten(o, V_, T_, U_, W_, K_, cap, protect=.0):
    """the same person with fewer triangles; faces and hands keep more of theirs"""
    d = bpy.data.meshes.new("l"); d.from_pydata(V_.tolist(), [], T_.tolist()); q = bpy.data.objects.new("l", d); link(q); uv = d.uv_layers.new(name="UVMap"); li = np.empty(len(d.loops), np.int32); d.loops.foreach_get("vertex_index", li); uv.data.foreach_set("uv", U_[li].ravel())
    gs = [q.vertex_groups.new(name=f"b{i}") for i in range(W_.shape[1])] + [q.vertex_groups.new(name=f"k{i}") for i in range(6)]
    for i in range(W_.shape[1]):
        for v in np.nonzero(W_[:, i] > .01)[0]: gs[i].add([int(v)], float(W_[v, i]), "REPLACE")
    for v, k in enumerate(K_): gs[W_.shape[1] + int(k)].add([v], 1.0, "REPLACE")
    pg = q.vertex_groups.new(name="p"); hd = W_[:, IX["head"]] + .5 * (W_[:, IX["hand_l"]] + W_[:, IX["hand_r"]]); [pg.add([int(v)], float(1 - .75 * min(1, hd[v])), "REPLACE") for v in range(len(V_))]
    # points where the picture is cut stay put, or the cloth would show the wrong part of it
    key = np.round(V_, 5); _, iv, ct = np.unique(key, axis=0, return_inverse=True, return_counts=True); [pg.add([int(v)], 0.0, "REPLACE") for v in np.nonzero(ct[iv.ravel()] > 1)[0]]
    bm = bmesh.new(); bm.from_mesh(d); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(d); bm.free(); m = q.modifiers.new("d", "DECIMATE"); m.ratio = min(1, cap / len(d.polygons)); m.use_collapse_triangulate = True
    if protect: m.vertex_group = "p"; m.vertex_group_factor = protect
    apply(q); d = q.data; d.polygons.foreach_set("use_smooth", np.ones(len(d.polygons), bool)); nl = len(d.loops); vi = np.empty(nl, np.int32); d.loops.foreach_get("vertex_index", vi); uvs = np.empty(nl * 2, np.float32); d.uv_layers[0].data.foreach_get("uv", uvs); uvs = uvs.reshape(-1, 2); co = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get("co", co); co = co.reshape(-1, 3); nm = np.array([v.normal[:] for v in d.vertices], np.float32); nb = W_.shape[1]; w = np.zeros((len(co), nb + 6), np.float32)
    for v in d.vertices:
        for g in v.groups:
            if g.group < nb + 6: w[v.index, g.group] = g.weight
    from mathutils.bvhtree import BVHTree; B_ = BVHTree.FromPolygons(co.tolist(), [p.vertices[:] for p in d.polygons]); r = random.Random(1); dirs = [V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(.35, 1))).normalized() for _ in range(26)]; ao = np.array([sum(1 for x in dirs if x.dot(V(n.tolist())) > .05 and not B_.ray_cast(V(c.tolist()) + V(n.tolist()) * .02, x, .35)[0]) / max(1, sum(1 for x in dirs if x.dot(V(n.tolist())) > .05)) for c, n in zip(co, nm)], np.float32)
    ids, inv = np.unique(np.concatenate([vi[:, None].astype(np.float64), np.round(uvs, 3)], 1), axis=0, return_inverse=True); v0 = ids[:, 0].astype(int); W2 = w[v0, :nb]; ix = np.argsort(-W2, 1)[:, :4]; w4 = np.take_along_axis(W2, ix, 1); w4 /= np.maximum(w4.sum(1, keepdims=True), 1e-6); T2 = inv.ravel().reshape(-1, 3); bpy.data.objects.remove(q)
    # number the points in the order they are used: it packs smaller
    fl = T2.ravel(); _, fi = np.unique(fl, return_index=True); od = fl[np.sort(fi)]; rn = np.empty(len(ids), np.int64); rn[od] = np.arange(len(od)); return dict(V=co[v0][od], N=nm[v0][od], U=ids[od, 1:].astype(np.float32), I=ix[od].astype(np.uint8), W=np.round(w4[od] * 255).astype(np.uint8), K=w[v0][od][:, nb:].argmax(1).astype(np.uint8), A=np.round(np.clip(ao[v0][od], 0, 1) * 255).astype(np.uint8), T=rn[fl])
def build(name):
    reset(); s = Body(name); V_, T_, U_, W_, K_ = s.finish(); im = s.atlas(); d = bpy.data.meshes.new("c"); d.from_pydata(V_.tolist(), [], T_.tolist()); [setattr(p, "use_smooth", True) for p in d.polygons]; o = bpy.data.objects.new("CH", d); link(o); uv = d.uv_layers.new(name="UVMap"); li = np.empty(len(d.loops), np.int32); d.loops.foreach_get("vertex_index", li); uv.data.foreach_set("uv", U_[li].ravel())
    ix = np.argsort(-W_, 1)[:, :4]; w4 = np.take_along_axis(W_, ix, 1); w4 /= w4.sum(1, keepdims=True); H = np.array([s.head[b] - (0, 0, s.floor) for b in BONES], np.float32); TL = np.array([s.tail[b] - (0, 0, s.floor) for b in BONES], np.float32); Image.fromarray(im).save(f"{W}/out/ch_{name}.png"); L = [lighten(o, V_, T_, U_, W_, K_, c, p) for c, p in ((LOD0, 1.0), (2600, .6))]; np.savez(f"{W}/out/ch_{name}.npz", H=H, TL=TL, **{f"{k}{i}": v for i, l in enumerate(L) for k, v in l.items()}); print("## char", name, len(T_), [(len(l["V"]), len(l["T"]) // 3) for l in L], round(float(s.H), 2), flush=True); bpy.data.objects.remove(o); l = L[0]; d = bpy.data.meshes.new("c2"); d.from_pydata(l["V"].tolist(), [], l["T"].reshape(-1, 3).tolist()); [setattr(p, "use_smooth", True) for p in d.polygons]; o = bpy.data.objects.new("CH", d); link(o); uv = d.uv_layers.new(name="UVMap"); li = np.empty(len(d.loops), np.int32); d.loops.foreach_get("vertex_index", li); uv.data.foreach_set("uv", l["U"][li].ravel()); return o, im
if __name__ == "__main__":
    for n in sys.argv[1:]:
        try: o, im = build(n)
        except Exception as e:
            import traceback; traceback.print_exc(); continue
        for x in [x for x in bpy.data.objects if x is not o]: x.hide_render = True
        m = mat("chm" + n, rough=.8, art=f"{W}/out/ch_{n}.png", alpha="art"); o.data.materials.append(m); world(color="#aab4c0", strength=.8); light("SUN", (0, 0, 5), 3, "#fff0dd", .1, (radians(50), radians(10), radians(-30)))
        shot(W + f"/int/ch_{n}.jpg", (1.0, -3.4, 1.35), (0, 0, .84), 32, 300, 460, 10); shot(W + f"/int/ch_{n}_b.jpg", (-1.6, 3.0, 1.35), (0, 0, .84), 32, 300, 460, 10)
