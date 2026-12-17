# Canonical dimensions

One home for every building dimension in BioForge Tools. Addon READMEs
summarize; this file rules. If code and this table disagree, that is a
bug to list and fix deliberately — never a silent local fudge.

Pinned by Adam, 2026-12-17. People are 1.7–1.8 m tall, doors ~2 m, and
8-foot studs are ~2.44 m: the building increment is **2.5 m** everywhere.
One wall panel = one floor slab edge, so a room is counted in 2.5 m
increments both ways.

Units are metres. Blender is Z-up (datum z=0); Godot is Y-up (datum
y=0). The datum is the **top surface of the floor slab** — the surface
you stand on. Wall bottoms sit on the datum. The iris tube bottom
sits 0.04 m above the datum and is stepped over; the walkable
aperture bottom is higher — see the build-unit audit state below.
"Sill flush" in older docs meant no pedestal climb, not a floor-level
opening.

## The table

| Piece | Footprint / size | Height / thickness | Datum / origin | Provenance |
|---|---|---|---|---|
| Chitin-glass wall panel | 2.5 × 2.5 m | story height exactly 2.5 m | bottom on datum (z=0) | Adam pin; Homestead v1.3 |
| Iris Door panel (wall included) | 2.5 × 2.5 m | story height exactly 2.5 m | bottom on datum | Adam pin; Homestead v1.4 |
| Iris hole (CSG cut) | outer ellipse minus overlap slider (0–4 cm, default 1.5) | hole radii 1.135 × 1.215 m at default | centre 1.27 m above datum | Adam CSG ruling; Homestead v1.4 |
| Flat roof tile (Outer) | 2.5 × 2.5 m plan | same 0.1 m band as the slab | story top; Inner membrane ceiling underside | Adam pin 2026-12-17; not built yet |
| Root floor slab | 2.5 × 2.5 m | 0.1 m thick | top surface = datum (z=0 / Godot y=0), bottom −0.1 | Adam pin; Homestead v1.3 |
| House iris ring (outer) | 2.30 m wide × 2.46 m tall ellipse | aperture (inner ring) 1.70 m wide, bottom 0.34 m, top 2.20 m | centre 1.27 m above datum, tube bottom 0.04 m | Iris v1.12 house preset (tube 0.15, oval 1.08) |
| Briar fence | 1 m wide | height slider, default 2.5 m | bottom on datum | Pre-pin piece, kept; see divergences |
| Caulk trim allowance | inside the footprint in plan | protrudes ~2–4 cm per face in depth | along every junction | Adam ruling; Homestead v1.3 |

## Junctions are caulked, not perfected

Adam, 2026-12-17: *"We'll keep all these tiles at 2.5, and when we
have a junction like wall/floor, we'll just grow vines and...something
around that"* — hide corner misalignment with a border, "some kind of
3D modeling caulk."

So seams are forgiven by design, not by precision:

- Grown vine/border trim covers wall/floor, panel/panel, and slab/slab
  seams, plus corners. Corner knots cover the double-count where two
  panels and their posts meet at 90°.
- Trim stays **inside the footprint in plan** (panels still snap
  edge-to-edge with no overlap or gap) and protrudes ~2–4 cm per face
  in depth, where it can swallow misalignment.
- Trim amount/size sliders are shared by floor, wall, and socket so
  the caulk matches across a junction.
- The socket doorway bottom stays clear of trim.
- Caulk is for **outer junctions only**. The iris-to-wall join needs
  none: it is a CSG cut the iris pops into (below).

## The socket is a CSG cut, and the door is one build unit

Adam, 2026-12-17: the v1.3 filler wedges showed black/pink seam
bits, so the socket is now a **boolean elliptical cut** — the house
iris shape (outer ellipse 2.30 × 2.46 m, centre 1.27 m) CSG-cut out
of one solid 2.5 × 2.5 m wall panel. No wedges, no collar, no caulk
at the join; the iris pops into the wall. The cut hole is smaller
than the iris tube's outside by the **Iris overlap into wall**
slider (0–4 cm, default 1.5), so the tube overlaps the cut edge all
round and there is no gap. The cut must stay derived from the iris
outer ellipse, never hardcoded to one size: iris tube/oval/centre
sliders change the ring, and a hardcoded hole would silently stop
fitting. Passage stays open.

Adam, same day: **Iris Door (wall included)** — the socketed wall
and the house iris portal are ONE build unit. When the player
builds the iris, its socketed wall panel comes with it; nobody
builds a holed wall on its own, and the socket is addon-internal,
not a generic wall piece. As documented in the homestead README
(v1.4): one placement, one recipe/cost, dissolve removes the whole
unit, collision is panel-minus-slit (passage walkable,
petals/membrane non-blocking when open), one animated tagged GLB
(door_open + bf_feel extras), genre themes wall+iris together,
orientation = panel facing (petals both faces, so no wrong-side
door), stacking = one 2.5 m story panel in a wall run, never a
free-standing hole.

Audit state (2026-12-17, carried from the homestead README — owed,
not resolved):

- **Tangent top**: iris outer top is tangent to the panel top
  (centre 1.27 + outer radius 1.23 = 2.50), so the CSG hole (top
  2.485 at default overlap) leaves a 15 mm radial sliver at top
  centre — verify in geometry; centre-drop vs caulk-knot fix is
  Adam's call, not yet chosen.
- **Aperture**: inner ring 1.70 m wide, bottom 0.34 m, top 2.20 m.
  The sill is NOT flush at floor datum; the tube bottom (0.04 m)
  is stepped over. Membrane slit width is unpinned.
- **Collision is owed**: panel-minus-slit collision has not landed
  in game; the proof is not game-ready until it does.

## Stories and the slab band

Story height is exactly 2.5 m, datum to datum. The next story's slab
top sits at 2.5, so its 0.1 m thickness band occupies 2.4–2.5 and
overlaps the top of the wall panel at the perimeter. Clear ceiling
height therefore reads **2.4 m**, and the overlap band is rim/caulk
territory, not a modelling error. The same slab piece is floor above
and ceiling below: roots/moss on the top face, smoother underside as
the ceiling face. It is never flipped.

## Inner and Outer: slab, roof, stairs

Adam's taxonomy, 2026-12-17: **Inner** pieces face the room,
**Outer** pieces face the weather. The floor/ceiling slab is Inner
on both faces. The roof is a separate Outer piece — and for now it
is **flat**: Adam ruled the player wants a flat ceiling more than a
pitched roof; an A-frame is for another day, if ever, and is not
wanted yet. The flat roof tile matches the floor and wall
dimensions: 2.5 × 2.5 m in plan, occupying the same 0.1 m band a
slab would at the story top, Outer crowned face up (slight crown so
weather sheds, no standard shingles), Inner membrane underside as
the ceiling, caulk eaves overhanging the seams. One piece, two
faces, no extra story height, no new increment. Pinned, not built
yet.

There is **no stair piece**. Getting between stories is the vine
ladder and the bounce-shroom (web-game traversal, both Adam's
methods). A stair rising 2.5 m inside one 2.5 m footprint would be
ship's-ladder steep (~45°); if a stair ever lands it probably
wants two tiles of run or an L-shape, and it lands on this table
when it arrives.

## Known divergences and open questions

Audited against origin main `be1cae1` (2026-12-17). Listed, not
silently fixed — code changes belong to their owning lanes.

- **Briar fence is 1 m wide**, off-increment by design (a fence run,
  not a room wall), but its height slider now defaults to 2.5 m via
  the shared height control. Five fence widths = two wall panels.
  Whether fence should gain a 2.5 m run option is open.
- **Corner posts** are a wall/socket toggle (default on, size slider),
  not a separate corner piece. Two panels meeting at 90° each bring a
  post; the caulk corner knot is expected to hide the doubling.
- **Flat roof tile pinned, not built** (above); **no stair piece**
  (ladder/shroom traversal). Both land on this table when built.
- **Tangent top, aperture, collision** are owed as listed in the
  build-unit audit state above: centre-drop vs caulk-knot is Adam's
  call, membrane slit width is unpinned, panel-minus-slit collision
  has not landed in game.
- **Pedestal iris is a different scale**: the Departure-portal variant
  (ring 2.24 m across, centre 1.2 m, trunk pedestal) is a monument,
  not a house door, and does not socket into a 2.5 m panel. Only the
  house preset (2.30 × 2.46 m, centre 1.27 m) fits the socket.
