"""BioForge Growth — shared branching/vein library for Blender addons.

One pipeline, layers (see branching-veins-notes.md):
  growth engine  : space colonization (surface veins) OR root-walk (tendrils)
  thickness      : Murray <-> Leonardo taper exponent, width from tips fed
  topology       : open tree <-> closed loops (loop amount)
  direction      : tropism, wander, apical dominance, phyllotaxis angle
  rendering      : veins IN material attributes (Col / vein_mask / vein_glow /
                   pulse_phase), pulse by branch depth + Strahler order.
                   No vein tubes.

Core is pure Python (no bpy, no numpy) so it unit-tests anywhere.
Blender helpers at the bottom import bpy lazily.

Coordinates: engines grow in a 2D domain (u, v). The caller maps domain
points onto a surface (ring face, membrane, shell patch) with a callable,
or keeps them flat. Attributes are baked by domain distance to segments.
"""
import math
import random

# ---------------------------------------------------------------- params
# Plain-word names first; technical name in the comment. Addon sliders use
# the plain words (Adam: spoon-feed, no hunt/peck).
DEFAULTS = {
    # growth engine
    "engine": "colonization",      # "colonization" | "rootwalk"
    "roots": 6,                    # veins coming from the base
    "attractor_density": 900,      # food points the veins grow toward
    "reach_radius": 0.45,          # how far a vein smells food
    "kill_radius": 0.07,           # food eaten when vein gets this close
    "step_length": 0.055,          # growth step (smaller = wigglier)
    "max_nodes": 1100,
    # thickness / topology
    "taper_exponent": 3.0,         # 3 = Murray (veins), 2 = Leonardo (branches)
    "trunk_radius": 0.020,         # fattest vein, domain units
    "tip_radius": 0.004,
    "loop_amount": 0.35,           # 0 open tree (ginkgo), 1 closed mesh (maple)
    # direction biases
    "tropism_strength": 0.25,      # pull toward tropism direction
    "tropism_angle": 90.0,         # degrees, 90 = up
    "wander": 0.35,                # windy curl
    "apical_dominance": 0.45,      # trunk suppresses side branches (bushiness)
    "branch_angle": 137.5,         # phyllotaxis golden angle, degrees
    "seed": 20261217,
}


def _norm(x, y):
    d = math.hypot(x, y)
    return (x / d, y / d) if d > 1e-9 else (0.0, 0.0)


class Node:
    __slots__ = ("x", "y", "parent", "children", "depth", "length_from_root",
                 "strahler", "tips_fed", "radius", "is_tip")

    def __init__(self, x, y, parent=None):
        self.x, self.y = x, y
        self.parent = parent
        self.children = []
        self.depth = parent.depth + 1 if parent else 0
        self.length_from_root = (parent.length_from_root +
                                 math.hypot(x - parent.x, y - parent.y)) if parent else 0.0
        self.strahler = 1
        self.tips_fed = 1
        self.radius = 0.004
        self.is_tip = True
        if parent:
            parent.children.append(self)
            parent.is_tip = False


class Network:
    """Nodes + parent edges + optional loop edges."""
    def __init__(self):
        self.nodes = []
        self.loop_edges = []       # (node_a, node_b)

    def add(self, x, y, parent=None):
        n = Node(x, y, parent)
        self.nodes.append(n)
        return n

    def segments(self):
        segs = [(n.parent, n) for n in self.nodes if n.parent is not None]
        segs += list(self.loop_edges)
        return segs

    def finish(self, p):
        """Strahler order, tips fed, Murray/Leonardo radius. Call once grown."""
        for n in reversed(self.nodes):          # children before parents
            if not n.children:
                n.strahler, n.tips_fed, n.is_tip = 1, 1, True
            else:
                n.is_tip = False
                n.tips_fed = sum(c.tips_fed for c in n.children)
                top = max(c.strahler for c in n.children)
                n.strahler = top + 1 if sum(1 for c in n.children
                                            if c.strahler == top) >= 2 else top
        exp = max(1.2, p["taper_exponent"])
        max_tips = max((n.tips_fed for n in self.nodes), default=1)
        for n in self.nodes:
            # pipe model: r^exp proportional to tips fed; trunk = fattest root.
            # Murray (3) tapers gentler than Leonardo (2) for the same tips.
            frac = (n.tips_fed / max_tips) ** (1.0 / exp)
            n.radius = max(p["tip_radius"], p["trunk_radius"] * frac)
        self.max_depth = max((n.depth for n in self.nodes), default=1)
        self.max_strahler = max((n.strahler for n in self.nodes), default=1)
        self.max_length = max((n.length_from_root for n in self.nodes), default=1.0)
        return self

    def pulse_phase(self, node):
        """0 at trunk root -> 1 at far twig. Depth + Strahler + distance."""
        by_len = node.length_from_root / max(self.max_length, 1e-9)
        by_order = 1.0 - (node.strahler - 1) / max(self.max_strahler - 1, 1)
        return max(0.0, min(1.0, 0.65 * by_len + 0.35 * by_order * by_len))


def _add_loops(net, p, rng):
    """Closed venation: stitch nearby nodes from different branches."""
    if p["loop_amount"] <= 0:
        return
    cell = 0.14
    grid = {}
    for n in net.nodes:
        grid.setdefault((int(n.x / cell), int(n.y / cell)), []).append(n)
    made, cap = 0, int(140 * p["loop_amount"])
    for n in net.nodes:
        if made >= cap:
            break
        cx, cy = int(n.x / cell), int(n.y / cell)
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                for m in grid.get((gx, gy), ()):
                    if m is n or m.parent is n or n.parent is m:
                        continue
                    if abs(m.depth - n.depth) < 4:
                        continue
                    d = math.hypot(m.x - n.x, m.y - n.y)
                    if 0.03 < d < cell and rng.random() < p["loop_amount"] * 1.4:
                        net.loop_edges.append((n, m))
                        made += 1
                        break
                else:
                    continue
                break


# ---------------------------------------------------------------- engines
def grow_colonization(p, attractors, roots):
    """Space colonization (Runions et al.) in the 2D domain.

    attractors: [(x, y), ...] food points scattered in/on the shape.
    roots:      [(x, y), ...] where veins start.
    Fills the shape, non-crossing-ish, stops itself when food is eaten.
    """
    rng = random.Random(p["seed"])
    net = Network()
    for x, y in roots:
        net.add(x, y)
    food = list(attractors)
    ta = math.radians(p["tropism_angle"])
    trop = (math.cos(ta), math.sin(ta))
    step, reach, kill = p["step_length"], p["reach_radius"], p["kill_radius"]

    while food and len(net.nodes) < p["max_nodes"]:
        # each food point pulls its nearest node (within reach)
        pull = {}
        for fx, fy in food:
            best, bd = None, reach
            for n in net.nodes:
                d = math.hypot(fx - n.x, fy - n.y)
                if d < bd:
                    best, bd = n, d
            if best is not None:
                dx, dy = _norm(fx - best.x, fy - best.y)
                ax, ay = pull.get(id(best), (0.0, 0.0))
                pull[id(best)] = (ax + dx, ay + dy)
        if not pull:
            break
        grew = False
        by_id = {id(n): n for n in net.nodes}
        for nid, (ax, ay) in pull.items():
            if len(net.nodes) >= p["max_nodes"]:
                break
            n = by_id[nid]
            # apical dominance: established trunks branch less readily
            if n.children and rng.random() < p["apical_dominance"] * 0.35:
                continue
            dx, dy = _norm(ax, ay)
            dx += trop[0] * p["tropism_strength"] + rng.gauss(0, p["wander"] * 0.35)
            dy += trop[1] * p["tropism_strength"] + rng.gauss(0, p["wander"] * 0.35)
            dx, dy = _norm(dx, dy)
            net.add(n.x + dx * step, n.y + dy * step, parent=n)
            grew = True
        if not grew:
            break
        food = [(fx, fy) for fx, fy in food
                if all(math.hypot(fx - n.x, fy - n.y) > kill for n in net.nodes[-len(pull) - 8:])]
    _add_loops(net, p, rng)
    return net.finish(p)


def grow_rootwalk(p, roots, heading_deg=90.0, max_depth=46):
    """Recursive wandering tendrils. No target shape; free roots/vines.

    Branch placement walks the phyllotaxis golden angle around the stem;
    apical dominance suppresses side branches near the trunk.
    """
    rng = random.Random(p["seed"] + 7)
    net = Network()
    ta = math.radians(p["tropism_angle"])
    trop = (math.cos(ta), math.sin(ta))
    golden = math.radians(p["branch_angle"])

    def walk(node, heading, energy, order):
        # energy = remaining length budget; order = branch generation
        curl = rng.gauss(0, 0.6) * p["wander"]     # per-vein curl bias
        placed = 0
        while energy > 0 and len(net.nodes) < p["max_nodes"]:
            heading += curl * 0.12 + rng.gauss(0, 0.30 * p["wander"])
            dx, dy = math.cos(heading), math.sin(heading)
            dx += trop[0] * p["tropism_strength"] * 0.4
            dy += trop[1] * p["tropism_strength"] * 0.4
            dx, dy = _norm(dx, dy)
            heading = math.atan2(dy, dx)
            step = p["step_length"] * rng.uniform(0.8, 1.25)
            node = net.add(node.x + dx * step, node.y + dy * step, parent=node)
            energy -= step
            # side branch? apical dominance + generation fade suppress it
            placed += 1
            suppress = p["apical_dominance"] * (0.75 if order == 0 else 0.35)
            if (energy > 0.25 and rng.random() < 0.16 * (1.0 - suppress)
                    and len(net.nodes) < p["max_nodes"]):
                side = 1 if (placed * golden) % (2 * math.pi) < math.pi else -1
                spread = math.radians(rng.uniform(24, 48)) * side
                walk(node, heading + spread, energy * rng.uniform(0.35, 0.6), order + 1)

    for i, (x, y) in enumerate(roots):
        root = net.add(x, y)
        fan = math.radians((i - (len(roots) - 1) / 2.0) * 16)
        walk(root, math.radians(heading_deg) + fan, rng.uniform(2.4, 3.1), 0)
    _add_loops(net, p, rng)
    return net.finish(p)


def grow(p, attractors=None, roots=None):
    p = {**DEFAULTS, **p}
    roots = roots or [(0.0, -1.0)]
    if p["engine"] == "rootwalk":
        return grow_rootwalk(p, roots)
    return grow_colonization(p, attractors or [], roots)


# ------------------------------------------------------- material baking
def bake_attributes(net, points, base_rgb=(0.16, 0.11, 0.08),
                    rim_rgb=(0.05, 0.16, 0.07), core_rgb=(0.05, 0.42, 0.13)):
    """Veins in material: per-point Col / vein_mask / vein_glow / pulse_phase.

    points: [(x, y), ...] domain coords of mesh vertices.
    Returns dict of lists. Dark rim, green core, glow core-only.
    """
    segs = []
    for a, b in net.segments():
        segs.append((a.x, a.y, b.x, b.y, max(a.radius, b.radius),
                     net.pulse_phase(a), net.pulse_phase(b)))
    cell = 0.16
    grid = {}
    for i, s in enumerate(segs):
        for gx in range(int(min(s[0], s[2]) / cell) - 1, int(max(s[0], s[2]) / cell) + 2):
            for gy in range(int(min(s[1], s[3]) / cell) - 1, int(max(s[1], s[3]) / cell) + 2):
                grid.setdefault((gx, gy), []).append(i)

    cols, masks, glows, phases = [], [], [], []
    for px, py in points:
        best_d, best_r, best_phase = 1e9, 0.004, 0.0
        for i in grid.get((int(px / cell), int(py / cell)), ()):
            ax, ay, bx, by, r, pa, pb = segs[i]
            vx, vy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) /
                             max(vx * vx + vy * vy, 1e-12)))
            d = math.hypot(px - (ax + vx * t), py - (ay + vy * t)) - r
            if d < best_d:
                best_d, best_r, best_phase = d, r, pa + (pb - pa) * t
        # mask: 1 in core, rim band just outside, 0 on bark
        core = max(0.0, min(1.0, 1.0 - best_d / max(best_r * 1.6, 1e-6))) if best_d < best_r * 1.6 else 0.0
        rim = max(0.0, min(1.0, 1.0 - abs(best_d - best_r * 0.8) / max(best_r * 2.2, 1e-6)))
        mask = max(core, rim * 0.7)
        rgb = [base_rgb[k] + (rim_rgb[k] - base_rgb[k]) * rim for k in range(3)]
        rgb = [rgb[k] + (core_rgb[k] - rgb[k]) * core for k in range(3)]
        cols.append((rgb[0], rgb[1], rgb[2], 1.0))
        masks.append(mask)
        glows.append(core * core)          # glow core-only
        phases.append(best_phase)
    return {"Col": cols, "vein_mask": masks, "vein_glow": glows,
            "pulse_phase": phases}


# ------------------------------------------------------------ Blender side
def apply_attributes(mesh, attrs):
    """Write baked attributes onto a mesh (point domain)."""
    n = len(mesh.vertices)
    col = mesh.color_attributes.get("Col") or mesh.color_attributes.new(
        "Col", "FLOAT_COLOR", "POINT")
    flat = [c for rgba in attrs["Col"] for c in rgba]
    col.data.foreach_set("color", flat)
    for name in ("vein_mask", "vein_glow", "pulse_phase"):
        a = mesh.attributes.get(name) or mesh.attributes.new(name, "FLOAT", "POINT")
        a.data.foreach_set("value", attrs[name][:n])


def vein_material(name="BioForgeVeins", glow_strength=0.85, pulse_speed=1.1):
    """Principled + emission = vein_glow x pulse(depth), surge trunk->twig."""
    import bpy
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.72
    col = nt.nodes.new("ShaderNodeVertexColor")
    col.layer_name = "Col"
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    glow = nt.nodes.new("ShaderNodeAttribute")
    glow.attribute_name = "vein_glow"
    phase = nt.nodes.new("ShaderNodeAttribute")
    phase.attribute_name = "pulse_phase"
    # pulse = 0.55 + 0.45*sin(time*speed - phase*2pi)  (travels by depth)
    time_v = nt.nodes.new("ShaderNodeValue")
    time_v.name = "PulseTime"
    drv = time_v.outputs[0].driver_add("default_value").driver
    drv.type = "SCRIPTED"
    drv.expression = "frame / 24.0"
    var = drv.variables.new()
    var.name = "frame"
    var.targets[0].id_type = "SCENE"
    var.targets[0].id = bpy.context.scene
    var.targets[0].data_path = "frame_current"
    mul_t = nt.nodes.new("ShaderNodeMath"); mul_t.operation = "MULTIPLY"
    mul_t.inputs[1].default_value = pulse_speed * 6.28318
    mul_p = nt.nodes.new("ShaderNodeMath"); mul_p.operation = "MULTIPLY"
    mul_p.inputs[1].default_value = -6.28318
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
    sine = nt.nodes.new("ShaderNodeMath"); sine.operation = "SINE"
    scale = nt.nodes.new("ShaderNodeMath"); scale.operation = "MULTIPLY_ADD"
    scale.inputs[1].default_value = 0.45
    scale.inputs[2].default_value = 0.55
    strength = nt.nodes.new("ShaderNodeMath"); strength.operation = "MULTIPLY"
    strength.inputs[1].default_value = glow_strength
    nt.links.new(time_v.outputs[0], mul_t.inputs[0])
    nt.links.new(phase.outputs["Fac"], mul_p.inputs[0])
    nt.links.new(mul_t.outputs[0], add.inputs[0])
    nt.links.new(mul_p.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], sine.inputs[0])
    nt.links.new(sine.outputs[0], scale.inputs[0])
    # emission colour = green core x glow mask x pulse
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    mix.inputs[1].default_value = (0.25, 1.0, 0.38, 1.0)
    nt.links.new(glow.outputs["Fac"], mix.inputs[2])
    nt.links.new(mix.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(glow.outputs["Fac"], strength.inputs[0])
    # fold pulse into strength via second multiply
    final = nt.nodes.new("ShaderNodeMath"); final.operation = "MULTIPLY"
    nt.links.new(strength.outputs[0], final.inputs[0])
    nt.links.new(scale.outputs[0], final.inputs[1])
    nt.links.new(final.outputs[0], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return mat


# Plain-word slider set, accordion sub-panels. Any addon can register
# GrowthProps on Scene and draw with draw_growth_panels().
def _props_class():
    import bpy
    from bpy.props import (EnumProperty, FloatProperty, IntProperty)

    class GrowthProps(bpy.types.PropertyGroup):
        engine: EnumProperty(name="Growth engine", items=[
            ("colonization", "Fill the shape (surface veins)", ""),
            ("rootwalk", "Free tendrils (roots/vines)", "")])
        roots: IntProperty(name="Veins from base", default=6, min=1, max=24)
        attractor_density: IntProperty(name="Food points", default=900, min=50, max=4000)
        reach_radius: FloatProperty(name="Smell distance", default=0.45, min=0.05, max=1.5)
        kill_radius: FloatProperty(name="Food eaten distance", default=0.07, min=0.01, max=0.4)
        step_length: FloatProperty(name="Step length (wiggle)", default=0.055, min=0.01, max=0.2)
        taper_exponent: FloatProperty(name="Taper: veins to branches", default=3.0,
                                      min=2.0, max=3.0,
                                      description="3 = Murray veins, 2 = Leonardo branches")
        trunk_radius: FloatProperty(name="Trunk thickness", default=0.030, min=0.005, max=0.12)
        loop_amount: FloatProperty(name="Loops (closed venation)", default=0.35, min=0.0, max=1.0)
        tropism_strength: FloatProperty(name="Pull toward light/up", default=0.25, min=0.0, max=1.5)
        wander: FloatProperty(name="Wander (windy)", default=0.35, min=0.0, max=2.0)
        apical_dominance: FloatProperty(name="Trunk dominance", default=0.45, min=0.0, max=1.0,
                                        description="High = trunk suppresses side branches")
        branch_angle: FloatProperty(name="Branch placement angle", default=137.5, min=20.0, max=180.0)
        seed: IntProperty(name="Seed", default=20261217)

        def as_params(self):
            return {k: getattr(self, k) for k in DEFAULTS if hasattr(self, k)}

    return GrowthProps


def draw_growth_panels(layout, props):
    """Accordion sections; call from an addon's panel draw()."""
    for title, keys in (
        ("Growth Engine", ("engine", "roots", "attractor_density",
                           "reach_radius", "kill_radius", "step_length")),
        ("Thickness + Loops", ("taper_exponent", "trunk_radius", "loop_amount")),
        ("Direction", ("tropism_strength", "wander", "apical_dominance",
                       "branch_angle", "seed")),
    ):
        box = layout.box()
        box.label(text=title)
        for k in keys:
            box.prop(props, k, slider=True)
