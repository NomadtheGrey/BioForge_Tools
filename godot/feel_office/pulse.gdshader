// pulse.gdshader — vein pulse by branch depth, Godot side.
//
// Channel contract (export/bake pass owns the packing):
//   COLOR.rgb = baked surface colour (bark gradient, petal tint,
//               vein dark-rim/green-core already mixed in by Blender)
//   UV.x      = pulse_phase (0 trunk -> 1 twig tip, by branch depth)
//   UV.y      = vein glow intensity (0 no vein -> 1 core; export pass
//               stores 1-glow because Godot flips glTF V on import)
// The old packing (vein_glow in COLOR.rgb, pulse_phase in COLOR.a)
// overwrote the bark gradient and the skin read flat chocolate-brown;
// UV is a Godot-readable channel that leaves COLOR alone. The surge
// travels trunk -> twig: a vertex lights when the travelling wavefront
// reaches its phase. Pulse by depth, never by height (Adam's pin).
shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx;

uniform vec4 base_color : source_color = vec4(1.0, 1.0, 1.0, 1.0); // tint over COLOR
uniform vec4 vein_color : source_color = vec4(0.3, 1.0, 0.4, 1.0);
uniform float pulse_speed : hint_range(0.0, 3.0) = 0.7;
uniform float pulse_width : hint_range(0.02, 0.6) = 0.18;
uniform float glow_strength : hint_range(0.0, 4.0) = 1.6;
uniform float roughness : hint_range(0.0, 1.0) = 0.55;

varying float phase;
varying float vein_glow;
varying vec3 baked_rgb;

void vertex() {
	phase = UV.x;          // pulse_phase packed into UV.x at export
	vein_glow = UV.y;      // vein glow intensity packed into UV.y
	baked_rgb = COLOR.rgb; // bark/petal/vein colour, preserved
}

void fragment() {
	float wave = fract(TIME * pulse_speed);
	// Distance on the phase circle, so the surge wraps trunk-ward cleanly.
	float d = abs(fract(phase - wave + 0.5) - 0.5);
	float surge = smoothstep(pulse_width, 0.0, d);
	ALBEDO = base_color.rgb * baked_rgb;
	EMISSION = vein_color.rgb * vein_glow * surge * glow_strength;
	ROUGHNESS = roughness;
}
