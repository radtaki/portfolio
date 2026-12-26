"""How people move: walks and gestures from motion capture (CMU, free to use), and the few poses it lacks, worked out by hand.
python3 moves.py <folder of .bvh> <ch_lungi.npz> -> out/moves.npz: turn of every bone from the rest pose, per frame, plus the hips"""
import sys, numpy as np
from math import *
BONES = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"] + [f"{b}_{s}" for s in "lr" for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")]
IX = {b: i for i, b in enumerate(BONES)}; NB = len(BONES)
PAR = {"spine_01": "pelvis", "spine_02": "spine_01", "spine_03": "spine_02", "neck_01": "spine_03", "head": "neck_01"}
for s in "lr": PAR.update({f"clavicle_{s}": "spine_03", f"upperarm_{s}": f"clavicle_{s}", f"lowerarm_{s}": f"upperarm_{s}", f"hand_{s}": f"lowerarm_{s}", f"thigh_{s}": "pelvis", f"calf_{s}": f"thigh_{s}", f"foot_{s}": f"calf_{s}", f"ball_{s}": f"foot_{s}"})
par = [IX[PAR[b]] if b in PAR else -1 for b in BONES]
if __name__ == "__main__": DIR, REST = sys.argv[1], np.load(sys.argv[2]); H, TL = REST["H"].astype(float), REST["TL"].astype(float)
C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)  # mocap axes -> ours
un = lambda v: v / max(1e-9, np.linalg.norm(v))
def rot(ax, deg):
    a = radians(deg); x, y, z = un(np.array(ax, float)); c, s = cos(a), sin(a); k = 1 - c
    return np.array([[c + x * x * k, x * y * k - z * s, x * z * k + y * s], [y * x * k + z * s, c + y * y * k, y * z * k - x * s], [z * x * k - y * s, z * y * k + x * s, c + z * z * k]])
def between(a, b): a, b = un(a), un(b); v = np.cross(a, b); return np.eye(3) if np.linalg.norm(v) < 1e-6 else rot(v, degrees(atan2(np.linalg.norm(v), a @ b)))
def basis(d, h): d = un(d); h = un(h - d * (h @ d)); return np.stack([d, h, np.cross(d, h)], 1)
def bvh(f):
    T = open(f"{DIR}/{f}.bvh").read().split(); J, st, i = [], [], 0
    while T[i] != "MOTION":
        t = T[i]
        if t in ("ROOT", "JOINT"): J.append(dict(n=T[i + 1], p=st[-1] if st else -1)); nxt = len(J) - 1; i += 1
        elif t == "End": nxt = -9
        elif t == "{": st.append(nxt)
        elif t == "}": st.pop()
        elif t == "OFFSET":
            if st[-1] >= 0: J[st[-1]]["o"] = np.array(T[i + 1:i + 4], float)
            i += 3
        elif t == "CHANNELS": J[st[-1]]["c"] = T[i + 2:i + 2 + int(T[i + 1])]; i += 1 + int(T[i + 1])
        i += 1
    n = int(T[i + 2]); D = np.array(T[i + 6:], float).reshape(n, -1)[1:]; n -= 1; k = 0; G = {}; rest = {}
    for q, j in enumerate(J):
        R = np.tile(np.eye(3), (n, 1, 1))
        for c in j["c"]:
            v = D[:, k]; k += 1
            if "position" in c: continue
            a = np.radians(v); s_, c_ = np.sin(a), np.cos(a); M = np.tile(np.eye(3), (n, 1, 1)); x, y = dict(X=(1, 2), Y=(2, 0), Z=(0, 1))[c[0]]; M[:, x, x] = c_; M[:, y, y] = c_; M[:, x, y] = -s_; M[:, y, x] = s_; R = R @ M
        G[j["n"]] = R if j["p"] < 0 else G[J[j["p"]]["n"]] @ R; rest[j["n"]] = (rest[J[j["p"]]["n"]] if j["p"] >= 0 else 0) + j["o"]
    return D[:, :3], G, rest
MAP = dict(pelvis="Hips", spine_01="LowerBack", spine_02="Spine", spine_03="Spine1", neck_01="Neck1", head="Head")
for s, S in (("l", "Left"), ("r", "Right")): MAP.update({"clavicle_" + s: S + "Shoulder", "upperarm_" + s: S + "Arm", "lowerarm_" + s: S + "ForeArm", "hand_" + s: S + "Hand", "thigh_" + s: S + "UpLeg", "calf_" + s: S + "Leg", "foot_" + s: S + "Foot", "ball_" + s: S + "ToeBase"})
NEXT = dict(upperarm="lowerarm", lowerarm="hand", thigh="calf", calf="foot", foot="ball")
def retarget(f):
    root, G, rest = bvh(f); n = len(root); R = np.zeros((n, NB, 3, 3)); Cr = {k: C @ v for k, v in rest.items()}
    for b, i in IX.items():
        m = MAP[b]; k, _, s = b.partition("_") if b[-2:] in ("_l", "_r") else (b, "", "")
        if k in NEXT: A = between(H[IX[NEXT[k] + "_" + s]] - H[i], Cr[MAP[NEXT[k] + "_" + s]] - Cr[m])
        elif k == "hand": A = between(H[i] - H[IX["lowerarm_" + s]], Cr[m] - Cr[MAP["lowerarm_" + s]])
        elif k == "ball": A = between(H[i] - H[IX["foot_" + s]], Cr[m] - Cr[MAP["foot_" + s]])
        else: A = np.eye(3)
        R[:, i] = C @ G[m] @ C.T @ A
    leg = lambda q: np.linalg.norm(q[0] - q[1]) + np.linalg.norm(q[1] - q[2]); k = leg([H[IX[b]] for b in ("thigh_l", "calf_l", "foot_l")]) / leg([rest[b] for b in ("LeftUpLeg", "LeftLeg", "LeftFoot")])
    p = (root @ C.T) * k; hd = np.arctan2(-(R[:, 0, 0, 1]), (R[:, 0, 1, 1])); return p, R, hd
def turnz(p, R, a): M = rot((0, 0, 1), degrees(a)); return p @ M.T, M @ R
def heads(R, p):
    """where every joint is"""
    P = np.zeros((*R.shape[:-3], NB, 3)); P[..., 0, :] = p
    for i in range(1, NB): P[..., i, :] = P[..., par[i], :] + (R[..., par[i], :, :] @ (H[i] - H[par[i]]))
    return P
def fix(R):  # nearest true rotation
    u, _, v = np.linalg.svd(R); d = np.linalg.det(u @ v); u[..., :, 2] *= d[..., None]; return u @ v
def resample(X, a, b, n): t = np.linspace(a, b, n, endpoint=False); i = np.floor(t).astype(int); f = (t - i).reshape(-1, *[1] * (X.ndim - 1)); return X[i] * (1 - f) + X[np.minimum(i + 1, len(X) - 1)] * f
def ground(p, R):  # feet on the floor
    P = heads(R, p); lo = np.minimum(P[:, IX["ball_l"], 2], P[:, IX["ball_r"], 2]) - H[IX["ball_l"], 2]; lo2 = np.minimum(P[:, IX["foot_l"], 2], P[:, IX["foot_r"], 2]) - H[IX["foot_l"], 2]; p = p.copy(); p[:, 2] -= np.minimum(lo, lo2); return p
def cycle(f, n=32, lo=100, hi=160):
    p, R, hd = retarget(f); best = None; N_ = len(p); L = min(hi, N_ - 12)
    for P_ in range(min(lo, L - 2), L):
        for t in range(6, N_ - P_ - 2, 3):
            e = ((R[t] - R[t + P_]) ** 2).sum() + ((R[t + 1] - R[t] - R[t + P_ + 1] + R[t + P_]) ** 2).sum() * 40
            if best is None or e < best[0]: best = (e, t, P_)
    e, t, P_ = best; d = p[t + P_] - p[t]; a = atan2(d[0], -d[1]); p, R = turnz(p, R, -a); w = np.arange(P_) / P_; rr = R[t:t + P_].copy(); q = p[t:t + P_].copy(); sp = -(p[t + P_, 1] - p[t, 1]) / (P_ / 120)
    q -= p[t] + (p[t + P_] - p[t]) * w[:, None] * (1, 1, 0) + (0, 0, 0); q[:, 2] += p[t, 2]; dl = R[t + P_] - R[t]; rr = rr - dl * (w[:, None, None, None]); q[:, 2] -= (p[t + P_, 2] - p[t, 2]) * w; q[:, :2] -= q[:, :2].mean(0)
    rr, q = np.concatenate([rr, rr[:1]]), np.concatenate([q, q[:1]]); R2 = fix(resample(rr, 0, P_, n)); p2 = ground(resample(q, 0, P_, n), R2); return dict(p=p2, R=R2, fps=n / (P_ / 120), speed=sp, err=e)
def piece(f, t0, sec, fps=15, fade=.7, face=None):
    p, R, hd = retarget(f); L = int(sec * 120); F = int(fade * 120); u = np.unwrap(hd)
    if t0 is None: L = min(L, len(p) - F - 3); t0 = min(range(0, len(p) - L - F - 1, 30), key=lambda a: p[a:a + L, :2].std(0).sum() + .3 * u[a:a + L].std() + .5 * np.linalg.norm(p[a, :2] - p[a + L, :2])) / 120
    a = int(t0 * 120); L = min(L, len(p) - a - F - 1); m = np.median(hd[a:a + L]) if face is None else face; p, R = turnz(p, R, -m); q, r = p[a:a + L].copy(), R[a:a + L].copy(); w = (np.arange(F) / F); w = w * w * (3 - 2 * w); sh = p[a + L:a + L + F] - p[a + L] * (1, 1, 0) + p[a] * (1, 1, 0)
    r[:F] = r[:F] * w[:, None, None, None] + R[a + L:a + L + F] * (1 - w)[:, None, None, None]; q[:F] = q[:F] * w[:, None] + sh * (1 - w)[:, None]; q[:, :2] -= q[:, :2].mean(0); n = int(L / 120 * fps); R2 = fix(resample(np.concatenate([r, r[:1]]), 0, L, n)); return dict(p=ground(resample(np.concatenate([q, q[:1]]), 0, L, n), R2), R=R2, fps=fps, speed=0)
def limb(a, b, c, root, target, pole, hinge0):
    """bend a two-part limb so its end reaches the target; returns the turn of both parts"""
    l1, l2 = np.linalg.norm(b - a), np.linalg.norm(c - b); d = target - root; L = min(np.linalg.norm(d), (l1 + l2) * .999); d = un(d); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = sqrt(max(0, l1 * l1 - x * x)); o = un(pole - d * (pole @ d)); j = root + d * x + o * h; e = root + d * L; hn = un(np.cross(o, d)); k0 = un(np.cross(un(b - a), un(c - b))) if hinge0 is None else hinge0
    sg = 1 if hinge0 is not None else 1; return basis(j - root, hn * sg) @ basis(b - a, k0).T, basis(e - j, hn * sg) @ basis(c - b, k0).T
def leg(R, P, s, foot, pole, flat=0.0, out=0.0):
    a, b, c = IX["thigh_" + s], IX["calf_" + s], IX["foot_" + s]; R[a], R[b] = limb(H[a], H[b], H[c], P[a], np.array(foot, float), un(np.array(pole, float)), np.array([-1., 0, 0])); x = 1 if s == "l" else -1; M = rot((0, 0, 1), x * out) @ rot((1, 0, 0), flat); R[c] = M; R[IX["ball_" + s]] = M
def arm(R, P, s, hand, pole, wrist=None):
    a, b, c = IX["upperarm_" + s], IX["lowerarm_" + s], IX["hand_" + s]; R[a], R[b] = limb(H[a], H[b], H[c], P[a], np.array(hand, float), un(np.array(pole, float)), None); R[c] = R[b] if wrist is None else wrist @ R[b]
def build():
    M = {}
    for n, f in dict(walk1="07_01", walk2="35_01", walk3="16_15", walkw="08_01", walks="02_01").items(): M[n] = cycle(f)
    M["run"] = cycle("09_01", 24, 60, 100)
    M["idle1"] = piece("40_10", None, 9); M["idle2"] = piece("40_11", None, 9); M["talk1"] = piece("18_08", 2, 9); M["talk2"] = piece("19_08", 2, 9); M["sweep"] = piece("13_23", None, 8); M["wash"] = piece("14_10", None, 8); M["wave"] = piece("13_26", None, 8); M["work"] = piece("62_11", None, 8)
    for n in ("talk1", "talk2"):  # the actor waved his arms about like on a stage; neighbours don't
        R, P, calm = M[n]["R"], heads(M[n]["R"], M[n]["p"]), M["idle1"]["R"]; w = np.clip((np.linalg.norm(P[:, IX["hand_l"]] - P[:, IX["hand_r"]], axis=1) - .55) / .35, 0, 1); k = np.exp(-(np.arange(-8, 9) / 4.) ** 2); w = np.convolve(np.pad(np.maximum.reduce([np.roll(w, q) for q in range(-3, 4)]), 8, "wrap"), k / k.sum(), "valid") * .74
        for b in ("clavicle", "upperarm", "lowerarm", "hand"):
            for s in "lr": i = IX[f"{b}_{s}"]; R[:, i] = fix(R[:, i] * (1 - w)[:, None, None] + calm[np.arange(len(R)) % len(calm), i] * w[:, None, None])
    def lower(src, hipz, lean, feet, poles, flat=0, out=8, dy=0):
        """take somebody's upper body and seat it"""
        q = M[src]; R = q["R"].copy(); n = len(R); p = np.zeros((n, 3)); 
        for t in range(n):
            pel = R[t, 0].copy(); un_ = rot((1, 0, 0), lean) @ (np.eye(3) * .75 + pel * .25); un_ = fix(un_[None])[0]
            for b in BONES:
                if not any(k in b for k in ("thigh", "calf", "foot", "ball", "pelvis")): R[t, IX[b]] = un_ @ pel.T @ R[t, IX[b]]
            R[t, 0] = un_; p[t] = (0, dy, hipz); P = heads(R[t], p[t])
            for s, x in (("l", 1), ("r", -1)): leg(R[t], P, s, (x * feet[0], feet[1], feet[2]), (x * poles[0], poles[1], poles[2]), flat, out)
        return dict(p=p, R=R, fps=q["fps"], speed=0)
    M["sit1"] = lower("idle1", .55, 6, (.13, -.42, .085), (.1, -1, .6)); M["sit2"] = lower("talk1", .55, 8, (.17, -.38, .085), (.3, -1, .6))
    M["squat"] = lower("work", .30, 16, (.17, -.27, .085), (.45, -1, 1.2), 0, 18)
    # hands doing something, on top of a calm body
    def hands(src, fn, n=None, fps=15, sec=None):
        q = M[src]; n = n or len(q["R"]); ix = np.arange(n) % len(q["R"]); R = q["R"][ix].copy(); p = q["p"][ix].copy()
        for t in range(n): fn(R[t], heads(R[t], p[t]), t / n)
        return dict(p=p, R=R, fps=fps, speed=0)
    e = lambda x: x * x * (3 - 2 * x); cl = lambda x: min(1, max(0, x)); pulse = lambda t, a, b, c, d: e(cl((t - a) / (b - a))) * (1 - e(cl((t - c) / (d - c)))); mix = lambda a, b, w: np.array(a, float) * (1 - w) + np.array(b, float) * w
    def sip(R, P, t):
        w = pulse(t, .30, .42, .56, .68); mouth = P[IX["head"]] + R[IX["head"]] @ np.array([-.03, -.17, -.02]); arm(R, P, "r", mix((-.14, -.36, .74), mouth, w), (-.8, .2, -.9)); arm(R, P, "l", (.15, -.33, .66 + .006 * sin(2 * pi * t)), (.9, .3, -.5)); R[IX["head"]] = rot((1, 0, 0), -9 * w) @ R[IX["head"]]
    M["sip"] = hands("sit1", sip)
    def stir(R, P, t): a = 2 * pi * t * 7; R[IX["head"]] = rot((1, 0, 0), 14) @ R[IX["head"]]; arm(R, P, "r", (-.13 + .06 * cos(a), -.42 + .06 * sin(a), .98 + .01 * sin(a * .5)), (-1, .3, -.7)); arm(R, P, "l", (.26, -.34, .97), (1, .3, -.5))
    M["stir"] = hands("idle1", stir)
    def stall(R, P, t):  # sorting things on a waist-high cart, weighing, handing over
        k = pulse(t, .5, .6, .72, .82); a = 2 * pi * t; r = mix((-.18 + .16 * sin(a * 3), -.44 + .05 * cos(a * 4), .98 + .05 * abs(sin(a * 6))), (-.1, -.55, 1.25), k); l = mix((.2 + .1 * sin(a * 2 + 1), -.4 + .06 * sin(a * 5), .97 + .04 * abs(cos(a * 5))), (.26, -.3, 1.0), k); arm(R, P, "r", r, (-1, .3, -.7)); arm(R, P, "l", l, (1, .3, -.7)); R[IX["head"]] = rot((1, 0, 0), 16 * (1 - k)) @ R[IX["head"]]
    M["stall"] = hands("idle2", stall)
    def tea(R, P, t):
        """the tea man: glass in the left hand, kettle in the right. Pours high, stirs, hands it over"""
        a = 2 * pi * t; hi = pulse(t, .08, .16, .30, .38); st = pulse(t, .42, .48, .66, .70); gv = pulse(t, .72, .79, .87, .95); L = mix((.10, -.36, 1.08), (.10, -.37, 1.0), hi); L = mix(L, (.12, -.36, 1.05), st); L = mix(L, (.14, -.62, 1.10), gv)
        r = mix((-.24, -.38, 1.04), (-.10, -.40, 1.42 + .03 * sin(a * 3)), hi); w = t * 2 * pi * 26; r = mix(r, (.06 + .02 * cos(w), -.39 + .02 * sin(w), 1.17), st); r = mix(r, (-.22, -.40, 1.02), gv); arm(R, P, "r", r, (-1, .35, -.5 + .7 * hi)); arm(R, P, "l", L, (1, .3, -.8)); R[IX["head"]] = rot((1, 0, 0), 15 - 13 * gv) @ rot((0, 0, 1), 4) @ R[IX["head"]]
    M["tea"] = hands("idle1", tea, 210)
    q = M["walk2"]; R = q["R"].copy()  # a basket on the head, one hand up
    for t in range(len(R)):
        for b in ("neck_01", "head"): R[t, IX[b]] = fix((R[t, IX[b]] * .2 + np.eye(3) * .8)[None])[0]
        P = heads(R[t], q["p"][t]); arm(R[t], P, "l", P[IX["head"]] + (.24, -.02, .17), (1, .1, .1)); R[t, IX["hand_l"]] = rot((0, 1, 0), 25) @ R[t, IX["hand_l"]]
    M["carry"] = dict(q, R=R)
    n = 32; R = np.tile(np.eye(3), (n, NB, 1, 1)); p = np.tile(np.array([0, -.565, 1.0]), (n, 1))  # pedalling: same seat, bars and pedals as the rickshaw
    for t in range(n):
        f = 2 * pi * t / n; sway = 3.2 * sin(f)
        for b, a in dict(pelvis=14, spine_01=23, spine_02=32, spine_03=38, neck_01=26, head=10, clavicle_l=36, clavicle_r=36).items(): R[t, IX[b]] = rot((0, 1, 0), sway * (.4 if "head" in b else 1)) @ rot((1, 0, 0), a)
        P = heads(R[t], p[t])
        for s, x in (("l", 1), ("r", -1)):
            a = f if x > 0 else f + pi; tilt = 14 - 12 * cos(a); ped = np.array([x * .125, -(.82 + .165 * sin(a)), .30 + .165 * cos(a)]); leg(R[t], P, s, ped + (0, .135 * cos(radians(tilt)), .085 + .135 * sin(radians(tilt))), (x * .15, -1, .3), tilt, 3); arm(R[t], P, s, (x * .298, -.972, .998), (x * .9, .4, -.8))
    M["cycle"] = dict(p=p, R=R, fps=n, speed=0)
    return M
def quat(R):
    """to x, y, z, w in the website's axes, without sudden flips"""
    A = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float); R = A @ R @ A.T; m = R; t = np.stack([1 + m[..., 0, 0] - m[..., 1, 1] - m[..., 2, 2], 1 - m[..., 0, 0] + m[..., 1, 1] - m[..., 2, 2], 1 - m[..., 0, 0] - m[..., 1, 1] + m[..., 2, 2], 1 + m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2]], -1); k = t.argmax(-1); a, b, c = m[..., 2, 1] - m[..., 1, 2], m[..., 0, 2] - m[..., 2, 0], m[..., 1, 0] - m[..., 0, 1]; d, e, f = m[..., 0, 1] + m[..., 1, 0], m[..., 0, 2] + m[..., 2, 0], m[..., 1, 2] + m[..., 2, 1]
    Q = np.stack([np.stack([t[..., 0], d, e, a], -1), np.stack([d, t[..., 1], f, b], -1), np.stack([e, f, t[..., 2], c], -1), np.stack([a, b, c, t[..., 3]], -1)], -2); q = np.take_along_axis(Q, k[..., None, None], -2)[..., 0, :]; return q / np.linalg.norm(q, axis=-1, keepdims=True)
if __name__ == "__main__":
    M = build(); out = {}
    for k, m in M.items(): q = quat(m["R"]); p = m["p"] - H[0]; out[k + "_q"] = np.round(q * 32767).astype(np.int16); out[k + "_p"] = np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1).astype(np.float32); out[k + "_i"] = np.array([m["fps"], m["speed"]]); print(k, len(q), "fps %.1f speed %.2f" % (m["fps"], m["speed"]), "err %.2f" % m.get("err", 0), "hips", p.mean(0).round(2), p.std(0).round(2))
    np.savez(sys.argv[3], **out)
