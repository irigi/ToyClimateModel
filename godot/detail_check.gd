extends RefCounted
## Check of the drawn detail (work order step 3 of docs/plans/fine-detail.md), run with
## `--run-dir=<run> --detail-check [--index=<n>]` and a display (not headless):
## 1. The shader and the CPU agree: the cover drawn by the shader (style 6, an
##    equirectangular image of 1024 × 512) against `ClimateArchive.detail_at` at every pixel
##    centre; the limit is 0.02 (the image is 8-bit, so 1/255 of it is rounding).
## Also prints the CPU's time to draw a new step (once per step).
## 2. The cost per frame: the mean frame time of the live planet view at "Now" with and
##    without drawn detail (vsync off, 240 frames each, globe and map); the limit is 10 ms.
## The exit code is 1 on a failure. With DETAIL_CHECK_NO_COST=1 in the environment only part 1 runs.

const W := 1024
const H := 512
const LIMIT := 0.02
const FRAME_LIMIT_MS := 10.0
const FRAMES := 240

var host: Node


func _init(host_: Node) -> void:
	host = host_


func _frames(n: int) -> void:
	for i in n:
		await host.get_tree().process_frame


func _report(what: String, ok: bool, detail: String) -> int:
	print("toyclim detail-check: %-44s %s  %s" % [what, "ok" if ok else "FAILED", detail])
	return 0 if ok else 1


func run(index: int) -> int:
	var ex = host.explorer
	if ex.archive == null:
		print("toyclim detail-check: needs --run-dir")
		return 1
	ex.map_id = "planet"
	ex.scale = 3
	ex.index = index
	ex.drawn["planet"] = true
	ex.refresh()
	await _frames(3)
	if not ex.detail_shown:
		print("toyclim detail-check: no drawn detail at Now step %d: %s" % [index, ex.archive.get_last_error()])
		return 1
	var bad := 0
	print("toyclim detail-check: Now step %d, cell values drawn on the CPU in %.0f ms (once per step)" % [ex.index, ex.detail_ms])
	# the CPU's time for a new step (the cell values; once per step, not per frame)
	var r2: Dictionary = ex.archive.get_detail(ex.index + 1)
	print("toyclim detail-check: a new step (%d) drawn on the CPU in %.0f ms" % [ex.index + 1, r2.get("drawn_ms", -1.0)])
	ex.refresh()
	await _frames(3)
	if not ex.detail_shown:
		print("toyclim detail-check: drawn detail lost after redrawing step %d" % ex.index)
		return 1
	bad += await _agreement(ex, 6)
	bad += await _agreement(ex, 7)
	if not OS.has_environment("DETAIL_CHECK_NO_COST"):
		for p in [0, 1]:
			bad += await _cost(ex, p)
	return bad


## Style 6: cover (0–1); style 7: rain, 0–2 mm/day scaled to 0–1 (the light rain whose edges
## matter; the limit then is 0.04 mm/day).
func _agreement(ex, style: int) -> int:
	var vp := SubViewport.new()
	vp.size = Vector2i(W, H)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var rect := ColorRect.new()
	rect.size = Vector2(W, H)
	var mat: ShaderMaterial = ex.map_mat.duplicate()
	mat.set_shader_parameter("style", style)
	mat.set_shader_parameter("projection", 0)
	mat.set_shader_parameter("center_lon", 0.0)
	rect.material = mat
	vp.add_child(rect)
	host.add_child(vp)
	await _frames(4)
	await RenderingServer.frame_post_draw
	var img := vp.get_texture().get_image()
	vp.queue_free()
	var worst := 0.0
	var sum2 := 0.0
	var over := 0
	var at := Vector2.ZERO
	var bands := {}
	for y in H:
		var lat := 90.0 - (y + 0.5) / H * 180.0
		for x in W:
			var lon := ((x + 0.5) / W - 0.5) * 360.0
			var p: Vector3 = ex.archive.detail_at(lat, lon)
			var cpu: float = p.x if style == 6 else p.y / 2.0
			var d := absf(img.get_pixel(x, y).r - clampf(cpu, 0.0, 1.0))
			sum2 += d * d
			if d > LIMIT:
				over += 1
				var b := int(floor(lat / 10.0)) * 10
				bands[b] = bands.get(b, 0) + 1
			if d > worst:
				worst = d
				at = Vector2(lat, lon)
	if over > 0:
		print("toyclim detail-check: pixels over the limit by 10° latitude band: ", bands)
	return _report("shader against CPU, %s" % ("cover" if style == 6 else "rain 0–2 mm/day / 2"), worst <= LIMIT,
			"max %.4f at %.2f°, %.2f°; rms %.5f; %d of %d pixels over %.2f" % [worst, at.x, at.y, sqrt(sum2 / (W * H)), over, W * H, LIMIT])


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
