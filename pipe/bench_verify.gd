# bench_verify.gd — headless: bench loads our GLB, feel_office wires tags,
# materials carry real colour (not white/grey). Run from bench godot/ copy:
# godot --headless --path . --script res://bench_verify.gd
extends SceneTree

func _init() -> void:
	_run.call_deferred()

func _run() -> void:
	await process_frame
	var bench = load("res://bench/bench.tscn").instantiate()
	get_root().add_child(bench)
	await process_frame
	await process_frame
	var piece := OS.get_environment("BF_PIECE")
	if piece == "":
		piece = "weird-forge"
	var glb := ProjectSettings.globalize_path("res://bench/imports/" + piece + ".glb")
	print("LOAD_GLB ", bench.load_glb(glb))
	await process_frame
	print("WIRED ", bench.wired_count)
	print("FEELS ", bench.office.feels_present())
	var bench_script = load("res://bench/bench.gd")
	var bounds: AABB = bench_script.model_bounds(bench.current_model)
	print("BOUNDS pos=", bounds.position, " size=", bounds.size)
	_dump(bench.current_model, 0)
	quit(0 if bench.wired_count > 0 else 1)

func _dump(n: Node, depth: int) -> void:
	var extra := ""
	if n is MeshInstance3D and n.mesh:
		var m = n.mesh.surface_get_material(0)
		if m is StandardMaterial3D:
			extra = " albedo=%s vcol_albedo=%s emission_on=%s emission=%s rough=%.2f" % [
				m.albedo_color, m.vertex_color_use_as_albedo,
				m.emission_enabled, m.emission, m.roughness]
	print("  ".repeat(depth), n.name, " <", n.get_class(), ">",
		" feel=", n.get_meta("bf_feel", "-"), extra)
	for c in n.get_children():
		_dump(c, depth + 1)
