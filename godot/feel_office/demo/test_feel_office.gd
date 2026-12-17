# test_feel_office.gd — headless proof. Run from godot/ :
#   godot --headless --path . --script res://feel_office/demo/test_feel_office.gd
extends SceneTree

var fails := 0

func check(name: String, ok: bool) -> void:
	print(("PASS " if ok else "FAIL ") + name)
	if not ok:
		fails += 1

func _init() -> void:

	# Tag reader: metadata, extras dict, name tag, alias, reference excluded.
	var a := Node3D.new()
	FeelTags.tag(a, "glossy-hard", "chamber", "carapace")
	check("alias glossy-hard -> glossy", FeelTags.read(a).feel == "glossy")
	var b := Node3D.new()
	b.set_meta("extras", {"bf_feel": "stinky", "bf_component": "sac"})
	check("GLB extras dict read", FeelTags.read(b).feel == "stinky")
	var c := Node3D.new()
	c.name = "Thorn_feel-pokey"
	check("name tag read", FeelTags.read(c).feel == "pokey")

	# Office: recipes load, apply wires particles, retune + save round-trip.
	var root := Node3D.new()
	get_root().add_child(root)
	for feel in FeelTags.FEELS:
		var mi := MeshInstance3D.new()
		mi.mesh = SphereMesh.new()
		FeelTags.tag(mi, feel, "demo", "")
		root.add_child(mi)
	var ref := Node3D.new()
	FeelTags.tag(ref, "reference", "reference", "")
	root.add_child(ref)
	var office := FeelOffice.new()
	root.add_child(office)
	office.load_recipes()
	check("13 feel recipes loaded", office.recipes.size() == 13)
	var wired := office.apply_to(root)
	check("13 tagged wired, reference excluded", wired == 13)
	var particle_kids := 0
	for child in root.get_children():
		for grand in child.get_children():
			if grand is GPUParticles3D:
				particle_kids += 1
	check("particle effects attached (>=8)", particle_kids >= 8)
	office.set_feel_value("stinky", "amount", 77)
	check("live retune sticks", int(office.recipes.stinky.amount) == 77)
	check("save recipes JSON", office.save_recipes(
		"user://feel_recipes_test.json") == OK)
	# Pulse shader parses.
	var shader := load("res://feel_office/pulse.gdshader")
	check("pulse shader loads", shader != null)
	# Dev panel builds.
	var panel := FeelDevPanel.new()
	panel.office = office
	root.add_child(panel)
	panel._ready() # _ready does not fire during SceneTree _init
	check("dev panel builds", panel.get_child_count() > 0)

	print("FEEL OFFICE TESTS ", "PASSED" if fails == 0 else "FAILED %d" % fails)
	quit(1 if fails > 0 else 0)
