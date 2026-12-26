"""The bazaar along the road. plan() decides who sells what and where (plain numbers, also used for the living people); build() makes the stalls."""
import random, json, sys, os
from math import *
S = dict(start=4, home=34, cinema=64, studio=104, iba=136, tribhuj=166, events=196, ads=230, bazaar=262, tea=300)
SIDE = dict(home=1, cinema=-1, studio=1, iba=-1, tribhuj=1, events=-1, ads=1, bazaar=-1, tea=1); WID = dict(home=8, cinema=13, studio=8.5, iba=15, tribhuj=9.5, events=13, ads=10, bazaar=11, tea=7)
LEN = dict(veg=2.5, fruit=1.9, fuchka=1.7, flowers=1.9, cloth=2.4, tong=2.6, fish=2.0)
POLES = [(15 * k, q, .35) for k in range(-1, 20) for q in (-1, 1)]; LAMPS = [(s + .8, -1 if (s // 17) % 2 else 1, .3) for s in range(-17, 300, 17)]
def plan():
    r = random.Random(11); out = []; kinds = ["veg", "fuchka", "fruit", "cloth", "flowers", "tong", "fruit", "veg", "fish"]; k = 0
    for side in (-1, 1):
        s = -9.0 if side < 0 else -5.5; last = None
        while s < 288:
            kind = kinds[k % len(kinds)]; L = LEN[kind]; a, b = s - L / 2, s + L / 2; bad = any(q == side and a - .25 < p + w and b + .25 > p - w for p, q, w in POLES + LAMPS) or any(SIDE[n] == side and a < S[n] + WID[n] / 2 + .3 and b > S[n] - WID[n] / 2 - .3 for n in SIDE)
            if bad: s += .3; continue
            out.append((round(s, 2), side, kind)); k += 1; s += L / 2 + r.choice([2.2, 3.5, 5.0, 7.5]) + L / 2
    return sorted(out)
def people():
    """[s, side, turn (0 looks down the road to the start), what they do, who, height or None]. Turn: +90 deg looks left/right by side"""
    P = []; r = random.Random(4)
    def at(s, side, x, y, face, clip, who, h=None):  # x along the wall, y out from the wall; face: 0 looks at the road
        P.append(dict(s=round(s - side * x, 2), side=round(side * (4.7 - y), 3), yaw=round((-side) * pi / 2 + face, 3), clip=clip, who=who, **({"y": h} if h is not None else {})))
    M, F, A = ["lungi", "panjabi2", "jeans", "shirt", "panjabi"], ["saree", "salwar", "hijab"], ["lungi", "saree", "jeans", "salwar", "shirt", "hijab", "panjabi2"]
    for i, (s, side, k) in enumerate(plan()):
        who = lambda: r.choice(A)
        if k == "veg": at(s, side, .0, .42, 0, "squat", ["seller", "lungi"], .18 + .0); at(s, side, .75, 1.95, pi + .15, "talk1", ["saree", "salwar"]); at(s, side, -.6, 1.95, pi - .2, "idle1", ["panjabi", "shirt"]) if i % 2 else None
        if k in ("fruit", "fish"): at(s, side, .1, .30, 0, "stall", ["seller", "lungi"]); at(s, side, -.35, 1.95, pi, "talk2" if i % 2 else "idle2", who())
        if k == "fuchka": at(s, side, 0, .32, 0, "stir", ["seller", "lungi"]); at(s, side, -.5, 1.95, pi + .2, "idle1", ["salwar"]); at(s, side, .45, 1.98, pi - .25, "talk1", ["jeans", "hijab"])
        if k == "flowers": at(s, side, .3, .42, 0, "squat", ["seller"], .18); at(s, side, -.4, 1.95, pi, "idle2", ["salwar", "saree"])
        if k == "cloth": at(s, side, 1.45, .75, .5, "wave", ["panjabi2", "shirt"]); at(s, side, -.3, 1.95, pi, "talk2", F)
        if k == "tong": at(s, side, .35, .32, 0, "tea", ["seller", "lungi"]); at(s, side, -.75, 1.72, pi - .1, "sip", ["panjabi", "lungi"], .04); at(s, side, .55, 1.72, pi + .2, "sit2", ["jeans", "shirt"], .04)
    # two sweepers, some neighbours chatting, someone waiting
    for s, q in ((22.6, -1), (99.3, 1), (157, -1), (247.6, -1)): at(s, q, 0, 1.0, .8, "sweep", ["lungi", "seller"])
    for s, q in ((8.2, 1), (52.4, 1), (81.5, -1), (112.6, -1), (148.6, 1), (180.5, 1), (220.5, -1), (241.5, 1), (276, 1), (285.5, -1)): at(s, q, 0, 1.15, pi / 2, "talk1", who()); at(s, q, .75, 1.15, -pi / 2, "talk2", who())
    return P
def hard():
    """what passers-by walk round: [s, side, half length, go here instead]"""
    return [[s, q, LEN[k] / 2 + .15, 2.86] for s, q, k in plan()] + [[p, q, .1, 4.2] for p, q, _ in POLES + LAMPS]
if __name__ == "__main__": json.dump(dict(spots=people(), hard=hard()), open(sys.argv[1], "w"), separators=(",", ":")); print(len(plan()), "stalls", len(people()), "people", plan()[:6])
