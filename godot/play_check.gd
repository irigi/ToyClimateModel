extends RefCounted
## Frame times during playback (owner, 2026-12-17, PR B step 2): for each of winds, the live
## planet (smooth), drawn clouds and drawn rain, play "Now" for `--seconds` (default 20) from
## `--index` and record every frame's time. Prints the median, the 99th percentile and the
## longest frame, the hours played per second and, with `--skip=<s>`, the same after the
## first s seconds (preparation). Needs `--run-dir` and a display (not headless). Frame times
## are measured, not judged. After each case the play is paused and the window compared, pixel
## for pixel, with the same saved hour shown afresh (particles hidden in both): a paused picture
## must be the saved hour itself; exit code 1 if it is not (`--no-pause-check` skips it).
##
## `--play-cases=winds,planet,clouds,rain` picks the cases; `--play-csv=<path>` writes every
## frame (case, t [s], frame [ms], index); `--play-shot=<dir>` saves the window while each case
## plays (play_<case>.png), just before it pauses.
##
## `--disk-check` (owner, 2026-12-18, ruling 2) instead: drawn clouds played from `--index`
## twice, the run's disk cache of drawn hours removed before the first viewing (`--seconds`,
## default 60) and the run opened again before the second (`--seconds2`, default 15): the time
## until the play moves and the hours per second of each; then the paused hour checked against a
## fresh drawing, bit for bit (CPU), and pixel for pixel as above. Exit code 1 on a failure.

const CASES := {
	"winds": ["winds", false],
	"planet": ["planet", false],
	"clouds": ["clouds", true],
	"rain": ["rainfall", true],
}

var host: Node


func _init(host_: Node) -> void:
	host = host_


func _frames(n: int) -> void:
	for i in n:
		await host.get_tree().process_frame


static func _pct(sorted: Array, q: float) -> float:
	if sorted.is_empty():
		return 0.0
	return sorted[clampi(int(ceil(q * sorted.size())) - 1, 0, sorted.size() - 1)]


func _stats(ms: Array) -> String:
	var s := ms.duplicate()
	s.sort()
	return "median %.1f ms, 99th percentile %.1f ms, longest %.1f ms (%d frames)" % [
			_pct(s, 0.5), _pct(s, 0.99), s.back() if not s.is_empty() else 0.0, s.size()]


func run() -> int:
	var ex = host.explorer
	if ex.archive == null:
		print("toyclim play-check: needs --run-dir")
		return 1
	var secs := float(host.args.get("seconds", 20.0))
	var skip := float(host.args.get("skip", 0.0))
	var start := int(host.args.get("index", 0))
	var names: PackedStringArray = str(host.args.get("play-cases", "winds,planet,clouds,rain")).split(",")
	var csv: FileAccess = null
	if host.args.has("play-csv"):
		csv = FileAccess.open(host.args["play-csv"], FileAccess.WRITE)
		csv.store_line("case,t_s,frame_ms,index")
	var bad := 0
	print("toyclim play-check: %s, %s, window %s, %.0f s per case from Now step %d" % [
			RenderingServer.get_video_adapter_name(), RenderingServer.get_video_adapter_vendor(),
			host.get_window().size, secs, start])
	if host.args.has("play-profile"):
		_profile(ex, start)
	if host.args.has("idle-check"):
		return await _idle_check(ex, start, float(host.args.get("seconds", 60.0)))
	if host.args.has("disk-check"):
		return await _disk_check(ex, start, float(host.args.get("seconds", 60.0)),
				float(host.args.get("seconds2", 15.0)))
	for name in names:
		if not CASES.has(name):
			print("toyclim play-check: unknown case %s" % name)
			continue
		var c: Array = CASES[name]
		if ex.playing:
			ex._toggle_play()
		ex.select_map(c[0])
		if ex.map_id != c[0]:
			print("toyclim play-check: %s: not available in this run" % name)
			continue
		ex.scale = 3
		ex.index = start
		if ex.DETAIL_MAPS.has(c[0]):
			ex.drawn[c[0]] = c[1]
		ex.refresh()
		await _frames(30)
		var i0: int = ex.index
		var steps := 0
		var last: int = ex.index
		ex._toggle_play()
		var ms := []
		var late := []
		var t0 := Time.get_ticks_usec()
		var prev := t0
		while true:
			await _frames(1)
			var now := Time.get_ticks_usec()
			var f := (now - prev) / 1000.0
			prev = now
			var t := (now - t0) / 1e6
			if t > secs:
				break
			ms.append(f)
			if t >= skip:
				late.append(f)
			if ex.index != last:
				steps += 1
				last = ex.index
			if csv != null:
				csv.store_line("%s,%.4f,%.3f,%d" % [name, t, f, ex.index])
		if host.args.has("play-shot"):
			var img := host.get_viewport().get_texture().get_image()
			img.save_png("%s/play_%s.png" % [host.args["play-shot"], name])
		var p = ex.play
		var mem: Vector3 = ex.archive.play_memory()
		print("toyclim play-check: %-7s read-ahead %s: hours %d-%d at %.2f, %d ready ahead, %.0f of %.0f MB, %d threads; states %d %d %s" % [
				name, p.kind if p.kind != "" else "(off%s)" % (", failed" if ex.play_failed else ""), p.a, p.b, p.f,
				ex.archive.play_ready_ahead(p.a), mem.x, mem.y, mem.z, ex.archive.play_state(p.a),
				ex.archive.play_state(p.b), ex.archive.play_why(p.a)])
		ex._toggle_play()
		if not host.args.has("no-pause-check"):
			bad += await _pause_check(ex, name)
		print("toyclim play-check: %-7s %s; %d steps in %.0f s (%.1f hours/s; from %d to %d)" % [
				name, _stats(ms), steps, secs, steps / secs, i0, ex.index])
		if skip > 0.0:
			print("toyclim play-check: %-7s after the first %.0f s: %s" % [name, skip, _stats(late)])
	return bad


func _ms(t0: int) -> float:
	return (Time.get_ticks_usec() - t0) / 1000.0


## What one step at "Now" spends, per call (`--play-profile`), at the steps after `start`.
func _profile(ex, start: int) -> void:
	var a = ex.archive
	for k in 3:
		var i := start + 1 + k
		var t := Time.get_ticks_usec()
		a.get_wind("surface", 3, i, false)
		var w := _ms(t)
		t = Time.get_ticks_usec()
		a.get_pressure(3, i, false)
		var pr := _ms(t)
		t = Time.get_ticks_usec()
		a.get_surface(3, i)
		var su := _ms(t)
		t = Time.get_ticks_usec()
		a.get_product("clouds", 3, i, false, 0)
		var cl := _ms(t)
		t = Time.get_ticks_usec()
		a.get_product("cloud_brightness", 3, i, false, 0)
		var cb := _ms(t)
		t = Time.get_ticks_usec()
		a.get_product("rainfall", 3, i, false, 0)
		var ra := _ms(t)
		print("toyclim play-check: profile step %d: wind %.1f, pressure %.1f, surface %.1f, clouds %.1f, cloud brightness %.1f, rain %.1f ms" % [i, w, pr, su, cl, cb, ra])
	for m in ["winds", "planet"]:
		ex.select_map(m)
		ex.scale = 3
		for k in 3:
			ex.index = start + 10 + k
			var t := Time.get_ticks_usec()
			ex.refresh()
			print("toyclim play-check: profile refresh of %s at step %d: %.1f ms" % [m, ex.index, _ms(t)])


## Wait (at most a minute) until the pause has settled on a saved hour.
func _settled(ex) -> bool:
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < 60000:
		await _frames(1)
		var det: bool = ex._detail_on()
		if ex.play.kind == "" and ex.bake_strip < 0 and (not det or (ex.detail_shown and ex.det_baked_index == ex.index)):
			await _frames(4)
			return true
	return false


func _grab(ex) -> Image:
	ex._set_param("has_particles", false)
	await _frames(3)
	return host.get_viewport().get_texture().get_image()


## The paused picture against the same hour shown afresh (its drawing baked again by the
## explorer's own path, its textures uploaded again by refresh).
func _pause_check(ex, name: String) -> int:
	if not await _settled(ex):
		print("toyclim play-check: %-7s pause: did not settle on a saved hour  FAILED" % name)
		return 1
	var h: int = ex.index
	var a: Image = await _grab(ex)
	ex.det_baked = ""
	ex.refresh()
	if not await _settled(ex):
		print("toyclim play-check: %-7s pause: the hour shown afresh did not settle  FAILED" % name)
		return 1
	var b: Image = await _grab(ex)
	var diff := 0
	var worst := 0.0
	for y in range(0, a.get_height(), 2):
		for x in range(0, a.get_width(), 2):
			var d := a.get_pixel(x, y) - b.get_pixel(x, y)
			var m := maxf(maxf(absf(d.r), absf(d.g)), absf(d.b))
			if m > 0.0:
				diff += 1
				worst = maxf(worst, m)
	var ok := diff == 0
	print("toyclim play-check: %-7s pause on hour %d: the paused picture against the hour shown afresh: %d pixels differ (largest %.3f; every second pixel each way)  %s" % [
			name, h, diff, worst, "ok" if ok else "FAILED"])
	ex.refresh()
	return 0 if ok else 1


## One viewing of drawn clouds from `start` for `secs`: [seconds until the play moves, hours
## played, the hours per second once it moved, seconds until the start hour's drawing is shown,
## the play's state at the end].
func _view(ex, start: int, secs: float) -> Array:
	if ex.playing:
		ex._toggle_play()
	ex.select_map("clouds")
	ex.scale = 3
	ex.index = start
	ex.drawn["clouds"] = true
	var t0 := Time.get_ticks_usec()
	ex.refresh()
	ex._toggle_play()
	var moved := -1.0
	var shown := -1.0
	var steps := 0
	var last: int = ex.index
	while true:
		await _frames(1)
		var t := (Time.get_ticks_usec() - t0) / 1e6
		if t > secs:
			break
		# det_baked_index is set when the hour's bake is done and its texture is on screen;
		# play may start baking the next drawing in the same frame (bake_strip ≥ 0 again)
		if shown < 0.0 and ex.detail_shown and ex.det_baked_index == start:
			shown = t
		if moved < 0.0 and ex.play.kind != "" and (ex.play.f > 0.0 or ex.index != start):
			moved = t
		if ex.index != last:
			steps += 1
			last = ex.index
	var p = ex.play
	var info := "bake %.2f s, speed %.2f of %.0f hours/s, %d hours prepared ahead" % [
			p.bake_wall, p.rate, p.SPEEDS[p.speed], ex.archive.play_ready_ahead(p.a)]
	ex._toggle_play()
	var rate := steps / maxf(secs - moved, 1e-3) if moved >= 0.0 else 0.0
	return [moved, steps, rate, shown, info]


## The machine's load (1, 5 and 15 minutes).
func _load() -> String:
	var f := FileAccess.open("/proc/loadavg", FileAccess.READ)
	return "load " + (" ".join(f.get_line().split(" ").slice(0, 3)) if f != null else "unknown")


func _disk_check(ex, start: int, secs1: float, secs2: float) -> int:
	var path: String = host._run_dir_path(host.args["run-dir"])
	var load := _load()
	ex.archive.play_disk_clear()
	var first := await _view(ex, start, secs1)
	var disk: Vector2 = ex.archive.play_disk()
	print("toyclim play-check: disk    first viewing (no hour kept), %s: first hour shown after %.1f s, moving after %.1f s, %d hours in %.0f s, %.2f hours/s once moving; %s; %.0f MB kept (limit %.0f), %d threads" % [
			load, first[3], first[0], first[1], secs1, first[2], first[4], disk.x, disk.y, ex.archive.play_memory().z])
	await _frames(10)
	ex.open_archive(path)
	load = _load()
	var second := await _view(ex, start, secs2)
	print("toyclim play-check: disk    second viewing (run opened again), %s: first hour shown after %.1f s, moving after %.1f s, %d hours in %.0f s, %.2f hours/s once moving; %s" % [
			load, second[3], second[0], second[1], secs2, second[2], second[4]])
	var bad := 0
	bad += await _pause_check(ex, "disk")
	var h: int = ex.index
	var v: String = ex.archive.detail_verify(h)
	print("toyclim play-check: disk    hour %d kept on disk against a fresh drawing: %s" % [h, "the same, bit for bit  ok" if v == "" else v + "  FAILED"])
	if v != "":
		bad += 1
	# at once: the first hour from disk shown within a second (the first viewing draws it)
	if second[3] < 0.0 or second[3] > 1.0:
		print("toyclim play-check: disk    the second viewing did not show its first hour at once (%.1f s)  FAILED" % second[3])
		bad += 1
	return bad


## Idle read-ahead (ruling 7 of question 114): paused on a drawn hour with an empty disk
## cache, the following hours are drawn at low priority and kept; the rate, the frames of the
## window meanwhile, and one of those hours against a fresh drawing (bit for bit).
func _idle_check(ex, start: int, secs: float) -> int:
	var load := _load()
	ex.archive.play_disk_clear()
	if ex.playing:
		ex._toggle_play()
	ex.select_map("planet")
	ex.scale = 3
	ex.index = start
	ex.drawn["planet"] = true
	ex.refresh()
	var t0 := Time.get_ticks_msec()
	while not (ex.detail_shown and ex.det_baked_index == start) and Time.get_ticks_msec() - t0 < 120000:
		await _frames(1)
	if not ex.detail_shown:
		print("toyclim play-check: idle    no drawn hour at %d  FAILED" % start)
		return 1
	# the viewer's own idle drawing is off in checks: started here as the viewer starts it
	if not ex.archive.idle_start(start):
		print("toyclim play-check: idle    could not start: %s  FAILED" % ex.archive.get_last_error())
		return 1
	var p0: Vector3i = ex.archive.idle_progress()
	var ms := []
	t0 = Time.get_ticks_usec()
	var prev := t0
	while Time.get_ticks_usec() - t0 < secs * 1e6:
		await host.get_tree().process_frame
		var now := Time.get_ticks_usec()
		ms.append((now - prev) / 1000.0)
		prev = now
	var p1: Vector3i = ex.archive.idle_progress()
	ex.archive.idle_stop()
	var n := p1.x - p0.x
	ms.sort()
	print("toyclim play-check: idle    %s: %d hours kept in %.0f s (%.2f hours/s, %d threads at nice 10), %d of %d on disk, state %d; window frames median %.1f ms, 99th percentile %.1f ms" % [
			load, n, secs, n / secs, ex.archive.idle_threads(), p1.x, p1.y, p1.z, _pct(ms, 0.5), _pct(ms, 0.99)])
	var bad := 0
	if n < 1:
		print("toyclim play-check: idle    no hour kept  FAILED")
		return 1
	var h: int = (start + 1) % p1.y
	var v: String = ex.archive.detail_verify(h)
	print("toyclim play-check: idle    hour %d kept while idle against a fresh drawing: %s" % [h, "the same, bit for bit  ok" if v == "" else v + "  FAILED"])
	if v != "":
		bad += 1
	return bad

