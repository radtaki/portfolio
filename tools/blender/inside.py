"""The parts the rooms are made of: real openings, jali, louvred shutters, cane and teak furniture, cloth.
Rooms are photographed, not baked, so everything here can use Cycles' own procedural materials."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from lib import light as LIGHT0
I = W + "/int/"; PI = pi
BOARDS, VIEWS, FANS, SPOTS = [], {}, [], {}
rng = random.Random(3)

def warm(c, k=.52):
    """a camera's white balance: lamps look warm, not orange"""
    q = srgb(c)[:3]; m = max(q); q = [x / m * (1 - k) + k for x in q]; f = lambda x: x * 12.92 if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055; return "#" + "".join(f"{round(f(x) * 255):02x}" for x in q)
def light(kind, loc, power, color="#ffffff", *a, **k): return LIGHT0(kind, loc, power, warm(color, .3 if kind == "SUN" else .52), *a, **k)

# ---------------------------------------------------------------- materials
MT = {}
def nodes(name, rough=.5, metal=0, color="#808080", spec=.5, coat=0, coatr=.1, sheen=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(color)
    for k, v in (("Roughness", rough), ("Metallic", metal), ("Specular IOR Level", spec), ("Coat Weight", coat), ("Coat Roughness", coatr), ("Sheen Weight", sheen)): b.inputs[k].default_value = v
    return m, n, l, b
def add(n, kind, **kw):
    x = n.new("ShaderNode" + kind)
    for k, v in kw.items():
        if k.startswith("i"): x.inputs[int(k[1:])].default_value = v
        else: setattr(x, k, v)
    return x
def ramp(n, l, src, stops):
    r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for q, (p, c) in zip(e, stops): q.position = p; q.color = srgb(c) if isinstance(c, str) else (c, c, c, 1)
    l.new(src, r.inputs[0]); return r.outputs[0]
def mixc(n, l, f, a, b, mode="MIX"):
    x = n.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = mode
    for s, v in ((0, f), (6, a), (7, b)):
        if hasattr(v, "links"): l.new(v, x.inputs[s])
        else: x.inputs[s].default_value = srgb(v) if isinstance(v, str) else v
    return x.outputs[2]
def coords(n, l, scale, rot=(0, 0, 0), own=False):
    """world space, so nothing needs unwrapping. own = the object's own space (furniture keeps its grain)"""
    p = n.new("ShaderNodeTexCoord").outputs["Object"] if own else n.new("ShaderNodeNewGeometry").outputs["Position"]
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale if isinstance(scale, tuple) else (scale,) * 3; mp.inputs["Rotation"].default_value = rot; l.new(p, mp.inputs[0]); return mp.outputs[0]
def scan(name, tex, size=2, tint=None, sat=1, val=1, rough=(0, 1), bump=.35, own=False, rot=(0, 0, 0), coat=0, spec=.5, metal=0, coatr=.12):
    """a scanned surface, wrapped in from three sides. size = metres one tile covers"""
    if name in MT: return MT[name]
    m, n, l, b = nodes(name, coat=coat, spec=spec, metal=metal, coatr=coatr); c = coords(n, l, 1 / size, rot, own)
    def T(k, data=True):
        f = f"{W}/t2/{tex}_{k}.jpg"
        if not os.path.exists(f): return None
        t = n.new("ShaderNodeTexImage"); t.image = img(f, data); t.projection = "BOX"; t.projection_blend = .25; l.new(c, t.inputs[0]); return t.outputs[0]
    d = T("diff", False); h = n.new("ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = sat; h.inputs["Value"].default_value = val; l.new(d, h.inputs["Color"]); o = h.outputs[0]
    if tint: o = mixc(n, l, 1, o, tint, "MULTIPLY")
    l.new(o, b.inputs["Base Color"]); r = T("rough")
    if r: q = n.new("ShaderNodeMapRange"); q.inputs[3].default_value, q.inputs[4].default_value = rough; l.new(r, q.inputs[0]); l.new(q.outputs[0], b.inputs["Roughness"])
    z = T("disp") or r
    if z and bump: u = n.new("ShaderNodeBump"); u.inputs["Strength"].default_value = bump; u.inputs["Distance"].default_value = .012; l.new(z, u.inputs["Height"]); l.new(u.outputs[0], b.inputs["Normal"])
    m["world"] = not own; MT[name] = m; return m
def lime(name, a, b_, rough=.92, bump=.22, cloud=.7):
    """limewash: two close tones laid on with a wide brush"""
    if name in MT: return MT[name]
    m, n, l, b = nodes(name, rough, spec=.25); c = coords(n, l, 1); w = add(n, "TexNoise"); w.inputs["Scale"].default_value = 1.1; w.inputs["Detail"].default_value = 3; l.new(c, w.inputs[0])
    c2 = coords(n, l, (2.2, 2.2, .9)); mx = n.new("ShaderNodeVectorMath"); mx.operation = "ADD"; sc = n.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs["Scale"].default_value = 1.6; l.new(w.outputs["Color"], sc.inputs[0]); l.new(c2, mx.inputs[0]); l.new(sc.outputs[0], mx.inputs[1])
    q = add(n, "TexNoise"); q.inputs["Scale"].default_value = 1.7; q.inputs["Detail"].default_value = 9; q.inputs["Roughness"].default_value = .62; l.new(mx.outputs[0], q.inputs[0])
    f = ramp(n, l, q.outputs[0], [(.34, 0.), (.68, cloud)]); l.new(mixc(n, l, f, a, b_), b.inputs["Base Color"])
    g = add(n, "TexNoise"); g.inputs["Scale"].default_value = 26; g.inputs["Detail"].default_value = 6; l.new(c, g.inputs[0]); ma = n.new("ShaderNodeMath"); ma.operation = "ADD"; l.new(g.outputs[0], ma.inputs[0]); l.new(q.outputs[0], ma.inputs[1])
    u = n.new("ShaderNodeBump"); u.inputs["Strength"].default_value = bump; u.inputs["Distance"].default_value = .02; l.new(ma.outputs[0], u.inputs["Height"]); l.new(u.outputs[0], b.inputs["Normal"]); MT[name] = m; return m
def oxide(name="oxide", a="#7c2416", b_="#93331f", gloss=.2):
    """the polished red-oxide cement floor of every old Bengali house"""
    if name in MT: return MT[name]
    m, n, l, b = nodes(name, .3, spec=.5, coat=.35, coatr=.08); c = coords(n, l, 1); q = add(n, "TexNoise"); q.inputs["Scale"].default_value = .9; q.inputs["Detail"].default_value = 10; q.inputs["Roughness"].default_value = .66; l.new(c, q.inputs[0])
    l.new(mixc(n, l, ramp(n, l, q.outputs[0], [(.32, 0.), (.7, 1.)]), a, b_), b.inputs["Base Color"]); g = add(n, "TexNoise"); g.inputs["Scale"].default_value = 5; g.inputs["Detail"].default_value = 8; l.new(c, g.inputs[0]); l.new(ramp(n, l, g.outputs[0], [(.3, gloss), (.75, gloss + .28)]), b.inputs["Roughness"])
    u = n.new("ShaderNodeBump"); u.inputs["Strength"].default_value = .05; u.inputs["Distance"].default_value = .01; l.new(g.outputs[0], u.inputs["Height"]); l.new(u.outputs[0], b.inputs["Normal"]); MT[name] = m; return m
def plain(name, color, rough=.5, metal=0, spec=.5, coat=0, emit=None, power=0, sheen=0, noise=0):
    if name in MT: return MT[name]
    m, n, l, b = nodes(name, rough, metal, color, spec, coat, sheen=sheen)
    if emit: b.inputs["Emission Color"].default_value = srgb(emit); b.inputs["Emission Strength"].default_value = power
    if noise:
        q = add(n, "TexNoise"); q.inputs["Scale"].default_value = 14; q.inputs["Detail"].default_value = 6; l.new(coords(n, l, 1), q.inputs[0]); l.new(ramp(n, l, q.outputs[0], [(.3, max(0, rough - noise)), (.7, min(1, rough + noise))]), b.inputs["Roughness"])
    MT[name] = m; return m
def cloth(name, color, tex="rough_linen", size=.5, sheen=.3, bump=.5):
    if name in MT: return MT[name]
    m = scan(name, tex, size, None, 0, 1.0, (.75, 1), bump, own=True, spec=.15); b = m.node_tree.nodes["Principled BSDF"]; n, l = m.node_tree.nodes, m.node_tree.links; o = b.inputs["Base Color"].links[0].from_socket
    l.new(mixc(n, l, 1, ramp(n, l, o, [(0, .35), (.55, 1.0)]), color, "MULTIPLY"), b.inputs["Base Color"]); b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Sheen Roughness"].default_value = .4; return m
def picture(name, path, rough=.7, height=None, bump=.5, uvs=None, emit=0):
    if name in MT: return MT[name]
    m, n, l, b = nodes(name, rough, spec=.25); u = n.new("ShaderNodeUVMap"); u.uv_map = "UVMap"; mp = n.new("ShaderNodeMapping"); l.new(u.outputs[0], mp.inputs[0])
    if uvs: mp.inputs["Scale"].default_value = (*uvs, 1)
    t = n.new("ShaderNodeTexImage"); t.image = img(path); l.new(mp.outputs[0], t.inputs[0]); l.new(t.outputs[0], b.inputs["Base Color"])
    if emit: b.inputs["Base Color"].links and l.remove(b.inputs["Base Color"].links[0]); b.inputs["Base Color"].default_value = (.005,) * 3 + (1,); l.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    if height: h = n.new("ShaderNodeTexImage"); h.image = img(height, True); l.new(mp.outputs[0], h.inputs[0]); q = n.new("ShaderNodeBump"); q.inputs["Strength"].default_value = bump; q.inputs["Distance"].default_value = .006; l.new(h.outputs[0], q.inputs["Height"]); l.new(q.outputs[0], b.inputs["Normal"])
    MT[name] = m; return m
def canem(name="canem", size=.11, tone="#ffffff"):
    if name in MT: return MT[name]
    m, n, l, b = nodes(name, .5, spec=.35, coat=.15); u = n.new("ShaderNodeUVMap"); u.uv_map = "UVMap"; mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / size, 1 / size, 1); l.new(u.outputs[0], mp.inputs[0]); t = n.new("ShaderNodeTexImage"); t.image = img(I + "cane.png"); l.new(mp.outputs[0], t.inputs[0])
    l.new(mixc(n, l, 1, t.outputs[0], tone, "MULTIPLY"), b.inputs["Base Color"]); l.new(t.outputs[1], b.inputs["Alpha"]); MT[name] = m; return m
def jamdani(name="jamd", color="#f4efe4", size=.62, thick=.5):
    """sheer cotton: light comes through the ground, the woven flowers stop it"""
    if name in MT: return MT[name]
    m, n, l, b = nodes(name, .9, spec=.1, sheen=.3); u = n.new("ShaderNodeUVMap"); u.uv_map = "UVMap"; mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / size, 1 / size, 1); l.new(u.outputs[0], mp.inputs[0]); t = n.new("ShaderNodeTexImage"); t.image = img(I + "jamdani.png", True); l.new(mp.outputs[0], t.inputs[0])
    b.inputs["Base Color"].default_value = srgb(color); tr = n.new("ShaderNodeBsdfTranslucent"); tr.inputs[0].default_value = srgb(color); mx = n.new("ShaderNodeMixShader"); mx.inputs[0].default_value = .5; l.new(b.outputs[0], mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2]); tp = n.new("ShaderNodeBsdfTransparent"); m2 = n.new("ShaderNodeMixShader")
    l.new(ramp(n, l, t.outputs[0], [(.2, thick), (.95, 1.0)]), m2.inputs[0]); l.new(tp.outputs[0], m2.inputs[1]); l.new(mx.outputs[0], m2.inputs[2]); l.new(m2.outputs[0], n["Material Output"].inputs[0]); MT[name] = m; return m
def glassm():
    if "glass" in MT: return MT["glass"]
    m, n, l, b = nodes("glass", .02, spec=.5, color="#ffffff"); tp = n.new("ShaderNodeBsdfTransparent"); gl = n.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .01; fr = n.new("ShaderNodeFresnel"); mx = n.new("ShaderNodeMixShader"); l.new(fr.outputs[0], mx.inputs[0]); l.new(tp.outputs[0], mx.inputs[1]); l.new(gl.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n["Material Output"].inputs[0]); MT["glass"] = m; return m
def glow(color="#ffb46a", power=8): return plain(f"glow{color}{power}", "#000000", emit=warm(color, .3), power=power)
def settle():
    """scans are wrapped in world space: turned objects have to be turned for real, or their pattern smears"""
    bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.data.users == 1]:
        ms = [s.material for s in o.material_slots if s.material]
        if ms and ms[0].get("world"): M = o.matrix_world.copy(); o.parent = None; o.data.transform(M); o.matrix_world = Matrix()
TEAK = lambda: scan("teak", "teak_veneer", .9, "#dcb692", .92, .8, (.28, .62), .06, own=True, coat=.12, coatr=.25)
DARK = lambda: scan("rose", "rosewood_veneer1", .8, "#c99a80", 1, .6, (.25, .55), .06, own=True, coat=.2, coatr=.2)
BRASS = lambda: plain("brassi", "#c39246", .28, 1, noise=.14)
BLACK = lambda: plain("blk", "#151413", .45, noise=.1)
WHITE = lambda: lime("wht", "#e9e1d2", "#d9cfbd")

# ---------------------------------------------------------------- shapes
def B(name, size, loc, m, r=.004, rot=(0, 0, 0), parent=None, seg=2): return box(name, size, loc, m, r, seg, rot, parent)
def soup(name, V_, F_, m, parent=None, uv=None, smooth=False): return mesh(name, V_, F_, m, parent, uv, smooth)
def shape_arch(w, h, kind="arch", n=20):
    """outline (x,z) of an opening, from bottom left"""
    P = [(-w / 2, 0)]; r = w / 2
    if kind == "circle": return [(-r * cos(2 * pi * i / 72), r + r * sin(2 * pi * i / 72)) for i in range(72)]
    if kind == "rect": P += [(-w / 2, h), (w / 2, h)]
    elif kind == "arch": P += [(-r * cos(pi * i / n), h - r + r * sin(pi * i / n)) for i in range(n + 1)]
    elif kind == "flat": P += [(-r * cos(pi * i / n), h - r * .32 + r * .32 * sin(pi * i / n)) for i in range(n + 1)]
    elif kind == "cusp":  # the scalloped Mughal arch
        L = 9; base = [V((-r * cos(pi * i / L), 0, h - r * 1.05 + r * 1.05 * sin(pi * i / L) ** .85)) for i in range(L + 1)]
        for a, b in zip(base, base[1:]):
            c = (a + b) / 2; d = (b - a) / 2; o = V((-d.z, 0, d.x)); o = -o if o.dot(c - V((0, 0, h - r))) < 0 else o
            P += [tuple((c - d * cos(pi * j / 8) + o * .55 * sin(pi * j / 8)))[0::2] for j in range(9)]
    P.append((w / 2, 0)); return [p for i, p in enumerate(P) if hypot(p[0] - P[i - 1][0], p[1] - P[i - 1][1]) > .004]
def prism(name, P, t, m=None, y=0):
    n = len(P); v = [(x, y - t / 2, z) for x, z in P] + [(x, y + t / 2, z) for x, z in P]
    return soup(name, v, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m)
def wall(w, h, t, m, holes=(), loc=(0, 0, 0), rot=0, edge=.012):
    """a wall in x/z with real openings cut through it. holes: (x, z0, w, h, kind). Its inside face looks to -y"""
    o = soup("wall", [(x, y, z) for y in (0, t) for x, z in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h))], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], m)
    for x, z0, hw, hh, k in holes:
        c = prism("cut", [(px + x, pz + z0) for px, pz in shape_arch(hw, hh, k)], t * 3, None, t / 2); c.display_type = "WIRE"
        q = o.modifiers.new("b", "BOOLEAN"); q.object = c; q.solver = "EXACT"; c.hide_render = True
    e = o.modifiers.new("e", "BEVEL"); e.width = edge; e.segments = 3; e.limit_method = "ANGLE"; e.angle_limit = radians(50); apply(o)
    for c in [c for c in bpy.data.objects if c.name.startswith("cut")]: bpy.data.objects.remove(c)
    o.location = loc; o.rotation_euler = (0, 0, radians(rot)); return o
def jali(w, h, cell, m, kind="star", t=.05, loc=(0, 0, 0), rot=0, bar=.16, parent=None):
    """a pierced screen: one hole per cell, built as clean rings"""
    nx, nz = max(1, round(w / cell)), max(1, round(h / cell)); cx, cz = w / nx, h / nz; V_, F_ = [], []; K = 48
    def hole(a):
        q = .5 - bar
        if kind == "round": return q
        if kind == "star": return q * (1.05 if 1 else 1) / max(abs(cos((a + pi / 8) % (pi / 4) - pi / 8 + pi / 4 * 0)), .01) * (.86 + .14 * cos(8 * a))
        if kind == "petal": return q * (.62 + .44 * abs(cos(2 * a)) ** .8)
        if kind == "diamond": return q * 1.12 / (abs(cos(a)) + abs(sin(a)))
        if kind == "tri": return q * .62 / cos((a + pi / 2) % (2 * pi / 3) - pi / 3)
        return q
    for j in range(nz):
        for i in range(nx):
            ox, oz = -w / 2 + (i + .5) * cx, (j + .5) * cz; b = len(V_)
            for y in (0, t):
                for k in range(K):
                    a = 2 * pi * k / K + pi / 4; s = 1 / max(abs(cos(a)), abs(sin(a))); V_.append((ox + cos(a) * s * cx / 2, y, oz + sin(a) * s * cz / 2))
                for k in range(K): a = 2 * pi * k / K + pi / 4; q = hole(a + (pi if kind == "tri" and (i + j) % 2 else 0)); V_.append((ox + cos(a) * q * cx, y, oz + sin(a) * q * cz))
            for k in range(K):
                e = (k + 1) % K; F_ += [(b + k, b + e, b + K + e, b + K + k), (b + 2 * K + k, b + 3 * K + k, b + 3 * K + e, b + 2 * K + e), (b + K + k, b + K + e, b + 3 * K + e, b + 3 * K + k)]
    o = soup("jali", V_, F_, m, parent); o.location = loc; o.rotation_euler = (0, 0, radians(rot)); return o
def shutter(w, h, m, open_=0, slat=.055, tilt=35, loc=(0, 0, 0), rot=0, hinge=-1):
    """khorkhori: a leaf of louvres, hinged on one side"""
    e = empty("sh", loc); e.rotation_euler = (0, 0, radians(rot)); g = empty("shl", (hinge * w / 2, 0, 0), e); g.rotation_euler = (0, 0, radians(open_)); f = .06; ox = -hinge * w / 2
    for s in (-1, 1): B("shf", (f, .034, h), (ox + s * (w - f) / 2, 0, h / 2), m, .004, parent=g)
    for z in (f / 2, h * .5, h - f / 2): B("shf", (w - f * 2 + .004, .034, f), (ox, 0, z), m, .004, parent=g)
    for a, b in ((f, h * .5 - f / 2), (h * .5 + f / 2, h - f)):
        n = int((b - a) / slat)
        for i in range(n): B("sl", (w - f * 2, .046, .006), (ox, 0, a + (i + .5) * (b - a) / n), m, .002, (radians(tilt), 0, 0), g, 1)
    lathe("kn", [(0, .03), (.012, .026), (.014, .014), (.006, .004), (.012, 0)], BRASS(), 14, (ox - hinge * (w / 2 - f / 2), -.017, h * .48), "Y", g); return e
def soft(name, size, m, loc=(0, 0, 0), rot=(0, 0, 0), puff=.5, wr=.006, seed=0, parent=None, nu=44, nv=30, uv=None):
    """a stuffed thing: cushion, mattress, bolster"""
    from mathutils import noise as N; X, Y, Z = size; V_, F_, U = [], [], []
    for s in (1, -1):
        for j in range(nv + 1):
            for i in range(nu + 1):
                u, v = i / nu * 2 - 1, j / nv * 2 - 1; e = ((1 - abs(u) ** 6) * (1 - abs(v) ** 6)); e = max(0, e) ** (puff); pinch = 1 - .05 * (abs(u) * abs(v)) ** 3
                p = V((u * X / 2 * pinch, v * Y / 2 * pinch, s * Z / 2 * e)); q = N.noise(V((p.x * 5 + seed, p.y * 5, s))) * wr * 2 + N.noise(V((p.x * 14 + seed, p.y * 11, s * 2))) * wr; V_.append((p.x, p.y, p.z + q * e)); U.append((i / nu, j / nv))
        b = (0 if s == 1 else (nu + 1) * (nv + 1))
        for j in range(nv):
            for i in range(nu): a = b + j * (nu + 1) + i; q = (a, a + 1, a + nu + 2, a + nu + 1); F_.append(q if s == 1 else q[::-1])
    o = soup(name, V_, F_, m, parent, U, True); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0008); bm.to_mesh(o.data); bm.free(); o.location = loc; o.rotation_euler = rot; return o
def drape(name, w, d, m, loc, rot=0, drop=(.3, .3, .35, 0), th=.02, seed=1, res=.03, round_=.05, parent=None):
    """cloth over a bed: flat on top, hanging with soft folds. drop = left, right, foot, head"""
    from mathutils import noise as N; l, r, f, k = drop; TX, TY = w + l + r, d + f + k; nu, nv = int(TX / res), int(TY / res); P, U = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            x, y = -w / 2 - l + TX * i / nu, -d / 2 - f + TY * j / nv; ox = max(0, abs(x) - w / 2); oy = max(0, abs(y) - d / 2); sx, sy = (1 if x > 0 else -1), (1 if y > 0 else -1); q = max(ox, oy); z = -q; X, Y_ = x, y
            fold = .02 * sin(y * 13 + seed) + .012 * sin(y * 31 + seed * 2); fold2 = .02 * sin(x * 13 + seed) + .012 * sin(x * 29)
            if ox: X = sx * (w / 2 + min(.03, ox * .5) + fold * min(1, ox * 5))
            if oy: Y_ = sy * (d / 2 + min(.03, oy * .5) + fold2 * min(1, oy * 5))
            z += .012 * N.noise(V((x * 3 + seed, y * 3, 0))) + .005 * N.noise(V((x * 9 + seed, y * 8, 1))); P.append((X, Y_, z)); U.append((i / nu, j / nv))
    F_ = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    o = soup(name, P, F_, m, parent, U, True); s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = th; o.location = loc; o.rotation_euler = (0, 0, radians(rot)); return o
def curtain(w, h, m, loc, rot=0, folds=9, deep=.05, seed=0, gather=1.0, parent=None, rod=None):
    from mathutils import noise as N; nu, nv = folds * 14, 40
    f = lambda u, v: (w * (u - .5) * (1 - .06 * (1 - gather) * sin(pi * v)), deep * sin(u * folds * 2 * pi + .9 * N.noise(V((u * 4 + seed, v * 1.2, 0)))) * (.75 + .35 * (1 - v)) + .015 * N.noise(V((u * 9, v * 3 + seed, 2))), h * v)
    P = [f(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]; U = [(i / nu * w * 1.7, j / nv * h) for j in range(nv + 1) for i in range(nu + 1)]
    o = soup("curt", P, [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)], m, parent, U, True); o.location = loc; o.rotation_euler = (0, 0, radians(rot)); return o
_src = {}
def P(name, loc=(0, 0, 0), rot=0, height=None, scale=1, parent=None, tint=None, pick=None):
    """a scanned prop at full detail, standing on its base. pick = keep only parts whose name has this"""
    key = name + (pick or "")
    if key not in _src:
        before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f"{W}/ph/{name}/{name}.gltf"); new = [o for o in bpy.data.objects if o not in before]; ms = [o for o in new if o.type == "MESH" and (not pick or pick in o.name)]; bpy.context.view_layer.update()
        for o in ms: o.data = o.data.copy(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix()
        if len(ms) > 1:
            with bpy.context.temp_override(active_object=ms[0], selected_editable_objects=ms, selected_objects=ms): bpy.ops.object.join()
        s = ms[0]; s.name = "SRC_" + key
        for o in new:
            try:
                if o is not s: bpy.data.objects.remove(o)
            except ReferenceError: pass
        c = [v.co for v in s.data.vertices]; z0 = min(v.z for v in c); mx, my = (min(v.x for v in c) + max(v.x for v in c)) / 2, (min(v.y for v in c) + max(v.y for v in c)) / 2; s.data.transform(Matrix.Translation((-mx, -my, -z0))); s["h"] = max(v.z for v in c) - z0; s.hide_render = True; s.hide_viewport = True; _src[key] = s
    s = _src[key]; o = bpy.data.objects.new(name, s.data); link(o, parent, None); o.location = loc; o.rotation_euler = rot if isinstance(rot, tuple) else (0, 0, radians(rot)); k = height / s["h"] if height else scale; o.scale = (k,) * 3; return o

# ---------------------------------------------------------------- furniture
def cane_panel(w, h, m=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, sag=0):
    n = 14; V_ = [((i / n - .5) * w, (j / n - .5) * h, -sag * (1 - (2 * i / n - 1) ** 2) * (1 - (2 * j / n - 1) ** 2)) for j in range(n + 1) for i in range(n + 1)]; U = [(v[0], v[1]) for v in V_]
    o = soup("cane", V_, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)], m or canem(), parent, U, True); s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = .003; o.location = loc; o.rotation_euler = rot; return o
def bar(a, b, w, t, m, parent=None, r=.005, up=(0, 0, 1)):
    """a straight piece of timber from a to b"""
    a, b = V(a), V(b); d = b - a; o = box("bar", (w, t, d.length), (0, 0, 0), m, r, 2, parent=parent); z = d.normalized(); y = V(up) - z * V(up).dot(z); y = V((0, 1, 0)) if y.length < .01 else y.normalized(); x = y.cross(z); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = (a + b) / 2; o.matrix_local = M; return o
def vchair(x, y, rot, arms=True, wood=None, z=0):
    """teak and cane, on V legs: the chair Chandigarh made famous"""
    w_ = wood or TEAK(); e = empty("vch", (x, y, z)); e.rotation_euler = (0, 0, radians(rot)); W2 = .25
    for s in (-1, 1):
        X = s * W2; bar((X, -.02, .0), (X, -.235, .43), .032, .05, w_, e); bar((X, .02, .0), (X, .24, .43), .032, .05, w_, e); bar((X, -.27, .425), (X, .27, .40), .034, .05, w_, e)
        bar((X, .19, .40), (X, .31, .84), .03, .046, w_, e)
        if arms: bar((X, -.225, .42), (X, -.25, .655), .03, .044, w_, e); B("arm", (.055, .5, .026), (X + s * .012, -.03, .667), w_, .01, (radians(-1), 0, 0), e, 3)
    for y_, z_ in ((-.245, .425), (.225, .405)): bar((-W2, y_, z_), (W2, y_, z_), .046, .036, w_, e)
    cane_panel(.47, .44, None, (0, -.01, .428), (radians(-2.6), 0, 0), e, .018)
    for q in (0, 1): bar((-W2, .228 + q * .076, .545 + q * .27), (W2, .228 + q * .076, .545 + q * .27), .046, .024, w_, e)
    cane_panel(.47, .25, None, (0, .262, .68), (radians(74.5), 0, 0), e, -.012); return e
def daybed(x, y, rot, L=1.95, D=.95, quilt="kantha", wood=None):
    w_ = wood or TEAK(); e = empty("db", (x, y, 0)); e.rotation_euler = (0, 0, radians(rot))
    for sx in (-1, 1):
        for sy in (-1, 1): bar((sx * (L / 2 - .05), sy * (D / 2 - .05), 0), (sx * (L / 2 - .05), sy * (D / 2 - .05), .60 if 1 else .3), .055, .055, w_, e, .008)
        for z in (.27, .575): bar((sx * (L / 2 - .05), -D / 2 + .05, z), (sx * (L / 2 - .05), D / 2 - .05, z), .05, .035, w_, e)
        cane_panel(D - .14, .26, None, (sx * (L / 2 - .05), 0, .425), (pi / 2, 0, pi / 2), e)
    for sy in (-1, 1): bar((-L / 2 + .05, sy * (D / 2 - .05), .27), (L / 2 - .05, sy * (D / 2 - .05), .27), .09, .032, w_, e)
    soft("matt", (L - .15, D - .04, .19), cloth("sheet", "#e8e1d2"), (0, 0, .385), puff=.12, wr=.004, parent=e); q = drape("quilt", D + .02, L - .55, picture(quilt, I + quilt + ".jpg", .9, I + quilt + "_h.jpg", .7), (.17, 0, .493), 90, (.17, .2, .0, .0), .014, 3, parent=e)
    return e
def bolster(loc, L, r, m, rot=0, parent=None):
    o = lathe("bol", [(0, -L / 2 + .02), (r * .35, -L / 2 + .006), (r * .8, -L / 2 + .02), (r, -L / 2 + .07), (r * 1.02, 0), (r, L / 2 - .07), (r * .8, L / 2 - .02), (r * .35, L / 2 - .006), (0, L / 2 - .02)], m, 40, loc, "X", parent, (0, 0, radians(rot))); return o
def table(x, y, w, d, h, rot=0, m=None, leg=.05, inset=.08, drawer=False, z=0):
    m = m or TEAK(); e = empty("tb", (x, y, z)); e.rotation_euler = (0, 0, radians(rot)); B("top", (w, d, .032), (0, 0, h - .016), m, .006, parent=e, seg=3)
    for sx in (-1, 1):
        for sy in (-1, 1): bar((sx * (w / 2 - inset * .55), sy * (d / 2 - inset * .55), 0), (sx * (w / 2 - inset), sy * (d / 2 - inset), h - .03), leg, leg, m, e, .008)
        B("ap", (.022, d - inset * 2, .085), (sx * (w / 2 - inset), 0, h - .074), m, .003, parent=e)
    for sy in (-1, 1): B("ap", (w - inset * 2, .022, .085), (0, sy * (d / 2 - inset), h - .074), m, .003, parent=e)
    if drawer: B("dr", (.5, .012, .07), (w / 2 - .42, -d / 2 + inset - .014, h - .074), m, .003, parent=e); lathe("kn", [(0, .024), (.011, .02), (.012, .01), (.005, .003), (.01, 0)], BRASS(), 14, (w / 2 - .42, -d / 2 + inset - .02, h - .074), "Y", e, (pi, 0, 0))
    return e
def pendant(x, y, z, top, kind="cane", r=.22, w=45, col="#ffc489"):
    tube("cord", [(x, y, top), (x, y, z + r * .9)], .003, BLACK(), 6); lathe("cup", [(0, .05), (.02, .05), (.022, 0), (.02, -.02), (0, -.02)], BRASS(), 18, (x, y, z + r * .85))
    if kind == "cane":  # open basket of bamboo strips
        m = scan("bamb", "fine_grained_wood", .4, "#d9a865", 1, 1.05, (.4, .7), .1); n = 30
        for i in range(n):
            a = 2 * pi * i / n; tube("rib", [(x + cos(a) * q, y + sin(a) * q, z + zz) for q, zz in ((.03, r * .85), (r * .6, r * .62), (r * .95, r * .15), (r, -r * .3), (r * .8, -r * .72))], .0028, m, 5, 5)
        for q, zz in ((.045, r * .84), (r * .62, r * .6), (r * .96, r * .12), (r * 1.0, -r * .3), (r * .81, -r * .7)): tube("ring", [(x + cos(2 * pi * i / 40) * q, y + sin(2 * pi * i / 40) * q, z + zz) for i in range(40)], .005, m, 6, closed=True)
        lathe("bl", [(0, .05), (.02, .045), (.032, .015), (.03, -.015), (.017, -.034), (0, -.04)], glow(col, 28), 20, (x, y, z + r * .1))
    elif kind == "paper": lathe("pap", [(.05, r * .8), (r * .5, r * .68), (r * .86, r * .36), (r, 0), (r * .86, -r * .36), (r * .5, -r * .68), (.05, -r * .8)], glow(col, 1.15), 40, (x, y, z))
    elif kind == "brass": lathe("bd", [(.025, r * .8), (.05, r * .74), (r * .75, r * .2), (r, -r * .25), (r * .985, -r * .25), (r * .73, r * .18), (.045, r * .7)], BRASS(), 48, (x, y, z)); lathe("bl", [(0, .04), (.035, .02), (.04, -.01), (.02, -.04), (0, -.045)], glow(col, 30), 20, (x, y, z + r * .05))
    light("POINT", (x, y, z - r * .1), w, col, .05).visible_glossy = False
def palm(x, y, h=1.7, n=13, seed=1, pot=True, z=0, pr=.2):
    """an areca palm in a clay pot"""
    r = random.Random(seed); g = plain("frond", "#3f6b2a", .42, spec=.45); g.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0; st = plain("stem", "#8f9a3e", .5); z0 = z + (pr * 1.5 if pot else 0)
    if pot: lathe("pot", [(0, 0), (pr * .66, 0), (pr * .72, .02), (pr * .98, pr * 1.45), (pr * 1.12, pr * 1.47), (pr * 1.12, pr * 1.68), (pr * 1.0, pr * 1.68), (pr * .93, pr * 1.48), (0, pr * 1.45)], scan("terra", "clay_plaster", .5, "#c8693f", 1, .95, (.7, 1), .15), 44, (x, y, z))
    V_, F_ = [], []
    for i in range(n):
        a = 2 * pi * i / n * 2.4 + r.uniform(-.3, .3); L = h * r.uniform(.7, 1.05); lean = r.uniform(.25, .75) * (.5 + i / n * .6); C = [V((x + cos(a) * lean * L * t ** 1.7, y + sin(a) * lean * L * t ** 1.7, z0 + L * (t - .42 * lean * t ** 3)) ) for t in [k / 12 for k in range(13)]]; tube("st", C, .006, st, 6)
        for k in range(26):
            t = .3 + .7 * k / 25; q = t * 12; j = min(11, int(q)); p = C[j].lerp(C[j + 1], q - j); d = (C[j + 1] - C[j]).normalized(); side = d.cross(V((0, 0, 1))).normalized(); l = L * .3 * sin(pi * min(1, (t - .2) * 1.12)) ** .6 + .03
            for s in (-1, 1):
                q0 = d * .65 + side * s; q0.normalize(); w_ = .013; dr = r.uniform(.2, .55); b = len(V_); up = d.cross(side).normalized() * -1
                for m_ in range(5): e_ = m_ / 4; c = p + q0 * l * e_ + V((0, 0, -dr * l * e_ ** 2)) + V((0, 0, .1 * l * e_)); ww = w_ * sin(pi * (.12 + .88 * e_)) ** .7 if m_ < 4 else .0005; V_ += [tuple(c + d * ww), tuple(c - d * ww)]
                F_ += [(b + 2 * m_, b + 2 * m_ + 1, b + 2 * m_ + 3, b + 2 * m_ + 2) for m_ in range(4)]
    soup("fr", V_, F_, g, smooth=True)
def pitcher(x, y, z, h=.4, m=None):
    """a kolshi, the round water pot"""
    r = h * .42; return lathe("kol", [(0, 0), (r * .5, .005), (r * .86, h * .16), (r, h * .36), (r * .9, h * .56), (r * .5, h * .72), (r * .3, h * .79), (r * .32, h * .86), (r * .56, h * .98), (r * .6, h), (r * .52, h * .99), (r * .26, h * .86), (r * .24, h * .75), (0, h * .7)], m or scan("terra", "clay_plaster", .5, "#c8693f", 1, .95, (.7, 1), .15), 56, (x, y, z))
def bookrow(x, y, z, n, rot=0, seed=1, parent=None):
    e = empty("bk", (x, y, z), parent); e.rotation_euler = (0, 0, radians(rot)); r = random.Random(seed); q = 0; C = ["#7c2b22", "#e6dcc6", "#2b4258", "#c08a36", "#354a35", "#d8cbb0", "#1f1d1c", "#a8573a"]
    for i in range(n):
        t, h = r.uniform(.016, .042), r.uniform(.19, .27); c = r.randrange(8); m = plain(f"bk{c}", C[c], .75); pg = plain("pages", "#e9dfc8", .9); B("bc", (t, .16, h), (q + t / 2, 0, h / 2), m, .003, parent=e); B("bp", (t - .006, .155, h - .012), (q + t / 2, .0, h / 2), pg, 0, parent=e); q += t + .0015
def flatbooks(x, y, z, n=2, rot=0, seed=1):
    r = random.Random(seed); C = ["#7c2b22", "#e6dcc6", "#2b4258", "#c08a36", "#354a35", "#d8cbb0", "#1f1d1c", "#a8573a"]
    for i in range(n):
        t = r.uniform(.014, .03); c = r.randrange(8); e = empty("fb", (x, y, z)); e.rotation_euler = (0, 0, radians(rot + r.uniform(-14, 14))); B("bc", (.15, .215, t), (0, 0, t / 2), plain(f"bk{c}", C[c], .75), .002, parent=e); B("bp", (.146, .218, t - .005), (.003, 0, t / 2), plain("pages", "#e9dfc8", .9), 0, parent=e); z += t + .0005
def fan(x, y, h, drop=.5):
    """rod and motor are in the photo; the blades are drawn live so they can turn"""
    z = h - drop; tube("rod", [(x, y, h), (x, y, z)], .012, plain("fanw", "#e7e2d6", .35), 14); lathe("cn", [(.02, 0), (.06, -.07), (.065, -.08), (0, -.08)], MT["fanw"], 28, (x, y, h)); lathe("mot", [(0, .06), (.05, .055), (.1, .03), (.115, 0), (.1, -.03), (.04, -.05), (0, -.052)], MT["fanw"], 36, (x, y, z)); FANS.append([x, y, z - .02])

# ---------------------------------------------------------------- the things on the walls
def board(key, art, w, h, loc, rot, frame=None, emit=0, tilt=0, mount=.0, paper=None):
    """a picture people should be able to read. It is photographed again on its own, up close"""
    e = empty("bd", loc); e.rotation_euler = (radians(tilt), 0, radians(rot)); m = picture("b_" + art, paper or f"{W}/art/{art}.png", .8 if not emit else .3, emit=emit)
    soup("bdp", [(-w / 2, -mount, -h / 2), (w / 2, -mount, -h / 2), (w / 2, -mount, h / 2), (-w / 2, -mount, h / 2)], [(0, 1, 2, 3)], m, e, [(0, 0), (1, 0), (1, 1), (0, 1)])
    if frame:
        f, d = frame[1], frame[2]
        for s in (-1, 1): B("fr", (f, d, h + 2 * f), (s * (w + f) / 2, d / 2 - mount - .012, 0), frame[0], .003, parent=e); B("fr", (w + .002, d, f), (0, d / 2 - mount - .012, s * (h + f) / 2), frame[0], .003, parent=e)
    elif not emit: B("bk", (w + .004, .012, h + .004), (0, .0066 - mount, 0), plain("card", "#d8cfbd", .9), .001, parent=e)
    BOARDS.append([key, e, w, h, mount]); return e
def view(k, look, fov=None, move=.0): VIEWS[k] = [list(look), fov, move]
def slab(w, d, m, z=0, y=0, t=.1, x=0): return B("slab", (w, d, t), (x, y, z - t / 2 if z <= 0 else z + t / 2), m, 0)
def sun(az, el, power, col="#ffe2ba", size=.6): return light("SUN", (0, 0, 9), power, col, radians(size), (radians(90 - el), 0, radians(az)))
def portal(x, y, z, w, h, rot, power, col="#ffffff"):
    """soft daylight coming in at a window. rot 0 shines towards +y, 90 towards -x"""
    o = light("AREA", (x, y, z), power, col, w, (pi / 2, 0, radians(rot)), h); o.visible_camera = o.visible_glossy = False; return o
