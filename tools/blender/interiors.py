"""The nine places behind the doors, as full 360-degree photographs.
python interiors.py <room> --look [yaw fov]   quick test picture
python interiors.py <room> [--dark]           -> out/room_<room>.json, pano_<room>.webp, one sharp picture per board"""
from inside import *
SUNS = []
def shell(w, d, h, floor, walls, ceil=None, holes=None, t=.28, beams=0, skirt=None, y0=0):
    """four walls round x=-w/2..w/2, y=0..d. holes[side] = openings; sides n e s w"""
    H = holes or {}; slab(w + 2 * t, d + 2 * t, floor, 0, d / 2); slab(w + 2 * t, d + 2 * t, ceil or WHITE(), h, d / 2); M = walls if isinstance(walls, dict) else dict.fromkeys("nesw", walls)
    for s, L, loc, r in (("n", w, (0, d, 0), 0), ("s", w, (0, 0, 0), 180), ("e", d, (w / 2, d / 2, 0), -90), ("w", d, (-w / 2, d / 2, 0), 90)):
        if M[s] is None: continue
        wall(L + 2 * t, h, t, M[s], H.get(s, ()), loc, r)
        if skirt:
            x = [(-L / 2, L / 2)]
            for hx, z0, hw, hh, k in H.get(s, ()):
                if z0 < .05: x = [q for a, b in x for q in ((a, min(b, hx - hw / 2)), (max(a, hx + hw / 2), b)) if q[1] - q[0] > .02]
            e = empty("sk", loc); e.rotation_euler = (0, 0, radians(r)); [B("skt", (b - a, .016, .11), ((a + b) / 2, -.008, .055), skirt, .002, parent=e) for a, b in x]
    for i in range(beams): B("beam", (w, .11, .16), (0, d * (i + .5) / beams, h - .08), DARK(), .008)

def home():
    ox = oxide(); iv = lime("ivory", "#e9dfcb", "#d8c8ab"); tl = lime("teal", "#5f7f7a", "#48655f", cloud=.9); W_, D_, H_ = 4.7, 5.2, 3.05
    shell(W_, D_, H_, ox, dict(n=tl, e=iv, s=iv, w=iv), lime("ceil", "#eee6d6", "#e3d8c4"), dict(w=[(-.35, .5, 1.9, 2.0, "rect")], s=[(-1.1, 0, .95, 2.2, "rect"), (.9, 2.3, 1.6, .5, "rect")]), beams=0, skirt=plain("ebony", "#1d1714", .35, noise=.1))
    for s in (-1, 1): B("bord", (.09, D_ - .5, .002), (s * (W_ / 2 - .25), D_ / 2, .0005), plain("oxblack", "#1c1614", .25, noise=.12), 0)
    for y in (.25, D_ - .25): B("bord", (W_ - .41, .09, .002), (0, y, .0005), MT["oxblack"], 0)
    # the window: teak louvres, two leaves shut over the low sun, two thrown open
    tk = TEAK(); x = -W_ / 2 - .16; y = D_ / 2 - .35
    for s in (-1, 1): B("fr", (.1, .07, 2.02), (x, y + s * .95, 1.5), tk, .006); B("fr", (.1, 1.96, .06), (x, y, .5 + (1 + s) * 1.0), tk, .006)
    for i in range(3):
        for z, hh in ((.53, 1.94),): shutter(.62, hh, tk, [0, 0, -76][i], .066, -14, (x, y + (i - 1) * .625, z), 90, 1)
    B("sill", (.42, 2.05, .035), (-W_ / 2 - .02, y, .49), tk, .008); curtain(.5, 2.45, jamdani(), (-W_ / 2 + .09, y + 1.22, .28), 90, 4, .035, 2); curtain(.42, 2.45, jamdani(), (-W_ / 2 + .09, y - 1.2, .28), 90, 4, .035, 7); tube("rod", [(-W_ / 2 + .09, y - 1.5, 2.74), (-W_ / 2 + .09, y + 1.5, 2.74)], .011, BRASS(), 12)
    # his desk
    X, Y = .62, D_ - .4; table(X, Y, 1.75, .66, .75, 0, tk, .046, drawer=True); m = empty("mon", (X - .12, Y + .1, .75)); B("mb", (.70, .03, .425), (0, .018, .335), BLACK(), .008, parent=m); board("money", "mon15", .68, .3825, (X - .12, Y + .101, 1.085), 0, emit=1.5); B("ms", (.045, .03, .16), (0, .045, .09), BLACK(), .006, parent=m); B("mf", (.26, .17, .01), (0, .02, .005), BLACK(), .005, parent=m, seg=3)
    kb = empty("kb", (X - .14, Y - .16, .751)); B("kbb", (.36, .125, .016), (0, 0, .008), plain("kbg", "#d9d4c8", .6), .005, parent=kb)
    for r_ in range(5): [B("key", (.0205, .02, .009), (-.163 + c * .0233, .046 - r_ * .023, .019), plain("keyw", "#efebe0", .55) if (c * 7 + r_) % 11 else plain("keyr", "#a5452f", .55), .003, parent=kb, seg=1) for c in range(15)]
    lathe("mouse", [(0, .034), (.018, .031), (.03, .02), (.033, .005), (.03, 0)], plain("kbg", "#d9d4c8", .6), 24, (X + .17, Y - .15, .751)).scale = (1, 1.6, 1); P("gamepad", (X + .52, Y - .12, .751), 28, scale=1); vchair(X - .1, Y - .78, 8 + 180 * 0 + 180)
    P("desk_lamp_arm_01", (X + .72, Y + .16, .75), 215, .52); light("POINT", (X + .56, Y + .02, 1.1), 3.2, "#ffb877", .03); bookrow(X - .84, Y + .13, .75, 7, 0, 4)
    board("first", "first", .56, .75, (-.62, D_ - .002, 1.72), 0, (tk, .022, .03)); board("pew", "pew", .56, .75, (-1.36, D_ - .002, 1.72), 0, (tk, .022, .03))
    # the bed, under the window side; one wall shelf; one tree
    daybed(-1.78, 1.38, 90, 1.95, .92); soft("pil", (.6, .4, .15), cloth("pilc", "#f1ebdd"), (-1.78, .72, .56), (radians(14), 0, 0), .4, .008, 5); soft("pil2", (.42, .42, .14), cloth("pilr", "#96382a", "hessian_230", .4), (-1.93, 1.03, .62), (radians(52), 0, radians(-6)), .45, .006, 9)
    sh = [1.32, 1.78]; [B("shelf", (.24, 1.5, .03), (W_ / 2 - .13, 3.25, z), tk, .005, seg=3) for z in sh]; [bar((W_ / 2 - .02, 3.25 + s * .6, z - .015), (W_ / 2 - .2, 3.25 + s * .6, z - .015), .02, .02, BRASS()) for z in sh for s in (-1, 1)]
    bookrow(W_ / 2 - .13, 2.6, sh[0] + .015, 14, 90, 9); P("cassette_player", (W_ / 2 - .13, 3.5, sh[0] + .015), -100, .22); P("ceramic_vase_01", (W_ / 2 - .13, 3.82, sh[0] + .015), 0, .27); P("carved_wooden_elephant", (W_ / 2 - .13, 2.78, sh[1] + .015), 100, .16); P("brass_vase_04", (W_ / 2 - .13, 3.02, sh[1] + .015), 0, .2); bookrow(W_ / 2 - .13, 3.3, sh[1] + .015, 9, 90, 21); P("alarm_clock_01", (W_ / 2 - .13, 3.86, sh[1] + .015), -90, .12)
    palm(W_ / 2 - .5, D_ - 1.55 + 1.0, 1.7, 13, 4); vchair(1.45, 1.15, -38 + 180, True); soft("cu", (.42, .42, .12), cloth("cui", "#34506b", "hessian_230", .4), (1.5, 1.08, .48), (radians(-4), 0, radians(-38)), .45, .006, 3); P("vintage_suitcase", (-1.95, 4.6, 0), 12, None, 1) if 0 else None
    P("side_table_tall_01", (2.02, .62, 0), 0, .62); P("brass_vase_01", (2.02, .62, .62), 0, .5); drape("rug", 1.5, 2.1, picture("kantha2", I + "kantha2.jpg", .95, I + "kantha2_h.jpg", 1), (.35, 2.55, .012), 4, (0, 0, 0, 0), .01, 5, .04); P("wicker_basket_01", (-2.0, 4.72, 0), 20, .42)
    curtain(1.0, 2.2, cloth("dcur", "#c98d3f", "rough_linen", .5), (-1.1 * -1, .06, .0), 180, 7, .045, 5); tube("rod", [(.5, .06, 2.24), (1.7, .06, 2.24)], .012, BRASS(), 12); fan(0, 2.6, H_, .42); pendant(-1.95, 4.55, 1.95, H_, "cane", .2, 14)
    world("rural_evening_road", .9, 120) if 0 else world("qwantani_late_afternoon_puresky", .9, 40); sun(-70, 27, 26, "#ffcf9c", .6); portal(-W_ / 2 - .45, y, 1.5, 1.9, 2.0, -90, 260, "#ffe3c4"); plant_out(-W_ / 2 - 2.6, y)
    jali(1.6, .5, .165, scan("terra", "clay_plaster", .5, "#c8693f", 1, .95, (.7, 1), .15), "petal", .06, (-.9, -.12, 2.3), 0); portal(-.9, -.5, 2.55, 1.6, .5, 0, 60, "#fff0dc"); portal(1.1, -.6, 1.1, .95, 2.2, 0, 40, "#ffe0bd")
    view("in", (.35, 5.2, 1.18)); view("money", (X - .12, Y, 1.08), 34, .5); view("first", (-.62, D_, 1.7), 32, .4); view("pew", (-1.36, D_, 1.7), 32, .4); return (0, 2.35, 1.42)
TERRA = lambda: scan("terra", "clay_plaster", .5, "#c8693f", 1, .95, (.7, 1), .15)
BRICK = lambda: scan("brick", "red_brick", 1.7, "#e8b9a0", .95, .95, (.75, 1), .8)
CONC = lambda: scan("conc", "concrete_wall_008", 2.6, "#fff4e6", .6, 1.05, (.6, .95), .35)
VELVET = lambda: cloth("velvet", "#7a1c22", "velour_velvet", .6, .9, .25)
def stem(x, y, z, h, lean, seed=1):
    """a few cut leaves in a vase"""
    r = random.Random(seed); g = plain("frond", "#3f6b2a", .42, spec=.45); st = plain("stem", "#8f9a3e", .5)
    for i in range(5):
        a = r.uniform(0, 6.28); L = h * r.uniform(.7, 1); C = [V((x + cos(a) * lean * L * t * t, y + sin(a) * lean * L * t * t, z + L * t)) for t in (0, .25, .5, .75, 1)]; tube("st", C, .003, st, 5, 4)
        for k in range(7):
            t = .3 + .1 * k; p = V(C[0]).lerp(C[4], t); p.x = x + cos(a) * lean * L * t * t; p.y = y + sin(a) * lean * L * t * t
            for s in (-1, 1):
                d = V((cos(a + s * 1.2), sin(a + s * 1.2), .5)).normalized(); w = V((-d.y, d.x, 0)).normalized(); l = h * .16; soup("lf", [tuple(p), tuple(p + d * l * .5 + w * l * .2), tuple(p + d * l), tuple(p + d * l * .5 - w * l * .2)], [(0, 1, 2, 3)], g)
def cinema():
    """a small single-screen hall: teak ribs, oxblood velvet, brass"""
    W_, D_, H_ = 8.4, 12, 4.4; ob = lime("oxb", "#5a1a1c", "#431114", .9, .15); shell(W_, D_, H_, scan("mos", "terrazzo_tiles", 1.6, "#6f4a42", .8, .55, (.12, .5), .1, coat=.3), ob, lime("night", "#201318", "#181015"), dict(s=[(0, 0, 1.7, 2.6, "cusp")]))
    tk = DARK(); g = BRASS(); V_ = VELVET(); B("carpet", (1.35, D_ - 1.6, .014), (0, D_ / 2 - .5, .007), cloth("aisle", "#8a2b26", "wool_boucle", .5, .5, .6), .005)
    for s in (-1, 1):
        for i in range(int((D_ - .2) / .115)): B("rib", (.05, .046, 2.95), (s * (W_ / 2 - .025), .12 + i * .115, 1.52), tk, .006, seg=1)
        B("cap", (.13, D_, .05), (s * (W_ / 2 - .06), D_ / 2, 3.02), g, .006); o = light("AREA", (s * (W_ / 2 - .09), D_ / 2 - .4, 3.09), 90, "#ff9d55", D_ - 1.5, (pi, 0, pi / 2), .05); o.visible_camera = False
        B("foot", (.1, D_, .1), (s * (W_ / 2 - .05), D_ / 2, .05), g, .006)
    board("screen", "cin17", 5.5, 2.62, (0, D_ - .3, 2.12), 0, emit=.42); B("scb", (5.75, .1, 2.86), (0, D_ - .22, 2.12), BLACK(), .01); B("stage", (6.9, 1.1, .42), (0, D_ - .55, .21), tk, .02)
    for s in (-1, 1): curtain(1.15, 3.75, V_, (s * 3.42, D_ - .5, .42), 0, 9, .075, s + 2)
    pel = [(-4.2 + 8.4 * i / 320, D_ - .72 + .035 * sin(i * .92), z) for z in (0, 1) for i in range(321)]; soup("pelmet", [(x, y, 4.4 if z else 3.72 + .16 * abs(sin(pi * (x + 4.2) / 1.4))) for x, y, z in pel], [(i, i + 1, i + 322, i + 321) for i in range(320)], V_, None, None, True)
    p = portal(0, D_ - .55, 2.1, 5.2, 2.4, 180, 120, "#ffb9a0")
    def seat(x, y):
        q = empty("seat", (x, y, 0)); soft("sq", (.56, .5, .15), V_, (0, .02, .43), (radians(5), 0, 0), .22, .004, x * 3 + y, q, 20, 14); soft("sb", (.56, .62, .15), V_, (0, -.27, .74), (radians(98), 0, 0), .2, .004, y, q, 20, 14)
        for s in (-1, 1): B("arm", (.065, .46, .035), (s * .325, -.02, .64), tk, .014, parent=q, seg=3); B("leg", (.035, .34, .62), (s * .325, -.04, .31), BLACK(), .01, parent=q)
        lathe("num", [(0, .004), (.022, .003), (.024, 0)], g, 24, (0, -.365, .92), "Y", q, (pi / 2, 0, 0))
    for y in (2.0, 3.25, 5.6, 6.85, 8.1): [seat(s * (1.12 + .68 * c), y) for s in (-1, 1) for c in range(4)]
    ids = ["PqU-l16dujg", "Ka7TGfQEQZY", "OwALN-JUW38", "m1NM60psZRE", "Dr1-ReC6xOk", "PEN8eVKNWDw", "zaMFCgDPDZ0"]
    for i, d in enumerate(ids):
        s = -1 if i < 4 else 1; y = 1.75 + (i if i < 4 else i - 3.5) * 2.25; board(f"v{i}", "yt_" + d, 1.52, .855, (s * (W_ / 2 - .085), y, 1.86), -s * 90, (g, .025, .05), .3, paper=f"/home/user/portfolio/src/yt/{d}.jpg"); view(f"v{i}", (s * W_ / 2, y, 1.8), 34, .7)
        lathe("arm", [(0, 0), (.014, 0), (.014, .24), (0, .24)], g, 12, (s * (W_ / 2 - .28), y, 2.62), "X"); lathe("shd", [(.012, .1), (.05, .09), (.085, 0), (.08, 0), (.045, .08)], g, 26, (s * (W_ / 2 - .28), y, 2.52)); light("SPOT", (s * (W_ / 2 - .28), y, 2.53), 34, "#ffb469", .03, (0, radians(s * 14), 0), spot=130)
    r = random.Random(5)
    for i in range(46): x, y, z = r.uniform(-3.4, 3.4), r.uniform(1, 10.4), r.uniform(3.3, 4.1); tube("w", [(x, y, H_), (x, y, z)], .0016, g, 4); lathe("st", [(0, .016), (.016, 0), (0, -.016)], glow("#ffc27d", 26), 12, (x, y, z))
    for s in (-1, 1): curtain(.55, 2.55, V_, (s * .72, .06, 0), 180, 5, .05, s + 5)
    world(color="#1a1020", strength=.05); view("in", (0, 12, 1.86)); view("screen", (0, D_, 2.1), 46, 1.4); return (0, 4.45, 1.72)
def studio():
    """a loft at night: old brick, a long teak desk, the city behind a pierced screen"""
    W_, D_, H_ = 6.4, 6.0, 3.2; bk = BRICK(); ch = lime("char", "#4b4a48", "#3a3a3a"); iv = lime("sand", "#cdbda2", "#b7a384"); shell(W_, D_, H_, scan("par", "wood_floor_deck", 2.2, "#b98d67", .9, .6, (.25, .6), .15, coat=.15), dict(n=bk, e=iv, s=ch, w=iv), CONC(), dict(e=[(-.9, .28, 2.7, 2.62, "flat")], s=[(1.7, 0, 1.0, 2.25, "rect")]))
    tk = TEAK(); [B("beam", (W_, .16, .2), (0, y, H_ - .1), DARK(), .01) for y in (1.0, 3.0, 5.0)]
    jali(2.7, 2.62, .27, scan("teakj", "teak_veneer", .9, "#b98a62", .9, .55, (.3, .6), .05, own=True), "star", .045, (W_ / 2 + .12, D_ / 2 + .9, .28), -90, .1)
    B("top", (4.9, .72, .05), (0, D_ - .42, .74), tk, .01, seg=3); [B("ped", (.045, .66, .72), (x, D_ - .42, .36), tk, .006) for x in (-2.3, 0 - .85, .85, 2.3)]; [B("dr", (1.38, .02, .2), (s * 1.575, D_ - .77, z), tk, .005) for s in (-1, 1) for z in (.6,)]
    board("desk", "edit", 1.16, .6525, (0, D_ - .33, 1.165), 0, emit=.55); B("mb", (1.19, .03, .685), (0, D_ - .31, 1.165), BLACK(), .008); B("ms", (.07, .05, .22), (0, D_ - .27, .85), BLACK(), .006); B("mf", (.34, .22, .012), (0, D_ - .32, .772), BLACK(), .006); board("desk2", "edit2", .62, .349, (1.02, D_ - .37, 1.02), -16, emit=.5); B("mb", (.645, .024, .375), (1.024, D_ - .354, 1.02), BLACK(), .006, (0, 0, radians(-16))); B("ms", (.05, .04, .1), (1.03, D_ - .33, .82), BLACK(), .004); B("mf", (.2, .16, .01), (1.03, D_ - .34, .772), BLACK(), .004)
    kb = empty("kb", (-.02, D_ - .62, .766)); B("kbb", (.40, .13, .016), (0, 0, .008), BLACK(), .005, parent=kb); [B("key", (.021, .02, .009), (-.176 + c * .0251, .046 - r_ * .023, .019), plain("keyd", "#2b2b2d", .55), .003, parent=kb, seg=1) for r_ in range(5) for c in range(15)]; lathe("mouse", [(0, .034), (.018, .031), (.03, .02), (.033, .005), (.03, 0)], BLACK(), 24, (.36, D_ - .6, .766)).scale = (1, 1.6, 1)
    P("vintage_video_camera", (-1.95, D_ - .42, .765), 200, .3); P("brass_pot_01", (2.12, D_ - .4, .765), 0, .16); stem(2.12, D_ - .4, .88, .5, .4, 3); bookrow(-1.62, D_ - .3, .765, 9, 0, 12); P("portable_cassette_player", (1.6, D_ - .58, .765), 40, scale=1); P("Camera_01", (-.95, D_ - .52, .765), 200, .1)
    for i in range(4): x = [-2.42, -1.5, 1.5, 2.42][i] if 0 else -2.1 + i * 1.4; board(f"wf{i}", f"wf{i}", .74, .904, (x, D_ - .01, 2.12), 0, (tk, .02, .028)); view(f"wf{i}", (x, D_, 2.08), 30, .7); s = light("SPOT", (x, D_ - .62, 3.05), 24, "#ffc890", .03, (radians(33), 0, 0), spot=74)
    B("rail", (5.2, .03, .03), (0, D_ - .62, 3.08), BRASS(), .004); [lathe("sp", [(.0, .05), (.03, .05), (.035, -.05), (.03, -.05)], BRASS(), 20, (-2.1 + i * 1.4, D_ - .6, 3.02), rot=(radians(33), 0, 0)) for i in range(4)]; strip = light("AREA", (0, D_ - .08, .82), 14, "#ff9c50", 4.6, (radians(150), 0, 0), .03); strip.visible_camera = False
    P("mid_century_lounge_chair", (.95, D_ - 1.75, 0), 52, .95)
    # the wall with the two numbers, a low cane sofa under it
    for k, y, a in (("n51", 3.72, "h51"), ("n16", 2.0, "h16")): board(k, a, 1.5, .872, (-W_ / 2 + .01, y, 1.86), 90, (tk, .022, .03)); view(k, (-W_ / 2, y, 1.8), 32, .8); light("SPOT", (-W_ / 2 + .9, y, 3.0), 26, "#ffc890", .03, (0, radians(38), 0), spot=80)
    e = empty("sofa", (-W_ / 2 + .5, 2.86, 0)); e.rotation_euler = (0, 0, radians(90)); 
    for s in (-1, 1): [bar((s * 1.05, q * .36, 0), (s * 1.05, q * .36, .6), .05, .05, tk, e, .008) for q in (-1, 1)]; bar((s * 1.05, -.4, .6), (s * 1.05, .4, .6), .06, .035, tk, e); cane_panel(.66, .28, None, (s * 1.05, 0, .43), (pi / 2, 0, pi / 2), e)
    [bar((-1.05, q * .36, .26), (1.05, q * .36, .26), .08, .035, tk, e) for q in (-1, 1)]; bar((-1.05, .4, .74), (1.05, .4, .74), .06, .035, tk, e); cane_panel(2.05, .42, None, (0, .39, .51), (radians(86), 0, 0), e); [bar((s * 1.05, .38, .5), (s * 1.05, .4, .76), .05, .035, tk, e) for s in (-1, 1)]
    lin = cloth("oat", "#d9ccb2"); [soft("sc", (1.0, .72, .17), lin, (s * .505, -.02, .38), (0, 0, 0), .16, .005, s, e) for s in (-1, 1)]; [soft("cu", (.48, .48, .15), cloth(n_, c_, t_, .4), (x, .2, .62), (radians(68), 0, radians(z)), .45, .006, x * 9, e) for x, z, n_, c_, t_ in ((-.78, 6, "cui", "#34506b", "hessian_230"), (-.32, -8, "cum", "#c08a36", "hessian_230"), (.76, -5, "pilr", "#96382a", "hessian_230"))]
    P("modern_coffee_table_01", (-1.55, 2.86, 0), 0, .36); P("tea_set_01", (-1.55, 2.7, .36), 30, scale=1); drape("rug", 1.9, 2.7, picture("kantha", I + "kantha.jpg", .95, I + "kantha_h.jpg", 1), (-1.35, 2.86, .012), 0, (0, 0, 0, 0), .012, 5, .045)
    palm(2.65, D_ - .75 - .6 + .1, 1.9, 13, 8) ; vchair(2.05, 1.55, -62 + 180 + 180, True); soft("cu", (.44, .44, .12), cloth("cum", "#c08a36", "hessian_230", .4), (2.0, 1.56, .48), (0, 0, radians(-62)), .45, .006, 3); P("side_table_01", (2.75, .75, 0), 0, .5); lathe("lb", [(0, 0), (.09, 0), (.095, .012), (.015, .03), (.014, .34), (0, .34)], BRASS(), 30, (2.75, .75, .5)); lathe("ls", [(.09, .56), (.16, .30), (.157, .30), (.087, .56)], glow("#ffd09a", 4), 36, (2.75, .75, .5)); light("POINT", (2.75, .75, 1.15), 30, "#ffb671", .06)
    board("cal", "cal", .88, .80, (-.6, .012, 1.68), 180, (tk, .02, .028)); view("cal", (-.6, 0, 1.62), 34, .7); light("SPOT", (-.6, 1.0, 3.0), 20, "#ffc890", .03, (radians(-40), 0, 0), spot=74); curtain(1.0, 2.24, cloth("dcur", "#c98d3f", "rough_linen", .5), (-1.7, .06, 0), 180, 7, .045, 5); pendant(-1.5, 2.86, 2.15, H_ - .2, "cane", .3, 34); fan(1.35, 2.75, H_ - .02, .5)
    o = P("vintage_oil_lamp", (-.42, D_ - .55, .765), 0, .3); global OIL; lathe("fl", [(0, .035), (.006, .018), (.008, .008), (0, 0)], glow("#ff9a3c", 90), 12, (-.42, D_ - .55, .94)); OIL = [light("POINT", (-.42, D_ - .55, .98), 34, "#ff9238", .025), sun(118, 34, 1.6, "#7f9bff", 1.2), MT["glow#ff9a3c90"]]
    world("qwantani_moonrise_puresky", .5, 90); city(W_ / 2 + 9, D_ / 2 + .9); portal(W_ / 2 + .6, D_ / 2 + .9, 1.6, 2.6, 2.5, 90, 14, "#6d86d8"); view("in", (0, D_, 1.55)); view("desk", (0, D_, 1.12), 42, .9); return (.1, 3.0, 1.5)
def city(x, y):
    """windows across the road, at night"""
    r = random.Random(9); m = plain("tower", "#14161f", .9); C = [glow("#ffca7d", 5), glow("#ffe6bd", 4), glow("#9fc4ff", 3), glow("#ffab5c", 4)]
    for i in range(9):
        w, h = r.uniform(2.5, 5), r.uniform(4, 13); yy = y - 18 + i * 4.4; xx = x + r.uniform(0, 8); box("tw", (3, w, h), (xx, yy, h / 2 - 5), m, 0)
        for j in range(int(h / .95)):
            for k in range(int(w / .8)):
                if r.random() < .34: box("wn", (.02, .42, .5), (xx - 1.52, yy - w / 2 + .5 + k * .8, -4.6 + j * .95), r.choice(C), 0)
def iba():
    """brick, concrete and one great circle of daylight, after the modernists who built Dhaka"""
    W_, D_, H_ = 8.4, 9.0, 4.2; bk = BRICK(); cc = CONC(); shell(W_, D_, H_, scan("tz", "terrazzo_tiles", 1.8, "#efe6d6", .5, 1.7, (.1, .45), .08, coat=.3), dict(n=lime("ivory", "#e9dfcb", "#d8c8ab"), e=bk, s=bk, w=bk), cc, dict(w=[(0, .62, 3.1, 3.1, "circle")], e=[(2.9, .9, .9, 2.4, "arch"), (-2.9, .9, .9, 2.4, "arch")], s=[(0, 0, 1.6, 2.9, "arch")]), t=.42)
    [B("bm", (W_, .22, .34), (0, y, H_ - .17), cc, .012) for y in (1.4, 3.5, 5.6, 7.7)]; tk = TEAK()
    ring = tube("ring", [(-W_ / 2 - .01, D_ / 2 + 1.58 * cos(2 * pi * i / 72), 2.17 + 1.58 * sin(2 * pi * i / 72)) for i in range(72)], .05, cc, 8, closed=True)
    board("rank", "chalk_iba", 4.3, 2.15, (-.35, D_ - .03, 2.02), 0, (tk, .07, .05)); B("ledge", (4.4, .1, .025), (-.35, D_ - .07, .85), tk, .005); [lathe("ch", [(0, 0), (.006, 0), (.006, .07), (0, .07)], plain("chalk", "#f4f1ea", .95), 10, (-.9 + i * .13, D_ - .085, .87), "X") for i in range(4)]
    for r_ in range(3):
        for c in range(4):
            x, y = (c - 1.5) * 1.62, 3.05 + r_ * 1.55
            if abs(x) < .9 and r_ == 0 and 0: continue
            table(x, y, 1.05, .52, .74, 0, tk, .042); vchair(x, y - .56, 180, False)
    bookrow(-2.85, 6.2, .74, 4, 12, 3); bookrow(.72, 4.55, .74, 3, 0, 8); P("round_spectacles", (.8, 6.1, .74), 20, scale=1) if 0 else None; flatbooks(2.45, 4.55, .74, 2, 10, 3); P("brass_goblets", (2.5, 6.1, .74), 0, scale=.6) if 0 else None
    B("dais", (3.0, 1.35, .14), (2.35, 8.25, .07), tk, .012); table(2.75, 8.0, 1.3, .6, .76, 0, tk, .046, z=.14); bookrow(2.95, 8.05, .9, 6, 0, 14); P("ceramic_vase_04", (2.35, 8.05, .9), 0, .27); stem(2.35, 8.05, 1.13, .42, .35, 6)
    board("why", "comp", 1.75, 1.05, (W_ / 2 - .012, D_ / 2, 1.9), -90, (tk, .024, .03)); view("why", (W_ / 2, D_ / 2, 1.85), 34, 1.0)
    palm(-3.6, 7.9, 2.3, 15, 4, pr=.27); palm(3.6, 1.0, 1.9, 13, 9, pr=.23); [fan(x, 4.55, H_ - .0, .95) for x in (-2.1, 2.1)]; [pendant(x, 2.45, 2.75, H_, "brass", .24, 14) for x in (-2.4, 2.4)]
    world("river_walk_1", 1.6, 200); sun(-62, 30, 20, "#ffd6a6", .7); portal(-W_ / 2 - .7, D_ / 2, 2.17, 3.0, 3.0, -90, 420, "#fff0dc"); [portal(W_ / 2 + .6, D_ / 2 + s * 2.9, 2.1, .9, 2.3, 90, 70, "#e6f0ff") for s in (-1, 1)]; portal(0, -.8, 1.5, 1.5, 2.7, 0, 90, "#fff2e0"); [plant_out(-W_ / 2 - 2.4 - i, D_ / 2, 4) for i in (0, 1.3)]
    view("in", (.2, 9, 1.75)); view("rank", (-.35, D_, 1.95), 48, 1.0); return (0, 3.75, 1.62)
def tribhuj():
    """tribhuj means triangle, so the light comes in as triangles"""
    W_, D_, H_ = 6.6, 7.0, 3.3; gr = lime("sage", "#9fb08f", "#86997a"); iv = lime("ivory", "#e9dfcb", "#d8c8ab"); shell(W_, D_, H_, scan("mosf", "terrazzo_tiles", 1.5, "#f2e4cc", .7, 2.1, (.1, .4), .08, coat=.3), dict(n=gr, e=iv, s=iv, w=iv), lime("ceil", "#eee6d6", "#e3d8c4"), dict(e=[(2.5, .45, 1.5, 2.4, "rect")], s=[(-1.75, 0, 1.05, 2.3, "rect"), (1.05, .45, 2.9, 2.4, "rect")]), t=.3)
    tk = TEAK(); jali(2.9, 2.4, .363, iv, "tri", .11, (-1.05, -.17, .45), 0, .06); jali(1.5, 2.4, .3, iv, "tri", .11, (W_ / 2 + .06, 1.0, .45), -90, .06)
    board("stats", "chalk_tri", 3.3, 1.65, (0, D_ - .03, 1.86), 0, (tk, .06, .05)); B("ledge", (3.4, .09, .024), (0, D_ - .065, .96), tk, .005); view("stats", (0, D_, 1.8), 46, .9)
    z = 2.72
    for i in range(5):  # the funnel, each board narrower than the last
        w = 2.9 - i * .42; h = w * [.1165, .1343, .1593, .1957, .2529][i]; z -= h / 2 + .045; board(f"f{i}", f"funnel{i}", w, h, (-W_ / 2 + .02, 3.55, z), 90, (tk, .014, .035)); view(f"f{i}", (-W_ / 2, 3.55, z), 28, .9); z -= h / 2 + .045
    light("SPOT", (-1.55, 3.55, 3.2), 60, "#ffe0b6", .05, (0, radians(48), 0), spot=100)
    for k, y, w, h in (("comp", 5.35, 1.5, .9), ("lesson", 3.45, 1.5, .8)): board(k, k, w, h, (W_ / 2 - .012, y, 1.8), -90, (tk, .022, .03)); view(k, (W_ / 2, y, 1.76), 32, .9)
    for x, y in ((-1.35, 2.35), (1.35, 2.2), (0.05, 4.75)):  # low round tables, cane stools
        lathe("rt", [(0, .60), (.52, .60), (.55, .612), (.55, .628), (.535, .64), (0, .64)], tk, 64, (x, y, 0)); [bar((x + .34 * cos(a), y + .34 * sin(a), 0), (x + .2 * cos(a), y + .2 * sin(a), .6), .04, .04, tk) for a in (.5, 2.07, 3.64, 5.21)]
        for k in range(4):
            a = .9 + k * pi / 2 + x; sx, sy = x + .86 * cos(a), y + .86 * sin(a); lathe("mor", [(.17, 0), (.185, .015), (.135, .2), (.17, .385), (.19, .4), (.18, .41), (.12, .2), (.16, .01)], canem("canew", .07, "#e9c896"), 40, (sx, sy, 0)); soft("ms", (.37, .37, .07), cloth(*[("cui", "#34506b"), ("cum", "#c08a36"), ("pilr", "#96382a"), ("cug", "#58704f")][k], "hessian_230", .4), (sx, sy, .425), (0, 0, a), .3, .004, k)
        flatbooks(x - .16, y + .12, .64, 2, 20 + x * 30, int(x * 9) + 40); flatbooks(x + .2, y - .14, .64, 1, -30 + x * 20, int(x * 10) + 20)
    B("shelf", (.26, 1.5, .03), (-W_ / 2 + .14, 1.05, 1.25), tk, .005); bookrow(-W_ / 2 + .14, .45, 1.265, 15, 90, 31); P("ceramic_vase_02", (-W_ / 2 + .14, 1.62, 1.265), 0, .24); palm(-2.75, 6.35, 1.9, 13, 14); palm(2.8, 6.4, 1.5, 11, 24, pr=.18); [pendant(x, y, z, H_, "cane", .25, 22) for x, y, z in ((-1.35, 2.35, 2.2), (1.35, 2.2, 2.2), (2.5, 4.4, 2.35))]; fan(0, 3.35, H_, .45)
    curtain(1.05, 2.3, jamdani("jamg", "#efe8d8", .62, .6), (1.75, .08, 0), 180, 7, .045, 5)
    world("river_walk_1", 1.5, 60); sun(18, 34, 22, "#ffd9ae", .5); portal(-1.05, -.75, 1.65, 2.8, 2.3, 0, 230, "#fff1de"); portal(W_ / 2 + .7, 1.0, 1.65, 1.5, 2.3, 90, 90, "#fff1de"); plant_out(0, 0, 0); view("in", (-.5, 7, 1.6)); return (.05, 3.45, 1.55)
def events():
    """a white pavilion at dusk: scalloped arches both sides, lanterns, marigolds"""
    W_, D_, H_ = 9.6, 10.0, 4.7; wl = lime("chalkw", "#efe6d4", "#dfd2ba"); ox = oxide(); shell(W_, D_, H_, ox, wl, wl, dict(e=[(y, 0, 1.75, 3.0, "cusp") for y in (-3.4, 0, 3.4)], w=[(y, 0, 1.75, 3.0, "cusp") for y in (-3.4, 0, 3.4)], s=[(0, 0, 2.2, 3.2, "cusp")]), t=.45)
    tk = TEAK(); B("stage", (7.6, 2.2, .36), (0, D_ - 1.1, .18), tk, .015); B("step", (2.2, .4, .18), (0, D_ - 2.4, .09), tk, .01); board("e4", "slides", 3.3, 1.856, (0, D_ - .12, 2.32), 0, (tk, .03, .05), .85); view("e4", (0, D_, 2.25), 44, 1.2)
    for s in (-1, 1): curtain(1.7, 3.9, VELVET() if 0 else cloth("ind", "#2e4a62", "rough_linen", .5), (s * 3.0, D_ - .2, .36), 0, 11, .07, s + 3)
    B("lec", (.6, .42, 1.05), (-2.6, D_ - 1.65, .885), tk, .02, seg=3); B("lect", (.68, .5, .04), (-2.6, D_ - 1.68, 1.43), tk, .008, (radians(12), 0, 0)); tube("mic", [(-2.6, D_ - 1.6, 1.44), (-2.6, D_ - 1.64, 1.6), (-2.6, D_ - 1.78, 1.68)], .006, BLACK(), 8, 5); lathe("mh", [(0, .05), (.018, .045), (.024, .02), (.016, 0)], BLACK(), 16, (-2.6, D_ - 1.79, 1.67), rot=(1.2, 0, 0))
    r = random.Random(2); jt = cloth("cu_o", "#c2682f", "hessian_230", .4)
    for i, (s, y) in enumerate(((-1, 6.7), (-1, 3.3), (1, 6.7), (1, 3.3))):  # the banners hang between the arches
        x = s * (W_ / 2 - .16); board(f"e{i}", f"cloth{i}", 2.3, .719, (x, y, 3.62), -s * 90); view(f"e{i}", (s * W_ / 2, y, 3.4), 36, 1.3); B("dowel", (.03, 2.5, .03), (x, y, 4.0), tk, .01); [tube("rp", [(x, y + q * 1.1, 4.0), (x, y + q * 1.1, H_)], .004, plain("rope", "#b99a66", .9), 5) for q in (-1, 1)]; light("SPOT", (s * (W_ / 2 - 1.5), y, 4.4), 70, "#ffd6a0", .05, (0, radians(s * 55), 0), spot=80)
    board("ten", "ten", .8, .8, (3.05, .012, 1.8), 180, (tk, .02, .028)); board("mock", "mock", .72, .936, (-3.05, .012, 1.8), 180, (tk, .02, .028))
    for r_ in range(4):
        for c in range(6):
            a = (c - 2.5) * .22; R = 3.2 + r_ * 1.05; x, y = R * sin(a) * 1.05, 9.3 - R * cos(a)
            if y > 1.0 and not (abs(x) < .55): vchair(x, y, degrees(-a) * .8 + 180, False)
    Lp = [("#ffd9a0", "paper")]; pts = [(r.uniform(-3.6, 3.6), r.uniform(1.4, 7.4), r.uniform(2.95, 3.95), r.uniform(.14, .27)) for _ in range(22)]
    for x, y, z, q in pts: pendant(x, y, z, H_, "paper", q, 26, "#ffc583")
    mg = [plain("mar1", "#e8860c", .85), plain("mar2", "#f0a81a", .85)]
    def garland(P_, k=0):
        pts_ = catmull(P_, 14)
        for i, p in enumerate(pts_[::1]): lathe("mg", [(0, .026), (.02, .02), (.03, .004), (.022, -.014), (0, -.022)], mg[(i // 9 + k) % 2], 7, p, rot=(r.uniform(0, 6), r.uniform(0, 6), 0))
    for s in (-1, 1):
        for y in (1.6, 5.0, 8.4): [garland([(s * (W_ / 2 - .05), y + q * .98, 3.1 - z_) for z_ in (0, .5, 1.0, 1.5)], i_) for i_, q in enumerate((-1, 1))]; garland([(s * (W_ / 2 - .05), y + q, 3.1 - .22 * sin(pi * (q + .98) / 1.96)) for q in (-.98, -.5, 0, .5, .98)])
    palm(-4.2, 8.2, 2.0, 13, 3, z=.0); palm(4.2, 8.2, 2.0, 13, 5); [lathe("diya", [(0, .0), (.03, .0), (.055, .03), (.05, .03), (.03, .012), (0, .012)], TERRA(), 20, (x, D_ - 2.12, .36)) and light("POINT", (x, D_ - 2.12, .43), 1.2, "#ff9a3c", .01) and lathe("fl", [(0, .04), (.006, .02), (.008, .008), (0, 0)], glow("#ffa040", 60), 10, (x, D_ - 2.12, .385)) for x in [-3.4 + .4 * i for i in range(18)] if abs(x) > 1.2]
    world("river_walk_1_4k", 1.0, 30); sun(-74, 20, 16, "#ffc48a", .8); [slab(5, D_ + 8, scan("pave", "brick_pavement_02", 2, None, 1, 1.2), 0, D_ / 2, x=s * (W_ / 2 + 2.95)) for s in (-1, 1)]; [palm(s * (W_ / 2 + r.uniform(2, 5)), y, r.uniform(2.2, 3.4), 11, int(y * 7) + 40 + s, True, 0, .3) for s in (-1, 1) for y in (.6, 3.2, 6.6, 9.4)]; [portal(s * (W_ / 2 + .9), y, 1.6, 1.7, 2.8, s * 90, 90, "#ffeedd") for s in (-1, 1) for y in (1.6, 5, 8.4)]
    view("in", (0, 10, 2.1)); return (0, 4.6, 1.62)
from math import degrees
def ads():
    """a quiet office: one table, the money on it"""
    W_, D_, H_ = 6.2, 6.0, 3.1; pk = lime("clay", "#c98f73", "#b67a5e"); iv = lime("ivory", "#e9dfcb", "#d8c8ab"); shell(W_, D_, H_, scan("cf", "smooth_concrete_floor", 2.4, "#f3e8d8", .5, 1.9, (.15, .55), .1, coat=.2), dict(n=pk, e=iv, s=iv, w=iv), lime("ceil", "#eee6d6", "#e3d8c4"), dict(s=[(1.45, .0, 1.05, 2.35, "rect"), (-1.1, .5, 2.6, 2.0, "rect")]), t=.3)
    tk = TEAK(); table(0, 3.95, 2.5, .95, .76, 0, tk, .055, .1); note = [plain(f"note{i}", c, .8) for i, c in enumerate(("#c4d0b0", "#b5c4a4", "#cfd8bd"))]; band = plain("band", "#a2382b", .7); pg = plain("pages", "#e9dfc8", .9)
    def pile(x, y, n, z0=.76):  # every bundle is one thousand taka: 11 went in, 75 came back
        r = random.Random(n)
        for i in range(n):
            l, k = divmod(i, 6); a, b = k % 3, k // 3; e = empty("b", (x + (a - 1) * .176 + r.uniform(-.005, .005), y + (b - .5) * .089 + r.uniform(-.004, .004), z0 + l * .0232)); e.rotation_euler = (0, 0, r.uniform(-.06, .06)); B("cash", (.165, .078, .0205), (0, 0, .0113), pg, .001, parent=e, seg=1); [B("n", (.1652, .0782, .0012), (0, 0, z_), note[i % 3], .0003, parent=e, seg=1) for z_ in (.0008, .0218)]; B("band", (.03, .0792, .0232), (0, 0, .0114), band, .0008, parent=e, seg=1)
    pile(-.66, 3.86, 11); pile(.42, 3.86, 75); view("cash", (-.12, 3.86, .86), 42, .75)
    P("brass_diya_lantern", (0, 0, 0), 0) if 0 else None; pendant(-.12, 3.9, 2.12, H_, "brass", .28, 70, "#ffd7a3"); P("tea_set_01", (.98, 4.1, .76), 40, scale=1); P("clipboard", (-1.02, 3.72, .76), 25, scale=1); vchair(-.6, 4.72, 6); vchair(.6, 4.72, -8); vchair(1.62, 3.9, 90 - 180); 
    board("meta", "meta", 1.9, 1.069, (0, D_ - .05, 1.72), 0, emit=.8); B("mb", (1.94, .035, 1.11), (0, D_ - .028, 1.72), BLACK(), .008); view("meta", (0, D_, 1.7), 40, .9); B("cred", (2.5, .42, .42), (0, D_ - .23, .48), tk, .01, seg=3); [cane_panel(.56, .34, None, (-.93 + i * .62, D_ - .445, .48), (pi / 2, 0, 0)) for i in range(4)]; [B("leg", (.04, .36, .28), (s * 1.1, D_ - .23, .14), tk, .005) for s in (-1, 1)]; P("Megaphone_01", (.95, D_ - .24, .69), 200, .24); P("brass_vase_03", (-1.0, D_ - .24, .69), 0, .34); stem(-1.0, D_ - .24, 1.0, .55, .45, 9)
    for i in range(4): s = -1 if i < 2 else 1; y = 2.35 + (i % 2) * 1.75; board(f"b{i}", f"brief{i}", .86, .955, (s * (W_ / 2 - .012), y, 1.72), -s * 90, (tk, .02, .028)); view(f"b{i}", (s * W_ / 2, y, 1.68), 32, .8)
    x = -1.1 * -1; [B("fr", (.06, .09, 2.02), (x + q, -.15, 1.5), tk, .005) for q in (-1.3, -.433, .433, 1.3)]; [B("fr", (2.62, .09, .06), (x, -.15, z), tk, .005) for z in (.5, 2.5)]; soup("gl", [(x - 1.3, -.15, .5), (x + 1.3, -.15, .5), (x + 1.3, -.15, 2.5), (x - 1.3, -.15, 2.5)], [(0, 1, 2, 3)], glassm()); [curtain(.6, 2.75, jamdani(), (x + s * 1.55, .09, .02), 180, 5, .04, s + 2) for s in (-1, 1)]; tube("rod", [(x - 2.0, .09, 2.79), (x + 1.95, .09, 2.79)], .011, BRASS(), 12)
    P("modern_arm_chair_01", (1.75, 1.0, 0), 150, .84) if 0 else vchair(1.7, 1.05, -30 + 180 + 180 - 180); P("side_table_tall_01", (.75, .5, 0), 0, .58); P("potted_plant_02", (.75, .5, .58), 40, .42); palm(-2.55, 5.4, 2.0, 13, 6); drape("rug", 1.7, 2.4, picture("kantha2", I + "kantha2.jpg", .95, I + "kantha2_h.jpg", 1), (.55, 1.75, .012), 90, (0, 0, 0, 0), .012, 5, .045); fan(0, 2.0, H_, .45)
    world("river_walk_1", 1.3, 100); sun(14, 30, 24, "#ffd3a0", .6); portal(x, -.6, 1.5, 2.6, 2.0, 0, 330, "#fff0dc"); portal(-1.45, -.7, 1.2, 1.0, 2.3, 0, 60, "#fff0dc"); [palm(x + i * .9 - .8, -2.6 - i % 2, 2.2, 11, i + 60, False, -.5) for i in range(4)]; view("in", (0, 6, 1.35)); return (0, 2.35, 1.55)
def bazaar():
    """a small shop: six scalloped niches, one thing in each"""
    W_, D_, H_ = 6.8, 7.0, 3.5; oc = lime("ochre", "#dcb77a", "#cba161"); iv = lime("ivory", "#e9dfcb", "#d8c8ab"); N_ = [(-2.05 + i * 2.05, .82, 1.62, 2.1, "cusp") for i in range(3)]; shell(W_, D_, H_, scan("mof", "terracotta_floor_tiles", 1.7, "#f4d9c2", .95, 1.25, (.2, .6), .25, coat=.2), dict(n=iv, e=oc, s=iv, w=oc), lime("ceil", "#eee6d6", "#e3d8c4"), dict(e=N_, w=N_, s=[(0, 0, 1.7, 2.75, "cusp")]), t=.42)
    tk = TEAK(); g = BRASS(); dp = lime("inn", "#7f3f2b", "#6a301f")
    for i in range(6):
        s = -1 if i < 3 else 1; y = D_ / 2 + (-2.05 + (i % 3) * 2.05); x = s * (W_ / 2 + .40); B("bk", (.04, 1.75, 2.3), (x + s * .03, y, 1.85), dp, 0); B("sh", (.52, 1.6, .05), (s * (W_ / 2 + .17), y, .815), tk, .008, seg=3); board(f"a{i}", f"app{i}", 1.12, .5787, (s * (W_ / 2 + .33), y, 1.62), -s * 90, (g, .012, .03), .95); view(f"a{i}", (s * W_ / 2, y, 1.58), 32, .9)
        o = light("AREA", (s * (W_ / 2 + .2), y, 2.62), 9, "#ffbf80", .8, (0, 0, pi / 2), .08); o.visible_camera = False; z, xx = .84, s * (W_ / 2 + .14)
        if i == 0: bookrow(xx, y - .5, z, 9, 90, 2)
        if i == 1: P("brass_goblets", (xx, y + .35, z), 60, scale=.7); bookrow(xx, y - .55, z, 6, 90, 7)
        if i == 2: P("ceramic_vase_01", (xx, y - .45, z), 0, .3); P("carved_wooden_elephant", (xx, y + .4, z), 200, .18)
        if i == 3: P("CashRegister_01", (xx, y - .38, z), -90, .3)
        if i == 4: P("clipboard", (xx, y - .4, z), -70, scale=1); P("alarm_clock_01", (xx, y + .42, z), -90, .14)
        if i == 5: P("antique_ceramic_vase_01", (xx, y + .42, z), 0, .32); P("brass_vase_04", (xx, y - .42, z), 0, .2)
    # counter, tiled front, brass pots behind
    B("ct", (2.9, .6, .05), (0, D_ - 1.25, 1.0), tk, .01, seg=3); B("cb", (2.75, .48, .975), (0, D_ - 1.25, .4875), scan("til", "patterned_terracotta_tiling", .9, "#fff0dc", 1, 1.25, (.2, .6), .3), .01); board("sign", "bazaar", 2.9, .677, (0, D_ - .03, 2.62), 0, (tk, .03, .04)); [B("sf", (2.9, .27, .035), (0, D_ - .14, z), tk, .005) for z in (1.28, 1.78)]
    for i, (n_, h_) in enumerate((("brass_vase_01", .36), ("brass_vase_02", .34), ("brass_vase_03", .3), ("ceramic_vase_02", .28), ("brass_vase_01", .34))): P(n_, (-1.2 + i * .6, D_ - .15, 1.3), i * 40, h_)
    for i in range(7): lathe("jar", [(0, 0), (.065, 0), (.075, .02), (.075, .17), (.055, .2), (.055, .215), (0, .215)], glassm(), 30, (-1.2 + i * .4, D_ - .15, 1.80)); lathe("jc", [(0, .012), (.069, .012), (.07, .11), (0, .13)], plain(f"spice{i % 5}", ["#c8781f", "#8e2d1c", "#d8b04a", "#5b4a2a", "#a9542a"][i % 5], .95, noise=.05), 20, (-1.2 + i * .4, D_ - .15, 1.805)); lathe("jl", [(0, .24), (.06, .238), (.062, .21), (0, .21)], g, 26, (-1.2 + i * .4, D_ - .15, 1.80))
    P("brass_pot_02", (.95, D_ - 1.25, 1.025), 0, scale=.8); P("wooden_bowl_01", (-.95, D_ - 1.25, 1.025), 0, scale=1); [P("food_lime_01", (-.95 + .06 * cos(a), D_ - 1.25 + .06 * sin(a), 1.075), a * 50, scale=1) for a in (0, 2.1, 4.2)]; pitcher(-2.9, D_ - .55, 0, .52); pitcher(-2.35, D_ - .4, 0, .36); palm(2.5, D_ - .45, 1.35, 11, 12, pr=.17)
    [pendant(x, y, z, H_, "cane", q, 26) for x, y, z, q in ((0, 2.3, 2.45, .34), (-.95, 3.9, 2.65, .25), (.95, 4.6, 2.6, .27))]; drape("rug", 1.7, 2.7, picture("kantha", I + "kantha.jpg", .95, I + "kantha_h.jpg", 1), (0, 3.35, .012), 0, (0, 0, 0, 0), .012, 5, .045); [P("wicker_basket_01", (s * 2.9, .55, 0), s * 30, .4) for s in (-1, 1)]; [garl(s) for s in (-1, 1)]
    world("river_walk_1", 1.3, 10); sun(8, 26, 14, "#ffd3a0", .6); portal(0, -.8, 1.4, 1.6, 2.6, 0, 260, "#fff0dc"); [palm(s * 1.5, -2.2, 2.3, 11, 70 + s, True, 0, .28) for s in (-1, 1)]; slab(9, 6, scan("pave", "brick_pavement_02", 2, None, 1, .9), 0, -3.4); light("AREA", (0, 3.4, H_ - .06), 40, "#ffe2bd", 2.5, (0, 0, 0), 3).visible_camera = False
    view("in", (0, 7, 1.7)); return (0, 3.3, 1.6)
def garl(s):
    for z in range(16): lathe("mg", [(0, .026), (.02, .02), (.03, .004), (.022, -.014), (0, -.022)], plain("mar1", "#e8860c", .85) if z % 6 < 4 else plain("mar2", "#f0a81a", .85), 8, (s * .98, .06, 2.62 - z * .048), rot=(z, z * 2, 0))
def tea():
    """under the trees by the road: a bamboo stall, a bench, the kettle on"""
    gd = scan("earth", "dirty_concrete", 2.6, "#c9a27c", .9, .8, (.7, 1), .6); bm = scan("bamb", "fine_grained_wood", .5, "#d6b06d", 1, 1, (.4, .75), .2, own=True); tk = scan("oldw", "wood_table_001", 1.2, "#f2cda6", .9, 1.35, (.45, .85), .4, own=True); g = BRASS(); st = plain("steel", "#c9ccd0", .3, 1, noise=.12); tin = scan("tinr", "damaged_plaster", 1.5, "#7d8f94", .5, .8, (.4, .8), .4)
    g0 = scan("grd", "brick_pavement_02", 2.4, "#ffd9b4", 1, 1.5, (.6, 1), .8); R_ = [(5.6 + .5 * sin(a * 3) + .35 * sin(a * 7 + 1)) for a in [2 * pi * i / 90 for i in range(90)]]; soup("ground", [(R_[i] * cos(2 * pi * i / 90), 1.2 + R_[i] * sin(2 * pi * i / 90), 0) for i in range(90)], [tuple(range(90))], g0)
    for i in range(150):  # the edge disappears into ferns and leaves
        a = 2 * pi * i / 150; q = R_[int(i * 90 / 150)] + rng.uniform(-.35, .9); P(rng.choice(["fern_02", "fern_02", "calathea_orbifolia_01", "shrub_01"]), (q * cos(a), 1.2 + q * sin(a), -.03), rng.uniform(0, 360), rng.uniform(.35, .75))
    def bamboo(a, b, r=.028):
        a, b = V(a), V(b); L = (b - a).length; n = max(2, int(L / .32)); P_ = []
        for i in range(n): P_ += [a.lerp(b, (i + .04) / n), a.lerp(b, (i + .96) / n)]
        tube("bam", P_, lambda t: r * (1 + .09 * (abs((t * (2 * n - 1)) % 2 - 0) < .02)), bm, 14)
        for i in range(1, n): p = a.lerp(b, i / n); d = (b - a).normalized(); tube("nd", [p - d * .008, p + d * .008], r * 1.13, bm, 14)
    Y = 2.55  # the counter
    paint = scan("paintw", "blue_painted_planks", 1.4, "#c4f0e2", .9, 1.5, (.5, .85), .4, rot=(0, pi / 2, 0))
    B("ct", (2.7, .62, .045), (0, Y, .93), tk, .008, seg=3); [B("pl", (.128, .03, .86), (-1.28 + i * .135, Y - .28, .46), paint, .005, (0, 0, rng.uniform(-.01, .01))) for i in range(20)]; [B("sd", (.03, .56, .86), (s * 1.32, Y, .46), tk, .005) for s in (-1, 1)]
    for s in (-1, 1): bamboo((s * 1.5, Y - .42, 0), (s * 1.5, Y - .42, 2.25), .034); bamboo((s * 1.5, Y + 1.35, 0), (s * 1.5, Y + 1.35, 2.62), .034); bamboo((s * 1.5, Y - 1.0, 2.13), (s * 1.5, Y + 1.6, 2.72), .026)
    for y, z in ((-.95, 2.15), (-.42, 2.28), (.45, 2.48), (1.35, 2.68)): bamboo((-1.8, Y + y, z), (1.8, Y + y, z), .022)
    n = 60; soup("roof", [(-1.95 + 3.9 * i / n, Y + y, z + .045 + .016 * cos(i * pi / 1.5)) for y, z in ((-1.12, 2.14), (1.55, 2.75)) for i in range(n + 1)], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], tin, None, None, True).modifiers.new("s", "SOLIDIFY").thickness = .004
    [B("sf", (2.6, .24, .03), (0, Y + 1.22, z), tk, .005) for z in (1.15, 1.55, 1.95)]; [B("bkw", (.2, .018, 2.2), (-1.4 + i * .2, Y + 1.37, 1.2), tk, .004) for i in range(15)]
    for z in (1.165, 1.565, 1.965):
        for i in range(9):
            x = -1.14 + i * .285; h = .2; lathe("jar", [(0, 0), (.075, 0), (.085, .02), (.085, .15), (.06, .18), (.06, .195), (0, .195)], glassm(), 28, (x, Y + 1.2, z)); lathe("bis", [(0, .01), (.078, .01), (.08, .02 + .1 * rng.random() + .02), (0, .14)], plain(f"spice{(i * 3 + int(z * 9)) % 5}", ["#c8781f", "#8e2d1c", "#d8b04a", "#caa06a", "#a9542a"][(i * 3 + int(z * 9)) % 5], .95, noise=.05), 16, (x, Y + 1.2, z)); lathe("jl", [(0, .225), (.066, .222), (.068, .19), (0, .19)], plain(f"lid{i % 3}", ["#b3261e", "#1f5f8b", "#d8a21c"][i % 3], .45), 24, (x, Y + 1.2, z))
    # stove, kettles, glasses
    lathe("stv", [(0, 0), (.17, 0), (.185, .03), (.185, .15), (.16, .17), (.12, .17), (.11, .1), (0, .08)], TERRA(), 40, (.62, Y + .02, .952)); lathe("emb", [(0, .02), (.1, .02), (0, .035)], glow("#ff5a1c", 12), 20, (.62, Y + .02, 1.03)); light("POINT", (.62, Y - .05, 1.09), 4, "#ff7a30", .05)
    def kettle(x, y, z, k=1, m=st):
        e = empty("ket", (x, y, z)); e.scale = (k,) * 3; lathe("kb", [(0, 0), (.12, 0), (.135, .015), (.14, .06), (.12, .13), (.075, .175), (.06, .18), (.06, .19), (0, .205)], m, 48, parent=e); lathe("kk", [(0, .03), (.012, .025), (.014, .012), (.006, 0)], BLACK(), 14, (0, 0, .2), parent=e); tube("sp", [(.115, 0, .06), (.185, 0, .1), (.215, 0, .175), (.245, 0, .195)], lambda t: .024 - .012 * t, m, 14, 6, parent=e); tube("hd", [(-.1, 0, .16), (-.09, 0, .27), (0, 0, .31), (.09, 0, .27), (.1, 0, .16)], .007, m, 10, 6, parent=e); return e
    kettle(.62, Y + .02, 1.12, 1.15); kettle(1.02, Y + .06, .953, .95, g).rotation_euler = (0, 0, 2.5); glassy = glassm(); cha = plain("cha", "#a3582a", .12, spec=.6)
    def cup(x, y, z, full=True):
        lathe("gl", [(0, 0), (.024, 0), (.026, .004), (.031, .082), (.0296, .082), (.0245, .008), (0, .008)], glassy, 28, (x, y, z)); full and lathe("ch", [(0, .009), (.0243, .009), (.0288, .066), (0, .066)], cha, 26, (x, y, z))
    lathe("tray", [(0, .004), (.2, .004), (.215, .022), (.222, .022), (.205, 0), (0, 0)], st, 48, (-.05, Y - .08, .953)); [cup(-.05 + .115 * cos(a), Y - .08 + .115 * sin(a), .958, k % 3 > 0) for k, a in enumerate((0, 1.05, 2.1, 3.14, 4.2, 5.25))]; cup(-.05, Y - .08, .958)
    lathe("cj", [(0, 0), (.1, 0), (.11, .02), (.11, .2), (.08, .24), (.08, .255), (0, .255)], glassy, 34, (-.62, Y, .953)); lathe("cjb", [(0, .01), (.1, .01), (.102, .17), (0, .19)], plain("spice3", "#caa06a", .95, noise=.05), 20, (-.62, Y, .953)); lathe("cjl", [(0, .29), (.085, .285), (.088, .25), (0, .25)], plain("lid0", "#b3261e", .45), 30, (-.62, Y, .953)); P("croissant", (-.95, Y - .05, .953), 40, scale=1) if 0 else None
    for i in range(9): lathe("bn", [(0, 0), (.035, .004), (.045, .025), (.03, .048), (0, .054)], plain("bun", "#c98a45", .55, coat=.3, noise=.1), 20, (-.98 + (i % 3) * .085, Y - .1 + (i // 3) * .085, .957))
    f_ = light("AREA", (0, .5, 2.25), 85, "#ffd9ae", 1.9, (radians(76), 0, 0), .7); f_.visible_camera = False; f_.visible_glossy = False  # the open sky in front of the stall
    for i in range(16): x = -.7 + i * .11; tube("ws", [(x, Y - .86, 2.13), (x, Y - .86, 2.02)], .0012, BLACK(), 4); B("pk", (.085, .012, .16), (x, Y - .86, 1.94 - .02 * (i % 2)), plain(f"pk{i % 4}", ["#c0392b", "#e0a526", "#2b6a4d", "#2d5f96"][i % 4], .3), .003, (0, 0, .1 * (i % 3 - 1)))
    pendant(.15, Y - .15, 1.93, 2.42, "bulb", .1, 60, "#ffb466") ; lathe("bl", [(0, .05), (.018, .045), (.036, .01), (.03, -.025), (0, -.042)], glow("#ffc074", 26), 20, (.15, Y - .15, 1.95))
    board("sign", "tea", 2.5, .7, (0, Y - 1.08, 2.62), 0, (tk, .025, .035)); board("now", "now", .74, .962, (-2.2, 2.1, 1.5), 22, (tk, .022, .03)); [bamboo((-2.2 + q * .3, 2.1 + q * .12 + .03, 0), (-2.2 + q * .3, 2.1 + q * .12 + .03, 1.95), .018) for q in (-1, 1)]; view("now", (-2.2, 2.1, 1.48), 32, .55)
    # benches and the little table in front of you
    def bench(x, y, L, rot=0, h=.44): e = empty("bn", (x, y, 0)); e.rotation_euler = (0, 0, radians(rot)); [B("bt", (L, .125, .035), (0, q * .135, h), tk, .007, parent=e) for q in (-1, 0, 1)]; [bar((s * (L / 2 - .15), q * .15, 0), (s * (L / 2 - .15), q * .11, h - .02), .05, .05, tk, e) for s in (-1, 1) for q in (-1, 1)]; [bar((s * (L / 2 - .15), -.13, .2), (s * (L / 2 - .15), .13, .2), .035, .03, tk, e) for s in (-1, 1)]
    bench(0, -.35, 1.9); bench(2.35, 1.1, 1.7, 78); bench(-2.6, .4, 1.6, -70); table(.12, .78, 1.05, .5, .5, 0, tk, .045); cup(-.12, .72, .5); cup(.1, .86, .5); lathe("pl", [(0, .004), (.07, .004), (.09, .016), (.093, .016), (.075, 0), (0, 0)], plain("mel", "#e8e2d2", .3), 40, (.36, .74, .5)); [lathe("bn", [(0, 0), (.035, .004), (.045, .025), (.03, .048), (0, .054)], MT["bun"], 20, (.36 + q, .74, .504)) for q in (-.035, .04)]; view("cup", (.0, .78, .55), 36, .25)
    for x, y, h_, rz, t_ in ((-4.6, 5.6, 7.5, 20, "island_tree_01"), (4.9, 5.4, 7.2, 130, "island_tree_02"), (3.9, -4.6, 7.5, 240, "island_tree_01"), (-5.4, -3.2, 6.8, 90, "island_tree_02")): P(t_, (x, y, -.05), rz, h_)
    [palm(x, y, h_, 13, int(x * 10) + 90, False, 0) for x, y, h_ in ((-3.4, 4.6, 2.4), (3.3, 4.4, 2.1), (-4.6, 1.8, 2.0), (4.5, 2.4, 2.4), (-2.4, -3.6, 2.2), (1.7, -4.4, 2.3))]
    for q in range(3):  # fairy lights
        a, b = [((-4.4, 5.0, 3.6), (1.8, Y - .95, 2.5)), ((4.6, 5.0, 3.6), (-1.8, Y - .95, 2.5)), ((-4.8, -2.8, 3.4), (4, -3.8, 3.5))][q]; N2 = 26
        P_ = [V(a).lerp(V(b), i / N2) - V((0, 0, .55 * sin(pi * i / N2))) for i in range(N2 + 1)]; tube("w", P_, .004, BLACK(), 5); [lathe("fb", [(0, 0), (.012, -.01), (.022, -.036), (.016, -.056), (0, -.064)], glow("#ffbf73", 22), 10, p_) for p_ in P_[1:-1]]
    world("river_walk_1_4k", 1.15, 165); sun(-32, 27, 15, "#ffcf98", .8); light("AREA", (0, .6, 3.0), 60, "#ffe9cf", 2.5).visible_camera = False
    view("in", (.02, 3.0, 1.22)); return (0, -.3, 1.22)
def plant_out(x, y, n=5):
    """something green outside the window, so the light comes through leaves"""
    for i in range(n): palm(x + rng.uniform(-.6, .6), y + (i - n / 2) * 1.1, rng.uniform(1.6, 2.8), 11, i + 20, False, -.6)

# ---------------------------------------------------------------- the camera
def camera(eye, look=None, fov=60, pano=False):
    c = bpy.data.cameras.new("c"); o = bpy.data.objects.new("c", c); link(o); o.location = eye; bpy.context.scene.camera = o
    if pano: c.type = "PANO"; c.panorama_type = "EQUIRECTANGULAR"; o.rotation_euler = (pi / 2, 0, 0)
    else: o.rotation_euler = (V(look) - V(eye)).to_track_quat("-Z", "Y").to_euler(); c.angle = radians(fov)
    return o
def setup(w, h, spp, ex=0, denoise=True):
    sc = bpy.context.scene; r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; cy = sc.cycles; cy.samples = spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .04; cy.adaptive_min_samples = min(spp, 12); cy.max_bounces = 7; cy.diffuse_bounces = 4; cy.glossy_bounces = 3; cy.transparent_max_bounces = 40; cy.sample_clamp_indirect = 6; cy.caustics_reflective = cy.caustics_refractive = False; cy.blur_glossy = 1
    cy.use_denoising = denoise; cy.denoiser = "OPENIMAGEDENOISE"; cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"; cy.denoising_prefilter = "ACCURATE"; cy.use_auto_tile = True; cy.tile_size = 2048; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = ex; r.use_persistent_data = True; return sc
EXPO = dict(home=.2, cinema=2.0, studio=1.3, iba=.35, tribhuj=.55, events=.1, ads=.25, bazaar=.1, tea=.4)
if __name__ == "__main__":
    import time; t0 = time.time(); n = sys.argv[1]; reset(); eye = globals()[n](); settle(); print("## built", n, round(time.time() - t0, 1), sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH" and not o.hide_render), flush=True)
    if "--look" in sys.argv:
        q = [float(x) for x in sys.argv[sys.argv.index("--look") + 1:] if x.lstrip("-").replace(".", "").isdigit()]; spp = int(os.environ.get("SPP", 12)); ex = EXPO.get(n, 0) + float(os.environ.get("EX", 0)); yaws = q or [0]
        for a in yaws:
            c = camera(eye, (eye[0] + sin(radians(a)), eye[1] + cos(radians(a)), eye[2] - .1), 78); sc = setup(720, 460, spp, ex); sc.render.filepath = f"{W}/int/l_{n}_{int(a)}.jpg"; sc.render.image_settings.file_format = "JPEG"; t1 = time.time(); bpy.ops.render.render(write_still=True); print("## look", a, round(time.time() - t1, 1), flush=True)
        os._exit(0)
    import json, base64, numpy as np
    dark = "--dark" in sys.argv; tag = n + ("_d" if dark else ""); ex = EXPO.get(n, 0) + (.7 if dark else 0); OUT = W + "/out"; web = lambda v: [round(v[0], 3), round(v[2], 3), round(-v[1], 3)]
    def lamps(on):
        """the power cut: every lamp and screen off, the oil lamp and the moon left"""
        O = globals().get("OIL", [])
        for o in bpy.data.objects:
            if o.type == "LIGHT": o.hide_render = (not on) if o not in O else on
        for m in bpy.data.materials:
            b = m.node_tree and m.node_tree.nodes.get("Principled BSDF")
            if b and b.inputs["Emission Strength"].default_value > 0 and not m.name.startswith("glow#9fc") : b.inputs["Emission Strength"].default_value *= (m in O) == (not on)
    if n == "studio": lamps(not dark)
    def grab(w, h, spp, file=None, q=90, depth=False):
        sc = setup(w, h, spp, ex, not depth); sc.render.filepath = file or W + "/int/z.exr"; f = sc.render.image_settings
        f.file_format = "PNG" if not depth else "OPEN_EXR"
        if depth: sc.cycles.samples = 1; sc.cycles.use_adaptive_sampling = False
        bpy.ops.render.render(write_still=True)
    t1 = time.time(); K = float(os.environ.get("K", 1)); PW = int(6144 * K); part = os.environ.get("PART", "all")
    if part in ("all", "pano"):
        camera(eye, pano=True); grab(PW, PW // 2, int(os.environ.get("SPP", 24)), f"{OUT}/pano_{tag}.png"); print("## pano", tag, round(time.time() - t1), flush=True)
    if part in ("all", "rest"):
        # how far everything is, for a little true parallax when you move
        ow = bpy.context.scene.world; dg = bpy.context.evaluated_depsgraph_get(); GW, GH = 384, 192; D = np.zeros((GH + 1, GW), np.float32)
        for j in range(GH + 1):
            for i_ in range(GW):
                th, ph = pi * j / GH, 2 * pi * i_ / GW - pi; d = V((sin(th) * sin(ph), sin(th) * cos(ph), cos(th))); hit = bpy.context.scene.ray_cast(dg, V(eye) + d * .05, d); D[j, i_] = min(40, (hit[1] - V(eye)).length) if hit[0] else 40
        bd = []
        for c in list(bpy.data.objects):
            if c.type == "CAMERA": bpy.data.objects.remove(c)
        for k, e, w, h, mt in BOARDS:  # each board again, straight on and sharp
            M = e.matrix_world; c = bpy.data.cameras.new("c"); o = bpy.data.objects.new("c", c); link(o); c.type = "ORTHO"; c.ortho_scale = max(w, h); c.clip_start = .001; o.matrix_world = M @ Matrix.Translation((0, -.04 - mt, 0)) @ Matrix.Rotation(pi / 2, 4, "X"); bpy.context.scene.camera = o
            px = min(1400, max(420, int(max(w, h) / max(.6, (M.translation - V(eye)).length * .62) * 1500))); a, b = (px, round(px * h / w)) if w >= h else (round(px * w / h), px); f = f"{tag}_{k}"; grab(int(a * K), int(b * K), 32, f"{OUT}/bd_{f}.png"); q = [web(M @ V(p)) for p in ((-w / 2, -mt - .004, -h / 2), (w / 2, -mt - .004, -h / 2), (w / 2, -mt - .004, h / 2), (-w / 2, -mt - .004, h / 2))]; bd.append([k, q])
        fans = []
        if FANS and not dark: pass
        D8 = (np.clip(D, 0, 40) / 40 * 65535).astype(np.uint16); json.dump(dict(eye=web(eye), depth=base64.b64encode(D8.tobytes()).decode(), dw=GW, dh=GH + 1, boards=bd, views={k: [web(v[0]), v[1], v[2]] for k, v in VIEWS.items()}, fans=[web(f) for f in FANS]), open(f"{OUT}/room_{tag}.json", "w")); print("## rest", tag, round(time.time() - t1), len(bd), flush=True)
