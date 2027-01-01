extends Node
## The page "Locked world" (docs/plans/star-overhead.md, step 1): a world of the worlds folder as a tidally locked
## planet. Click a place, put the star overhead, choose the star, its light and the sea; "Make the case" writes a case
## file into the world's folder and opens it, paused. Rust (`LockedWorld`) reads the map and writes the case; this script
## shows them.

const EARTH_LIGHT := 1361.0
const SEAS := {
	1: ["Quick look: 1 m sea", "The water follows the light within weeks (a guess). Ice on the night side can go on growing for decades: our water planet Hab 1 had a 1 m sea and had not settled after 20 years."],
	50: ["50 m sea: decades to settle", "One such planet, with a day and a night, settled within 25 years."],
}
const SEA_BOTH := "A short run shows weather, not climate. Sea ice behaves differently over 1 m of water."
const TURN := "Makes a new world with this place on the equator; this one stays. It is another planet: other land comes to lie at the poles, and small islands and straits may change. Plate history and saved runs stay with the old world."
const PLANET := "Size and gravity: Earth's. Air: 1 bar nitrogen, 400 ppm CO₂, no ozone. The sea carries no heat. No tilt, round orbit."
const NOTE := "For information, not a benchmark. Our records hold no check of a locked world with both land and sea. On the water planet Hab 1 our run of 28 December 2026 was warmer than all four published models: 248.6 K against 231.6 to 245.6 K, on the night side 230.1 K against 202.4 to 224.2 K. It had a 1 m sea and had not settled after 20 years. In another locked test, with simplified heat radiation, our coldest night place was too cold: 234 K against about 240 K."
const NOTE_STAR := "Our absorption of starlight was fitted for the Sun and for stars of 3000 to 3400 K. This star lies outside."

var host: Node  # main.gd
var world_data: RefCounted  # LockedWorld
var panel: ScrollContainer
var ui := {}
var globe_mat: ShaderMaterial
var map_mat: ShaderMaterial
var projection := 0
var stars: Array = []
var star_index := 0
var sea := 1
## The place clicked, and the one the star was put over: Vector2(lat, lon 0–360) or null.
var picked = null
var chosen = null


func setup(host_: Node, ui_layer: CanvasLayer) -> void:
	host = host_
	world_data = ClassDB.instantiate("LockedWorld")
	world_data.set_root(host.repo_root)
	globe_mat = ShaderMaterial.new()
	globe_mat.shader = load("res://shaders/atlas_globe.gdshader")
	map_mat = ShaderMaterial.new()
	map_mat.shader = load("res://shaders/atlas_map.gdshader")
	_build_ui(ui_layer)
	set_visible(false)


func worlds_dir() -> String:
	return host._run_dir_path(host.args.get("worlds-dir", "worlds"))


func list_worlds() -> Array:
	return world_data.list_worlds(worlds_dir())


func _set_param(n: String, v) -> void:
	globe_mat.set_shader_parameter(n, v)
	map_mat.set_shader_parameter(n, v)


func open_world(heightmap: String) -> bool:
	if not world_data.open(worlds_dir(), heightmap):
		return false
	ui.source.text = world_data.get_name()
	# 0.25° where the map is that fine, else the Explorer's coarser pictures (a coarse map's steps would show)
	var ex = host.explorer
	var fine: bool = world_data.get_rows() >= ex.RELIEF_H
	var w: int = ex.RELIEF_W if fine else ex.DISPLAY_W
	var h: int = ex.RELIEF_H if fine else ex.DISPLAY_H
	for p in [["relief", world_data.get_relief_image(w, h)], ["land", world_data.get_land_image(w, h)],
			["surface", world_data.get_bare_surface_image(w, h)]]:
		_set_param(p[0], ImageTexture.create_from_image(p[1]))
	_set_param("has_relief", true)
	_set_param("planet_radius", 6.371e6)
	_set_param("relief_exaggeration", 30.0)
	_set_param("style", 4)
	stars = world_data.get_stars()
	_fill_stars()
	picked = null
	chosen = null
	ui.status.text = ""
	_select_star(0)
	_select_sea(1)
	return true


func set_visible(on: bool) -> void:
	panel.visible = on
	ui.marks.visible = on


func set_projection(p: int) -> void:
	projection = p
	ui.proj.select(p)
	map_mat.set_shader_parameter("projection", 1 if p == 2 else 0)
	host.show_projection(p)
	ui.marks.queue_redraw()


func _process(_dt: float) -> void:
	if panel != null and panel.visible and picked != null:
		ui.marks.queue_redraw()  # the globe may have turned


# ---------------------------------------------------------------- the place

func pick(lat: float, lon: float) -> void:
	# as shown and as written into the case; 359.96 is 0
	picked = Vector2(snappedf(lat, 0.1), fposmod(snappedf(lon, 0.1), 360.0))
	_sync()


func put_star() -> void:
	chosen = picked
	_sync()


## Whether the star cannot stand over the place it was put over.
func _off_equator() -> bool:
	return chosen != null and absf(chosen.x) >= 0.05


## Make the turned world (or take the one made before) and go on with it: the star over the place, all choices kept.
func turn() -> bool:
	var was := asked()
	var map: String = world_data.turn_world(chosen.x, chosen.y)
	if map == "":
		ui.status.text = "The world was not turned: %s" % world_data.get_last_error()
		return false
	print("toyclim locked world: turned world ", map)
	host.start_page._fill_worlds()
	var proj := projection
	if not host.open_locked(map):
		ui.status.text = "Cannot open %s: %s" % [map, world_data.get_last_error()]
		host.show_start()
		host.start_page.ui.status.text = ui.status.text
		return false
	set_projection(proj)
	_select_star(stars.map(func(s): return s["id"]).find(was["star"]))
	for k in ["light", "t_eff", "luminosity", "mass"]:
		ui[k].set_value_no_signal(was[k])
	_select_sea(int(was["sea"]))
	pick(0.0, was["lon"])
	put_star()
	host.set_view_lon(was["lon"])
	return true


static func _lat(x: float) -> String:
	return "%.1f° %s" % [absf(x), "S" if x < 0.0 else "N"]


func _place_text() -> String:
	if chosen == null:
		return "Click the place where the star shall stand overhead." if picked == null else ""
	var t := "The star stands over 0°, %.1f° E." % chosen.y
	if _off_equator():
		t = "Without tilt the star stands over the equator only. It will stand over 0°, %.1f° E. At your place, %s, it stands %d° above the horizon." % [
				chosen.y, _lat(chosen.x), roundi(world_data.star_height(chosen.x))]
	return t


## A cross at the clicked place; the star's own ring is drawn by the shader, where the star really stands.
func _draw_marks() -> void:
	if picked == null:
		return
	var p = host.lat_lon_to_screen(picked.x, picked.y)
	if p == null or p.x < host.CONTENT_LEFT:
		return
	for s in [[Color.BLACK, 5.0], [Color.WHITE, 2.0]]:
		for d in [Vector2(8, 0), Vector2(0, 8)]:
			ui.marks.draw_line(p - d, p + d, s[0], s[1], true)


# ---------------------------------------------------------------- star, light, sea

func _fill_stars() -> void:
	ui.star.clear()
	var missing := []
	for i in stars.size():
		ui.star.add_item(stars[i]["title"])
		ui.star.set_item_disabled(i, stars[i]["reason"] != "")
		if stars[i]["reason"] != "":
			missing.append("%s: %s." % [stars[i]["title"].get_slice(",", 0), stars[i]["reason"]])
	ui.star_missing.text = "\n".join(missing)
	ui.star_missing.visible = not missing.is_empty()


func _select_star(i: int) -> void:
	star_index = i
	ui.star.select(i)
	ui.light.set_value_no_signal(stars[i]["light"])
	ui.body.visible = stars[i].has("t_eff")
	for k in ["t_eff", "luminosity", "mass"]:
		if stars[i].has(k):
			ui[k].set_value_no_signal(stars[i][k])
	_sync()


func _select_sea(depth: int) -> void:
	sea = depth
	ui.sea.select(SEAS.keys().find(depth))
	_sync()


## What the page asks for, as `LockedWorld` takes it.
func asked() -> Dictionary:
	var d := {"star": stars[star_index]["id"], "light": ui.light.value, "sea": float(sea),
			"t_eff": ui.t_eff.value, "luminosity": ui.luminosity.value, "mass": ui.mass.value}
	if chosen != null:
		d["lat"] = chosen.x
		d["lon"] = chosen.y
	return d


func _sync() -> void:
	_set_param("star_on", chosen != null)
	_set_param("sun_mode", 0 if chosen == null else 1)
	if chosen != null:
		_set_param("star_lat", 0.0)
		_set_param("star_lon", chosen.y)
		_set_param("sun_declination", 0.0)
		_set_param("sun_lon", chosen.y)
	ui.picked.text = "" if picked == null else "Clicked: %s, %.1f° E" % [_lat(picked.x), picked.y]
	ui.put.disabled = picked == null
	ui.place.text = _place_text()
	ui.place.visible = ui.place.text != ""
	ui.turn.visible = _off_equator()
	ui.turn_text.visible = _off_equator()
	ui.share.text = "W/m² = %.2f of Earth's" % (ui.light.value / EARTH_LIGHT)
	ui.sea_text.text = SEAS[sea][1] + " " + SEA_BOTH
	var p: Dictionary = world_data.preview(asked())
	ui.year.text = "" if p.has("error") else "Year = one turn: %.1f days" % p["year_days"]
	ui.planet.text = p["error"] if p.has("error") else "%s AU from its star. %s" % [String.num(p["distance_au"], 4), PLANET]
	ui.note.text = NOTE + ("" if p.get("inside_fit", true) else "\n" + NOTE_STAR)
	ui.make.disabled = chosen == null or p.has("error")
	ui.make.tooltip_text = "First put the star over a place" if chosen == null else ""
	ui.marks.queue_redraw()


## Write the case and open it, paused. False: see ui.status.
func make_case() -> bool:
	var path: String = world_data.write_case(asked())
	if path == "":
		ui.status.text = "No case written: %s" % world_data.get_last_error()
		return false
	print("toyclim locked world: wrote ", path)
	if not host.open_case(path, true):
		ui.status.text = "Written, but it does not open: %s\n%s" % [path, host.ui.error.text]
		return false
	return true


# ---------------------------------------------------------------- command line

## Open a world of the folder by name; "" or what is wrong.
func open_by_name(name: String) -> String:
	for w in list_worlds():
		if w["name"] == name:
			return "" if host.open_locked(w["heightmap"]) else "Cannot open %s: %s" % [name, world_data.get_last_error()]
	return "No world \"%s\" in %s" % [name, worlds_dir()]


## --star, --light, --sea, --pick, --turn, --make-case and the view; "" or what is wrong.
func apply_args(args: Dictionary) -> String:
	if args.has("star"):
		var i := stars.map(func(s): return s["id"]).find(args["star"])
		if i < 0 or stars[i]["reason"] != "":
			return "--star=%s: %s" % [args["star"], "no such star" if i < 0 else stars[i]["reason"]]
		_select_star(i)
	if args.has("light"):
		var want := float(args["light"])
		ui.light.value = want
		if absf(ui.light.value - want) > 0.5:
			return "--light=%s: %d to %d W/m² are supported" % [args["light"], ui.light.min_value, ui.light.max_value]
	if args.has("sea"):
		if not SEAS.has(int(args["sea"])):
			return "--sea=%s: 1 or 50" % args["sea"]
		_select_sea(int(args["sea"]))
	set_projection(maxi(["globe", "map", "equal-area"].find(args.get("projection", "globe")), 0))
	if args.has("pick"):
		var ll: PackedStringArray = args["pick"].split(",")
		pick(float(ll[0]), float(ll[1]))
		put_star()
	if args.has("turn"):
		if not _off_equator():
			return "--turn needs --pick=<lat>,<lon> off the equator"
		if not turn():
			return ui.status.text
	host._apply_view_args()
	if args.has("make-case"):
		if chosen == null:
			return "--make-case needs --pick=<lat>,<lon>"
		if not make_case():
			return ui.status.text
	return ""


# ---------------------------------------------------------------- controls

func _label(text: String, size: int, wrap := true) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	if wrap:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD
	return l


func _number(key: String, low: float, high: float, by: float) -> SpinBox:
	var s := SpinBox.new()
	s.step = by
	s.min_value = low
	s.max_value = high
	s.value_changed.connect(func(_v): _sync())
	ui[key] = s
	return s


func _build_ui(ui_layer: CanvasLayer) -> void:
	panel = host.left_scroll(host.LEFT_W)
	panel.name = "LockedWorldPanel"
	ui_layer.add_child(panel)
	var pc := PanelContainer.new()
	pc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	panel.add_child(pc)
	var box := VBoxContainer.new()
	box.custom_minimum_size = Vector2(host.explorer.PANEL_W, 0)
	pc.add_child(box)
	var head := HBoxContainer.new()
	var title := _label("Locked world", 16, false)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(title)
	var home := Button.new()
	home.text = "Start page"
	home.pressed.connect(func(): host.show_start())
	head.add_child(home)
	box.add_child(head)
	ui.source = _label("", 12)
	ui.source.modulate = Color(1, 1, 1, 0.7)
	box.add_child(ui.source)
	ui.proj = OptionButton.new()
	for n in ["Globe", "Map", "Equal-area map"]:
		ui.proj.add_item(n)
	ui.proj.item_selected.connect(set_projection)
	box.add_child(ui.proj)

	box.add_child(_label("1. Place", 14))
	ui.picked = _label("", 13)
	box.add_child(ui.picked)
	ui.put = Button.new()
	ui.put.text = "Star overhead here"
	ui.put.pressed.connect(put_star)
	box.add_child(ui.put)
	ui.place = _label("", 12)
	box.add_child(ui.place)
	ui.turn = Button.new()
	ui.turn.text = "Turn the world: place to the equator"
	ui.turn.pressed.connect(turn)
	box.add_child(ui.turn)
	ui.turn_text = _label(TURN, 11)
	ui.turn_text.modulate = Color(1, 1, 1, 0.6)
	box.add_child(ui.turn_text)

	box.add_child(_label("2. Star and light", 14))
	ui.star = OptionButton.new()
	ui.star.clip_text = true
	ui.star.add_theme_font_size_override("font_size", 11)
	ui.star.item_selected.connect(_select_star)
	box.add_child(ui.star)
	ui.star_missing = _label("", 11)
	ui.star_missing.modulate = Color(1, 1, 1, 0.6)
	box.add_child(ui.star_missing)
	var lim: Dictionary = world_data.get_limits()
	ui.body = GridContainer.new()
	ui.body.columns = 2
	for f in [["t_eff", "Temperature, K", lim["t_min"], lim["t_max"], 1.0], ["luminosity", "Luminosity, Suns", 0.00001, 20.0, 0.0000001],
			["mass", "Mass, Suns", 0.01, 5.0, 0.001]]:
		ui.body.add_child(_label(f[1], 12, false))
		ui.body.add_child(_number(f[0], f[2], f[3], f[4]))
	ui.luminosity.custom_arrow_step = 0.0001
	box.add_child(ui.body)
	var row := HBoxContainer.new()
	row.add_child(_number("light", ceilf(lim["light_min"]), floorf(lim["light_max"]), 1.0))
	ui.share = _label("", 12, false)
	row.add_child(ui.share)
	box.add_child(row)

	box.add_child(_label("3. Sea", 14))
	ui.sea = OptionButton.new()
	for d in SEAS:
		ui.sea.add_item(SEAS[d][0])
	ui.sea.item_selected.connect(func(i): _select_sea(SEAS.keys()[i]))
	box.add_child(ui.sea)
	ui.sea_text = _label("", 12)
	box.add_child(ui.sea_text)

	box.add_child(HSeparator.new())
	ui.year = _label("", 18)
	box.add_child(ui.year)
	ui.planet = _label("", 12)
	box.add_child(ui.planet)
	ui.make = Button.new()
	ui.make.text = "Make the case"
	ui.make.pressed.connect(make_case)
	box.add_child(ui.make)
	ui.status = _label("", 13)
	ui.status.add_theme_color_override("font_color", Color(1, 0.5, 0.4))
	box.add_child(ui.status)
	ui.note = _label("", 12)
	ui.note.modulate = Color(1, 1, 1, 0.8)
	box.add_child(ui.note)

	ui.marks = Control.new()
	ui.marks.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui.marks.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.marks.draw.connect(_draw_marks)
	ui_layer.add_child(ui.marks)
