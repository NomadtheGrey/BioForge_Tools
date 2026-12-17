# demo.gd — sandbox: one tagged primitive per feel, office wires the rest.
# Copy feel_office/ into your project (or symlink it) so res://feel_office
# resolves; in this repo the demo loads scripts by relative path instead.
extends Node3D

func _ready() -> void:
	var cam := Camera3D.new()
	cam.position = Vector3(0, 2.2, 9.5)
	add_child(cam)
	cam.look_at(Vector3(0, 0.6, 0))
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -30, 0)
	add_child(sun)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(30, 12)
	ground.mesh = plane
	add_child(ground)

	# Tagged primitives in two rows — stand-ins for GLB pieces with extras.
	var feels := FeelTags.FEELS
	for i in feels.size():
		var feel: String = feels[i]
		var mi := MeshInstance3D.new()
		var sphere := SphereMesh.new()
		sphere.radius = 0.42
		sphere.height = 0.84
		mi.mesh = sphere
		mi.position = Vector3(-6.0 + (i % 7) * 2.0, 0.55, -1.2 + (i / 7) * 2.4)
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color.from_hsv(float(i) / feels.size(), 0.55, 0.8)
		mi.material_override = mat
		FeelTags.tag(mi, feel, "demo_" + feel, "")
		add_child(mi)
		var label := Label3D.new()
		label.text = feel
		label.position = mi.position + Vector3(0, -0.62, 0)
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		label.font_size = 64
		label.pixel_size = 0.01
		add_child(label)

	var office := FeelOffice.new()
	add_child(office)
	var wired := office.apply_to(self)
	print("FeelOffice demo: wired ", wired, " tagged primitives, feels: ",
		office.feels_present())
	var panel := FeelDevPanel.new()
	panel.office = office
	add_child(panel)
