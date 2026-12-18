# test_bench.gd — headless proof. Run from godot/ :
#   godot --headless --path . --script res://bench/test_bench.gd
# Builds a tagged GLB on the fly, drops it in a temp watch dir, and
# proves scan -> load -> feel wiring -> framing without a display.
extends SceneTree

var fails := 0

func check(name: String, ok: bool) -> void:
	print(("PASS " if ok else "FAIL ") + name)
	if not ok:
		fails += 1

func _init() -> void:
	_run.call_deferred()

func _run() -> void:
	await process_frame

	# A tiny tagged GLB, written the way Blender would hand one over.
	var src := Node3D.new()
	var orb := MeshInstance3D.new()
	orb.name = "Orb_feel-glow"
	var sphere := SphereMesh.new()
	sphere.radius = 0.5
	sphere.height = 1.0
	orb.mesh = sphere
	orb.position.y = 1.0
	src.add_child(orb)
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	check("append scene to GLTF", doc.append_from_scene(src, state) == OK)
	var dir_path := "user://bench_test_imports"
	DirAccess.make_dir_recursive_absolute(
		ProjectSettings.globalize_path(dir_path))
	var glb_path := ProjectSettings.globalize_path(
		dir_path + "/orb_test.glb")
	check("write test GLB", doc.write_to_filesystem(state, glb_path) == OK)

	# Watched-folder scan finds it, signature carries path+mtime+size.
	var bench_script = load("res://bench/bench.gd")
	var found: Dictionary = bench_script.scan_imports([dir_path])
	check("scan finds newest GLB", found.get("path", "") == glb_path)
	check("scan signature present", str(found.get("signature", "")).contains("|"))

	# Bench scene builds: office, F9 panel, placeholder wired.
	var bench = load("res://bench/bench.tscn").instantiate()
	get_root().add_child(bench)
	await process_frame
	await process_frame
	check("feel_office present", bench.office != null)
	check("F9 dev panel present", bench.panel != null)
	check("recipes loaded", bench.office.recipes.size() == 13)

	# Load the GLB through the same door the watcher uses.
	check("load_glb succeeds", bench.load_glb(glb_path))
	await process_frame
	check("model on bench", bench.current_model != null)
	check("tagged node wired", bench.wired_count >= 1)
	check("glow feel present", bench.office.feels_present().has("glow"))
	var bounds: AABB = bench_script.model_bounds(bench.current_model)
	check("bounds sane (~1 m orb)", bounds.size.y > 0.8 and bounds.size.y < 1.2)

	# Torch + animation toggles are safe with no animation present.
	bench.toggle_torch()
	bench.toggle_torch()
	bench.toggle_play()
	check("torch/play toggles safe", true)

	print("BENCH TESTS ", "PASSED" if fails == 0 else "FAILED %d" % fails)
	quit(1 if fails > 0 else 0)
