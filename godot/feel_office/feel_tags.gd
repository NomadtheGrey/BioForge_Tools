# feel_tags.gd — read BioForge tags off Godot nodes.
#
# Blender addons tag every generated object at build time:
#   bf_component (petal, root, chamber...), bf_feel (glorpy, pokey...),
#   bf_recipe (carapace, moss...). See ../../TAGGING.md.
# On GLB export those custom properties ride as glTF node "extras"
# (enable Custom Properties in the Blender glTF exporter). Godot's importer
# surfaces extras as node metadata in some versions and not others, so this
# reader checks every honest place, in order:
#   1. node metadata bf_feel / bf_component / bf_recipe (set by hand or code)
#   2. node metadata "extras" / "gltf_extras" Dictionary (imported GLB)
#   3. name tags like  Thorn_feel-pokey  (last resort; Godot strips []:)
# Untagged is fine here — it just means "no feel, no effect".
class_name FeelTags
extends RefCounted

const FEELS := ["glorpy", "slippery", "sticky", "sinewy", "crunchy",
	"barky", "glossy", "soft", "glow", "hard", "pokey", "stinky", "drippy"]
# Aliases Adam's words may arrive as; canonical feel on the right.
const ALIASES := {"glossy-hard": "glossy", "glossy_hard": "glossy",
	"chewy": "sinewy", "ouchy": "pokey", "liquid": "glorpy",
	"fuzzy": "soft", "crusty": "barky"}

static func canonical_feel(raw: String) -> String:
	var f := raw.strip_edges().to_lower()
	return ALIASES.get(f, f)

# Returns {feel, component, recipe} — empty strings when untagged.
static func read(node: Node) -> Dictionary:
	var out := {"feel": "", "component": "", "recipe": ""}
	for key in ["bf_feel", "bf_component", "bf_recipe"]:
		if node.has_meta(key):
			out[key.trim_prefix("bf_")] = str(node.get_meta(key))
	if out.feel == "":
		for meta_key in ["extras", "gltf_extras"]:
			if node.has_meta(meta_key) and node.get_meta(meta_key) is Dictionary:
				var ex: Dictionary = node.get_meta(meta_key)
				for key in ["bf_feel", "bf_component", "bf_recipe"]:
					if ex.has(key) and out[key.trim_prefix("bf_")] == "":
						out[key.trim_prefix("bf_")] = str(ex[key])
	if out.feel == "":
		# Name-tag fallback: _feel-pokey suffix (Godot strips []: from names).
		var n := node.name
		var i := n.find("_feel-")
		if i >= 0:
			out.feel = n.substr(i + 6).split("_")[0]
	out.feel = canonical_feel(out.feel)
	return out

static func tag(node: Node, feel: String, component := "", recipe := "") -> void:
	node.set_meta("bf_feel", canonical_feel(feel))
	if component != "":
		node.set_meta("bf_component", component)
	if recipe != "":
		node.set_meta("bf_recipe", recipe)

# Walk a subtree, return [{node, feel, component, recipe}] for tagged nodes.
# Reference objects (human silhouette, grid) are excluded, per TAGGING.md.
static func scan(root: Node) -> Array:
	var found: Array = []
	var stack: Array[Node] = [root]
	while not stack.is_empty():
		var node: Node = stack.pop_back()
		var t := read(node)
		if t.feel != "" and t.feel != "reference" and t.component != "reference":
			found.append({"node": node, "feel": t.feel,
				"component": t.component, "recipe": t.recipe})
		for child in node.get_children():
			stack.append(child)
	return found
