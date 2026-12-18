# test_critter.gd — headless proof for the F9 Critter tab bolt-on.
# Run from godot/ :
#   godot --headless --path . --script res://bench/test_critter.gd
# Proves sidecar deltas/n-a/absent states, bf_anim tag routes, proof
# rigs (spheres/pogo/quadruped), performer pose math, panel tabs +
# sliders + scope editing, and bench proof loading.
extends SceneTree

const Anim := preload("res://bench/critter_anim.gd")

var fails := 0

func check(name: String, ok: bool) -> void:
	print(("PASS " if ok else "FAIL ") + name)
	if not ok:
		fails += 1

func _init() -> void:
	_run.call_deferred()

func _run() -> void:
	await process_frame

	# Sidecar: deltas resolve over base, n/a stays null, absent state
	# falls back to idle, phase delta stacks on state delta.
	var snail := Anim.load_sidecar("res://bench/critters/amber_snail.json")
	check("snail sidecar loads", snail.get("critter_id") == "amber_snail" and snail.get("schema") == "bioforge-critter-sidecar/2")
	check("step_height n/a is null, not 0",
		Anim.resolve(snail, "move").get("step_height") == null)
	check("absent hop falls back to idle vector",
		Anim.resolve(snail, "hop").get("squash")
			== Anim.resolve(snail, "idle").get("squash"))
	var puff := Anim.load_sidecar("res://bench/critters/soft_puff.json")
	var landing := Anim.resolve(puff, "hop", "landing")
	check("phase delta stacks (squash .85+.15 clamped 1)",
		absf(float(landing.squash) - 1.0) < 0.001)
	check("gait_speed is tempo multiplier in range",
		float(Anim.resolve(puff, "move").gait_tempo) == 1.0)
	check("phase portions name the cycle",
		Anim.phase_name_at(puff, "hop", 0.1) == "anticipation"
		and Anim.phase_name_at(puff, "hop", 0.9) == "settle")

	# Sidecar round-trip through user:// keeps deltas, not resolved.
	var save_path := "user://critter_test/roundtrip.json"
	check("sidecar saves", Anim.save_sidecar(puff, save_path))
	var back := Anim.load_sidecar(save_path)
	check("sidecar round-trips deltas (canonical schema)",
		back.animation.overrides.states.get("sleep", {}).get("breathing") == -0.35
		and Anim.is_na(back, "step_height")
		and Anim.is_absent(snail, "hop"))
	# Legacy flat draft still reads, writes canonical.
	var legacy := Anim.normalize({"species": "old", "size_m": 1.0,
		"base": {"gait_speed": 1.2}, "absent_states": ["hop"],
		"na": ["step_height"]})
	check("legacy draft maps to canonical",
		legacy.critter_id == "old"
		and float(legacy.animation.base.gait_tempo) == 1.2
		and Anim.is_absent(legacy, "hop"))

	# bf_anim routes: metadata, GLB extras dict, name fallback.
	var tagged := Node3D.new()
	Anim.tag(tagged, "lag_part", "base")
	check("bf_anim metadata route",
		Anim.read_anim(tagged).role == "lag_part")
	var extras := Node3D.new()
	extras.set_meta("extras", {"bf_anim": "wing", "bf_pivot": "shoulder"})
	check("bf_anim extras route", Anim.read_anim(extras).role == "wing"
		and Anim.read_anim(extras).pivot == "shoulder")
	var named := Node3D.new()
	named.name = "Ear_anim-lag_part"
	check("bf_anim name fallback",
		Anim.read_anim(named).role == "lag_part")
	var bogus := Node3D.new()
	bogus.set_meta("bf_anim", "banana")
	check("unknown role rejected", Anim.read_anim(bogus).role == "")

	# Proof rigs: roles present, performer captures rest transforms.
	for kind in ["proof_spheres", "pogo", "quadruped"]:
		var rig := Anim.build_proof(kind)
		get_root().add_child(rig)
		var performer = Anim.new()
		get_root().add_child(performer)
		performer.sidecar = Anim.load_sidecar(
			"res://bench/critters/%s.json" % kind)
		var n := performer.set_target(rig)
		check("%s rig bf_anim parts >= 5 (%d)" % [kind, n], n >= 5)
		check("%s rig has body+eye" % kind,
			performer.roles_present().has("body")
			and performer.roles_present().has("eye"))
		performer.queue_free()
		rig.queue_free()
	await process_frame

	# Pose math: hop airborne bobble lifts body; landing squash flattens;
	# blink closes eyes; lag parts rotate off rest.
	var rig := Anim.build_proof("quadruped")
	get_root().add_child(rig)
	var performer = Anim.new()
	get_root().add_child(performer)
	performer.sidecar = Anim.load_sidecar(
		"res://bench/critters/quadruped.json")
	performer.set_target(rig)
	var body: Node3D = rig.get_node("Body")
	var rest_y := body.position.y
	var rest_sy := body.scale.y
	performer.state = "hop"
	performer.apply_pose(0.42) # airborne portion
	check("hop airborne bobble lifts body", body.position.y > rest_y + 0.05)
	performer.apply_pose(0.62) # landing portion
	check("landing squash flattens body", body.scale.y < rest_sy)
	performer.state = "idle"
	performer.sidecar.animation.base.blink = 1.0
	performer.apply_pose(0.32) # blink window at rate 3x
	var eye: Node3D = rig.get_node("Eye")
	check("blink closes eye (scale y shrinks)", eye.scale.y < 0.9)
	var ear: Node3D = rig.get_node("Ear")
	performer.apply_pose(0.25)
	check("lag_part rotates off rest", absf(ear.rotation.z) > 0.01)
	performer.queue_free()
	rig.queue_free()
	await process_frame

	# Bench: F9 tabs Feels|Critter, proof loads, sliders edit deltas.
	var bench = load("res://bench/bench.tscn").instantiate()
	get_root().add_child(bench)
	await process_frame
	await process_frame
	check("F9 tabs are Feels|Critter",
		bench.panel.tab_titles() == ["Feels", "Critter"])
	check("critter panel present with 15 sliders (incl Twitch/Startle/Display)",
		bench.critter_panel != null
		and bench.critter_panel._sliders.size() == 15)
	bench.show_critter_proof("pogo")
	await process_frame
	check("pogo proof on bench with bf_anim parts",
		bench.critter_panel.performer.part_count() >= 8)
	bench.critter_panel.load_sample("Amber Snail (draft)")
	check("snail step slider disabled (n/a)",
		not bench.critter_panel._sliders["step_height"].editable)
	check("snail hop state button disabled (absent)",
		bench.critter_panel._state_buttons["hop"].disabled)
	# Scope editing stores deltas, reset-to-base clears them.
	bench.critter_panel.load_sample("Proof spheres")
	bench.critter_panel.set_state("move")
	bench.critter_panel._scope = "state"
	bench.critter_panel._on_slider("lean", 0.9)
	var stored: Dictionary = bench.critter_panel.sidecar() \
		.animation.overrides.states.get("move", {})
	check("state scope stores delta from base",
		absf(float(stored.get("lean", 0.0)) - 0.5) < 0.001)
	bench.critter_panel.reset_scope()
	check("reset-to-base clears state deltas",
		not bench.critter_panel.sidecar().animation.overrides.states.has("move"))
	var saved: String = bench.critter_panel.save_sidecar()
	check("panel saves sidecar JSON", saved != ""
		and FileAccess.file_exists(saved))

	# Sensory schema /2: /1 upgrades, disabled sense n/a, regard live,
	# state deltas, debug shapes cone/sphere/disc/smell/light.
	var old := Anim.normalize({"critter_id": "old", "schema": "bioforge-critter-sidecar/1", "animation": {"base": {}}})
	check("/1 upgrades to /2 sensory defaults", old.schema == "bioforge-critter-sidecar/2" and float(old.sensory.base.regard) == 0.4 and float(old.animation.base.twitch) == 0.4)
	var card := Anim.normalize({"critter_id": "s", "sensory": {"base": {"regard": 0.9, "vision_m": 20.0}, "senses_on": {"vision": false}, "overrides": {"states": {"sleep": {"regard": -0.3}}}}})
	var sv: Dictionary = Anim.resolve_sensory(card)
	check("disabled vision n/a, regard live", sv.get("vision_m") == null and float(sv.regard) == 0.9)
	check("sensory state delta", absf(float(Anim.resolve_sensory(card, "sleep").regard) - 0.6) < 0.001)
	check("stored vision slider kept while off", float(card.sensory.base.vision_m) == 20.0)
	bench.critter_panel.load_sample("Proof spheres")
	bench.show_critter_proof("quadruped")
	await process_frame
	var names: Array = bench.critter_panel.performer.debug_shape_names()
	check("debug shapes cone/sphere/disc/smell/light", names.has("DebugVisionCone") and names.has("DebugHearingSphere") and names.has("DebugGroundDisc") and names.has("DebugSmellPlume") and names.has("DebugLightHalo"))
	bench.critter_panel._on_sense_toggle("vision", false)
	await process_frame
	check("vision off removes cone, slider n/a", not bench.critter_panel.performer.debug_shape_names().has("DebugVisionCone") and not bench.critter_panel._sensory_sliders["vision_m"].editable)
	bench.critter_panel._on_sense_toggle("vision", true)
	bench.critter_panel._on_sensory_slider("regard", 0.95)
	check("regard slider edits sensory base", absf(float(bench.critter_panel.sidecar().sensory.base.regard) - 0.95) < 0.001)
	check("sensory checkboxes present", bench.critter_panel._sense_checks.size() == 5 and bench.critter_panel._sensory_sliders.size() == 16)

	# Accordion sections: fold headers on both tabs, folding hides
	# the body without rebuilding controls — slider values and
	# counts survive a fold/unfold exactly.
	var cp = bench.critter_panel
	check("critter accordion sections present",
		["Critter", "Mortal presets", "States & scope", "Playback",
			"Animation sliders", "Advanced animation", "Sensory",
			"Behavior", "Sidecar"].all(
			func(k): return cp._sections.has(k)))
	check("sensory/behavior/advanced/sidecar folded, mortal+animation open",
		not cp._sections["Sensory"].is_open()
		and not cp._sections["Behavior"].is_open()
		and not cp._sections["Advanced animation"].is_open()
		and cp._sections["Mortal presets"].is_open()
		and not cp._sections["Sidecar"].is_open()
		and cp._sections["Animation sliders"].is_open()
		and not cp._sections["Sensory"].body.visible)
	var lean_before: float = cp._sliders["lean"].value
	var regard_before: float = cp._sensory_sliders["regard"].value
	cp._sections["Animation sliders"].set_open(false)
	cp._sections["Sensory"].set_open(true)
	check("fold hides body, header arrow flips",
		not cp._sections["Animation sliders"].body.visible
		and cp._sections["Animation sliders"]._header.text.begins_with("▸")
		and cp._sections["Sensory"].body.visible
		and cp._sections["Sensory"]._header.text.begins_with("▾"))
	cp._sections["Animation sliders"].set_open(true)
	cp._sections["Sensory"].set_open(false)
	check("slider values + counts preserved across fold",
		cp._sliders.size() == 15 and cp._sensory_sliders.size() == 16
		and cp._sliders["lean"].value == lean_before
		and cp._sensory_sliders["regard"].value == regard_before
		and cp._sections["Animation sliders"].body.visible)
	var fp = bench.panel
	check("feels accordion sections present",
		["Feel", "Particles", "Surface", "Save"].all(
			func(k): return fp._sections.has(k))
		and not fp._sections["Save"].is_open())
	var amount_before: float = fp._sliders["amount"].value
	fp._sections["Particles"].set_open(false)
	fp._sections["Particles"].set_open(true)
	check("feels dials preserved across fold",
		fp._sliders.size() == 6
		and fp._sliders["amount"].value == amount_before
		and fp._sections["Particles"].body.visible)

	# Vectors v1.2.0 (Tools 8097704): Smoothness label, Display field,
	# Blink advanced/n-a compound, behavior 5th vector, archetype +
	# mortal presets, weirdness distance.
	check("ease label is Smoothness, display present",
		Anim.LABELS.ease == "Smoothness"
		and Anim.KEYS.has("display")
		and Anim.ADVANCED_KEYS == ["blink", "display"])
	var compound := Anim.normalize({"critter_id": "c",
		"eye_type": "compound", "animation": {"base": {}}})
	check("compound-eye blink defaults n/a, behavior defaults added",
		compound.animation.base.blink == null
		and float(compound.behavior.base.mobility) == 0.5
		and compound.vectors_version == "1.2.0")
	var compound_numeric := Anim.normalize({"critter_id": "c2",
		"eye_type": "compound", "animation": {"base": {"blink": 0.7}}})
	check("numeric blink on compound stays valid",
		float(compound_numeric.animation.base.blink) == 0.7)
	var beh := Anim.normalize({"critter_id": "b", "behavior": {
		"base": {"mobility": 0.2, "curiosity": 0.9},
		"overrides": {"states": {"sleep": {"mobility": -0.15},
			"hop": null}}}})
	check("behavior state delta + absent state null",
		absf(float(Anim.resolve_behavior(beh, "sleep").mobility) - 0.05) < 0.001
		and Anim.resolve_behavior(beh, "hop") == null
		and float(Anim.resolve_behavior(beh).curiosity) == 0.9)
	var earth := Anim.normalize({"critter_id": "earth",
		"animation": {"base": Anim.EARTH_ANIM.duplicate()},
		"sensory": {"base": Anim.EARTH_SENSORY.duplicate()},
		"behavior": {"base": Anim.EARTH_BEHAVIOR.duplicate()}})
	check("Earth defaults distance 0, anchor suggested",
		Anim.weirdness_distance(earth) == 0.0
		and Anim.suggest_weirdness_tier(0.0) == "anchor"
		and Anim.suggest_weirdness_tier(0.25) == "showpiece")
	var arch := Anim.apply_preset(earth, "Ambusher")
	check("archetype preset sets whole vectors",
		arch.archetype_preset == "Ambusher"
		and float(arch.behavior.base.mobility) == 0.25
		and float(arch.sensory.base.regard) == 0.9
		and float(arch.animation.base.display) == 0.1
		and arch.weirdness_distance > 0.0)
	var greeter := Anim.apply_mortal_preset(earth, "greeter")
	check("mortal greeter card writes full vectors + dials ride",
		greeter.mortal.preset == "greeter"
		and float(greeter.animation.base.display) == 1.0
		and float(greeter.behavior.base.curiosity) == 0.95
		and float(greeter.sensory.base.regard) == 1.0)
	var earthy := Anim.apply_mortal_preset(earth, "greeter", 0.0)
	check("weird dial 0 lands on Earth",
		Anim.weirdness_distance(earthy) < 0.01)
	var friendly := Anim.apply_mortal_preset(earth, "shy_prey", 0.5, 1.0, 0.5)
	var unfriendly := Anim.apply_mortal_preset(earth, "shy_prey", 0.5, 0.0, 0.5)
	check("friendly dial raises curiosity, lowers startle",
		float(friendly.behavior.base.curiosity)
			> float(unfriendly.behavior.base.curiosity)
		and float(friendly.animation.base.startle)
			< float(unfriendly.animation.base.startle))
	var lively := Anim.apply_mortal_preset(earth, "sleepy_giant", 0.5, 0.5, 1.0)
	var sleepy := Anim.apply_mortal_preset(earth, "sleepy_giant", 0.5, 0.5, 0.0)
	check("lively dial raises tempo, quickens reaction",
		float(lively.animation.base.gait_tempo)
			> float(sleepy.animation.base.gait_tempo)
		and float(lively.sensory.base.reaction_s)
			< float(sleepy.sensory.base.reaction_s))
	var max_weird := Anim.apply_mortal_preset(earth, "show_off", 1.0, 1.0, 1.0)
	check("weird dial never suggests spitball",
		Anim.suggest_weirdness_tier(
			Anim.weirdness_distance(max_weird)) != "spitball")
	check("mortal cards 8 + archetypes 4 + behavior sliders 5",
		Anim.MORTAL_PRESETS.size() == 8
		and Anim.ARCHETYPE_PRESETS.size() == 4
		and cp._mortal_buttons.size() == 8
		and cp._archetype_buttons.size() == 4
		and cp._behavior_sliders.size() == 5
		and cp._dial_sliders.size() == 3)
	cp.load_sample("Proof spheres")
	cp.apply_mortal("greeter")
	check("panel mortal card applies + weirdness readout",
		cp.sidecar().mortal.preset == "greeter"
		and float(cp.sidecar().behavior.base.curiosity) == 0.95
		and cp._weirdness_label.text.contains("Weirdness distance")
		and cp._mortal_buttons["greeter"].button_pressed)
	cp._on_behavior_slider("mobility", 0.11)
	check("behavior slider edits base",
		absf(float(cp.sidecar().behavior.base.mobility) - 0.11) < 0.001)
	cp.apply_archetype("Sentinel")
	check("panel archetype applies, mortal cleared",
		cp.sidecar().archetype_preset == "Sentinel"
		and not cp.sidecar().has("mortal")
		and float(cp.sidecar().behavior.base.voice_carry) == 0.9)

	print("CRITTER TESTS ", "PASSED" if fails == 0 else "FAILED %d" % fails)
	quit(1 if fails > 0 else 0)
