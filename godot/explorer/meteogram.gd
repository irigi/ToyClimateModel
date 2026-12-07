extends Control
## Meteogram of a point from the run's weather stream (SPEC.md P9, V1): temperature,
## precipitation (rain and snow), sea-level pressure, wind (speed and direction arrows) and
## cloud cover over a few days either side of the time on the map (vertical line).

var d := {}
var header := ""

const COL_T := Color(0.85, 0.15, 0.12)
const COL_P := Color(0.15, 0.35, 0.85)
const COL_S := Color(0.45, 0.75, 0.95)
const COL_PSL := Color(0.25, 0.25, 0.25)
const COL_W := Color(0.1, 0.55, 0.3)


func set_data(d_: Dictionary, header_: String) -> void:
	d = d_
	header = header_
	queue_redraw()


func _range(a: PackedFloat32Array, pad: float, min_span: float) -> Vector2:
	var lo := INF
	var hi := -INF
	for v in a:
		lo = minf(lo, v)
		hi = maxf(hi, v)
	if hi - lo < min_span:
		var m := (hi + lo) / 2.0
		lo = m - min_span / 2.0
		hi = m + min_span / 2.0
	return Vector2(lo - pad, hi + pad)


func _draw() -> void:
	var font := get_theme_default_font()
	var fs := 11
	draw_rect(Rect2(Vector2.ZERO, size), Color(1, 1, 1, 0.92))
	var lines := header.split("\n")
	for i in lines.size():
		draw_string(font, Vector2(8, 14 + 13 * i), lines[i], HORIZONTAL_ALIGNMENT_LEFT, size.x - 16, fs, Color(0.1, 0.1, 0.1))
	if not d.has("days"):
		return
	var days: PackedFloat64Array = d["days"]
	var n := days.size()
	if n < 2:
		return
	var left := 34.0
	var right := size.x - 8.0
	var top := 18.0 + 13.0 * lines.size()
	var panels := 4
	var ph := (size.y - top - 18.0) / panels
	var x0 := days[0]
	var x1 := days[n - 1]
	var xs := func(t: float) -> float: return left + (t - x0) / maxf(x1 - x0, 1e-9) * (right - left)
	# day ticks and the "now" line
	for k in range(int(ceil(x0)), int(floor(x1)) + 1):
		var x: float = xs.call(float(k))
		draw_line(Vector2(x, top), Vector2(x, top + panels * ph), Color(0, 0, 0, 0.08))
		draw_string(font, Vector2(x - 8, size.y - 4), "%d" % k, HORIZONTAL_ALIGNMENT_LEFT, -1, fs - 1, Color(0.3, 0.3, 0.3))
	var now: float = xs.call(days[int(d.get("now", 0))])
	# 1: temperature with cloud cover as grey shading behind it
	var y0 := top
	if d.has("clt"):
		var c: PackedFloat32Array = d["clt"]
		for i in n:
			var x: float = xs.call(days[i])
			draw_line(Vector2(x, y0), Vector2(x, y0 + ph), Color(0.5, 0.5, 0.55, 0.35 * c[i] / 100.0),
					maxf((right - left) / n, 1.0))
	if d.has("t"):
		_curve(d["t"], days, xs, y0, ph, COL_T, "°C", 1.0, 4.0)
	# 2: precipitation bars
	y0 += ph
	if d.has("precip"):
		var p: PackedFloat32Array = d["precip"]
		var s: PackedFloat32Array = d.get("snow", PackedFloat32Array())
		var pmax := 5.0
		for v in p:
			pmax = maxf(pmax, v)
		var bw := maxf((right - left) / n - 1.0, 1.0)
		for i in n:
			var x: float = xs.call(days[i])
			var hp := ph * 0.9 * p[i] / pmax
			draw_rect(Rect2(x - bw / 2, y0 + ph - hp, bw, hp), COL_P)
			if s.size() == n and s[i] > 0.0:
				var hs := ph * 0.9 * minf(s[i], p[i]) / pmax
				draw_rect(Rect2(x - bw / 2, y0 + ph - hs, bw, hs), COL_S)
		draw_string(font, Vector2(2, y0 + 10), "%d" % roundi(pmax), HORIZONTAL_ALIGNMENT_LEFT, -1, fs - 1, COL_P)
		draw_string(font, Vector2(left + 2, y0 + 10), "precipitation mm/day (light: snow)", HORIZONTAL_ALIGNMENT_LEFT, -1, fs - 2, COL_P)
	# 3: sea-level pressure
	y0 += ph
	if d.has("psl"):
		_curve(d["psl"], days, xs, y0, ph, COL_PSL, "hPa", 1.0, 10.0)
	# 4: wind speed with direction arrows (pointing where the wind blows to)
	y0 += ph
	if d.has("wind"):
		_curve(d["wind"], days, xs, y0, ph, COL_W, "m/s", 0.5, 6.0)
		if d.has("dir"):
			var dirs: PackedFloat32Array = d["dir"]
			var step := maxi(n / 12, 1)
			for i in range(0, n, step):
				var x: float = xs.call(days[i])
				var a := deg_to_rad(dirs[i] + 180.0)
				var v := Vector2(sin(a), -cos(a)) * 7.0
				var c := Vector2(x, y0 + ph - 8)
				draw_line(c - v, c + v, COL_W, 1.5)
				draw_circle(c + v, 2.0, COL_W)
	for k in panels + 1:
		draw_line(Vector2(left, top + k * ph), Vector2(right, top + k * ph), Color(0, 0, 0, 0.2))
	draw_line(Vector2(now, top), Vector2(now, top + panels * ph), Color(0.9, 0.5, 0.0, 0.9), 1.5)


func _curve(a: PackedFloat32Array, days: PackedFloat64Array, xs: Callable, y0: float, ph: float,
		col: Color, unit: String, pad: float, min_span: float) -> Vector2:
	var r := _range(a, pad, min_span)
	var pts := PackedVector2Array()
	for i in a.size():
		pts.append(Vector2(xs.call(days[i]), y0 + ph * (1.0 - (a[i] - r.x) / (r.y - r.x))))
	draw_polyline(pts, col, 1.8, true)
	var font := get_theme_default_font()
	draw_string(font, Vector2(2, y0 + 10), "%d" % roundi(r.y), HORIZONTAL_ALIGNMENT_LEFT, -1, 10, col)
	draw_string(font, Vector2(2, y0 + ph - 2), "%d" % roundi(r.x), HORIZONTAL_ALIGNMENT_LEFT, -1, 10, col)
	draw_string(font, Vector2(36, y0 + 10), unit, HORIZONTAL_ALIGNMENT_LEFT, -1, 9, col)
	return r
