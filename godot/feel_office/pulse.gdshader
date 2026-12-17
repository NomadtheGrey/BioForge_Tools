// pulse.gdshader — vein pulse by branch depth, Godot side.
//
// Blender growth library bakes vein attributes: Col (dark rim / green core),
// vein_glow, vein_mask, pulse_phase (0 at trunk, 1 at twig tip, by depth +
// Strahler order + distance). On GLB export bake pulse_phase into vertex
// COLOR alpha and vein colour into COLOR rgb (bake pass owns that mapping).
// The surge then travels trunk -> twig: a vertex lights when the travelling
// wavefront reaches its phase. Pulse by depth, never by height (Adam's pin).
shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx;

uniform vec4 base_color : source_color = vec4(0.35, 0.25, 0.18, 1.0);
uniform vec4 vein_color : source_color = vec4(0.3, 1.0, 0.4, 1.0);
uniform float pulse_speed : hint_range(0.0, 3.0) = 0.7;
uniform float pulse_width : hint_range(0.02, 0.6) = 0.18;
uniform float glow_strength : hint_range(0.0, 4.0) = 1.6;
uniform float roughness : hint_range(0.0, 1.0) = 0.55;

varying float phase;
varying vec3 vein_rgb;

void vertex() {
	phase = COLOR.a;      // pulse_phase baked into alpha
	vein_rgb = COLOR.rgb; // vein colour; near-black where no vein
}

void fragment() {
	float wave = fract(TIME * pulse_speed);
	// Distance on the phase circle, so the surge wraps trunk-ward cleanly.
	float d = abs(fract(phase - wave + 0.5) - 0.5);
	float surge = smoothstep(pulse_width, 0.0, d);
	float vein = clamp(length(vein_rgb), 0.0, 1.0);
	ALBEDO = mix(base_color.rgb, vein_rgb, vein);
	EMISSION = vein_color.rgb * vein * surge * glow_strength;
	ROUGHNESS = roughness;
}
