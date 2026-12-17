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
		var ok: bool = ex.star != null and on and near.call(c0, sl if not ex.far_side else sl + 180.0) \
				and near.call(rad_to_deg(host.pivot.rotation.y), c0) and ex.ui.side.visible
		_report(where + ": tidally locked: centred on the substellar point, marks on", ok,
				"star %s, centre %.2f, globe %.2f" % [ex.star, c0, rad_to_deg(host.pivot.rotation.y)])
		ex.ui.side.pressed.emit()
		await _frames(2)
		var turned: bool = near.call(host.view_lon, c0 + 180.0)
		ex.ui.side.pressed.emit()
		await _frames(2)
		_report(where + ": tidally locked: the side button turns to the other side and back",
				turned and near.call(host.view_lon, c0), "%.2f" % host.view_lon)
		_report(where + ": tidally locked: the caption names the substellar point",
				ex.ui.caption.text.contains("substellar point"), ex.ui.caption.text)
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


## The checks at both window sizes; the window is left at the first size.
func check(where: String) -> void:
	_check_maps(where)
	await _check_planet(where)
	if host.mode == "start":
		var n: int = host.start_page.ui.runs.get_root().get_child_count() if host.start_page.ui.runs.get_root() else 0
		_report(where + ": start page lists saved runs and live cases",
				n > 0 and host.start_page.cases.size() > 0,
				"%d runs, %d cases in %s" % [n, host.start_page.cases.size(), host.start_page.runs_dir])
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
	print("toyclim ui-check: %s: %d failed" % [label, failures])
	return failures
