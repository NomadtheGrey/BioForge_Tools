# bench.gd — BioForge Godot test bench (shell app).
#
# The missing pipeline home: a blank Godot scene whose only job is to
# receive a freshly exported GLB, frame it at true scale, wire its
# bf_feel tags through feel_office, and let Adam poke it — day/torch
# light, animation scrub, F9 feel sliders — before it earns a place
# in the game. No game logic lives here, on purpose.
#
# Watched imports: drop a .glb/.gltf into bench/imports/ (in the repo)
# or user://bench_imports/ (exported builds, where res:// is read-only).
# The bench polls once a second and loads the newest file whenever it
# changes, so re-exporting from Blender updates the bench by itself.
#
# Run from godot/ (the folder holding project.godot):
#   godot --path . res://bench/bench.tscn
# The bench lives inside the godot/ project so feel_office stays one
# home — no copied translator drifting out of sync.
extends Node3D

const WATCH_DIRS := ["res://bench/imports", "user://bench_imports"]
const HUMAN_HEIGHT := 1.7
const CritterPanelScript := preload("res://bench/critter_panel.gd")
const CritterAnimScript := preload("res://bench/critter_anim.gd")

var office: FeelOffice
var panel: FeelDevPanel
var critter_panel: CritterPanel
var current_model: Node3D
var current_path := ""
var wired_count := 0
var animation_player: AnimationPlayer
var animation_name := ""

var _signature := ""
var _status: Label
var _anim_slider: HSlider
var _cam_rig: Node3D
var _cam: Camera3D
var _sun: DirectionalLight3D
var _torch: OmniLight3D
var _env: WorldEnvironment
var _human: Node3D
var _placeholder: Node3D
var _torch_on := false
var _playing := false
var _yaw := 0.6
var _pitch := 0.35
var _dist := 7.0
var _target := Vector3(0, 1.0, 0)
var _dragging := false

func _ready() -> void:
	_build_stage()
	office = FeelOffice.new()
	add_child(office)
	panel = FeelDevPanel.new()
	panel.office = office
	critter_panel = CritterPanelScript.new()
	critter_panel.proof_requested.connect(show_critter_proof)
	panel.add_tab_control("Critter", critter_panel)
	add_child(panel) # F9 toggles Feels | Critter tabs
	_build_hud()
	_show_placeholder()
	var timer := Timer.new()
	timer.wait_time = 1.0
	timer.autostart = true
	timer.timeout.connect(_poll_imports)
	add_child(timer)
	_poll_imports(true)
	_update_camera()

# --- stage ---------------------------------------------------------------

func _build_stage() -> void:
	_env = WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.10, 0.13, 0.12)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.75, 0.82, 0.78)
	env.ambient_light_energy = 0.7
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	_env.environment = env
	add_child(_env)

	_sun = DirectionalLight3D.new()
	_sun.rotation_degrees = Vector3(-52, -32, 0)
	_sun.light_energy = 1.15
	_sun.shadow_enabled = true
	add_child(_sun)

	_torch = OmniLight3D.new()
	_torch.position = Vector3(1.6, 1.7, 2.2)
	_torch.light_color = Color(1.0, 0.62, 0.30)
	_torch.light_energy = 2.4
	_torch.omni_range = 7.0
	_torch.shadow_enabled = true
	_torch.visible = false
	add_child(_torch)

	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(30, 30)
	ground.mesh = plane
	var gmat := StandardMaterial3D.new()
	gmat.albedo_color = Color(0.16, 0.19, 0.16)
	gmat.roughness = 1.0
	ground.material_override = gmat
	add_child(ground)
	add_child(_make_grid())

	_human = _make_human()
	_human.position = Vector3(-2.0, 0, 0)
	add_child(_human)

	_cam_rig = Node3D.new()
	add_child(_cam_rig)
	_cam = Camera3D.new()
	_cam.fov = 50.0
	_cam_rig.add_child(_cam)

# 1 m faint lines, 2.5 m tile lines stronger — the homestead increment
# (DIMENSIONS.md) readable under any piece dropped on the bench.
func _make_grid() -> MeshInstance3D:
	var verts := PackedVector3Array()
	var colors := PackedColorArray()
	for i in range(-5, 6):
		var strong := i == 0
		var c := Color(0.55, 0.75, 0.55) if strong else Color(0.30, 0.38, 0.30)
		var p := float(i) * 2.5
		verts.append_array([Vector3(p, 0.01, -12.5), Vector3(p, 0.01, 12.5),
			Vector3(-12.5, 0.01, p), Vector3(12.5, 0.01, p)])
		for k in 4:
			colors.append(c)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_COLOR] = colors
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_LINES, arrays)
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.vertex_color_use_as_albedo = true
	mi.material_override = mat
	return mi

func _make_human() -> Node3D:
	var root := Node3D.new()
	root.name = "HumanReference_feel-reference"
	var body := MeshInstance3D.new()
	var capsule := CapsuleMesh.new()
	capsule.radius = 0.17
	capsule.height = HUMAN_HEIGHT
	body.mesh = capsule
	body.position.y = HUMAN_HEIGHT * 0.5
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.55, 0.62, 0.70, 0.85)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	body.material_override = mat
	root.add_child(body)
	var label := Label3D.new()
	label.text = "1.7 m"
	label.position = Vector3(0, HUMAN_HEIGHT + 0.22, 0)
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.font_size = 64
	label.pixel_size = 0.006
	root.add_child(label)
	return root

func _show_placeholder() -> void:
	_placeholder = Node3D.new()
	var orb := MeshInstance3D.new()
	orb.name = "Placeholder_feel-glow"
	var sphere := SphereMesh.new()
	sphere.radius = 0.45
	sphere.height = 0.9
	orb.mesh = sphere
	orb.position.y = 1.0
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.35, 0.75, 0.45)
	mat.emission_enabled = true
	mat.emission = Color(0.25, 0.8, 0.4)
	mat.emission_energy_multiplier = 0.6
	orb.material_override = mat
	_placeholder.add_child(orb)
	var label := Label3D.new()
	label.text = "Drop a .glb in bench/imports/"
	label.position = Vector3(0, 1.75, 0)
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.font_size = 72
	label.pixel_size = 0.008
	_placeholder.add_child(label)
	add_child(_placeholder)
	wired_count = office.apply_to(_placeholder)
	_set_status("Bench empty — watching bench/imports/ + user://bench_imports/")

# --- HUD -----------------------------------------------------------------

func _build_hud() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 80
	add_child(layer)
	var box := VBoxContainer.new()
	box.position = Vector2(12, 12)
	layer.add_child(box)
	var title := Label.new()
	title.text = "BioForge Bench — drag orbit · wheel zoom · T torch · R reload · Space play/pause · F9 Feels|Critter sliders"
	box.add_child(title)
	_status = Label.new()
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_status.custom_minimum_size = Vector2(640, 0)
	box.add_child(_status)
	var row := HBoxContainer.new()
	box.add_child(row)
	for spec in [["Reload imports", _poll_imports.bind(true)],
			["Day / Torch (T)", toggle_torch],
			["Play / Pause (Space)", toggle_play],
			["Human on/off", func() -> void: _human.visible = not _human.visible]]:
		var b := Button.new()
		b.text = spec[0]
		b.pressed.connect(spec[1])
		row.add_child(b)
	_anim_slider = HSlider.new()
	_anim_slider.custom_minimum_size = Vector2(420, 0)
	_anim_slider.min_value = 0.0
	_anim_slider.max_value = 1.0
	_anim_slider.step = 0.001
	_anim_slider.value_changed.connect(_scrub_animation)
	box.add_child(_anim_slider)

func _set_status(text: String) -> void:
	if _status:
		_status.text = text
	print("Bench: ", text)

# --- watched imports -----------------------------------------------------

# Newest .glb/.gltf across the watch dirs, as {path, signature}.
# Signature = path + mtime + size, so a re-export of the same name
# still reloads. Pure scan, headless-testable.
static func scan_imports(dirs: Array) -> Dictionary:
	var best := {}
	var best_mtime := -1
	for dir_path in dirs:
		var abs_dir := ProjectSettings.globalize_path(str(dir_path))
		var dir := DirAccess.open(abs_dir)
		if dir == null:
			continue
		for file in dir.get_files():
			var lower := file.to_lower()
			if not (lower.ends_with(".glb") or lower.ends_with(".gltf")):
				continue
			var full := abs_dir.path_join(file)
			var mtime := int(FileAccess.get_modified_time(full))
			if mtime > best_mtime:
				best_mtime = mtime
				var f := FileAccess.open(full, FileAccess.READ)
				var size := f.get_length() if f else 0
				best = {"path": full,
					"signature": "%s|%d|%d" % [full, mtime, size]}
	return best

func _poll_imports(force := false) -> void:
	var found := scan_imports(WATCH_DIRS)
	if found.is_empty():
		return
	if force or found.signature != _signature:
		_signature = found.signature
		load_glb(found.path)

# Load one GLB, replace whatever is on the bench, wire its feels,
# frame it. Returns true on success. Absolute or res:// path.
func load_glb(path: String) -> bool:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var err := doc.append_from_file(path, state)
	if err != OK:
		_set_status("Could not read %s (error %d) — still watching." %
			[path.get_file(), err])
		return false
	var scene := doc.generate_scene(state)
	if scene == null:
		_set_status("GLB generated no scene: " + path.get_file())
		return false
	if _placeholder:
		_placeholder.queue_free()
		_placeholder = null
	if current_model:
		current_model.queue_free()
	current_model = scene as Node3D
	if current_model == null:
		current_model = Node3D.new()
		current_model.add_child(scene)
	add_child(current_model)
	current_path = path
	wired_count = office.apply_to(current_model)
	# Critter tab: bf_anim roles perform live; a sidecar JSON beside the
	# GLB (<name>.json or critter.json) carries the animation vector.
	var anim_parts := critter_panel.set_target(current_model)
	for sidecar_path in [path.get_basename() + ".json",
			path.get_base_dir().path_join("critter.json")]:
		var card := CritterAnimScript.load_sidecar(sidecar_path)
		if not card.is_empty():
			critter_panel.load_sidecar(card)
			break
	_find_animation()
	var bounds := model_bounds(current_model)
	_frame(bounds)
	_set_status("%s · %d tagged wired · feels %s · %d bf_anim parts %s · size %.2f×%.2f×%.2f m · anim %s" % [
		path.get_file(), wired_count, str(office.feels_present()),
		anim_parts, str(critter_panel.performer.roles_present()),
		bounds.size.x, bounds.size.y, bounds.size.z,
		animation_name if animation_name != "" else "none"])
	return true

# Critter proof rigs (draft proof order): two unconnected spheres,
# pogo spring chain, template quadruped. Primitives proving the
# performer + sliders; sidecar loads from the panel picker.
func show_critter_proof(kind: String) -> void:
	if _placeholder:
		_placeholder.queue_free()
		_placeholder = null
	if current_model:
		current_model.queue_free()
	current_model = CritterAnimScript.build_proof(kind)
	add_child(current_model)
	current_path = ""
	wired_count = office.apply_to(current_model)
	var anim_parts := critter_panel.set_target(current_model)
	animation_player = null
	animation_name = ""
	var bounds := model_bounds(current_model)
	_frame(bounds)
	_set_status("Critter proof %s · %d bf_anim parts %s · F9 Critter tab pokes the vector" % [
		kind, anim_parts, str(critter_panel.performer.roles_present())])

# World-space bounds of every mesh under root (bench is at origin,
# model unrotated, so global == bench space).
static func model_bounds(root: Node) -> AABB:
	var bounds := AABB()
	var first := true
	var stack: Array[Node] = [root]
	while not stack.is_empty():
		var node: Node = stack.pop_back()
		if node.name == "SensoryDebug":
			continue  # debug shapes never inflate model bounds/framing
		if node is MeshInstance3D and node.mesh:
			var box: AABB = node.global_transform * node.get_aabb()
			bounds = box if first else bounds.merge(box)
			first = false
		for child in node.get_children():
			stack.append(child)
	return bounds

func _frame(bounds: AABB) -> void:
	if bounds.size.length() <= 0.0:
		return
	_target = bounds.get_center()
	# Min distance low enough for worn pieces (goggles ~0.17 m):
	# at the old 2.5 m floor they framed as a speck beside the human.
	_dist = clampf(bounds.size.length() * 1.15, 0.35, 30.0)
	_human.position.x = bounds.position.x - clampf(bounds.size.x * 0.6, 0.25, 0.8)
	_update_camera()

func _find_animation() -> void:
	animation_player = null
	animation_name = ""
	_playing = false
	var stack: Array[Node] = [current_model]
	while not stack.is_empty():
		var node: Node = stack.pop_back()
		if node is AnimationPlayer and not node.get_animation_list().is_empty():
			animation_player = node
			var names: PackedStringArray = node.get_animation_list()
			animation_name = "door_open" if names.has("door_open") else names[0]
			break
		for child in node.get_children():
			stack.append(child)
	if _anim_slider:
		_anim_slider.set_value_no_signal(0.0)

func _scrub_animation(frac: float) -> void:
	if animation_player == null or animation_name == "":
		return
	var anim := animation_player.get_animation(animation_name)
	animation_player.play(animation_name)
	animation_player.seek(frac * anim.length, true)
	animation_player.pause()
	_playing = false

func toggle_play() -> void:
	if animation_player == null or animation_name == "":
		return
	if _playing:
		animation_player.pause()
	else:
		animation_player.play(animation_name)
	_playing = not _playing

func toggle_torch() -> void:
	_torch_on = not _torch_on
	_torch.visible = _torch_on
	_sun.light_energy = 0.12 if _torch_on else 1.15
	var env := _env.environment
	env.background_color = Color(0.03, 0.04, 0.05) if _torch_on \
		else Color(0.10, 0.13, 0.12)
	env.ambient_light_energy = 0.18 if _torch_on else 0.7

# --- camera + keys ---------------------------------------------------------

func _update_camera() -> void:
	if _cam == null:
		return
	_pitch = clampf(_pitch, -0.2, 1.35)
	var offset := Vector3(
		sin(_yaw) * cos(_pitch), sin(_pitch), cos(_yaw) * cos(_pitch)) * _dist
	_cam.position = _target + offset
	_cam.look_at(_target, Vector3.UP)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_dragging = event.pressed
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_UP:
			_dist = clampf(_dist * 0.9, 1.2, 40.0)
			_update_camera()
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_dist = clampf(_dist * 1.1, 1.2, 40.0)
			_update_camera()
	elif event is InputEventMouseMotion and _dragging:
		_yaw -= event.relative.x * 0.008
		_pitch += event.relative.y * 0.006
		_update_camera()
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_T:
				toggle_torch()
			KEY_R:
				_poll_imports(true)
			KEY_SPACE:
				toggle_play()
