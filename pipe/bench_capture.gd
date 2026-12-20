# bench_capture.gd — render bench + our GLB to PNG. Needs a display
# (real or Xvfb); --headless uses a dummy renderer and captures blank.
# xvfb-run godot --path . --script res://bench_capture.gd
extends SceneTree

func _init() -> void:
	_run.call_deferred()

func _run() -> void:
	await process_frame
	var bench = load("res://bench/bench.tscn").instantiate()
	get_root().add_child(bench)
	bench.panel.visible = false  # F9 panel starts open; bench shot wants the piece
	# bench auto-loads newest GLB in bench/imports/ on ready; let feel
	# particles + framing settle, then shoot day view and torch view.
	for i in 90:
		await process_frame
	await RenderingServer.frame_post_draw
	var img := get_root().get_texture().get_image()
	var piece := OS.get_environment("BF_PIECE")
	if piece == "":
		piece = "weird-forge"
	var day := ProjectSettings.globalize_path("res://../out/" + piece + "-bench-day.png")
	print("SAVE_DAY ", img.save_png(day), " ", day, " ", img.get_size())
	bench.toggle_torch()
	for i in 30:
		await process_frame
	await RenderingServer.frame_post_draw
	img = get_root().get_texture().get_image()
	var torch := ProjectSettings.globalize_path("res://../out/" + piece + "-bench-torch.png")
	print("SAVE_TORCH ", img.save_png(torch), " ", torch)
	quit(0)
