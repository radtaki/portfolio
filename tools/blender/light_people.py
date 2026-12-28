"""python light_people.py <people...>  Makes the light bodies (phones, and people far away) again from the full ones, and marks trousers worn under a kurta"""
import sys, numpy as np; from crowd import *
def trousers(V, T, K):
    """cloth pieces that reach the ankles, on people whose other clothes end higher, get part number 6"""
    _, w = np.unique(np.round(V, 4), axis=0, return_inverse=True); w = w.ravel(); f = T.reshape(-1, 3); f = f[K[f[:, 0]] == 1]; r = np.arange(w.max() + 1)
    while True:
        m = r[w[f]].min(1); q = r.copy(); [np.minimum.at(q, w[f[:, i]], m) for i in range(3)]; q = q[q]
        if (q == r).all(): break
        r = q
    c = r[w]; K = K.copy()
    for k in np.unique(c[f[:, 0]]):
        s = (c == k) & (K == 1)
        if s.sum() > 20 and V[s, 2].min() < .22: K[s] = 6
    return K
for n in sys.argv[1:]:
    p = f"{W}/out/ch_{n}.npz"; d = dict(np.load(p)); reset(); K = np.where(d["K0"] == 6, 1, d["K0"]); T = d["T0"].reshape(-1, 3); w = np.zeros((len(K), len(BONES)), np.float32); np.put_along_axis(w, d["I0"].astype(int)[:, ::-1], d["W0"][:, ::-1] / 255., 1)
    area = lambda V, T: np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1).sum() / 2
    l = lighten(None, d["V0"], T, d["U0"], w, K, 5200, .35); kept = area(l["V"], l["T"].reshape(-1, 3)) / area(d["V0"], T); d.update({k + "1": v for k, v in l.items()})
    if n in ("panjabi", "panjabi2", "salwar"): d["K0"], d["K1"] = trousers(d["V0"], T, K), trousers(l["V"], l["T"], l["K"])
    np.savez(p, **d); print("##", n, len(l["V"]), len(l["T"]) // 3, "cloth and skin kept", round(float(kept), 3), "trousers", int((d["K0"] == 6).sum()), int((d["K1"] == 6).sum()), flush=True)
