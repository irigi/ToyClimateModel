extends Control
## Poleward energy transport by latitude (SPEC.md P9, V1): total (from the net radiation at
## the top of the atmosphere), ocean (implied by the net surface energy flux) and
## atmosphere (the difference), in PW, northward positive; annual mean of a saved run.

var lat := PackedFloat64Array()
var total := PackedFloat64Array()
var atmos := PackedFloat64Array()
var ocean := PackedFloat64Array()

const COLS := [Color(0.1, 0.1, 0.1), Color(0.8, 0.25, 0.15), Color(0.15, 0.35, 0.8)]
const NAMES := ["total", "atmosphere", "ocean"]


func set_data(d: Dictionary) -> void:
	lat = d.get("lat", PackedFloat64Array())
	total = d.get("total", PackedFloat64Array())
	atmos = d.get("atmosphere", PackedFloat64Array())
	ocean = d.get("ocean", PackedFloat64Array())
	queue_redraw()


func _draw() -> void:
	var font := get_theme_default_font()
	var fs := 11
	draw_rect(Rect2(Vector2.ZERO, size), Color(1, 1, 1, 0.92))
	var title := "Northward heat transport (PW), annual mean"
	if ocean.size() == 0 and lat.size() > 0:
		title += " (total only)"
	draw_string(font, Vector2(8, 14), title,
			HORIZONTAL_ALIGNMENT_LEFT, size.x - 16, fs, Color(0.1, 0.1, 0.1))
	if lat.size() < 2:
		return
	var vmax := 1.0
	for a in [total, atmos, ocean]:
		for v in a:
			vmax = maxf(vmax, absf(v))
	vmax = ceilf(vmax)
	var left := 28.0
	var right := size.x - 8.0
	var top := 22.0
	var bottom := size.y - 30.0
	var xs := func(la: float) -> float: return left + (la + 90.0) / 180.0 * (right - left)
	var ys := func(v: float) -> float: return top + (1.0 - (v + vmax) / (2.0 * vmax)) * (bottom - top)
	for v in range(-int(vmax), int(vmax) + 1):
		var y: float = ys.call(float(v))
		draw_line(Vector2(left, y), Vector2(right, y), Color(0, 0, 0, 0.35 if v == 0 else 0.08))
		draw_string(font, Vector2(2, y + 4), "%d" % v, HORIZONTAL_ALIGNMENT_LEFT, -1, fs - 1, Color(0.3, 0.3, 0.3))
	for la in [-60, -30, 0, 30, 60]:
		var x: float = xs.call(float(la))
		draw_line(Vector2(x, top), Vector2(x, bottom), Color(0, 0, 0, 0.08))
		draw_string(font, Vector2(x - 10, bottom + 12), "%d°" % la, HORIZONTAL_ALIGNMENT_LEFT, -1, fs - 1, Color(0.3, 0.3, 0.3))
	var series := [total, atmos, ocean]
	for k in 3:
		if series[k].size() != lat.size():
			continue
		var pts := PackedVector2Array()
		for i in lat.size():
			pts.append(Vector2(xs.call(lat[i]), ys.call(series[k][i])))
		draw_polyline(pts, COLS[k], 2.0, true)
		draw_string(font, Vector2(left + 4 + 80 * k, size.y - 4), NAMES[k], HORIZONTAL_ALIGNMENT_LEFT, -1, fs - 1, COLS[k])
