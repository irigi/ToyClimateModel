// The drawn detail (INVENTED; view 4 of docs/plans/fine-detail.md) of one hour, drawn once
// into a latitude-longitude texture (explorer.gd `_bake_detail`, a SubViewport with 2-D HDR,
// float channels): cover, rain [mm/day], cloud water [kg m⁻²] or −1, brightness or −1. The
// texel (i, j) of a W × H texture is drawn at its centre, lon = (i + ½) 360 / W − 180,
// lat = 90 − (j + ½) 180 / H; the map shaders sample it (atlas.gdshaderinc `detail_tex`). It
// is drawn in horizontal strips, one per frame: the rectangle drawn covers rows from
// det_strip.x · H, det_strip.y · H high.
shader_type canvas_item;
render_mode blend_disabled;

#include "res://shaders/detail.gdshaderinc"

uniform vec2 det_strip = vec2(0.0, 1.0);

void fragment() {
	vec2 uv = vec2(UV.x, det_strip.x + UV.y * det_strip.y);
	ivec2 size = textureSize(det_cellmap, 0);
	int cell = int(texelFetch(det_cellmap, ivec2(floor(uv * vec2(size))), 0).r + 0.5);
	COLOR = detail_at(90.0 - uv.y * 180.0, uv.x * 360.0 - 180.0, cell);
}
