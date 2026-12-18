extends Control
## Walter–Lieth climate chart for the explorer's point view: monthly temperature (red,
## left axis, °C) and precipitation (blue, right axis, mm) on the scale 10 °C = 20 mm, so
## that months where the precipitation curve lies below the temperature curve are arid
## (dotted yellow) and the others humid (blue). Above 100 mm the precipitation scale is
## reduced tenfold and the area filled dark blue, as in Walter & Lieth's charts.
##
## Convention checked against H. Walter (1970), "Ergänzende Betrachtungen zu der im
## Klimadiagramm-Weltatlas verwendeten Klimadarstellung", Erdkunde 24, 145–149, p. 147:
## "ein Maßstab im Verhältnis 10° C = 20 mm" (Gaussen's ratio, assuming the temperature curve
## runs parallel to potential evaporation); "Monate mit über 100 mm Regen als schwarze
## Flächen bei gleichzeitiger Reduktion des Maßstabes auf 1/10"; Abb. 2: dotted = relatively
## arid, hatched = relatively humid, black = perhumid season. (Here: arid yellow, humid light
## blue, perhumid dark blue.)

var t := PackedFloat64Array()
var p := PackedFloat64Array()
var months := PackedStringArray()
var header := ""

const T_MIN := -30.0
const T_MAX := 50.0  # 50 °C ↔ 100 mm; above it the compressed scale
const T_TOP := 60.0  # top of the chart: 60 °C ↔ 300 mm on the compressed scale
const COL_T := Color(0.85, 0.15, 0.12)
const COL_P := Color(0.15, 0.3, 0.85)
const COL_ARID := Color(0.95, 0.8, 0.25, 0.55)
const COL_HUMID := Color(0.35, 0.55, 0.95, 0.35)
const COL_WET := Color(0.1, 0.2, 0.6, 0.75)


func set_data(t_: PackedFloat64Array, p_: PackedFloat64Array, months_: PackedStringArray,
		header_: String) -> void:
	t = t_
	p = p_
	months = months_
	header = header_
	queue_redraw()


## Precipitation as the equivalent temperature on the chart axis: P/2 up to 100 mm, then
## 50 + (P − 100)/20 (one tenth of the scale).
func _peq(mm: float) -> float:
	return mm / 2.0 if mm <= 100.0 else 50.0 + (mm - 100.0) / 20.0


func _y(v: float, top: float, h: float) -> float:
	v = clampf(v, T_MIN, T_TOP)  # very cold months (ice caps) sit on the bottom line
	return top + h * (1.0 - (v - T_MIN) / (T_TOP - T_MIN))


func _draw() -> void:
	var font := get_theme_default_font()
	var fs := 11
	draw_rect(Rect2(Vector2.ZERO, size), Color(1, 1, 1, 0.92))
	if t.size() == 0:
		draw_string(font, Vector2(8, 20), "Click a place on the map", HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0.2, 0.2, 0.2))
		return
	var lines := header.split("\n")
	for i in lines.size():
		draw_string(font, Vector2(8, 14 + 13 * i), lines[i], HORIZONTAL_ALIGNMENT_LEFT, size.x - 16, fs, Color(0.1, 0.1, 0.1))
	var top := 18.0 + 13.0 * lines.size()
	var left := 34.0
	var right := size.x - 36.0
	var h := size.y - top - 22.0
	var n := t.size()
	var dx := (right - left) / n
	var xs := func(i: float) -> float: return left + dx * (i + 0.5)
	# fills, one thin column at a time
	var steps := 4 * n
	for s in steps + 1:
		var f := float(s) / steps * (n - 1)
		var i0 := int(floor(f))
		var i1 := mini(i0 + 1, n - 1)
		var w := f - i0
		var tv := lerpf(t[i0], t[i1], w)
		var pv := lerpf(p[i0], p[i1], w)
		if not (is_finite(tv) and is_finite(pv)):
			continue  # a month the run does not cover
		var x: float = xs.call(f)
		var yt := _y(tv, top, h)
		var yp := _y(minf(pv, 100.0) / 2.0, top, h)
		draw_line(Vector2(x, yt), Vector2(x, yp), COL_ARID if pv / 2.0 < tv else COL_HUMID, dx / 4.0 + 0.5)
		if pv > 100.0:
			draw_line(Vector2(x, _y(50.0, top, h)), Vector2(x, _y(_peq(pv), top, h)), COL_WET, dx / 4.0 + 0.5)
	# axes and grid (10 °C = 20 mm)
	for v in range(-30, 61, 10):
		var y := _y(v, top, h)
		draw_line(Vector2(left, y), Vector2(right, y), Color(0, 0, 0, 0.08 if v != 0 else 0.35), 1.0)
		if v <= 50:
			draw_string(font, Vector2(2, y + 4), "%d" % v, HORIZONTAL_ALIGNMENT_LEFT, -1, fs - 1, COL_T)
		var mm := 2 * v if v <= 50 else 100 + 20 * (v - 50)
		if v >= 0:
			draw_string(font, Vector2(right + 3, y + 4), "%d" % mm, HORIZONTAL_ALIGNMENT_LEFT, -1, fs - 1, COL_P)
	draw_string(font, Vector2(2, top - 3), "°C", HORIZONTAL_ALIGNMENT_LEFT, -1, fs - 1, COL_T)
	draw_string(font, Vector2(right + 3, top - 3), "mm", HORIZONTAL_ALIGNMENT_LEFT, -1, fs - 1, COL_P)
	# curves
	# curves, broken where a month has no data (a run that does not cover it); a lone month
	# is a dot
	for i in n:
		if not (is_finite(t[i]) and is_finite(p[i])):
			continue
		var a := Vector2(xs.call(float(i)), _y(t[i], top, h))
		var b := Vector2(xs.call(float(i)), _y(_peq(p[i]), top, h))
		draw_circle(a, 2.0, COL_T)
		draw_circle(b, 2.0, COL_P)
		if i + 1 < n and is_finite(t[i + 1]) and is_finite(p[i + 1]):
			draw_line(b, Vector2(xs.call(float(i + 1)), _y(_peq(p[i + 1]), top, h)), COL_P, 2.0, true)
			draw_line(a, Vector2(xs.call(float(i + 1)), _y(t[i + 1], top, h)), COL_T, 2.0, true)
	for i in n:
		var label := months[i].substr(0, 1) if i < months.size() else str(i + 1)
		draw_string(font, Vector2(xs.call(float(i)) - 4, size.y - 6), label, HORIZONTAL_ALIGNMENT_LEFT, -1, fs - 1, Color(0.2, 0.2, 0.2))
