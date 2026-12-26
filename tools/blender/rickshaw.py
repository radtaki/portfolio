"""The rickshaw, at real size. Faces +Y, stands on z=0, back axle at y=0."""
from lib import *
A = lambda n: f"{W}/art/{n}.png"
R = .355

def skin(name, pic, tint=None, scale=1, coat=0, metal=0, bump=1.0):
    """painted surface with its own bump and shine pictures (made by rickshaw_art.cjs)"""
    m = mat(name, rough=.35, metal=metal, coat=coat); n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]; mp = next(x for x in n if x.type == "MAPPING"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    def T(s, data):
        t = n.new("ShaderNodeTexImage"); t.image = img(f"{W}/art/rk_{pic}{s}.png", data); l.new(mp.outputs[0], t.inputs[0]); return t
    c = T("", False)
    if tint: x = n.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = 1; l.new(c.outputs[0], x.inputs[6]); x.inputs[7].default_value = srgb(tint); l.new(x.outputs[2], b.inputs["Base Color"])
    else: l.new(c.outputs[0], b.inputs["Base Color"])
    nm = n.new("ShaderNodeNormalMap"); nm.uv_map = "UVMap"; nm.inputs[0].default_value = bump; l.new(T("_n", True).outputs[0], nm.inputs[1]); l.new(nm.outputs[0], b.inputs["Normal"])
    q = n.new("ShaderNodeSeparateColor"); l.new(T("_rm", True).outputs[0], q.inputs[0]); l.new(q.outputs[1], b.inputs["Roughness"]); l.new(q.outputs[2], b.inputs["Metallic"]); return m

def materials():
    en = lambda n, c: skin("paint_" + n, "enamel", c, 1.5, .5)
    return dict(
        rubber=skin("rubber", "tyre", "#33302d", 2), chrome=skin("chrome", "tin", "#e2e4e4", 1.5, metal=1), steel=skin("steel", "tin", "#8b8d8e", 2, metal=1), tin=skin("tin", "tin", "#ccd0d2", 1.2, metal=1),
        green=en("green", "#0b6e47"), red=en("red", "#c0161a"), yellow=en("yellow", "#f0ae12"), pink=en("pink", "#cf1a62"), blue=en("blue", "#0d62a0"), black=en("black", "#1a1b1d"),
        brass=skin("brass", "tin", "#e0ac4c", 2, metal=1), seat=mat("rexine", "#b3121d", .36, tex="leather_red_02", scale=3, tint=False, bump=.5),
        flap=skin("flap", "flap"), canopy=skin("canopy", "canopy"), rear=skin("rear", "rear", coat=.4), plate=skin("plate", "plate", coat=.6), side=skin("side", "side", coat=.4), apron=skin("apron", "apron", coat=.4), strip=skin("strip", "strip", coat=.4), spade=skin("spade", "spade", coat=.4), lining=skin("lining", "lining"),
        glass=mat("lampglass", "#ffb765", .2, emit="#ff9a3c", power=6), chain=mat("chain", "#4b433b", .5, 1), reflector=mat("reflector", "#c3080c", .12, coat=1),
        white=mat("cotton", "#efe9dc", .85), cyan=mat("plastic_cyan", "#12a5bb", .35), orange=mat("plastic_orange", "#ee5a12", .35), gold=mat("goldthread", "#d9a636", .42, .7))

def wheel(name, loc, M, root, deco):
    g = empty(name, loc, root)
    N = 56
    tyre = [(R - .02 + .019 * cos(a), .019 * sin(a)) for a in [2 * pi * i / 14 for i in range(15)]]
    lathe(name + "_tyre", tyre, M["rubber"], N, axis="X", parent=g)
    # tread
    tr = [(R - .001 + .0016 * cos(a), .009 + .002 * sin(a)) for a in [2 * pi * i / 6 for i in range(7)]]
    for s in (-1.1, 0, 1.1): lathe(name + "_tr", [(r, z - .009 + s * .008) for r, z in tr], M["rubber"], N, axis="X", parent=g)
    rim = [(R - .034, -.016), (R - .031, -.018), (R - .028, -.014), (R - .040, -.010), (R - .046, 0), (R - .040, .010), (R - .028, .014), (R - .031, .018), (R - .034, .016), (R - .044, .009), (R - .052, 0), (R - .044, -.009), (R - .034, -.016)]
    lathe(name + "_rim", rim, M["chrome"], N, axis="X", parent=g)
    lathe(name + "_hub", [(0, -.055), (.014, -.055), (.016, -.045), (.030, -.042), (.031, -.036), (.017, -.032), (.015, 0), (.017, .032), (.031, .036), (.030, .042), (.016, .045), (.014, .055), (0, .055)], M["chrome"], 24, axis="X", parent=g)
    vs = 36
    for i in range(vs):
        a = 2 * pi * i / vs; s = 1 if i % 2 else -1; q = a + (1 if i % 4 < 2 else -1) * .55
        tube(name + "_sp", [(s * .039, .027 * cos(q), .027 * sin(q)), (0, (R - .049) * cos(a), (R - .049) * sin(a))], .0013, M["chrome"], 5, parent=g, caps=False)
    if deco:  # painted hub shells
        for q in (-1, 1): lathe(name + "_cap", [(.012, 0), (.03, .002), (.032, .012), (.026, .03), (.02, .042), (.0, .044)], M["red"], 20, (q * .036, 0, 0), parent=g, rot=(0, q * pi / 2, 0))
    return g

def build():
    M = materials(); root = empty("rickshaw")
    wheel("wheel_L", (-.52, 0, R), M, root, True); wheel("wheel_R", (.52, 0, R), M, root, True)
    # --- steering part turns with the front wheel
    st = empty("steer", (0, 1.50, R), root); wheel("wheel_F", (0, 0, 0), M, st, False)
    H = lambda x, y, z: (x, y - 1.50, z - R)
    for s in (-1, 1):
        tube("fork", [H(s * .045, 1.50, R), H(s * .045, 1.45, .52), H(s * .042, 1.372, .74), H(s * .02, 1.36, .775)], lambda t: .009 + .004 * t, M["chrome"], 10, 6, parent=st)
        lathe("nut", [(0, -.012), (.013, -.012), (.013, .012), (0, .012)], M["steel"], 6, H(s * .058, 1.5, R), "X", st)
    tube("steerer", [H(0, 1.365, .755), H(0, 1.315, .93), H(0, 1.30, 1.0)], .0145, M["chrome"], 14, parent=st)
    bar = [(-.30, 1.02, .965), (-.27, 1.12, .985), (-.21, 1.24, 1.0), (-.10, 1.33, 1.005), (0, 1.345, 1.0), (.10, 1.33, 1.005), (.21, 1.24, 1.0), (.27, 1.12, .985), (.30, 1.02, .965)]
    tube("bar", [H(*p) for p in bar], .011, M["chrome"], 12, 8, parent=st)
    for s in (-1, 1):
        tube("grip", [H(s * .302, 1.012, .963), H(s * .29, 1.055, .973), H(s * .275, 1.10, .982)], lambda t: .0165 + .0014 * sin(t * 60), M["red"], 14, 10, parent=st)
        tube("lever", [H(s * .262, 1.135, .975), H(s * .275, 1.09, .95), H(s * .295, 1.03, .94)], .005, M["chrome"], 8, 6, parent=st)
        # ribbons from the grips
        for k, c in enumerate(("pink", "yellow", "cyan", "green", "orange")):
            a = (k - 2) * .3; L = .15 + .03 * ((k * 7) % 3)
            grid("ribbon", lambda u, v, a=a, L=L, s=s: H(s * (.304 + .045 * sin(a) * u) + (v - .5) * .009, 1.006 - .035 * u * cos(a) + .008 * sin(u * 9 + k), .962 - L * u ** 1.3), 12, 1, M[c], st)
    # bell
    lathe("bell", [(0, .032), (.012, .031), (.022, .026), (.029, .016), (.031, .004), (.032, 0), (.029, 0), (.0, .006)], M["brass"], 28, H(.09, 1.325, 1.022), parent=st)
    lathe("bellcap", [(0, .040), (.004, .040), (.005, .034), (.005, .03)], M["chrome"], 12, H(.09, 1.325, 1.022), parent=st)
    # front mudguard
    def guard(name, x, y, z, a0, a1, w, m, parent, crown=.012, r0=R + .022):
        def f(u, v):
            a = radians(a0 + (a1 - a0) * u); t = v * 2 - 1; r = r0 + crown * (1 - t * t)
            return (x + t * w / 2, y + r * cos(a), z + r * sin(a))
        o = grid(name, f, 34, 8, m, parent); solid(o, .003)
        for t in (0, 1): tube(name + "e", [f(i / 34, t) for i in range(35)], .0035, M["chrome"], 6, parent=parent)
        return o
    guard("guard_F", 0, 0, 0, 40, 215, .07, M["tin"], st); guard("guardtip", 0, 0, 0, 188, 219, .073, M["red"], st, .012, R + .025); guard("guardnose", 0, 0, 0, 36, 58, .073, M["green"], st, .012, R + .025)
    # --- bicycle half of the frame
    bb, seatT, head = (0, .82, .30), (0, .66, .80), (0, 1.345, .82)
    tube("downtube", [(0, 1.352, .775), bb], .017, M["black"], 14, parent=root); tube("toptube", [(0, 1.325, .895), (0, .665, .775)], .0145, M["black"], 14, parent=root)
    tube("seattube", [bb, seatT], .0155, M["black"], 14, parent=root); tube("post", [seatT, (0, .64, .885)], .012, M["chrome"], 12, parent=root)
    tube("headtube", [(0, 1.368, .745), (0, 1.318, .915)], .021, M["red"], 18, parent=root)
    for p, q in (((0, 1.27, .727), (0, 1.22, .69)), ((0, .775, .44), (0, .765, .47)), ((0, 1.2, .873), (0, 1.13, .861)), ((0, .85, .81), (0, .92, .822))): tube("band", [p, q], .0185, M["yellow"], 14, parent=root)
    lathe("bbshell", [(0, -.04), (.024, -.04), (.026, -.034), (.026, .034), (.024, .04), (0, .04)], M["chrome"], 20, bb, "X", root)
    # saddle
    def sad(u, v):
        t = u; w = (.085 * (1 - t) ** .8 + .022 + .03 * max(0, .25 - t)); a = (v * 2 - 1) * 1.45
        return (w * sin(a), .56 + .27 * t, .925 + .02 * cos(a * 1.05) * 1.6 - .035 * (1 - cos(a)) + .012 * (2 * t - 1) ** 2)
    solid(grid("saddle", lambda u, v: sad(u, 1 - v), 20, 16, M["seat"], root), .012)
    for s in (-1, 1): tube("spring", [(s * .045 + .013 * cos(i * .9), .585 + .013 * sin(i * .9), .87 + i * .0011) for i in range(45)], .0028, M["chrome"], 6, parent=root)
    # cranks, chainring, pedals
    cr = empty("crank", bb, root)
    lathe("ring", [(.074, -.0022), (.09, -.0022), (.092, 0), (.09, .0022), (.074, .0022), (.074, -.0022)], M["chrome"], 44, (.052, 0, 0), "X", cr)
    for i in range(44):
        a = 2 * pi * i / 44; box("tooth", (.003, .005, .007), (.052, .094 * sin(a), .094 * cos(a)), M["chrome"], .001, 1, (-a, 0, 0), cr)
    for i in range(5):
        a = 2 * pi * i / 5; tube("arm5", [(.052, .012 * cos(a), .012 * sin(a)), (.052, .078 * cos(a), .078 * sin(a))], .005, M["chrome"], 8, parent=cr)
    for s in (-1, 1):
        tube("crankarm", [(s * .045, 0, 0), (s * .07, 0, s * .02), (s * .078, 0, s * .165)], lambda t: .011 - .003 * t, M["steel"], 10, 5, parent=cr)
        p = empty("pedal_R" if s > 0 else "pedal_L", (s * .125, 0, s * .165), cr)
        box("ped", (.085, .07, .014), (0, 0, 0), M["black"], .005, parent=p)
        for q in (-1, 1): box("pedr", (.085, .012, .022), (0, q * .03, 0), M["rubber"], .004, parent=p)
    # chain
    c0, c1, r0, r1 = V((.052, .82, .30)), V((.052, 0, R)), .092, .042; ch = []
    for i in range(13): a = -pi / 2 + pi * i / 12; ch.append(c0 + V((0, r0 * cos(a), r0 * sin(a))))
    for i in range(1, 9): ch.append((c0 + V((0, 0, r0))).lerp(c1 + V((0, 0, r1)), i / 9) + V((0, 0, -.012 * sin(pi * i / 9))))
    for i in range(9): a = pi / 2 + pi * i / 8; ch.append(c1 + V((0, r1 * cos(a), r1 * sin(a))))
    for i in range(1, 9): ch.append((c1 + V((0, 0, -r1))).lerp(c0 + V((0, 0, -r0)), i / 9) + V((0, 0, -.02 * sin(pi * i / 9))))
    tube("chain", ch, 1, M["chain"], closed=True, parent=root, up=(1, 0, 0), profile=[(-.0045, -.004), (.0045, -.004), (.0045, .004), (-.0045, .004)])
    lathe("sprocket", [(0, -.002), (.042, -.002), (.044, 0), (.042, .002), (0, .002)], M["steel"], 22, c1, "X", root)
    # --- frame under the body
    def strip(name, pts, w, t, parent=root, curve=0, up=(0, 0, 1), rep=2.2, m="strip"):
        """flat bar with its painting running lengthwise"""
        o = tube(name, pts, 1, M[m], curve=curve, parent=parent, up=up, profile=[(-w, -t), (0, -t * 1.15), (w, -t), (w, t), (0, t * 1.15), (-w, t)])
        for l in o.data.uv_layers["UVMap"].data: l.uv = (l.uv[1] / 4 * rep, l.uv[0] * 2)
        sharp(o, 35); return o
    # the body's outline seen from the side: (forward, up)
    BACK = catmull([(0, -.315, 1.02), (0, -.345, .93), (0, -.35, .84), (0, -.325, .755), (0, -.26, .68), (0, -.15, .61), (0, 0, .555), (0, .18, .50), (0, .36, .447), (0, .57, .41)], 8)
    TOP = catmull([(0, .578, .425), (0, .46, .458), (0, .345, .505), (0, .272, .58), (0, .24, .68), (0, .226, .78), (0, .20, .865), (0, .13, .925), (0, .02, .958), (0, -.13, .985), (0, -.315, 1.02)], 6)
    def under(y): return min(BACK, key=lambda p: abs(p.y - y) + (9 if p.z > .74 else 0)).z
    aw = .40
    axle = tube("axle", [(-.56, 0, R), (.56, 0, R)], .014, M["strip"], 16, parent=root)
    for l in axle.data.uv_layers["UVMap"].data: l.uv = (l.uv[1] / 4 * 2.2, l.uv[0] * 2)
    for s in (-1, 1):
        tube("rail", [(s * .30, -.22, .60), (s * .30, 0, .528), (s * .29, .30, .43), (s * .22, .55, .372), (s * .05, .80, .312), (s * .02, .82, .305)], .015, M["blue"], 12, 6, parent=root)
        tube("stay", [(s * .30, .555, .40), (s * .13, .60, .54), (s * .015, .67, .74)], .011, M["blue"], 10, 6, parent=root)
        for k in range(5):
            L = .27 - k * .045; tube("leaf", [(s * .37, -L, .455 - k * .0068), (s * .37, -L * .5, .412 - k * .0068), (s * .37, 0, .397 - k * .0068), (s * .37, L * .5, .412 - k * .0068), (s * .37, L, .455 - k * .0068)], 1, M["black"], curve=6, parent=root, up=(0, 0, 1), profile=[(-.021, -.003), (.021, -.003), (.021, .003), (-.021, .003)])
        for y in (-.27, .25): tube("hang", [(s * .37, y, .452), (s * .37, y, under(y) + .01)], .010, M["steel"], 10, parent=root)
        for y in (-.022, .022): tube("ubolt", [(s * .353, y, .42), (s * .353, y, .335), (s * .387, y, .335), (s * .387, y, .42)], .004, M["steel"], 6, 4, parent=root)
        box("bearing", (.05, .06, .05), (s * .43, 0, R), M["steel"], .01, parent=root); lathe("collar", [(.013, -.012), (.024, -.012), (.025, 0), (.024, .012), (.013, .012)], M["red"], 18, (s * .475, 0, R), "X", root)
        strip("post", [(s * .425, -.265, .73), (s * .43, -.17, .55), (s * .43, -.03, .375)], .019, .005, curve=5, up=(s, 0, 0))
        strip("drop", [(s * .425, -.01, .345), (s * .42, -.10, .29), (s * .40, -.19, .262)], .016, .005, curve=4, up=(s, 0, 0))
        strip("brace", [(s * .40, -.21, .27), (s * .05, -.25, .385)], .016, .005, up=(0, -1, 0))
    strip("crossbar", [(-.41, -.255, .398), (.41, -.255, .398)], .024, .010, up=(0, -1, 0), rep=1.6)
    strip("lowbar", [(-.44, -.20, .258), (.44, -.20, .258)], .02, .009, up=(0, -1, 0))
    # --- the body: two shaped wooden sides, a tin back that curves under, a painted front running down into the footboard
    ol = BACK + TOP; y0, y1, z0, z1 = -.36, .59, .40, 1.03
    for s in (-1, 1):
        n = len(ol); vs = [(s * (aw + d), p.y, p.z) for d in (-.009, .009) for p in ol]; uv = [((p.y - y0) / (y1 - y0), (p.z - z0) / (z1 - z0)) for d in (0, 1) for p in ol]
        fs = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n + n * 0, (i + 1) % n + n, i + n) for i in range(n)]
        o = mesh("sidepanel", vs, fs, M["side"], root, uv); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); sharp(o, 40)
        tube("edging", [(s * (aw + .006), p.y, p.z) for p in ol], 1, M["tin"], closed=True, parent=root, up=(1, 0, 0), profile=[(.007 * cos(2 * pi * k / 8), .011 * sin(2 * pi * k / 8)) for k in range(8)])
        acc = 0  # brass tacks all the way round
        for p, q in zip(ol, ol[1:]):
            acc += (q - p).length
            if acc > .028: acc = 0; c = V((0, .12, .70)); d = (c - q).normalized() * .021; lathe("tack", [(0, .0045), (.004, .0035), (.006, 0)], M["brass"], 6, (s * (aw + .009), q.y + d.y, q.z + d.z), parent=root, rot=(0, s * pi / 2, 0))
    def sweep(name, P, w, m, rep=1.0, flip=False, inset=0, belly=0):
        L = [0]
        for p, q in zip(P, P[1:]): L.append(L[-1] + (q - p).length)
        vs, uv, fs = [], [], []; k = 16
        for p, d in zip(P, L):
            for i in range(k + 1):
                x = i / k - .5; vs.append((x * w, p.y - belly * (1 - 4 * x * x), p.z + inset)); uv.append((x + .5, 1 - d / L[-1] * rep))
        for a in range(len(P) - 1):
            for i in range(k): f = (a * (k + 1) + i, (a + 1) * (k + 1) + i, (a + 1) * (k + 1) + i + 1, a * (k + 1) + i + 1); fs.append(f[::-1] if flip else f)
        return mesh(name, vs, fs, m, root, uv)
    ln = 0; cut = 0
    for i, (p, q) in enumerate(zip(BACK, BACK[1:])):
        ln += (q - p).length
        if ln > .537: cut = i + 2; break
    sweep("rearskin", BACK[:cut], aw * 2 - .012, M["rear"], belly=.012); sweep("belly", BACK[cut - 1:], aw * 2 - .012, M["red"], 2)
    sweep("inback", [p + V((0, .014, 0)) for p in BACK[:cut]], aw * 2 - .02, M["red"], 2, True)
    front = catmull([(0, .205, .735), (0, .222, .66), (0, .25, .575), (0, .33, .492), (0, .45, .445), (0, .572, .418)], 7); sweep("front", front, aw * 2 - .012, M["apron"], 1.55, True)
    tube("toprail", [(-aw, -.318, 1.022), (aw, -.318, 1.022)], .011, M["tin"], 12, parent=root); tube("footrail", [(-aw, .577, .42), (aw, .577, .42)], .011, M["tin"], 12, parent=root)
    disc = lambda name, loc, r, m, rot, parent, n=16, d=.006: lathe(name, [(0, d), (r * .55, d * .92), (r * .9, d * .5), (r, 0), (0, -.001)], M[m], n, loc, parent=parent, rot=rot)
    # seat and backrest: stuffed rexine with a rolled front edge
    def pad(name, w, d, h, M4, pleats=0):
        def f(u, v):
            a, b = abs(2 * u - 1), abs(2 * v - 1); e = (1 - a ** 7) ** .5 * (1 - b ** 4.5) ** .5; wr = 1 + .035 * sin(u * 23 + v * 5) * sin(v * 9) * (1 - b)
            pl = 1 - .16 * math.exp(-((((u * pleats) % 1) - .5) / .07) ** 2) if pleats else 1
            return M4 @ V(((u - .5) * w, (v - .5) * d, h * e * wr * pl))
        return grid(name, f, 36, 16, M["seat"], root)
    pad("seat", .775, .50, .115, Matrix.Translation((0, -.035, .725)))
    pad("backrest", .775, .33, .10, Matrix.Translation((0, -.275, .945)) @ Euler((-pi / 2 - .12, 0, 0)).to_matrix().to_4x4() @ Matrix.Rotation(pi, 4, "Z"), 3)
    tube("piping", [(-.385, .213, .742), (.385, .213, .742)], .007, M["white"], 10, parent=root)
    for s in (-1, 1):  # chrome arm rails
        tube("arm", [(s * .418, -.20, 1.0), (s * .43, -.10, 1.055), (s * .432, .06, 1.045), (s * .428, .16, .985), (s * .418, .195, .88)], .011, M["chrome"], 12, 8, parent=root)
    # --- the painted plate, wider at the top, hung from the body
    pw, pb, ph = .74, .63, .285; PT = Matrix.Translation((0, -.358, .588)) @ Euler((.13, 0, 0)).to_matrix().to_4x4()
    def pf(u, v, d=0): return PT @ V(((u - .5) * (pb + (pw - pb) * v), -.004 - d - .010 * sin(pi * u) * sin(pi * v), (v - .5) * ph))
    grid("plate", pf, 14, 10, M["plate"], root); grid("plateback", lambda u, v: pf(1 - u, v, -.006), 8, 4, M["black"], root)
    rim = [pf(i / 12, 0) for i in range(13)] + [pf(1, i / 8) for i in range(1, 9)] + [pf(1 - i / 12, 1) for i in range(1, 13)] + [pf(0, 1 - i / 8) for i in range(1, 8)]
    tube("platerim", rim, .0075, M["tin"], 10, closed=True, parent=root)
    for u, v in ((.045, .06), (.955, .06), (.045, .94), (.955, .94), (.5, .965)): disc("rivet", pf(u, v, .001), .010, "chrome", (pi / 2 + .13, 0, 0), root, 12)
    for s in (-1, 1):
        strip("platestrap", [(s * .30, -.30, .74), pf(.5 + s * .42, .97)], .013, .003, up=(0, -1, 0))
        for k, (r, m) in enumerate(((.026, "tin"), (.021, "reflector"))): disc("reflector", (s * .385, -.352 - k * .005, .735), r, m, (pi / 2, 0, 0), root, 22, .008)
    # --- mudguards: bent tin with a painted flap behind
    for s in (-1, 1):
        guard("guard", s * .525, 0, R, 22, 184, .11, M["tin"], root, .022, R + .028)
        g_ = guard("guardflap", s * .525, 0, R, 150, 188, .114, M["apron"], root, .022, R + .032)
        for l in g_.data.uv_layers["UVMap"].data: l.uv = (.36 + l.uv[1] * .28, 1 - l.uv[0])
        for a in (40, 95, 150): tube("gstay", [(s * .478, (R + .028) * cos(radians(a)), R + (R + .028) * sin(radians(a))), (s * .43, .33 * cos(radians(a)), .60 + .06 * sin(radians(a)))], .005, M["steel"], 6, parent=root)
        # tin leaf standing on the guard
        def spade(t):
            a = 2 * pi * t; x = .5 * sin(a) * (1 - .22 * cos(a)) * (.84 + .16 * abs(cos(a / 2))); z = .5 * cos(a); z = z + .22 * max(0, cos(a)) ** 6; return x * .185, z * .20
        pts = [spade(i / 40) for i in range(40)]; T_ = Matrix.Translation((s * .505, -.36, .845)) @ Euler((.10, s * .16, s * .12)).to_matrix().to_4x4()
        vs = [T_ @ V((0, -.012, 0))] + [T_ @ V((x * .6, -.009, z * .6)) for x, z in pts] + [T_ @ V((x, 0, z)) for x, z in pts]; uv = [(.5, .47)] + [(.5 + x * .6 / .20, .47 + z * .6 / .25) for x, z in pts] + [(.5 + x / .20, .47 + z / .25) for x, z in pts]
        fs = [(0, 1 + i, 1 + (i + 1) % 40) for i in range(40)] + [(1 + i, 41 + i, 41 + (i + 1) % 40, 1 + (i + 1) % 40) for i in range(40)]; o = mesh("spade", vs, fs, M["spade"], root, uv)
        bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
        if sum(f.normal.y for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(o.data); bm.free(); solid(o, .004, -1); tube("spaderim", [T_ @ V((x, 0, z)) for x, z in pts], .0045, M["tin"], 8, closed=True, parent=root)
        for x, z in pts[::2]: disc("tack", T_ @ V((x * .87, -.006, z * .87)), .0052, "brass", (pi / 2 + .1, 0, 0), root, 8, .004)
        tube("stalk", [T_ @ V((0, .004, -.09)), (s * .515, -.33, .70), (s * .50, -.26, .655)], .007, M["steel"], 8, 4, parent=root)
    # fringe under the plate
    fz = pf(.5, 0).z; ta = empty("tassels", (0, pf(.5, 0).y - .004, fz), root); rnd = random.Random(8)
    for i in range(116):
        x = -.305 + i * .0053; k = (i // 4) % 4; L = .032 + rnd.random() * .008; dx = rnd.uniform(-.003, .003)
        tube("thread", [(x, 0, 0), (x + dx, -.002, -L * .5), (x + dx * 2, 0, -L)], .0021, M[["gold", "red", "gold", "pink"][k]], 4, parent=ta, caps=False)
    tube("fringeband", [(-.31, 0, .001), (.31, 0, .001)], .0055, M["gold"], 8, parent=ta)
    # hurricane lamp, hung off the corner
    la = empty("lamp", (.235, -.31, .405), root); tube("lh", [(0, 0, .03), (-.026, 0, 0), (-.03, 0, -.05), (-.027, 0, -.085)], .0026, M["steel"], 6, 5, parent=la); tube("lh", [(0, 0, .03), (.026, 0, 0), (.03, 0, -.05), (.027, 0, -.085)], .0026, M["steel"], 6, 5, parent=la); tube("hook", [(0, 0, .03), (0, .03, .05), (0, .05, .055)], .003, M["steel"], 6, 4, parent=la)
    lathe("lb", [(0, -.105), (.029, -.105), (.031, -.10), (.031, -.08), (.017, -.072), (.016, -.068)], M["red"], 22, parent=la); lathe("lampglass", [(.015, -.068), (.024, -.05), (.023, -.025), (.013, -.012)], M["glass"], 20, parent=la); lathe("lt", [(.014, -.012), (.026, -.01), (.023, .0), (.013, .008), (.014, .016), (0, .02)], M["tin"], 22, parent=la)
    # --- the hood: five painted bamboo hoops on one hinge each side
    HY, HZ = -.285, .985; hg = empty("hood", (0, HY, HZ), root); ang = [102, 87, 72.5, 58.5, 45]; hw, hs, hh = .405, .37, .39; PL = 2 * hs + pi * (hw + hh) / 2
    def arch(u):
        """hoop outline: straight sides and a round top. u runs 0..1 from right foot to left foot"""
        d = u * PL
        if d < hs: return hw, d
        if d > PL - hs: return -hw, PL - d
        a = (d - hs) / (PL - 2 * hs) * pi; return hw * cos(a), hs + hh * sin(a)
    def at_(x, h, phi, off=0): a = radians(phi); return V((x, h * cos(a) - off * sin(a), h * sin(a) + off * cos(a)))
    def hoopw(h): return 1 - .05 * max(0, 1 - h / .2)
    for i, phi in enumerate(ang):
        P = [at_(arch(t / 40)[0] * hoopw(arch(t / 40)[1]), arch(t / 40)[1] * .992, phi) for t in range(41)]
        strip("hoop", P, .0045, .013, hg, up=(0, sin(radians(phi)), -cos(radians(phi))), rep=1.6)
    for s in (-1, 1):
        lathe("hinge", [(0, -.014), (.03, -.014), (.032, -.004), (.03, .006), (.014, .012), (.012, .022), (0, .024)], M["brass"], 22, (s * .405, 0, .0), parent=hg, rot=(0, s * pi / 2, 0))
        strip("hoodprop", [(s * .418, .015, .01), (s * .43, .16, .19), (s * .422, .30, .30)], .012, .0035, hg, curve=5, up=(s, 0, 0))
    NR = len(ang) - 1; ua = .20 / PL
    def cloth_(u, v, off=0.0):
        t = min(v * NR, NR - 1e-6); i = int(t); f = t - i; phi = ang[i] + (ang[i + 1] - ang[i]) * f; x, h = arch(ua + (1 - 2 * ua) * u)
        g_ = sin(pi * f); k = 1 - .042 * g_ - .006 * g_ * sin(u * 60 + i * 2) + .010 - off; low = max(0, 1 - (h - .2) / .12); return at_(x * (k + .012 * low * sin(v * 40)), h * k + .016 * low * abs(sin(v * NR * 2 * pi)), phi)
    c = grid("canopy", lambda u, v: cloth_(1 - u, v), 60, NR * 7, M["canopy"], hg); ci = grid("canopyin", lambda u, v: cloth_(u, v, .012), 36, NR * 4, M["lining"], hg)
    for o, k in ((c, 3), (ci, 5)):
        for l in o.data.uv_layers["UVMap"].data: l.uv = (l.uv[0] * k, 1 - l.uv[1] if k == 3 else l.uv[1] * 2.4)
    # back of the hood: two stitched flaps laced apart in the middle. Outline as drawn in rickshaw_art.cjs
    inn = lambda m: .028 + .055 * (1 - m / .78); outr = lambda m: .405 if m < .37 else .405 * math.sqrt(max(0, 1 - ((m - .37) / .39) ** 2))
    def flap(s, off):
        def f(u, v):
            m = .012 + v * .735; a, b = inn(m), max(inn(m) + .004, outr(m)); x = a + (b - a) * u
            puff = .020 * sin(pi * min(1, u * 1.0)) * sin(pi * v) + .004 * sin(v * 17 + u * 6 + s) * sin(pi * u) + .010 * (1 - u) * sin(pi * v); return x, m, puff
        P = lambda u, v: (lambda x, m, q: at_(s * x, m, ang[0], .010 + q - off))(*f(u, v))
        g0 = (lambda u, v: P(u, v)) if (s > 0) == (off == 0) else (lambda u, v: P(1 - u, v)); o = grid("flap", g0, *((16, 26) if off == 0 else (6, 12)), M["flap" if off == 0 else "lining"], hg)
        for i, l in enumerate(o.data.loops):
            v_ = o.data.vertices[l.vertex_index].co; x = abs(v_.x); m = o.data.uv_layers["UVMap"].data[i].uv[1] * .735 + .012; o.data.uv_layers["UVMap"].data[i].uv = (x / .42, m / .78) if off == 0 else (x * 4, m * 4)
        if off == 0:
            for q in (0, 1): tube("piping2", [P(q, i / 26) for i in range(27)], .0055, M["gold" if q == 0 else "yellow"], 6, parent=hg)
            tube("hem", [P(i / 16, 0) for i in range(17)], .0055, M["gold"], 8, parent=hg)
            for i in range(1, 23):  # little bobbles round the outer edge
                p = P(1, i / 23); d = V((p.x, 0, 0)).normalized() * .010; lathe("bobble", [(0, .009), (.0065, .0065), (.009, 0), (.0065, -.0065), (0, -.009)], M[["pink", "gold", "green", "gold"][i % 4]], 7, p + d, parent=hg)
    for s in (-1, 1): flap(s, 0); flap(s, .008)
    # rolled-up rain curtain, laces and two hanging rosettes
    rt = at_(0, .755, ang[0], .035); tube("roll", [rt + V((-.075, 0, 0)), rt + V((-.07, 0, 0)), rt + V((.07, 0, 0)), rt + V((.075, 0, 0))], lambda t: .031 if .02 < t < .98 else .024, M["seat"], 18, parent=hg)
    for x in (-.045, .045): lathe("strapband", [(.0325, -.008), (.0335, 0), (.0325, .008)], M["blue"], 22, rt + V((x, 0, 0)), "X", hg)
    for s in (-1, 1):
        strip("lace", [at_(s * .012, .735, ang[0], .040), at_(s * .028, .45, ang[0], .046), at_(s * .06, .02, ang[0], .022)], .0115, .0012, hg, curve=6, up=(0, -1, 0), m="gold"); strip("lacein", [at_(s * .012, .735, ang[0], .0425), at_(s * .028, .45, ang[0], .0485), at_(s * .06, .02, ang[0], .0245)], .005, .0012, hg, curve=6, up=(0, -1, 0), m="red")
    def rosette(c, r, cols, parent, rot, n=9):
        for k, (f, m) in enumerate(cols):
            q = Matrix.Translation(c) @ Euler(rot).to_matrix().to_4x4()
            grid("rosette", lambda v, u, f=f, k=k: q @ V((r * f * v * (.80 + .20 * abs(cos(n * pi * u + k))) * cos(2 * pi * u), r * f * v * (.80 + .20 * abs(cos(n * pi * u + k))) * sin(2 * pi * u), .004 * k + r * .22 * v * v * (1 - .5 * k * .3) * (.6 + .4 * cos(2 * n * pi * u)))), 2, n * 3, M[m], parent)
        lathe("rosec", [(0, .010), (r * .16, .007), (r * .2, .002)], M["brass"], 12, c, parent=parent, rot=rot)
    RT = (pi / 2 + radians(ang[0] - 90), 0, 0)
    for h, r in ((.60, .050), (.36, .043)):
        c = at_(0, h, ang[0], .060); rosette(c, r, ((1, "white"), (.72, "pink"), (.46, "yellow")), hg, RT)
        for i in range(15): x = (i - 7) * .0042; tube("tail", [c + V((x * .4, .004, -r * .4)), c + V((x, .0, -r * 1.2)), c + V((x * 1.5, .006, -r * 1.9 - .004 * (i % 3)))], .0019, M["white" if i % 2 else "gold"], 4, parent=hg, caps=False)
    # flowers all along the front hoop, gold ruffle behind them
    af = ang[-1]
    ru = lambda u, v: (lambda x, h: at_(x * (1 + (.080 + .024 * abs(sin(31 * pi * u))) * v), h * (1 + (.075 + .022 * abs(sin(31 * pi * u))) * v) , af - 2 - 1.3 * cos(62 * pi * u) * v))(*arch(ua + (1 - 2 * ua) * u))
    o = grid("ruffle", ru, 248, 2, M["gold"], hg); solid(o, .002)
    for i in range(31):
        x, h = arch(ua * .9 + (1 - 1.8 * ua) * i / 30); c = at_(x * 1.02, h * 1.015, af - 1, -.004); n = V((x / hw, 0, 0)); rosette(c, .043, ((1, "orange" if i % 2 else "red"), (.68, "yellow" if i % 2 else "white"), (.36, "red" if i % 2 else "green")), hg, (radians(af) + pi, 0, 0), 7)
    for s in (-1, 1):  # bunch of paper flowers where the hoops meet
        for k in range(5): rosette(V((s * (.424 + .006 * (k % 2)), .035 * cos(k * 1.26), .035 * sin(k * 1.26) + .02)), .030, ((1, ["pink", "yellow", "red", "white", "orange"][k]), (.55, "yellow" if k != 1 else "red")), hg, (0, s * pi / 2, 0), 7)
    # handlebar: headlamp, gold pouch and a few paper flowers
    sg = lambda y, z: H(0, y, z)
    lathe("headlamp", [(0, -.03), (.02, -.028), (.034, -.012), (.040, .012), (.042, .016), (.038, .018), (.0, .023)], M["chrome"], 28, sg(1.43, .93), parent=st, rot=(-pi / 2 - .1, 0, 0)); lathe("headglass", [(0, .026), (.022, .024), (.037, .018)], M["white"], 24, sg(1.43, .93), parent=st, rot=(-pi / 2 - .1, 0, 0))
    tube("lampbracket", [sg(1.335, .93), sg(1.40, .925)], .006, M["steel"], 8, parent=st)
    def pouch(u, v):
        a = 2 * pi * u; w = .088 * (1 - .35 * v ** 2.2) * (1 + .04 * sin(a * 9) * v); return H(w * cos(a), 1.41 + .040 * (1 - .2 * v) * sin(a), .985 - .125 * v - .02 * v * abs(cos(a)))
    grid("pouch", pouch, 40, 10, M["apron"], st); tube("pouchrim", [pouch(i / 40, 0) for i in range(40)], .007, M["gold"], 8, closed=True, parent=st); tube("pouchhem", [V(pouch(i / 40, 1)) + V((0, 0, .002)) for i in range(40)], .0055, M["gold"], 8, closed=True, parent=st)
    for i in range(34): p = V(pouch(i / 34, 1)); tube("pthread", [p, p + V((0, .002, -.028 - .004 * (i % 3)))], .0021, M[["gold", "red"][i % 2]], 4, parent=st, caps=False)
    for k, x in enumerate((-.055, 0, .055)): rosette(H(x, 1.415, 1.005 + .012 * (k == 1)), .034, ((1, ["pink", "orange", "red"][k]), (.6, "yellow" if k != 1 else "white")), st, (-.9, 0, 0), 7)
    return root, M

if __name__ == "__main__":
    import sys, time
    t = time.time(); sc = reset(); root, M = build()
    print("built", round(time.time() - t, 1), "s", len(bpy.data.objects), "objects")
    bpy.ops.wm.save_as_mainfile(filepath=W + "/rickshaw.blend")
    world("qwantani_late_afternoon_puresky", 1, 40); light("SUN", (0, 0, 5), 4, "#ffdfb8", .01, (radians(50), radians(18), radians(-35)))
    box("floor", (14, 14, .1), (0, 0, -.05), mat("road", tex="asphalt_02", scale=.5), 0)
    shot(W + "/r1.jpg", (1.7, -3.0, 1.35), (0, .35, .85), 38, 760, 560, 28); shot(W + "/r2.jpg", (-2.6, 2.6, 1.3), (0, .5, .8), 38, 760, 560, 28)
    print("done", round(time.time() - t, 1))
