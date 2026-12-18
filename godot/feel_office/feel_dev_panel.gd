# feel_dev_panel.gd — Developer-mode sliders, one feel at a time.
#
# Godot is robust, not intuitive; this is the spoon-feed panel, same as the
# Blender addons: plain words, live sliders, Save writes JSON. Tune stinky
# while standing in it instead of guessing numbers in the Inspector.
#
# Usage: var panel := FeelDevPanel.new(); panel.office = office; add_child(panel)
# Toggle with the `feel_panel` input action if defined, else F9.
class_name FeelDevPanel
extends CanvasLayer

var office: FeelOffice
var _feel := "glorpy"
var _sliders := {}   # key -> HSlider
var _root: PanelContainer
var _tabs: TabContainer
var _extra_tabs: Array = []  # [title, Control] bolt-ons (bench Critter tab)
var _sections := {}   # title -> AccordionSection (folding never rebuilds)

const Accordion := preload("res://feel_office/accordion_section.gd")

# [key, plain label, min, max, step, accordion section]
const DIALS := [
	["amount", "How many", 0.0, 120.0, 1.0, "Particles"],
	["speed", "How fast", 0.0, 2.0, 0.01, "Particles"],
	["size", "How big", 0.005, 0.4, 0.005, "Particles"],
	["lifetime", "How long they live", 0.2, 8.0, 0.1, "Particles"],
	["glow", "Glow", 0.0, 3.0, 0.05, "Surface"],
	["gloss", "Gloss (0 shiny, 1 matte)", 0.0, 1.0, 0.01, "Surface"],
]

func _ready() -> void:
	layer = 90
	_build()
	_refresh()

func _unhandled_input(event: InputEvent) -> void:
	var toggle: bool = event.is_action_pressed("feel_panel") \
		if InputMap.has_action("feel_panel") else \
		(event is InputEventKey and event.pressed and event.keycode == KEY_F9)
	if toggle:
		_root.visible = not _root.visible

# Bolt-on tab (bench adds Critter): Feels stays tab 0, no new hotkey.
func add_tab_control(title: String, control: Control) -> void:
	control.name = title
	if _tabs:
		_tabs.add_child(control)
	else:
		_extra_tabs.append([title, control])

func tab_titles() -> Array:
	var titles: Array = []
	if _tabs:
		for i in _tabs.get_tab_count():
			titles.append(_tabs.get_tab_title(i))
	return titles

func _section(parent: VBoxContainer, title: String,
		start_open := true) -> VBoxContainer:
	var section := Accordion.new(title, start_open)
	parent.add_child(section)
	_sections[title] = section
	return section.body

func _build() -> void:
	_root = PanelContainer.new()
	_root.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_root.position = Vector2(-360, 12)
	_root.custom_minimum_size = Vector2(340, 0)
	add_child(_root)
	_tabs = TabContainer.new()
	_root.add_child(_tabs)
	var box := VBoxContainer.new()
	box.name = "Feels"
	_tabs.add_child(box)
	for spec in _extra_tabs:
		add_tab_control(spec[0], spec[1])
	_extra_tabs = []
	var title := Label.new()
	title.text = "Feel Effects (developer)"
	box.add_child(title)
	# Accordion sections, same fold headers as the Critter tab and
	# the Blender addons: folding hides a body, never rebuilds it,
	# so dial values survive exactly as left.
	var feel_box := _section(box, "Feel")
	var picker := OptionButton.new()
	for feel in FeelTags.FEELS:
		picker.add_item(feel)
	picker.item_selected.connect(func(i):
		_feel = FeelTags.FEELS[i]
		_refresh())
	feel_box.add_child(picker)
	var dial_boxes := {
		"Particles": _section(box, "Particles"),
		"Surface": _section(box, "Surface"),
	}
	for dial in DIALS:
		var dial_box: VBoxContainer = dial_boxes[dial[5]]
		var label := Label.new()
		label.text = dial[1]
		dial_box.add_child(label)
		var slider := HSlider.new()
		slider.min_value = dial[2]
		slider.max_value = dial[3]
		slider.step = dial[4]
		var key: String = dial[0]
		slider.value_changed.connect(func(v):
			if office:
				office.set_feel_value(_feel, key, v))
		dial_box.add_child(slider)
		_sliders[key] = slider
	var save_box := _section(box, "Save", false)
	var save := Button.new()
	save.text = "Save recipes JSON"
	save.pressed.connect(func():
		if office:
			office.save_recipes())
	save_box.add_child(save)
	var note := Label.new()
	note.text = "Saved recipes win over shipped ones."
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	save_box.add_child(note)

func _refresh() -> void:
	if office == null or not office.recipes.has(_feel):
		return
	var recipe: Dictionary = office.recipes[_feel]
	for key in _sliders:
		_sliders[key].set_value_no_signal(float(recipe.get(key, 0.0)))
