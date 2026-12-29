extends Node
## Plate-history mode (SPEC.md P10, G5): the moments of a generated world's plate history
## (`toyclim world generate --history <Myr>`, folder worlds/<name>/history/) on the globe or a
## flat map, with a time slider and play. It reads no climate run. Rust (`PlateHistory`) reads the files
## and makes the pictures; this script shows them. The history's cells are about 235 km wide: heights are
## blended between the cell centres on screen (and labelled so), all other layers show the cells as they are.

## The pictures' raster: 0.25°, finer than a screen pixel of the whole globe is not needed.
const RASTER_W := 1440
const RASTER_H := 720
const ORDER := ["relief", "plates", "crust", "crust_age", "seafloor_age", "belts"]
const AGE_RAMP := ["#8c1d18", "#d9482b", "#f4a259", "#f7e08a", "#b5d99c", "#5fb3a1", "#3a7ca5", "#2f4b8a", "#3b2a63"]
const LAYERS := {
	"relief": {"title": "Relief",
		"caption": "Height above the sea level of the moment (m), hill shading on land. BLENDED: heights are drawn smooth between the centres of cells about 235 km wide; there is no finer detail in the history."},
	"plates": {"title": "Plates",
		"caption": "The rigid plates, one colour per plate, cells as they are. A plate keeps its colour while it lives; where plates join or split, colours change. A colour can come back later for another plate. The line is the coast."},
	"crust": {"title": "Crust type", "colours": ["#3f6f9f", "#cdb380"], "names": ["sea floor (oceanic crust)", "continental crust"],
		"caption": "Continental and oceanic crust, cells as they are. Continental crust reaches beyond the coast (the line): the shelves lie under water."},
	"crust_age": {"title": "Crust age", "edges": [5, 20, 50, 100, 200, 500, 1000, 2000], "ramp": AGE_RAMP,
		"caption": "Time since the crust was made (Myr), cells as they are. All continental crust is given an age of 2000 Myr at the start."},
	"seafloor_age": {"title": "Sea-floor age", "edges": [10, 20, 40, 60, 80, 100, 150, 200, 300], "ramp": AGE_RAMP, "land": "#9a9a94",
		"caption": "Age of the oceanic crust (Myr), cells as they are; continental crust is grey. Young floor lies along the spreading ridges."},
	"belts": {"title": "Mountain belts", "edges": [5, 20, 50, 100, 200, 400], "ramp": ["#5a1a10", "#a3341d", "#d9693a", "#eda565", "#f3cf9b", "#e6dcc0", "#cfc9b4"],
		"land": "#9a9a94", "sea": "#4b6b8a",
		"caption": "Time since the last mountain building (Myr), cells as they are: where continental crust collided. Grey: continental crust never folded; blue: sea floor."},
}
## Edge kinds in the order of Rust's numbers: at rest, spreading, sinking, sliding.
const EDGE_COLOURS := ["#9a9a9a", "#ff4d3d", "#2454ff", "#ffd23f"]
const EDGE_NAMES := ["", "spreading: plates part", "sinking: plates converge", "sliding: plates pass"]
const EDGE_NOTE := "Edges: Bird (2003), sliding if the motion is within 20° of the edge's direction, which is taken over three cells around. Lines are drawn 90 km wide."
## Arrows show where the plate would carry a place in this time.
const ARROW_MYR := 10.0
const SPEEDS := [2.5, 5.0, 10.0, 20.0]  # moments per second

var host: Node  # main.gd
var history: RefCounted  # PlateHistory
var info := {}
var world := ""
var panel: ScrollContainer
var bar: PanelContainer
var ui := {}
var globe_mat: ShaderMaterial
var map_mat: ShaderMaterial
var tex := {}
var layer := "relief"
var moment := 0
var projection := 0
var playing := false
var speed := 2
var play_clock := 0.0
var show_edges := true
var show_motion := false
var show_hotspots := true
var arrows := PackedFloat64Array()
var hotspots := PackedFloat64Array()
var events := []
var picked = null  # Vector2(lat, lon) or null
## "" when the last picture was drawn, else what failed.
var last_status := ""


func setup(host_: Node, ui_layer: CanvasLayer) -> void:
	host = host_
	history = ClassDB.instantiate("PlateHistory")
	globe_mat = ShaderMaterial.new()
	globe_mat.shader = load("res://shaders/atlas_globe.gdshader")
	map_mat = ShaderMaterial.new()
	map_mat.shader = load("res://shaders/atlas_map.gdshader")
	_build_ui(ui_layer)
	set_visible(false)


func _set_param(n: String, v) -> void:
	globe_mat.set_shader_parameter(n, v)
	map_mat.set_shader_parameter(n, v)


## Worlds with a history in `folder`: their paths, sorted by name.
static func worlds_in(folder: String) -> PackedStringArray:
	var out := PackedStringArray()
	if not DirAccess.dir_exists_absolute(folder):
		return out
	for d in DirAccess.get_directories_at(folder):
		if FileAccess.file_exists(folder.path_join(d).path_join("history/history.json")):
			out.append(folder.path_join(d))
	out.sort()
	return out


## Open the history of a world folder; false (message in ui.status) if it cannot be read.
func open_world(path: String) -> bool:
	var t0 := Time.get_ticks_msec()
	if not history.open(path, RASTER_W, RASTER_H):
		ui.status.text = history.get_last_error()
		last_status = ui.status.text
		return false
	world = path
	info = history.get_info()
	hotspots = history.get_hotspots()
	events = history.get_events()
	ui.ticks.queue_redraw()
	playing = false
	picked = null
	moment = 0
	ui.play.text = "▶"
	# before the new end: a slider beyond it would move, and choose the last moment
	ui.slider.set_value_no_signal(0)
	ui.slider.max_value = info.times.size() - 1
	ui.source.text = "%s (seed %d), %d moments every %s Myr" % [path.get_file(), info.seed, info.times.size(), String.num(info.every_myr)]
	_set_param("has_relief", true)
	_set_param("planet_radius", info.radius_km * 1000.0)
	_set_param("relief_exaggeration", 30.0)
	refresh()
	print("toyclim history: opened %s, %d moments, in %d ms" % [path, info.times.size(), Time.get_ticks_msec() - t0])
	return last_status == ""


func set_visible(on: bool) -> void:
	panel.visible = on
	bar.visible = on
	ui.marks.visible = on
	ui.label_box.visible = on and layer == "relief"
	if not on:
		playing = false
		ui.play.text = "▶"


func select_layer(id: String) -> void:
	layer = id
	refresh()


func set_moment(i: int) -> void:
	moment = clampi(i, 0, info.times.size() - 1)
	refresh()


func step(by: int) -> void:
	set_moment(posmod(moment + by, info.times.size()))


func toggle_play() -> void:
	playing = not playing
	play_clock = 0.0
	ui.play.text = "❚❚" if playing else "▶"
	if playing and moment == info.times.size() - 1:
		set_moment(0)


## Play: the moment follows the clock; a slow machine leaves moments out, not frames. Stops at the end.
func process(dt: float) -> void:
	if show_motion or show_hotspots:
		ui.marks.queue_redraw()  # the globe may have turned
	if not playing:
		return
	play_clock += dt * SPEEDS[speed]
	var n := int(play_clock)
	if n < 1:
		return
	play_clock -= n
	var last: int = info.times.size() - 1
	set_moment(mini(moment + n, last))
	if moment == last:
		playing = false
		ui.play.text = "▶"


func set_projection(p: int) -> void:
	projection = p
	ui.proj.select(p)
	map_mat.set_shader_parameter("projection", 1 if p == 2 else 0)
	host.show_projection(p)


# ---------------------------------------------------------------- drawing

func _set_tex(n: String, uniforms: Array, img: Image) -> void:
	var t: ImageTexture = tex.get(n)
	if t == null:
		t = ImageTexture.create_from_image(img)
		tex[n] = t
		for u in uniforms:
			_set_param(u, t)
	else:
		t.update(img)


func colours(id: String) -> PackedColorArray:
	var out := PackedColorArray()
	var d: Dictionary = LAYERS[id]
	if id == "plates":
		# neighbouring numbers far apart in hue (golden angle), three lightnesses
		for i in 16:
			out.append(Color.from_hsv(fposmod(0.08 + 0.61803399 * i, 1.0), [0.55, 0.38, 0.7][i % 3], [0.85, 0.95, 0.68][i % 3]))
	elif d.has("colours"):
		for c in d["colours"]:
			out.append(Color(c))
	elif d.has("edges"):
		out = host.explorer._ramp(d["ramp"], d["edges"].size() + 1)
		for extra in ["land", "sea"]:
			if d.has(extra):
				out.append(Color(d[extra]))
	return out


## Draw the chosen layer at the chosen moment.
func refresh() -> void:
	if info.is_empty():
		return
	last_status = ""
	var img: Image = history.get_relief(moment)
	if img == null:
		last_status = "no heights for moment %d" % moment
	else:
		# the shader draws the coast where `land` crosses one half: given the heights themselves,
		# that is half a metre above the sea
		_set_tex("relief", ["relief", "land"], img)
	# on the other layers the shading must not hide the colour
	_set_param("hillshade_strength", 0.55 if layer == "relief" else 0.2)
	if layer == "relief":
		_set_param("style", 3)
		host.explorer.apply_classes_to(host.explorer.defs["relief"]["classes"]["m"], _set_param)
	else:
		var cls: Image = history.get_classes(layer, moment, PackedFloat32Array(LAYERS[layer].get("edges", [])))
		if cls == null:
			last_status = "no %s for moment %d" % [layer, moment]
		else:
			_set_tex("class", ["field_nearest"], cls)
		var cols := colours(layer)
		cols.resize(33)
		_set_param("colors", cols)
		_set_param("style", 2)
	_set_param("has_particles", show_edges)
	if show_edges:
		var lines: Image = history.get_edges(moment, PackedColorArray(EDGE_COLOURS.map(func(c): return Color(c))))
		if lines == null:
			last_status = "no edges for moment %d" % moment
		else:
			_set_tex("edges", ["particles"], lines)
	if show_motion:
		arrows = history.get_arrows(moment, ARROW_MYR)
	ui.marks.queue_redraw()
	ui.status.text = last_status
	_sync_ui()


func _sync_ui() -> void:
	ui.layers.select(ORDER.find(layer))
	ui.slider.set_value_no_signal(moment)
	ui.time.text = "%s of %s Myr" % [String.num(info.times[moment]), String.num(info.times[-1])]
	ui.now.text = "%d plates. Sea level %+.0f m against the start." % [info.plates[moment], info.sea_level[moment] - info.sea_level[0]]
	ui.caption.text = LAYERS[layer]["caption"] + ("\n" + EDGE_NOTE if show_edges else "")
	ui.event.text = _event_text()
	ui.label_box.visible = panel.visible and layer == "relief"
	var key := "%s %s %s %s" % [layer, show_edges, show_motion, show_hotspots]
	if ui.legend.get_meta("key", "") != key:
		ui.legend.set_meta("key", key)
		_build_legend()
	_show_point()


## The last join or split up to the moment shown.
func _event_text() -> String:
	var last = null
	for e in events:
		if e["time"] > info.times[moment] + 1e-6:
			break
		last = e
	if last == null:
		return "No plates joined or split yet."
	var what: String = {"join": "plate %d joined plate %d", "suture": "plate %d broke off plate %d along an old seam",
			"cut": "plate %d split off plate %d", "transform": "plate %d broke off plate %d along old sea floor, which now sinks"}[last["kind"]]
	return "Last event, %s Myr: %s." % [String.num(last["time"]), what % [last["other"], last["plate"]]]


func _build_legend() -> void:
	for c in ui.legend.get_children():
		c.queue_free()
	_build_layer_legend()
	if show_edges:
		for k in [1, 2, 3]:
			_legend_row(Color(EDGE_COLOURS[k]), EDGE_NAMES[k])
	if show_hotspots:
		_legend_row(HOTSPOT_COLOUR, "ring: hotspot (does not move)")
	if show_motion:
		_legend_row(Color.WHITE, "arrow: the plate's way in %d Myr" % ARROW_MYR)


func _build_layer_legend() -> void:
	if layer == "plates":
		return
	var cols: PackedColorArray
	var edges: Array
	var unit := "Myr"
	if layer == "relief":
		var c: Dictionary = host.explorer.defs["relief"]["classes"]["m"]
		edges = c["edges"]
		cols = host.explorer._class_colours(c)
		unit = "m"
	elif layer == "crust":
		for i in 2:
			_legend_row(colours(layer)[i], LAYERS[layer]["names"][i])
		return
	else:
		edges = LAYERS[layer]["edges"]
		cols = colours(layer)
	for k in range(edges.size(), -1, -1):
		var t: String
		if k == edges.size():
			t = "≥ %d %s" % [edges[-1], unit]
		elif k == 0:
			t = "< %d" % edges[0]
		else:
			t = "%d – %d" % [edges[k - 1], edges[k]]
		_legend_row(cols[k], t)
	if LAYERS[layer].has("land"):
		_legend_row(Color(LAYERS[layer]["land"]), "other continental crust" if layer == "belts" else "continental crust")
	if LAYERS[layer].has("sea"):
		_legend_row(Color(LAYERS[layer]["sea"]), "sea floor")


func _legend_row(c: Color, text: String) -> void:
	var row := HBoxContainer.new()
	var sw := ColorRect.new()
	sw.color = c
	sw.custom_minimum_size = Vector2(22, 13)
	row.add_child(sw)
	row.add_child(_label(text, 12, false))
	ui.legend.add_child(row)


# ---------------------------------------------------------------- marks over the picture

const HOTSPOT_COLOUR := Color(1.0, 0.35, 0.95)


## Hotspots and motion arrows, at their places on the globe or map.
func _draw_marks() -> void:
	var m: Control = ui.marks
	if show_motion:
		for i in range(0, arrows.size(), 4):
			var a = _at(arrows[i], arrows[i + 1])
			var b = _at(arrows[i + 2], arrows[i + 3])
			if a == null or b == null:
				continue
			# not across the seam of a flat map
			if projection > 0 and a.distance_to(b) > 200.0:
				continue
			for style in [[Color.BLACK, 4.0], [Color.WHITE, 1.8]]:
				m.draw_line(a, b, style[0], style[1], true)
				if a.distance_to(b) > 3.0:
					var back: Vector2 = (a - b).normalized() * 7.0
					m.draw_line(b, b + back.rotated(0.5), style[0], style[1], true)
					m.draw_line(b, b + back.rotated(-0.5), style[0], style[1], true)
	if show_hotspots:
		for i in range(0, hotspots.size(), 2):
			var p = _at(hotspots[i], hotspots[i + 1])
			if p != null:
				m.draw_arc(p, 7.0, 0.0, TAU, 24, Color.BLACK, 5.0, true)
				m.draw_arc(p, 7.0, 0.0, TAU, 24, HOTSPOT_COLOUR, 2.5, true)


## The place on the screen, or null behind the globe or under the panel.
func _at(lat: float, lon: float):
	var p = host.lat_lon_to_screen(lat, lon)
	return null if p == null or p.x < host.CONTENT_LEFT else p


## The slider's place of a time: the moment's number, with a fraction between two moments.
func moment_of(time: float) -> float:
	var k: int = info.times.bsearch(time)
	if k == 0 or k >= info.times.size():
		return clampf(k, 0.0, info.times.size() - 1.0)
	return k - 1 + (time - info.times[k - 1]) / (info.times[k] - info.times[k - 1])


## Ticks over the slider: joins above, splits below.
func _draw_ticks() -> void:
	var t: Control = ui.ticks
	if info.is_empty() or info.times[-1] <= 0.0:
		return
	# the slider's knob keeps half its width from the ends
	var knob: float = ui.slider.get_theme_icon("grabber").get_width()
	for e in events:
		var x: float = knob / 2.0 + moment_of(e["time"]) / (info.times.size() - 1) * (t.size.x - knob)
		var join: bool = e["kind"] == "join"
		t.draw_line(Vector2(x, 1.0 if join else t.size.y - 8.0), Vector2(x, 8.0 if join else t.size.y - 1.0), Color(EDGE_COLOURS[2 if join else 1]).lightened(0.25), 2.0)


# ---------------------------------------------------------------- a clicked place

func pick(lat: float, lon: float) -> void:
	picked = Vector2(lat, lon)
	_show_point()


## The stored values of the cell at the clicked place, at this moment.
func point() -> Dictionary:
	return {} if picked == null else history.get_point(moment, picked.x, picked.y)


func _show_point() -> void:
	var d := point()
	if d.is_empty():
		ui.point.text = ""
		return
	var lines := ["%.1f°%s %.1f°%s" % [absf(picked.x), "N" if picked.x >= 0.0 else "S", absf(picked.y), "E" if picked.y >= 0.0 else "W"],
		"plate %d, %s crust" % [d["plate"], "continental" if d["continental"] > 0.0 else "oceanic"],
		"height %.0f m (the cell's own, not blended)" % d["elevation"],
		"crust %.1f km thick, %.1f Myr old" % [d["thickness"] / 1000.0, d["age"]]]
	if d["plume"] > 0.0:
		lines.append("of it %.1f km from a hotspot" % (d["plume"] / 1000.0))
	if not is_nan(d["belt"]):
		lines.append("last mountain building %.1f Myr before" % d["belt"])
	if d.has("speed_cm_per_yr"):
		lines.append("the plate moves %.1f cm a year here" % d["speed_cm_per_yr"])
	if d.has("edge_kind"):
		lines.append("edge with plate %d, %s, %.1f cm a year (%.0f° to the edge)" % [d["edge_other"],
				["at rest", "spreading", "sinking", "sliding"][d["edge_kind"]], d["edge_speed_cm_per_yr"], absf(d["edge_angle"])])
	ui.point.text = "\n".join(lines)


# ---------------------------------------------------------------- controls

func _label(text: String, size: int, wrap := true) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	if wrap:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD
	return l


func _build_ui(ui_layer: CanvasLayer) -> void:
	panel = host.left_scroll(host.LEFT_W)
	panel.name = "HistoryPanel"
	ui_layer.add_child(panel)
	var pc := PanelContainer.new()
	pc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	panel.add_child(pc)
	var box := VBoxContainer.new()
	box.custom_minimum_size = Vector2(host.explorer.PANEL_W, 0)
	pc.add_child(box)
	var head := HBoxContainer.new()
	var title := _label("Plate history", 16, false)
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
	ui.layers = ItemList.new()
	ui.layers.auto_height = true
	for id in ORDER:
		ui.layers.add_item(LAYERS[id]["title"])
	ui.layers.item_selected.connect(func(i): select_layer(ORDER[i]))
	box.add_child(ui.layers)
	ui.proj = OptionButton.new()
	for n in ["Globe", "Map", "Equal-area map"]:
		ui.proj.add_item(n)
	ui.proj.item_selected.connect(set_projection)
	box.add_child(ui.proj)
	for c in [["edges", "Plate edges by kind", func(on): show_edges = on; refresh()],
			["motion", "Plate motion", func(on): show_motion = on; refresh()],
			["hotspots", "Hotspots", func(on): show_hotspots = on; refresh()]]:
		var b := CheckBox.new()
		b.text = c[1]
		b.toggled.connect(c[2])
		ui[c[0]] = b
		box.add_child(b)
	ui.edges.set_pressed_no_signal(show_edges)
	ui.hotspots.set_pressed_no_signal(show_hotspots)
	ui.now = _label("", 12)
	box.add_child(ui.now)
	ui.event = _label("", 12)
	box.add_child(ui.event)
	ui.legend = VBoxContainer.new()
	ui.legend.add_theme_constant_override("separation", 1)
	box.add_child(ui.legend)
	ui.point = _label("", 13)
	box.add_child(ui.point)
	ui.caption = _label("", 12)
	ui.caption.modulate = Color(1, 1, 1, 0.8)
	box.add_child(ui.caption)
	ui.status = _label("", 13)
	ui.status.add_theme_color_override("font_color", Color(1, 0.5, 0.4))
	box.add_child(ui.status)
	box.add_child(_label("Click a place for its values. Space plays, arrows step, M globe/map.", 11))

	ui.marks = Control.new()
	ui.marks.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui.marks.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.marks.draw.connect(_draw_marks)
	ui_layer.add_child(ui.marks)

	# on the picture itself, so that it is in every screenshot
	ui.label_box = PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.1, 0.12, 0.16, 0.8)
	sb.set_content_margin_all(5)
	ui.label_box.add_theme_stylebox_override("panel", sb)
	ui.label_box.position = Vector2(host.CONTENT_LEFT + 8.0, 10.0)
	ui.label_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.label_box.add_child(_label("Heights blended between cells about 235 km wide", 12, false))
	ui_layer.add_child(ui.label_box)

	bar = PanelContainer.new()
	bar.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	bar.offset_top = -44
	bar.offset_left = host.CONTENT_LEFT
	bar.offset_right = -8
	bar.offset_bottom = -8
	ui_layer.add_child(bar)
	var row := HBoxContainer.new()
	bar.add_child(row)
	ui.play = Button.new()
	ui.play.text = "▶"
	ui.play.custom_minimum_size = Vector2(36, 0)
	ui.play.pressed.connect(toggle_play)
	row.add_child(ui.play)
	ui.speed = OptionButton.new()
	for s in SPEEDS:
		ui.speed.add_item("%s moments/s" % String.num(s))
	ui.speed.select(speed)
	ui.speed.item_selected.connect(func(i): speed = i)
	row.add_child(ui.speed)
	ui.slider = HSlider.new()
	ui.slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ui.slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	ui.slider.value_changed.connect(func(v): set_moment(int(v)))
	row.add_child(ui.slider)
	ui.ticks = Control.new()
	ui.ticks.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui.ticks.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.ticks.draw.connect(_draw_ticks)
	ui.slider.add_child(ui.ticks)
	ui.slider.tooltip_text = "Marks above: plates joined; below: a plate split"
	ui.time = _label("", 14, false)
	ui.time.custom_minimum_size = Vector2(150, 0)
	ui.time.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	row.add_child(ui.time)
