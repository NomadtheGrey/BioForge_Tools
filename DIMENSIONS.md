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
you stand on. Wall bottoms sit on the datum. The iris sill is flush
with the datum: step over, no climb, no threshold lip.

## The table

| Piece | Footprint / size | Height / thickness | Datum / origin | Provenance |
|---|---|---|---|---|
| Chitin-glass wall panel | 2.5 × 2.5 m | story height exactly 2.5 m | bottom on datum (z=0) | Adam pin; Homestead v1.3 |
| Iris wall socket panel | 2.5 × 2.5 m | story height exactly 2.5 m | bottom on datum, sill flush | Adam pin; Homestead v1.3 |
| Root floor slab | 2.5 × 2.5 m | 0.1 m thick | top surface = datum (z=0 / Godot y=0), bottom −0.1 | Adam pin; Homestead v1.3 |
| House iris ring (outer) | 2.30 m wide × 2.46 m tall ellipse | opening ~1.86 m tall | centre 1.27 m above datum, sill flush | Iris v1.12 house preset (tube 0.15, oval 1.08) |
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
- The socket doorway bottom stays clear of trim; the sill stays flush.

## The socket is parametric

The iris wall socket's filler wedges run from the iris ring out to the
square panel edge, with a collar overlapping the iris tube on both
faces — no gap between door and wall. The filler must be derived from
the iris outer ellipse, never hardcoded to one size: iris tube/oval/
centre sliders change the ring, and a hardcoded socket would silently
stop fitting. Passage stays open (no filler geometry inside the
opening), and collision must never block the membrane slit — the
walkable opening is the slit at full open, ~1.86 m tall.

## Stories and the slab band

Story height is exactly 2.5 m, datum to datum. The next story's slab
top sits at 2.5, so its 0.1 m thickness band occupies 2.4–2.5 and
overlaps the top of the wall panel at the perimeter. Clear ceiling
height therefore reads **2.4 m**, and the overlap band is rim/caulk
territory, not a modelling error. The same slab piece is floor above
and ceiling below: roots/moss on the top face, smoother underside as
the ceiling face. It is never flipped.

## Known divergences and open questions

Audited against origin main `a9e15b3` (2026-12-17). Listed, not
silently fixed — code changes belong to their owning lanes.

- **Briar fence is 1 m wide**, off-increment by design (a fence run,
  not a room wall), but its height slider now defaults to 2.5 m via
  the shared height control. Five fence widths = two wall panels.
  Whether fence should gain a 2.5 m run option is open.
- **Stale 1 m floor wording**: the homestead README's piece list still
  calls the root floor a "1×1 m bark slab" and the root README calls
  homestead "1 m root floor... tiles". The slab is 2.5 × 2.5 m since
  v1.3; those lines predate the pin.
- **Whole-metre origin snap**: homestead's build origin snaps to whole
  metres (toggleable). On a 2.5 m increment, whole-metre snapping can
  park a panel half a metre off the room grid; snap should probably
  follow the 2.5 m increment (or 1.25 m half-increment).
- **Corner posts** are a wall/socket toggle (default on, size slider),
  not a separate corner piece. Two panels meeting at 90° each bring a
  post; the caulk corner knot is expected to hide the doubling.
- **No roof tile or stair piece yet**; both must land on this table
  (2.5 m footprint, datum rules) when they arrive.
- **Pedestal iris is a different scale**: the Departure-portal variant
  (ring 2.24 m across, centre 1.2 m, trunk pedestal) is a monument,
  not a house door, and does not socket into a 2.5 m panel. Only the
  house preset (2.30 × 2.46 m, centre 1.27 m) fits the socket.
