# accordion_section.gd — foldable plain-word section for dev panels.
#
# One shared home for the accordion the Blender addons already use:
# a header button (▾ open / ▸ folded) over a body box. Folding only
# toggles body visibility — controls inside are never rebuilt, so
# slider values, checkbox states and signal wiring survive a fold
# exactly as left. Spoon-feed panels stay one screen tall no matter
# how many dials a tab grows.
#
# Usage:
#   var section := AccordionSection.new("Sensory", false)
#   section.body.add_child(some_slider_row)
#   add_child(section)
class_name AccordionSection
extends VBoxContainer

signal toggled(open: bool)

var body: VBoxContainer
var _header: Button
var _title := "Section"
var _open := true

func _init(title := "Section", start_open := true) -> void:
	_title = title
	_open = start_open
	_header = Button.new()
	_header.toggle_mode = true
	_header.alignment = HORIZONTAL_ALIGNMENT_LEFT
	_header.tooltip_text = "Fold / unfold this section"
	_header.pressed.connect(func(): set_open(_header.button_pressed))
	add_child(_header)
	body = VBoxContainer.new()
	add_child(body)
	_apply()

func set_open(on: bool) -> void:
	if on == _open:
		_apply()
		return
	_open = on
	_apply()
	toggled.emit(_open)

func is_open() -> bool:
	return _open

func section_title() -> String:
	return _title

func _apply() -> void:
	_header.text = "%s %s" % ["▾" if _open else "▸", _title]
	_header.set_pressed_no_signal(_open)
	body.visible = _open
