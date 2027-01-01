extends Node3D
## toyclim viewer (SPEC.md §7): runs a case live through the ClimateModel GDExtension and
## shows one field on a globe or a flat map. The scene is built in code; the model logic
## lives in Rust, this script only moves images to textures and handles the UI.
##
## Five screens, each a panel on the left (exactly one is shown): the start page
## (start_page.gd: saved runs and live cases with maps), the Explorer (named maps, timeline,
## point view; SPEC.md P9, explorer/explorer.gd) and Expert (every field and level, the M3
## viewer). Tab switches between Explorer and Expert where the case has explorer maps. The fourth is
## the plate history of a generated world (SPEC.md P10, G5; history/history.gd), the fifth "Locked world"
## (locked_world.gd): place and star of a tidally locked planet.
##
## Command line (after `--`):
##   (nothing): the start page; in headless mode the default case williamson6 (M3 check)
##   --runs-dir=<folder with saved runs for the start page>   default: out/ of the repository
##   --data-root=<folder>: case input files (heightmaps, prescribed SST) are also looked up
##     there, e.g. the main checkout that holds the git-ignored reference/derived/
##   --case=<name in cases/ (any subfolder) or path to .toml>: run a case live
##   --run-dir=<saved run directory>: play back a saved run in the Explorer (no live model)
##   --field=<name>  --level=<n>  --run  --sps=<model steps per second, 0 = max>
##   --map (start in the flat map view)   --expert (start in Expert mode)
##   Explorer: --map-id=<planet|rainfall|temperature|humidity|climate|relief|clouds>
##     --scale=<year|season|month|now> --index=<n> --anomaly --alt
##     --projection=<globe|map|equal-area> --pick=<lat>,<lon> --raw=<var>
##     --far-side (tidally locked planet: the side away from the star)
##     --ocean-layer (ocean currents: the whole moving layer instead of the surface layer)
##     --view=<smooth|grid> (smooth: interpolated, the default; grid: the model cells)
##     --look=<lat>,<lon> (the place in the middle of the globe), --zoom=<camera distance in
##     planet radii, 1.3 (closest, as the mouse wheel) to 10>
##   --screenshot=<png path> [--after=<seconds, default 3>]: save the window and quit
##   --open-all (start page: open "All runs" and "All cases"), --scroll=<px> (scroll the left
##     panel before a screenshot)
##   --view=<smooth|grid|drawn>: the view (drawn: drawn detail, invented; "Now" only)
##   --detail-check [--index=<n>]: with --run-dir and a display (not headless): the drawn
##     detail's shader against the CPU (cover within 0.02) and its cost per frame
##     (detail_check.gd); exit code 1 on a failure
##   --play-check [--seconds=20] [--skip=<s>] [--index=<n>] [--play-cases=winds,planet,clouds,rain]
##     [--play-csv=<path>]: with --run-dir and a display: frame times while "Now" plays
##     (play_check.gd; measures only)
##   --history=<world folder made with `toyclim world generate --history`>: its plate history; with
##     --layer=<relief|plates|crust|crust_age|seafloor_age|belts> --myr=<time> --play --motion
##     (arrows) --no-edges --no-hotspots --projection= --look=
##     --zoom= --pick= as above
##   --history-check, --history-fps, --history-frames=<folder>: see history_check.gd
##   --locked=<world of --worlds-dir, by name>: the page "Locked world"; with --star=<sun|trappist1|blackbody>
##     --pick=<lat>,<lon> (the star's place) --light=<W/m²> --sea=<1|50> --make-case (write the case and
##     open it) --turn (first turn the world so that the place lies on the equator)
##     --projection= --look= --zoom= as above
##   --worlds-dir=<folder with worlds for the start page>   default: worlds/ of the repository
##   --locked-check: headless check of the page "Locked world"; writes cases into --worlds-dir (ui_check.gd)
##   --ui-check: headless layout check of the left side (ui_check.gd, scripts/viewer_check)
## In headless mode (`--headless`) the model runs at once and progress is printed every
## second, which is the M3 check: godot4 --headless --path godot --quit-after 600.
## With --run-dir in headless mode every Explorer map is drawn at every time scale and
## the result printed (the saved-run playback check); the exit code is 1 on a failure.

const DEFAULT_CASE := "williamson6"
## First match is shown after loading a case.
const PREFERRED_FIELDS := ["h", "tas", "ts", "t850", "vor", "t"]
## Fields shown with a diverging colormap and a range symmetric about zero.
const SIGNED_FIELDS := ["vor", "div", "u", "v", "eta", "pv", "u850", "v850", "u250",
	"vor850", "uas", "vas", "omega", "q_flux", "surface_heat", "shf", "lhf"]
const SPEEDS := [0.0, 3000.0, 1000.0, 300.0, 100.0, 30.0, 10.0, 3.0, 1.0]
## Margin around the left panels; their width; where the map and timeline begin.
const MARGIN := 8.0
const LEFT_W := 318.0
const CONTENT_LEFT := MARGIN + LEFT_W + 8.0

var model: Node
var repo_root: String
var headless := false
var args := {}

var field := ""
var level := 0
var known_fields := PackedStringArray()
var field_tex: ImageTexture
var globe_mat: ShaderMaterial
var map_mat: ShaderMaterial
var cmap_seq: GradientTexture1D
var cmap_div: GradientTexture1D
var vrange := Vector2(0, 1)

var pivot: Node3D
var camera: Camera3D
var globe: MeshInstance3D
var map_rect: TextureRect
var ui := {}
var ui_layer: CanvasLayer
var expert_panel: ScrollContainer
var dragging := false
## Longitude at the centre of the explorer's flat map and the globe's start view (degrees;
## the explorer centres tidally locked planets on the substellar point).
var view_lon := 0.0
var view_lat = null  # latitude to keep in the middle of the globe's disc, or null
var press_pos := Vector2.ZERO
var explorer: Node
var explorer_on := false
var history: Node  # history/history.gd
var locked: Node  # locked_world.gd
var start_page: Node
## "start", "explorer", "expert", "history" or "locked": which left panel is shown (_set_mode).
var mode := ""
## Expert view: flat map instead of the globe.
var expert_map := false
var case_loaded := false
var placeholder_2x1: ImageTexture

var start_step := -1
var last_print_ms := 0


func _ready() -> void:
	headless = DisplayServer.get_name() == "headless"
	repo_root = ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	args = _parse_args()
	if not ClassDB.class_exists("ClimateModel"):
		push_error("toyclim extension not loaded; build it with ./run")
		get_tree().quit(1)
		return
	model = ClassDB.instantiate("ClimateModel")
	add_child(model)
	# case inputs are also looked up under the data root (e.g. the main checkout's
	# git-ignored reference/derived/ from a worktree)
	model.set_data_root(_run_dir_path(args["data-root"]) if args.has("data-root") else "")
	print("toyclim viewer: ", model.version(), ", Godot ", Engine.get_version_info().string)
	_build_scene()
	_build_ui()
	explorer = load("res://explorer/explorer.gd").new()
	add_child(explorer)
	explorer.setup(self, ui_layer, cmap_seq, cmap_div)
	history = load("res://history/history.gd").new()
	add_child(history)
	history.setup(self, ui_layer)
	locked = load("res://locked_world.gd").new()
	add_child(locked)
	locked.setup(self, ui_layer)
	start_page = load("res://start_page.gd").new()
	add_child(start_page)
	start_page.setup(self, ui_layer, _run_dir_path(args.get("runs-dir", "out")))
	if args.has("history"):
		if open_history(_run_dir_path(args["history"])):
			_apply_history_args()
		else:
			push_error("cannot open the history of %s: %s" % [args["history"], history.last_status])
			if headless or args.has("history-check") or args.has("history-fps") or args.has("history-frames"):
				get_tree().quit(1)
				return
			show_start()
			start_page.ui.status.text = "Cannot open %s: %s" % [args["history"], history.last_status]
	elif args.has("locked"):
		var problem: String = locked.open_by_name(args["locked"])
		if problem == "":
			problem = locked.apply_args(args)
		if problem != "":
			push_error(problem)
			if headless:
				get_tree().quit(1)
				return
			if mode == "":
				show_start()
				start_page.ui.status.text = problem
			else:
				locked.ui.status.text = problem
	elif args.has("run-dir"):
		if not open_run(_run_dir_path(args["run-dir"])):
			if headless:
				get_tree().quit(1)
				return
			show_start()
			start_page.ui.status.text = "Cannot open %s: %s" % [args["run-dir"], explorer.ui.status.text]
		else:
			_apply_explorer_args()
			if headless and not args.has("ui-check"):
				_playback_check()
				return
	elif args.has("case") or args.has("expert") or (headless and not args.has("ui-check") and not args.has("live-maps-check") and not args.has("locked-check")):
		# headless without arguments: the M3 check runs the default case
		var ok := open_case(args.get("case", DEFAULT_CASE), not args.has("expert"), false)
		if ok:
			if args.has("sps"):
				model.set_steps_per_second(float(args["sps"]))
			if headless or args.has("run"):
				model.run()
			if args.has("map") and mode == "expert":
				_toggle_view()
			if mode == "explorer":
				_apply_explorer_args()
		elif not headless:
			show_start()
			start_page.ui.status.text = "Cannot load %s: %s" % [args.get("case", DEFAULT_CASE), ui.error.text]
	else:
		show_start()
		if args.has("open-all"):
			# screenshots and checks: the "All runs" and "All cases" sections opened
			start_page.ui.all_runs.button_pressed = true
			start_page.ui.all_cases.button_pressed = true
	if args.has("scroll"):
		_scroll_left_panel(int(args["scroll"]))
	if args.has("screenshot"):
		_screenshot(args["screenshot"], float(args.get("after", 3.0)))
	if args.has("ui-check"):
		_ui_layout_check()
	elif mode == "history" and (args.has("history-check") or args.has("history-fps") or args.has("history-frames")):
		var script: GDScript = load("res://history_check.gd")
		if script == null or not script.can_instantiate():
			print("toyclim history-check: history_check.gd does not load")
			get_tree().quit(1)
			return
		var c = script.new(self)
		var bad: int
		if args.has("history-check"):
			bad = await c.run()
		elif args.has("history-fps"):
			bad = await c.fps()
		else:
			bad = await c.frames(_run_dir_path(args["history-frames"]))
		get_tree().quit(0 if bad == 0 else 1)
	elif args.has("detail-check"):
		var script: GDScript = load("res://detail_check.gd")
		if script == null or not script.can_instantiate():
			print("toyclim detail-check: detail_check.gd does not load")
			get_tree().quit(1)
			return
		var c = script.new(self)
		var bad: int = await c.run(int(args.get("index", 0)))
		get_tree().quit(0 if bad == 0 else 1)
	elif args.has("play-check"):
		var c = load("res://play_check.gd").new(self)
		var bad: int = await c.run()
		get_tree().quit(0 if bad == 0 else 1)
	elif args.has("locked-check"):
		var c = load("res://ui_check.gd").new(self)
		get_tree().quit(0 if await c.locked_world() == 0 else 1)
	elif args.has("live-maps-check"):
		var c = load("res://ui_check.gd").new(self)
		var bad: int = await c.live_maps(["viewer/testworld_t21", "viewer/ocean_planet_t21", "viewer/tidally_locked_t21"])
		get_tree().quit(0 if bad == 0 else 1)


## Screenshots: scroll the shown left panel down by `px` pixels shortly before the shot.
func _scroll_left_panel(px: int) -> void:
	await get_tree().create_timer(maxf(float(args.get("after", 3.0)) - 1.0, 0.1)).timeout
	var p: ScrollContainer = {"start": start_page.panel, "explorer": explorer.panel, "expert": expert_panel, "history": history.panel, "locked": locked.panel}.get(mode)
	if p != null:
		p.scroll_vertical = px


## The layout check of the left side (godot/ui_check.gd); exit code 1 on a failure.
func _ui_layout_check() -> void:
	var c = load("res://ui_check.gd").new(self)
	var label: String = "run " + args["run-dir"] if args.has("run-dir") else "case " + args.get("case", "(none)")
	var bad: int = await c.run(label)
	get_tree().quit(0 if bad == 0 else 1)


func _run_dir_path(d: String) -> String:
	if d.is_absolute_path():
		return d
	return repo_root.path_join(d)


func _apply_explorer_args() -> void:
	if args.has("raw"):
		explorer.raw_var = args["raw"]
		explorer.expert_raw = true
	if args.has("map-id"):
		explorer.map_id = args["map-id"]
	explorer.alt = args.has("alt") and explorer._has_relief()
	explorer.ocean_layer = args.has("ocean-layer")
	if args.has("far-side") and explorer.star != null:
		explorer.far_side = true
		explorer._centre_view()
	if args.has("scale"):
		explorer.scale = maxi(explorer.SCALES.find(args["scale"]), 0)
	explorer.index = int(args.get("index", 0))
	explorer.anomaly = args.has("anomaly")
	if args.has("wind-level"):
		if explorer.WIND_LEVELS.has(args["wind-level"]):
			explorer.wind_level = args["wind-level"]
		else:
			push_warning("--wind-level=%s: expected one of %s; keeping %s" % [args["wind-level"], explorer.WIND_LEVELS.keys(), explorer.wind_level])
	var proj := ["globe", "map", "equal-area"].find(args.get("projection", "globe"))
	explorer.set_projection(maxi(proj, 0))
	if args.has("view"):
		if explorer.drawn.has(explorer.map_id):
			explorer.drawn[explorer.map_id] = args["view"] == "drawn"
		explorer.smooth = args["view"] != "grid"
		if explorer.archive != null:
			explorer.archive.set_smooth(explorer.smooth)
	if explorer.archive == null and model != null and explorer_on:
		model.set_fields(explorer.live_fields())
	explorer.refresh()
	if args.has("pick"):
		var ll: PackedStringArray = args["pick"].split(",")
		explorer.pick(float(ll[0]), float(ll[1]))
	_apply_view_args()


## --look and --zoom, for the Explorer, the plate history and the locked world.
func _apply_view_args() -> void:
	if args.has("look"):
		var lk: PackedStringArray = args["look"].split(",")
		set_view_lon(float(lk[1]), float(lk[0]))
	if args.has("zoom"):
		# the globe camera's distance from the centre in planet radii: 1.3 is the closest the
		# mouse wheel goes, 10 the farthest
		camera.position.z = clampf(float(args["zoom"]), 1.3, 10.0)


## Headless check of a saved run: every map at every allowed scale (first and last index).
func _playback_check() -> void:
	var failures := 0
	var drawn := 0
	for id in explorer.order:
		explorer.map_id = id
		explorer.expert_raw = false
		var levels: Array = explorer.WIND_ORDER if explorer.defs[id].style == "winds" else [""]
		for lv in levels:
			if lv != "":
				explorer.wind_level = lv
			var name: String = id + ("" if lv == "" else ":" + lv)
			for s in explorer._allowed_scales():
				var n: int = explorer._scale_count(s)
				for i in ([0, n - 1] if n > 1 else [0]):
					if not explorer.map_available(s, i):
						print("toyclim explorer: %-12s %-6s %3d  n/a (no data in this run)" % [name, explorer.SCALES[s], i])
						continue
					explorer.scale = s
					explorer.index = i
					explorer.refresh()
					var ok: bool = explorer.last_status == ""
					drawn += 1
					if not ok:
						failures += 1
					print("toyclim explorer: %-12s %-6s %3d  %s" % [name, explorer.SCALES[s], i,
							"ok" if ok else "FAILED: " + explorer.last_status])
	explorer.wind_level = "surface"
	explorer.map_id = "rainfall"
	explorer.scale = 0
	explorer.index = 0
	explorer.refresh()
	explorer.pick(48.0, 10.0)
	print("toyclim explorer: point 48N 10E: ", explorer.ui.chart.header.replace("\n", " | "))
	# V1: meteogram and heat transport, where the run has them
	var n_now: int = explorer._scale_count(3)
	if n_now > 0 and explorer.archive.has_flow("meteogram", 3, n_now - 1):
		explorer.scale = 3
		explorer.index = n_now - 1
		explorer.refresh()
		explorer.pick(48.0, 10.0)
		var m: Dictionary = explorer.ui.meteo.d
		var ok: bool = m.has("days") and m["days"].size() > 1 and explorer.ui.meteo.visible
		print("toyclim explorer: meteogram 48N 10E: %s" % ("%d samples, keys %s" % [m["days"].size(), m["units"].keys()] if ok else "FAILED: " + explorer.archive.get_last_error()))
		drawn += 1
		failures += 0 if ok else 1
	if explorer.archive.has_flow("heat", 0, 0):
		var h: Dictionary = explorer.archive.get_heat_transport()
		var ok: bool = h.has("total") and h["total"].size() > 2
		var peak := 0.0
		for v in h.get("total", []):
			peak = maxf(peak, v)
		print("toyclim explorer: heat transport: %s" % ("peak northward %.2f PW" % peak if ok else "FAILED"))
		drawn += 1
		failures += 0 if ok else 1
	failures += _ui_check()
	print("toyclim explorer: %d maps drawn, %d failed" % [drawn, failures])
	get_tree().quit(0 if failures == 0 else 1)


## Headless checks of the explorer's controls (review of PR #13): returns the failures.
func _ui_check() -> int:
	var bad := 0
	var check := func(name: String, ok: bool) -> int:
		print("toyclim explorer: ui %-40s %s" % [name, "ok" if ok else "FAILED"])
		return 0 if ok else 1
	var n_now: int = explorer._scale_count(3)
	if n_now > 0:
		# the anomaly is dropped (and unchecked) on a map without one
		explorer.select_map("temperature")
		explorer.scale = 3
		explorer.anomaly = true
		explorer.refresh()
		bad += check.call("anomaly on temperature/now", explorer.anomaly and explorer.ui.anomaly.button_pressed)
		explorer.select_map("humidity")
		bad += check.call("anomaly cleared on humidity", not explorer.anomaly and not explorer.ui.anomaly.button_pressed)
		bad += check.call("humidity/now drawn", explorer.last_status == "")
	# the sea-level checkbox follows the state
	explorer.select_map("temperature")
	explorer.alt = true
	explorer.refresh()
	explorer.ui.maps.item_selected.emit(explorer.order.find("rainfall"))
	explorer.select_map("temperature")
	bad += check.call("alt unchecked after a map change", not explorer.alt and not explorer.ui.alt.button_pressed)
	# Expert: a snapshot-only variable falls back to Now
	var snap_only := ""
	for v in explorer.info.snapshot_vars:
		if not explorer.info.monthly_vars.has(v) and not explorer.info.mean_vars.has(v):
			snap_only = v
			break
	if snap_only != "" and n_now > 0:
		explorer.expert_raw = true
		explorer.raw_var = snap_only
		explorer.scale = 0
		explorer.refresh()
		bad += check.call("expert %s falls back to now" % snap_only, explorer.scale == 3 and explorer.last_status == "")
		explorer.expert_raw = false
	# "Now" lands on and steps through only the steps the map has (Expert land: 10-day
	# snapshots between the 6-hourly stream steps)
	if snap_only != "" and n_now > 0:
		explorer.expert_raw = true
		explorer.raw_var = snap_only
		explorer.scale = 3
		explorer.index = n_now - 1
		explorer.refresh()
		var ok: bool = explorer.last_status == ""
		var i0: int = explorer.index
		explorer.step_index(-1)
		ok = ok and explorer.last_status == "" and explorer.index != i0
		var i1: int = explorer.index
		explorer.step_index(1)
		ok = ok and explorer.last_status == "" and explorer.index == i0
		print("toyclim explorer: now steps for %s: %d -> %d -> %d" % [snap_only, i0, i1, explorer.index])
		bad += check.call("now steps over steps without %s" % snap_only, ok)
		explorer.expert_raw = false
	# a failed draw after Winds leaves no particles (review of PR #14)
	explorer.select_map("winds")
	explorer.scale = 3
	explorer.index = maxi(explorer._scale_count(3) - 1, 0)
	explorer.refresh()
	if explorer.last_status == "" and explorer.flow.particles.emitting:
		explorer.expert_raw = true
		explorer.raw_var = "no_such_variable"
		explorer.refresh()
		bad += check.call("failed draw after winds stops particles",
				explorer.last_status != "" and not explorer.flow.particles.emitting)
		explorer.expert_raw = false
		explorer.raw_var = explorer.info.snapshot_vars[0] if explorer.info.snapshot_vars.size() > 0 else ""

	explorer.select_map("rainfall")
	explorer.scale = 2
	explorer.refresh()
	explorer.ui.scale_buttons[2].grab_focus()
	var key := InputEventKey.new()
	key.keycode = KEY_SPACE
	key.pressed = true
	var was: bool = explorer.playing
	get_viewport().push_input(key)
	bad += check.call("space plays with a button focused", explorer.playing != was)
	get_viewport().push_input(key)
	explorer.ui.slider.grab_focus()
	var i0: int = explorer.index
	key.keycode = KEY_RIGHT
	get_viewport().push_input(key)
	bad += check.call("right steps once with the slider focused", explorer.index == posmod(i0 + 1, explorer._scale_count(2)))
	key.keycode = KEY_TAB
	get_viewport().push_input(key)
	bad += check.call("tab switches to expert", explorer.expert_raw)
	get_viewport().push_input(key)
	return bad


## Show one screen: "start", "explorer", "expert", "history" or "locked". Exactly one left panel is visible.
func _set_mode(m: String) -> void:
	mode = m
	explorer_on = m == "explorer"
	start_page.set_visible(m == "start")
	explorer.set_visible(m == "explorer")
	expert_panel.visible = m == "expert"
	history.set_visible(m == "history")
	locked.set_visible(m == "locked")
	var timeline := explorer_on or m == "history"
	# leave room for the left panel (explorer and expert) and the explorer's timeline
	map_rect.offset_left = CONTENT_LEFT if m != "start" else 0.0
	map_rect.offset_bottom = -52.0 if timeline else 0.0
	camera.h_offset = -0.45 if timeline or m == "locked" else 0.0
	_aim_globe()
	match m:
		"start":
			globe.visible = false
			map_rect.visible = false
		"explorer":
			globe.material_override = explorer.globe_mat
			map_rect.material = explorer.map_mat
			map_rect.texture = placeholder_2x1
			explorer.set_projection(explorer.projection)
		"history":
			globe.material_override = history.globe_mat
			map_rect.material = history.map_mat
			map_rect.texture = placeholder_2x1
			history.set_projection(history.projection)
		"locked":
			globe.material_override = locked.globe_mat
			map_rect.material = locked.map_mat
			map_rect.texture = placeholder_2x1
			locked.set_projection(locked.projection)
		"expert":
			globe.material_override = globe_mat
			map_rect.material = map_mat
			map_rect.texture = field_tex
			map_rect.visible = expert_map
			globe.visible = not expert_map
			ui.view.text = "Globe" if expert_map else "Map"
			if field != "":
				_select_field(field)


## The start page: saved runs and live cases. A running model is paused.
func show_start() -> void:
	if case_loaded:
		model.pause()
	explorer.playing = false
	if start_page.runs.is_empty() and start_page.cases.is_empty():
		start_page.scan()
	_set_mode("start")


## Open a saved run in the Explorer; false if it cannot be opened (message in the
## explorer's status).
func open_run(path: String) -> bool:
	if case_loaded:
		model.pause()
	if not explorer.open_archive(path):
		return false
	_set_mode("explorer")
	return true


## Show the plate history of a generated world; false if it cannot be read (message in
## history.last_status).
func open_history(path: String) -> bool:
	if not history.open_world(path):
		return false
	if case_loaded:
		model.pause()
	explorer.playing = false
	set_view_lon(0.0)
	_set_mode("history")
	history.refresh()
	return true


## The page "Locked world" for a world's map; false if it cannot be read (message in
## locked.world_data.get_last_error()).
func open_locked(heightmap: String) -> bool:
	if not locked.open_world(heightmap):
		return false
	if case_loaded:
		model.pause()
	explorer.playing = false
	set_view_lon(0.0)
	_set_mode("locked")
	return true


func _apply_history_args() -> void:
	if history.LAYERS.has(args.get("layer", "relief")):
		history.layer = args.get("layer", "relief")
	else:
		push_warning("--layer=%s: expected one of %s" % [args["layer"], history.ORDER])
	history.show_edges = not args.has("no-edges")
	history.show_motion = args.has("motion")
	history.show_hotspots = not args.has("no-hotspots")
	history.ui.edges.set_pressed_no_signal(history.show_edges)
	history.ui.motion.set_pressed_no_signal(history.show_motion)
	history.ui.hotspots.set_pressed_no_signal(history.show_hotspots)
	if args.has("myr"):
		var best := 0
		for i in history.info.times.size():
			if absf(history.info.times[i] - float(args["myr"])) < absf(history.info.times[best] - float(args["myr"])):
				best = i
		history.moment = best
	history.refresh()
	history.set_projection(maxi(["globe", "map", "equal-area"].find(args.get("projection", "globe")), 0))
	_apply_view_args()
	if args.has("pick"):
		var ll: PackedStringArray = args["pick"].split(",")
		history.pick(float(ll[0]), float(ll[1]))
	if args.has("play"):
		history.toggle_play()


## Load a case and show it: in the Explorer if `explorer_wanted` and the case has
## explorer maps, else in Expert. False if the case does not load (message in ui.error).
func open_case(c: String, explorer_wanted: bool, apply_args := false) -> bool:
	if not _load_case(c):
		return false
	if explorer_wanted and case_has_maps():
		explorer.use_live(model)
		model.set_fields(explorer.live_fields())
		_set_mode("explorer")
		if apply_args:
			_apply_explorer_args()
	else:
		_set_mode("expert")
	return true


## Whether the loaded case has explorer maps: a primitive-equation model with near-surface
## temperature (the shallow-water test cases have none).
func case_has_maps() -> bool:
	return case_loaded and known_fields.has("tas")


## A left panel: a vertical scroll area from the top to the bottom of the window.
func left_scroll(width: float) -> ScrollContainer:
	var sc := ScrollContainer.new()
	sc.anchor_left = 0.0
	sc.anchor_right = 0.0
	sc.anchor_top = 0.0
	sc.anchor_bottom = 1.0
	sc.offset_left = MARGIN
	sc.offset_right = MARGIN + width
	sc.offset_top = MARGIN
	sc.offset_bottom = -MARGIN
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	sc.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO
	# clicks on the empty part below the panel reach the globe
	sc.mouse_filter = Control.MOUSE_FILTER_PASS
	return sc


## Called by the explorer: centre the flat map on `lon` and turn the globe to it.
## `lat`: the latitude at the middle of the globe's disc (null: the usual view from 20°N).
func set_view_lon(lon: float, lat = null) -> void:
	view_lon = lon
	view_lat = lat
	explorer.map_mat.set_shader_parameter("center_lon", lon)
	history.map_mat.set_shader_parameter("center_lon", lon)
	locked.map_mat.set_shader_parameter("center_lon", lon)
	pivot.rotation.y = deg_to_rad(lon)
	pivot.rotation.x = deg_to_rad(-20.0) if lat == null else deg_to_rad(-float(lat))
	_aim_globe()


## With a latitude to centre (`view_lat`): turn the globe so that (view_lat, view_lon) is
## in the middle of the disc. The camera is shifted sideways in the explorer (h_offset),
## so the middle of the disc lies on the line from the globe's centre to the camera, not on
## the pivot's axis; a few corrections of the pivot's angles put the place there.
func _aim_globe() -> void:
	if view_lat == null:
		return
	for i in 6:
		var c := camera.get_camera_transform().origin
		var lat := rad_to_deg(asin(clampf(c.y / c.length(), -1.0, 1.0)))
		var lon := rad_to_deg(atan2(c.x, c.z))
		pivot.rotation.y += deg_to_rad(wrapf(view_lon - lon, -180.0, 180.0))
		pivot.rotation.x -= deg_to_rad(float(view_lat) - lat)


## Centre of the flat map now: of the screens that have one, else 0.
func _map_centre() -> float:
	return view_lon if mode in ["explorer", "history", "locked"] else 0.0


## 0 globe, 1 map, 2 equal-area map: of the screen shown.
func _projection() -> int:
	return {"history": history, "locked": locked}.get(mode, explorer).projection


## Called by the explorer: 0 globe, 1 and 2 flat maps.
func show_projection(p: int) -> void:
	map_rect.visible = p != 0
	globe.visible = p == 0
	ui.view.text = "Globe" if map_rect.visible else "Map"


func _screenshot(path: String, after: float) -> void:
	await get_tree().create_timer(after).timeout
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	var err := img.save_png(path)
	print("toyclim viewer: screenshot ", path, " (", error_string(err), ")")
	get_tree().quit(0 if err == OK else 1)


func _parse_args() -> Dictionary:
	var out := {}
	for a in OS.get_cmdline_user_args():
		var s: String = a.trim_prefix("--")
		var eq := s.find("=")
		if eq < 0:
			out[s] = true
		else:
			out[s.substr(0, eq)] = s.substr(eq + 1)
	return out


## Case files under cases/ (recursively), as paths relative to it without ".toml",
## e.g. "worlds/testworld_t21".
func _case_names(dir: String = "") -> PackedStringArray:
	var out := PackedStringArray()
	var base := repo_root.path_join("cases")
	if dir != "":
		base = base.path_join(dir)
	var subdirs := DirAccess.get_directories_at(base)
	subdirs.sort()
	for d in subdirs:
		# single-column cases run with `toyclim scm`, not in the viewer; cases/archive holds
		# trial cases of finished searches (cases/archive/README.md)
		if dir == "" and (d == "scm" or d == "archive"):
			continue
		out.append_array(_case_names(dir.path_join(d) if dir != "" else d))
	var files := DirAccess.get_files_at(base)
	files.sort()
	for f in files:
		if f.ends_with(".toml"):
			out.append((dir.path_join(f) if dir != "" else f).trim_suffix(".toml"))
	return out


func _case_path(c: String) -> String:
	if c.is_absolute_path():
		return c
	if FileAccess.file_exists(repo_root.path_join(c)):
		return repo_root.path_join(c)
	var direct := repo_root.path_join("cases").path_join(c.trim_suffix(".toml") + ".toml")
	if FileAccess.file_exists(direct):
		return direct
	# a bare name: find it in any subfolder of cases/
	var stem := c.get_file().trim_suffix(".toml")
	for n in _case_names():
		if n.get_file() == stem:
			return repo_root.path_join("cases").path_join(n + ".toml")
	return direct


func _load_case(c: String) -> bool:
	var path := _case_path(c)
	if not model.load_config(path, 0, 0):
		var err: String = model.get_last_error()
		push_error("cannot load %s: %s" % [path, err])
		ui.error.text = err
		case_loaded = false
		if headless and not args.has("ui-check"):
			get_tree().quit(1)
		return false
	print("toyclim viewer: loaded ", path)
	case_loaded = true
	ui.error.text = ""
	start_step = -1
	known_fields = PackedStringArray()
	field = ""
	level = int(args.get("level", 0))
	model.refresh()
	_sync_field_list()
	var want: String = args.get("field", "")
	if want == "" or not known_fields.has(want):
		want = known_fields[0] if known_fields.size() > 0 else ""
		for f in PREFERRED_FIELDS:
			if known_fields.has(f):
				want = f
				break
	_select_field(want)
	for i in ui.case.item_count:
		if _case_path(ui.case.get_item_text(i)) == path:
			ui.case.select(i)
	return true


# ---------------------------------------------------------------- scene

func _gradient(colors: Array) -> GradientTexture1D:
	var g := Gradient.new()
	var offsets := PackedFloat32Array()
	var cols := PackedColorArray()
	for i in colors.size():
		offsets.append(float(i) / (colors.size() - 1))
		cols.append(Color(colors[i]))
	g.offsets = offsets
	g.colors = cols
	var t := GradientTexture1D.new()
	t.gradient = g
	t.width = 256
	return t


func _build_scene() -> void:
	# viridis-like and RdBu-like
	cmap_seq = _gradient(["#440154", "#3b528b", "#21918c", "#5ec962", "#fde725"])
	cmap_div = _gradient(["#053061", "#4393c3", "#f7f7f7", "#d6604d", "#67001f"])

	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.06, 0.06, 0.08)
	add_child(env)

	globe_mat = ShaderMaterial.new()
	globe_mat.shader = load("res://shaders/field_globe.gdshader")
	var sphere := SphereMesh.new()
	sphere.radius = 1.0
	sphere.height = 2.0
	sphere.radial_segments = 128
	sphere.rings = 64
	globe = MeshInstance3D.new()
	if not headless:  # the dummy renderer of --headless complains about meshes
		globe.mesh = sphere
	globe.material_override = globe_mat
	add_child(globe)

	pivot = Node3D.new()
	add_child(pivot)
	camera = Camera3D.new()
	camera.position = Vector3(0, 0, 3.2)
	camera.fov = 40
	pivot.add_child(camera)
	camera.make_current()
	# Look at 0°E from above the equator, tilted a bit to show the north.
	pivot.rotation = Vector3(deg_to_rad(-20), 0, 0)

	map_mat = ShaderMaterial.new()
	map_mat.shader = load("res://shaders/field_map.gdshader")


func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	ui_layer = layer
	var ph := Image.create(2, 1, false, Image.FORMAT_RGBA8)
	placeholder_2x1 = ImageTexture.create_from_image(ph)

	map_rect = TextureRect.new()
	map_rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	map_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	map_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	map_rect.material = map_mat
	map_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	map_rect.visible = false
	layer.add_child(map_rect)

	expert_panel = left_scroll(LEFT_W)
	expert_panel.name = "ExpertPanel"
	expert_panel.visible = false
	layer.add_child(expert_panel)
	var panel := PanelContainer.new()
	panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	expert_panel.add_child(panel)
	var box := VBoxContainer.new()
	box.custom_minimum_size = Vector2(260, 0)
	panel.add_child(box)
	var head := HBoxContainer.new()
	var title := Label.new()
	title.text = "Expert"
	title.add_theme_font_size_override("font_size", 16)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(title)
	var home := Button.new()
	home.text = "Start page"
	home.tooltip_text = "saved runs and live cases"
	home.pressed.connect(show_start)
	head.add_child(home)
	box.add_child(head)

	ui.case = OptionButton.new()
	ui.case.clip_text = true  # long case names must not widen the panel
	ui.case.fit_to_longest_item = false
	for n in _case_names():
		ui.case.add_item(n)
	ui.case.item_selected.connect(func(i): open_case(ui.case.get_item_text(i), false))
	_row(box, "Case", ui.case)

	ui.field = OptionButton.new()
	ui.field.clip_text = true  # long field names must not widen the panel
	ui.field.fit_to_longest_item = false
	ui.field.item_selected.connect(func(i): _select_field(ui.field.get_item_text(i)))
	_row(box, "Field", ui.field)
	# a field with no values yet (diagnostics before the first step), in yellow
	ui.note = Label.new()
	ui.note.add_theme_color_override("font_color", Color(1.0, 0.86, 0.45))
	ui.note.autowrap_mode = TextServer.AUTOWRAP_WORD
	box.add_child(ui.note)

	ui.level = SpinBox.new()
	ui.level.min_value = 0
	ui.level.value_changed.connect(func(v): level = int(v); _show_field())
	ui.level_row = _row(box, "Level (0 = top)", ui.level)

	ui.auto = CheckBox.new()
	ui.auto.text = "auto range"
	ui.auto.button_pressed = true
	ui.auto.toggled.connect(func(_on): _show_field())
	box.add_child(ui.auto)
	var range_box := HBoxContainer.new()
	ui.vmin = _number()
	ui.vmax = _number()
	ui.vmin.text_submitted.connect(func(_t): _range_edited())
	ui.vmax.text_submitted.connect(func(_t): _range_edited())
	range_box.add_child(ui.vmin)
	range_box.add_child(ui.vmax)
	box.add_child(range_box)

	var buttons := HBoxContainer.new()
	ui.run = Button.new()
	ui.run.text = "Run"
	ui.run.custom_minimum_size = Vector2(70, 0)
	ui.run.pressed.connect(_toggle_run)
	buttons.add_child(ui.run)
	var step := Button.new()
	step.text = "Step"
	step.pressed.connect(func(): if case_loaded: model.step(1))
	buttons.add_child(step)
	ui.view = Button.new()
	ui.view.text = "Map"
	ui.view.pressed.connect(_toggle_view)
	buttons.add_child(ui.view)
	box.add_child(buttons)

	ui.speed = OptionButton.new()
	for s in SPEEDS:
		ui.speed.add_item("max" if s == 0.0 else "%d steps/s" % s)
	ui.speed.item_selected.connect(func(i): model.set_steps_per_second(SPEEDS[i]))
	_row(box, "Speed", ui.speed)

	ui.info = Label.new()
	box.add_child(ui.info)
	ui.error = Label.new()
	ui.error.add_theme_color_override("font_color", Color(1, 0.4, 0.4))
	ui.error.autowrap_mode = TextServer.AUTOWRAP_WORD
	box.add_child(ui.error)
	var hint := Label.new()
	hint.text = "drag: rotate  wheel: zoom\nspace: run/pause  M: map/globe\nTab: explorer (cases with near-surface\ntemperature)"
	hint.modulate = Color(1, 1, 1, 0.6)
	box.add_child(hint)


func _row(parent: Control, label: String, c: Control) -> Control:
	var row := VBoxContainer.new()
	var l := Label.new()
	l.text = label
	row.add_child(l)
	row.add_child(c)
	parent.add_child(row)
	return row


func _number() -> LineEdit:
	var e := LineEdit.new()
	e.custom_minimum_size = Vector2(125, 0)
	e.tooltip_text = "colour range; Enter applies and switches auto range off"
	return e


# ---------------------------------------------------------------- field display

func _sync_field_list() -> void:
	var avail: PackedStringArray = model.get_available_fields()
	if avail == known_fields:
		return
	known_fields = avail
	ui.field.clear()
	for f in avail:
		ui.field.add_item(f)
		if f == field:
			ui.field.select(ui.field.item_count - 1)


func _select_field(f: String) -> void:
	if f == "":
		return
	if f != field:
		field = f
		ui.auto.button_pressed = true
	for i in ui.field.item_count:
		if ui.field.get_item_text(i) == f:
			ui.field.select(i)
	if explorer_on:
		return
	model.set_fields(PackedStringArray([f]))
	var cmap := cmap_div if SIGNED_FIELDS.has(f) else cmap_seq
	globe_mat.set_shader_parameter("colormap", cmap)
	map_mat.set_shader_parameter("colormap", cmap)


func _show_field() -> void:
	var n: int = model.get_level_count(field)
	if n == 0:
		return  # the snapshot with this field has not arrived yet
	ui.level_row.visible = n > 1
	ui.level.max_value = n - 1
	level = clampi(level, 0, n - 1)
	ui.level.set_value_no_signal(level)
	var img: Image = model.get_field_image(field, level)
	if img == null:
		return
	if field_tex == null or field_tex.get_width() != img.get_width() \
			or field_tex.get_height() != img.get_height():
		field_tex = ImageTexture.create_from_image(img)
		globe_mat.set_shader_parameter("field", field_tex)
		map_mat.set_shader_parameter("field", field_tex)
		if not explorer_on:
			map_rect.texture = field_tex
	else:
		field_tex.update(img)
	var fr: Vector2 = model.get_field_range(field, level)
	ui.note.text = ("%s has no values yet (all zero): it is computed while the model runs. Press Space to run it." % field
			if fr == Vector2.ZERO and model.get_step() == 0 else "")
	if ui.auto.button_pressed:
		var r: Vector2 = fr
		if SIGNED_FIELDS.has(field):
			var m := maxf(absf(r.x), absf(r.y))
			r = Vector2(-m, m)
		vrange = r
		ui.vmin.text = _num(r.x)
		ui.vmax.text = _num(r.y)
	_apply_range()


func _range_edited() -> void:
	if ui.vmin.text.is_valid_float() and ui.vmax.text.is_valid_float():
		vrange = Vector2(ui.vmin.text.to_float(), ui.vmax.text.to_float())
		ui.auto.set_pressed_no_signal(false)
		_apply_range()


func _apply_range() -> void:
	for m in [globe_mat, map_mat]:
		m.set_shader_parameter("vmin", vrange.x)
		m.set_shader_parameter("vmax", vrange.y)


func _toggle_run() -> void:
	if not case_loaded:
		return
	if model.is_running():
		model.pause()
	else:
		model.run()


func _toggle_view() -> void:
	expert_map = not expert_map
	map_rect.visible = expert_map
	globe.visible = not expert_map
	ui.view.text = "Globe" if expert_map else "Map"


# ---------------------------------------------------------------- frame loop

func _process(dt: float) -> void:
	if explorer != null:
		explorer.process(dt)
	if history != null and mode == "history":
		history.process(dt)
	if model == null or not model.refresh():
		return
	_sync_field_list()
	if explorer_on and explorer.archive == null:
		explorer.refresh()
	elif mode == "expert":
		_show_field()
	var step: int = model.get_step()
	if start_step < 0:
		start_step = step
	var running: bool = model.is_running()
	ui.run.text = "Pause" if running else "Run"
	var lines := ["day %.3f   step %d" % [model.get_time_days(), step]]
	if running:
		lines.append("%.0f steps/s" % model.get_steps_per_second())
	var d: Dictionary = model.get_diagnostics()
	for k in d:
		lines.append("%s: %s" % [k, _num(d[k])])
	ui.info.text = "\n".join(lines)
	var err: String = model.get_model_error()
	if err != "":
		ui.error.text = err
	if headless and Time.get_ticks_msec() - last_print_ms >= 1000:
		last_print_ms = Time.get_ticks_msec()
		print("toyclim: step %d  day %.4f  %.0f steps/s  %s" % [step, model.get_time_days(),
				model.get_steps_per_second(), err])


## Compact number formatting (GDScript's % operator has no %g).
func _num(x: float) -> String:
	var a := absf(x)
	if a == 0.0 or (a >= 1e-2 and a < 1e6):
		return String.num(x, 4)
	return "%.4fe%d" % [x / pow(10.0, floorf(log(a) / log(10.0))), int(floorf(log(a) / log(10.0)))]


func _exit_tree() -> void:
	if model != null and headless and not args.has("run-dir") and not args.has("history"):
		model.refresh()
		var n: int = model.get_step() - maxi(start_step, 0)
		print("toyclim: finished at step %d, day %.4f (advanced %d steps)%s" % [
				model.get_step(), model.get_time_days(), n,
				"" if n > 0 else "  -- MODEL DID NOT ADVANCE"])


## Viewer keys are handled before the GUI, so that a focused button, slider or list does not
## swallow them (Space would re-press the button, Tab move the focus, arrows move the
## slider); a focused text field keeps its keys.
func _input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	if not event.keycode in [KEY_SPACE, KEY_M, KEY_TAB, KEY_LEFT, KEY_RIGHT]:
		return
	if get_viewport().gui_get_focus_owner() is LineEdit:
		return
	_handle_key(event)
	get_viewport().set_input_as_handled()


func _handle_key(event: InputEventKey) -> void:
	if mode == "start":
		return
	if mode == "history":
		match event.keycode:
			KEY_SPACE: history.toggle_play()
			KEY_M: history.set_projection(0 if history.projection != 0 else 1)
			KEY_RIGHT: history.step(1)
			KEY_LEFT: history.step(-1)
		return
	if mode == "locked":
		if event.keycode == KEY_M:
			locked.set_projection(0 if locked.projection != 0 else 1)
		return
	if event.keycode == KEY_SPACE:
		if explorer_on and explorer.archive != null:
			explorer.ui.play.pressed.emit()
		else:
			_toggle_run()
	elif event.keycode == KEY_M:
		if explorer_on:
			explorer.set_projection(0 if explorer.projection != 0 else 1)
		else:
			_toggle_view()
	elif event.keycode == KEY_TAB:
		if explorer_on and explorer.archive != null:
			# a saved run: maps <-> its raw variables, in the explorer's panel
			explorer.toggle_expert()
		elif explorer_on:
			_set_mode("expert")
		elif case_has_maps():
			explorer.use_live(model)
			model.set_fields(explorer.live_fields())
			_set_mode("explorer")
		else:
			ui.error.text = "This case has no explorer maps (no near-surface temperature): it stays in Expert."
	elif explorer_on and event.keycode == KEY_RIGHT:
		explorer.step_index(1)
	elif explorer_on and event.keycode == KEY_LEFT:
		explorer.step_index(-1)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			press_pos = event.position
		elif explorer_on and event.position.distance_to(press_pos) < 4.0:
			var ll = _pick_lat_lon(event.position)
			if ll != null:
				explorer.pick(ll.x, ll.y)
		elif mode == "history" and event.position.distance_to(press_pos) < 4.0:
			var ll = _pick_lat_lon(event.position)
			if ll != null:
				history.pick(ll.x, ll.y)
		elif mode == "locked" and event.position.distance_to(press_pos) < 4.0:
			var ll = _pick_lat_lon(event.position)
			if ll != null:
				locked.pick(ll.x, ll.y)
	if map_rect == null or map_rect.visible:
		return
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			dragging = event.pressed
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			camera.position.z = maxf(1.3, camera.position.z * 0.9)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			camera.position.z = minf(10.0, camera.position.z * 1.1)
	elif event is InputEventMouseMotion and dragging:
		var k := 0.005 * (camera.position.z - 1.0) / 2.2
		pivot.rotation.y -= event.relative.x * k
		pivot.rotation.x = clampf(pivot.rotation.x - event.relative.y * k, -1.5, 1.5)


## (lat, lon) in degrees under a screen position, or null off the planet.
func _pick_lat_lon(pos: Vector2):
	if map_rect.visible:
		var r := map_rect.get_global_rect()
		var w := minf(r.size.x, 2.0 * r.size.y)
		var h := w / 2.0
		var o := r.position + (r.size - Vector2(w, h)) / 2.0
		var uv := (pos - o) / Vector2(w, h)
		if uv.x < 0 or uv.x > 1 or uv.y < 0 or uv.y > 1:
			return null
		if _projection() == 2:
			var x := (uv.x - 0.5) * 4.0 * sqrt(2.0)
			var y := (0.5 - uv.y) * 2.0 * sqrt(2.0)
			if x * x / 8.0 + y * y / 2.0 > 1.0:
				return null
			var th := asin(clampf(y / sqrt(2.0), -1, 1))
			var lat := rad_to_deg(asin(clampf((2 * th + sin(2 * th)) / PI, -1, 1)))
			return Vector2(lat, wrapf(180.0 * x / (2.0 * sqrt(2.0) * maxf(cos(th), 1e-6)) + _map_centre(), -180.0, 180.0))
		return Vector2(90.0 - uv.y * 180.0, wrapf((uv.x - 0.5) * 360.0 + _map_centre(), -180.0, 180.0))
	var from := camera.project_ray_origin(pos)
	var dir := camera.project_ray_normal(pos)
	# ray against the unit sphere at the origin
	var b := from.dot(dir)
	var c := from.length_squared() - 1.0
	var disc := b * b - c
	if disc < 0:
		return null
	var p := from + dir * (-b - sqrt(disc))
	# SphereMesh: longitude 0 at +Z, growing towards +X; latitude from y
	return Vector2(rad_to_deg(asin(clampf(p.y, -1, 1))), rad_to_deg(atan2(p.x, p.z)))


## Screen position of (lat, lon) in degrees on the current map or globe, or null where it
## is not visible (behind the globe, outside the equal-area ellipse).
func lat_lon_to_screen(lat: float, lon: float):
	var phi := deg_to_rad(lat)
	var lam := deg_to_rad(wrapf(lon, -180.0, 180.0))
	if map_rect.visible:
		lam = deg_to_rad(wrapf(lon - _map_centre(), -180.0, 180.0))
		var r := map_rect.get_global_rect()
		var w := minf(r.size.x, 2.0 * r.size.y)
		var h := w / 2.0
		var o := r.position + (r.size - Vector2(w, h)) / 2.0
		var uv: Vector2
		if _projection() == 2:
			# Mollweide: 2θ + sin 2θ = π sin φ (Newton)
			var th := phi
			for i in 12:
				var f := 2.0 * th + sin(2.0 * th) - PI * sin(phi)
				var df := 2.0 + 2.0 * cos(2.0 * th)
				if absf(df) < 1e-9:
					break
				th -= f / df
			var x := 2.0 * sqrt(2.0) / PI * lam * cos(th)
			var y := sqrt(2.0) * sin(th)
			uv = Vector2(x / (4.0 * sqrt(2.0)) + 0.5, 0.5 - y / (2.0 * sqrt(2.0)))
		else:
			uv = Vector2(lam / TAU + 0.5, (90.0 - lat) / 180.0)
		return o + uv * Vector2(w, h)
	var p := Vector3(cos(phi) * sin(lam), sin(phi), cos(phi) * cos(lam))
	# from where the rays start: h_offset moves that place, not the camera's own position
	if (camera.get_camera_transform().origin - p).dot(p) <= 0.05:
		return null
	return camera.unproject_position(p)
