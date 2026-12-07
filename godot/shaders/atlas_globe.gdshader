// Explorer maps on the globe (see atlas.gdshaderinc). SphereMesh UV: x grows eastward
// from 0°E, y = 0 at the north pole, as the field images.
shader_type spatial;
render_mode unshaded;

#include "res://shaders/atlas.gdshaderinc"

uniform bool limb = true;

void fragment() {
	float lon = UV.x * 360.0;
	float lat = 90.0 - UV.y * 180.0;
	vec3 c = atlas_colour(lat, lon);
	if (limb && style == 4) {
		// thin atmosphere at the limb, on the day side
		float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
		c += vec3(0.25, 0.45, 0.9) * rim * 0.6;
	}
	ALBEDO = c;
}
