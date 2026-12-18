# critter_anim.gd — animation-vector performer for the bench Critter tab.
#
# Design: critter-slider-design-DRAFT.md (2026-12-18). Motion is runtime,
# so the bench performs it live: a sidecar JSON carries the animation
# vector (base + per-state / per-phase DELTAS, never resolved copies),
# GLB extras carry bf_anim part roles. The game reads the same files.
#
# Vector, fixed order: squash, stretch, anticipation, lag, wobble, ease
# (UI label Smoothness), breathing, lean, blink, bobble, gait_tempo
# (tempo multiplier, not m/s), step_height, twitch, startle, display
# (show-off). 0 absent, ~0.5 noticeable, 1 cartoon max. DRAFT numbers
# until Adam pins them. n/a is a value (null), distinct from 0: a snail's
# step_height is n/a, not "dragging feet". Blink/display are advanced;
# blink defaults n/a for compound-eye/eyeless critters.
#
# Vectors v1.2.0 (Tools 8097704): behavior is the 5th parallel vector
# (mobility rooted<->roaming, voice rate/carry, social, curiosity),
# archetype presets + 8 mortal preset cards with Weird/Friendly/Lively
# macro dials set whole vectors, and weirdness distance (RMS from Earth
# defaults) suggests a budget tier. Schema stays /2, additive.
#
# Bobble vs Wobble (plain-word split): Bobble = whole-body up-down
# travel; Wobble = shape jiggle after landing/stop.
class_name CritterAnim
extends Node

const KEYS := ["squash", "stretch", "anticipation", "lag", "wobble",
	"ease", "breathing", "lean", "blink", "bobble", "gait_tempo",
	"step_height", "twitch", "startle", "display"]
const LABELS := {
	"squash": "Squash", "stretch": "Stretch",
	"anticipation": "Anticipation (crouch first)", "lag": "Lag (parts trail)",
	"wobble": "Wobble (jiggle after landing)", "ease": "Smoothness",
	"breathing": "Breathing", "lean": "Lean", "blink": "Blink",
	"bobble": "Bobble (body up-down travel)",
	"gait_tempo": "Gait tempo (x, not m/s)",
	"step_height": "Step height",
	"twitch": "Twitch (ear/nose flicks)",
	"startle": "Startle (freeze before bolt)",
	"display": "Display (show-off)",
}
# Advanced/folded by default in the panel: real fields, rarely poked.
const ADVANCED_KEYS := ["blink", "display"]
const EYE_TYPES := ["simple", "compound", "eyeless", "stalked"]
const WEIRDNESS_TIERS := ["anchor", "ordinary", "showpiece", "spitball"]
# Behavior: 5th parallel vector. Mobility is the flora/fauna dial
# (plant = stationary behavior, not a kingdom); curiosity is
# approach-and-inspect, distinct from sensory regard's watch.
const BEHAVIOR_KEYS := ["mobility", "voice_rate", "voice_carry",
	"social", "curiosity"]
const BEHAVIOR_LABELS := {
	"mobility": "Mobility (rooted to roaming)",
	"voice_rate": "Voice call rate", "voice_carry": "Voice carry",
	"social": "Social (herd pull)",
	"curiosity": "Curiosity (approach and inspect)",
}
const STATES := ["idle", "move", "hop", "attack", "hurt", "sleep"]
const PHASES := ["anticipation", "airborne", "landing", "settle"]
# bf_anim roles: the coarse five plus lag-part kinds batch 1 needed
# (ears/antennae/whiskers, wings, eyestalks, hoses, garden).
const ROLES := ["body", "head", "limb", "tail", "eye", "lag_part",
	"wing", "eyestalk", "hose", "garden", "spring"]
const LAG_ROLES := ["tail", "lag_part", "wing", "eyestalk", "hose", "garden", "spring"]
const SENSES := ["vision", "hearing", "ground", "smell", "light"]
const SENSORY_KEYS := ["regard", "reaction_s", "attention_s",
	"vision_cone_deg", "vision_m", "vision_facing_deg", "hearing_m",
	"hearing_wall_muffle", "ground_disc_m", "ground_thickness_m",
	"ground_ring", "smell", "smell_drift_m", "smell_wind",
	"light_sensitivity", "light_preference"]
const SENSORY_LABELS := {
	"regard": "Regard (watches you)", "reaction_s": "Reaction delay (s)",
	"attention_s": "Attention span (s)",
	"vision_cone_deg": "Vision cone (degrees)", "vision_m": "Vision range (m)",
	"vision_facing_deg": "Vision facing (deg, 0 fwd, ±90 side)",
	"hearing_m": "Hearing range (m)",
	"hearing_wall_muffle": "Hearing wall muffle",
	"ground_disc_m": "Ground-sense disc (m)",
	"ground_thickness_m": "Ground disc thickness (m)",
	"ground_ring": "Ground ring (0 disc, 1 ring)",
	"smell": "Smell strength", "smell_drift_m": "Smell drift (m)",
	"smell_wind": "Smell wind lean",
	"light_sensitivity": "Light sensitivity",
	"light_preference": "Light preference (-1 night, +1 day)",
}
const SENSORY_RANGES := {
	"regard": [0.0, 1.0], "reaction_s": [0.02, 3.0], "attention_s": [0.1, 60.0],
	"vision_cone_deg": [10.0, 360.0], "vision_m": [0.0, 60.0],
	"vision_facing_deg": [-180.0, 180.0], "hearing_m": [0.0, 60.0],
	"hearing_wall_muffle": [0.0, 1.0], "ground_disc_m": [0.0, 40.0],
	"ground_thickness_m": [0.05, 3.0], "ground_ring": [0.0, 1.0],
	"smell": [0.0, 1.0], "smell_drift_m": [0.0, 60.0], "smell_wind": [0.0, 1.0],
	"light_sensitivity": [0.0, 1.0], "light_preference": [-1.0, 1.0],
}
const SENSE_FIELDS := {
	"vision": ["vision_cone_deg", "vision_m", "vision_facing_deg"],
	"hearing": ["hearing_m", "hearing_wall_muffle"],
	"ground": ["ground_disc_m", "ground_thickness_m", "ground_ring"],
	"smell": ["smell", "smell_drift_m", "smell_wind"],
	"light": ["light_sensitivity", "light_preference"],
}
# Archetype presets + mortal cards + Earth defaults: values copied
# from libraries/vectors v1.2.0 (Tools 8097704); edit there first.
const ARCHETYPE_PRESETS := {
	"Ambusher": {
		"animation": {"squash": 0.15, "stretch": 0.35, "anticipation": 0.9, "lag": 0.35, "wobble": 0.1, "ease": 0.9, "breathing": 0.2, "lean": 0.35, "blink": 0.1, "bobble": 0.05, "gait_tempo": 0.7, "step_height": 0.5, "twitch": 0.2, "startle": 0.1, "display": 0.1},
		"sensory": {"regard": 0.9, "reaction_s": 0.12, "attention_s": 20.0, "vision_cone_deg": 100.0, "vision_m": 25.0, "vision_facing_deg": 0.0, "hearing_m": 14.0, "ground_disc_m": 8.0, "smell": 0.5},
		"senses_on": {"vision": true, "hearing": true, "ground": true, "smell": true, "light": true},
		"behavior": {"mobility": 0.25, "voice_rate": 0.05, "voice_carry": 0.2, "social": 0.05, "curiosity": 0.2},
	},
	"Grazer": {
		"animation": {"squash": 0.25, "stretch": 0.2, "anticipation": 0.35, "lag": 0.6, "wobble": 0.3, "ease": 0.65, "breathing": 0.65, "lean": 0.35, "blink": 0.55, "bobble": 0.3, "gait_tempo": 0.8, "step_height": 0.4, "twitch": 0.5, "startle": 0.65, "display": 0.25},
		"sensory": {"regard": 0.3, "reaction_s": 0.35, "attention_s": 4.0, "vision_cone_deg": 300.0, "vision_m": 14.0, "vision_facing_deg": 90.0, "hearing_m": 12.0, "ground_disc_m": 6.0, "smell": 0.8},
		"senses_on": {"vision": true, "hearing": true, "ground": true, "smell": true, "light": true},
		"behavior": {"mobility": 0.55, "voice_rate": 0.35, "voice_carry": 0.5, "social": 0.85, "curiosity": 0.3},
	},
	"Darting Prey": {
		"animation": {"squash": 0.5, "stretch": 0.6, "anticipation": 0.75, "lag": 0.85, "wobble": 0.45, "ease": 0.85, "breathing": 0.9, "lean": 0.65, "blink": 0.85, "bobble": 0.55, "gait_tempo": 1.3, "step_height": 0.65, "twitch": 0.9, "startle": 0.95, "display": 0.15},
		"sensory": {"regard": 0.55, "reaction_s": 0.08, "attention_s": 2.0, "vision_cone_deg": 320.0, "vision_m": 16.0, "vision_facing_deg": 90.0, "hearing_m": 18.0, "ground_disc_m": 10.0, "smell": 0.6},
		"senses_on": {"vision": true, "hearing": true, "ground": true, "smell": true, "light": true},
		"behavior": {"mobility": 0.8, "voice_rate": 0.5, "voice_carry": 0.6, "social": 0.6, "curiosity": 0.45},
	},
	"Sentinel": {
		"animation": {"squash": 0.15, "stretch": 0.25, "anticipation": 0.5, "lag": 0.45, "wobble": 0.2, "ease": 0.8, "breathing": 0.45, "lean": 0.3, "blink": 0.4, "bobble": 0.15, "gait_tempo": 0.85, "step_height": 0.45, "twitch": 0.45, "startle": 0.5, "display": 0.7},
		"sensory": {"regard": 0.95, "reaction_s": 0.18, "attention_s": 30.0, "vision_cone_deg": 240.0, "vision_m": 30.0, "vision_facing_deg": 0.0, "hearing_m": 20.0, "ground_disc_m": 7.0, "smell": 0.45},
		"senses_on": {"vision": true, "hearing": true, "ground": true, "smell": true, "light": true},
		"behavior": {"mobility": 0.35, "voice_rate": 0.7, "voice_carry": 0.9, "social": 0.75, "curiosity": 0.35},
	},
}
const MORTAL_PRESETS := {
	"greeter": {
		"label": "Greeter",
		"example": "Hello Frog",
		"blurb": "Waves first, asks questions later.",
		"animation": {"squash": 0.55, "anticipation": 0.7, "lag": 0.75, "wobble": 0.65, "breathing": 0.65, "blink": 0.8, "bobble": 0.6, "twitch": 0.7, "startle": 0.35, "display": 1.0},
		"sensory": {"regard": 1.0, "reaction_s": 0.18, "vision_cone_deg": 260, "hearing_m": 14},
		"behavior": {"mobility": 0.55, "social": 0.75, "curiosity": 0.95, "voice_rate": 1.0, "voice_carry": 1.0},
	},
	"shy_prey": {
		"label": "Shy Prey",
		"example": "Burrow Mouse",
		"blurb": "Freeze, then bolt.",
		"animation": {"squash": 0.3, "stretch": 0.4, "anticipation": 0.55, "lag": 0.75, "ease": 0.85, "breathing": 0.85, "blink": 0.75, "bobble": 0.4, "gait_tempo": 1.15, "twitch": 0.9, "startle": 0.9, "display": 0.3},
		"sensory": {"regard": 0.3, "reaction_s": 0.14, "vision_cone_deg": 300, "hearing_m": 11, "ground_disc_m": 6, "smell": 0.8},
		"behavior": {"mobility": 0.85, "social": 0.7, "curiosity": 0.6, "voice_rate": 0.35, "voice_carry": 0.415},
	},
	"grazer": {
		"label": "Grazer",
		"example": "Valley Goat",
		"blurb": "Calm, social, nose-led.",
		"animation": {"squash": 0.18, "stretch": 0.18, "anticipation": 0.4, "lag": 0.6, "wobble": 0.25, "ease": 0.6, "breathing": 0.6, "lean": 0.4, "blink": 0.5, "bobble": 0.25, "gait_tempo": 0.85, "twitch": 0.55, "startle": 0.55, "display": 0.4},
		"sensory": {"regard": 0.4, "reaction_s": 0.35, "vision_cone_deg": 300, "ground_disc_m": 8, "smell": 0.8},
		"behavior": {"mobility": 0.7, "social": 0.85, "curiosity": 0.55, "voice_rate": 0.55, "voice_carry": 0.595},
	},
	"ambusher": {
		"label": "Ambusher",
		"example": "Chitin-Stalker",
		"blurb": "Stillness is the gait.",
		"animation": {"squash": 0.1, "stretch": 0.25, "anticipation": 0.9, "lag": 0.55, "wobble": 0.15, "ease": 0.95, "breathing": 0.3, "lean": 0.35, "blink": 0.1, "bobble": 0.1, "gait_tempo": 0.65, "twitch": 0.25, "startle": 0.1, "display": 0.5},
		"sensory": {"regard": 0.95, "reaction_s": 0.13, "vision_cone_deg": 120, "vision_m": 20, "ground_disc_m": 11, "smell": 0.7},
		"behavior": {"mobility": 0.35, "social": 0.1, "curiosity": 0.3, "voice_rate": 0.2, "voice_carry": 0.28},
	},
	"sentinel": {
		"label": "Sentinel",
		"example": "Meadowback",
		"blurb": "Watches the whole meadow.",
		"animation": {"squash": 0.2, "anticipation": 0.4, "lag": 0.8, "wobble": 0.45, "ease": 0.65, "breathing": 0.6, "lean": 0.55, "blink": 0.4, "bobble": 0.4, "gait_tempo": 0.8, "twitch": 0.4, "startle": 0.3, "display": 0.6},
		"sensory": {"regard": 0.85, "reaction_s": 0.4, "attention_s": 12, "vision_cone_deg": 280, "ground_disc_m": 12, "smell": 0.8},
		"behavior": {"mobility": 0.55, "social": 0.65, "curiosity": 0.45, "voice_rate": 0.65, "voice_carry": 0.685},
	},
	"show_off": {
		"label": "Show-Off",
		"example": "Pan Piper",
		"blurb": "Lag parts performing.",
		"animation": {"squash": 0.3, "stretch": 0.35, "anticipation": 0.65, "lag": 0.8, "wobble": 0.5, "ease": 0.85, "breathing": 0.55, "lean": 0.65, "blink": 0.6, "bobble": 0.55, "twitch": 0.65, "startle": 0.3, "display": 1.0},
		"sensory": {"regard": 0.9, "reaction_s": 0.22, "vision_cone_deg": 220, "hearing_m": 16},
		"behavior": {"mobility": 0.8, "social": 0.65, "curiosity": 0.85, "voice_rate": 0.95, "voice_carry": 0.955},
	},
	"sleepy_giant": {
		"label": "Sleepy Giant",
		"example": "Deep Reef",
		"blurb": "Huge, slow, unbothered.",
		"animation": {"squash": 0.25, "stretch": 0.15, "anticipation": 0.4, "lag": 0.85, "wobble": 0.45, "ease": 0.75, "breathing": 0.6, "lean": 0.5, "blink": 0.3, "bobble": 0.35, "gait_tempo": 0.6, "twitch": 0.3, "startle": 0.25, "display": 0.6},
		"sensory": {"regard": 0.5, "reaction_s": 0.7, "attention_s": 10, "ground_disc_m": 14, "smell": 0.85},
		"behavior": {"mobility": 0.3, "social": 0.4, "curiosity": 0.35, "voice_rate": 0.3, "voice_carry": 0.37},
	},
	"darting_pest": {
		"label": "Darting Pest",
		"example": "Pond Skater",
		"blurb": "Small, everywhere at once.",
		"animation": {"squash": 0.3, "stretch": 0.5, "anticipation": 0.7, "lag": 0.8, "wobble": 0.45, "ease": 0.9, "breathing": 0.55, "lean": 0.75, "blink": 0.3, "bobble": 0.55, "gait_tempo": 1.3, "twitch": 0.8, "startle": 0.8, "display": 0.45},
		"sensory": {"regard": 0.45, "reaction_s": 0.1, "vision_cone_deg": 320, "ground_disc_m": 8, "smell": 0.6},
		"behavior": {"mobility": 0.9, "social": 0.55, "curiosity": 0.65, "voice_rate": 0.25, "voice_carry": 0.325},
	},
}
const MORTAL_DIALS := ["weird", "friendly", "lively"]
const EARTH_ANIM := {"squash": 0.2, "stretch": 0.2, "anticipation": 0.4, "lag": 0.4, "wobble": 0.2, "ease": 0.6, "breathing": 0.5, "lean": 0.3, "blink": 0.5, "bobble": 0.25, "gait_tempo": 1.0, "step_height": 0.4, "twitch": 0.3, "startle": 0.45, "display": 0.25}
const EARTH_SENSORY := {"regard": 0.3, "reaction_s": 0.3, "attention_s": 4.0, "vision_cone_deg": 200.0, "vision_m": 12.0, "vision_facing_deg": 45.0, "hearing_m": 10.0, "hearing_wall_muffle": 0.5, "ground_disc_m": 2.0, "ground_thickness_m": 0.3, "ground_ring": 0.3, "smell": 0.4, "smell_drift_m": 8.0, "smell_wind": 0.5, "light_sensitivity": 0.5, "light_preference": 0.0}
const EARTH_BEHAVIOR := {"mobility": 0.65, "voice_rate": 0.35, "voice_carry": 0.4, "social": 0.45, "curiosity": 0.4}
const DEFAULT_PHASE_PORTIONS := {"anticipation": 0.25, "airborne": 0.35,
	"landing": 0.15, "settle": 0.25}

var sidecar: Dictionary = {}
var state := "idle"
var phase := 0.0          # 0..1 cycle position
var playing := true
var slowmo := 1.0         # 0.05..1 time scale from the panel
var target: Node3D
var debug_shapes := true
var _debug_root: Node3D
var _parts: Array = []    # {node, role, index, rest_pos, rest_rot, rest_scale}

func _init() -> void:
	sidecar = default_sidecar("proof_spheres")

# --- sidecar ---------------------------------------------------------------

static func default_vector() -> Dictionary:
	# Canonical DEFAULT_ANIM (libraries/vectors v1.2.0).
	return {"squash": 0.3, "stretch": 0.3, "anticipation": 0.4,
		"lag": 0.5, "wobble": 0.4, "ease": 0.7, "breathing": 0.5,
		"lean": 0.4, "blink": 0.5, "bobble": 0.4, "gait_tempo": 1.0,
		"step_height": 0.4, "twitch": 0.4, "startle": 0.4, "display": 0.3}

static func default_behavior() -> Dictionary:
	return {"mobility": 0.5, "voice_rate": 0.3, "voice_carry": 0.4,
		"social": 0.4, "curiosity": 0.4}

# Blink defaults n/a where there is nothing to blink with (compound
# eyes do not blink; eyeless neither). Numeric blink on an older
# sidecar stays valid -- n/a is the default, not a ban.
static func blink_default(eye_type: String) -> Variant:
	return null if eye_type in ["compound", "eyeless"] else 0.5

static func default_sensory() -> Dictionary:
	return {"regard": 0.4, "reaction_s": 0.3, "attention_s": 4.0,
		"vision_cone_deg": 180.0, "vision_m": 12.0, "vision_facing_deg": 0.0,
		"hearing_m": 10.0, "hearing_wall_muffle": 0.5, "ground_disc_m": 4.0,
		"ground_thickness_m": 0.4, "ground_ring": 0.5, "smell": 0.4,
		"smell_drift_m": 10.0, "smell_wind": 0.5,
		"light_sensitivity": 0.5, "light_preference": 0.0}

static func default_sidecar(critter_id: String) -> Dictionary:
	# Canonical schema bioforge-critter-sidecar/2 (libraries/vectors
	# v1.2.0); /1 and older /2 cards upgrade with additive defaults
	# (sensory/behavior/display) on read.
	var card := {
		"schema": "bioforge-critter-sidecar/2", "vectors_version": "1.2.0",
		"critter_id": critter_id, "body_class": "part_built",
		"gait": "bobble-drift", "body": {"size_m": 0.8}, "feel": {},
		"animation": {"base": default_vector(), "overrides": {
			"states": {}, "phases": {}, "phase_fractions": {}}},
		"sensory": {"base": default_sensory(),
			"senses_on": {"vision": true, "hearing": true, "ground": true,
				"smell": true, "light": true}, "overrides": {}},
		"behavior": {"base": default_behavior(), "overrides": {}},
		"eye_type": "simple", "weirdness_tier": null, "verdict": "",
		"parts": [], "flags": [],
	}
	card.weirdness_distance = weirdness_distance(card)
	card.suggested_weirdness_tier = suggest_weirdness_tier(
		card.weirdness_distance)
	return card

static func base_of(card: Dictionary) -> Dictionary:
	return card.get("animation", {}).get("base", {})

static func overrides_of(card: Dictionary) -> Dictionary:
	return card.get("animation", {}).get("overrides", {})

static func is_absent(card: Dictionary, for_state: String) -> bool:
	var states: Dictionary = overrides_of(card).get("states", {})
	return states.has(for_state) and states[for_state] == null

static func is_na(card: Dictionary, key: String) -> bool:
	return base_of(card).get(key) == null

# Fill missing fields, clamp values, keep nulls (n/a) null. Returns a
# clean copy; unknown keys are dropped so copy/paste across body classes
# can't smuggle nonsense in.
# Fill missing fields, clamp values, keep nulls (n/a) null. Accepts the
# canonical bioforge-critter-sidecar/1 schema and the bench's earlier
# flat draft (species/base/overrides/gait_speed/absent_states/na) on
# read; always writes canonical. Unknown keys drop, so copy/paste
# across body classes can't smuggle nonsense in.
static func normalize(raw: Dictionary) -> Dictionary:
	var critter_id := str(raw.get("critter_id", raw.get("species", "unnamed")))
	var out := default_sidecar(critter_id)
	var class_map := {"T": "template", "P": "part_built", "S": "soft",
		"G": "generated", "S+P": "soft"}
	var body_class := str(raw.get("body_class", "part_built"))
	out.body_class = class_map.get(body_class, body_class)
	if not ["template", "part_built", "soft", "generated"].has(out.body_class):
		out.body_class = "part_built"
	out.gait = str(raw.get("gait", out.gait))
	if raw.get("body") is Dictionary:
		out.body = (raw.body as Dictionary).duplicate()
	if raw.has("size_m"):
		out.body.size_m = float(raw.size_m)
	if raw.get("feel") is Dictionary:
		out.feel = (raw.feel as Dictionary).duplicate()
	if raw.get("parts") is Array:
		out.parts = (raw.parts as Array).duplicate()
	var anim: Dictionary = raw.get("animation", {})
	var base: Dictionary = anim.get("base", raw.get("base", {})).duplicate()
	if base.has("gait_speed") and not base.has("gait_tempo"):
		base.gait_tempo = base.gait_speed
	for key in KEYS:
		if base.has(key):
			out.animation.base[key] = null if base[key] == null or str(base[key]) == "n/a" else \
				clampf(float(base[key]), 0.2 if key == "gait_tempo" else 0.0,
					2.5 if key == "gait_tempo" else 1.0)
	for key in raw.get("na", []):
		if KEYS.has(str(key)):
			out.animation.base[str(key)] = null
	var eye_type := str(raw.get("eye_type", "simple"))
	out.eye_type = eye_type if EYE_TYPES.has(eye_type) else "simple"
	if not base.has("blink"):
		out.animation.base.blink = blink_default(out.eye_type)
	# Soft critters have no step height (class band in vectors library).
	if out.body_class == "soft":
		out.animation.base.step_height = null
	var ov: Dictionary = anim.get("overrides", {})
	var states_raw: Variant = ov.get("states", raw.get("overrides", {}))
	var states := {}
	if states_raw is Dictionary:
		for s in states_raw:
			if STATES.has(str(s)):
				states[str(s)] = null if states_raw[s] == null \
					else _clean_delta_map(states_raw[s])
	for s in raw.get("absent_states", []):
		if STATES.has(str(s)):
			states[str(s)] = null
	out.animation.overrides.states = states
	var phases_raw: Variant = ov.get("phases", raw.get("phase_overrides", {}))
	var phases := {}
	if phases_raw is Dictionary:
		for s in phases_raw:
			if STATES.has(str(s)) and phases_raw[s] is Dictionary:
				phases[str(s)] = {}
				for ph in phases_raw[s]:
					if PHASES.has(str(ph)):
						phases[str(s)][str(ph)] = \
							_clean_delta_map(phases_raw[s][ph])
	out.animation.overrides.phases = phases
	var frac_raw: Variant = ov.get("phase_fractions",
		raw.get("phase_portions", {}))
	var fractions := {}
	if frac_raw is Dictionary:
		for s in frac_raw:
			if STATES.has(str(s)) and frac_raw[s] is Dictionary:
				var portions := {}
				var total := 0.0
				for ph in PHASES:
					portions[ph] = clampf(float(frac_raw[s].get(ph,
						DEFAULT_PHASE_PORTIONS[ph])), 0.01, 0.97)
					total += portions[ph]
				for ph in PHASES:
					portions[ph] = portions[ph] / total
				fractions[str(s)] = portions
	out.animation.overrides.phase_fractions = fractions
	# Sensory vector (schema /2): /1 cards get defaults; disabled senses
	# keep stored sliders (reversible), resolve_sensory makes them n/a.
	var sensory_raw: Dictionary = raw.get("sensory", {})
	var sensory_base: Dictionary = sensory_raw.get("base", {})
	for key in SENSORY_KEYS:
		if sensory_base.has(key) and sensory_base[key] != null:
			var r: Array = SENSORY_RANGES[key]
			out.sensory.base[key] = clampf(float(sensory_base[key]),
				float(r[0]), float(r[1]))
	var senses_raw: Dictionary = sensory_raw.get("senses_on", {})
	for sense in SENSES:
		if senses_raw.has(sense):
			out.sensory.senses_on[sense] = bool(senses_raw[sense])
	var sensory_ov: Dictionary = sensory_raw.get("overrides", {})
	var sensory_states := {}
	var sensory_states_raw: Dictionary = sensory_ov.get("states", {})
	for st in sensory_states_raw:
		if STATES.has(str(st)):
			sensory_states[str(st)] = null if sensory_states_raw[st] == null \
				else _clean_sensory_delta_map(sensory_states_raw[st])
	out.sensory.overrides = {"states": sensory_states}
	# Behavior vector (v1.2 additive): older cards get defaults;
	# state overrides are deltas, null state = absent behavior.
	var behavior_raw: Dictionary = raw.get("behavior", {})
	var behavior_base: Dictionary = behavior_raw.get("base", {})
	for key in BEHAVIOR_KEYS:
		if behavior_base.has(key):
			out.behavior.base[key] = null \
				if behavior_base[key] == null \
				or str(behavior_base[key]) == "n/a" \
				else clampf(float(behavior_base[key]), 0.0, 1.0)
	var behavior_states := {}
	var behavior_states_raw: Dictionary = \
		behavior_raw.get("overrides", {}).get("states", {})
	for st in behavior_states_raw:
		if STATES.has(str(st)):
			behavior_states[str(st)] = null \
				if behavior_states_raw[st] == null \
				else _clean_behavior_delta_map(behavior_states_raw[st])
	out.behavior.overrides = {"states": behavior_states}
	# Weirdness budget: assigned tier/verdict ride along (assigned
	# wins); distance + suggested tier always recompute from vectors.
	if WEIRDNESS_TIERS.has(str(raw.get("weirdness_tier", ""))):
		out.weirdness_tier = str(raw.weirdness_tier)
	out.verdict = str(raw.get("verdict", ""))
	if ARCHETYPE_PRESETS.has(str(raw.get("archetype_preset", ""))):
		out.archetype_preset = str(raw.archetype_preset)
	if raw.get("mortal") is Dictionary \
			and MORTAL_PRESETS.has(str(raw.mortal.get("preset", ""))):
		out.mortal = {"preset": str(raw.mortal.preset),
			"weird": clampf(float(raw.mortal.get("weird", 0.5)), 0.0, 1.0),
			"friendly": clampf(float(raw.mortal.get("friendly", 0.5)), 0.0, 1.0),
			"lively": clampf(float(raw.mortal.get("lively", 0.5)), 0.0, 1.0)}
	if raw.get("flags") is Array:
		out.flags = (raw.flags as Array).duplicate()
	if str(raw.get("schema", "")).ends_with("/1") \
			or not raw.has("behavior") or not base.has("display"):
		out.flags.append(
			"upgraded sidecar: additive defaults added (sensory/behavior/display)")
	out.weirdness_distance = weirdness_distance(out)
	out.suggested_weirdness_tier = suggest_weirdness_tier(
		out.weirdness_distance)
	return out

static func _clean_behavior_delta_map(raw: Variant) -> Dictionary:
	var out := {}
	if raw is Dictionary:
		for key in raw:
			if BEHAVIOR_KEYS.has(str(key)) and raw[key] != null:
				out[str(key)] = clampf(float(raw[key]), -1.0, 1.0)
	return out

# Resolved behavior: base + state deltas, clamped; n/a stays null;
# absent behavior state (null) resolves null whole.
static func resolve_behavior(card: Dictionary, for_state := "") -> Variant:
	var behavior: Dictionary = card.get("behavior", {})
	var out: Dictionary = default_behavior()
	var base: Dictionary = behavior.get("base", {})
	for key in BEHAVIOR_KEYS:
		out[key] = null if base.get(key) == null and base.has(key) \
			else float(base.get(key, out[key]))
	var states: Dictionary = behavior.get("overrides", {}).get("states", {})
	if for_state != "" and states.has(for_state):
		if states[for_state] == null:
			return null
		for key in states[for_state]:
			if out.get(key) != null:
				out[key] = float(out[key]) + float(states[for_state][key])
	for key in BEHAVIOR_KEYS:
		if out.get(key) != null:
			out[key] = clampf(float(out[key]), 0.0, 1.0)
	return out

# --- weirdness distance + presets (vectors v1.2.0) ---------------------------

static func _normalized_distance(values: Dictionary, earth: Dictionary,
		ranges: Dictionary) -> float:
	var total := 0.0
	var count := 0
	for field in earth:
		var value: Variant = values.get(field, earth[field])
		if value == null or str(value) == "n/a":
			continue
		var r: Array = ranges[field]
		var span := float(r[1]) - float(r[0])
		if span == 0.0:
			span = 1.0
		var d := (float(value) - float(earth[field])) / span
		total += d * d
		count += 1
	return sqrt(total / count) if count else 0.0

# RMS normalized distance of animation+sensory+behavior from Earth
# defaults, 0 = Earth-normal. Disabled senses and n/a fields do not
# count (absence is not weirdness by itself).
static func weirdness_distance(card: Dictionary) -> float:
	var anim: Dictionary = card.get("animation", {}).get("base", {})
	var sensory: Dictionary = card.get("sensory", {}).get("base", {}).duplicate()
	var senses_on: Dictionary = card.get("sensory", {}).get("senses_on", {})
	for sense in SENSE_FIELDS:
		if not bool(senses_on.get(sense, true)):
			for field in SENSE_FIELDS[sense]:
				sensory[field] = null
	var behavior: Dictionary = card.get("behavior", {}).get("base", {})
	var anim_ranges := {}
	for key in KEYS:
		anim_ranges[key] = [0.2, 2.5] if key == "gait_tempo" else [0.0, 1.0]
	var behavior_ranges := {}
	for key in BEHAVIOR_KEYS:
		behavior_ranges[key] = [0.0, 1.0]
	var parts := [
		_normalized_distance(anim, EARTH_ANIM, anim_ranges),
		_normalized_distance(sensory, EARTH_SENSORY, SENSORY_RANGES),
		_normalized_distance(behavior, EARTH_BEHAVIOR, behavior_ranges)]
	var total := 0.0
	for d in parts:
		total += d * d
	return snappedf(sqrt(total / parts.size()), 0.0001)

# Suggestion only -- the assigned weirdness_tier wins.
static func suggest_weirdness_tier(distance: float) -> String:
	if distance < 0.10:
		return "anchor"
	if distance < 0.20:
		return "ordinary"
	if distance < 0.30:
		return "showpiece"
	return "spitball"

static func _merged(defaults: Dictionary, over: Dictionary) -> Dictionary:
	var out := defaults.duplicate()
	for key in over:
		out[key] = over[key]
	return out

# Archetype preset: set whole vectors at once, sliders fine-tune.
# Body/feel/gait/parts/overrides untouched; normalize clamps (soft
# step_height drops to n/a) and recomputes weirdness.
static func apply_preset(card: Dictionary, preset_name: String) -> Dictionary:
	if not ARCHETYPE_PRESETS.has(preset_name):
		return normalize(card)
	var preset: Dictionary = ARCHETYPE_PRESETS[preset_name]
	var out := card.duplicate(true)
	out.animation.base = _merged(default_vector(), preset.animation)
	out.sensory.base = _merged(default_sensory(), preset.sensory)
	out.sensory.senses_on = preset.senses_on.duplicate()
	out.behavior = {"base": _merged(default_behavior(), preset.behavior),
		"overrides": card.get("behavior", {}).get("overrides", {})}
	out.archetype_preset = preset_name
	out.erase("mortal")
	return normalize(out)

# Mortal layer: preset card + Weird/Friendly/Lively dials (0..1,
# 0.5 = card as dealt). Weird interpolates Earth<->card and beyond
# toward showpiece; spitball is never a dial position (extrapolation
# scales back if it would suggest spitball). Friendly: regard/
# curiosity/social/voice/display up, startle down. Lively: tempo/
# twitch/bobble/breathing up, reaction quicker. Writes full vectors;
# accordion sliders fine-tune after.
static func apply_mortal_preset(card: Dictionary, preset_name: String,
		weird := 0.5, friendly := 0.5, lively := 0.5) -> Dictionary:
	if not MORTAL_PRESETS.has(preset_name):
		return normalize(card)
	weird = clampf(weird, 0.0, 1.0)
	friendly = clampf(friendly, 0.0, 1.0)
	lively = clampf(lively, 0.0, 1.0)
	var preset: Dictionary = MORTAL_PRESETS[preset_name]
	var out := card.duplicate(true)
	out.animation.base = _merged(default_vector(), preset.animation)
	out.sensory.base = _merged(default_sensory(), preset.sensory)
	out.sensory.senses_on = {"vision": true, "hearing": true,
		"ground": true, "smell": true, "light": true}
	out.behavior = {"base": _merged(default_behavior(), preset.behavior),
		"overrides": card.get("behavior", {}).get("overrides", {})}
	out = normalize(out)
	# Weird dial: factor 0 at Earth, 1 at card, up to 2 extrapolated.
	var factor := weird * 2.0
	_scale_from_earth(out, factor)
	out = normalize(out)
	var capped := false
	for i in 8:
		if not (weird > 0.5
				and suggest_weirdness_tier(weirdness_distance(out)) == "spitball"):
			break
		_scale_from_earth(out, 0.8)
		out = normalize(out)
		capped = true
	if capped:
		out.flags.append("weird dial capped below spitball (hand-made only)")
	var d := friendly - 0.5
	if d != 0.0:
		out.sensory.base.regard = float(out.sensory.base.regard) + 0.6 * d
		out.behavior.base.curiosity = float(out.behavior.base.curiosity) + 0.6 * d
		out.behavior.base.social = float(out.behavior.base.social) + 0.5 * d
		out.behavior.base.voice_rate = float(out.behavior.base.voice_rate) + 0.5 * d
		out.behavior.base.voice_carry = float(out.behavior.base.voice_carry) + 0.4 * d
		out.animation.base.display = float(out.animation.base.display) + 0.3 * d
		out.animation.base.startle = float(out.animation.base.startle) - 0.6 * d
	d = lively - 0.5
	if d != 0.0:
		out.animation.base.gait_tempo = float(out.animation.base.gait_tempo) * (1.0 + 0.9 * d)
		out.animation.base.twitch = float(out.animation.base.twitch) + 0.5 * d
		out.animation.base.bobble = float(out.animation.base.bobble) + 0.4 * d
		out.animation.base.breathing = float(out.animation.base.breathing) + 0.35 * d
		out.sensory.base.reaction_s = float(out.sensory.base.reaction_s) * (1.0 - 0.45 * d)
	# Final spitball cap AFTER friendly/lively too: the library caps
	# before those dials, so max dials there still suggest spitball;
	# the rule is spitball is never a dial position, so bench holds
	# the line at the end (flagged, Tools lane to reconcile).
	out = normalize(out)
	for i in 8:
		if not (weird > 0.5
				and suggest_weirdness_tier(weirdness_distance(out)) == "spitball"):
			break
		_scale_from_earth(out, 0.8)
		out = normalize(out)
		if not out.flags.has(
				"weird dial capped below spitball (hand-made only)"):
			out.flags.append(
				"weird dial capped below spitball (hand-made only)")
	out.mortal = {"preset": preset_name, "weird": weird,
		"friendly": friendly, "lively": lively}
	out.erase("archetype_preset")
	return normalize(out)

static func _scale_from_earth(card: Dictionary, factor: float) -> void:
	for pair in [[card.animation.base, EARTH_ANIM],
			[card.sensory.base, EARTH_SENSORY],
			[card.behavior.base, EARTH_BEHAVIOR]]:
		var base: Dictionary = pair[0]
		var earth: Dictionary = pair[1]
		for field in earth:
			if base.has(field) and base[field] != null:
				base[field] = float(earth[field]) \
					+ (float(base[field]) - float(earth[field])) * factor

static func _clean_sensory_delta_map(raw: Variant) -> Dictionary:
	var out := {}
	if raw is Dictionary:
		for key in raw:
			if SENSORY_KEYS.has(str(key)) and raw[key] != null:
				var r: Array = SENSORY_RANGES[str(key)]
				out[str(key)] = clampf(float(raw[key]),
					-(float(r[1]) - float(r[0])), float(r[1]) - float(r[0]))
	return out

# Resolved sensory: base + state deltas; disabled sense fields resolve
# null (n/a, distinct from enabled-at-0); regard/reaction/attention
# always live. Absent sensory state (null) resolves null whole.
static func resolve_sensory(card: Dictionary, for_state := "") -> Variant:
	var sensory: Dictionary = card.get("sensory", {})
	var out: Dictionary = default_sensory()
	var base: Dictionary = sensory.get("base", {})
	for key in SENSORY_KEYS:
		if base.get(key) != null:
			out[key] = float(base[key])
	var states: Dictionary = sensory.get("overrides", {}).get("states", {})
	if for_state != "" and states.has(for_state):
		if states[for_state] == null:
			return null
		for key in states[for_state]:
			out[key] = float(out[key]) + float(states[for_state][key])
	for key in SENSORY_KEYS:
		var r: Array = SENSORY_RANGES[key]
		out[key] = clampf(float(out[key]), float(r[0]), float(r[1]))
	var senses_on: Dictionary = sensory.get("senses_on", {})
	for sense in SENSE_FIELDS:
		if not bool(senses_on.get(sense, true)):
			for key in SENSE_FIELDS[sense]:
				out[key] = null
	return out

static func _clean_delta_map(raw: Variant) -> Dictionary:
	var out := {}
	if raw is Dictionary:
		for key in raw:
			var k := "gait_tempo" if str(key) == "gait_speed" else str(key)
			if KEYS.has(k) and raw[key] != null and str(raw[key]) != "n/a":
				out[k] = clampf(float(raw[key]), -1.0, 1.0)
	return out

static func load_sidecar(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var parsed: Variant = JSON.parse_string(
		FileAccess.get_file_as_string(path))
	return normalize(parsed) if parsed is Dictionary else {}

static func save_sidecar(card: Dictionary, path: String) -> bool:
	DirAccess.make_dir_recursive_absolute(
		ProjectSettings.globalize_path(path.get_base_dir()))
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		return false
	f.store_string(JSON.stringify(normalize(card), "\t"))
	return true

static func phase_fractions(card: Dictionary, for_state: String) -> Dictionary:
	return overrides_of(card).get("phase_fractions", {}).get(
		for_state, DEFAULT_PHASE_PORTIONS)

# Which phase portion a cycle position falls in, per stored fractions.
static func phase_name_at(card: Dictionary, for_state: String,
		cycle: float) -> String:
	var portions := phase_fractions(card, for_state)
	var acc := 0.0
	for ph in PHASES:
		acc += float(portions.get(ph, DEFAULT_PHASE_PORTIONS[ph]))
		if cycle < acc:
			return ph
	return "settle"

# Smooth phase weight (raised-cosine feather, vectors library rule:
# phase overrides blend, never snap).
static func phase_window(card: Dictionary, for_state: String,
		phase_name: String, cycle: float) -> float:
	var portions := phase_fractions(card, for_state)
	var start := 0.0
	for ph in PHASES:
		if ph == phase_name:
			break
		start += float(portions.get(ph, DEFAULT_PHASE_PORTIONS[ph]))
	var width := float(portions.get(phase_name,
		DEFAULT_PHASE_PORTIONS[phase_name]))
	var d := fposmod(cycle - start, 1.0)
	if d >= width or width <= 0.0:
		return 0.0
	var feather := minf(width * 0.5, 0.15)
	var smooth := func(x: float) -> float:
		var c := clampf(x, 0.0, 1.0)
		return c * c * (3.0 - 2.0 * c)
	return smooth.call(d / feather) * smooth.call((width - d) / feather)

# Resolved vector: base + state delta + phase deltas. With cycle >= 0
# phase deltas blend by smooth window (performer); with a phase name
# and no cycle that phase applies at full weight (panel display).
# n/a stays null; absent state falls back to idle's vector (panel
# says so out loud rather than inventing a behavior).
static func resolve(card: Dictionary, for_state: String,
		phase_name := "", cycle := -1.0) -> Dictionary:
	var use_state := for_state
	if is_absent(card, for_state):
		use_state = "idle"
	var out: Dictionary = base_of(card).duplicate()
	var deltas: Dictionary = overrides_of(card).get("states", {}).get(
		use_state, {})
	if deltas == null:
		deltas = {}
	for key in deltas:
		if out.get(key) != null:
			out[key] = float(out[key]) + float(deltas[key])
	var phase_deltas: Dictionary = overrides_of(card).get("phases", {}) \
		.get(use_state, {})
	for ph in PHASES:
		var pd: Dictionary = phase_deltas.get(ph, {})
		if pd.is_empty():
			continue
		var weight := phase_window(card, use_state, ph, cycle) \
			if cycle >= 0.0 else (1.0 if ph == phase_name else 0.0)
		if weight <= 0.0:
			continue
		for key in pd:
			if out.get(key) != null:
				out[key] = float(out[key]) + float(pd[key]) * weight
	for key in KEYS:
		if out.get(key) != null:
			out[key] = clampf(float(out[key]),
				0.2 if key == "gait_tempo" else 0.0,
				2.5 if key == "gait_tempo" else 1.0)
	return out

# --- bf_anim tags ------------------------------------------------------------

# Read bf_anim / bf_pivot from metadata or GLB extras, same routes as
# feel_tags.gd. Name fallback: Part_anim-limb.
static func read_anim(node: Node) -> Dictionary:
	var out := {"role": "", "pivot": ""}
	if node.has_meta("bf_anim"):
		out.role = str(node.get_meta("bf_anim"))
	if node.has_meta("bf_pivot"):
		out.pivot = str(node.get_meta("bf_pivot"))
	if out.role == "":
		for meta_key in ["extras", "gltf_extras"]:
			if node.has_meta(meta_key) and node.get_meta(meta_key) is Dictionary:
				var ex: Dictionary = node.get_meta(meta_key)
				if ex.has("bf_anim"):
					out.role = str(ex["bf_anim"])
				if ex.has("bf_pivot"):
					out.pivot = str(ex["bf_pivot"])
	if out.role == "":
		var i := node.name.find("_anim-")
		if i >= 0:
			# Longest role match: lag_part itself contains an underscore.
			var rest := node.name.substr(i + 6).to_lower()
			for role in ROLES:
				if rest == role or rest.begins_with(role + "_"):
					if role.length() > out.role.length():
						out.role = role
	out.role = out.role.strip_edges().to_lower()
	if not ROLES.has(out.role):
		out.role = ""
	return out

static func scan(root: Node) -> Array:
	var found: Array = []
	var stack: Array[Node] = [root]
	while not stack.is_empty():
		var node: Node = stack.pop_back()
		var t := read_anim(node)
		if t.role != "":
			found.append({"node": node, "role": t.role, "pivot": t.pivot})
		for child in node.get_children():
			stack.append(child)
	return found

static func tag(node: Node, role: String, pivot := "") -> void:
	node.set_meta("bf_anim", role)
	if pivot != "":
		node.set_meta("bf_pivot", pivot)

# --- proof rigs --------------------------------------------------------------
# Proof order from the draft: two unconnected spheres, pogo spring
# chain, one template quadruped. Primitives only — these prove the
# performer + sliders, not a species.

static func _ball(name: String, role: String, pos: Vector3, radius: float,
		color: Color, squash_y := 1.0) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = name
	var sphere := SphereMesh.new()
	sphere.radius = radius
	sphere.height = radius * 2.0
	mi.mesh = sphere
	mi.position = pos
	mi.scale = Vector3(1.0, squash_y, 1.0)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = 0.55
	mi.material_override = mat
	tag(mi, role, "centre")
	mi.set_meta("bf_feel", "soft")
	mi.set_meta("bf_component", name.to_lower())
	return mi

static func build_proof(kind: String) -> Node3D:
	var root := Node3D.new()
	root.name = "CritterProof_" + kind
	match kind:
		"pogo":
			# One spring chain: foot, coil segments (lag), body, head, eyes.
			root.add_child(_ball("Foot", "limb", Vector3(0, 0.08, 0),
				0.16, Color(0.45, 0.35, 0.25), 0.5))
			for i in 4:
				root.add_child(_ball("Coil%d" % i, "lag_part",
					Vector3(0, 0.28 + 0.16 * i, 0), 0.11 - 0.01 * i,
					Color(0.55, 0.48, 0.38)))
			root.add_child(_ball("Body", "body", Vector3(0, 1.12, 0),
				0.34, Color(0.45, 0.72, 0.42)))
			root.add_child(_ball("Head", "head", Vector3(0, 1.52, 0.05),
				0.22, Color(0.55, 0.80, 0.48)))
			for side in [-1.0, 1.0]:
				root.add_child(_ball("Eye", "eye",
					Vector3(0.09 * side, 1.58, 0.24), 0.045,
					Color(0.08, 0.08, 0.10)))
			root.add_child(_ball("Tail", "tail", Vector3(0, 1.05, -0.38),
				0.10, Color(0.40, 0.62, 0.38)))
		"quadruped":
			# Template quadruped: body, head, 4 limb pivots, tail, ears
			# (lag_part), eyes. Legs swing from their rest pose.
			root.add_child(_ball("Body", "body", Vector3(0, 0.78, 0),
				0.42, Color(0.62, 0.55, 0.42), 0.82))
			root.add_child(_ball("Head", "head", Vector3(0, 1.02, 0.52),
				0.24, Color(0.70, 0.62, 0.48)))
			for side in [-1.0, 1.0]:
				root.add_child(_ball("Ear", "lag_part",
					Vector3(0.14 * side, 1.28, 0.46), 0.09,
					Color(0.58, 0.50, 0.38), 1.5))
				root.add_child(_ball("Eye", "eye",
					Vector3(0.10 * side, 1.08, 0.72), 0.04,
					Color(0.08, 0.08, 0.10)))
			var leg_i := 0
			for x in [-0.26, 0.26]:
				for z in [-0.30, 0.32]:
					var leg := _ball("Leg%d" % leg_i, "limb",
						Vector3(x, 0.34, z), 0.11,
						Color(0.55, 0.48, 0.38), 2.6)
					root.add_child(leg)
					leg_i += 1
			root.add_child(_ball("Tail", "tail", Vector3(0, 0.92, -0.48),
				0.10, Color(0.58, 0.50, 0.38), 1.8))
		_: # proof_spheres: two unconnected bobbling spheres, keeper shape.
			root.add_child(_ball("SphereA", "body", Vector3(-0.34, 0.62, 0),
				0.34, Color(0.50, 0.78, 0.55)))
			root.add_child(_ball("SphereB", "body", Vector3(0.36, 0.92, 0),
				0.26, Color(0.62, 0.55, 0.85)))
			for side in [-1.0, 1.0]:
				root.add_child(_ball("EyeA", "eye",
					Vector3(-0.34 + 0.12 * side, 0.72, 0.30), 0.05,
					Color(0.08, 0.08, 0.10)))
				root.add_child(_ball("EyeB", "eye",
					Vector3(0.36 + 0.09 * side, 1.00, 0.22), 0.04,
					Color(0.08, 0.08, 0.10)))
	return root

# Null-safe numeric read: GDScript `x or 0.0` is boolean, not Python.
static func num(dict: Dictionary, key: String, fallback := 0.0) -> float:
	var value: Variant = dict.get(key)
	return fallback if value == null else float(value)

# --- performer ---------------------------------------------------------------

func set_target(root: Node3D) -> int:
	target = root
	_parts = []
	if root == null:
		return 0
	var found := scan(root)
	for i in found.size():
		var node: Node3D = found[i].node
		_parts.append({"node": node, "role": found[i].role, "index": i,
			"rest_pos": node.position, "rest_rot": node.rotation,
			"rest_scale": node.scale})
	apply_pose(phase)
	rebuild_debug()
	return _parts.size()

func part_count() -> int:
	return _parts.size()

func roles_present() -> Array:
	var roles: Array = []
	for p in _parts:
		if not roles.has(p.role):
			roles.append(p.role)
	return roles

# --- sensory debug shapes ----------------------------------------------------
# Translucent shapes at true scale so Adam can SEE the senses: vision
# cone (facing-rotated), hearing sphere, ground disc/ring, smell drift
# plume leaning downwind, light halo (warm day / cool night by
# preference). Disabled senses draw nothing. Bench-only, never saved.
func rebuild_debug() -> void:
	if is_instance_valid(_debug_root):
		_debug_root.queue_free()
	_debug_root = null
	if target == null or not debug_shapes or _parts.is_empty():
		return
	var resolved: Variant = resolve_sensory(sidecar, state)
	if resolved == null:
		return
	var sv: Dictionary = resolved
	_debug_root = Node3D.new()
	_debug_root.name = "SensoryDebug"
	target.add_child(_debug_root)
	var eye_h := 0.8
	for p in _parts:
		if p.role in ["eye", "head", "eyestalk"]:
			eye_h = maxf(eye_h, (p.node as Node3D).position.y)
	if sv.get("vision_m") != null and float(sv.vision_m) > 0.01:
		var cone := MeshInstance3D.new()
		cone.name = "DebugVisionCone"
		var cm := CylinderMesh.new()
		var half := deg_to_rad(float(sv.vision_cone_deg) * 0.5)
		cm.top_radius = 0.02
		cm.bottom_radius = maxf(tan(minf(half, 1.45)) * float(sv.vision_m), 0.05)
		cm.height = float(sv.vision_m)
		cm.radial_segments = 24
		cone.mesh = cm
		cone.material_override = _debug_mat(Color(1.0, 0.85, 0.25, 0.13))
		# Cylinder axis is Y; lay it forward (+Z local) from the eyes,
		# rotated by facing (0 forward, +-90 prey-side).
		var facing := deg_to_rad(float(sv.vision_facing_deg))
		var dir := Vector3(sin(facing), 0, cos(facing))
		cone.position = Vector3(0, eye_h, 0) + dir * float(sv.vision_m) * 0.5
		cone.rotation = Vector3(PI * 0.5, facing, 0)
		_debug_root.add_child(cone)
	if sv.get("hearing_m") != null and float(sv.hearing_m) > 0.01:
		var sph := _debug_ball("DebugHearingSphere", float(sv.hearing_m),
			Color(0.35, 0.65, 1.0, 0.07 * (1.0 - 0.6 * float(sv.hearing_wall_muffle))))
		sph.position = Vector3(0, eye_h, 0)
		_debug_root.add_child(sph)
	if sv.get("ground_disc_m") != null and float(sv.ground_disc_m) > 0.01:
		var disc := MeshInstance3D.new()
		disc.name = "DebugGroundDisc"
		var tm := TorusMesh.new()
		var ring := float(sv.ground_ring)
		tm.inner_radius = float(sv.ground_disc_m) * ring * 0.92
		tm.outer_radius = float(sv.ground_disc_m)
		tm.rings = 40
		tm.ring_segments = 6
		disc.mesh = tm
		disc.scale.y = maxf(float(sv.ground_thickness_m), 0.02) / \
			maxf(float(sv.ground_disc_m) * (1.0 - ring * 0.92), 0.05)
		disc.position.y = float(sv.ground_thickness_m) * 0.5
		disc.material_override = _debug_mat(Color(0.55, 0.9, 0.45, 0.16))
		_debug_root.add_child(disc)
	if sv.get("smell_drift_m") != null and float(sv.smell) > 0.01:
		var plume := _debug_ball("DebugSmellPlume", 0.5,
			Color(0.75, 0.45, 1.0, 0.10 + 0.18 * float(sv.smell)))
		var drift := float(sv.smell_drift_m)
		plume.scale = Vector3(0.6 + drift * 0.08, 0.5,
			maxf(drift * 0.5, 0.3))
		plume.position = Vector3(drift * 0.25 * float(sv.smell_wind),
			eye_h * 0.7, -drift * 0.25)
		_debug_root.add_child(plume)
	if sv.get("light_sensitivity") != null and float(sv.light_sensitivity) > 0.01:
		var pref := float(sv.light_preference)
		var halo := _debug_ball("DebugLightHalo",
			0.45 + 0.55 * float(sv.light_sensitivity),
			Color(1.0, 0.75, 0.3, 0.16) if pref >= 0.0
			else Color(0.45, 0.6, 1.0, 0.16))
		halo.position = Vector3(0, eye_h + 0.25, 0)
		_debug_root.add_child(halo)

func _debug_mat(color: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = color
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.no_depth_test = false
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat

func _debug_ball(ball_name: String, radius: float,
		color: Color) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = ball_name
	var sm := SphereMesh.new()
	sm.radius = radius
	sm.height = radius * 2.0
	sm.radial_segments = 24
	sm.rings = 12
	mi.mesh = sm
	mi.material_override = _debug_mat(color)
	return mi

func debug_shape_names() -> Array:
	var names: Array = []
	if is_instance_valid(_debug_root):
		for child in _debug_root.get_children():
			names.append(child.name)
	return names

func _process(delta: float) -> void:
	if not playing or _parts.is_empty():
		return
	var v := resolve(sidecar, state)
	var tempo := num(v, "gait_tempo", 1.0)
	# One cycle per second at tempo 1; sleep/hurt run slower by design.
	var rate := tempo * slowmo
	if state == "sleep":
		rate *= 0.35
	elif state == "hurt":
		rate *= 0.6
	phase = fposmod(phase + delta * rate, 1.0)
	apply_pose(phase)

# Deterministic pose for a cycle position. Pure function of
# (sidecar, state, phase) so headless tests can assert on it.
func apply_pose(cycle: float) -> void:
	if _parts.is_empty():
		return
	var phase_name := phase_name_at(sidecar, state, cycle)
	var v := resolve(sidecar, state, "", cycle)
	var squash := num(v, "squash")
	var stretch := num(v, "stretch")
	var anticipation := num(v, "anticipation")
	var lag := num(v, "lag")
	var wobble := num(v, "wobble")
	var ease_amt := num(v, "ease")
	var breathing := num(v, "breathing")
	var lean := num(v, "lean")
	var blink := num(v, "blink")
	var bobble := num(v, "bobble")
	var step: Variant = v.get("step_height")
	var step_h := 0.0 if step == null else float(step)
	var twitch := num(v, "twitch")
	var startle := num(v, "startle")
	var display := num(v, "display")
	# Display (show-off): flourish sway, strongest idle/attack where
	# the critter is performing rather than travelling.
	var flourish := display * (1.0 if state in ["idle", "attack"] else 0.35) \
		* sin(cycle * TAU * 2.0)
	# Startle: held freeze early in hurt/anticipation, then release.
	var freeze := 0.0
	if state in ["hurt", "attack"] and cycle < 0.35:
		freeze = startle * (1.0 - cycle / 0.35)
	# Twitch: fast small secondary flicks, deterministic per part.
	var twitch_wave := sin(cycle * TAU * 7.0) * twitch

	# Eased cycle: ease blends raw phase toward smoothstepped phase.
	var eased := lerpf(cycle, cycle * cycle * (3.0 - 2.0 * cycle),
		ease_amt * 0.6)
	var wave := sin(eased * TAU)
	var portions := phase_fractions(sidecar, state)
	var antic_end := float(portions.get("anticipation", 0.25))
	var land_start := antic_end + float(portions.get("airborne", 0.35))

	# Vertical travel: hop/move bobble arc; idle/sleep just breathe.
	var travel := 0.0
	match state:
		"hop":
			if cycle > antic_end and cycle < land_start:
				var t := (cycle - antic_end) / maxf(land_start - antic_end, 0.01)
				travel = sin(t * PI) * (0.25 + 0.55 * bobble)
		"move", "attack":
			travel = absf(wave) * 0.22 * bobble
		"hurt":
			travel = sin(minf(cycle * 2.0, 1.0) * PI) * 0.12 * bobble
	travel *= 1.0 - 0.85 * freeze
	# Anticipation crouch before the airborne portion.
	var crouch := 0.0
	if cycle < antic_end and state in ["hop", "attack", "move"]:
		crouch = sin(cycle / maxf(antic_end, 0.01) * PI * 0.5) \
			* 0.30 * anticipation
	# Landing squash + wobble jiggle decaying through settle.
	var land := 0.0
	var jiggle := 0.0
	if cycle >= land_start and state in ["hop", "move", "attack", "hurt"]:
		var t := (cycle - land_start) / maxf(1.0 - land_start, 0.01)
		land = exp(-t * 5.0) * squash
		jiggle = sin(t * PI * 4.0) * exp(-t * 3.5) * wobble
	var breath := sin(cycle * TAU * (0.5 if state == "sleep" else 1.0)) \
		* 0.06 * breathing
	var air_stretch := stretch * clampf(travel * 1.6, 0.0, 1.0)
	# Blink: brief closure, rate/prominence ride the blink value.
	var blink_t := fposmod(cycle * (1.0 + 2.0 * blink), 1.0)
	var eye_open := 1.0
	if blink > 0.01 and blink_t > 0.92:
		eye_open = lerpf(1.0, 0.08, blink * sin((blink_t - 0.92) / 0.08 * PI))

	for p in _parts:
		var node: Node3D = p.node
		if not is_instance_valid(node):
			continue
		var role: String = p.role
		var idx: int = p.index
		var pos: Vector3 = p.rest_pos
		var rot: Vector3 = p.rest_rot
		var scl: Vector3 = p.rest_scale
		# Lag parts read the cycle a beat behind the body.
		var lag_wave := sin((eased - 0.14 * lag) * TAU + float(idx) * 0.7)
		match role:
			"body":
				pos.y += travel - crouch * 0.35
				var sy := 1.0 - 0.38 * land - 0.30 * crouch \
					+ 0.30 * air_stretch + breath + 0.10 * jiggle
				var sxz := 1.0 + 0.22 * land + 0.16 * crouch \
					- 0.14 * air_stretch + breath * 0.6 - 0.06 * jiggle
				scl = Vector3(scl.x * sxz, scl.y * sy, scl.z * sxz)
				rot.z += lean * 0.28 * wave * (1.0 if state == "move" else 0.35) \
					+ flourish * 0.10
				rot.x += lean * 0.18 * (1.0 if state in ["move", "attack"] else 0.2)
				if state == "hurt":
					rot.z += lean * 0.35 * sin(cycle * PI)
				if state == "sleep":
					pos.y -= 0.06 * squash
			"head":
				rot.y += twitch_wave * 0.05
				pos.y += travel * 0.92 - crouch * 0.25 \
					+ lag_wave * 0.05 * lag
				rot.x += lag_wave * 0.22 * lag + lean * 0.12 * wave
				rot.z += lean * 0.15 * wave + flourish * 0.16
				scl *= 1.0 + breath * 0.5
			"limb":
				var swing_phase := eased * TAU + (PI if idx % 2 else 0.0)
				if state in ["move", "hop", "attack"]:
					rot.x += sin(swing_phase) * (0.25 + 0.55 * step_h)
					pos.y += maxf(sin(swing_phase + PI * 0.5), 0.0) \
						* 0.30 * step_h + travel * 0.55
				else:
					pos.y += travel * 0.55 - crouch * 0.15
					rot.x += lag_wave * 0.06 * lag
			"eye":
				pos.y += travel * 0.95 - crouch * 0.28
				scl.y *= eye_open
			_:
				if LAG_ROLES.has(role):
					pos.y += travel * 0.85 + lag_wave * 0.09 * lag
					rot.z += lag_wave * 0.45 * lag + flourish * 0.30 \
					+ sin(cycle * TAU * 7.0 + float(idx) * 2.3) * 0.06 * twitch
					pos.x += sin(cycle * TAU * 9.0 + float(idx) * 1.7) * 0.015 * twitch
					rot.x += cos((eased - 0.14 * lag) * TAU
						+ float(idx) * 0.7) * 0.25 * lag
					scl *= 1.0 + 0.08 * jiggle * lag
		node.position = pos
		node.rotation = rot
		node.scale = scl
