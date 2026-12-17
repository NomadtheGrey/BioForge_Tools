// pulse_baked.gdshader — baked-texture variant of pulse.gdshader.
//
// Channel contract (export_iris_baked_glb.py owns the packing):
//   UV        = bake UVs -> base/emissive/roughness/normal textures
//               (Blender procedural recipe baked to images, embedded
//               in the GLB; Godot cannot read Blender node recipes)
//   UV2.x     = pulse_phase (0 trunk -> 1 twig, by branch depth)
//   UV2.y     = vein glow intensity (export stores 1-glow, V-flip)
// Surge travels trunk -> twig. Pulse by depth, never height.
// Pieces without vein attributes (rim/tendon) set use_pulse=false
// and their emissive texture glows steady instead.
shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx, cull_disabled;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap;
uniform sampler2D emissive_tex : source_color, filter_linear_mipmap;
uniform sampler2D roughness_tex : filter_linear_mipmap;
uniform sampler2D normal_tex : filter_linear_mipmap;
uniform vec4 tint : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform float pulse_speed : hint_range(0.0, 3.0) = 0.35;
uniform float pulse_width : hint_range(0.02, 0.6) = 0.16;
uniform float glow_strength : hint_range(0.0, 4.0) = 1.6;
uniform bool use_pulse = true;

varying float phase;
varying float vein_glow;

void vertex() {
	phase = UV2.x;
	vein_glow = UV2.y;
}

void fragment() {
	ALBEDO = tint.rgb * texture(albedo_tex, UV).rgb;
	ROUGHNESS = texture(roughness_tex, UV).g;
	NORMAL_MAP = texture(normal_tex, UV).rgb;
	NORMAL_MAP_DEPTH = 1.0;
	float surge = 0.35; // steady floor so veins never go fully dark
	if (use_pulse) {
		float wave = fract(TIME * pulse_speed);
		float d = abs(fract(phase - wave + 0.5) - 0.5);
		surge += smoothstep(pulse_width, 0.0, d);
	} else {
		surge = 0.6;
	}
	EMISSION = texture(emissive_tex, UV).rgb * surge * glow_strength;
}
