"""Pure-python tests: python3 test_growth.py  (no Blender needed)."""
import math
import random

import bioforge_growth as bg

rng = random.Random(1)
att = []
while len(att) < 900:
    a, r = rng.uniform(0, 6.283), math.sqrt(rng.uniform(0.3, 1.82))
    att.append((r * math.cos(a), r * math.sin(a)))
roots = [(0, -1.28), (0.3, -1.24), (-0.3, -1.24)]

for engine in ("colonization", "rootwalk"):
    n = bg.grow({"engine": engine}, att, roots)
    assert len(n.nodes) > 200, engine
    assert n.max_strahler >= 3, engine
    assert all(0.0 <= n.pulse_phase(x) <= 1.0 for x in n.nodes)
    print(engine, "nodes", len(n.nodes), "loops", len(n.loop_edges),
          "strahler", n.max_strahler)

# taper exponent: Leonardo (2) mid-branch thinner than Murray (3)
def mid_radius(exp):
    n = bg.grow({"taper_exponent": exp}, att, roots)
    mids = [x.radius for x in n.nodes if 3 < x.tips_fed < 30]
    return sum(mids) / len(mids)
assert mid_radius(2.0) < mid_radius(3.0)

# loops off/on
assert len(bg.grow({"loop_amount": 0}, att, roots).loop_edges) == 0
assert len(bg.grow({"loop_amount": 1.0}, att, roots).loop_edges) > 0

# attributes: core at root, bark far away
n = bg.grow({}, att, roots)
a = bg.bake_attributes(n, [(0, -1.28), (0, 0)])
assert a["vein_glow"][0] > 0.9 and a["vein_mask"][1] == 0.0
print("ALL PASS")
