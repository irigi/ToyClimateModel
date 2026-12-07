// Explorer maps on a flat map (see atlas.gdshaderinc), equirectangular or Mollweide
// (equal-area), centred on `center_lon`.
shader_type canvas_item;

#include "res://shaders/atlas.gdshaderinc"

uniform int projection = 0; // 0 equirectangular, 1 Mollweide
uniform float center_lon = 0.0;
uniform vec4 background : source_color = vec4(0.06, 0.06, 0.08, 1.0);

void fragment() {
	float lat;
	float lon;
	bool outside = false;
	if (projection == 1) {
		// the rect is 2:1; Mollweide x ∈ [−2√2, 2√2], y ∈ [−√2, √2]
		float x = (UV.x - 0.5) * 4.0 * 1.41421356;
		float y = (0.5 - UV.y) * 2.0 * 1.41421356;
		outside = x * x / 8.0 + y * y / 2.0 > 1.0;
		float th = asin(clamp(y / 1.41421356, -1.0, 1.0));
		lat = asin(clamp((2.0 * th + sin(2.0 * th)) / 3.14159265, -1.0, 1.0)) / DEG;
		lon = 180.0 * x / (2.0 * 1.41421356 * max(cos(th), 1e-6));
	} else {
		lat = 90.0 - UV.y * 180.0;
		lon = (UV.x - 0.5) * 360.0;
	}
	COLOR = outside ? background : vec4(atlas_colour(lat, lon + center_lon), 1.0);
}
