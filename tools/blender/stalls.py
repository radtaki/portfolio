"""Makes the bazaar stalls planned in market.py. x runs along the wall, -y is towards the road, the pavement is at z = .16"""
from street import *
import market, time; from math import sqrt
Z = .165
def _var(n, cols, rough=.5): return [mat(f"{n}{i}", c, rough) for i, c in enumerate(cols)]
def blob(name, prof, cols, rough=.45, seg=9):
    """one small shape used hundreds of times"""
    k = "SRC_v_" + name; d = bpy.data.objects.get(k)
    if not d: d = lathe(k, prof, _var("v" + name, cols, rough)[0], seg); d.use_fake_user = True; d.hide_render = True; d.location = (0, 0, -90)
    ms = _var("v" + name, cols, rough); out = []
    for i, m in enumerate(ms):
        dn = f"v_{name}_{i}"; me = bpy.data.meshes.get(dn)
        if not me: me = d.data.copy(); me.name = dn; me.materials.clear(); me.materials.append(m)
        out.append(me)
    return out
def ball(r, sq=1.0, n=5): return [(0, -r * sq)] + [(r * sin(pi * i / n), -r * sq * cos(pi * i / n)) for i in range(1, n)] + [(0, r * sq)]
FRUIT = dict(mango=(ball(.045, 1.25), ["#e8a01e", "#d9b32a", "#c9762a"]), orange=(ball(.04), ["#e8791a", "#ea8b22", "#dd6a14"]), apple=(ball(.04, .92), ["#a81e22", "#bf3a26", "#8e1a1e"]), guava=(ball(.04, 1.1), ["#9fbf4a", "#b5c95e", "#89a93e"]), lychee=(ball(.02), ["#b3324a", "#c4485a"]), lime=(ball(.024, 1.15), ["#6f9c2c", "#89b03a"]),
             tomato=(ball(.034, .85), ["#c62f1f", "#d64a2a", "#b3261a"]), onion=(ball(.032, .95), ["#9c4a62", "#b06478", "#84384e"]), potato=(ball(.036, 1.2), ["#b08a5a", "#a07c4e", "#bd9a6a"]), brinjal=([(0, 0), (.02, .004), (.032, .04), (.03, .09), (.018, .15), (.012, .165), (0, .17)], ["#3c1c3e", "#4a2350"]), chilli=([(0, 0), (.006, .008), (.007, .04), (.003, .075), (0, .08)], ["#3f8a2a", "#549a34", "#c02a1c"]), carrot=([(0, 0), (.008, .02), (.018, .11), (.02, .14), (0, .15)], ["#e0701e", "#d9621a"]),
             gourd=([(0, 0), (.04, .01), (.06, .08), (.055, .2), (.035, .3), (.02, .34), (0, .35)], ["#8fb35a", "#a3c06a"]), cauli=(ball(.075, .7, 7), ["#ece6cf", "#e2dabc"]), pumpkin=(ball(.13, .7, 8), ["#c9762a", "#b5682a"]), puri=(ball(.026, .85), ["#d9a04a", "#c98a36", "#e2b05e"]), marigold=(ball(.022, .8, 3), ["#f08c12", "#f6b01e", "#e87410"]), rose=(ball(.02, .9, 3), ["#b0122c", "#c4203a", "#8f0f26"]), white=(ball(.014, 1, 3), ["#f4efe2", "#e9e4cf"]))
def item(kind, p, loc, r, rot=None, s=1.0):
    pr, co = FRUIT[kind]; ms = blob(kind, pr, co, .35 if kind in ("tomato", "apple", "brinjal", "lime", "chilli") else .6, 10 if kind in ("pumpkin", "cauli", "gourd") else 5 if kind == "chilli" else 6); o = bpy.data.objects.new("it", r.choice(ms)); link(o, p, smooth=False); o.location = loc; o.rotation_euler = rot or (r.uniform(-.7, .7), r.uniform(-.7, .7), r.uniform(0, 6.3)); q = s * r.uniform(.88, 1.12); o.scale = (q, q, q); return o
def heap(kind, p, x, y, z, R, H, r, d=None, sq=1.0):
    """a mound: only what shows is made"""
    size = d or FRUIT[kind][0][len(FRUIT[kind][0]) // 2][0] * 2.05; long = kind in ("brinjal", "chilli", "carrot", "gourd"); rings = max(2, int(R / size) + 1)
    solid_ = lathe("mound", [(R * .97, -.01), (R * .8, H * .22), (R * .45, H * .66), (0, H * .86)], _var("v" + kind, FRUIT[kind][1], .6)[0], 14, (x, y, z), parent=p); solid_.scale = (1, sq, 1)
    for k in range(rings + 1):
        t = k / rings; rr = R * t; n = max(1, round(2 * pi * rr / size)); zz = z + H * (1 - t ** 1.7)
        for i in range(n): a = 2 * pi * (i + .5 * (k % 2)) / n + r.uniform(-.1, .1); item(kind, p, (x + rr * cos(a), y + rr * sq * sin(a), zz + r.uniform(-.004, .004)), r, (pi / 2 + r.uniform(-.3, .3), r.uniform(-.3, .3), r.uniform(0, 6.3)) if long else None)
def pyramid(kind, p, x, y, z, nx, ny, r):
    d = FRUIT[kind][0][len(FRUIT[kind][0]) // 2][0] * 2.0
    for l in range(min(nx, ny)):
        for i in range(nx - l):
            for j in range(ny - l):
                if 0 < i < nx - l - 1 and 0 < j < ny - l - 1 and l < min(nx, ny) - 1: continue
                item(kind, p, (x + (i - (nx - l - 1) / 2) * d, y + (j - (ny - l - 1) / 2) * d, z + d / 2 + l * d * .74), r)
def basket(p, x, y, z, R, h=.16): m = mat("cane2", tex="hessian" if 0 else "oak_wood_planks", tint="#c79a58", scale=6); lathe("bask", [(0, 0), (R * .72, 0), (R * .9, h * .5), (R, h), (R * 1.05, h + .012), (R * .97, h + .008), (R * .86, h * .5), (R * .7, .02), (0, .02)], m, 22, (x, y, z), parent=p); [tube("bw", [(R * k * cos(a * pi / 8), R * k * sin(a * pi / 8), 0) for a in range(16)], .008, m, 5, closed=True, parent=empty("br", (x, y, z + zz), p)) for k, zz in ((1.03, h), (.93, h * .55))]
def sack(p, x, y, z, R, h, r): m = mat("jute", tex="denim_fabric", tint="#b89a6a", scale=2.5); lathe("sack", [(0, 0), (R * .9, 0), (R * 1.06, h * .25), (R, h * .7), (R * .93, h * .9), (R * 1.08, h * .93), (R * 1.1, h), (R * .98, h * 1.03), (R * .9, h * .95), (0, h * .9)], m, 18, (x, y, z), parent=p)
TARP = [("#1d5fa8", "#efe9da"), ("#d9601e", "#f2c12e"), ("#1f7a4d", "#efe9da"), ("#b3203c", "#f3e2c0"), ("#2a6f8f", "#2a6f8f"), ("#c98a1e", "#8a2a1e")]
def tarp(p, w, y0, y1, z0, z1, k, r, posts=True):
    """sheet tied to bamboo, sagging between the poles"""
    a, b = TARP[k % len(TARP)]; ma, mb = mat(f"cloth_t{k % len(TARP)}a", a, .7), mat(f"cloth_t{k % len(TARP)}b", b, .7); n = 8; f1 = r.random() * 6
    o = grid("tarp", lambda u, v: (w * (u - .5) * (1 + .02 * sin(v * 9)), y0 + (y1 - y0) * v, z0 + (z1 - z0) * v - .13 * sin(pi * u) * sin(pi * v) - .03 * sin(u * 14 + f1) * sin(pi * v) + .012 * sin(u * 40 + v * 9)), 40, 14, ma, p)
    if a != b: o.data.materials.append(mb); [setattr(q, "material_index", int((q.center.x / w + .5) * n) % 2) for q in o.data.polygons]
    solid(o, .004); fr = grid("tarpf", lambda u, v: (w * (u - .5), y1 - .012 * sin(u * 30), z1 - v * (.12 + .02 * sin(u * 50))), 60, 2, mb, p); solid(fr, .003); bm_ = mat("bamboo", tex="oak_wood_planks", tint="#d9b36a", scale=1.2)
    if posts:
        for s in (-1, 1):
            x = s * (w / 2 - .06)
            for y, z in ((y0, z0), (y1, z1)): tube("bam", [(x, y, Z), (x + s * .01, y, z * .5), (x, y, z + .06)], lambda t: .024 - .005 * t, bm_, 8, 3, parent=p)
            tube("bamt", [(x, y0, z0 + .02), (x, y1, z1 + .02)], .016, bm_, 7, parent=p); tube("rope", [(x, y1, z1), (x + s * .05, y1 - .05, z1 - .3)], .004, K("wire"), 4, parent=p)
def bulb(p, x, y, z, w=42): tube("w", [(x, y, z + .5), (x + .02, y, z + .25), (x, y, z + .08)], .005, K("wire"), 5, 3, parent=p); lathe("bulbd", [(0, .1), (.02, .08), (.034, .02), (.03, -.02), (0, -.04)], K("warm"), 12, (x, y, z), parent=p); lamp(p, (x, y, z - .07), w, "#ffbe78", .08)
def tag(p, x, y, z): box("tag", (.085, .004, .055), (x, y, z), K("white"), 0, rot=(-.35, 0, 0), parent=p); box("tagw", (.05, .002, .018), (x, y - .004, z), K("dark"), 0, rot=(-.35, 0, 0), parent=p); tube("tags", [(x, y + .01, z - .09), (x, y + .003, z)], .003, K("wood"), 4, parent=p)
def scale_(p, x, y, z):  # hand balance hanging from the frame
    tube("bar", [(x - .22, y, z), (x, y, z + .02), (x + .22, y, z)], .007, K("iron"), 6, 3, parent=p); tube("w", [(x, y, z + .02), (x, y, z + .4)], .003, K("wire"), 4, parent=p)
    for s in (-1, 1): lathe("pan", [(0, 0), (.08, .008), (.11, .035), (.113, .035), (.082, .004), (0, -.004)], K("alu"), 18, (x + s * .22, y, z - .34 - .03 * s), parent=p); [tube("w", [(x + s * .22, y, z), (x + s * .22 + .1 * cos(a), y + .1 * sin(a), z - .31 - .03 * s)], .002, K("wire"), 3, parent=p) for a in (0, 2.1, 4.2)]
def wheel(p, x, y, z, R=.33):
    tube("tyre", [(x + R * cos(a * pi / 14), y, z + R * sin(a * pi / 14)) for a in range(28)], .017, K("dark"), 7, closed=True, parent=p); tube("rim", [(x + (R - .022) * cos(a * pi / 14), y, z + (R - .022) * sin(a * pi / 14)) for a in range(28)], .009, K("alu"), 6, closed=True, parent=p)
    for i in range(18): a = i * pi / 9; tube("sp", [(x + .03 * cos(a + .3), y + .02 * (-1) ** i, z + .03 * sin(a + .3)), (x + (R - .03) * cos(a), y, z + (R - .03) * sin(a))], .0017, K("alu"), 3, parent=p, caps=False)
    lathe("hub", [(0, -.05), (.026, -.05), (.026, .05), (0, .05)], K("iron"), 10, (x, y, z), "Y", parent=p)
def cart(p, w, d, y, z, paint, r):
    wd = mat(f"cart_{paint}", tex="brown_planks_09", tint=paint, scale=1.1); w2 = K("wood")
    for i in range(6): box("bed", (w, d / 6 - .008, .03), (0, y - d / 2 + d / 12 + i * d / 6, z), w2, .005, 1, parent=p)
    for s in (-1, 1): box("rail", (w + .06, .035, .13), (0, y + s * (d / 2 + .01), z + .03), wd, .01, 2, parent=p); box("railx", (.035, d + .05, .13), (s * (w / 2 + .01), y, z + .03), wd, .01, 2, parent=p)
    for x in (-w / 2 + .1, w / 2 - .1): [box("leg", (.05, .05, z - Z), (x, y + s * (d / 2 - .06), (z + Z) / 2), w2, .008, 1, parent=p) for s in (-1, 1)]
    for s in (-1, 1): box("br", (w - .2, .03, .06), (0, y + s * (d / 2 - .06), z - .2), w2, .006, 1, parent=p); wheel(p, -w * .22, y + s * (d / 2 - .02), Z + .33) if s < 0 else wheel(p, -w * .22, y + s * (d / 2 - .02), Z + .33)
def umbrella(p, x, y, z, R, k):
    cs = [mat(f"cloth_u{k % 4}{i}", c, .7) for i, c in enumerate([("#c9184a", "#f3e2c0"), ("#1d5fa8", "#f2c12e"), ("#1f7a4d", "#efe9da"), ("#e2571e", "#1c7fa6")][k % 4])]; n = 8
    o = grid("umb", lambda u, v: ((x + R * v * cos(2 * pi * u) * (1 - .05 * sin(n * pi * u) ** 2)), (y + R * v * sin(2 * pi * u) * (1 - .05 * sin(n * pi * u) ** 2)), z - .42 * R * v ** 1.7 + .03 * R * sin(n * pi * u) ** 2 * v), n * 6, 8, cs[0], p, closed_u=False); o.data.materials.append(cs[1]); [setattr(q, "material_index", int(((atan2(q.center.y - y, q.center.x - x) / (2 * pi)) % 1) * n) % 2) for q in o.data.polygons]; solid(o, .004)
    tube("ump", [(x, y, Z), (x, y, z + .08)], .018, K("alu"), 8, parent=p); [tube("rib", [(x, y, z - .02), (x + R * .97 * cos(a), y + R * .97 * sin(a), z - .4 * R)], .004, K("iron"), 4, parent=p, caps=False) for a in [2 * pi * i / n for i in range(n)]]; lathe("umb0", [(0, 0), (.12, 0), (.14, .05), (0, .16)], K("conc"), 12, (x, y, Z), parent=p)
def veg(p, r, k):
    tarp(p, 2.7, -.12, -1.42, 2.35, 2.08, k, r); m = K("wood"); box("lm", (2.35, .5, .05), (0, -1.12, Z + .19), m, .012, 1, parent=p); [box("leg", (.05, .44, .18), (x, -1.12, Z + .09), m, .008, 1, parent=p) for x in (-1.05, 0, 1.05)]
    ks = ["tomato", "onion", "potato", "brinjal", "chilli", "carrot", "lime"]; r.shuffle(ks)
    for i in range(5): R = .20; basket(p, -.92 + i * .46, -1.13, Z + .215, R, .11); heap(ks[i], p, -.92 + i * .46, -1.13, Z + .30, R * .92, .11, r); tag(p, -.92 + i * .46, -1.32, Z + .44)
    for i, x in enumerate((-1.05, -.62, .66)): sack(p, x, -.62, Z, .19, .34, r); heap(["potato", "onion", "potato"][i], p, x, -.62, Z + .32, .17, .07, r)
    for i in range(5): item("gourd", p, (1.0 + r.uniform(-.1, .1), -.62 + .07 * i, Z + .05 + .035 * (i % 2)), r, (pi / 2, 0, 1.3 + r.uniform(-.2, .2)))
    for i in range(4): item("cauli", p, (-1.12 + .0 * i, -.3 + i * -.02, Z + .06 + i * .0), r) if i < 1 else item("pumpkin", p, (1.12 - .27 * (i - 1), -.30, Z + .09), r)
    scale_(p, .42, -.95, 1.65); bulb(p, 0, -.75, 1.95); lathe("piri", [(0, 0), (.17, 0), (.17, .04), (0, .04)], m, 14, (0, -.36, Z), parent=p)
def fruit(p, r, k):
    y = -.98; z = .88 + Z - .1; cart(p, 1.85, .82, y, z, ["#2a6f8f", "#1f7a4d", "#b3203c"][k % 3], r); ks = ["mango", "orange", "apple", "guava"]; r.shuffle(ks); tray = mat("cloth_leafy", "#2f5a2e", .8); box("lm", (1.8, .78, .012), (0, y, z + .022), tray, 0, parent=p)
    for i, x in enumerate((-.66, -.22, .22, .66)): pyramid(ks[i], p, x, y - .12, z + .03, 5, 6, r); tag(p, x, y - .4, z + .17)
    for x in (-.5, .05, .55): basket(p, x, y + .27, z + .03, .15, .07); heap(["lychee", "lime", "lychee"][int(x * 2) % 3], p, x, y + .27, z + .09, .135, .06, r)
    umbrella(p, .55 * (1 if k % 2 else -1), -.72, 2.42, 1.08, k); bulb(p, .1, -.8, 1.85)
def fuchka(p, r, k):
    y = -.98; z = .92; cart(p, 1.5, .74, y, z, ["#b3203c", "#e0a11e", "#6b2a7a"][k % 3], r); g = K("glass")
    for x in (-.7, .1): [tube("fr", [(x, y + s * .3, z + .02), (x, y + s * .3, z + .62)], .012, K("redi"), 6, parent=p) for s in (-1, 1)]
    for zz in (.03, .33, .62): [tube("fr", [(-.7, y + s * .3, z + zz), (.1, y + s * .3, z + zz)], .012, K("redi"), 6, parent=p) for s in (-1, 1)]; [tube("fr", [(x, y - .3, z + zz), (x, y + .3, z + zz)], .012, K("redi"), 6, parent=p) for x in (-.7, .1)]
    for s in (-1,): o = box("glass", (.78, .005, .57), (-.3, y + s * .3, z + .32), g, 0, parent=p); o.visible_shadow = False
    for zz, h in ((.05, .20), (.36, .20)): 
        for i in range(3): heap("puri", p, -.55 + i * .25, y, z + zz, .135, h * .8, r, sq=1.7)
    lathe("pot", [(0, 0), (.13, 0), (.17, .06), (.165, .2), (.18, .22), (.155, .21), (.15, .16), (0, .15)], K("alu"), 22, (.36, y + .12, z + .03), parent=p); lathe("pot", [(0, 0), (.09, 0), (.11, .05), (.115, .15), (.1, .14), (0, .11)], K("alu"), 18, (.6, y - .1, z + .03), parent=p); heap("chilli", p, .60, y - .1, z + .13, .08, .03, r); heap("potato", p, .36, y + .12, z + .18, .13, .05, r)
    for i in range(7): lathe("plate", [(0, 0), (.05, 0), (.085, .012), (.082, .014), (0, .004)], K("white"), 16, (.33, y - .22, z + .03 + i * .009), parent=p)
    tarp(p, 1.75, -.42, -1.45, 2.3, 2.16, k + 1, r, True); bulb(p, .3, -.9, 1.95); prop("plastic_monobloc_chair_01", (1.15, -.9, Z), 200 + 30 * k, parent=p, height=.82) if k % 2 else None; lathe("bucket", [(0, 0), (.12, 0), (.155, .28), (.165, .285), (.15, .28), (.115, .02), (0, .02)], K("bluei"), 18, (-.95, -.75, Z), parent=p)
def flowers(p, r, k):
    m = K("wood"); tarp(p, 2.0, -.12, -1.38, 2.32, 2.12, k + 2, r)
    for j, (yy, zz) in enumerate(((-1.18, .12), (-.92, .34))):
        box("lm", (1.8, .27, .035), (0, yy, Z + zz), m, .008, 1, parent=p); [box("leg", (.04, .24, zz), (x, yy, Z + zz / 2), m, .006, 1, parent=p) for x in (-.8, .8)]
        for i in range(6):
            x = -.74 + i * .295; kind = ["rose", "marigold", "white", "rose", "white", "marigold"][(i + j * 2 + k) % 6]; lathe("bkt", [(0, 0), (.075, 0), (.1, .2), (.106, .205), (.095, .2), (0, .17)], K(["bluei", "greeni", "redi", "alu"][(i + j) % 4]), 14, (x, yy, Z + zz + .02), parent=p)
            for a in range(15): an, rr = a * 2.4, .028 * sqrt(a); h = .36 + r.uniform(-.05, .06) - rr * .7; item(kind, p, (x + rr * 1.2 * cos(an), yy + rr * 1.2 * sin(an), Z + zz + h), r, s=1.2); tube("stem", [(x + rr * .4 * cos(an), yy + rr * .4 * sin(an), Z + zz + .15), (x + rr * 1.2 * cos(an), yy + rr * 1.2 * sin(an), Z + zz + h - .015)], .003, K("leaf"), 3, parent=p, caps=False)
    for i in range(11):  # garlands on a rope
        x = -.82 + i * .164; L = .42 + .12 * ((i * 7) % 3); kind = ["marigold", "marigold", "white", "rose"][(i + k) % 4]; n = int(L / .034); [item(kind, p, (x + s * .022, -1.33, 2.02 - q * .034 * (1.4 if kind == "white" else 1) * .9), r) for q in range(n) for s in (-1, 1)]
    tube("rope", [(-.95, -1.33, 2.06), (0, -1.33, 2.03), (.95, -1.33, 2.06)], .005, K("wire"), 4, 5, parent=p); bulb(p, 0, -.6, 1.95)
def saree_art():
    f = f"{W}/tex/saree_diff.jpg"
    if not os.path.exists(f):
        from PIL import Image, ImageDraw; im = Image.new("RGB", (1024, 1024)); d = ImageDraw.Draw(im); C_ = [("#a3152f", "#e8b53a"), ("#0f5f6a", "#f0c95a"), ("#d98a1e", "#8a1e2a"), ("#4a1f5e", "#e8b53a"), ("#1e6b3a", "#f3e2c0"), ("#c22f6e", "#f7d774"), ("#efe6d0", "#b3203c"), ("#143a6a", "#d9dbe2")]
        for i, (a, b) in enumerate(C_):
            x = i * 128; d.rectangle((x, 0, x + 127, 1023), fill=a); d.rectangle((x, 0, x + 127, 90), fill=b); d.rectangle((x, 12, x + 127, 20), fill=a); d.rectangle((x, 72, x + 127, 78), fill=a); [d.polygon([(x + 16 * q, 66), (x + 16 * q + 8, 28), (x + 16 * q + 16, 66)], fill=a) for q in range(8)]
            for yy in range(130, 1010, 44): [d.ellipse((x + q + (22 if (yy // 44) % 2 else 0) - 5, yy - 5, x + q + (22 if (yy // 44) % 2 else 0) + 5, yy + 5), fill=b) for q in range(12, 128, 44)]
        im.save(f, quality=93)
    return f
def saree_mat():
    m = bpy.data.materials.get("cloth_saree")
    if not m: m = mat("cloth_saree", "#ffffff", .7, art=saree_art())
    return m
def cloth(p, r, k):
    m = saree_mat(); tarp(p, 2.6, -.1, -1.4, 2.42, 2.24, k + 3, r)
    for yy, zz in ((-1.28, 2.0), (-.42, 2.1)):
        tube("rod", [(-1.2, yy, zz), (1.2, yy, zz)], .014, mat("bamboo", tex="oak_wood_planks", tint="#d9b36a", scale=1.2), 8, parent=p); x = -1.12
        while x < 1.0:
            if yy < -1 and -.62 < x < .3: x = .3; continue  # leave a gap to look in
            w = r.uniform(.17, .24); c = r.randrange(8); L = r.uniform(.95, 1.3) if yy > -1 else r.uniform(.8, 1.05); f0 = r.random() * 6; x0 = x
            o = grid("saree", lambda u, v: (x0 + w * (1 - u) + .01 * sin(v * 5 + f0), yy + (.03 * sin(u * 17 + f0) * (.3 + v * .7)) - .02 * sin(pi * v), zz + .012 - L * v), 14, 12, m, p); uv = o.data.uv_layers[0].data
            for q in uv: q.uv = ((c + .06 + .88 * (q.uv[0] % 1.0001)) / 8, q.uv[1])
            x += w + .015
    box("lm", (2.1, .5, .05), (0, -.85, Z + .62), K("wood"), .01, 1, parent=p); [box("leg", (.05, .44, .6), (x, -.85, Z + .31), K("wood"), .008, 1, parent=p) for x in (-.95, .95)]
    for i in range(7):
        n = r.randrange(5, 9)
        for q in range(n): o = box("fold", (.25, .36, .032), (-.88 + i * .29 + r.uniform(-.008, .008), -.85 + r.uniform(-.01, .01), Z + .665 + q * .034), m, .01, 1, parent=p); c = r.randrange(8); [setattr(e, "uv", ((c + .08 + .84 * (e.uv[0] % 1.0001)) / 8, e.uv[1] * .3)) for e in o.data.uv_layers[0].data]
    bulb(p, .1, -.9, 2.0)
def fish(p, r, k):
    m = K("wood"); y = -1.0; ice = mat("ice", "#cfe0e6", .25); sil = [mat("fishA", "#9aa6ad", .22, .35), mat("fishB", "#7c8a86", .25, .3), mat("fishC", "#b58a76", .3, .2)]; box("lm", (1.9, .72, .05), (0, y, Z + .52), m, .012, 1, rot=(.16, 0, 0), parent=p); [box("leg", (.06, .06, .52), (x, y + s * .28, Z + .25 + .04 * s), m, .008, 1, parent=p) for x in (-.85, .85) for s in (-1, 1)]; o = box("lm", (1.8, .64, .05), (0, y, Z + .565), ice, .02, 2, rot=(.16, 0, 0), parent=p)
    src = bpy.data.meshes.get("v_fish")
    if not src: q = tube("SRC_fish", [(0, 0, 0), (.05, .004, 0), (.13, .008, 0), (.22, .004, 0), (.29, 0, 0), (.36, -.002, 0)], lambda t: .006 + .046 * sin(pi * min(1, t * 1.12)) ** .8, sil[0], 9, 2); q.data.name = "v_fish"; q.scale = (1, .5, 1); src = q.data; q.location = (0, 0, -90); src.use_fake_user = True
    for i in range(4):
        for j in range(6): 
            mi = (i + k) % 3; dn = f"v_fish{mi}"; me = bpy.data.meshes.get(dn)
            if not me: me = src.copy(); me.name = dn; me.materials.clear(); me.materials.append(sil[mi])
            o = bpy.data.objects.new("it", me); link(o, p, smooth=False); s = r.uniform(.8, 1.15); o.scale = (s, s, s * .55); yy = -.22 + j * .085; o.location = (-.85 + i * .45, y + yy, Z + .605 + yy * .16 + (.012 if j % 2 else 0)); o.rotation_euler = (.16 + pi / 2 * 0, 0, r.uniform(-.12, .12))
    basket(p, .75, -.42, Z, .2, .16); heap("lime", p, .75, -.42, Z + .13, .18, .07, r); tarp(p, 2.15, -.12, -1.42, 2.36, 2.12, k + 4, r); scale_(p, -.5, -.9, 1.66); bulb(p, .2, -.9, 1.95)
def tong(p, r, k):
    """a little tea stall: counter, biscuit jars, kettle on the stove, bench at the kerb"""
    wd = K("wood"); gl = mat("jarglass", "#dfeae4", .06, alpha=.28); bis = _var("vbis", ["#c98f4a", "#b5722e", "#dfb877"], .7); tarp(p, 2.5, -.08, -1.46, 2.4, 2.14, k + 5, r)
    box("lm", (1.9, .46, .05), (.0, -.92, Z + .82), wd, .012, 2, parent=p); box("lm", (1.86, .03, .8), (0, -1.12, Z + .41), mat("cart_#2a6f8f", tex="brown_planks_09", tint="#2a6f8f", scale=1.1), .006, 1, parent=p); [box("lm", (.03, .42, .8), (s * .92, -.92, Z + .41), wd, .006, 1, parent=p) for s in (-1, 1)]
    for i in range(5):
        x = -.82 + i * .185; h = .22; lathe("jar", [(0, 0), (.07, 0), (.075, .02), (.075, h * .8), (.055, h * .92), (.057, h)], gl, 14, (x, -.98, Z + .845), parent=p); lathe("lid", [(0, .02), (.05, .02), (.062, 0), (.062, -.02), (0, -.02)], K(["redi", "bluei", "greeni", "alu", "redi"][i]), 14, (x, -.98, Z + .845 + h + .012), parent=p); [lathe("bis", [(0, 0), (.028, 0), (.028, .008), (0, .008)], bis[(i + q) % 3], 8, (x + .034 * cos(q * 2.2), -.98 + .034 * sin(q * 2.2), Z + .85 + .009 * q), parent=p) for q in range(17)]
    lathe("stove", [(0, 0), (.15, 0), (.16, .1), (.13, .14), (0, .14)], K("iron"), 18, (.5, -.86, Z + .845), parent=p); prop("metal_jug", (.5, -.86, Z + .985), 30, parent=p, height=.25)
    for i in range(6): 
        x, y = .72 + (i % 3) * .075, -1.04 + (i // 3) * .08; lathe("tg", [(.026, 0), (.028, .004), (.034, .085), (.031, .085)], gl, 12, (x, y, Z + .846), parent=p); lathe("tea", [(0, .003), (.026, .004), (.031, .064), (0, .064)], mat("tea", "#a5571d", .15), 10, (x, y, Z + .846), parent=p)
    for i in range(7): tube("w", [(-.9 + i * .24, -1.4, 2.06), (-.9 + i * .24, -1.4, 1.98)], .002, K("wire"), 3, parent=p); [packet(p, .12, .035, .15, (-.9 + i * .24, -1.4, 1.9 - q * .165), (i * 3 + q * 5 + k) % 16, .012) for q in range(2 + i % 2)]
    bulb(p, .1, -.8, 1.95, 55)
    y = -1.75; box("bench", (1.9, .27, .04), (-.1, y, .50), wd, .012, 2, parent=p); [box("benchl", (.05, .24, .48), (x, y, .24), wd, .008, 1, parent=p) for x in (-.95, .75)]
def stall(s, side, kind, i): p = place("stall", s, side * PW); globals()[kind](p, random.Random(500 + i), i)
if __name__ == "__main__":
    import sys; sc = reset(); T = time.time()
    for i, k in enumerate(sys.argv[1:]): p = empty("p", (i * 3.4, 0, 0)); globals()[k](p, random.Random(500 + i), i); print("##", k, round(time.time() - T, 1), flush=True)
    n = len(sys.argv) - 1; box("lm", (60, 1.6, .16), (0, -.7, .08), K("pave"), 0); box("lm", (60, 9, .02), (0, -6, -.0), K("road"), 0); box("lm", (60, .1, 5), (0, .05, 2.5), wallm(1), 0); world("kloofendal_48d_partly_cloudy_puresky", 1.2); light("SUN", (0, 0, 9), 4, "#ffdcae", .01, (radians(48), 0, radians(-35)))
    print("## tris", sum(len(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.loop_triangles) if 0 else sum(len(q.vertices) - 2 for q in o.data.polygons) for o in bpy.data.objects if o.type == "MESH" and not o.hide_render)); cx_ = (n - 1) * 1.7
    shot(W + "/int/st_" + sys.argv[1] + ".jpg", (cx_ - .8, -5.2, 1.75), (cx_, -.8, 1.0), 74 if n > 2 else 55, 1000, 560, 16)
