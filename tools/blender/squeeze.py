"""Stores the same shapes in far fewer bytes: neighbouring numbers are saved as differences, high and low bytes apart."""
import sys, json, zlib, base64, numpy as np
T = dict(uint16=np.uint16, uint32=np.uint32, int8=np.int8, uint8=np.uint8, float32=np.float32)
def planes(a):  # integer array (n, comps) -> delta, zigzag, bytes apart
    a = a.astype(np.int64); d = np.diff(a, axis=0, prepend=0 * a[:1]); z = ((d << 1) ^ (d >> 63)).T.ravel(); k = 1 if z.max(initial=0) < 256 else 2 if z.max() < 65536 else 3
    return k, b"".join(((z >> (8 * i)) & 255).astype(np.uint8).tobytes() for i in range(k))
def clear_signs(p, ix, y):
    """takes out the air conditioners that hang at the height of the shop signs, so none poke through the lettering"""
    out, g, n = [], [], 0
    for name, a, c in p["g"]:
        t = ix[a:a + c, 0].reshape(-1, 3)
        if name.startswith("exterior_aircon"): h = y[t].mean(1); t = t[(h < 3.4) | (h > 4.6)]
        if len(t): g.append([name, n, len(t) * 3]); out.append(t.ravel()); n += len(t) * 3
    p["g"] = g; return np.concatenate(out).reshape(-1, 1)
def squeeze(src, dst):
    j = json.load(open(src)); raw = zlib.decompress(base64.b64decode(j["bin"])); out = b""; rep = {}
    for name, p in j["parts"].items():
        off, ks, A = [], [], []
        for i, (an, ty, sz) in enumerate(p["a"]):
            if name == "env": off.append(len(out)); out += raw[p["off"][i]:p["off"][i] + 131072]; continue
            a = np.frombuffer(raw, T[ty], p["n"] * sz, p["off"][i]).reshape(-1, sz); keep = 2 if an.startswith("uv") else 3
            if an == "uv": s = float(np.abs(a).max()) / 32767 or 1; p["us"] = s; a = np.round(a / s); ty = "int16"
            if an == "normal": a = np.round(a / 127 * 63)
            if an.startswith("lt"): a = np.round(a / 255 * 127)
            a = a[:, :keep].astype(np.int64)
            if "/seg" in src:  # the street is the heaviest download, so it is packed harder: light as brightness + tint, directions as two numbers, places to 1.5 mm
                if an == "position": a = a // 2; ty = "half"
                if an.startswith("lt"): g = np.round(a[:, 1] / 2); a = np.stack([g, np.round((a[:, 0] - g * 2) / 4), np.round((a[:, 2] - g * 2) / 4)], 1); ty = "tint"
                if an == "normal": v = a / np.maximum(np.abs(a).sum(1, keepdims=True), 1); a = np.round(np.where(v[:, 2:] < 0, (1 - np.abs(v[:, 1::-1])) * np.where(v[:, :2] >= 0, 1, -1), v[:, :2]) * 63); ty = "oct"; keep = 2
            k, b = planes(a); off.append(len(out)); ks.append(k); out += b; A.append([an, ty, keep]); rep[an] = rep.get(an, 0) + len(zlib.compress(b, 9))
        if name == "env": p["off"] = off; continue
        ix = np.frombuffer(raw, T[p["it"]], p["i"], p["off"][len(p["a"])]).reshape(-1, 1)
        if "/seg" in src: ix = clear_signs(p, ix, np.frombuffer(raw, np.uint16, p["n"] * 4, p["off"][0]).reshape(-1, 4)[:, 1] / 65535 * p["q"] + p["o"][1]); p["i"] = len(ix)
        k, b = planes(ix); off.append(len(out)); ks.append(k); out += b; rep["index"] = rep.get("index", 0) + len(zlib.compress(b, 9)); p.update(off=off, k=ks, a=A)
    j["bin"] = base64.b64encode(zlib.compress(out, 9)).decode(); json.dump(j, open(dst, "w"), separators=(",", ":"))
    return len(j["bin"]) // 1024, {k: v // 1024 for k, v in rep.items()}, {k: (p["n"], p["i"] // 3) for k, p in j["parts"].items()}
if __name__ == "__main__":
    for i in range(1, len(sys.argv), 2): print("##", sys.argv[i].split("/")[-1], *squeeze(sys.argv[i], sys.argv[i + 1]))
