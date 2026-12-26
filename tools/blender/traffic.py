"""The rest of the traffic: python traffic.py rick|cng|cycle -> out/tr_<name>.npz. Light copies: one mesh, one picture.
Part numbers let the wheels turn: 0 body, 1 front wheel, 2 rear wheels, 3 pedals"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *; import numpy as np, json, zlib, base64; from PIL import Image
PUB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../public/world/")
def unsqueeze(path):
    j = json.load(open(path)); b = np.frombuffer(zlib.decompress(base64.b64decode(j["bin"])), np.uint8)
    def read(off, k, n, c): z = sum(b[off + i * n * c:off + (i + 1) * n * c].astype(np.int64) << (8 * i) for i in range(k)).reshape(c, n); d = (z >> 1) ^ -(z & 1); return np.cumsum(d, 1).T
    for p in j["parts"].values():
        if "a" in p and "i" in p and p["i"]: p["d"] = {a[0]: read(p["off"][i], p["k"][i], p["n"], a[2]) for i, a in enumerate(p["a"])}; p["ix"] = read(p["off"][-1], p["k"][-1], p["i"], 1).ravel()
    return j
class Atlas:
    """pictures and flat colours side by side in one image"""
    def __init__(s): s.im = Image.new("RGB", (1024, 1024), (128, 128, 128)); s.cell = {}; s.x = s.y = s.row = 0; s.nc = 0
    def flat(s, rgb, tag=""):
        k = ("f", tuple(round(c, 3) for c in rgb), tag)
        if k not in s.cell: i = s.nc; s.nc += 1; x, y = (i % 32) * 32, 992 - (i // 32) * 32; s.im.paste(tuple(int(255 * min(1, max(0, c)) ** (1 / 2.2)) for c in rgb), (x, y, x + 32, y + 32)); s.cell[k] = (x + 16, y + 16, 0, 0)
        return s.cell[k]
    def pic(s, key, im, w, h):
        if key not in s.cell:
            if s.x + w > 1024: s.x = 0; s.y += s.row; s.row = 0
            s.im.paste(im.convert("RGB").resize((w, h), Image.LANCZOS), (s.x, s.y)); s.cell[key] = (s.x + 1, s.y + 1, w - 2, h - 2); s.x += w; s.row = max(s.row, h)
        return s.cell[key]
def save(name, V_, U_, T_, K_, M_, piv, atl, cap, look=(2.6, -3.2, 1.6)):
    """V points, U (picture place), T triangles, K part, M (shine 0..1), reduces to cap triangles and works out soft shadow"""
    out = []; tot = len(T_); outV = []
    for k in np.unique(K_):
        for sh in (0, 1):
            sel = (K_[T_[:, 0]] == k) & ((M_[T_[:, 0]] > .5) == bool(sh)); t = T_[sel]
            if not len(t): continue
            ids, inv = np.unique(t, return_inverse=True); inv = inv.reshape(-1, 3); d = bpy.data.meshes.new("q"); d.from_pydata(V_[ids].tolist(), [], inv.tolist()); u = d.uv_layers.new(name="u"); u.data.foreach_set("uv", U_[t].astype(np.float32).ravel()); o = bpy.data.objects.new("q", d); link(o); bm = bmesh.new(); bm.from_mesh(d); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0006); bm.to_mesh(d); bm.free(); m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1, cap * len(t) / tot * (1.0) / len(d.polygons)); m.use_collapse_triangulate = True; apply(o); d = o.data
            for p in d.polygons: p.use_smooth = True
            sharp(o, 42); d = o.data; n = len(d.loops); vi = np.empty(n, np.int32); d.loops.foreach_get("vertex_index", vi); co = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get("co", co); co = co.reshape(-1, 3); nr = np.empty(n * 3, np.float32); d.corner_normals.foreach_get("vector", nr); uv = np.empty(n * 2, np.float32); d.uv_layers[0].data.foreach_get("uv", uv); out.append(np.concatenate([co[vi], nr.reshape(-1, 3), uv.reshape(-1, 2), np.full((n, 1), k), np.full((n, 1), sh)], 1)); bpy.data.objects.remove(o)
    A = np.concatenate(out); key = np.round(A, 3); _, f, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); B = A[f]; T2 = inv.ravel().reshape(-1, 3); fl = T2.ravel(); _, fi = np.unique(fl, return_index=True); od = fl[np.sort(fi)]; rn = np.empty(len(B), np.int64); rn[od] = np.arange(len(od)); B = B[od]; T2 = rn[fl].reshape(-1, 3)
    from mathutils.bvhtree import BVHTree; bt = BVHTree.FromPolygons(B[:, :3].tolist(), T2.tolist()); r = random.Random(1); dirs = [V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(.3, 1))).normalized() for _ in range(24)]; ao = []
    for b in B:
        n = V(b[3:6].tolist()); p = V(b[:3].tolist()) + n * .01; hit = tot_ = 0
        for x in dirs:
            if x.dot(n) > .05: tot_ += 1; hit += bt.ray_cast(p, x, .7)[0] is not None or (x.z < -.05 and p.z / -x.z < .7)
        ao.append(1 - hit / max(1, tot_))
    np.savez(f"{W}/out/tr_{name}.npz", V=B[:, :3], N=B[:, 3:6], U=B[:, 6:8], K=B[:, 8].astype(np.uint8), M=B[:, 9].astype(np.uint8), A=np.round(np.array(ao) * 255).astype(np.uint8), T=T2.ravel(), P=np.array(piv, float)); atl.im.save(f"{W}/out/tr_{name}.png"); print("##", name, tot, "->", len(T2), len(B), "box", B[:, :3].min(0).round(2), B[:, :3].max(0).round(2), flush=True)
    d = bpy.data.meshes.new("s"); d.from_pydata(B[:, :3].tolist(), [], T2.tolist()); u = d.uv_layers.new(name="UVMap"); uu = B[T2.ravel(), 6:8].copy(); uu[:, 1] = 1 - uu[:, 1]; u.data.foreach_set("uv", uu.astype(np.float32).ravel()); [setattr(p, "use_smooth", True) for p in d.polygons]; o = bpy.data.objects.new("s", d); link(o); d.materials.append(mat("t" + name, rough=.45, art=f"{W}/out/tr_{name}.png"))
    for x in bpy.data.objects: x.hide_render = x is not o and x.type == "MESH"
    world(color="#b9c4cf", strength=1); light("SUN", (0, 0, 5), 3, "#fff0dd", .05, (radians(50), radians(10), radians(-30))); shot(W + f"/int/tr_{name}.jpg", look, (0, 0, .85), 48, 520, 420, 16); shot(W + f"/int/tr_{name}_b.jpg", (-look[0], -look[1], look[2]), (0, 0, .85), 48, 520, 420, 16)
def rick():
    j = unsqueeze(PUB + "rickshaw.json"); tl = json.load(open(PUB + "tex.json")); atl = Atlas(); at_ = {}; V_, U_, T_, K_, M_ = [], [], [], [], []; off = 0; part = dict(wheel_F=1, wheel_L=2, wheel_R=2, crank=3, pedal_L=3, pedal_R=3); SZ_ = dict(canopy=(512, 256), rear=(384, 256), side=(256, 256), apron=(256, 128), flap=(256, 256), strip=(256, 64), lining=(128, 64), spade=(64, 64), gamcha=(128, 128), plate=(128, 64))
    for n in j["nodes"]:
        q, a = n, np.zeros(3)
        while q: a += q["at"]; q = next((x for x in j["nodes"] if x["n"] == q["p"]), None)
        p = j["parts"][n["n"]]; co = p["d"]["position"] / 65535 * p["q"] + np.array(p["o"]) + a; uv = p["d"]["uv"] * p["us"]
        if n["n"] in ("tassels",): continue
        for mname, s0, c in p["g"]:
            if mname == "gamcha": continue  # and no names on the others: only one rickshaw is Taki's
            if mname in ("rear", "plate", "spade"): mname = "apron"
            m = j["mats"][mname]; ix = p["ix"][s0:s0 + c]; f = tl["tex"].get(m.get("map", "")) if mname in SZ_ else None; col = m["c"]
            if f: x, y, w, h = atl.pic(mname, Image.open(PUB + "tex/" + f), *SZ_[mname]); u = uv[ix]; u = u - np.floor(u.reshape(-1, 3, 2).min(1)).repeat(3, 0); u = np.clip(u, 0, 1); u = np.stack([(x + u[:, 0] * w) / 1024, (y + u[:, 1] * h) / 1024], 1)
            else: 
                if mname == "rubber": col = [.02, .02, .02]
                if m["m"] > .5: col = [min(1, c_ * .8) for c_ in col]
                x, y, _, _ = atl.flat(col); u = np.tile([[x / 1024, y / 1024]], (c, 1))
            V_.append(np.stack([co[ix, 0], -co[ix, 2], co[ix, 1]], 1)); U_.append(u); K_.append(np.full(c, part.get(n["n"], 0))); M_.append(np.full(c, float(m["m"] > .5 or m.get("coat", 0) > .3))); T_.append(np.arange(c).reshape(-1, 3) + off); off += c
    save("rick", np.concatenate(V_), np.concatenate(U_), np.concatenate(T_), np.concatenate(K_), np.concatenate(M_), [(1.5, .355), (0, .355), (.82, .30)], atl, 13000)
def collect(parts, atl):
    """objects -> raw arrays. parts: object -> (part number)"""
    V_, U_, T_, K_, M_ = [], [], [], [], []; off = 0; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    for o, k in parts:
        e = o.evaluated_get(dg); d = e.to_mesh(); d.calc_loop_triangles(); mw = o.matrix_world
        for t in d.loop_triangles:
            m = d.materials[t.material_index]; b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); c = b.inputs["Base Color"].default_value[:3]; art = m.get("art")
            if art: x, y, w, h = atl.pic(art, Image.open(art), *m["artsize"]); u = [((x + d.uv_layers[0].data[l].uv[0] * w) / 1024, (y + (1 - d.uv_layers[0].data[l].uv[1]) * h) / 1024) for l in t.loops]
            else: x, y, _, _ = atl.flat(c); u = [(x / 1024, y / 1024)] * 3
            V_ += [tuple(mw @ d.vertices[v].co) for v in t.vertices]; U_ += u; K_ += [k] * 3; M_ += [float(b.inputs["Roughness"].default_value < .4)] * 3; T_.append((off, off + 1, off + 2)); off += 3
        e.to_mesh_clear()
    return np.array(V_, np.float32), np.array(U_, np.float32), np.array(T_), np.array(K_), np.array(M_)
def text(path, s, w, h, bg, fg, font="DejaVuSans-Bold.ttf"):
    from PIL import ImageDraw, ImageFont; im = Image.new("RGB", (w, h), bg); d = ImageDraw.Draw(im); z = int(h * .62); f = ImageFont.truetype(font, z)
    while d.textlength(s, font=f) > w * .9: z -= 2; f = ImageFont.truetype(font, z)
    d.text((w / 2, h / 2), s, font=f, fill=fg, anchor="mm"); im.save(path); return path
def cng():
    """the green three-wheeler. Forward is +y, the middle of the rear axle is the origin"""
    G, GD, BLK, ST, YL, RED, GLS, RUB, SEAT, WH = (mat(n, c, r) for n, c, r in (("cg", "#0b6b3a", .28), ("cgd", "#07492a", .5), ("cb", "#15161a", .6), ("cs", "#8d949c", .35), ("cy", "#e9b21d", .35), ("cr", "#b01822", .3), ("cgl", "#26343c", .1), ("ru", "#111113", .9), ("cse", "#5a1f1d", .6), ("cw", "#d9dbd6", .3)))
    body = []; B_ = lambda *a, **k: body.append(box(*a, **k)) or body[-1]
    def shell(name, prof, x0, x1, m, t=.02):  # side outline pushed across the width
        o = mesh(name, [(x, y, z) for x in (x0, x1) for y, z in prof], [tuple(range(len(prof))), tuple(range(2 * len(prof) - 1, len(prof) - 1, -1))] + [(i, i + len(prof), (i + 1) % len(prof) + len(prof), (i + 1) % len(prof)) for i in range(len(prof))], m); b = o.modifiers.new("b", "BEVEL"); b.width = .018; b.segments = 3; b.limit_method = "ANGLE"; apply(o); body.append(o); return o
    W2 = .62
    shell("tub", [(-.42, .30), (-.46, .82), (-.30, .84), (.30, .80), (.36, .40), (1.05, .34), (1.05, .28), (-.2, .26)], -W2, W2, G)
    shell("nose", [(1.05, .28), (1.05, .86), (1.30, .98), (1.52, .92), (1.66, .62), (1.60, .42), (1.40, .30)], -.36, .36, G); shell("cowl", [(1.06, .3), (1.06, .84), (1.22, .92), (1.34, .5), (1.28, .3)], -.60, .60, G)
    # roof: a stretched dark cover over bent pipes
    f = lambda u, v: (lambda x, y: (x * (W2 + .015), y, 1.70 - .10 * abs(x) ** 3.2 - .07 * max(0, (-.1 - y) / .4) ** 2 - .10 * max(0, (y - .7) / .5) ** 2))(2 * u - 1, -.48 + 1.70 * v); body.append(solid(grid("roof", f, 18, 20, GD), .025))
    for s in (-1, 1):
        x = s * W2
        for y0, y1 in ((-.44, -.44), (.33, .33), (1.10, 1.22)): body.append(tube("post", [(x * .98, y1, .82 if y0 != 1.10 else .86), (x * .98, (y0 + y1) / 2, 1.25), (x * .97, y0 - (.0 if y0 < 1 else .06), 1.62)], .016, G, 8))
        for z in (.98, 1.12, 1.26, 1.40): body.append(tube("bar", [(x * .985, -.42, z), (x * .985, .33, z)], .006, ST, 6))  # the cage at the passenger's side
        for k in range(7): body.append(tube("bar", [(x * .985, -.38 + k * .11, .82), (x * .985, -.38 + k * .11, 1.60)], .005, ST, 6))
        body.append(tube("rail", [(x * .97, -.46, 1.60), (x * .97, 1.14, 1.60)], .015, G, 8)); B_("arch", (.09, .62, .10), (x * .93, 0, .60), GD, .03, 3); body.append(tube("mirror", [(x * .6, 1.24, .95), (x * 1.0, 1.32, 1.12), (x * 1.08, 1.32, 1.18)], .007, BLK, 6)); B_("mir", (.12, .02, .08), (x * 1.1, 1.32, 1.22), BLK, .01, 2); B_("tail", (.10, .03, .07), (x * .8, -.465, .60), RED, .01, 2); B_("ind", (.05, .03, .05), (x * .6, -.465, .60), YL, .01, 2); B_("hl", (.05, .05, .05), (x * .5, 1.545, .84), YL, .015, 3)
    B_("wind", (1.10, .012, .60), (0, 1.13, 1.27), GLS, .004, 1, rot=(radians(9), 0, 0)); [B_("wfr", s_, l, G, .008, 2, rot=(radians(9), 0, 0)) for s_, l in (((1.18, .03, .035), (0, 1.18, .97)), ((1.18, .03, .035), (0, 1.09, 1.57)), ((.03, .03, .62), (0, 1.135, 1.27)))]
    o = lathe("lamp", [(0, .02), (.09, .02), (.10, 0), (.085, -.03), (0, -.07)], WH, 20, (0, 1.665, .70), "Z"); o.rotation_euler = (radians(-78), 0, 0); body.append(o); o = lathe("rim", [(.10, -.01), (.112, .015), (.10, .03)], ST, 20, (0, 1.66, .70), "Z"); o.rotation_euler = (radians(-78), 0, 0); body.append(o)
    B_("back", (1.16, .05, .62), (0, -.40, 1.12), GD, .02, 3, rot=(radians(-6), 0, 0)); B_("win", (.66, .03, .22), (0, -.437, 1.26), GLS, .02, 2, rot=(radians(-6), 0, 0)); B_("seat", (1.10, .46, .16), (0, -.06, .78), SEAT, .05, 4); B_("seatb", (1.10, .12, .46), (0, -.33, 1.06), SEAT, .05, 4, rot=(radians(-10), 0, 0)); B_("dseat", (.52, .34, .12), (0, .72, .74), BLK, .04, 4); B_("dbase", (.46, .30, .34), (0, .70, .54), GD, .02, 2)
    body.append(tube("bar", [(-.32, 1.02, 1.03), (-.16, 1.13, 1.0), (.16, 1.13, 1.0), (.32, 1.02, 1.03)], .012, BLK, 8)); body.append(tube("col", [(0, 1.13, 1.0), (0, 1.36, .5)], .025, BLK, 8)); B_("bump", (1.24, .05, .07), (0, -.50, .36), BLK, .02, 3); body.append(tube("fbump", [(-.3, 1.52, .40), (-.2, 1.70, .44), (.2, 1.70, .44), (.3, 1.52, .40)], .014, ST, 8))
    def art(path, w, h, n): m = mat(n, "#ffffff", .5); nd = m.node_tree; m["art"] = path; m["artsize"] = (w, h); return m
    P1 = art(text(W + "/out/cng1.png", "PRIVATE", 256, 48, "#0b6b3a", "#ffffff"), 256, 48, "pl1"); P2 = art(text(W + "/out/cng2.png", "DHAKA METRO", 256, 64, "#0b6b3a", "#ffffff"), 256, 64, "pl2")
    mesh_ = plate("plate", .5, .125, P2, (0, -.462, .74), (0, 0, 0)); body.append(mesh_)
    wh = []
    def wheel(k, x, y):
        t = lathe("tyre", [(.13, -.05), (.17, -.055), (.205, -.045), (.215, 0), (.205, .045), (.17, .055), (.13, .05)], RUB, 24, (x, y, .215), "X"); r = lathe("rim", [(0, .02), (.05, .035), (.06, .02), (.125, .03), (.135, .045), (.135, -.045), (.05, -.03), (0, -.03)], ST, 20, (x, y, .215), "X"); wh.extend([(t, k), (r, k)])
        for i in range(4): a = i * pi / 2; wh.append((box("nut", (.012, .04, .04), (x + (.045 if x >= 0 else -.045), y + .08 * cos(a), .215 + .08 * sin(a)), BLK, .003, 1), k))
    wheel(2, -.53, 0); wheel(2, .53, 0); wheel(1, 0, 1.42); body.append(tube("fork", [(0, 1.36, .5), (.09, 1.40, .42), (.09, 1.42, .215)], .018, BLK, 8)); body.append(tube("axle", [(-.5, 0, .215), (.5, 0, .215)], .025, BLK, 8))
    atl = Atlas(); a = collect([(o, 0) for o in body] + wh, atl); save("cng", *a, [(1.42, .215), (0, .215), (0, 0)], atl, 7000, (2.4, 4.0, 1.7))
if __name__ == "__main__": reset(); globals()[sys.argv[1]]()
