extends RefCounted
## Check of the drawn detail (work order step 3 of docs/plans/fine-detail.md; the texture of
## question 85), run with `--run-dir=<run> --detail-check [--index=<n>]` and a display (not
## headless):
## 1. The GPU and the CPU agree: the detail texture (one hour drawn once by
##    shaders/detail_bake.gdshader, float channels) read back and compared at its texel centres
##    with `ClimateArchive.detail_at` (every 4th texel in each direction, and every texel of the
##    four rows nearest each pole): cover, rain 0–2 mm/day scaled to 0–1 (the light rain whose
##    edges matter) and the cloud brightness; the limit is 0.02 for each. A texel over it passes
##    only at a steep place: its GPU value between the CPU's at the texel and 1e-4° N, S, E and W;
##    at most 5 such texels (owner's ruling on question 89).
## 2. The cost: the CPU's time to draw an hour (in the background, once per hour), the GPU's
##    time to draw it into the texture (in strips over several frames: the longest of them, the
##    aim is 30 ms more than a plain frame, and the extra time in all), and
##    the cost per frame of the live planet view at "Now" with and without drawn detail (vsync
##    off, 240 frames each, globe and map); the limit is 10 ms per frame. Also the graphics
##    memory before and after the texture is made.
## The exit code is 1 on a failure. With DETAIL_CHECK_NO_COST=1 in the environment the cost per
## frame is not measured; with DETAIL_CHECK_COST_ONLY=1 only the cost is.

const LIMIT := 0.02
const FRAME_LIMIT_MS := 10.0
## The owner's aim (2026-12-17): no frame longer by more than this because an hour is drawn.
const BAKE_AIM_MS := 30.0
const FRAMES := 240
const STRIDE := 4
## Texels over LIMIT accepted per sample, each only at a steep place (`_steep`; owner, question 89).
const STEEP_MAX := 5
const POLAR_ROWS := 4

var host: Node


func _init(host_: Node) -> void:
	host = host_


func _frames(n: int) -> void:
	for i in n:
		await host.get_tree().process_frame


func _report(what: String, ok: bool, detail: String) -> int:
	print("toyclim detail-check: %-44s %s  %s" % [what, "ok" if ok else "FAILED", detail])
	return 0 if ok else 1


func _mem_mb() -> float:
	return Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0


## Show "Now" step `index` with drawn detail and wait (at most a minute) until its hour is
## drawn and in the texture.
func _show(ex, index: int) -> bool:
	ex.index = index
	ex.refresh()
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < 60000:
		await _frames(1)
		if ex.detail_shown and ex.det_baked_index == index:
			await _frames(3)
			return true
		if not ex._detail_on() or ex.archive.detail_request(index) == 0:
			break
	return false


func run(index: int) -> int:
	var ex = host.explorer
	if ex.archive == null:
		print("toyclim detail-check: needs --run-dir")
		return 1
	ex.map_id = "planet"
	ex.scale = 3
	ex.drawn["planet"] = true
	await _frames(3)
	var mem0 := _mem_mb()
	if not await _show(ex, index):
		print("toyclim detail-check: no drawn detail at Now step %d: %s" % [index, ex.archive.get_last_error()])
		return 1
	var mem1 := _mem_mb()
	print("toyclim detail-check: Now step %d drawn on the CPU in %.0f ms (in the background, once per hour)" % [index, ex.detail_ms])
	print("toyclim detail-check: graphics memory %.0f MB before the two detail textures (%d × %d each) and the cell map, %.0f MB after: +%.0f MB" % [mem0, ex.bake_vp.size.x, ex.bake_vp.size.y, mem1, mem1 - mem0])
	# a second hour, drawn in the background while the window goes on
	var nxt: int = ex._next_index(1)
	var t0 := Time.get_ticks_msec()
	var frames := 0
	ex.archive.detail_request(nxt)
	while ex.archive.detail_request(nxt) == 1 and Time.get_ticks_msec() - t0 < 60000:
		await _frames(1)
		frames += 1
	print("toyclim detail-check: the next hour (%d) drawn in the background in %d ms; the window drew %d frames meanwhile" % [nxt, Time.get_ticks_msec() - t0, frames])
	var bad := 0
	if not OS.has_environment("DETAIL_CHECK_COST_ONLY"):
		bad += await _agreement(ex, index)
	if not OS.has_environment("DETAIL_CHECK_NO_COST"):
		bad += await _bake_cost(ex, index)
		for p in [0, 1]:
			bad += await _cost(ex, p)
	return bad


func _agreement(ex, index: int) -> int:
	await RenderingServer.frame_post_draw
	var img: Image = ex.bake_vp.get_texture().get_image()
	var w := img.get_width()
	var h := img.get_height()
	var names := ["cover", "rain 0–2 mm/day / 2", "brightness"]
	var worst := [0.0, 0.0, 0.0]
	var sum2 := [0.0, 0.0, 0.0]
	var over := [0, 0, 0]
	var steep := [0, 0, 0]
	var at := [Vector2.ZERO, Vector2.ZERO, Vector2.ZERO]
	var n := 0
	var rows: Array[int] = []
	for y in range(STRIDE / 2, h, STRIDE):
		rows.append(y)
	for k in POLAR_ROWS:
		rows.append(k)
		rows.append(h - 1 - k)
	var water := false
	for y in rows:
		var lat := 90.0 - (y + 0.5) / h * 180.0
		var polar := y < POLAR_ROWS or y >= h - POLAR_ROWS
		for x in range(0 if polar else STRIDE / 2, w, 1 if polar else STRIDE):
			var lon := (x + 0.5) / w * 360.0 - 180.0
			var p: Vector4 = ex.archive.detail_at(index, lat, lon)
			var g: Color = img.get_pixel(x, y)
			water = p.w >= 0.0
			var d := [absf(g.r - p.x), absf(clampf(g.g / 2.0, 0.0, 1.0) - clampf(p.y / 2.0, 0.0, 1.0)),
					absf(g.a - p.w) if water else 0.0]
			n += 1
			for c in 3:
				sum2[c] += d[c] * d[c]
				if d[c] > LIMIT:
					over[c] += 1
					if _steep(ex, index, lat, lon, c, g, p):
						steep[c] += 1
				if d[c] > worst[c]:
					worst[c] = d[c]
					at[c] = Vector2(lat, lon)
	var bad := 0
	var nc := 3 if water else 2
	var steep_all := 0
	for c in nc:
		steep_all += steep[c]
	for c in nc:
		# the owner's ruling on question 89: over the limit only at steep places (accepted, at most
		# STEEP_MAX in all), never elsewhere
		var ok: bool = over[c] == steep[c] and steep_all <= STEEP_MAX
		bad += _report("GPU against CPU, %s" % names[c], ok,
				"max %.4f at %.2f°, %.2f°; rms %.5f; %d of %d texel centres over %.2f, %d of them at steep places (texture %d × %d)"
				% [worst[c], at[c].x, at[c].y, sqrt(sum2[c] / n), over[c], n, LIMIT, steep[c], w, h])
	if steep_all > STEEP_MAX:
		print("toyclim detail-check: %d texels over the limit at steep places: more than %d" % [steep_all, STEEP_MAX])
	return bad


## A texel over the limit: whether the GPU's value lies between the smallest and largest of the
## CPU's at the texel and a hair (1e-4°, about 10 m) north, south, east and west, a steep place
## where 32-bit rounding of the position alone can make the difference (owner's ruling on question
## 89). Printed in either case.
func _steep(ex, index: int, lat: float, lon: float, c: int, g: Color, p: Vector4) -> bool:
	var pick := func(v: Vector4) -> float:
		return [v.x, clampf(v.y / 2.0, 0.0, 1.0), v.w][c]
	var gv: float = [g.r, clampf(g.g / 2.0, 0.0, 1.0), g.a][c]
	var cv: float = pick.call(p)
	var lo := cv
	var hi := cv
	var near := []
	for o in [Vector2(1e-4, 0), Vector2(-1e-4, 0), Vector2(0, 1e-4), Vector2(0, -1e-4)]:
		var q: float = pick.call(ex.archive.detail_at(index, lat + o.x, lon + o.y))
		lo = minf(lo, q)
		hi = maxf(hi, q)
		near.append("%.4f" % q)
	var inside := gv >= lo and gv <= hi
	print("toyclim detail-check:   texel %.5f°, %.5f° %s: GPU %.4f, CPU %.4f; CPU 1e-4° N, S, E, W: %s; %s" % [lat, lon, ["cover", "rain / 2", "brightness"][c], gv, cv, ", ".join(near), "steep place (accepted)" if inside else "outside the CPU's values"])
	return inside


## The GPU's time to draw one hour into the texture, in strips over several frames: the longest
## of those frames over a plain frame (the aim is 30 ms), and their extra time in all; three hours.
func _bake_cost(ex, index: int) -> int:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var plain: float = await _mean_frame_ms()
	var worst := 0.0
	var extra := 0.0
	var frames := 0
	for rep in 3:
		await _frames(5)
		ex._bake_detail(index)
		var t := Time.get_ticks_usec()
		var each: Array[String] = []
		while ex.bake_strip >= 0:
			await _frames(1)
			var now := Time.get_ticks_usec()
			var ms := (now - t) / 1000.0
			t = now
			each.append("%.0f" % ms)
			worst = maxf(worst, ms)
			extra += ms - plain
			frames += 1
		print("toyclim detail-check:   frames while hour %d is drawn [ms]: %s" % [index, ", ".join(each)])
	return _report("longest frame while an hour is drawn", worst - plain <= BAKE_AIM_MS,
			"%.1f ms against %.1f ms for a plain frame: +%.1f ms (aim %.0f); %d strips, %.0f ms more in all per hour (mean of 3)" % [worst, plain, worst - plain, BAKE_AIM_MS, ex.BAKE_STRIPS, extra / 3.0])


func _mean_frame_ms() -> float:
	await _frames(20)
	var t0 := Time.get_ticks_usec()
	await _frames(FRAMES)
	return (Time.get_ticks_usec() - t0) / 1000.0 / FRAMES


func _cost(ex, projection: int) -> int:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	ex.set_projection(projection)
	ex.refresh()
	var with_detail: float = await _mean_frame_ms()
	ex._set_param("has_detail", false)
	var without: float = await _mean_frame_ms()
	ex._set_param("has_detail", true)
	var size := host.get_viewport().get_visible_rect().size
	var cost := with_detail - without
	return _report("cost per frame, %s" % ["globe", "map"][projection], cost <= FRAME_LIMIT_MS,
			"%.2f ms with drawn detail, %.2f ms without: %.2f ms (window %d × %d)" % [with_detail, without, cost, size.x, size.y])
