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
		a.get_wind("surface", 3, i)
		var w := _ms(t)
		t = Time.get_ticks_usec()
		a.get_pressure(3, i)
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
