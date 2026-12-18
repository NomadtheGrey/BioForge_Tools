# critter_panel.gd — F9 Critter tab: animation-vector sliders, live.
#
# Plain words, spoon-feed, same as the Blender addons and the Feels tab.
# Scope selector edits Base / This animation (state delta) / This phase
# portion (phase delta); sidecar JSON stores deltas-from-base so a base
# change propagates instead of orphaning overrides. Override dot (●)
# marks sliders carrying a delta in the current scope; Reset-to-base
# clears the scope's deltas. n/a sliders disable with the reason shown.
class_name CritterPanel
extends VBoxContainer

signal proof_requested(kind: String)
signal status_changed(text: String)

const Anim := preload("res://bench/critter_anim.gd")
const Accordion := preload("res://feel_office/accordion_section.gd")
const SAMPLES := {
	"Proof spheres": "res://bench/critters/proof_spheres.json",
	"Pogo": "res://bench/critters/pogo.json",
	"Quadruped": "res://bench/critters/quadruped.json",
	"Soft-Puff (draft)": "res://bench/critters/soft_puff.json",
	"Amber Snail (draft)": "res://bench/critters/amber_snail.json",
}
const PROOF_KINDS := {"Proof spheres": "proof_spheres", "Pogo": "pogo",
	"Quadruped": "quadruped"}

var performer: CritterAnim
var _scope := "base"      # base | state | phase
var _sliders := {}        # key -> HSlider
var _dots := {}           # key -> Label (override dot + value)
var _state_buttons := {}
var _sense_checks := {}
var _sensory_sliders := {}
var _sensory_dots := {}
var _behavior_sliders := {}
var _behavior_dots := {}
var _mortal_buttons := {}
var _archetype_buttons := {}
var _dial_sliders := {}   # weird/friendly/lively -> HSlider
var _dial_dots := {}
var _mortal_preset := ""  # selected mortal card key, "" = none yet
var _weirdness_label: Label
var _debug_check: CheckBox
var _sections := {}       # title -> AccordionSection (folding never rebuilds)
var _phase_slider: HSlider
var _status: Label
var _ab_stored: Dictionary = {}
var _rng := RandomNumberGenerator.new()

func _init() -> void:
	performer = Anim.new()
	performer.name = "CritterPerformer"
	add_child(performer)
	_rng.randomize()

func _ready() -> void:
	_build()
	load_sample("Proof spheres")

func set_target(root: Node3D) -> int:
	var n := performer.set_target(root)
	_refresh_status()
	return n

func sidecar() -> Dictionary:
	return performer.sidecar

func load_sidecar(card: Dictionary) -> void:
	performer.sidecar = Anim.normalize(card)
	if Anim.is_absent(performer.sidecar, performer.state):
		performer.state = "idle"
	# Mortal card + dials ride the sidecar; restore them on load.
	_mortal_preset = ""
	if performer.sidecar.get("mortal") is Dictionary:
		_mortal_preset = str(performer.sidecar.mortal.preset)
		for dial in Anim.MORTAL_DIALS:
			if _dial_sliders.has(dial):
				_dial_sliders[dial].set_value_no_signal(
					float(performer.sidecar.mortal.get(dial, 0.5)))
				_dial_dots[dial].text = "%.2f" % _dial_sliders[dial].value
	_refresh()

func load_sample(label: String) -> void:
	var card := Anim.load_sidecar(SAMPLES.get(label, ""))
	if not card.is_empty():
		load_sidecar(card)

func _section(parent: VBoxContainer, title: String,
		start_open := true) -> VBoxContainer:
	var section := Accordion.new(title, start_open)
	parent.add_child(section)
	_sections[title] = section
	return section.body

func _build() -> void:
	var title := Label.new()
	title.text = "Critter animation (developer, DRAFT numbers)"
	add_child(title)

	# Accordion sections in one scroll: folding hides a body, it
	# never rebuilds controls, so every slider/checkbox keeps its
	# value and wiring. Status stays pinned under the scroll.
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(0, 300)
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	add_child(scroll)
	var sections_box := VBoxContainer.new()
	sections_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(sections_box)
	var critter_box := _section(sections_box, "Critter")
	# Mortal layer first after the picker: pick a card + 3 dials.
	# Everything below stays accordion-advanced for the critter guy.
	var mortal_box := _section(sections_box, "Mortal presets")
	var states_box := _section(sections_box, "States & scope")
	var playback_box := _section(sections_box, "Playback")
	var slider_box := _section(sections_box, "Animation sliders")
	var advanced_box := _section(sections_box, "Advanced animation", false)
	var sensory_box := _section(sections_box, "Sensory", false)
	var behavior_box := _section(sections_box, "Behavior", false)
	var sidecar_box := _section(sections_box, "Sidecar", false)

	var picker := OptionButton.new()
	for label in SAMPLES:
		picker.add_item(label)
	picker.item_selected.connect(func(i):
		var label: String = SAMPLES.keys()[i]
		load_sample(label)
		if PROOF_KINDS.has(label):
			proof_requested.emit(PROOF_KINDS[label]))
	critter_box.add_child(picker)

	var proof_row := HBoxContainer.new()
	for label in PROOF_KINDS:
		var b := Button.new()
		b.text = label
		var kind: String = PROOF_KINDS[label]
		var sample_label: String = label
		b.pressed.connect(func():
			load_sample(sample_label)
			proof_requested.emit(kind))
		proof_row.add_child(b)
	critter_box.add_child(proof_row)

	# Mortal preset cards: plain words + example critter on the card.
	# Picking a card writes full vectors; the 3 dials re-apply the
	# card live, accordion sliders fine-tune after.
	var mortal_hint := Label.new()
	mortal_hint.text = "Pick a card, turn 3 dials. Dials re-apply the card; sliders below fine-tune."
	mortal_hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	mortal_box.add_child(mortal_hint)
	var card_grid := GridContainer.new()
	card_grid.columns = 2
	for preset_name in Anim.MORTAL_PRESETS:
		var card: Dictionary = Anim.MORTAL_PRESETS[preset_name]
		var b := Button.new()
		b.text = "%s (%s)" % [card.label, card.example]
		b.tooltip_text = str(card.blurb)
		b.toggle_mode = true
		var key: String = preset_name
		b.pressed.connect(func(): apply_mortal(key))
		card_grid.add_child(b)
		_mortal_buttons[preset_name] = b
	mortal_box.add_child(card_grid)
	for spec in [["weird", "Weird (Earth to showpiece)"],
			["friendly", "Friendly (leave-me-alone to Hello Frog)"],
			["lively", "Lively (sloth to mouse on coffee)"]]:
		var drow := HBoxContainer.new()
		var dlabel := Label.new()
		dlabel.text = spec[1]
		dlabel.custom_minimum_size = Vector2(150, 0)
		dlabel.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		drow.add_child(dlabel)
		var dslider := HSlider.new()
		dslider.min_value = 0.0
		dslider.max_value = 1.0
		dslider.step = 0.01
		dslider.value = 0.5
		dslider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var dial: String = spec[0]
		dslider.value_changed.connect(func(v): _on_dial(dial, v))
		drow.add_child(dslider)
		var ddot := Label.new()
		ddot.custom_minimum_size = Vector2(52, 0)
		ddot.text = "0.50"
		drow.add_child(ddot)
		mortal_box.add_child(drow)
		_dial_sliders[spec[0]] = dslider
		_dial_dots[spec[0]] = ddot
	_weirdness_label = Label.new()
	_weirdness_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	mortal_box.add_child(_weirdness_label)
	var archetype_label := Label.new()
	archetype_label.text = "Archetype presets (critter guy): whole vectors at once"
	archetype_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	mortal_box.add_child(archetype_label)
	var archetype_row := HBoxContainer.new()
	for preset_name in Anim.ARCHETYPE_PRESETS:
		var ab := Button.new()
		ab.text = preset_name
		var aname: String = preset_name
		ab.pressed.connect(func(): apply_archetype(aname))
		archetype_row.add_child(ab)
		_archetype_buttons[preset_name] = ab
	mortal_box.add_child(archetype_row)

	var state_row := HBoxContainer.new()
	for s in Anim.STATES:
		var b := Button.new()
		b.text = s.capitalize()
		b.toggle_mode = true
		var state_name: String = s
		b.pressed.connect(func(): set_state(state_name))
		state_row.add_child(b)
		_state_buttons[s] = b
	states_box.add_child(state_row)

	var scope_row := HBoxContainer.new()
	var scope_label := Label.new()
	scope_label.text = "Editing:"
	scope_row.add_child(scope_label)
	var scope_picker := OptionButton.new()
	for label in ["Base", "This animation", "This phase portion"]:
		scope_picker.add_item(label)
	scope_picker.item_selected.connect(func(i):
		_scope = ["base", "state", "phase"][i]
		_refresh())
	scope_row.add_child(scope_picker)
	var reset := Button.new()
	reset.text = "Reset to base"
	reset.pressed.connect(reset_scope)
	scope_row.add_child(reset)
	states_box.add_child(scope_row)

	var transport := HBoxContainer.new()
	var play := Button.new()
	play.text = "Pause"
	play.pressed.connect(func():
		performer.playing = not performer.playing
		play.text = "Play" if not performer.playing else "Pause")
	transport.add_child(play)
	var slow_label := Label.new()
	slow_label.text = "Slow-mo"
	transport.add_child(slow_label)
	var slow := HSlider.new()
	slow.min_value = 0.05
	slow.max_value = 1.0
	slow.step = 0.05
	slow.value = 1.0
	slow.custom_minimum_size = Vector2(90, 0)
	slow.value_changed.connect(func(v): performer.slowmo = v)
	transport.add_child(slow)
	playback_box.add_child(transport)

	var phase_label := Label.new()
	phase_label.text = "Phase scrubber"
	playback_box.add_child(phase_label)
	_phase_slider = HSlider.new()
	_phase_slider.min_value = 0.0
	_phase_slider.max_value = 1.0
	_phase_slider.step = 0.001
	_phase_slider.value_changed.connect(func(v):
		performer.phase = v
		performer.apply_pose(v)
		_refresh())
	playback_box.add_child(_phase_slider)

	for key in Anim.KEYS:
		var row := HBoxContainer.new()
		var label := Label.new()
		label.text = Anim.LABELS[key]
		label.custom_minimum_size = Vector2(150, 0)
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		row.add_child(label)
		var slider := HSlider.new()
		slider.min_value = 0.2 if key == "gait_tempo" else 0.0
		slider.max_value = 2.5 if key == "gait_tempo" else 1.0
		slider.step = 0.01
		slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var k: String = key
		slider.value_changed.connect(func(v): _on_slider(k, v))
		row.add_child(slider)
		var dot := Label.new()
		dot.custom_minimum_size = Vector2(52, 0)
		row.add_child(dot)
		# Blink/Display are advanced/folded (vectors v1.2.0).
		if Anim.ADVANCED_KEYS.has(key):
			advanced_box.add_child(row)
		else:
			slider_box.add_child(row)
		_sliders[key] = slider
		_dots[key] = dot

	var sensory_title := Label.new()
	sensory_title.text = "Checkbox = sense exists; off keeps sliders, resolves n/a"
	sensory_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	sensory_box.add_child(sensory_title)
	_debug_check = CheckBox.new()
	_debug_check.text = "Show sensory debug shapes (cone/sphere/disc/smell/light)"
	_debug_check.button_pressed = true
	_debug_check.toggled.connect(func(on):
		performer.debug_shapes = on
		performer.rebuild_debug())
	sensory_box.add_child(_debug_check)
	for sense in Anim.SENSES:
		var check := CheckBox.new()
		check.text = sense.capitalize() + " sense"
		check.button_pressed = true
		var sense_name: String = sense
		check.toggled.connect(func(on): _on_sense_toggle(sense_name, on))
		sensory_box.add_child(check)
		_sense_checks[sense] = check
	for key in Anim.SENSORY_KEYS:
		var srow := HBoxContainer.new()
		var slabel := Label.new()
		slabel.text = Anim.SENSORY_LABELS[key]
		slabel.custom_minimum_size = Vector2(150, 0)
		slabel.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		srow.add_child(slabel)
		var sslider := HSlider.new()
		var r: Array = Anim.SENSORY_RANGES[key]
		sslider.min_value = float(r[0])
		sslider.max_value = float(r[1])
		sslider.step = 0.01
		sslider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var sk: String = key
		sslider.value_changed.connect(func(v): _on_sensory_slider(sk, v))
		srow.add_child(sslider)
		var sdot := Label.new()
		sdot.custom_minimum_size = Vector2(52, 0)
		srow.add_child(sdot)
		sensory_box.add_child(srow)
		_sensory_sliders[key] = sslider
		_sensory_dots[key] = sdot

	var behavior_title := Label.new()
	behavior_title.text = "5th vector: mobility is the rooted-to-roaming (flora/fauna) dial; curiosity approaches, regard only watches"
	behavior_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	behavior_box.add_child(behavior_title)
	for key in Anim.BEHAVIOR_KEYS:
		var brow := HBoxContainer.new()
		var blabel := Label.new()
		blabel.text = Anim.BEHAVIOR_LABELS[key]
		blabel.custom_minimum_size = Vector2(150, 0)
		blabel.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		brow.add_child(blabel)
		var bslider := HSlider.new()
		bslider.min_value = 0.0
		bslider.max_value = 1.0
		bslider.step = 0.01
		bslider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var bk: String = key
		bslider.value_changed.connect(func(v): _on_behavior_slider(bk, v))
		brow.add_child(bslider)
		var bdot := Label.new()
		bdot.custom_minimum_size = Vector2(52, 0)
		brow.add_child(bdot)
		behavior_box.add_child(brow)
		_behavior_sliders[key] = bslider
		_behavior_dots[key] = bdot

	var actions := HBoxContainer.new()
	for spec in [["Save sidecar JSON", save_sidecar],
			["Copy", copy_sidecar], ["Paste", paste_sidecar]]:
		var b := Button.new()
		b.text = spec[0]
		b.pressed.connect(spec[1])
		actions.add_child(b)
	sidecar_box.add_child(actions)
	var actions2 := HBoxContainer.new()
	for spec in [["Mutate", mutate], ["Randomize", randomize_vector],
			["Store A / swap B", swap_ab]]:
		var b := Button.new()
		b.text = spec[0]
		b.pressed.connect(spec[1])
		actions2.add_child(b)
	sidecar_box.add_child(actions2)

	_status = Label.new()
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	add_child(_status)

func set_state(state_name: String) -> void:
	performer.state = state_name
	performer.apply_pose(performer.phase)
	_refresh()

func current_phase_name() -> String:
	return Anim.phase_name_at(performer.sidecar, performer.state,
		performer.phase)

# Deltas dict the current scope edits ({} for base).
func _scope_deltas(create := true) -> Dictionary:
	var card := performer.sidecar
	match _scope:
		"state":
			if Anim.is_absent(card, performer.state):
				return {}
			if not card.animation.overrides.states.has(performer.state):
				if not create:
					return {}
				card.animation.overrides.states[performer.state] = {}
			return card.animation.overrides.states[performer.state]
		"phase":
			var ph := current_phase_name()
			if not card.animation.overrides.phases.has(performer.state) \
					or not card.animation.overrides.phases[performer.state].has(ph):
				if not create:
					return {}
				if not card.animation.overrides.phases.has(performer.state):
					card.animation.overrides.phases[performer.state] = {}
				card.animation.overrides.phases[performer.state][ph] = {}
			return card.animation.overrides.phases[performer.state][ph]
	return {}

func _on_slider(key: String, value: float) -> void:
	var card := performer.sidecar
	if Anim.is_na(card, key):
		return
	if _scope == "base":
		card.animation.base[key] = value
	else:
		# Store the DELTA from base, not the resolved value.
		var delta := value - Anim.num(Anim.base_of(card), key)
		var deltas := _scope_deltas()
		if absf(delta) < 0.005:
			deltas.erase(key)
		else:
			deltas[key] = delta
	performer.apply_pose(performer.phase)
	_refresh_dots()
	_refresh_weirdness()

func _on_sense_toggle(sense: String, on: bool) -> void:
	performer.sidecar.sensory.senses_on[sense] = on
	performer.rebuild_debug()
	_refresh()

func _on_sensory_slider(key: String, value: float) -> void:
	# Sensory edits base (state deltas ride in sidecar; scope selector
	# is animation-only for now, named in README misses).
	performer.sidecar.sensory.base[key] = value
	performer.rebuild_debug()
	_refresh_sensory_dots()
	_refresh_weirdness()

func _on_behavior_slider(key: String, value: float) -> void:
	# Behavior edits base (state deltas ride in sidecar, like sensory).
	if performer.sidecar.behavior.base.get(key) == null:
		return
	performer.sidecar.behavior.base[key] = value
	_refresh_behavior_dots()
	_refresh_weirdness()

func apply_mortal(preset_name: String) -> void:
	_mortal_preset = preset_name
	performer.sidecar = Anim.apply_mortal_preset(performer.sidecar,
		preset_name, _dial_sliders.weird.value,
		_dial_sliders.friendly.value, _dial_sliders.lively.value)
	performer.apply_pose(performer.phase)
	_refresh()

func apply_archetype(preset_name: String) -> void:
	_mortal_preset = ""
	performer.sidecar = Anim.apply_preset(performer.sidecar, preset_name)
	performer.apply_pose(performer.phase)
	_refresh()

func _on_dial(dial: String, value: float) -> void:
	_dial_dots[dial].text = "%.2f" % value
	if _mortal_preset != "":
		apply_mortal(_mortal_preset)

func _refresh_behavior() -> void:
	if _behavior_sliders.is_empty():
		return
	var card := performer.sidecar
	var resolved: Variant = Anim.resolve_behavior(card, performer.state)
	for key in Anim.BEHAVIOR_KEYS:
		var slider: HSlider = _behavior_sliders[key]
		var is_na: bool = resolved == null or resolved.get(key) == null
		slider.editable = not is_na
		slider.set_value_no_signal(
			float(card.behavior.base.get(key, 0.0)) if is_na
			else float(resolved[key]))
	_refresh_behavior_dots()

func _refresh_behavior_dots() -> void:
	var resolved: Variant = Anim.resolve_behavior(
		performer.sidecar, performer.state)
	for key in Anim.BEHAVIOR_KEYS:
		if not _behavior_dots.has(key):
			continue
		var dot: Label = _behavior_dots[key]
		dot.text = "n/a" if resolved == null or resolved.get(key) == null \
			else "%.2f" % float(resolved[key])

# Weirdness distance live: RMS from Earth defaults + suggested tier.
# Assigned tier (critter-guy judgement) wins over the suggestion.
func _refresh_weirdness() -> void:
	if _weirdness_label == null:
		return
	var card := performer.sidecar
	var distance := Anim.weirdness_distance(card)
	var suggested := Anim.suggest_weirdness_tier(distance)
	var text := "Weirdness distance %.3f from Earth · suggested tier: %s" % [
		distance, suggested]
	if card.get("weirdness_tier") != null:
		text += " · assigned tier: %s (assigned wins)" % card.weirdness_tier
	if card.get("mortal") is Dictionary:
		text += " · mortal card: %s" % Anim.MORTAL_PRESETS[
			card.mortal.preset].label
	elif card.get("archetype_preset") != null:
		text += " · archetype: %s" % card.archetype_preset
	_weirdness_label.text = text
	for preset_name in _mortal_buttons:
		(_mortal_buttons[preset_name] as Button).set_pressed_no_signal(
			preset_name == _mortal_preset)

func _refresh_sensory() -> void:
	if _sensory_sliders.is_empty():
		return
	var card := performer.sidecar
	var resolved: Variant = Anim.resolve_sensory(card, performer.state)
	for sense in Anim.SENSES:
		(_sense_checks[sense] as CheckBox).set_pressed_no_signal(
			bool(card.sensory.senses_on.get(sense, true)))
	for key in Anim.SENSORY_KEYS:
		var slider: HSlider = _sensory_sliders[key]
		var is_na: bool = resolved == null or resolved.get(key) == null
		slider.editable = not is_na
		slider.set_value_no_signal(float(card.sensory.base[key])
			if is_na else float(resolved[key]))
	_refresh_sensory_dots()

func _refresh_sensory_dots() -> void:
	var resolved: Variant = Anim.resolve_sensory(
		performer.sidecar, performer.state)
	for key in Anim.SENSORY_KEYS:
		if not _sensory_dots.has(key):
			continue
		var dot: Label = _sensory_dots[key]
		dot.text = "n/a" if resolved == null or resolved.get(key) == null \
			else "%.2f" % float(resolved[key])

func reset_scope() -> void:
	if _scope == "state":
		performer.sidecar.animation.overrides.states.erase(performer.state)
	elif _scope == "phase":
		var po: Dictionary = performer.sidecar.animation.overrides.phases
		if po.has(performer.state):
			po[performer.state].erase(current_phase_name())
	performer.apply_pose(performer.phase)
	_refresh()

func save_sidecar() -> String:
	var species := str(performer.sidecar.get("critter_id", "critter"))
	var path := "user://critter_sidecars/%s.json" % species
	var ok := Anim.save_sidecar(performer.sidecar, path)
	_set_status("Saved %s" % path if ok else "Save failed: " + path)
	return path if ok else ""

func copy_sidecar() -> void:
	var text := JSON.stringify(Anim.normalize(performer.sidecar), "\t")
	if DisplayServer.has_feature(DisplayServer.FEATURE_CLIPBOARD):
		DisplayServer.clipboard_set(text)
	_set_status("Sidecar JSON copied (%d chars)" % text.length())

func paste_sidecar() -> void:
	if not DisplayServer.has_feature(DisplayServer.FEATURE_CLIPBOARD):
		_set_status("No clipboard here — paste unavailable")
		return
	var parsed: Variant = JSON.parse_string(DisplayServer.clipboard_get())
	if parsed is Dictionary:
		load_sidecar(parsed)
		_set_status("Pasted sidecar: " + str(performer.sidecar.critter_id))
	else:
		_set_status("Clipboard is not a sidecar JSON object")

func mutate() -> void:
	for key in Anim.KEYS:
		if Anim.base_of(performer.sidecar).get(key) != null:
			var v := float(Anim.base_of(performer.sidecar)[key]) \
				+ _rng.randf_range(-0.08, 0.08)
			performer.sidecar.animation.base[key] = clampf(v, 0.0,
				2.5 if key == "gait_tempo" else 1.0)
	for key in Anim.BEHAVIOR_KEYS:
		if performer.sidecar.behavior.base.get(key) != null:
			performer.sidecar.behavior.base[key] = clampf(
				float(performer.sidecar.behavior.base[key])
				+ _rng.randf_range(-0.08, 0.08), 0.0, 1.0)
	performer.apply_pose(performer.phase)
	_refresh()

func randomize_vector() -> void:
	for key in Anim.KEYS:
		if Anim.base_of(performer.sidecar).get(key) != null:
			performer.sidecar.animation.base[key] = _rng.randf_range(0.4, 1.6) \
				if key == "gait_tempo" else _rng.randf()
	for key in Anim.BEHAVIOR_KEYS:
		if performer.sidecar.behavior.base.get(key) != null:
			performer.sidecar.behavior.base[key] = _rng.randf()
	performer.apply_pose(performer.phase)
	_refresh()

# A/B compare: first press stores A, later presses swap current <-> A.
func swap_ab() -> void:
	if _ab_stored.is_empty():
		_ab_stored = performer.sidecar.duplicate(true)
		_set_status("Stored A — edit, then swap to compare")
	else:
		var current := performer.sidecar.duplicate(true)
		load_sidecar(_ab_stored)
		_ab_stored = current
		_set_status("Swapped A/B")

func _refresh() -> void:
	if _sliders.is_empty():
		return
	var card := performer.sidecar
	var resolved := Anim.resolve(card, performer.state,
		current_phase_name() if _scope == "phase" else "")
	for key in Anim.KEYS:
		var slider: HSlider = _sliders[key]
		var is_na: bool = Anim.is_na(card, key) or resolved.get(key) == null
		slider.editable = not is_na
		slider.set_value_no_signal(0.0 if is_na else float(resolved[key]))
	for s in _state_buttons:
		var b: Button = _state_buttons[s]
		b.set_pressed_no_signal(s == performer.state)
		b.disabled = Anim.is_absent(card, s)
		b.tooltip_text = "State absent for this critter (n/a)" \
			if b.disabled else ""
	if _phase_slider:
		_phase_slider.set_value_no_signal(performer.phase)
	_refresh_dots()
	_refresh_sensory()
	_refresh_behavior()
	_refresh_weirdness()
	performer.rebuild_debug()
	_refresh_status()

func _refresh_dots() -> void:
	var card := performer.sidecar
	var resolved := Anim.resolve(card, performer.state,
		current_phase_name() if _scope == "phase" else "")
	var deltas := _scope_deltas(false) if _scope != "base" else {}
	for key in Anim.KEYS:
		var dot: Label = _dots[key]
		if Anim.is_na(card, key) or resolved.get(key) == null:
			dot.text = "n/a"
		else:
			dot.text = "%s%.2f" % ["● " if deltas.has(key) else "",
				float(resolved[key])]

func _refresh_status() -> void:
	if _status == null:
		return
	var card := performer.sidecar
	var text := "%s · %s · size %.2f m · state %s · phase %s · %d bf_anim parts %s" % [
		str(card.get("critter_id", "?")), str(card.get("gait", "")),
		float(card.get("body", {}).get("size_m", 0.0)), performer.state,
		current_phase_name(), performer.part_count(),
		str(performer.roles_present())]
	var sv: Variant = Anim.resolve_sensory(card, performer.state)
	if sv != null:
		text += " · regard %.2f" % float(sv.regard)
	var bv: Variant = Anim.resolve_behavior(card, performer.state)
	if bv != null and bv.get("mobility") != null:
		text += " · mobility %.2f" % float(bv.mobility)
	var distance := Anim.weirdness_distance(card)
	text += " · weirdness %.3f (%s)" % [distance,
		Anim.suggest_weirdness_tier(distance)]
	if Anim.is_absent(card, performer.state):
		text += " · state absent, idle vector performing"
	_status.text = text
	status_changed.emit(text)

func _set_status(text: String) -> void:
	if _status:
		_status.text = text
	status_changed.emit(text)

func _process(_delta: float) -> void:
	# Keep the scrubber + phase readout honest while playing.
	if performer.playing and _phase_slider:
		_phase_slider.set_value_no_signal(performer.phase)
