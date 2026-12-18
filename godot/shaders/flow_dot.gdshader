// The drawing of one wind or ocean-drift particle (flow_particles.gdshader): a capsule over
// the way the particle moved this frame, round ends of the dot's width, with a Gaussian
// profile (1/e² at the edge), premultiplied. Stamps of successive frames join without
// gaps or steps; the canvas fades them into a trail.
shader_type canvas_item;
render_mode blend_premul_alpha;

// what the canvas keeps of a frame's drawing at the next frame (flow_layer.gd): the capsule
// fades from that at its tail to 1 at its head, so that frames join without steps
uniform float keep = 1.0;

varying float cap;

void vertex() {
	// the cap's share of the length, from the particle (flow_particles.gdshader, CUSTOM.x)
	cap = clamp(fract(INSTANCE_CUSTOM.x) / 0.999, 1e-3, 0.5);
}

void fragment() {
	float ex = max(0.0, max(cap - UV.x, UV.x - (1.0 - cap))) / cap;
	float ey = (UV.y - 0.5) * 2.0;
	float r2 = ex * ex + ey * ey;
	float a = r2 < 1.0 ? exp(-2.0 * r2) : 0.0;
	COLOR = COLOR * a * mix(keep, 1.0, clamp(UV.x, 0.0, 1.0));
}
