extends RefCounted
## Headless layout check of the viewer's left side (owner task of 2026-12-16): after start,
## after Tab and after a change of case, exactly one panel is shown on the left, it lies
## inside the window at 1600 × 900 and at 1280 × 720, it scrolls when its content is
## taller than the window, and it overlaps no other control. Run with `--ui-check` (see
## scripts/viewer_check); the exit code is 1 on a failure.
##
## The check looks only at the drawn layout (visible controls on the UI layer and their
## rectangles), not at how main.gd names its panels.

const SIZES := [Vector2i(1600, 900), Vector2i(1280, 720)]
## A control whose left edge is closer to the window's left edge than this is "on the left".
const LEFT_EDGE := 40.0

var host: Node
var failures := 0


func _init(host_: Node) -> void:
	host = host_


func _frames(n: int = 3) -> void:
	for i in n:
		await host.get_tree().process_frame


func _report(what: String, ok: bool, detail: String = "") -> void:
	print("toyclim ui-check: %-58s %s%s" % [what, "ok" if ok else "FAILED", "" if ok or detail == "" else "  (" + detail + ")"])
	if not ok:
		failures += 1


## Visible controls on the UI layer, without full-window overlays (map, labels layer).
func _controls() -> Array:
	var vp: Vector2 = host.get_viewport().get_visible_rect().size
	var out := []
	for c in host.ui_layer.get_children():
		if not (c is Control and c.is_visible_in_tree()):
			continue
		var r: Rect2 = c.get_global_rect()
		if r.size.x >= vp.x - 1.0 and r.size.y >= vp.y - 1.0:
			continue
		out.append(c)
	return out


func _describe(c: Control) -> String:
	var r := c.get_global_rect()
	return "%s %s at (%d, %d) size %d × %d" % [c.get_class(), c.name, r.position.x, r.position.y, r.size.x, r.size.y]


## The checks at the current window size.
func _check_layout(where: String) -> void:
	var vp: Vector2 = host.get_viewport().get_visible_rect().size
	var tag := "%s @ %d×%d" % [where, vp.x, vp.y]
	var controls := _controls()
	var left := []
	for c in controls:
		if c.get_global_rect().position.x < LEFT_EDGE:
			left.append(c)
	var names := []
	for c in left:
		names.append(_describe(c))
	_report(tag + ": exactly one left panel", left.size() == 1, "%d: %s" % [left.size(), "; ".join(names)])
	if left.size() != 1:
		return
	var p: Control = left[0]
	var r := p.get_global_rect()
	# the Explorer and Expert panels leave the globe its room; the start page has no globe
	var max_w: float = 0.5 * vp.x if host.mode == "start" else host.LEFT_W + 0.5
	_report(tag + ": left panel no wider than %d px" % max_w, r.size.x <= max_w, _describe(p))
	var inside := r.position.x >= 0 and r.position.y >= 0 and r.end.x <= vp.x + 0.5 and r.end.y <= vp.y + 0.5
	_report(tag + ": left panel inside the window", inside, _describe(p))
	# content taller than the panel must scroll
	var content_h := 0.0
	for ch in p.get_children():
		if ch is Control and ch.visible:
			content_h = maxf(content_h, ch.get_combined_minimum_size().y)
	var scrolls: bool = p is ScrollContainer and p.vertical_scroll_mode != ScrollContainer.SCROLL_MODE_DISABLED
	_report(tag + ": left panel scrolls when its content is taller", content_h <= r.size.y + 0.5 or scrolls,
			"content %d px, panel %d px, %s" % [content_h, r.size.y, p.get_class()])
	var bad := []
	for c in controls:
		if c != p and c.get_global_rect().intersects(r):
			bad.append(_describe(c))
	_report(tag + ": left panel overlaps no other control", bad.is_empty(), "; ".join(bad))


## In the Explorer: every map either draws (no failure message) or is greyed out with a
## reason in plain words; a live model that has not run says so on the screen.
func _check_maps(where: String) -> void:
	var ex = host.explorer
	if host.mode != "explorer" or ex.expert_raw:
		return
	var keep: String = ex.map_id
	var bad := []
	var greyed := 0
	for i in ex.order.size():
		var id: String = ex.order[i]
		var why: String = ex.reasons.get(id, "")
		if why != "":
			greyed += 1
			if not ex.ui.maps.is_item_disabled(i) or not ex.ui.unavailable.text.contains(why):
				bad.append("%s greyed without its reason shown" % id)
			continue
		if ex.ui.maps.is_item_disabled(i):
			bad.append("%s disabled without a reason" % id)
		ex.select_map(id)
		if ex.last_status != "" or ex.map_id != id:
			bad.append("%s: %s" % [id, ex.last_status if ex.last_status != "" else "shows " + ex.map_id])
	ex.select_map(keep)
	_report("%s: every map draws or is greyed with a reason (%d greyed)" % [where, greyed], bad.is_empty(), "; ".join(bad))
	if ex.archive == null:
		ex.refresh()
		var says: bool = ex.ui.notice_box.visible and ex.ui.notice.text.contains("not run yet")
		if host.model.get_step() == 0:
			_report(where + ": live model at day 0 says so on the screen", says, ex.ui.notice.text)
		else:
			_report(where + ": live model that has run does not say it has not", not says, ex.ui.notice.text)


## Other planets (owner, 2026-12-17, part B): a tidally locked planet is centred on its
## substellar point with the marks on, and the side button turns the view by 180°; other
## planets are centred at 0° without marks; "reduced to sea level" only with relief; the
## expert flat map is right of the panel.
func _check_planet(where: String) -> void:
	var ex = host.explorer
	if host.mode == "expert":
		_report(where + ": expert flat map right of the panel",
				host.map_rect.get_global_rect().position.x >= host.CONTENT_LEFT - 0.5,
				str(host.map_rect.get_global_rect()))
	if host.mode != "explorer" or ex.expert_raw:
		return
	var locked: bool = ex.info.get("tidally_locked", false) if ex.archive != null \
			else host.model.get_orbit_info().get("tidally_locked", false)
	var on: bool = ex.map_mat.get_shader_parameter("star_on")
	if locked:
		var sl: float = ex.star.y if ex.star != null else NAN
		var c0: float = host.view_lon
		var near := func(a: float, b: float): return absf(wrapf(a - b, -180.0, 180.0)) < 0.01
		# the globe: the camera looks at the centre from the side of the centred place (the
		# camera is shifted sideways in the explorer, so not the pivot's angle)
		var cam: Vector3 = host.camera.get_camera_transform().origin
		var cam_lon := rad_to_deg(atan2(cam.x, cam.z))
		var ok: bool = ex.star != null and on and near.call(c0, sl if not ex.far_side else sl + 180.0) \
				and absf(wrapf(cam_lon - c0, -180.0, 180.0)) < 0.5 and ex.ui.side.visible
		_report(where + ": tidally locked: centred on the substellar point, marks on", ok,
				"star %s, centre %.2f, globe camera at %.2f" % [ex.star, c0, cam_lon])
		ex.ui.side.pressed.emit()
		await _frames(2)
		var turned: bool = near.call(host.view_lon, c0 + 180.0)
		ex.ui.side.pressed.emit()
		await _frames(2)
		_report(where + ": tidally locked: the side button turns to the other side and back",
				turned and near.call(host.view_lon, c0), "%.2f" % host.view_lon)
		_report(where + ": tidally locked: the caption names the substellar point",
				ex.ui.caption.text.contains("substellar point"), ex.ui.caption.text)
		if ex.archive != null and ex.reasons.get("temperature", "") == "":
			await _check_locked_clicks(where)
	else:
		_report(where + ": not tidally locked: centred at 0°, no marks, no side button",
				ex.star == null and not on and host.view_lon == 0.0 and not ex.ui.side.visible, "")
	if ex.defs.has("temperature") and ex.reasons.get("temperature", "") == "":
		var keep: String = ex.map_id
		ex.select_map("temperature")
		await _frames(2)
		var relief: bool = ex._has_relief()
		_report(where + ": 'reduced to sea level' switch only with relief (relief %s)" % relief,
				not ex.ui.alt.visible or relief, "")
		# the caption, where the map is drawn (a live model at step 0 draws nothing yet)
		if ex.ui.caption.text.begins_with("Near-surface air temperature"):
			var says: bool = ex.ui.caption.text.contains("Reduced to sea level")
			_report(where + ": 'reduced to sea level' in the caption only with relief (relief %s)" % relief,
					says == relief, ex.ui.caption.text)
		ex.select_map(keep)


## The views and the point box: the smooth view and the model grid draw without a failure and
## say which is on; the linear and the nearest sampler have their own textures (one shared
## texture is drawn nearest by the compatibility renderer); a click gives the model cell's
## value; the chart box is never empty.
func _check_views(where: String) -> void:
	var ex = host.explorer
	if host.mode != "explorer" or ex.expert_raw:
		return
	var tf = ex.tex.get("field")
	var tn = ex.tex.get("field_n")
	if tf != null or tn != null:
		_report(where + ": smooth and nearest samplers have separate textures", tf != tn and tn != null, "")
	var keep_pick = ex.picked
	var keep_map: String = ex.map_id
	var style: String = ex.defs[keep_map].style
	if not ex._has_view(style):
		_report(where + ": no view switch where it does not apply (%s)" % keep_map,
				not ex.ui.view.visible and not ex.ui.caption.text.contains(ex.VIEW_GRID)
				and not ex.ui.caption.text.contains(ex.VIEW_SMOOTH), ex.ui.caption.text)
	# both views on temperature and climate classes, where they draw; the cell value of a
	# click on temperature (one value per cell)
	for id in ["temperature", "climate"]:
		if ex.reasons.get(id, "") != "":
			continue
		ex.select_map(id)
		for sm in [false, true]:
			ex.set_smooth(sm)
			await _frames(2)
			var want: String = ex.VIEW_SMOOTH if sm else ex.VIEW_GRID
			var view := "smooth" if sm else "model grid"
			_report("%s: %s: %s view draws and says so" % [where, id, view],
					ex.ui.view.visible and ex.last_status == "" and ex.ui.caption.text.contains(want),
					ex.last_status + " | " + ex.ui.caption.text)
			if id == "temperature":
				ex.pick(10.0, 20.0)
				await _frames(2)
				_report("%s: a click gives the model cell's value (%s view)" % [where, view],
						ex.ui.point.text.contains("Model cell at") and ex.ui.point.text.contains("°C"), ex.ui.point.text)
	await _check_ground(where)
	ex.select_map(keep_map)
	ex.pick(10.0, 20.0)
	await _frames(2)
	var chart_ok: bool = not ex.ui.chart.visible or (ex.picked != null and ex._has_monthly_climate())
	_report(where + ": the chart box is shown only with a climate to draw", chart_ok,
			"chart visible %s, monthly climate %s" % [ex.ui.chart.visible, ex._has_monthly_climate()])
	if ex.archive == null:
		var t: String = ex.ui.present.text
		_report(where + ": live: the present values replace the chart (never an empty box)",
				not ex.ui.chart.visible and ex.ui.present_box.visible == (t != "") and (not host.known_fields.has("tas") or t.contains("temperature")), t)
	if keep_pick == null:
		ex._forget_pick()


## The drawn-ground view (question 197): offered only where the run has a heightmap and the
## model's lapse rate; it changes the temperature map over mountains, says how in the caption,
## corrects the point chart to the ground's height, keeps a clicked cell's value the model's,
## and switching back gives the model's surface again.
func _check_ground(where: String) -> void:
	var ex = host.explorer
	if ex.archive == null:
		return
	var possible: bool = bool(ex.info.get("ground_possible", false))
	ex.select_map("temperature")
	await _frames(1)
	_report(where + ": the drawn-ground view is offered only where it can be drawn",
			ex.ui.view.is_item_disabled(2) == not possible, "possible %s" % possible)
	if not possible or ex.reasons.get("temperature", "") != "":
		return
	ex.set_view(0)
	await _frames(2)
	var off: Dictionary = ex.archive.get_point(28.6, 86.9)
	var cell_off: Dictionary = ex.archive.get_cell("temperature", ex.scale, ex.index, false, 28.6, 86.9)
	ex.set_view(2)
	await _frames(2)
	var on: Dictionary = ex.archive.get_point(28.6, 86.9)
	var cell_on: Dictionary = ex.archive.get_cell("temperature", ex.scale, ex.index, false, 28.6, 86.9)
	_report(where + ": drawn ground: the view draws and says so",
			ex.ground and ex.ui.view.selected == 2 and ex.last_status == "" and ex.ui.caption.text.contains(ex.VIEW_GROUND),
			ex.last_status + " | " + ex.ui.caption.text)
	var t_off: PackedFloat64Array = off.get("t", PackedFloat64Array())
	var t_on: PackedFloat64Array = on.get("t", PackedFloat64Array())
	_report(where + ": drawn ground: the point chart is at the ground's height (Himalaya colder than the model's surface)",
			on.has("ground") and not off.has("ground") and t_on.size() == 12 and t_off.size() == 12
			and float(on["ground"]) > float(on["orography"]) and t_on[6] < t_off[6],
			"ground %s m, model %s m, July %s against %s" % [on.get("ground"), on.get("orography"), t_on[6] if t_on.size() > 6 else "-", t_off[6] if t_off.size() > 6 else "-"])
	_report(where + ": drawn ground: a clicked cell's value stays the model's",
			cell_on.get("value") == cell_off.get("value"), "%s %s" % [cell_on.get("value"), cell_off.get("value")])
	ex.set_view(0)
	await _frames(2)
	var back: Dictionary = ex.archive.get_point(28.6, 86.9)
	_report(where + ": drawn ground off: the model's surface again",
			not ex.ground and not back.has("ground") and back.get("t") == off.get("t"), "")


## The start page: recommended entries (at least the committed live cases), each saying which
## maps it lacks; a case whose input file is missing is listed apart with the file named, and
## cannot start.
func _check_start(where: String) -> void:
	var sp = host.start_page
	var n: int = sp.ui.runs.get_root().get_child_count() if sp.ui.runs.get_root() else 0
	_report(where + ": start page lists saved runs and live cases",
			n > 0 and sp.cases.size() > 0, "%d runs, %d cases in %s" % [n, sp.cases.size(), sp.runs_dir])
	# ruling 4: each run says which months it covers and whether it has currents, winds and
	# weather
	var nobad := []
	var it: TreeItem = sp.ui.runs.get_root().get_first_child() if sp.ui.runs.get_root() else null
	while it != null:
		var r: Dictionary = sp.runs[it.get_metadata(0)]
		var txt := it.get_text(3)
		var ok: bool = txt.contains("winds") and txt.contains("currents") and r["months"] != "" \
				and txt.begins_with(r["months"]) and (r["weather_hours"] <= 0.0 or txt.contains("weather every"))
		if not ok:
			nobad.append("%s: %s" % [r["name"], txt])
		it = it.get_next()
	_report(where + ": every run says its months, winds, currents and weather", nobad.is_empty(),
			"; ".join(nobad.slice(0, 3)))
	var cases_rec := 0
	var bad := []
	for r in sp.recommended:
		cases_rec += 1 if r["kind"] == "case" else 0
		if r["error"] != "":
			bad.append("%s: %s" % [r["title"], r["error"]])
	_report(where + ": recommended list with the live cases, every entry opens",
			cases_rec == 3 and bad.is_empty(), "%d entries; %s" % [sp.recommended.size(), "; ".join(bad)])
	var name := "bench/humid/t21_mixed_snow_trig080"
	var blocked_names := []
	for c in sp.blocked:
		blocked_names.append(c["name"])
	var runnable := false
	for c in sp.cases:
		runnable = runnable or c["name"] == name
	var earth := "reference/derived/earth_heightmap.npy"
	var here: bool = FileAccess.file_exists(host.repo_root.path_join(earth)) or host.args.has("data-root") \
			and FileAccess.file_exists(host._run_dir_path(host.args["data-root"]).path_join(earth))
	if here:
		_report(where + ": %s starts with the reference data found" % name, runnable and not blocked_names.has(name), "")
	else:
		var named := false
		for c in sp.blocked:
			if c["name"] == name:
				named = "; ".join(c["missing"]).contains(earth)
		_report(where + ": %s is listed apart with the missing file named" % name, named and not runnable,
				"blocked: %s" % ", ".join(blocked_names.slice(0, 5)))


## A tidally locked run, centred on the star, in both views, on the map and the globe: a
## click at the substellar point and one on the night side (its antipode) land on the place
## clicked (screen → place → screen), name the model cell nearest to that place, and the
## day-side cell is much warmer than the night-side one (a map shifted by 180° fails here,
## which a round trip alone would not see). On the globe the substellar point is in the
## middle of the disc (owner, 2026-12-17).
func _check_locked_clicks(where: String) -> void:
	var ex = host.explorer
	var keep := [ex.map_id, ex.projection, ex.smooth, ex.picked]
	host.get_window().size = SIZES[0]
	await _frames(3)
	ex.select_map("temperature")
	# half a grid spacing (nlon = 3T + 1 rounded up to the grid), with a margin
	var half: float = 180.0 / (3 * int(ex.info.truncation) + 1) * 1.05
	var star: Vector2 = ex.star
	for proj in [1, 0]:
		ex.set_projection(proj)
		await _frames(3)
		for sm in [false, true]:
			ex.set_smooth(sm)
			await _frames(2)
			var what := "%s, %s view" % ["map" if proj == 1 else "globe", "smooth" if sm else "model grid"]
			var vals := []
			for night in [false, true]:
				var tgt := Vector2(-star.x, wrapf(star.y + 180.0, -180.0, 180.0)) if night else star
				ex.far_side = night and proj == 0  # the globe shows one side at a time
				ex._centre_view()
				await _frames(2)
				var label := "%s: %s at %s" % [what, "night side" if night else "substellar point", ex._where(tgt.x, tgt.y)]
				var scr = host.lat_lon_to_screen(tgt.x, tgt.y)
				if scr == null:
					_report(where + ": " + label + ": on screen", false, "")
					continue
				if proj == 0 and not night:
					var mid: Vector2 = host.camera.unproject_position(Vector3.ZERO)
					_report(where + ": globe: the substellar point in the middle of the disc",
							scr.distance_to(mid) < 3.0, "%s vs %s" % [scr, mid])
				var ll = host._pick_lat_lon(scr)
				var back: bool = ll != null and absf(ll.x - tgt.x) < 1.0 and absf(wrapf(ll.y - tgt.y, -180.0, 180.0)) < 1.0
				if not back:
					_report(where + ": " + label + ": click lands on the place", false, str(ll))
					continue
				ex.pick(ll.x, ll.y)
				await _frames(1)
				var c: Dictionary = ex.archive.get_cell("temperature", ex.scale, ex.index, false, ll.x, ll.y)
				var near: bool = absf(c["lat"] - tgt.x) <= half and absf(wrapf(c["lon"] - tgt.y, -180.0, 180.0)) <= half
				_report(where + ": " + label + ": the click names the nearest model cell", near
						and ex.ui.point.text.contains("Model cell at %s" % ex._where(c["lat"], c["lon"])),
						"%s; cell %.2f, %.2f" % [ex.ui.point.text, c["lat"], c["lon"]])
				vals.append(float(c["value"]))
			if vals.size() == 2:
				_report(where + ": %s: day-side cell much warmer than night side" % what,
						vals[0] > vals[1] + 20.0, "%.1f vs %.1f" % vals)
	ex.far_side = false
	ex._centre_view()
	ex.set_smooth(keep[2])
	ex.set_projection(keep[1])
	ex.select_map(keep[0])
	if keep[3] == null:
		ex._forget_pick()
	await _frames(2)


## Places where the drawn ocean currents are compared with the run's saved numbers (owner,
## 2026-12-17, part C): name, lat, lon.
const CURRENT_PLACES := [
	["Gulf Stream off Cape Hatteras", 35.0, -74.0], ["Gulf Stream", 38.0, -68.0],
	["Gulf Stream extension", 40.0, -55.0], ["Kuroshio", 34.0, 140.0],
	["equatorial Pacific", 0.0, -140.0], ["western equatorial Pacific", 0.0, 170.0],
	["equatorial Atlantic", 0.0, -20.0], ["Drake Passage", -57.0, -65.0],
	["Agulhas", -36.0, 25.0], ["North Pacific gyre", 30.0, -150.0],
]


## A run with its own ocean currents: at each place of CURRENT_PLACES, in both layers, the
## drawn flow (the image the dots follow, at the pixel of the cell centre) points the way
## of the saved uo, vo of that model cell (within 10°, where the cell moves faster than
## 1 cm/s) and has its speed (within 10 %: the pixel lies up to half a pixel from the cell
## centre, and the speed changes fast near coasts). Prints the numbers for the report.
func _check_currents(where: String) -> void:
	var ex = host.explorer
	if ex.archive == null or not ex._has_currents():
		return
	for layer in [false, true]:
		var kind := "layer" if layer else "mixed"
		if layer and not ex._has_currents("layer"):
			continue  # a slab ocean's Ekman current (P6a): no whole-layer flow
		var r: Dictionary = ex.archive.get_ocean(kind, 0, 0)
		if not r.has("image"):
			_report(where + ": currents (%s) drawn" % kind, false, ex.archive.get_last_error())
			continue
		var img: Image = r["image"]
		var bad := []
		for p in CURRENT_PLACES:
			var su: Dictionary = ex.archive.get_cell("raw:" + ("uo_layer" if layer else "uo"), 0, 0, false, p[1], p[2])
			var sv: Dictionary = ex.archive.get_cell("raw:" + ("vo_layer" if layer else "vo"), 0, 0, false, p[1], p[2])
			if su.is_empty() or sv.is_empty():
				bad.append("%s: no saved value (%s)" % [p[0], ex.archive.get_last_error()])
				continue
			var u0: float = su["value"]
			var v0: float = sv["value"]
			# the drawn flow at the pixel of the cell centre
			var x := int(floor(fposmod(su["lon"], 360.0) / 360.0 * img.get_width()))
			var y := int(floor((90.0 - su["lat"]) / 180.0 * img.get_height()))
			var c: Color = img.get_pixel(clampi(x, 0, img.get_width() - 1), clampi(y, 0, img.get_height() - 1))
			var s0 := Vector2(u0, v0).length()
			var s1 := Vector2(c.r, c.g).length()
			var dir0 := fposmod(rad_to_deg(atan2(u0, v0)), 360.0)
			var dir1 := fposmod(rad_to_deg(atan2(c.r, c.g)), 360.0)
			var d := absf(wrapf(dir1 - dir0, -180.0, 180.0))
			print("toyclim ui-check: currents %s, %s (cell %s): saved %.1f cm/s to %.0f°, drawn %.1f cm/s to %.0f°" % [
					kind, p[0], ex._where(su["lat"], su["lon"]), 100 * s0, dir0, 100 * s1, dir1])
			if s0 > 0.01 and (d > 10.0 or absf(s1 - s0) > 0.10 * s0):
				bad.append("%s: %.0f° off, %.1f vs %.1f cm/s" % [p[0], d, 100 * s1, 100 * s0])
		_report(where + ": drawn currents (%s) follow the saved numbers at %d places" % [kind, CURRENT_PLACES.size()],
				bad.is_empty(), "; ".join(bad))


## `--expect-maps=a,b`: these maps of the explorer must draw (not be greyed out) for the
## open run or case, at the year, every season and every month (part C: winds and ocean
## drift from monthly fields alone).
func _check_expected(where: String) -> void:
	var ex = host.explorer
	if not host.args.has("expect-maps") or ex.archive == null:
		return
	for id in str(host.args["expect-maps"]).split(","):
		var bad := []
		var keep: String = ex.map_id
		ex.map_id = id
		for s in 3:
			for i in [1, 4, 12][s]:
				if not ex.map_available(s, i):
					bad.append("%s %d" % [["year", "season", "month"][s], i])
		ex.map_id = keep
		_report(where + ": map %s draws at the year, every season and month" % id,
				ex.map_reason(id) == "" and bad.is_empty(), ex.map_reason(id) + " " + ", ".join(bad))


## Owner's rulings of 2026-12-17 on a saved run (checked once per run):
## 3. a period without all its months is never shown as that period: with a coverage note the
##    year, the seasons and months not covered, the classes, the heat chart and the planet's
##    vegetation are greyed out, the note is on the screen, the climate chart has no class
##    (`--expect-months=Jan,Feb`: the note names these months);
## 1. at "Now" the cloud map and a clicked place show clt_now where the run has it, and the
##    caption says which cover;
## 2. the smooth planet at "Now" is as bright as c τ / (τ + 7.7) of the cell's cover and cloud
##    water where the run saved cloud water;
## 4. the ocean map without saved currents is "Wind push on the sea (no currents saved)".
var rulings_done := false


func _check_rulings(where: String) -> void:
	var ex = host.explorer
	if rulings_done or ex.archive == null or host.mode != "explorer" or ex.expert_raw:
		return
	rulings_done = true
	var a = ex.archive
	var info: Dictionary = ex.info
	var note: String = info.get("coverage_note", "")
	var covered: Array = info.get("covered", [])
	if host.args.has("expect-months"):
		var want := "this run covers %s only" % " and ".join(str(host.args["expect-months"]).split(","))
		_report(where + ": the run's months are found", note == want, "'%s' against '%s'" % [note, want])
	var bad := []
	if note != "":
		for p in ["rainfall", "temperature", "clouds"]:
			if a.is_available(p, 0, 0, false):
				bad.append(p + " at the year")
			for s in 4:
				if a.is_available(p, 1, s, false) and not a.covers(1, s):
					bad.append("%s at season %d" % [p, s])
			for m in covered.size():
				if a.is_available(p, 2, m, false) and not covered[m]:
					bad.append("%s at month %d" % [p, m])
		if a.any_available("koppen", 0):
			bad.append("climate classes")
		if a.has_flow("heat", 0, 0):
			bad.append("heat chart")
		if not ex.reasons.get("climate", "").contains(note):
			bad.append("no reason for the classes")
		if not ex.ui.unavailable.text.contains(note):
			bad.append("the note is not on the screen")
		for s in 2:
			if ex._scale_has("planet", s, ex.wind_level):
				bad.append("planet at " + ["the year", "a season"][s])
		var pt: Dictionary = a.get_point(45.0, 10.0)
		if not pt.is_empty() and pt["koppen"] != "":
			bad.append("a class at a point")
	_report(where + ": periods without all their months are not shown (%s)" % (note if note != "" else "all months"),
			bad.is_empty(), "; ".join(bad))
	# 1 and 2: the first "Now" step with clt_now
	var nn: int = ex._scale_count(3)
	var i := -1
	for k in nn:
		if a.is_available("raw:clt_now", 3, k, false):
			i = k
			break
	if i >= 0:
		bad = []
		var c: Dictionary = a.get_cell("clouds", 3, i, false, 10.0, 10.0)
		var r: Dictionary = a.get_cell("raw:clt_now", 3, i, false, 10.0, 10.0)
		if a.cover_name(3, i) != "clt_now" or absf(c["value"] - 100.0 * r["value"]) > 1e-3:
			bad.append("cloud map %.3f against clt_now %.3f" % [c.get("value", -1.0), 100.0 * r.get("value", -1.0)])
		var keep := [ex.map_id, ex.scale, ex.index]
		ex.map_id = "clouds"
		ex.scale = 3
		ex.index = i
		ex.refresh()
		if not ex.ui.caption.text.contains(ex.COVER_NOW):
			bad.append("caption does not name clt_now")
		if not ex.ui.caption.text.contains(ex.VIEW_SMOOTH if ex.smooth else ex.VIEW_GRID):
			bad.append("caption lost the view sentence")
		if ex._anomaly_allowed():
			ex.anomaly = true
			ex.refresh()
			if not ex.ui.caption.text.contains(ex.COVER_ANOMALY) or ex.ui.caption.text.contains(ex.COVER_NOW):
				bad.append("anomaly caption does not name clt")
			ex.anomaly = false
		_report(where + ": at Now the cloud map shows clt_now and says so", bad.is_empty(), "; ".join(bad))
		if a.is_available("raw:clwvi", 3, i, false):
			var w: Dictionary = a.get_cell("raw:clwvi", 3, i, false, 10.0, 10.0)
			var b: Dictionary = a.get_cell("cloud_brightness", 3, i, false, 10.0, 10.0)
			var tau: float = 1.5 / (1000.0 * float(info.get("r_liquid", 10.0)) * 1e-6) * maxf(w["value"], 0.0)
			var want: float = 100.0 * clampf(r["value"], 0.0, 1.0) * tau / (tau + 7.7)
			ex.map_id = "planet"
			var keep_drawn: bool = ex.drawn["planet"]
			ex.drawn["planet"] = false
			ex.refresh()
			_report(where + ": smooth planet at Now as bright as c τ / (τ + 7.7)",
					absf(b.get("value", -1.0) - want) < 1e-3 and ex.ui.caption.text.contains(ex.CLOUD_BRIGHT),
					"%.3f against %.3f" % [b.get("value", -1.0), want])
			ex.drawn["planet"] = keep_drawn
		ex.map_id = keep[0]
		ex.scale = keep[1]
		ex.index = keep[2]
		ex.refresh()
	# 4
	var oi: int = ex.order.find("ocean")
	if oi >= 0:
		var t: String = ex.ui.maps.get_item_text(oi)
		var cur: bool = ex._has_currents()
		_report(where + ": the ocean map's name says whether currents are saved",
				t == ("Ocean currents" if cur else "Wind push on the sea (no currents saved)"), t)


var playback_done := false


## Smooth playback at "Now" (owner, 2026-12-17, PR B), once per saved run with "Now" steps:
## the play moves between saved hours with the hours prepared ahead, says that it interpolates,
## and a pause lands on a saved hour with nothing mixed in. (The pictures themselves are
## compared with --play-check, which needs a display.)
func _check_playback(where: String) -> void:
	var ex = host.explorer
	if playback_done or ex.archive == null or host.mode != "explorer" or ex.expert_raw:
		return
	if ex._scale_count(3) < 3 or ex.reasons.get("winds", "") != "":
		return
	playback_done = true
	var was := [ex.map_id, ex.scale, ex.index]
	ex.select_map("winds")
	ex.scale = 3
	ex.index = 0
	ex.refresh()
	ex.play.threads = 2
	ex._toggle_play()
	var t0 := Time.get_ticks_msec()
	var between := false
	var moved := false
	while Time.get_ticks_msec() - t0 < 20000 and not (between and moved):
		await _frames(1)
		var p = ex.play
		between = between or (p.kind != "" and p.f > 0.0 and p.f < 1.0
				and ex.ui.period.text.contains("between saved hours: interpolated")
				and ex.ui.caption.text.contains(p.BETWEEN))
		moved = moved or ex.index > 0
	_report(where + ": playback moves between saved hours, prepared ahead", between and moved,
			"kind '%s', index %d, f %.2f, label '%s'" % [ex.play.kind, ex.index, ex.play.f, ex.ui.period.text])
	ex._toggle_play()
	await _frames(2)
	var mixed: float = ex.globe_mat.get_shader_parameter("play_mix")
	_report(where + ": a pause lands on a saved hour", ex.play.kind == "" and mixed == 0.0
			and not ex.ui.period.text.contains("between") and not ex.ui.caption.text.contains(ex.play.BETWEEN),
			"kind '%s', mix %.2f, label '%s'" % [ex.play.kind, mixed, ex.ui.period.text])
	ex.select_map(was[0])
	ex.scale = was[1]
	ex.index = was[2]
	ex.refresh()


## The H and L marks (owner's complaint of 2026-12-21, "the letters pulsate"): between two
## saved hours a mark found in both moves at full strength, the others fade out and in, a
## low never turns into a high; with a saved run at "Now" the legend says how they were
## found.
func _check_marks(where: String) -> void:
	var ex = host.explorer
	var a := PackedFloat64Array([10.0, 20.0, 1010.0, 0.0, 40.0, 100.0, 1030.0, 1.0])
	var b := PackedFloat64Array([10.0, 22.0, 1008.0, 0.0, -30.0, 0.0, 1020.0, 1.0])
	var m: Array = ex.fade_marks(a, b, 0.25, ex.MARK_MATCH_DEG)
	var ok: bool = m.size() == 3 and m[0][4] == 1.0 and absf(m[0][1] - 20.5) < 1e-9 \
			and absf(m[0][2] - 1009.5) < 1e-9 and absf(m[1][4] - 0.75) < 1e-9 and absf(m[2][4] - 0.25) < 1e-9
	var lh: Array = ex.fade_marks(PackedFloat64Array([0.0, 0.0, 1000.0, 0.0]),
			PackedFloat64Array([0.0, 1.0, 1020.0, 1.0]), 0.5, ex.MARK_MATCH_DEG)
	ok = ok and lh.size() == 2 and lh[0][4] == 0.5 and lh[1][4] == 0.5
	# across the date line, and no mix: as before
	var w: Array = ex.fade_marks(PackedFloat64Array([0.0, 359.0, 1000.0, 0.0]),
			PackedFloat64Array([0.0, 1.0, 1000.0, 0.0]), 0.5, ex.MARK_MATCH_DEG)
	ok = ok and w.size() == 1 and absf(w[0][1] - 360.0) < 1e-9
	var still: Array = ex.fade_marks(a, PackedFloat64Array(), 0.0, ex.MARK_MATCH_DEG)
	ok = ok and still.size() == 2 and still[0][4] == 1.0 and still[1][4] == 1.0
	_report(where + ": H and L marks move or fade between hours", ok, str(m))
	if ex.archive == null or host.mode != "explorer" or ex.expert_raw or ex.reasons.get("winds", "") != "" \
			or ex._scale_count(3) < 1:
		return
	var was := [ex.map_id, ex.scale, ex.index, ex.wind_level]
	ex.select_map("winds")
	ex.wind_level = "surface"
	ex.scale = 3
	ex.index = 0
	ex.refresh()
	if ex.centres.size() > 0:
		var shown := false
		for c in ex.ui.legend.get_children():
			if c is Label and not c.is_queued_for_deletion() and c.text == ex.centre_note:
				shown = true
		_report(where + ": the legend says how the H and L marks are found",
				shown and ex.centre_note.begins_with("H and L: centres"), ex.centre_note)
	ex.map_id = was[0]
	ex.scale = was[1]
	ex.index = was[2]
	ex.wind_level = was[3]
	ex.refresh()


## The checks at both window sizes; the window is left at the first size.
func check(where: String) -> void:
	_check_marks(where)
	_check_rulings(where)
	await _check_playback(where)
	_check_maps(where)
	await _check_views(where)
	await _check_planet(where)
	_check_currents(where)
	_check_expected(where)
	if host.mode == "start":
		_check_start(where)
	for s in SIZES:
		host.get_window().size = s
		await _frames()
		_check_layout(where)
	host.get_window().size = SIZES[0]
	await _frames()


func _tab() -> void:
	var key := InputEventKey.new()
	key.keycode = KEY_TAB
	key.pressed = true
	host._handle_key(key)
	await _frames()


## Pick a case in the Expert panel's case list, as a user would.
func _change_case(name: String) -> void:
	var box: OptionButton = host.ui.get("case")
	if box == null:
		_report("change case to %s: case list present" % name, false)
		return
	for i in box.item_count:
		if box.get_item_text(i) == name:
			box.select(i)
			box.item_selected.emit(i)
			await _frames(6)
			return
	_report("change case to %s: case in the list" % name, false)


## The whole sequence; returns the number of failures.
func run(label: String) -> int:
	await _frames(6)
	await check(label + ", after start")
	await _tab()
	await check(label + ", after Tab")
	await _tab()
	await check(label + ", after Tab twice")
	await _change_case("core/williamson6")
	await check(label + ", case changed to core/williamson6")
	await _change_case("worlds/testworld_t21")
	await check(label + ", case changed to worlds/testworld_t21")
	await _tab()
	await check(label + ", case changed, then Tab")
	# a case whose input file is missing does not load, and the message names the file
	if not FileAccess.file_exists(host.repo_root.path_join("reference/derived/earth_heightmap.npy")) \
			and not host.args.has("data-root"):
		var ok: bool = host.model.load_config(host._case_path("bench/humid/t21_mixed_snow_trig080"), 0, 0)
		var err: String = host.model.get_last_error()
		_report(label + ": a case with a missing input file does not start and names the file",
				not ok and err.contains("earth_heightmap.npy"), err)
	print("toyclim ui-check: %s: %d failed" % [label, failures])
	return failures


## The live maps of the viewer's cases after two model days: every map either has data or is
## greyed out, and only ocean drift and climate classes (and relief on an ocean world) are.
func live_maps(cases: Array) -> int:
	var ex = host.explorer
	for c in cases:
		if not host.open_case(c, true):
			_report("%s: loads" % c, false, host.ui.error.text)
			continue
		host.model.set_steps_per_second(0.0)
		host.model.run()
		var t0 := Time.get_ticks_msec()
		while host.model.get_time_days() < 2.0 and Time.get_ticks_msec() - t0 < 300000:
			await _frames(10)
		host.model.pause()
		await _frames(6)
		var days: float = host.model.get_time_days()
		_report("%s: ran 2 model days" % c, days >= 2.0, "%.2f days" % days)
		var allowed := ["ocean", "climate"]
		if not ex.live_has_relief:
			allowed.append("relief")
		var bad := []
		var greyed := []
		for id in ex.order:
			if ex.reasons.get(id, "") != "":
				greyed.append(id)
				if not allowed.has(id):
					bad.append("%s greyed: %s" % [id, ex.reasons[id]])
				continue
			ex.select_map(id)
			var waited := 0
			while waited < 40 and (ex.last_status != "" or ex.live_note.begins_with("Waiting")):
				await _frames(2)
				ex.refresh()
				waited += 1
			if ex.last_status != "" or ex.live_note != "":
				bad.append("%s: %s%s" % [id, ex.last_status, ex.live_note])
				continue
			var f: String = ""
			if ex.LIVE_FIELDS.has(id):
				f = ex.LIVE_FIELDS[id][0]
			elif ex.defs[id].style == "winds":
				f = "uas"
			if f != "":
				var n: int = host.model.get_level_count(f)
				var r: Vector2 = host.model.get_field_range(f, n - 1 if f == "rh" else 0) if n > 0 else Vector2.ZERO
				if not r.y > r.x:
					bad.append("%s: %s has no values (%s)" % [id, f, r])
		_report("%s after %.1f days: every live map fills in but %s" % [c, days, ", ".join(allowed)], bad.is_empty(),
				"; ".join(bad) + " (greyed: %s)" % ", ".join(greyed))
	print("toyclim ui-check: live maps: %d failed" % failures)
	return failures


## The page "Locked world" with the first world of --worlds-dir: layout, a click off the equator, the stars that cannot
## be chosen, and the case: written, opened paused, with the star and its light where the page said, over 0°, 0° E too.
func locked_world() -> int:
	var lw = host.locked
	host.show_start()
	await _frames(6)
	var found: Array = lw.list_worlds()
	_report("locked world: the start page lists the worlds", found.size() > 0 and host.start_page.ui.worlds.get_child_count() == found.size(), "%d" % found.size())
	if found.is_empty():
		return failures
	host.start_page.ui.worlds.get_child(0).pressed.emit()
	await _frames(6)
	_report("locked world: a world opens the page", host.mode == "locked", host.start_page.ui.status.text)
	for s in SIZES:
		host.get_window().size = s
		await _frames()
		_check_layout("locked world")
	host.get_window().size = SIZES[0]
	await _frames()
	_report("locked world: no star before a place is chosen", lw.ui.make.disabled and lw.globe_mat.get_shader_parameter("star_on") == false)
	for i in lw.stars.size():
		var s: Dictionary = lw.stars[i]
		var file: String = {"sun": "cases/data/spectra/sun_tsis1_hsrs.txt", "trappist1": "reference/spectra/trappist1_btsettl_2600.txt", "adleo": "reference/spectra/adleo.txt"}.get(s["id"], "")
		var there: bool = file == "" or FileAccess.file_exists(host.repo_root.path_join(file)) \
				or host.args.has("data-root") and FileAccess.file_exists(host._run_dir_path(host.args["data-root"]).path_join(file))
		var open_: bool = there and s["id"] != "adleo"
		_report("locked world: %s %s" % [s["id"], "can be chosen" if open_ else "is grey, with the reason"],
				lw.ui.star.is_item_disabled(i) != open_ and (there or s["reason"].contains(file)) and (open_ or lw.ui.star_missing.text.contains(s["reason"])), s["reason"])
	for p in [Vector2(35.0, 40.0), Vector2(0.0, 0.0)]:
		for proj in [0, 1]:
			lw.set_projection(proj)
			host.set_view_lon(p.y)
			await _frames(3)
			var at = host.lat_lon_to_screen(p.x, p.y)
			for down in [true, false]:
				var e := InputEventMouseButton.new()
				e.button_index = MOUSE_BUTTON_LEFT
				e.position = at
				e.pressed = down
				host._unhandled_input(e)
			var off: float = absf(lw.picked.x - p.x) + absf(wrapf(lw.picked.y - p.y, -180.0, 180.0))
			_report("locked world: a click at %s, %s lands there" % [p, "map" if proj == 1 else "globe"], off < 1.0, str(lw.picked))
		lw.pick(p.x, p.y)
		lw.ui.put.pressed.emit()
		_report("locked world: the star over 0°, %d° E, and the page says so" % p.y, lw.globe_mat.get_shader_parameter("star_lat") == 0.0
				and lw.globe_mat.get_shader_parameter("star_lon") == p.y and lw.globe_mat.get_shader_parameter("sun_mode") == 1
				and lw.ui.place.text.contains("over 0°, %.1f° E" % p.y) and lw.ui.place.text.contains("over the equator only") == (p.x != 0.0)
				and (p.x == 0.0 or lw.ui.place.text.contains("stands 55° above")), lw.ui.place.text)
		var light: float = lw.ui.light.value
		lw.ui.make.pressed.emit()
		await _frames(6)
		_report("locked world: the case opens in the Explorer, paused", host.mode == "explorer" and not host.model.is_running()
				and host.model.get_step() == 0, lw.ui.status.text)
		if host.mode != "explorer":
			return failures
		var ex = host.explorer
		_report("locked world: there the star and its light stand over the same place, %d W/m²" % light, ex.star == Vector2(0.0, p.y)
				and ex.globe_mat.get_shader_parameter("sun_mode") == 1 and absf(ex.globe_mat.get_shader_parameter("sun_lon") - p.y) < 1e-6, str(ex.star))
		host.open_locked(found[0]["heightmap"])
		await _frames()
	# a small star's numbers reach the case as typed
	lw._select_star(lw.stars.map(func(s): return s["id"]).find("blackbody"))
	lw.ui.luminosity.get_line_edit().text_submitted.emit("0.000553")
	await _frames()
	lw.pick(0.0, 40.0)
	lw.put_star()
	var text := FileAccess.get_file_as_string(lw.world_data.write_case(lw.asked()))
	_report("locked world: a luminosity of 0.000553 is written as typed", text.contains("\nluminosity = 0.000553\n"), str(lw.ui.luminosity.value))
	# the turned world: the height that was at the place lies under the star, the choices stay, the turn is made once
	_report("locked world: no turn is offered on the equator", not lw.ui.turn.visible)
	# inside one pixel of the test world's 1° map, and of the 0.25° map after the turn
	var at := Vector2(35.4, 215.4)
	for again in ["", " again"]:
		host.open_locked(found[0]["heightmap"])
		lw._select_star(lw.stars.size() - 1)
		lw.ui.luminosity.value = 0.000553
		lw._select_sea(50)
		lw.pick(at.x, at.y)
		lw.put_star()
		var before: float = lw.world_data.get_relief_image(360, 180).get_pixel(215, 54).r
		lw.ui.turn.pressed.emit()
		await _frames(6)
		_report("locked world: the turned world opens%s, star over the place" % again, host.mode == "locked" and lw.ui.status.text == ""
				and lw.world_data.get_name() == "%s_turned_35N_215E" % found[0]["name"] and lw.chosen == Vector2(0.0, at.y) and not lw.ui.turn.visible, lw.world_data.get_name() + lw.ui.status.text)
		var after: float = lw.world_data.get_relief_image(1440, 720).get_pixel(861, 360).r
		_report("locked world: the place's own height lies there", after == before, "%.1f and %.1f m" % [before, after])
		_report("locked world: star and sea stay as chosen", lw.sea == 50 and lw.stars[lw.star_index]["id"] == "blackbody" and is_equal_approx(lw.ui.luminosity.value, 0.000553))
		_report("locked world: the start page lists one new world", lw.list_worlds().size() == found.size() + 1)
	lw.ui.make.pressed.emit()
	await _frames(6)
	_report("locked world: a case of the turned world opens", host.mode == "explorer" and host.explorer.star.is_equal_approx(Vector2(0.0, at.y)), lw.ui.status.text)
	print("toyclim ui-check: locked world: %d failed" % failures)
	return failures
