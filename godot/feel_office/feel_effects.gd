# feel_effects.gd — GPUParticles3D builders, one per effect kind.
#
# Blender stays out of particles: it tags stinky/drippy/glow, Godot performs.
# Bake what's solid (moss, hair, scatter); simulate what's alive in the air.
# Builders take a recipe Dictionary (see recipes/feel_recipes.json) and return
# a ready GPUParticles3D. Amount/speed/size/lifetime/color/glow all come from
# the recipe, so the dev panel can retune live by rebuilding or poking fields.
class_name FeelEffects
extends RefCounted

# bounds = tagged mesh's local AABB (empty = spawn at node origin).
# Spawning across the mesh bounds instead of the origin is what stops
# glorpy drips forming a dotted grid at a portal's centre: membrane
# and rim origins both sit mid-door, their bounds cover the piece.
static func build(effect: String, recipe: Dictionary,
		bounds := AABB()) -> GPUParticles3D:
	match effect:
		"haze": return _particles(recipe, Vector3(0, 0.25, 0), 0.35, true, bounds)
		"drip": return _particles(recipe, Vector3(0, -1, 0), 0.05, false, bounds)
		"motes": return _particles(recipe, Vector3(0, 0.35, 0), 0.6, true, bounds)
		"spore": return _particles(recipe, Vector3(0, 0.18, 0), 0.8, true, bounds)
	return null # "none" feels (barky, hard, pokey...) get material only

static func _particles(recipe: Dictionary, dir: Vector3, spread: float,
		soft: bool, bounds := AABB()) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount = maxi(1, int(recipe.get("amount", 16)))
	p.lifetime = float(recipe.get("lifetime", 2.5))
	p.local_coords = false
	var mat := ParticleProcessMaterial.new()
	mat.direction = dir
	mat.spread = spread * 90.0
	mat.initial_velocity_min = float(recipe.get("speed", 0.3)) * 0.6
	mat.initial_velocity_max = float(recipe.get("speed", 0.3)) * 1.4
	# Drips fall; haze/motes/spore drift up against gentle gravity.
	mat.gravity = Vector3(0, -2.2, 0) if dir.y < 0.0 else Vector3(0, 0.05, 0)
	mat.scale_min = 0.7
	mat.scale_max = 1.4
	if bounds.size.length() > 0.0:
		# Spawn across the piece, slightly inside its bounds so drips
		# start on the surface volume, not in empty air beside it.
		mat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
		mat.emission_box_extents = bounds.size * 0.42
		p.position = bounds.get_center()
	var c: Array = recipe.get("color", [1, 1, 1, 1])
	mat.color = Color(c[0], c[1], c[2], c[3])
	p.process_material = mat
	# Soft round sprite quad; glow rides emission so bloom can catch it.
	var quad := QuadMesh.new()
	var s := float(recipe.get("size", 0.04))
	quad.size = Vector2(s, s) * (6.0 if soft and s > 0.1 else 1.0)
	var sm := StandardMaterial3D.new()
	sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	sm.albedo_color = Color(c[0], c[1], c[2], c[3])
	sm.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	# Radial falloff so haze/motes are soft puffs, not green squares.
	var grad := Gradient.new()
	grad.set_color(0, Color(1, 1, 1, 1))
	grad.set_color(1, Color(1, 1, 1, 0))
	var tex := GradientTexture2D.new()
	tex.gradient = grad
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	tex.width = 64
	tex.height = 64
	sm.albedo_texture = tex
	sm.no_depth_test = false
	var glow := float(recipe.get("glow", 0.0))
	if glow > 0.0:
		sm.emission_enabled = true
		sm.emission = Color(c[0], c[1], c[2])
		sm.emission_energy_multiplier = glow
	quad.material = sm
	p.draw_pass_1 = quad
	return p
