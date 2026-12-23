extends RefCounted
## Smooth playback at "Now" of a saved run (owner, 2026-12-17, PR B). A light step: while it
## plays, only textures, the time label, the caption's note and the pressure marks change; no
## refresh. The hours are prepared ahead in the background (ClimateArchive.play_*, ruling 5).
## Between two saved hours the picture is interpolated (ruling 6): the next hour's textures
## and the fraction of the way to it go to the shaders; the wind particles move with the
## interpolated flow and are never restarted; drawn detail is drawn at times between the hours
## with the cells' numbers interpolated and the pattern at its own time, and faded from one
## drawing to the next. If preparation falls behind, the play slows down smoothly. A paused
## picture is always a saved hour, drawn by the explorer's own refresh.

## Saved steps per second: slow, normal, fast.
const SPEEDS := [2.0, 8.0, 24.0]
const SPEED_NAMES := ["Slow", "Normal", "Fast"]
## Hours prepared ahead at most (fewer if the RAM limit is reached first).
const AHEAD := 240
## Seconds of play kept prepared ahead at the asked speed; below that the play slows down.
const LEAD_S := 2.0
## Time constant of the play's changes of speed [s]: it never jerks.
const SMOOTH_S := 0.8
const BETWEEN := "Playing: between saved hours the picture is interpolated."
const BETWEEN_DRAWN := "Playing: between saved hours the drawing has the pattern at its own time and the cells' numbers interpolated, faded from one drawing to the next."
const PARTICLES := "The particles move %s× as fast as the wind would carry the air at this play speed."

var ex
var kind := ""
var speed := 1
var threads := 0
var ram_mb := 2048
## The two saved hours the play is between, and the fraction of the way from a to b.
var a := -1
var b := -1
var f := 0.0
## Play position in steps since the start (base: at hour a); the play speed [steps/s].
var base := 0.0
var rate := 0.0
var have_pair := false
## Pairs of textures per uniform; `cur` is the slot of hour a.
var slots := {}
var cur := 0
var hour := [{}, {}]
var step_s := 3600.0
var label := ""
var note := ""
var finishing := false
## Drawn detail: the drawings shown (prev faded into cur by position), the one waiting.
var det := false
var det_prev_vp: SubViewport = null
var next_vp: SubViewport = null
var t_prev := 0.0
var t_cur := 0.0
var t_next := -1.0
var next_ready := false
var bake_wall := 0.5
var bake_t0 := 0
## The saved hour a pause waits for (drawn detail), else −1.
var stopping := -1
## Drawn detail: the play waits until the hour it starts from is drawn and shown.
var waiting_shown := false
## The day in the caption (it follows the play).
var cap_period := ""
## The pause's drawing: whether it has cloud water, the droplet radius.
var stop_info := {}
## A drawing of the playback (not a saved hour) has been shown: a refresh must draw again.
var det_shown_play := false
## Which optional textures each slot has (isobars, clouds).
var present := {}


func _init(ex_) -> void:
	ex = ex_
	var args: Dictionary = ex.host.args if "args" in ex.host else {}
	threads = int(args.get("play-threads", 0))
	ram_mb = int(args.get("play-ram", 2048))


## The read-ahead kind of the map shown, "" if it does not play this way (climate scales,
## anomalies, Expert mode, ocean drift, the alternative product).
func kind_for() -> String:
	if ex.archive == null or ex.scale != 3 or ex.expert_raw or ex.anomaly or ex.alt:
		return ""
	var d: Dictionary = ex.defs[ex.map_id]
	if ex._detail_on():
		return "detail:planet" if d["style"] == "planet" else "detail"
	match d["style"]:
		"winds":
			# the drawn view with storms on: the storms in the winds and isobars
			return "winds:" + ex.wind_level + (":storms" if ex._storms_on() else "")
		"planet":
			return "planet"
		"classes":
			return "field:" + d["product"]
	return ""


func start() -> bool:
	kind = kind_for()
	if kind == "" or not ex.archive.play_start(kind, threads, ram_mb):
		kind = ""
		return false
	det = kind.begins_with("detail")
	a = ex.index
	b = _after(a)
	f = 0.0
	base = 0.0
	rate = 0.0
	have_pair = false
	stopping = -1
	cap_period = ex.period_label()
	waiting_shown = det and not (ex.detail_shown and ex.det_baked_index == a)
	if not waiting_shown:
		ex.det_waiting = -1
	if det:
		ex._ensure_bake_vps(3)
		det_prev_vp = null
		next_vp = null
		t_prev = 0.0
		t_cur = 0.0
		t_next = -1.0
		next_ready = false
	return true


## The next index after `i` the read-ahead has not found empty.
func _after(i: int) -> int:
	var n: int = ex._scale_count(3)
	var j := posmod(i + 1, n)
	for k in n:
		if ex.archive.play_state(j) != 0:
			break
		j = posmod(j + 1, n)
	return j


func process(dt: float) -> void:
	if kind == "":
		return
	var arc = ex.archive
	if stopping >= 0:
		return
	arc.play_want(a, AHEAD)
	if waiting_shown:
		# the hour to start from, drawn by the read-ahead (or the explorer), shown exactly as
		# when paused
		if ex.detail_shown and ex.det_baked_index == a and ex.bake_strip < 0:
			waiting_shown = false
			ex.det_waiting = -1
		elif ex.det_waiting < 0 and arc.detail_request(a) == 2 and ex.bake_strip < 0:
			finishing = true
			ex.refresh()
			finishing = false
		_show_time(SPEEDS[speed])
		return
	if not have_pair:
		if arc.play_state(a) == 0:
			# this hour cannot be prepared: play on as before (step and refresh)
			ex._status(arc.play_why(a))
			ex.play_failed = true
			abort()
			release()
			return
		if arc.play_state(b) == 0:
			# the hour after it cannot be: the next one that can
			b = _after(a)
		if arc.play_state(a) == 2 and arc.play_state(b) == 2:
			_load(a, cur)
			_load(b, 1 - cur)
			have_pair = true
	var want: float = SPEEDS[speed]
	var limit := float(arc.play_ready_ahead(a)) if have_pair else 0.0
	# the speed eases towards what the hours prepared ahead allow (LEAD_S of play)
	var buffered := maxf(limit - f, 0.0) / want
	var target := want * clampf(buffered / LEAD_S, 0.0, 1.0)
	if det:
		# drawn detail is shown no further than its latest drawing; the drawings are made a
		# bake's time ahead at the wanted speed (_det_tick), and if they still fall behind the
		# speed eases down to what they keep up with (bake_lead: hours drawn ahead)
		var drawn_to := (t_next if next_ready else t_cur) - base
		limit = minf(limit, drawn_to)
		var bake_lead := maxf(drawn_to - f, 0.0) / maxf(bake_wall, 0.05)
		target = minf(target, maxf(bake_lead, 0.0))
	rate += (target - rate) * minf(dt / SMOOTH_S, 1.0)
	f = minf(f + rate * dt, maxf(limit, f))
	while have_pair and f >= 1.0:
		var c := _after(b)
		if arc.play_state(c) != 2:
			f = 1.0
			break
		a = b
		b = c
		f -= 1.0
		base += 1.0
		cur = 1 - cur
		_load(b, 1 - cur)
	if have_pair:
		_apply()
	if det:
		_det_tick()
	_show_time(want)


## Hour `i` into texture slot `s`.
func _load(i: int, s: int) -> void:
	var r: Dictionary = ex.archive.play_get(i)
	var info := {"sun": ex.archive.get_sun(3, i), "centres": r.get("centres", PackedFloat64Array())}
	hour[s] = info
	match kind.get_slice(":", 0):
		"winds":
			_up("flow", r.get("image"), s)
			_up("iso", r.get("iso"), s)
		"planet":
			_up("surface", r.get("surface"), s)
			_up("clouds", r.get("clouds"), s)
		"field":
			_up("field", r.get("image"), s)
		"detail":
			_up("surface", r.get("surface"), s)
	var days: Array = ex.info.snapshot_days
	if a >= 0 and b >= 0 and a < days.size() and b < days.size() and days[b] > days[a]:
		step_s = (days[b] - days[a]) * 86400.0


func _up(name: String, img, s: int) -> void:
	if not present.has(name):
		present[name] = [false, false]
	present[name][s] = img != null
	if img == null:
		return
	var pair: Array = slots.get(name, [])
	if pair.is_empty():
		pair = [ImageTexture.create_from_image(img), ImageTexture.create_from_image(img)]
		slots[name] = pair
	elif Vector2i(pair[s].get_size()) != img.get_size() or pair[s].get_format() != img.get_format():
		pair[s] = ImageTexture.create_from_image(img)
	else:
		pair[s].update(img)


## Bind the pair of textures `name`; an optional one (`flag`: has_iso, has_clouds) shows only
## where hour a has it, held (not mixed) if hour b lacks it.
func _pair(name: String, uniform: String, nxt: String, flag := "") -> void:
	var p: Array = present.get(name, [false, false])
	if not slots.has(name) or not p[cur]:
		if flag != "":
			ex._set_param(flag, false)
		return
	ex._set_param(uniform, slots[name][cur])
	ex._set_param(nxt, slots[name][1 - cur] if p[1 - cur] else slots[name][cur])
	if flag != "":
		ex._set_param(flag, true)


func _apply() -> void:
	var k := kind.get_slice(":", 0)
	var lv: Array = ex.WIND_LEVELS.get(ex.wind_level, [0, 0, 3.0])
	match k:
		"winds":
			# tied to the play: at normal speed as fast as when paused
			ex.flow.set_pair(slots["flow"][cur], slots["flow"][1 - cur], f, lv[2] * rate / SPEEDS[1])
			_pair("iso", "iso_field", "iso_next", "has_iso")
		"planet":
			_pair("surface", "surface", "surface_next")
			_pair("clouds", "clouds", "clouds_next", "has_clouds")
		"field":
			_pair("field", "field", "field_next")
		"detail":
			_pair("surface", "surface", "surface_next")
	ex._set_param("play_mix", f)
	if (k == "planet" or kind == "detail:planet") and ex.star == null:
		var sa: Vector2 = hour[cur]["sun"]
		var sb: Vector2 = hour[1 - cur]["sun"]
		ex._set_param("sun_declination", lerpf(sa.x, sb.x, f))
		ex._set_param("sun_lon", sa.y + f * wrapf(sb.y - sa.y, -180.0, 180.0))
	# the marks move or fade from hour a to hour b with the mix (explorer.gd `fade_marks`)
	var ca: PackedFloat64Array = hour[cur]["centres"]
	var cb: PackedFloat64Array = hour[1 - cur]["centres"]
	if ca != ex.centres or cb != ex.centres_next or absf(f - ex.centres_mix) > 0.005:
		ex.centres = ca
		ex.centres_next = cb
		ex.centres_mix = f
		ex.ui.marks.queue_redraw()
	var n := BETWEEN_DRAWN if det else BETWEEN
	if k == "winds":
		var px_per_m := 1440.0 / (TAU * float(ex.info.get("radius", 6.371e6)))
		n += " " + PARTICLES % ("%.1f" % (lv[2] * ex.flow.speed_zoom / (SPEEDS[1] * step_s * px_per_m)))
	if n != note:
		note = n
		ex.play_note = n
		ex._set_caption()


func _show_time(want: float) -> void:
	var days: Array = ex.info.snapshot_days
	if a < 0 or a >= days.size() or b >= days.size():
		return
	var day: float = lerpf(days[a], days[b], f) if days[b] > days[a] else days[a]
	var s := "day %.2f" % day
	if waiting_shown:
		s += " · drawing the first hour"
	elif f > 0.0 and f < 1.0:
		s += " (between saved hours: interpolated)"
	var ahead: int = ex.archive.play_ready_ahead(a)
	if rate < 0.95 * want:
		s += " · slowed: %d hour%s prepared ahead" % [ahead, "" if ahead == 1 else "s"]
	else:
		s += " · %d hour%s prepared ahead" % [ahead, "" if ahead == 1 else "s"]
	if s != label:
		label = s
		ex.ui.period.text = s
		ex.ui.slider.set_value_no_signal(a)
	if ex.index != a:
		ex.index = a
		var p: String = ex.period_label()
		if cap_period != "" and p != cap_period:
			ex.caption_head = ex.caption_head.replace(cap_period, p)
			ex._set_caption()
		cap_period = p


## ---------------------------------------------------------------- drawn detail

func _det_tick() -> void:
	var arc = ex.archive
	var pos := base + f
	if next_ready and pos >= t_cur:
		_rotate()
	if det_prev_vp != null and t_cur > t_prev:
		ex._set_param("det_fade", clampf((pos - t_prev) / (t_cur - t_prev), 0.0, 1.0))
	if t_next >= 0.0 or ex.bake_strip >= 0 or not have_pair:
		return
	# the next drawing: a bake's time ahead of the play at the wanted speed (so successive
	# drawings are that far apart and faded into each other), over as many saved hours as are
	# prepared; at least as far as the play has come
	var want: float = SPEEDS[speed]
	var t := maxf(t_cur, base + f) + maxf(want * bake_wall * 1.5, 0.02)
	var i0 := a
	var i1 := b
	var hb := base
	while t - hb >= 1.0:
		var c := _after(i1)
		if arc.play_state(c) != 2:
			# not past the last prepared hour
			t = hb + 1.0
			break
		i0 = i1
		i1 = c
		hb += 1.0
	var k := clampf(t - hb, 0.0, 1.0)
	if t <= t_cur:
		return
	var r: Dictionary = arc.play_detail_between(i0, i1, k)
	if r.has("cells0") and ex._bake_dict(r, {"play": true}):
		t_next = t
		bake_t0 = Time.get_ticks_msec()


## The drawing begun by _det_tick (or for a pause) is in `vp`.
func baked(vp: SubViewport) -> void:
	next_vp = vp
	next_ready = true
	bake_wall = lerpf(bake_wall, (Time.get_ticks_msec() - bake_t0) / 1000.0, 0.3)
	if stopping >= 0:
		_shown(vp)
		# the saved hour's own drawing is shown now
		det_shown_play = false
		det_prev_vp = null
		ex._set_param("det_fade", 1.0)
		ex.det_baked = ex._det_key(stopping)
		ex.det_baked_index = stopping
		ex.det_water = stop_info["water"]
		ex.det_r_liquid = stop_info["r_liquid"]
		_finish(stopping)


func _shown(vp: SubViewport) -> void:
	ex.bake_vp = vp
	ex._set_param("det_tex", vp.get_texture())


func _rotate() -> void:
	det_shown_play = true
	det_prev_vp = ex.bake_vp
	ex._set_param("det_prev", det_prev_vp.get_texture())
	_shown(next_vp)
	t_prev = t_cur
	t_cur = t_next
	t_next = -1.0
	next_ready = false


## ---------------------------------------------------------------- pause

## Pause on the nearest saved hour. With drawn detail, that hour is drawn first (its own
## cells and pattern, exactly as when it is shown paused); the play stands still meanwhile.
func stop() -> void:
	if kind == "" or stopping >= 0:
		return
	var h := a if f < 0.5 or not have_pair else b
	if det and have_pair and ex.archive.play_state(h) == 2:
		var r: Dictionary = ex.archive.play_detail_between(h, h, 0.0)
		ex.bake_strip = -1
		t_next = -1.0
		next_ready = false
		if r.has("cells0") and ex._bake_dict(r, {"play": true}):
			stop_info = {"water": r["has_water"], "r_liquid": r["r_liquid"]}
			stopping = h
			bake_t0 = Time.get_ticks_msec()
			return
	_finish(h)


func _finish(h: int) -> void:
	_reset()
	ex.index = h
	finishing = true
	ex.refresh()
	finishing = false
	release()


## Free the read-ahead (its RAM and its queued hours); after the refresh of a pause, which may
## take its drawn hour over.
func release() -> void:
	if ex.archive != null:
		ex.archive.play_stop()


## Leave the light step (the explorer's refresh takes over, at the index it was given: the play
## keeps ex.index at hour a, a slider or step key may have moved it).
func abort() -> void:
	if kind == "":
		return
	_reset()


func _reset() -> void:
	kind = ""
	stopping = -1
	have_pair = false
	f = 0.0
	ex._set_param("play_mix", 0.0)
	ex._set_param("det_fade", 1.0)
	ex.flow.end_pair()
	det_prev_vp = null
	next_ready = false
	t_next = -1.0
	note = ""
	label = ""
	ex.play_note = ""
	present = {}
	if det_shown_play:
		ex.det_baked = ""
		ex.det_baked_index = -1
		det_shown_play = false
