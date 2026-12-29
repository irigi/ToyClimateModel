extends RefCounted
## Checks of the plate-history mode (SPEC.md P10, G5, acceptance rows (d) and (e)); needs --history=<world>.
##
## `--history-check` (headless or not): every layer of every moment draws; 20 places clicked at their screen
## position, globe and map, give the values in the files (read here from the .npy bytes, not through the
## reader in Rust) and lie in the class drawn there; the keys work. Exit code 1 on a failure.
##
## `--history-fps [--seconds=10]` (display): plays each layer at the fastest speed, vertical sync off (a desktop
## may cap the rate all the same), and prints the frame times. Judged against 30 frames a second.
##
## `--history-frames=<folder> [--every=<n>]`: the window at every nth moment of the chosen layer as
## numbered PNG files (for a film).

var host: Node
var h: Node  # history/history.gd
var bad := 0


func _init(host_: Node) -> void:
	host = host_
	h = host.history


func _report(what: String, ok: bool, detail := "") -> void:
	print("toyclim history-check: %-60s %s%s" % [what, "ok" if ok else "FAILED", "  (%s)" % detail if detail != "" else ""])
	if not ok:
		bad += 1


## Value [moment t, cell c] of a field's file, from its bytes (.npy version 1, little-endian float32).
func _in_file(name: String, t: int, c: int) -> float:
	var f := FileAccess.open(h.world.path_join("history").path_join(name + ".npy"), FileAccess.READ)
	f.seek(8)
	var header := f.get_16()
	f.seek(10 + header + 4 * (t * int(h.info.cells) + c))
	return f.get_float()


func run() -> int:
	var n: int = h.info.times.size()
	for id in h.ORDER:
		var failed := []
		var t0 := Time.get_ticks_usec()
		for t in n:
			h.layer = id
			h.set_moment(t)
			if h.last_status != "":
				failed.append(h.last_status)
		_report("%s: %d moments draw" % [id, n], failed.is_empty(),
				"; ".join(["%.1f ms each on the processor" % ((Time.get_ticks_usec() - t0) / 1000.0 / n)] + failed.slice(0, 3)))
	_report("a moment that does not exist gives nothing", h.history.get_relief(n) == null and h.history.get_point(n, 0.0, 0.0).is_empty())
	_marks(n)
	await _clicks(n)
	await _layout()
	_keys(n)
	_reopen(n)
	print("toyclim history-check: %d failed" % bad)
	return bad


## Edges, arrows, hotspots and events of every moment.
func _marks(n: int) -> void:
	var cols := PackedColorArray(h.EDGE_COLOURS.map(func(c): return Color(c)))
	var no_lines := []
	var short_arrows := []
	for t in n:
		var img: Image = h.history.get_edges(t, cols)
		if img == null or img.get_used_rect().size.x < 100:
			no_lines.append(t)
		var a: PackedFloat64Array = h.history.get_arrows(t, 10.0)
		if a.size() != 4 * 162:
			short_arrows.append(t)
	_report("edges: %d moments draw" % n, no_lines.is_empty(), str(no_lines.slice(0, 5)) if not no_lines.is_empty() else "")
	_report("motion: 162 arrows at every moment", short_arrows.is_empty(), str(short_arrows.slice(0, 5)) if not short_arrows.is_empty() else "")
	_report("hotspots and events read", h.hotspots.size() == 20 and h.events.size() > 0, "%d hotspots, %d events" % [h.hotspots.size() / 2, h.events.size()])
	h.set_moment(n - 1)
	# a click on a line names the edge
	var lines: Image = h.history.get_edges(n - 1, cols)
	var named := 0
	for x in range(0, h.RASTER_W, 40):
		for y in range(60, h.RASTER_H - 60):
			if lines.get_pixel(x, y).a == 1.0:
				h.pick(90.0 - (y + 0.5) * 180.0 / h.RASTER_H, (x + 0.5) * 360.0 / h.RASTER_W)
				if not h.ui.point.text.contains("edge with plate"):
					named = -1000000
				named += 1
				break
	_report("a click on an edge names it", named > 10, h.ui.point.text.get_slice("\n", h.ui.point.text.get_slice_count("\n") - 1))
	_report("the last event is the history's last", h._event_text().contains(String.num(h.events[-1]["time"])), h._event_text())


func _click(at: Vector2) -> void:
	for down in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = down
		e.position = at
		e.global_position = at
		host.get_viewport().push_input(e)


func _clicks(n: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 20
	var done := 0
	var wrong := []
	host.get_window().size = Vector2i(1600, 900)
	for i in 5:  # until the layout has the new size
		await host.get_tree().process_frame
	for attempt in 1000:
		if done == 20:
			break
		h.set_projection(done % 3)
		await host.get_tree().process_frame
		await host.get_tree().process_frame
		var lat := rad_to_deg(asin(rng.randf_range(-0.98, 0.98)))
		var lon := rng.randf_range(-180.0, 180.0)
		var at = host.lat_lon_to_screen(lat, lon)
		# behind the globe, or under the panel
		if at == null or at.x < host.CONTENT_LEFT + 4.0:
			continue
		var t := rng.randi_range(0, n - 1)
		h.layer = h.ORDER[done % h.ORDER.size()]
		h.set_moment(t)
		h.picked = null
		_click(at)
		var d: Dictionary = h.point()
		var where := "%.2f, %.2f, moment %d" % [lat, lon, t]
		done += 1
		if d.is_empty() or absf(h.picked.x - lat) > 0.01 or absf(wrapf(h.picked.y - lon, -180.0, 180.0)) * cos(deg_to_rad(lat)) > 0.01:
			wrong.append("%s: picked %s" % [where, h.picked])
			continue
		for f in ["piece", "plate", "continental", "thickness", "elevation", "age", "belt", "plume"]:
			var v := _in_file(f, t, d["cell"])
			if not (v == d[f] or (is_nan(v) and is_nan(d[f]))):
				wrong.append("%s: %s %s, file %s" % [where, f, d[f], v])
		# the class drawn at the pixel under the place, where that pixel's centre is in the same cell
		var x: int = int(fposmod(lon, 360.0) / 360.0 * h.RASTER_W) % int(h.RASTER_W)
		var y: int = clampi(int((90.0 - lat) / 180.0 * h.RASTER_H), 0, h.RASTER_H - 1)
		var centre: Dictionary = h.history.get_point(t, 90.0 - (y + 0.5) * 180.0 / h.RASTER_H, (x + 0.5) * 360.0 / h.RASTER_W)
		for id in h.ORDER:
			if id == "relief":
				continue
			var edges: Array = h.LAYERS[id].get("edges", [])
			var img: Image = h.history.get_classes(id, t, PackedFloat32Array(edges))
			var want := 0
			match id:
				"plates": want = h.history.get_plate_colour(int(centre["plate"]))
				"crust": want = int(centre["continental"])
				_:
					for e in edges:
						want += 1 if centre["age"] >= e else 0
					if id == "seafloor_age" and centre["continental"] > 0.0:
						want = edges.size() + 1
					elif id == "belts":
						want = 0
						for e in edges:
							want += 1 if centre["belt"] >= e else 0
						if is_nan(centre["belt"]):
							want = edges.size() + (1 if centre["continental"] > 0.0 else 2)
			if int(img.get_pixel(x, y).r) != want:
				wrong.append("%s: %s drawn as %d, not %d" % [where, id, img.get_pixel(x, y).r, want])
	_report("20 clicked places give the files' values and classes", done == 20 and wrong.is_empty(), "; ".join(["%d clicked" % done] + wrong.slice(0, 4)))
	h.set_projection(0)


## One panel on the left, inside the window, over nothing else (ui_check.gd), with a place clicked.
func _layout() -> void:
	var c = load("res://ui_check.gd").new(host)
	h.pick(10.0, 0.0)
	for id in h.ORDER:
		h.select_layer(id)
		for size in c.SIZES:
			host.get_window().size = size
			for i in 5:
				await host.get_tree().process_frame
			c._check_layout("plate history, " + id)
	bad += c.failures


func _keys(n: int) -> void:
	h.set_moment(0)
	var key := InputEventKey.new()
	key.pressed = true
	key.keycode = KEY_RIGHT
	host.get_viewport().push_input(key)
	_report("right steps once", h.moment == 1)
	key.keycode = KEY_LEFT
	host.get_viewport().push_input(key)
	host.get_viewport().push_input(key)
	_report("left steps back and round to the end", h.moment == n - 1)
	key.keycode = KEY_M
	host.get_viewport().push_input(key)
	_report("M shows the map", h.projection == 1 and host.map_rect.visible and not host.globe.visible)
	host.get_viewport().push_input(key)
	_report("M again shows the globe", h.projection == 0 and host.globe.visible)
	key.keycode = KEY_SPACE
	host.get_viewport().push_input(key)
	_report("space plays, from the start again at the end", h.playing and h.moment == 0)
	h.process(1000.0)
	_report("play stops at the last moment", not h.playing and h.moment == n - 1)
	key.keycode = KEY_TAB
	host.get_viewport().push_input(key)
	_report("tab leaves the mode as it is", host.mode == "history")


## Another world opened after this one: from its start, without this one's clicked place, and without
## the explorer's label of invented clouds.
func _reopen(n: int) -> void:
	h.ui.slider.max_value = n + 49
	h.ui.slider.set_value_no_signal(n + 49)
	h.pick(10.0, 0.0)
	host.explorer.detail_labelled = true
	var ok: bool = host.open_history(h.world)
	_report("a shorter world opens at its start", ok and h.moment == 0 and h.ui.slider.value == 0.0, "moment %d" % h.moment)
	_report("the last world's place is gone", h.ui.point.text == "")
	_report("no label of drawn clouds over the plates", not host.explorer.ui.detail_label.visible)


func fps() -> int:
	var secs := float(host.args.get("seconds", 10.0))
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	print("toyclim history-fps: %s, window %s, %.0f s a layer" % [RenderingServer.get_video_adapter_name(), host.get_window().size, secs])
	h.speed = h.SPEEDS.size() - 1
	for p in [0, 1]:
		h.set_projection(p)
		for id in h.ORDER:
			h.layer = id
			h.set_moment(0)
			for i in 5:
				await host.get_tree().process_frame
			var ms := []
			var moments := 0
			var t0 := Time.get_ticks_usec()
			var last := t0
			while last - t0 < secs * 1e6:
				if not h.playing:
					h.toggle_play()
				var m: int = h.moment
				await host.get_tree().process_frame
				var now := Time.get_ticks_usec()
				ms.append((now - last) / 1000.0)
				last = now
				moments += absi(h.moment - m)
			h.toggle_play()
			ms.sort()
			var p99: float = ms[int(0.99 * (ms.size() - 1))]
			var mean := (last - t0) / 1000.0 / ms.size()
			_report("%s, %s: at least 30 frames a second" % [["globe", "map"][p], id], mean <= 1000.0 / 30.0,
					"%.0f a second; median %.1f ms, 99th percentile %.1f, longest %.1f; %.1f moments a second" % [1000.0 / mean, ms[ms.size() / 2], p99, ms[-1], moments / secs])
	return bad


func frames(folder: String) -> int:
	DirAccess.make_dir_recursive_absolute(folder)
	var every := maxi(int(host.args.get("every", 1)), 1)
	var k := 0
	for t in range(0, h.info.times.size(), every):
		h.set_moment(t)
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		if host.get_viewport().get_texture().get_image().save_png(folder.path_join("f%04d.png" % k)) != OK:
			return 1
		k += 1
	print("toyclim history: %d frames in %s" % [k, folder])
	return 0
