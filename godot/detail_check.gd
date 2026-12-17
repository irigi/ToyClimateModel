extends RefCounted
## Check of the drawn detail (work order step 3 of docs/plans/fine-detail.md; the texture of
## question 85), run with `--run-dir=<run> --detail-check [--index=<n>]` and a display (not
## headless):
## 1. The GPU and the CPU agree: the detail texture (one hour drawn once by
##    shaders/detail_bake.gdshader, float channels) read back and compared at its texel centres
##    with `ClimateArchive.detail_at` (every 4th texel in each direction, and every texel of the
##    four rows nearest each pole): cover, rain 0–2 mm/day scaled to 0–1 (the light rain whose
##    edges matter) and the cloud brightness; the limit is 0.02 for each.
## 2. The cost: the CPU's time to draw an hour (in the background, once per hour), the GPU's
##    time to draw it into the texture (the extra time of that one frame, once per hour), and
##    the cost per frame of the live planet view at "Now" with and without drawn detail (vsync
##    off, 240 frames each, globe and map); the limit is 10 ms per frame. Also the graphics
##    memory before and after the texture is made.
## The exit code is 1 on a failure. With DETAIL_CHECK_NO_COST=1 in the environment the cost per
## frame is not measured; with DETAIL_CHECK_COST_ONLY=1 only the cost is.

const LIMIT := 0.02
const FRAME_LIMIT_MS := 10.0
const FRAMES := 240
const STRIDE := 4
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
	print("toyclim detail-check: graphics memory %.0f MB before the detail texture (%d × %d) and its cell map, %.0f MB after: +%.0f MB" % [mem0, ex.bake_vp.size.x, ex.bake_vp.size.y, mem1, mem1 - mem0])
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
		bad += await _bake_cost(ex)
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
					if over[c] <= 5:
						_near_border(ex, index, lat, lon, c, g, p)
				if d[c] > worst[c]:
					worst[c] = d[c]
					at[c] = Vector2(lat, lon)
	var bad := 0
	for c in (3 if water else 2):
		bad += _report("GPU against CPU, %s" % names[c], worst[c] <= LIMIT,
				"max %.4f at %.2f°, %.2f°; rms %.5f; %d of %d texel centres over %.2f (texture %d × %d)"
				% [worst[c], at[c].x, at[c].y, sqrt(sum2[c] / n), over[c], n, LIMIT, w, h])
	return bad


## A texel over the limit: the CPU's values a hair (1e-4°, about 2e-6 rad) away in four
## directions, to see whether the texel lies on a cell border where the drawing jumps.
func _near_border(ex, index: int, lat: float, lon: float, c: int, g: Color, p: Vector4) -> void:
	var gv: float = [g.r, g.g, g.a][c]
	var cv: float = [p.x, p.y, p.w][c]
	var near := []
	for o in [Vector2(1e-4, 0), Vector2(-1e-4, 0), Vector2(0, 1e-4), Vector2(0, -1e-4)]:
		var q: Vector4 = ex.archive.detail_at(index, lat + o.x, lon + o.y)
		near.append("%.4f" % [q.x, q.y, q.w][c])
	print("toyclim detail-check:   texel %.5f°, %.5f° channel %d: GPU %.4f, CPU %.4f; CPU 1e-4° N, S, E, W: %s" % [lat, lon, c, gv, cv, ", ".join(near)])


## The GPU's time to draw one hour into the texture: the extra time of the frames that draw it
## (median of 9) over plain frames.
func _bake_cost(ex) -> int:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var plain: float = await _mean_frame_ms()
	var times: Array[float] = []
	for i in 9:
		await _frames(5)
		ex.bake_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
		var t0 := Time.get_ticks_usec()
		await _frames(1)
		await RenderingServer.frame_post_draw
		times.append((Time.get_ticks_usec() - t0) / 1000.0)
	times.sort()
	print("toyclim detail-check: drawing an hour into the texture: %.1f ms more than a plain frame (%.1f ms; median of 9; once per hour)" % [times[4] - plain, plain])
	return 0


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
