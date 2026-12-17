# feel_office.gd — the translator. Blender authors meaning, Godot performs it.
#
# Usage:
#   var office := FeelOffice.new()
#   add_child(office)
#   office.apply_to(self)            # scan subtree, wire effects by bf_feel
#   office.set_feel_value("stinky", "amount", 60)  # live retune (dev panel)
#   office.save_recipes()            # persist tuned recipes to user://
#
# Recipes load from recipes/feel_recipes.json beside this script; a saved
# user://feel_recipes.json (from the dev panel) wins over the shipped file,
# same folder-snap-on idea as the Blender materials library.
class_name FeelOffice
extends Node

signal recipes_changed(feel: String)

var recipes: Dictionary = {}        # feel -> recipe Dictionary
var _wired: Array = []              # [{node, feel, particles}]

func _ready() -> void:
	load_recipes()

func load_recipes() -> void:
	recipes = _read_json("user://feel_recipes.json")
	if recipes.is_empty():
		var shipped: String = get_script().resource_path.get_base_dir() \
			+ "/recipes/feel_recipes.json"
		recipes = _read_json(shipped)
	if recipes.is_empty():
		push_warning("FeelOffice: no feel recipes found, effects off")

func _read_json(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(path))
	if parsed is Dictionary and parsed.has("feels"):
		return parsed.feels
	return {}

func save_recipes(path := "user://feel_recipes.json") -> Error:
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		return FileAccess.get_open_error()
	f.store_string(JSON.stringify({"version": 1, "feels": recipes}, "  "))
	return OK

# Scan a subtree for bf_feel tags and attach the recipe's effect to each.
# Returns how many tagged nodes were wired. Safe to call again: old effect
# children are removed first, so retuning never stacks duplicates.
func apply_to(root: Node) -> int:
	if recipes.is_empty():
		load_recipes() # apply_to may run before _ready; never wire zero silently
	clear()
	var count := 0
	for entry in FeelTags.scan(root):
		var feel: String = entry.feel
		if not recipes.has(feel):
			continue # unknown feel: undefined is OK, untagged is not
		var recipe: Dictionary = recipes[feel]
		var bounds := AABB()
		if entry.node is MeshInstance3D:
			bounds = entry.node.get_aabb() # local; spawn across the piece
		var particles := FeelEffects.build(str(recipe.get("effect", "none")),
			recipe, bounds)
		if particles != null:
			particles.name = "FeelEffect_" + feel
			entry.node.add_child(particles)
		_wired.append({"node": entry.node, "feel": feel,
			"particles": particles, "bounds": bounds})
		count += 1
	return count

func clear() -> void:
	for w in _wired:
		if is_instance_valid(w.particles):
			w.particles.queue_free()
	_wired.clear()

# Live retune one number; wired particles of that feel rebuild in place.
func set_feel_value(feel: String, key: String, value: Variant) -> void:
	if not recipes.has(feel):
		return
	recipes[feel][key] = value
	for w in _wired:
		if w.feel != feel or not is_instance_valid(w.node):
			continue
		if is_instance_valid(w.particles):
			w.particles.queue_free()
		var p := FeelEffects.build(str(recipes[feel].get("effect", "none")),
			recipes[feel], w.get("bounds", AABB()))
		if p != null:
			p.name = "FeelEffect_" + feel
			w.node.add_child(p)
		w.particles = p
	recipes_changed.emit(feel)

func feels_present() -> Array:
	var seen := {}
	for w in _wired:
		seen[w.feel] = true
	return seen.keys()
