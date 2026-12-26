"""Street animals: python animals.py <folder of .glb> <name>... -> out/an_<name>.npz. Every frame is stored as a shape, so dozens can move at once.
Models are CC-BY from Sketchfab, credited in the README."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np; from lib import *
from PIL import Image; from math import ceil, sqrt
# file, clip, first, last, frames kept, height in metres (or length when negative), triangles, turn, tint
A = dict(dog=("0972e51c873e4956a5da30e7668cd5d5", None, 0, 29, 24, .60, 1900, 0, (1, .93, .85)), dogsit=("9abfce885a834399b2c3ccaed51cd474", "sitting", 0, 288, 40, .60, 2200, 0, (1, .92, .82)), doglie=("9abfce885a834399b2c3ccaed51cd474", "play_dead", 90, 120, 2, .22, 1500, 0, (1, .92, .82)),
         cat=("fc6e597a81ce4dc291dcca6a9e6888ba", None, 0, 40, 24, .30, 1700, 0, (1, 1, 1)), cow=("cfacf56db7934b6cb7382fd1c3e428f1", "Walk", 0, 0, 30, 1.35, 2200, 0, (.95, .78, .62)), coweat=("cfacf56db7934b6cb7382fd1c3e428f1", "Eat", 0, 0, 40, 1.35, 2200, 0, (.95, .78, .62)),
         crow=("d5a9b0df4da3493688b63ce42c8a83e2", None, 0, 252, 126, -.46, 900, 0, (1, 1, 1)), pigeon=("5884a0f5200c44ceaa7d0399bea577f9", None, 0, 56, 28, -.34, 900, 0, (.72, .75, .82)))
TURN = dict(dog=90, cow=90, coweat=90); TIP = dict(cow=90, coweat=90)
def make(name, folder):
    f, clip, a, b, n, size, cap, turn, tint = A[name]; reset(); bpy.ops.import_scene.gltf(filepath=f"{folder}/{f}.glb"); sc = bpy.context.scene
    if clip:
        act = next(x for x in bpy.data.actions if clip.lower() in x.name.lower())
        for o in sc.objects:
            if o.animation_data and (o.animation_data.action or o.animation_data.nla_tracks):
                for t in list(o.animation_data.nla_tracks): t.mute = True
                o.animation_data.action = act
                if act.slots: o.animation_data.action_slot = act.slots[0]
        if not b: a, b = [int(x) for x in act.frame_range]
    ms = [o for o in sc.objects if o.type == "MESH" and not o.name.startswith("Icosphere") and not o.hide_render]
    print("##", name, [(x.name, tuple(int(q) for q in x.frame_range)) for x in bpy.data.actions][:9], [(o.name, len(o.data.polygons), [m.name for m in o.data.materials if m]) for o in ms][:7], flush=True); frames = []
    for i in range(n):
        x = a + (b - a) * i / n; sc.frame_set(int(x), subframe=x - int(x)); dg = bpy.context.evaluated_depsgraph_get(); vs = []
        for o in ms: e = o.evaluated_get(dg); m = e.to_mesh(); c = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", c); M = np.array(e.matrix_world, np.float32); vs.append(c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); e.to_mesh_clear()
        frames.append(np.concatenate(vs))
    X = np.stack(frames)
    if name in TIP: X = np.stack([X[..., 0], X[..., 2], -X[..., 1]], -1)
    T_, U_, off, G_ = [], [], 0, []; atl = Image.new("RGB", (512, 512), (120, 110, 100)); ims = []
    for o in ms:
        d = o.data; d.calc_loop_triangles(); uv = d.uv_layers[0].data if d.uv_layers else None; mi = []
        for m in d.materials:
            im = next((q.image for q in m.node_tree.nodes if q.type == "TEX_IMAGE" and q.image and any(l.to_socket.name in ("Base Color", "Color", "A", "B") for l in q.outputs[0].links)), None) if m else None; bs = next((q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"), None) if m else None; col = tuple(bs.inputs["Base Color"].default_value[:3]) if bs else (.5, .5, .5); key = im.name if im else str(col)
            if key not in [k for k, _ in ims]:
                if im: p = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(p); pic = Image.fromarray((np.clip(p.reshape(im.size[1], im.size[0], -1)[::-1, :, :3], 0, 1) * 255).astype(np.uint8))
                else: pic = Image.new("RGB", (16, 16), tuple(int(255 * max(0, min(1, c)) ** (1 / 2.2)) for c in col))
                ims.append((key, pic))
            mi.append([k for k, _ in ims].index(key))
        for t in d.loop_triangles: T_.append([v + off for v in t.vertices]); U_.append([(uv[l].uv[:] if uv else (0, 0)) for l in t.loops]); G_.append(mi[t.material_index] if mi else 0)
        off += len(d.vertices)
    T_, U_, G_ = np.array(T_), np.array(U_, np.float32), np.array(G_); k = len(ims); q = ceil(sqrt(k)); cell = 512 // q
    for i, (_, p) in enumerate(ims): atl.paste(p.resize((cell, cell), Image.LANCZOS), ((i % q) * cell, (i // q) * cell))
    U_ = np.clip(U_ % 1.00001, .004, .996); U_[..., 1] = 1 - U_[..., 1]; U_ = (U_ + np.stack([G_ % q, G_ // q], 1)[:, None]) / q; atl = Image.fromarray(np.clip(np.asarray(atl).astype(float) * np.array(tint), 0, 255).astype(np.uint8))
    d = bpy.data.meshes.new("r"); d.from_pydata(X[0].tolist(), [], T_.tolist()); uvl = d.uv_layers.new(name="u"); uvl.data.foreach_set("uv", U_.reshape(-1)); o = bpy.data.objects.new("r", d); sc.collection.objects.link(o); L = (X[0].max(0) - X[0].min(0)).max(); bm = bmesh.new(); bm.from_mesh(d); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=L * 1e-4); bm.to_mesh(d); bm.free()
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1, cap / len(d.polygons)); m.use_collapse_triangulate = True; bpy.context.view_layer.update(); d2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); V0 = np.array([v.co[:] for v in d2.vertices], np.float32)
    from mathutils import kdtree; used = np.unique(T_); kd = kdtree.KDTree(len(used)); [kd.insert(X[0][i], int(i)) for i in used]; kd.balance(); near = np.array([[j for _, j, _ in kd.find_n(v, 3)] for v in V0]); dist = np.linalg.norm(X[0][near] - V0[:, None], axis=2) + L * 1e-5; w = 1 / dist; w /= w.sum(1, keepdims=True)
    Y = V0[None] + ((X[:, near] - X[0][near][None]) * w[None, :, :, None]).sum(2); vi = np.array([p.vertices[:] for p in d2.polygons]); uv2 = np.array([[d2.uv_layers[0].data[l].uv[:] for l in p.loop_indices] for p in d2.polygons], np.float32)
    N_ = np.zeros_like(Y); fn = np.cross(Y[:, vi[:, 1]] - Y[:, vi[:, 0]], Y[:, vi[:, 2]] - Y[:, vi[:, 0]])
    for i in range(3): np.add.at(N_, (slice(None), vi[:, i]), fn)
    N_ /= np.maximum(np.linalg.norm(N_, axis=2, keepdims=True), 1e-9); ids, inv = np.unique(np.concatenate([vi.reshape(-1, 1), np.round(uv2.reshape(-1, 2), 3)], 1), axis=0, return_inverse=True); v0 = ids[:, 0].astype(int); Y, N_ = Y[:, v0], N_[:, v0]; lo, hi = Y[0].min(0), Y[0].max(0); s = size / (hi[2] - lo[2]) if size > 0 else -size / max(hi[0] - lo[0], hi[1] - lo[1]); ce = (lo + hi) / 2; ce[2] = Y[..., 2].min(); Y = (Y - ce) * s; tt = radians(TURN.get(name, 0)); R = np.array([[cos(tt), -sin(tt), 0], [sin(tt), cos(tt), 0], [0, 0, 1]], np.float32); Y, N_ = Y @ R.T, N_ @ R.T
    np.savez(f"{W}/out/an_{name}.npz", Y=Y.astype(np.float32), N=N_.astype(np.float32), U=ids[:, 1:].astype(np.float32), T=inv.ravel().astype(np.int32), sec=(b - a) / sc.render.fps); atl.save(f"{W}/out/an_{name}.png"); print("## ok", name, Y.shape, len(inv) // 3, "sec", round((b - a) / sc.render.fps, 2), (hi - lo).round(2), flush=True)
    # look: from above-side, first and middle frames
    for x in list(sc.objects): bpy.data.objects.remove(x)
    m = mat("a" + name, rough=.8, art=f"{W}/out/an_{name}.png")
    for j, k in enumerate((0, n // 3, 2 * n // 3)): d = bpy.data.meshes.new("s"); d.from_pydata((Y[k] + (0, 0, 0)).tolist(), [], inv.reshape(-1, 3).tolist()); u = d.uv_layers.new(name="UVMap"); u.data.foreach_set("uv", np.stack([ids[inv.ravel(), 1], 1 - ids[inv.ravel(), 2]], 1).astype(np.float32).ravel()); o = bpy.data.objects.new("s", d); sc.collection.objects.link(o); L = float(np.abs(Y).max()) * 2.2; o.location.x = (j - 1) * L; d.materials.append(m)
    world(color="#b9c4cf", strength=1); light("SUN", (0, 0, 5), 3, "#fff0dd", .1, (radians(50), radians(10), radians(-30))); shot(W + f"/int/an_{name}.jpg", (L * .8, -L * 2.2, L * .9), (0, 0, L * .2), 58, 420, 170, 8)
if __name__ == "__main__": 
    for n in sys.argv[2:]: make(n, sys.argv[1])
