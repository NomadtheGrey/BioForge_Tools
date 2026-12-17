# Branching / veins / windy-branchy — notes (2026-12-17)

Source hunt: space colonization (Runions et al.), Murray's law, closed venation, tropism, apical dominance, phyllotaxis.

## How they fit together

One pipeline, layers — most notions stack, two are alternatives:

1. GROWTH ENGINE (pick one, or blend)
   - Space colonization: attractor points scattered in/on shape pull nearest vein tip; tip steps toward average pull; attractor consumed when reached. Fills shape, non-crossing, stops itself. Best for veins on a surface (leaf, ring, hand, membrane).
   - Root-walk / L-system: recursive branching with wander noise. Best for free tendrils/roots in space, no target shape. Our current gauntlet/iris veins.
   - Blend: space colonization for surface veins, root-walk for tendrils leaving surface.

2. THICKNESS (stacks on either engine)
   - Murray's law: parent r^3 = sum daughter r^3. Pipe model: width from number of tips fed.
   - Leonardo/area-preserving: parent area = sum daughter areas (trees, structural).
   - Slider: taper exponent between Murray (veins) and Leonardo (branches).

3. TOPOLOGY (stacks)
   - Open venation: tree, no loops (ginkgo).
   - Closed venation: loops/mesh, damage-tolerant (maple/birch leaf). Slider: loop amount.

4. DIRECTION BIASES (stack)
   - Tropism: gravity/light/up bias.
   - Wander: noise curl, windy.
   - Apical dominance: trunk suppresses side branches (bushiness control).
   - Phyllotaxis 137.5 deg: branch placement angle around stem, anti-clump.

5. RENDERING (our pin)
   - Veins in material/texture channels, not tubes. Pulse by branch depth/order (Strahler order).
   - Dark rim + green core, glow core-only.

## Slider candidates for addons
Attractor density, reach radius, kill radius, step length (sinuosity), taper exponent, loop amount, tropism strength/direction, wander, apical dominance, branch angle, roots count/placement.

## Verdict
Space colonization is the upgrade for surface veins; root-walk stays for tendrils. Everything else layers on top. No notion fights another except growth engine choice per piece.
