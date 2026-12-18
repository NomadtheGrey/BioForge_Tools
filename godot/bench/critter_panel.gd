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
	var states_box := _section(sections_box, "States & scope")
	var playback_box := _section(sections_box, "Playback")
	var slider_box := _section(sections_box, "Animation sliders")
	var sensory_box := _section(sections_box, "Sensory", false)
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
	performer.apply_pose(performer.phase)
	_refresh()

func randomize_vector() -> void:
	for key in Anim.KEYS:
		if Anim.base_of(performer.sidecar).get(key) != null:
			performer.sidecar.animation.base[key] = _rng.randf_range(0.4, 1.6) \
				if key == "gait_tempo" else _rng.randf()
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
