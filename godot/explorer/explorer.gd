extends Node
## Explorer mode of the viewer (SPEC.md P9, V0 and V1): named maps with plain legends, one
## timeline (year, season, month, now), atlas cartography, a point view with a climate
## chart. Data come from a saved run (`ClimateArchive`) or, for "now" only, from the live
## model (`ClimateModel`). All products are computed in Rust; this script uploads images,
## sets shader parameters and builds the UI. Map definitions: explorer/maps.json.

const ClimateChart := preload("res://explorer/climate_chart.gd")
const HeatChart := preload("res://explorer/heat_chart.gd")
const MeteogramChart := preload("res://explorer/meteogram.gd")
const FlowLayer := preload("res://explorer/flow_layer.gd")

const SCALES := ["year", "season", "month", "now"]
const SCALE_NAMES := ["Year", "Season", "Month", "Now"]
## Width of the panel's content (the scroll area is main.gd's LEFT_W).
const PANEL_W := 286.0
## Display grid of the products (0.5°).
const DISPLAY_W := 720
const DISPLAY_H := 360
## The drawn relief (hill shading, height colours, coast) of a heightmap that has as many rows: 0.25°. The
## climate maps and all numbers stay on the display grid.
const RELIEF_W := 1440
const RELIEF_H := 720
## Live snapshots: map → [model field, level (-1 = lowest), scale, offset, unit].
const LIVE_FIELDS := {
	"rainfall": ["precip", 0, 86400.0, 0.0, "mm/day"],
	"temperature": ["tas", 0, 1.0, -273.15, "°C"],
	"humidity": ["rh", -1, 100.0, 0.0, "%"],
	"clouds": ["clt", 0, 100.0, 0.0, "%"],
}
## Wind levels: id → [label, live (u, v, T) fields, particle speed (px/s per m/s), colour
## limit of the temperature departure (K)].
const WIND_LEVELS := {
	"surface": ["Surface (10 m)", ["uas", "vas", "tas"], 3.0, 6.0],
	"850": ["850 hPa (≈1.5 km)", ["u850", "v850", "t850"], 2.2, 6.0],
	"250": ["250 hPa (jet streams)", ["u250", "v250", "t250"], 0.9, 6.0],
}
const WIND_ORDER := ["surface", "850", "250"]
## The present values shown for a clicked place in a live model (field, level (-1 lowest),
## scale, offset, unit, label).
const PRESENT := [
	["tas", 0, 1.0, -273.15, "°C", "temperature"],
	["precip", 0, 86400.0, 0.0, "mm/day", "rain and snow"],
	["rh", -1, 100.0, 0.0, "%", "relative humidity"],
	["clt", 0, 100.0, 0.0, "%", "cloud cover"],
]
## Captions of the two views (the "Smooth / Model grid" switch).
const VIEW_SMOOTH := "Smooth view: interpolated between the model cells (cubic, never beyond the values of the neighbouring cells); no detail finer than the model grid is added."
const VIEW_GRID := "Model grid view: each model cell drawn with its own value."
const VIEW_DRAWN := "Drawn detail (INVENTED): the clouds and rain inside each model cell are made up by a pattern that moves with the model's 850 hPa wind; averaged over each model cell they give the model's own value. Only at Now; never in climate maps, scores or the values of a clicked place."
const COVER_NOW := "Cloud cover: clt_now, the cover of this step's clouds (the map, the planet, the drawn detail and a clicked place; the model's clt, which the radiation used, is one step older)."
const COVER_CLT := "Cloud cover: clt, the cover the radiation used (this run saved no clt_now, the cover of the step's own clouds)."
const COVER_ANOMALY := "Cloud cover: clt, the cover the radiation used, against its climatology (the climatology is of clt)."
const CLOUD_BRIGHT := "Cloud brightness: c τ / (τ + 7.7) of each model cell's cover c and cloud water (clwvi; optical depth τ for the run's droplets, ice counted as liquid), the formula of the drawn detail."
const CLOUD_BY_COVER := "Cloud brightness follows the cover alone (this step has no cloud water)."
## Invented storms (owner, question 114): the caption's sentence with the switch on and off,
## and the notes of the legend (every value not from a paper is marked as an assumption).
const VIEW_STORMS := "Invented storms ON: where the model has a warm-core vortex over warm sea that passes the genesis tests of Komacek et al. 2020 (ventilation index ≤ 0.145, absolute vorticity ≥ 1.2e-5 s⁻¹, potential intensity ≥ 33 m/s), a storm is drawn in while the model's low keeps a warm core: its wind profile (Chavas, Lin & Emanuel 2015), strengthening and weakening towards the potential intensity at the average rates observed on Earth (Emanuel 2000; an assumption on other planets), its size (Chavas & Reed 2019, scaled once to Earth's median radius of 12 m/s winds, Chavas & Emanuel 2010), its radius of largest wind (Chavas & Knaff 2022), its lower pressure and its spiral of cloud and rain. Each model cell's mean wind, pressure, cloud and rain stay the model's."
const VIEW_STORMS_OFF := "Invented storms OFF: no storm is drawn in."
const STORM_NOTES := [
	"Invented storms: drawn only where the model has a vortex (sea-level low ≥ 2 hPa below its surroundings, warm core) that passes the genesis tests for a day, and only while it keeps a warm core; never in climate maps, scores or classes.",
	"Drawn central pressures are too low: about 25 hPa below the observed wind–pressure relation of Knaff & Zehr 2007 for the same wind, down to 790 hPa on Earth (Earth's record: 870 hPa). Open question 133.",
	"Sources: potential intensity Bister & Emanuel 2002 (Ck/CD = 0.7, one value for every planet, an assumption after Komacek et al. 2020); ventilation Tang & Emanuel 2012, Chavas 2017; genesis thresholds Komacek et al. 2020 / Hoogewind et al. 2020; tracking Bengtsson et al. 2007, Ullrich & Zarzycki 2017; profile Chavas, Lin & Emanuel 2015; outer radius Chavas & Reed 2019; radius of strongest wind Chavas & Knaff 2022; growth 12 m/s and decay 8 m/s a day over sea, 20 m/s a day over land (Emanuel 2000: observed on Earth, an assumption on other planets).",
	"Assumptions (no paper found): fade-out as the warm core falls from 0.5 K to 0; over after 18 h without one (a shorter gap is drawn across, as tracks bridge gaps); inflow angle 20°; eye 0.6 × the radius of the strongest wind; bands from 17 m/s, eye from 30 m/s.",
]
## Hart's (2003) frontal test, on or off for the run (the legend says which).
const STORM_HART_ON := "Frontal lows (Hart 2003: 900–600 hPa thickness asymmetry ≥ 10 m, 24 h mean) are not drawn as storms."
const STORM_HART_OFF := "This run does not save the 900–600 hPa thickness, so Hart's (2003) frontal test is off: a warm-core winter low can be drawn as a storm."
const VIEW_DRAWN_OLDER := "This hour is still being drawn: the drawn detail shown is of %s until it is ready."
const VIEW_GROUND := "Drawn ground view: temperature, the climate classes, the planet's growing season and a clicked place's climate chart and weather are at the height of the drawn relief, t − Γ (z_ground − z_model), with the model's own lapse rate of each cell and calendar month (2 m to 850 hPa; the same correction as the P8 maps and station tables). Rain, snow and the value of a clicked model cell are the model's own (no rain over mountains)."
const VIEW_GROUND_TIP := "Temperature and climate at the height of the drawn relief, with the model's own lapse rate (rain and snow stay the model's)."
const VIEW_GROUND_NONE := "Drawn ground: this run has no heightmap, or saved no monthly t850 and surface pressure for the model's lapse rate."
## Maps that can show drawn detail at "Now" (view 4 of docs/plans/fine-detail.md), with what
## the shader draws: 0 the planet's clouds, 1 cloud cover in %, 2 rain in mm/day.
const DETAIL_MAPS := {"planet": 0, "clouds": 1, "rainfall": 2}
## Ekman drift: particle speed (px/s per m/s), colour limit of the SST departure (K).
const OCEAN_SPEED := 500.0
const OCEAN_LIMIT := 3.0
## Isobar interval [hPa]; the meteogram's half window [days].
const ISOBAR_HPA := 4.0
const METEOGRAM_DAYS := 3.0

var host: Node  # main.gd
var archive: RefCounted  # ClimateArchive, or null in live mode
var model: Node  # ClimateModel in live mode
var info := {}
var defs := {}
var order := []

var map_id := "planet"
var scale := 0
var index := 0
var anomaly := false
var alt := false
var expert_raw := false  # archive Expert mode: a raw variable instead of a map
var raw_var := ""
var raw_level := 0
var playing := false
var play_accum := 0.0
## Smooth playback at "Now" (play.gd); its note in the caption while it plays.
var play
var play_note := ""
## The map shown cannot play the light way (the old step-and-refresh is used).
var play_failed := false
var projection := 0  # 0 globe, 1 map, 2 equal-area map

var globe_mat: ShaderMaterial
var map_mat: ShaderMaterial
var tex := {}
var cmap_seq: Texture2D
var cmap_div: Texture2D
var ui := {}
var panel: ScrollContainer
var bar: PanelContainer
## Map id -> why the map cannot be drawn from the current source ("" = it can).
var reasons := {}
## Shown after a map that is not available here was asked for (until the next choice).
var fallback_note := ""
## why drawn detail is not shown at this step (set again by every refresh)
var detail_note := ""
## Live model: the maps have no data yet (the model has not run).
var live_note := ""
var last_status := ""
var legend_key := ""
var flow: Node  # FlowLayer
var wind_level := "surface"
var centres := PackedFloat64Array()  # [lat, lon, hPa, high, ...] of the drawn isobars
## While playing "Now": the centres of the next saved hour and the mix towards it (0–1);
## marks found in both move between them, the others fade out and in (`fade_marks`).
var centres_next := PackedFloat64Array()
var centres_mix := 0.0
## How the H and L marks were found (the legend's sentence; from `get_pressure`).
var centre_note := ""
var picked = null  # Vector2(lat, lon) of the point view, or null
var live_has_relief := false
## The smooth view (default) or the model grid.
var smooth := true
## Values at the drawn ground (the "Drawn ground" view; ClimateArchive.set_ground).
var ground := false
## Drawn detail chosen per map (on by default in the live planet view, owner 2026-12-17).
var drawn := {"planet": true, "clouds": false, "rainfall": false, "winds": false}
## The "Invented storms" switch inside Drawn detail (on by default, owner, question 114).
var storms_switch := true
## The run's storm tracks were being found at the last refresh (refresh again when found).
var storms_pending := false
## Whether the last refresh shows drawn detail; the time [ms] the last new drawing took on
## the CPU (the cell values for the shader; 0 when the step was kept).
var detail_shown := false
## The idle read-ahead to disk is running (`_idle_tick`).
var idle_on := false
var detail_ms := 0.0
## The drawn detail shown from the detail texture ("<archive id>|<index>", "" none), whether it
## has cloud water, the run's droplet radius [µm], and the "Now" index asked for and still being
## drawn (−1 none).
var det_baked := ""
var det_baked_index := -1
var det_water := false
var det_r_liquid := 10.0
var det_waiting := -1
## The drawn-detail textures (one hour each, drawn on the GPU; their size from ClimateArchive):
## two of them, `bake_vp` the one shown and the other drawn into in BAKE_STRIPS strips, one per
## frame, so that no frame draws a whole hour; shown when complete. Their material (shared: only
## the one drawn into is updated) and textures, and the run whose cell map it holds.
const BAKE_STRIPS := 16
var bake_vp: SubViewport
var bake_vps: Array[SubViewport] = []
var bake_rects: Array[ColorRect] = []
var bake_mat: ShaderMaterial
var bake_tex := {}
var bake_map_for := ""
## The next strip to draw into the hidden texture (−1: none being drawn), and what it will hold.
var bake_strip := -1
## the process frame the last strip was queued in
var bake_frame := -1
var bake_next := {}
## The texture the drawing under way goes into.
var bake_back: SubViewport = null
var bake_size := Vector2i.ZERO
## The caption without the note on an older drawn hour, and its end (`_set_caption`).
var caption_head := ""
var caption_tail := ""
## Tidally locked planet: Vector2(lat, lon) of the substellar point and where it comes from,
## or null; `far_side` shows the side away from the star.
var star = null
var star_source := ""
var far_side := false
## Ocean map of a run with its own currents: the whole moving layer (true) or the mixed
## layer (false, the default).
var ocean_layer := false
## The map shown needs the label of drawn detail (visible only with the explorer).
var detail_labelled := false
## _scale_has answers for the open run (reset when a run is opened).
var scale_cache := {}


func setup(host_: Node, layer: CanvasLayer, seq: Texture2D, div: Texture2D) -> void:
	host = host_
	cmap_seq = seq
	cmap_div = div
	var f := FileAccess.open("res://explorer/maps.json", FileAccess.READ)
	var parsed = JSON.parse_string(f.get_as_text())
	defs = parsed["maps"]
	order = parsed["order"]
	globe_mat = ShaderMaterial.new()
	globe_mat.shader = load("res://shaders/atlas_globe.gdshader")
	map_mat = ShaderMaterial.new()
	map_mat.shader = load("res://shaders/atlas_map.gdshader")
	flow = FlowLayer.new()
	flow.ex = self
	add_child(flow)
	_set_param("particles", flow.texture())
	play = load("res://explorer/play.gd").new(self)
	_build_ui(layer)


# ---------------------------------------------------------------- sources

func open_archive(path: String) -> bool:
	archive = ClassDB.instantiate("ClimateArchive")
	if not archive.open(path, DISPLAY_W, DISPLAY_H):
		ui.status.text = archive.get_last_error()
		push_error("cannot open run %s: %s" % [path, archive.get_last_error()])
		archive = null
		return false
	# drawn hours kept on disk beside the run (owner, 2026-12-18, ruling 2): --play-disk=<MB>,
	# 0 for none (default 2048)
	if host != null and host.args.has("play-disk"):
		archive.set_play_disk(int(host.args["play-disk"]))
	# --storms=off: the drawn detail without invented storms (as before question 114)
	if host != null and host.args.has("storms"):
		storms_switch = str(host.args["storms"]) != "off"
	archive.set_storms(storms_switch)
	model = null
	info = archive.get_info()
	_set_relief(archive, archive.get_relief(), archive.get_land())
	_set_common(info.get("has_heightmap", false), float(info.get("radius", 6.371e6)))
	ui.source.text = "%s (T%d, %s)" % [path.get_file(), info.truncation, info.get("planet", "")]
	_set_star(info.get("substellar", null), info.get("substellar_source", ""))
	# sea level needs the relief and the model's lapse rate (the switch is hidden otherwise)
	if alt and not (_has_relief() and bool(info.get("ground_possible", false))):
		alt = false
	_fill_raw_vars()
	archive.set_smooth(smooth)
	ground = ground and bool(info.get("ground_possible", false))
	archive.set_ground(ground)
	_forget_pick()
	live_note = ""
	scale_cache = {}
	_update_availability()
	if _scale_count(0) > 0:
		scale = 0
	else:
		scale = 3
	refresh()
	return true


func use_live(m: Node) -> void:
	archive = null
	model = m
	info = {}
	var r = m.get_relief_image(DISPLAY_W, DISPLAY_H)
	var has_relief: bool = r != null
	if has_relief:
		_set_relief(m, r, m.get_land_image(DISPLAY_W, DISPLAY_H))
	_set_tex("surface", m.get_bare_surface_image(DISPLAY_W, DISPLAY_H))
	_set_common(has_relief, 6.371e6)
	ui.source.text = "live model"
	live_has_relief = has_relief
	var orbit: Dictionary = m.get_orbit_info()
	_set_star(Vector2(0.0, orbit["substellar_lon"]) if orbit.get("tidally_locked", false) else null,
			"the case's orbit")
	expert_raw = false
	_forget_pick()
	scale = 3
	index = 0
	_update_availability()
	refresh()


## Fields the live model must put in its snapshots for the current map.
func live_fields() -> PackedStringArray:
	var out := PackedStringArray(["clt"])
	if LIVE_FIELDS.has(map_id):
		out.append(LIVE_FIELDS[map_id][0])
	if map_id == "winds":
		out.append_array(PackedStringArray(WIND_LEVELS[wind_level][1]))
		out.append("psl")
	# the present values at a clicked place
	for pf in PRESENT:
		if not out.has(pf[0]):
			out.append(pf[0])
	for w in ["uas", "vas"]:
		if not out.has(w):
			out.append(w)
	return out


## The relief's textures: at 0.25° where `source` has a heightmap that fine, else the coarse pictures.
func _set_relief(source: Object, coarse: Image, coarse_land: Image) -> void:
	var fine: Image = source.get_fine_relief(RELIEF_W, RELIEF_H)
	_set_tex("relief", fine if fine != null else coarse)
	_set_tex("land", source.get_fine_land(RELIEF_W, RELIEF_H) if fine != null else coarse_land)


func _set_common(has_relief: bool, radius: float) -> void:
	for m in [globe_mat, map_mat]:
		m.set_shader_parameter("has_relief", has_relief)
		m.set_shader_parameter("planet_radius", radius)
		# coarse heightmaps need a stronger relief to read; 0.5° display: ×30
		m.set_shader_parameter("relief_exaggeration", 30.0)


func _set_tex(name: String, img: Image) -> void:
	if img == null:
		return
	# Godot's compatibility renderer keeps the filter on the texture, not the sampler: one
	# texture bound to a linear and a nearest sampler is drawn nearest (blocky). The
	# categorical maps' nearest sampler gets its own texture.
	if name == "field":
		_set_tex("field_n", img)
	var t: ImageTexture = tex.get(name)
	if t == null or t.get_width() != img.get_width() or t.get_height() != img.get_height():
		t = ImageTexture.create_from_image(img)
		tex[name] = t
	else:
		t.update(img)
	var uniforms := {"field": ["field"], "field_n": ["field_nearest"], "relief": ["relief"], "land": ["land"],
			"surface": ["surface"], "clouds": ["clouds"], "iso": ["iso_field"]}
	for m in [globe_mat, map_mat]:
		for u in uniforms.get(name, []):
			m.set_shader_parameter(u, t)


# ---------------------------------------------------------------- time

func _scale_count(s: int) -> int:
	if archive == null:
		return 1 if s == 3 else 0
	match s:
		0:
			return 1 if info.monthly_vars.size() > 0 or info.mean_vars.size() > 0 else 0
		1:
			return 4 if info.monthly_vars.size() > 0 else 0
		2:
			return info.months.size() if info.monthly_vars.size() > 0 else 0
		_:
			return info.snapshot_days.size()


func _allowed_scales() -> Array:
	var d: Dictionary = defs[map_id]
	var out := []
	for s in 4:
		if expert_raw:
			# Expert: only the scales the chosen variable has
			if _scale_count(s) > 0 and (archive == null or archive.any_available("raw:" + raw_var, s)):
				out.append(s)
		elif d.scales.has(SCALES[s]) and _scale_has(map_id, s, wind_level):
			out.append(s)
	return out


## Whether map `id` has data at some index of scale `s` (winds: at level `lv`). Live
## model: only "Now", and map_reason decides.
func _scale_has(id: String, s: int, lv: String) -> bool:
	if _scale_count(s) == 0:
		return false
	if archive == null:
		return true
	var d: Dictionary = defs[id]
	var prod: String = d.get("alt_product", d.get("product", "")) if alt and id == map_id else d.get("product", "")
	var key := "%s|%d|%s|%s" % [id, s, lv, prod]
	if not scale_cache.has(key):
		var ok: bool
		match d.style:
			"planet":
				# a period the run does not fully cover is never shown as that period
				ok = false
				for i in _scale_count(s):
					ok = ok or archive.covers(s, i)
			"relief":
				ok = info.get("has_heightmap", false)
			"winds":
				ok = archive.any_flow("wind:" + lv, s)
			"ocean":
				ok = archive.any_flow("ocean", s)
			_:
				ok = archive.any_available(prod, s)
		scale_cache[key] = ok
	return scale_cache[key]


## Why map `id` cannot be drawn from the current source, in plain words ("" if it can).
func map_reason(id: String) -> String:
	var d: Dictionary = defs[id]
	if archive != null:
		for s in 4:
			if not d.scales.has(SCALES[s]):
				continue
			for lv in (WIND_ORDER if d.style == "winds" else [wind_level]):
				if _scale_has(id, s, lv):
					return ""
		if d.style == "categorical" and info.get("coverage_note", "") != "":
			return "The classes need every month of the year: %s." % info["coverage_note"]
		var named: String = info.get("heightmap_named", "")
		if d.has("missing_run_named") and named != "":
			return d["missing_run_named"].replace("{path}", named)
		return d.get("missing_run", "The run has no data for this map.")
	if model == null:
		return "No run or model is open."
	return live_reason(id, host.known_fields, live_has_relief)


## Why map `id` cannot be drawn from a live model with these output fields ("" if it can).
func live_reason(id: String, fields: PackedStringArray, has_relief: bool) -> String:
	var d: Dictionary = defs[id]
	var ok := false
	match d.style:
		"planet":
			ok = true
		"relief":
			ok = has_relief
		"winds":
			ok = fields.has("uas")
		"ocean", "categorical":
			ok = false
		_:
			ok = LIVE_FIELDS.has(id) and fields.has(LIVE_FIELDS[id][0])
	ok = ok and d.scales.has("now")
	return "" if ok else d.get("missing_live", "The live model has no data for this map.")


## The titles of the maps a saved run cannot show (for the start page), or null if the run
## does not open. Uses the same rules as the greyed-out map list.
func run_lacks(path: String):
	var a = ClassDB.instantiate("ClimateArchive")
	if not a.open(path, 16, 8):
		return null
	var keep := [archive, info, scale_cache, model]
	archive = a
	info = a.get_info()
	scale_cache = {}
	model = null
	var out := []
	for id in order:
		if map_reason(id) != "":
			out.append(defs[id].title)
	archive = keep[0]
	info = keep[1]
	scale_cache = keep[2]
	model = keep[3]
	return out


## The titles of the maps a live case cannot show, from its output fields.
func live_lacks(fields: PackedStringArray, has_relief: bool) -> Array:
	var out := []
	for id in order:
		if live_reason(id, fields, has_relief) != "":
			out.append(defs[id].title)
	return out


## Recompute which maps (and wind levels) the current source can draw; grey out the rest.
func _update_availability() -> void:
	reasons = {}
	for id in order:
		reasons[id] = map_reason(id)
	# the ocean map: the run's own currents, where it saved them, else the wind drift
	var currents := _has_currents()
	for i in order.size():
		var dd: Dictionary = defs[order[i]]
		if dd.style == "ocean":
			ui.maps.set_item_text(i, dd.get("title_currents", dd.title) if currents else dd.title)
	if currents:
		ui.ocean_level.set_item_text(0, "Surface layer (%s)" % _depth_text("mixed_layer_depth"))
		ui.ocean_level.set_item_text(1, "Whole moving layer (%s)" % _depth_text("ocean_layer_depth"))
	var lines := []
	for i in order.size():
		var why: String = reasons[order[i]]
		ui.maps.set_item_disabled(i, why != "")
		ui.maps.set_item_tooltip(i, why)
		if why != "":
			lines.append("%s: %s" % [defs[order[i]].title, why])
	if archive != null and info.get("coverage_note", "") != "":
		lines.append("The year, the seasons and months without data, the vegetation colours and the heat chart: %s." % info["coverage_note"])
	ui.unavailable.text = "" if lines.is_empty() else "Greyed out here:\n" + "\n".join(lines)
	ui.unavailable.visible = not lines.is_empty()
	var first_level := ""
	for i in WIND_ORDER.size():
		var ok := archive == null
		if archive != null:
			for s in 4:
				ok = ok or archive.any_flow("wind:" + WIND_ORDER[i], s)
		ui.level.set_item_disabled(i, not ok)
		ui.level.set_item_tooltip(i, "" if ok else "The run saved no winds at this level.")
		if ok and first_level == "":
			first_level = WIND_ORDER[i]
	if first_level != "" and ui.level.is_item_disabled(WIND_ORDER.find(wind_level)):
		wind_level = first_level


func _first_available_map() -> String:
	for id in order:
		if reasons.get(id, "") == "":
			return id
	return "planet"


## Whether the current map has data at (scale, index); always true for the V0 maps, whose
## availability the products report themselves.
func map_available(s: int, i: int) -> bool:
	match defs[map_id].style:
		"winds":
			return model != null if archive == null else archive.has_flow("wind:" + wind_level, s, i)
		"ocean":
			return archive != null and archive.has_flow("ocean", s, i)
	return true


## The ocean flow drawn for a saved run at (scale, index): the run's own currents where it
## saved them ("mixed" or "layer", as chosen), else the wind drift ("drift"); "" if none.
func _ocean_kind(s: int, i: int) -> String:
	if archive == null:
		return ""
	var mine := "layer" if ocean_layer else "mixed"
	if archive.has_flow("ocean:" + mine, s, i):
		return mine
	if archive.has_flow("ocean:mixed", s, i):
		return "mixed"
	return "drift" if archive.has_flow("ocean:drift", s, i) else ""


## Whether the open run saved its own ocean currents (at any climate scale): `kind`
## "mixed" (uo, vo) or "layer" (uo_layer, vo_layer).
func _has_currents(kind := "mixed") -> bool:
	if archive == null:
		return false
	for s in 3:
		if archive.any_flow("ocean:" + kind, s):
			return true
	return false


## "the top 50 m" from the run's config value `key`, or "of unknown depth" without one.
func _depth_text(key: String) -> String:
	return "the top %d m" % roundi(info[key]) if info.has(key) else "of unknown depth"


## "day 2567.1" of "Now" index `i` of a saved run.
func _now_label(i: int) -> String:
	return "day %.1f" % info.snapshot_days[i] if archive != null and i >= 0 and i < info.snapshot_days.size() else "an earlier hour"


func period_label() -> String:
	match scale:
		0:
			return "annual mean"
		1:
			return "%s mean" % info.seasons[index] if archive else ""
		2:
			return "%s mean" % info.months[index] if archive else ""
		_:
			if archive == null:
				return "now, day %.2f" % model.get_time_days()
			return "day %.1f%s" % [info.snapshot_days[index], " (anomaly)" if anomaly else ""]


func set_scale(s: int) -> void:
	scale = s
	index = 0
	anomaly = anomaly and s == 3
	refresh()


func step_index(d: int) -> void:
	var n := _scale_count(scale)
	if n > 0:
		index = _next_index(d)
		refresh()


## The index one step `d` away; at "Now" the steps this map has no data at are skipped, in the
## direction of the step.
func _next_index(d: int) -> int:
	var n := _scale_count(scale)
	if n <= 0:
		return index
	var i := posmod(index + d, n)
	if archive != null:
		for k in n:
			if _index_has(i):
				break
			i = posmod(i + d, n)
	return i


## Whether index `i` of the current scale can be shown: at "Now" a step this map has; else a
## period the run covers in every month.
func _index_has(i: int) -> bool:
	return _now_has(i) if scale == 3 else archive.covers(scale, i)


func process(dt: float) -> void:
	if centres.size() > 0:
		ui.marks.queue_redraw()
	if storms_pending and archive != null and archive.storms_state() != 1:
		storms_pending = false
		refresh()
	_bake_step()
	# drawn detail: collect an hour drawn in the background; show it if it is the one asked for
	if archive != null and archive.detail_poll() >= 0 and det_waiting >= 0 and archive.detail_request(det_waiting) != 1:
		refresh()
	_idle_tick()
	if not playing:
		return
	if scale != 3 and play.kind == "" and archive != null and archive.play_memory().z > 0:
		# left "Now" while playing: free the read-ahead
		play.release()
	# "Now" of a saved run: the light step with hours prepared ahead (play.gd)
	if scale == 3 and archive != null and not play_failed:
		if play.kind == "" and not play.start():
			# not while the storm tracks are being found: tried again next frame
			play_failed = not (_storms_on() and archive.storms_state() == 1)
		if play.kind != "":
			play.process(dt)
			return
	play_accum += dt
	var period: float = (0.12 if scale == 3 else 0.8) * play.SPEEDS[1] / play.SPEEDS[play.speed]
	if play_accum >= period:
		if _detail_on():
			# play only as fast as the hours are drawn: step when the next one is ready
			var nxt := _next_index(1)
			if archive.detail_request(nxt) == 1:
				return
			play_accum = 0.0
			step_index(1)
			archive.detail_request(_next_index(1))
			return
		play_accum = 0.0
		step_index(1)


# ---------------------------------------------------------------- drawing

## Idle read-ahead (owner, question 114, ruling 7): paused on a drawn map with its hour shown,
## the following hours are drawn at low priority and kept on disk; the small mark beside the
## timeline says how many of the run's hours are there.
func _idle_tick() -> void:
	var want: bool = archive != null and not playing and _detail_on() and detail_shown \
			and det_waiting < 0 and _idle_allowed()
	if not want:
		if idle_on and archive != null:
			archive.idle_stop()
		idle_on = false
		ui.idle.text = ""
		return
	idle_on = archive.idle_start(index)
	var p: Vector3i = archive.idle_progress()
	if not idle_on:
		ui.idle.text = ""
		return
	# the label keeps its width (text or none): the slider beside it never moves
	match p.z:
		0:
			ui.idle.text = "on disk %d/%d h" % [p.x, p.y]
			ui.idle.tooltip_text = "Paused: the following hours are being drawn at low priority and kept on disk (%d of the run's %d hours are there)." % [p.x, p.y]
		1:
			ui.idle.text = "all %d h on disk" % p.y
			ui.idle.tooltip_text = "Every hour of the run is drawn and kept on disk."
		2:
			ui.idle.text = "on disk %d/%d h (full)" % [p.x, p.y]
			ui.idle.tooltip_text = "The disk cache's limit is reached: %d of the run's %d hours are kept (--play-disk=<MB> sets the limit)." % [p.x, p.y]
		_:
			ui.idle.text = ""


## Not during the viewer's own checks (their timings and the first-viewing test of the disk
## cache need a quiet machine and the cache as they leave it), not headless, not with
## --no-idle.
func _idle_allowed() -> bool:
	if host == null or DisplayServer.get_name() == "headless":
		return false
	for a in ["ui-check", "detail-check", "play-check", "playback-check", "live-maps-check", "disk-check", "no-idle"]:
		if host.args.has(a):
			return false
	return true


## Re-draw the current map; called on any change and, in live mode, on new snapshots.
func refresh() -> void:
	# any change but the play's own: leave the light step (it starts again on the next frame)
	if play != null and play.kind != "" and not play.finishing:
		play.abort()
	play_failed = false
	if not expert_raw and reasons.get(map_id, "") != "":
		# asked for a map this source cannot draw (--map-id, a new source): say why, show another
		fallback_note = "%s is not available here: %s" % [defs[map_id].title, reasons[map_id]]
		map_id = _first_available_map()
	var allowed := _allowed_scales()
	if allowed.is_empty():
		_status("no data for %s" % ("the variable " + raw_var if expert_raw else defs[map_id].title))
		return
	if not allowed.has(scale):
		scale = allowed[0]
		index = 0
	index = clampi(index, 0, maxi(_scale_count(scale) - 1, 0))
	var d: Dictionary = defs[map_id]
	# the anomaly applies only where its checkbox is shown (see _sync_controls)
	if anomaly and not _anomaly_allowed():
		anomaly = false
	# "Now" lists the steps of all variables; land on the nearest one this map has
	if archive != null and not _index_has(index):
		index = _nearest_index(index)
	var style: String = "raw" if expert_raw else d["style"]
	var unit := ""
	var classes := {}
	var mat_style := 1
	_set_param("bold_line_on", false)
	_set_param("land_only", false)
	_set_param("value_scale", 1.0)
	_set_param("value_offset", 0.0)
	_set_param("sun_mode", 0)
	_set_param("has_clouds", false)
	# drawn detail only when this refresh uploads it (an early return below leaves it off)
	_set_param("has_detail", false)
	detail_shown = false
	detail_labelled = false
	ui.detail_label.visible = false
	var flow_on := false
	var iso_on := false
	centres = PackedFloat64Array()
	centres_next = PackedFloat64Array()
	centres_mix = 0.0
	centre_note = ""
	match style:
		"planet":
			mat_style = 4
			_draw_planet()
		"relief":
			mat_style = 3
			unit = "m"
			classes = d.classes["m"]
		"categorical":
			mat_style = 2
			if not _upload_product(d["product"]):
				return
			_set_param("land_only", d.get("land_only", false))
			classes = {"colours": d["class_colours"]}
		"winds":
			mat_style = 5
			unit = "K"
			var lv: Array = WIND_LEVELS[wind_level]
			var img: Image = null
			if archive != null:
				var st := _storms_on()
				var r: Dictionary = archive.get_wind(wind_level, scale, index, st)
				if not r.has("image"):
					_flow_off()
					_status(archive.get_last_error())
					return
				img = r["image"]
				if wind_level == "surface" and archive.has_flow("pressure", scale, index):
					var pr: Dictionary = archive.get_pressure(scale, index, st)
					if pr.has("image"):
						_set_tex("iso", pr["image"])
						_set_param("iso_interval", ISOBAR_HPA)
						iso_on = true
						centres = pr.get("centres", PackedFloat64Array())
						centre_note = _centre_note(pr)
			else:
				img = model.get_flow_image(lv[1][0], lv[1][1], lv[1][2])
				if img == null:
					# the snapshot with the new fields has not arrived yet (next frame)
					_flow_off()
					_set_live_note("Waiting for the model to send %s …" % ", ".join(lv[1]))
					return
				if wind_level == "surface" and model.get_level_count("psl") > 0:
					_set_tex("iso", model.get_field_image("psl", 0))
					_set_param("iso_interval", ISOBAR_HPA * 100.0)  # live psl in Pa
					iso_on = true
			flow.show_flow(img, lv[2], lv[3])
			flow_on = true
		"ocean":
			mat_style = 5
			unit = "K"
			var r: Dictionary = archive.get_ocean(_ocean_kind(scale, index), scale, index) if archive else {}
			if not r.has("image"):
				_flow_off()
				_status(archive.get_last_error() if archive else "ocean drift needs a saved run")
				return
			flow.show_flow(r["image"], OCEAN_SPEED, OCEAN_LIMIT)
			flow_on = true
		"raw":
			mat_style = 0
			var r := _upload_product("raw:" + raw_var, raw_level)
			if r.is_empty():
				return
			unit = r.get("unit", "")
			var lo: float = r["min"]
			var hi: float = r["max"]
			var signed := lo < 0.0 and hi > 0.0
			if signed:
				var m := maxf(-lo, hi)
				lo = -m
				hi = m
			_set_param("vmin", lo)
			_set_param("vmax", hi)
			_set_param("colormap", cmap_div if signed else cmap_seq)
			var name: String = raw_var + (" [%s]" % unit if unit != "" else "")
			if is_finite(lo) and is_finite(hi):
				ui.legend_title.text = "%s: %s … %s" % [name, host._num(lo), host._num(hi)]
			else:
				# a run shorter than the period: its mean has no values (NaN)
				ui.legend_title.text = "%s: no values for this %s (the run may be too short for it)" \
						% [name, ["year", "season", "month", "step"][scale]]
		_:
			var prod: String = d.get("alt_product", d["product"]) if alt else d["product"]
			if archive != null:
				var r := _upload_product(prod)
				if r.is_empty():
					return
				unit = r["unit"]
			else:
				var lf: Array = LIVE_FIELDS.get(map_id, [])
				if lf.is_empty():
					_status("%s is not available from the live model" % d.title)
					return
				if not _upload_live(lf):
					# the snapshot with the new field has not arrived yet (next frame)
					_set_live_note("Waiting for the model to send %s …" % lf[0])
					return
				unit = lf[4]
			classes = d["anomaly"] if anomaly and d.has("anomaly") else d["classes"].get(unit, {})
			if d.has("bold_line") and not anomaly:
				_set_param("bold_line_on", true)
				_set_param("bold_value", float(d["bold_line"]))
	if not flow_on:
		flow.hide_flow()
	_set_param("has_particles", flow_on)
	_set_param("particles_sea_only", flow_on and map_id == "ocean")
	_set_param("has_iso", iso_on)
	ui.marks.queue_redraw()
	detail_note = ""
	var det := _detail_on() and _show_detail()
	detail_shown = det
	_set_param("has_detail", det)
	_set_param("detail_out", DETAIL_MAPS.get(map_id, 0))
	detail_labelled = det or _drawn_chosen()
	ui.detail_label.visible = detail_labelled and panel.visible
	if detail_labelled:
		ui.detail_text.text = _detail_label_text(det)
	_set_param("style", mat_style)
	if mat_style in [1, 2, 3]:
		_apply_classes(classes)
	var key := "%s|%s|%s|%s|%s|%s|%s|%s|%s|%s" % [map_id, style, unit, anomaly, alt, wind_level, scale == 3, det, det_water, _storms_on()]
	if key != legend_key or style == "raw":
		legend_key = key
		_build_legend(style, classes, unit)
	var cap: String = d.get("caption_anomaly", "") if anomaly and d.has("caption_anomaly") else d.get("caption", "")
	var okind := _ocean_kind(scale, index) if style == "ocean" else ""
	if okind == "mixed" or okind == "layer":
		var fl: String = "flow_" + okind if info.has("ocean_layer_depth") else "flow_slab"
		cap = d["caption_currents"].replace("{flow}", d[fl]
				.replace("{hs}", _depth_text("mixed_layer_depth")).replace("{h}", _depth_text("ocean_layer_depth")))
	cap = cap.replace("{scale}", period_label()).replace("{unit}", unit)
	if d.has("caption_relief") and _has_relief():
		cap += " " + d["caption_relief"]
	if not smooth:
		cap = cap.replace("Classified per pixel from the interpolated climate.", "Classified per model cell.")
	if det:
		cap += " " + VIEW_DRAWN
	storms_pending = _storms_on() and archive.storms_state() == 1
	if _drawn_chosen():
		cap += " " + (VIEW_STORMS if storms_switch else VIEW_STORMS_OFF)
		if storms_switch:
			cap += " " + _storms_note()
	elif not det and _has_view(style):
		cap += " " + (VIEW_GROUND if ground else (VIEW_SMOOTH if smooth else VIEW_GRID))
	elif not det and ground and style == "planet":
		cap += " " + VIEW_GROUND
	# which cloud cover is shown at "Now" (owner, 2026-12-17, question 108)
	if archive != null and scale == 3 and not expert_raw and (map_id == "clouds" or map_id == "planet"):
		if anomaly:
			cap += " " + COVER_ANOMALY
		else:
			cap += " " + (COVER_NOW if archive.cover_name(3, index) == "clt_now" else COVER_CLT)
		if map_id == "planet" and not det:
			cap += " " + (CLOUD_BRIGHT if archive.is_available("cloud_brightness", 3, index, false) else CLOUD_BY_COVER)
	caption_head = cap
	caption_tail = _planet_notes(style)
	_set_caption()
	_update_storm_point()
	_sync_controls()
	_update_point_view()
	_status("")
	_set_live_note(_live_data_note(style))
	if archive == null and picked != null:
		_update_present()
		var cell := _cell_text(picked.x, picked.y)
		var lines := [_where(picked.x, picked.y)]
		if cell != "":
			lines.append(cell)
		ui.point.text = "\n".join(lines)


## Live model: the maps' data come from the model's physics, which has not run at step 0
## (rainfall, clouds and the 10 m winds are zero then); say so instead of drawing zeros as
## if they were a climate.
func _live_data_note(style: String) -> String:
	if archive != null or model == null:
		return ""
	if model.get_step() == 0:
		return "The model has not run yet (day 0): rainfall, clouds, humidity and winds are empty until it has run a few steps. Press Space to run it (Space again pauses)."
	if style == "classes" and LIVE_FIELDS.has(map_id):
		var lf: Array = LIVE_FIELDS[map_id]
		var r: Vector2 = model.get_field_range(lf[0], 0)
		if r == Vector2.ZERO:
			return "No %s yet: the model has not computed it. It appears once the model has run for a while (Space runs and pauses)." % defs[map_id].title.to_lower()
	return ""


func _set_live_note(s: String) -> void:
	live_note = s
	var parts := []
	for t in [fallback_note, detail_note, live_note]:
		if t != "":
			parts.append(t)
	ui.notice.text = "\n".join(parts)
	ui.notice_box.visible = panel.visible and not parts.is_empty()


func _flow_off() -> void:
	flow.hide_flow()
	_set_param("has_particles", false)
	_set_param("has_iso", false)
	centres = PackedFloat64Array()
	centres_next = PackedFloat64Array()
	ui.marks.queue_redraw()


## Whether the world has relief (a heightmap): the sea-level reduction and its caption
## only there.
func _has_relief() -> bool:
	return live_has_relief if archive == null else bool(info.get("has_heightmap", false))


## Notes on a planet that is not Earth: amounts per 365.25 days where the year differs;
## climate classes from annual values without seasons; the substellar marks.
func _planet_notes(style: String) -> String:
	var out := ""
	var year: float = float(info.get("year_days", 365.25))
	if archive != null and absf(year - 365.25) > 0.5 and (map_id == "rainfall" or map_id == "climate"):
		out += " Amounts per 365.25 days and per twelfth of that (the class limits are Earth amounts), not per the planet's year of %s days." % _days(year)
	if style == "planet" and archive != null and info.get("coverage_note", "") != "":
		out += " Vegetation colours need every month of the year (%s): the land is drawn in neutral colours." % info["coverage_note"]
	if map_id == "climate" and info.get("seasonless", false):
		out += " This planet has no seasons (no obliquity, circular orbit): classified from annual values (SPEC.md 9.4.9)."
	if star != null and style != "raw":
		if style == "planet":
			out += " Tidally locked: the star stands still, so the light of the substellar point holds at every scale."
		out += " Gold dashed line: day-night line (the star on the horizon); gold ring: the substellar point (the star overhead) at %s, from %s." % [_where(star.x, star.y), star_source]
	return out


func _days(d: float) -> String:
	return "%.1f" % d if d < 100.0 else "%d" % roundi(d)


## Tidally locked planet: mark the substellar point and the day-night line, and centre the
## view on the day side (`p`: Vector2(lat, lon) or null).
func _set_star(p, source: String) -> void:
	star = p
	star_source = source
	far_side = false
	_set_param("star_on", star != null)
	if star != null:
		_set_param("star_lat", star.x)
		_set_param("star_lon", star.y)
	_centre_view()


func _centre_view() -> void:
	var lon := 0.0
	if star != null:
		lon = star.y + (180.0 if far_side else 0.0)
	# a tidally locked planet: the substellar point (or its antipode) in the middle of the disc
	host.set_view_lon(wrapf(lon, -180.0, 180.0), null if star == null else (-star.x if far_side else star.x))


func _set_param(name: String, v) -> void:
	globe_mat.set_shader_parameter(name, v)
	map_mat.set_shader_parameter(name, v)


## Whether the current map (or Expert variable) has data at "Now" step `i` of a saved run.
func _now_has(i: int) -> bool:
	if expert_raw:
		return archive.is_available("raw:" + raw_var, 3, i, false)
	var d: Dictionary = defs[map_id]
	match d.style:
		"winds", "ocean":
			return map_available(3, i)
		"planet", "relief":
			return true
	var prod: String = d.get("alt_product", d["product"]) if alt else d["product"]
	return archive.is_available(prod, 3, i, anomaly)


## The index of the current scale nearest to `i` that can be shown (`_index_has`; `i`
## itself if none can).
func _nearest_index(i: int) -> int:
	var n := _scale_count(scale)
	for k in range(1, n):
		for j in [i - k, i + k]:
			if j >= 0 and j < n and _index_has(j):
				return j
	return i


func _upload_product(prod: String, level: int = 0) -> Dictionary:
	var r: Dictionary = archive.get_product(prod, scale, index, anomaly, level) if archive else {}
	if r.is_empty() or not r.has("image"):
		var err: String = archive.get_last_error() if archive else "no saved run"
		_status(err)
		return {}
	_set_tex("field", r["image"])
	return r


## Whether drawn detail can be shown: a saved run at "Now", one of DETAIL_MAPS, not as an
## anomaly or the alternative product, not in Expert mode. Never at the climate scales.
func _detail_possible() -> bool:
	return archive != null and scale == 3 and not expert_raw and not anomaly and not alt \
			and DETAIL_MAPS.has(map_id)


func _detail_on() -> bool:
	return _detail_possible() and drawn.get(map_id, false)


## Whether the Drawn detail view can be chosen: the drawn-detail maps, and the winds at
## "Now" (there it adds only the invented storms).
func _drawn_possible() -> bool:
	return _detail_possible() or (archive != null and scale == 3 and not expert_raw
			and map_id == "winds")


func _drawn_chosen() -> bool:
	return _drawn_possible() and drawn.get(map_id, false)


## Whether invented storms are drawn on this map now: Drawn detail chosen, the switch on.
## Never in the Smooth view (ruling 1).
func _storms_on() -> bool:
	return storms_switch and _drawn_chosen()


## The switch.
func set_storms(on: bool) -> void:
	storms_switch = on
	if archive != null:
		archive.set_storms(on)
	legend_key = ""
	refresh()


## Show the drawn detail of the current "Now" hour: ask for it (drawn in the background) and,
## once drawn, draw it into the detail texture; meanwhile the last hour drawn stays shown.
## False (with a note) when it cannot be drawn at this step or nothing is drawn yet.
func _show_detail() -> bool:
	var st: int = archive.detail_request(index)
	if st == 0:
		det_waiting = -1
		detail_note = "Drawn detail is not available at this step: " + archive.get_last_error()
		return false
	if st == 2:
		det_waiting = -1
		var key := _det_key(index)
		if det_baked != key and bake_next.get("key", "") != key and not _bake_detail(index):
			return false
	else:
		det_waiting = index
	# meanwhile the last hour drawn into the texture stays shown
	return det_baked.begins_with("%d|" % archive.get_instance_id())


func _det_key(i: int) -> String:
	return "%d|%d" % [archive.get_instance_id(), i]


## The caption: what refresh() made of the map, the note on an older drawn hour, the notes on
## the planet.
func _set_caption() -> void:
	var cap := caption_head
	if detail_shown and det_baked_index != index:
		cap += " " + VIEW_DRAWN_OLDER % _now_label(det_baked_index)
	ui.caption.text = "" if expert_raw else cap + caption_tail + (" " + play_note if play_note != "" else "")


## Draw hour `i` (drawn by ClimateArchive) into the hidden detail texture, on the GPU
## (shaders/detail_bake.gdshader), in strips over the next BAKE_STRIPS frames (`_bake_step`); it
## is shown when complete. False (with a note) when the hour has no drawing.
func _bake_detail(i: int) -> bool:
	var r: Dictionary = archive.get_detail(i)
	if not r.has("cells0"):
		detail_note = "Drawn detail is not available at this step: " + archive.get_last_error()
		return false
	return _bake_dict(r, {"key": _det_key(i), "index": i, "water": r["has_water"],
			"r_liquid": r["r_liquid"], "ms": r.get("drawn_ms", 0.0)})


## Draw the drawing `r` (as get_detail gives it) into a hidden detail texture, in strips;
## `next` says what it is (bake_next; {"play": true}: a drawing of the playback, play.gd).
func _bake_dict(r: Dictionary, next: Dictionary) -> bool:
	if bake_vps.is_empty():
		_make_bake(r["tex_w"], r["tex_h"])
	_ensure_bake_vps(3 if next.get("play", false) else 2)
	# the model cell at each texel, once per run (worked out on the CPU in f64)
	var run_id := "%d" % archive.get_instance_id()
	if bake_map_for != run_id:
		var m: Image = archive.get_detail_cell_map()
		if m == null:
			detail_note = "Drawn detail is not available yet: its texture map is not made"
			return false
		_set_bake_tex("det_cellmap", m)
		bake_map_for = run_id
	for k in 4:
		_set_bake_tex("det%d" % k, r["cells%d" % k])
	_set_bake_tex("det_mu", r["mu"])
	var waves: PackedFloat32Array = r["waves"]
	var seeds: PackedInt32Array = r["seeds"]
	var bends: PackedFloat32Array = r["bends"]
	var nw := mini(seeds.size(), 16)
	var nb := mini(bends.size() / 6, 20)
	waves.resize(64)
	seeds.resize(16)
	bends.resize(120)
	bake_mat.set_shader_parameter("det_wave", waves)
	bake_mat.set_shader_parameter("det_seed", seeds)
	bake_mat.set_shader_parameter("det_nwaves", nw)
	bake_mat.set_shader_parameter("det_bend", bends)
	bake_mat.set_shader_parameter("det_nbends", nb)
	var sw: PackedFloat32Array = r.get("swirls", PackedFloat32Array())
	var ns := mini(sw.size() / 9, 16)
	sw.resize(144)
	bake_mat.set_shader_parameter("det_swirl", sw)
	bake_mat.set_shader_parameter("det_nswirls", ns)
	bake_mat.set_shader_parameter("det_k", r["consts"])
	bake_mat.set_shader_parameter("det_nlat", r["nlat"])
	bake_mat.set_shader_parameter("det_nlon", r["nlon"])
	bake_mat.set_shader_parameter("det_has_water", r["has_water"])
	bake_mat.set_shader_parameter("det_tau", r["tau_per_water"])
	# a drawing begun for another hour starts again from the first strip
	bake_next = next
	bake_back = null
	bake_strip = 0
	bake_frame = -1
	_bake_step()
	return true


## One strip of the hidden detail texture per frame; once all are drawn (in the frames before),
## show it.
func _bake_step() -> void:
	if bake_strip < 0:
		return
	if archive == null:
		# the live model: nothing to show the drawing on
		bake_strip = -1
		bake_next = {}
		return
	# at most one strip per frame: a strip queued and moved again before the frame is drawn
	# would be skipped (refresh() from an input event, then process() in the same frame)
	var frame := Engine.get_process_frames()
	if frame == bake_frame:
		return
	bake_frame = frame
	# not the texture shown, nor (playback) the one faded out
	if bake_back == null:
		for vp in bake_vps:
			if vp != bake_vp and vp != play.det_prev_vp:
				bake_back = vp
				break
	var back := bake_back
	if bake_strip < BAKE_STRIPS:
		var rect := bake_rects[bake_vps.find(back)]
		var h := back.size.y / BAKE_STRIPS
		rect.position = Vector2(0, bake_strip * h)
		rect.size = Vector2(back.size.x, h)
		bake_mat.set_shader_parameter("det_strip", Vector2(float(bake_strip) / BAKE_STRIPS, 1.0 / BAKE_STRIPS))
		back.render_target_update_mode = SubViewport.UPDATE_ONCE
		bake_strip += 1
		return
	bake_strip = -1
	bake_back = null
	if bake_next.get("play", false):
		# a drawing of the playback: play.gd shows it when the play reaches its time
		bake_next = {}
		play.baked(back)
		return
	bake_vp = back
	_set_param("det_tex", back.get_texture())
	var light: bool = detail_shown and det_water == bake_next["water"] \
			and det_r_liquid == bake_next["r_liquid"]
	det_baked = bake_next["key"]
	det_baked_index = bake_next["index"]
	det_water = bake_next["water"]
	det_r_liquid = bake_next["r_liquid"]
	detail_ms = bake_next["ms"]
	bake_next = {}
	if not det_baked.begins_with("%d|" % archive.get_instance_id()):
		return
	if light:
		# only the texture and the caption's note on the hour shown change: a full refresh would
		# take a frame of about 65 ms (measured on the Intel GPU)
		_set_caption()
	else:
		refresh()


## The two detail textures: float SubViewports drawn on demand, kept between draws (made on first
## use: graphics memory measured by --detail-check).
func _make_bake(w: int, h: int) -> void:
	bake_mat = ShaderMaterial.new()
	bake_mat.shader = load("res://shaders/detail_bake.gdshader")
	bake_size = Vector2i(w, h)
	_ensure_bake_vps(2)
	bake_vp = bake_vps[1]


## At least `n` detail textures (playback fades between two while a third is drawn).
func _ensure_bake_vps(n: int) -> void:
	if bake_mat == null:
		return
	var w := bake_size.x
	var h := bake_size.y
	for k in maxi(n - bake_vps.size(), 0):
		var vp := SubViewport.new()
		vp.size = Vector2i(w, h)
		vp.use_hdr_2d = true
		vp.disable_3d = true
		vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
		# strips drawn earlier stay
		vp.render_target_clear_mode = SubViewport.CLEAR_MODE_NEVER
		var rect := ColorRect.new()
		rect.size = Vector2(w, h)
		rect.material = bake_mat
		vp.add_child(rect)
		add_child(vp)
		bake_vps.append(vp)
		bake_rects.append(rect)


func _set_bake_tex(name: String, img: Image) -> void:
	var t: ImageTexture = bake_tex.get(name)
	if t == null or t.get_width() != img.get_width() or t.get_height() != img.get_height():
		t = ImageTexture.create_from_image(img)
		bake_tex[name] = t
		bake_mat.set_shader_parameter(name, t)
	else:
		t.update(img)


## Whether the Smooth / Model grid switch applies: the value maps and the climate classes.
## Winds, ocean drift, the planet colours and relief are always drawn smooth.
func _has_view(style: String) -> bool:
	return not expert_raw and (style == "classes" or style == "categorical")


func _upload_live(lf: Array) -> bool:
	var name: String = lf[0]
	var n: int = model.get_level_count(name)
	if n == 0:
		return false
	var level: int = n - 1 if lf[1] < 0 else lf[1]
	var img: Image = model.get_display_image(name, level, smooth, DISPLAY_W, DISPLAY_H)
	if img == null:
		return false
	_set_tex("field", img)
	_set_param("value_scale", lf[2])
	_set_param("value_offset", lf[3])
	return true


func _draw_planet() -> void:
	if archive != null:
		var img: Image = archive.get_surface(scale, index)
		if img != null:
			_set_tex("surface", img)
		# at "Now" with cloud water: as bright as the drawn detail's formula makes the cell
		var bright: bool = scale == 3 and archive.is_available("cloud_brightness", 3, index, false)
		var c: Dictionary = archive.get_product("cloud_brightness" if bright else "clouds", scale, index, false, 0)
		if c.has("image"):
			_set_tex("clouds", c["image"])
			_set_param("has_clouds", true)
			_set_param("cloud_scale", 1.0)
		var sun: Vector2 = archive.get_sun(scale, index)
		_set_param("sun_mode", [0, 2, 2, 1][scale])
		_set_param("sun_declination", sun.x)
		_set_param("sun_lon", sun.y)
		if star != null:
			# tidally locked: the star stands still, so its light holds at every scale
			_set_param("sun_mode", 1)
			_set_param("sun_declination", star.x)
			_set_param("sun_lon", star.y)
	else:
		if model.get_level_count("clt") > 0:
			_set_tex("clouds", model.get_field_image("clt", 0))
			_set_param("has_clouds", true)
			_set_param("cloud_scale", 100.0)
		# (0, 0) is a sun too: overhead at 0° N, 0° E
		var sun = model.get_sun()
		_set_param("sun_mode", 0 if sun == null else 1)
		if sun != null:
			_set_param("sun_declination", sun.x)
			_set_param("sun_lon", sun.y)


func _ramp(colours: Array, n: int) -> PackedColorArray:
	var g := Gradient.new()
	var offs := PackedFloat32Array()
	var cols := PackedColorArray()
	for i in colours.size():
		offs.append(float(i) / maxi(colours.size() - 1, 1))
		cols.append(Color(colours[i]))
	g.offsets = offs
	g.colors = cols
	var out := PackedColorArray()
	for i in n:
		out.append(g.sample(float(i) / maxi(n - 1, 1)))
	return out


## Colours of the classes: explicit "colours", or a "ramp" sampled to n_edges + 1.
func _class_colours(c: Dictionary) -> PackedColorArray:
	var edges: Array = c.get("edges", [])
	if c.has("colours"):
		var out := PackedColorArray()
		for h in c["colours"]:
			out.append(Color(h))
		return out
	return _ramp(c.get("ramp", ["#000000", "#ffffff"]), edges.size() + 1)


func _apply_classes(c: Dictionary) -> void:
	apply_classes_to(c, _set_param)


## Class edges and colours as shader parameters, set through `set_param(name, value)`.
func apply_classes_to(c: Dictionary, set_param: Callable) -> void:
	var edges := PackedFloat32Array()
	for e in c.get("edges", []):
		edges.append(float(e))
	var cols := _class_colours(c)
	edges.resize(32)
	var cols_full := cols.duplicate()
	cols_full.resize(33)
	set_param.call("n_edges", c.get("edges", []).size())
	set_param.call("edges", edges)
	set_param.call("colors", cols_full)


# ---------------------------------------------------------------- legend

func _build_legend(style: String, c: Dictionary, unit: String) -> void:
	for ch in ui.legend.get_children():
		ch.queue_free()
	if style == "raw":
		return
	ui.legend_title.text = ""
	if style == "planet":
		ui.legend_title.text = "What you see"
		_legend_text("Model output: snow, sea ice, cloud cover, the sun.")
		_legend_text("Diagnosed: vegetation colours from the climate classes.")
		if _detail_on():
			_legend_text("Drawn detail (invented): the clouds inside the model cells. "
					+ ("Their brightness comes from the drawn cloud water (optical depth for droplets of %.0f µm, ice counted as liquid; reflection τ / (τ + 7.7))." % det_r_liquid
					if det_water else "This run saved no cloud water: the brightness follows the cover alone (as without drawn detail)."))
		_storm_legend()
		return
	if style == "winds" or style == "ocean":
		var what := "air" if style == "winds" else "water"
		ui.legend_title.text = "Moving dots: the %s %s" % [what, "now" if scale == 3 else "on average"]
		_legend_row(Color(1.0, 0.42, 0.22), "warmer than average for its latitude")
		_legend_row(Color(0.93, 0.93, 0.90), "about average")
		_legend_row(Color(0.30, 0.62, 1.0), "colder than average for its latitude")
		if style == "winds" and scale != 3:
			_legend_text("Faint dots: unsteady winds (no prevailing direction); bright: steady.")
		if style == "winds" and wind_level == "surface":
			_legend_text("White lines: isobars every %d hPa (the model's pressure%s)." % [ISOBAR_HPA, " of this hour" if scale == 3 else ""])
			if centre_note != "":
				_legend_text(centre_note)
		_storm_legend()
		return
	var cols := _class_colours(c)
	if style == "categorical":
		var names: PackedStringArray = archive.get_class_names("plain") if archive else PackedStringArray()
		ui.legend_title.text = "Climate classes"
		for i in names.size():
			_legend_row(cols[i], names[i])
		return
	var edges: Array = c.get("edges", [])
	ui.legend_title.text = "%s%s" % [unit, " (anomaly)" if anomaly else ""]
	var n := edges.size()
	for k in range(n, -1, -1):
		var label: String
		if k == n:
			label = "≥ %s" % _fmt(edges[n - 1])
		elif k == 0:
			label = "< %s" % _fmt(edges[0])
		else:
			label = "%s – %s" % [_fmt(edges[k - 1]), _fmt(edges[k])]
		_legend_row(cols[k], label)
	_storm_legend()


func _fmt(x: float) -> String:
	return str(int(x)) if absf(x - round(x)) < 1e-6 else str(x)


func _legend_row(c: Color, text: String) -> void:
	var row := HBoxContainer.new()
	var sw := ColorRect.new()
	sw.color = c
	sw.custom_minimum_size = Vector2(22, 13)
	row.add_child(sw)
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", 12)
	row.add_child(l)
	ui.legend.add_child(row)


func _legend_text(text: String) -> void:
	var l := Label.new()
	l.text = text
	l.autowrap_mode = TextServer.AUTOWRAP_WORD
	l.add_theme_font_size_override("font_size", 12)
	ui.legend.add_child(l)


# ---------------------------------------------------------------- point view

func pick(lat: float, lon: float) -> void:
	picked = Vector2(lat, lon)
	var where := _where(lat, lon)
	var cell := _cell_text(lat, lon)
	_update_storm_point()
	if archive == null or not _has_monthly_climate():
		# no monthly climate: no climate chart; the live model's present values instead
		var lines := [where]
		if cell != "":
			lines.append(cell)
		if archive != null:
			lines.append("No climate chart: the run saved no monthly climate of temperature and precipitation.")
		ui.point.text = "\n".join(lines)
		_update_present()
		_update_point_view()
		return
	var d: Dictionary = archive.get_point(lat, lon)
	if d.is_empty():
		ui.point.text = "%s: %s" % [where, archive.get_last_error()]
		return
	var t: PackedFloat64Array = d["t"]
	var p: PackedFloat64Array = d["p"]
	var mat := 0.0
	var map := 0.0
	for i in t.size():
		mat += t[i] / t.size()
		# amounts per twelfth of 365.25 days: the year's sum is 12 times the mean month
		map += p[i] * 12.0 / t.size()
	var header := "%s  ·  %s (%s)\nmean %.1f °C, %d mm/yr, model height %d m" % [
			where, d["plain"], d["koppen"], mat, roundi(map), roundi(d["orography"])]
	if d.has("ground"):
		header = "%s  ·  %s (%s) at the drawn ground\nmean %.1f °C, %d mm/yr; ground %d m, model height %d m (model's lapse rate)" % [
				where, d["plain"], d["koppen"], mat, roundi(map), roundi(d["ground"]), roundi(d["orography"])]
	if info.get("coverage_note", "") != "":
		# the class and the year's mean need every month: only the months the run covers
		header = "%s  ·  no class or year's mean: %s\nmodel height %d m" % [
				where, info["coverage_note"], roundi(d["orography"])]
	ui.chart.set_data(t, p, info.months, header)
	ui.point.text = cell
	_update_point_view()


## A new source: the clicked place and its charts belong to the old one.
func _forget_pick() -> void:
	picked = null
	ui.chart.set_data(PackedFloat64Array(), PackedFloat64Array(), PackedStringArray(), "")
	ui.present_box.visible = false


static func _where(lat: float, lon: float) -> String:
	# rounded first, so that -1e-15 is 0.0°N, not 0.0°S
	lat = snappedf(lat, 0.1)
	var lo := snappedf(wrapf(lon, -180, 180), 0.1)
	return "%.1f°%s %.1f°%s" % [absf(lat), "N" if lat >= 0 else "S", absf(lo), "E" if lo >= 0 else "W"]


## A number with about three significant digits.
static func _short(x: float) -> String:
	var a := absf(x)
	if a >= 100.0 or a == 0.0:
		return "%d" % roundi(x)
	if a >= 10.0:
		return "%.1f" % x
	return "%.2f" % x


func _has_monthly_climate() -> bool:
	return archive != null and info.monthly_vars.has("tas") and info.monthly_vars.has("precip")


## The current map's value in the model cell at (lat, lon), as the model computed it ("" for
## maps without a single value: the planet, winds, ocean drift, relief).
func _cell_text(lat: float, lon: float) -> String:
	if expert_raw:
		return ""
	var d: Dictionary = defs[map_id]
	if archive != null:
		if not d.has("product"):
			return ""
		var prod: String = d.get("alt_product", d["product"]) if alt else d["product"]
		var c: Dictionary = archive.get_cell(prod, scale, index, anomaly, lat, lon)
		if c.is_empty():
			return ""
		var v: String = c["name"] if c.has("name") else "%s %s" % [_short(c["value"]), c["unit"]]
		if d.has("detail_product"):
			var k: Dictionary = archive.get_cell(d["detail_product"], scale, index, anomaly, lat, lon)
			if k.has("name"):
				v += " (%s)" % k["name"]
		return "Model cell at %s: %s" % [_where(c["lat"], c["lon"]), v]
	if not LIVE_FIELDS.has(map_id):
		return ""
	var lf: Array = LIVE_FIELDS[map_id]
	var n: int = model.get_level_count(lf[0])
	if n == 0:
		return ""
	var c: Dictionary = model.get_cell(lf[0], n - 1 if lf[1] < 0 else lf[1], lat, lon)
	if c.is_empty():
		return ""
	return "Model cell at %s: %s %s" % [_where(c["lat"], c["lon"]), _short(c["value"] * lf[2] + lf[3]), lf[4]]


## The legend's notes on the invented storms (when they are drawn).
func _storm_legend() -> void:
	if not _storms_on():
		return
	if map_id == "winds" and wind_level == "surface":
		_legend_text("Orange L: the centre of an invented storm (drawn in, not the model's).")
	if map_id == "winds" and wind_level == "250":
		_legend_text("Invented storms are not drawn at 250 hPa.")
	for n in STORM_NOTES:
		_legend_text(n)
	_legend_text(STORM_HART_ON if archive != null and archive.storms_hart() else STORM_HART_OFF)


## The state of the run's storms for the caption: being found, how many now, or why none.
func _storms_note() -> String:
	if archive == null:
		return ""
	match archive.storms_state():
		1:
			return "(The model's vortices are being found: storms appear in a few seconds.)"
		2:
			var n: int = archive.storms_count(index)
			if n > 16:
				return "Storms drawn now: %d (the clouds and rain show the first 16)." % n
			return "Storms drawn now: %d." % n
	return "(No storms on this run: %s)" % archive.get_last_error().trim_prefix("invented storms: ")


## The label on the map: drawn detail and/or invented storms.
func _detail_label_text(det: bool) -> String:
	var t := "DRAWN DETAIL, INVENTED: clouds and rain inside the model cells are made up; each cell's mean is the model's" if det else "DRAWN VIEW, INVENTED"
	if storms_switch:
		t += " · INVENTED STORMS ON"
	else:
		t += " · invented storms off"
	return t


## The clicked place's storm line, for the hour shown.
func _update_storm_point() -> void:
	var t := _storm_text(picked.x, picked.y) if picked != null else ""
	ui.storm_point.text = t
	ui.storm_point.visible = t != ""


## What the invented storms add at the clicked place (a line of its own; never in the model
## cell's value).
func _storm_text(lat: float, lon: float) -> String:
	if archive == null or not _storms_on() or archive.storms_state() != 2:
		return ""
	var s: Dictionary = archive.storm_at(index, lat, lon)
	if s.is_empty():
		return ""
	var u: float = s["u850"] if map_id == "winds" and wind_level == "850" else s["u"]
	var v: float = s["v850"] if map_id == "winds" and wind_level == "850" else s["v"]
	return "Invented storm here (drawn in, not the model's): adds %.0f m/s of wind and %+.1f hPa; its strongest wind %.0f m/s." % [
			Vector2(u, v).length(), float(s["psl"]) / 100.0, float(s["vm"])]


## Live model: the present values at the clicked place (as far as the model has them), in
## place of the climate chart.
func _present_text(lat: float, lon: float) -> String:
	var lines := []
	var at := ""
	for pf in PRESENT:
		if not host.known_fields.has(pf[0]):
			continue
		var n: int = model.get_level_count(pf[0])
		if n == 0:
			continue
		var c: Dictionary = model.get_cell(pf[0], n - 1 if pf[1] < 0 else pf[1], lat, lon)
		if c.is_empty():
			continue
		at = _where(c["lat"], c["lon"])
		lines.append("%s: %s %s" % [pf[5], _short(c["value"] * pf[2] + pf[3]), pf[4]])
	if model.get_level_count("uas") > 0 and model.get_level_count("vas") > 0:
		var u: Dictionary = model.get_cell("uas", 0, lat, lon)
		var v: Dictionary = model.get_cell("vas", 0, lat, lon)
		if not u.is_empty() and not v.is_empty():
			var sp := sqrt(u["value"] * u["value"] + v["value"] * v["value"])
			# the direction the wind comes from
			var from := fposmod(rad_to_deg(atan2(-u["value"], -v["value"])), 360.0)
			var names := ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
			lines.append("wind (10 m): %s m/s from the %s" % [_short(sp), names[int(round(from / 45.0)) % 8]])
	if lines.is_empty():
		return ""
	return "Now, day %.1f, in the model cell at %s:\n%s" % [model.get_time_days(), at, "\n".join(lines)]


func _update_present() -> void:
	var t := ""
	if archive == null and picked != null:
		t = _present_text(picked.x, picked.y)
	ui.present.text = t
	ui.present_box.visible = t != ""


func _meteogram_on() -> bool:
	return archive != null and scale == 3 and picked != null and archive.has_flow("meteogram", scale, index)


## Which point chart to show (climate chart, meteogram in Now, heat transport on the flow
## maps) and the meteogram's data for the current time.
func _update_point_view() -> void:
	var flow_map: bool = not expert_raw and defs[map_id].style in ["winds", "ocean"]
	var heat: bool = flow_map and archive != null and scale != 3 and archive.has_flow("heat", scale, index)
	if heat and ui.heat.lat.size() == 0:
		ui.heat.set_data(archive.get_heat_transport())
	var meteo := _meteogram_on()
	if meteo:
		var m: Dictionary = archive.get_meteogram(picked.x, picked.y, index, METEOGRAM_DAYS)
		var where := "%.1f°%s %.1f°%s" % [absf(picked.x), "N" if picked.x >= 0 else "S",
				absf(wrapf(picked.y, -180, 180)), "E" if wrapf(picked.y, -180, 180) >= 0 else "W"]
		var head := "%s  ·  weather around day %.1f" % [where, info.snapshot_days[index]]
		if m.has("ground"):
			head += "  ·  temperature at the drawn ground, %d m" % roundi(m["ground"])
		ui.meteo.set_data(m, head)
	ui.heat.visible = heat
	ui.meteo.visible = meteo and not heat
	# never an empty chart: only for a run with a monthly climate
	ui.chart.visible = not heat and not meteo and _has_monthly_climate() and picked != null
	if archive != null:
		ui.present_box.visible = false
	if picked == null:
		ui.point.text = ("Click a place on the map for its climate chart." if _has_monthly_climate()
				else "Click a place on the map for its present values." if archive == null
				else "Click a place on the map for the model cell's value.")

# ---------------------------------------------------------------- UI

func _build_ui(layer: CanvasLayer) -> void:
	panel = host.left_scroll(host.LEFT_W)
	panel.name = "ExplorerPanel"
	layer.add_child(panel)
	var pc := PanelContainer.new()
	pc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	panel.add_child(pc)
	var box := VBoxContainer.new()
	box.custom_minimum_size = Vector2(PANEL_W, 0)
	pc.add_child(box)
	var head := HBoxContainer.new()
	var title := Label.new()
	title.text = "Explorer  (Tab: expert)"
	title.add_theme_font_size_override("font_size", 16)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(title)
	var home := Button.new()
	home.text = "Start page"
	home.tooltip_text = "saved runs and live cases"
	home.pressed.connect(func(): host.show_start())
	head.add_child(home)
	box.add_child(head)
	ui.source = Label.new()
	ui.source.modulate = Color(1, 1, 1, 0.7)
	ui.source.autowrap_mode = TextServer.AUTOWRAP_WORD
	box.add_child(ui.source)

	ui.maps = ItemList.new()
	ui.maps.auto_height = true
	for id in order:
		ui.maps.add_item(defs[id].title)
	ui.maps.item_selected.connect(func(i): alt = false; select_map(order[i]))
	box.add_child(ui.maps)
	ui.unavailable = Label.new()
	ui.unavailable.autowrap_mode = TextServer.AUTOWRAP_WORD
	ui.unavailable.add_theme_font_size_override("font_size", 11)
	ui.unavailable.modulate = Color(1, 1, 1, 0.6)
	ui.unavailable.visible = false
	box.add_child(ui.unavailable)

	ui.raw_box = VBoxContainer.new()
	ui.raw = OptionButton.new()
	ui.raw.item_selected.connect(func(i): raw_var = ui.raw.get_item_text(i); refresh())
	ui.raw_box.add_child(ui.raw)
	ui.raw_level = SpinBox.new()
	ui.raw_level.min_value = 0
	ui.raw_level.max_value = 60
	ui.raw_level.prefix = "level "
	ui.raw_level.value_changed.connect(func(v): raw_level = int(v); refresh())
	ui.raw_box.add_child(ui.raw_level)
	ui.raw_box.visible = false
	box.add_child(ui.raw_box)

	ui.alt = CheckBox.new()
	ui.alt.toggled.connect(func(on): alt = on; refresh())
	box.add_child(ui.alt)
	ui.anomaly = CheckBox.new()
	ui.anomaly.text = "anomaly against the month's climate"
	ui.anomaly.toggled.connect(func(on): anomaly = on; refresh())
	box.add_child(ui.anomaly)
	ui.level = OptionButton.new()
	for id in WIND_ORDER:
		ui.level.add_item(WIND_LEVELS[id][0])
	ui.level.item_selected.connect(func(i): _set_wind_level(WIND_ORDER[i]))
	box.add_child(ui.level)
	ui.ocean_level = OptionButton.new()
	ui.ocean_level.add_item("Surface layer")
	ui.ocean_level.add_item("Whole moving layer")
	ui.ocean_level.item_selected.connect(func(i): ocean_layer = i == 1; refresh())
	ui.ocean_level.visible = false
	box.add_child(ui.ocean_level)
	ui.proj = OptionButton.new()
	for n in ["Globe", "Map", "Equal-area map"]:
		ui.proj.add_item(n)
	ui.proj.item_selected.connect(func(i): set_projection(i))
	box.add_child(ui.proj)
	ui.view = OptionButton.new()
	ui.view.add_item("Smooth")
	ui.view.add_item("Model grid")
	ui.view.add_item("Drawn ground")
	ui.view.add_item("Drawn detail (invented)")
	ui.view.fit_to_longest_item = false
	ui.view.clip_text = true
	ui.view.set_item_disabled(2, true)
	ui.view.set_item_tooltip(2, VIEW_GROUND_NONE)
	ui.view.set_item_tooltip(3, "Clouds and rain inside the model cells, made up; each cell's mean is the model's. Only at Now.")
	ui.view.tooltip_text = "Smooth: interpolated between the model cells. Model grid: each cell drawn flat. Drawn ground: temperature and climate at the height of the drawn relief (model's lapse rate). Drawn detail: invented clouds and rain inside the cells (Now only)."
	ui.view.item_selected.connect(set_view)
	box.add_child(ui.view)
	ui.storms = CheckBox.new()
	ui.storms.text = "Invented storms"
	ui.storms.button_pressed = storms_switch
	ui.storms.tooltip_text = "Draw tropical storms where the model has a vortex that passes the genesis tests of Komacek et al. 2020 (made up inside the model cells; each cell's mean stays the model's). Only in Drawn detail."
	ui.storms.toggled.connect(set_storms)
	ui.storms.visible = false
	box.add_child(ui.storms)
	ui.side = Button.new()
	ui.side.visible = false
	ui.side.pressed.connect(func(): far_side = not far_side; _centre_view(); _sync_controls())
	box.add_child(ui.side)

	ui.legend_title = Label.new()
	# long titles wrap: the panel keeps its width (a NaN range once widened it to 518 px)
	ui.legend_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	ui.legend_title.custom_minimum_size = Vector2(PANEL_W, 0)
	box.add_child(ui.legend_title)
	ui.legend = VBoxContainer.new()
	ui.legend.add_theme_constant_override("separation", 1)
	box.add_child(ui.legend)
	ui.caption = Label.new()
	ui.caption.autowrap_mode = TextServer.AUTOWRAP_WORD
	ui.caption.custom_minimum_size = Vector2(PANEL_W, 0)
	ui.caption.add_theme_font_size_override("font_size", 12)
	ui.caption.modulate = Color(1, 1, 1, 0.8)
	box.add_child(ui.caption)

	ui.chart = ClimateChart.new()
	ui.chart.custom_minimum_size = Vector2(PANEL_W, 190)
	box.add_child(ui.chart)
	ui.meteo = MeteogramChart.new()
	ui.meteo.custom_minimum_size = Vector2(PANEL_W, 230)
	ui.meteo.visible = false
	box.add_child(ui.meteo)
	ui.heat = HeatChart.new()
	ui.heat.custom_minimum_size = Vector2(PANEL_W, 160)
	ui.heat.visible = false
	box.add_child(ui.heat)
	ui.present_box = PanelContainer.new()
	ui.present_box.visible = false
	ui.present = Label.new()
	ui.present.autowrap_mode = TextServer.AUTOWRAP_WORD
	ui.present.custom_minimum_size = Vector2(PANEL_W - 16, 0)
	ui.present_box.add_child(ui.present)
	box.add_child(ui.present_box)
	ui.point = Label.new()
	ui.point.autowrap_mode = TextServer.AUTOWRAP_WORD
	ui.point.custom_minimum_size = Vector2(PANEL_W, 0)
	box.add_child(ui.point)
	# what an invented storm adds at the clicked place (its own line: never the cell's value)
	ui.storm_point = Label.new()
	ui.storm_point.autowrap_mode = TextServer.AUTOWRAP_WORD
	ui.storm_point.custom_minimum_size = Vector2(PANEL_W, 0)
	ui.storm_point.add_theme_color_override("font_color", Color(1.0, 0.7, 0.35))
	ui.storm_point.visible = false
	box.add_child(ui.storm_point)
	ui.status = Label.new()
	ui.status.add_theme_color_override("font_color", Color(1, 0.5, 0.4))
	ui.status.autowrap_mode = TextServer.AUTOWRAP_WORD
	ui.status.custom_minimum_size = Vector2(PANEL_W, 0)
	box.add_child(ui.status)

	# notes over the map: no data yet (live), a map that is not available here
	ui.notice_box = PanelContainer.new()
	ui.notice_box.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	ui.notice_box.offset_left = host.CONTENT_LEFT
	ui.notice_box.offset_right = -host.MARGIN
	ui.notice_box.offset_top = host.MARGIN
	ui.notice_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.notice_box.visible = false
	ui.notice = Label.new()
	ui.notice.autowrap_mode = TextServer.AUTOWRAP_WORD
	ui.notice.add_theme_color_override("font_color", Color(1.0, 0.86, 0.45))
	ui.notice_box.add_child(ui.notice)
	layer.add_child(ui.notice_box)

	# H and L labels of the isobar map, drawn over the map or globe
	# the label of drawn detail, on the map itself (so it is in every screenshot)
	ui.detail_label = PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.55, 0.12, 0.08, 0.85)
	sb.set_content_margin_all(6)
	ui.detail_label.add_theme_stylebox_override("panel", sb)
	ui.detail_label.position = Vector2(host.CONTENT_LEFT + 8.0, 10.0)
	ui.detail_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var dl := Label.new()
	ui.detail_text = dl
	dl.text = "DRAWN DETAIL, INVENTED: clouds and rain inside the model cells are made up; each cell's mean is the model's"
	dl.add_theme_font_size_override("font_size", 13)
	ui.detail_label.add_child(dl)
	ui.detail_label.hide()
	layer.add_child(ui.detail_label)

	ui.marks = Control.new()
	ui.marks.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui.marks.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.marks.draw.connect(_draw_marks)
	layer.add_child(ui.marks)

	# timeline
	bar = PanelContainer.new()
	bar.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	bar.offset_top = -44
	bar.offset_left = host.CONTENT_LEFT
	bar.offset_right = -8
	bar.offset_bottom = -8
	layer.add_child(bar)
	var row := HBoxContainer.new()
	bar.add_child(row)
	ui.scale_buttons = []
	var group := ButtonGroup.new()
	for s in 4:
		var b := Button.new()
		b.text = SCALE_NAMES[s]
		b.toggle_mode = true
		b.button_group = group
		b.pressed.connect(func(): set_scale(s))
		row.add_child(b)
		ui.scale_buttons.append(b)
	ui.play = Button.new()
	ui.play.text = "▶"
	ui.play.custom_minimum_size = Vector2(36, 0)
	ui.play.pressed.connect(_toggle_play)
	row.add_child(ui.play)
	ui.speed = OptionButton.new()
	for n in play.SPEED_NAMES:
		ui.speed.add_item(n)
	ui.speed.select(play.speed)
	ui.speed.tooltip_text = "Play speed: %s saved steps per second" % " / ".join(play.SPEEDS.map(func(x): return "%d" % x))
	ui.speed.item_selected.connect(func(i): play.speed = i)
	row.add_child(ui.speed)
	ui.slider = HSlider.new()
	ui.slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ui.slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	ui.slider.value_changed.connect(func(v): if int(v) != index: index = int(v); refresh())
	row.add_child(ui.slider)
	ui.idle = Label.new()
	ui.idle.add_theme_font_size_override("font_size", 11)
	ui.idle.add_theme_color_override("font_color", Color(0.7, 0.75, 0.8))
	ui.idle.mouse_filter = Control.MOUSE_FILTER_PASS
	ui.idle.custom_minimum_size = Vector2(150, 0)
	ui.idle.clip_text = true
	ui.idle.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	row.add_child(ui.idle)
	ui.period = Label.new()
	ui.period.custom_minimum_size = Vector2(190, 0)
	row.add_child(ui.period)


func _fill_raw_vars() -> void:
	ui.raw.clear()
	var names := {}
	for v in info.monthly_vars:
		names[v] = true
	for v in info.snapshot_vars:
		names[v] = true
	var keys := names.keys()
	keys.sort()
	for k in keys:
		ui.raw.add_item(k)
	raw_var = keys[0] if keys.size() > 0 else ""
	for i in ui.raw.item_count:
		if ui.raw.get_item_text(i) == "tas":
			ui.raw.select(i)
			raw_var = "tas"


func _sync_controls() -> void:
	var d: Dictionary = defs[map_id]
	var allowed := _allowed_scales()
	for s in 4:
		ui.scale_buttons[s].disabled = not allowed.has(s)
		ui.scale_buttons[s].set_pressed_no_signal(s == scale)
	var n := _scale_count(scale)
	ui.slider.max_value = maxi(n - 1, 0)
	ui.slider.editable = n > 1
	ui.slider.set_value_no_signal(index)
	ui.period.text = period_label()
	# sea level: with the model's lapse rate, which needs the run's t850 and surface pressure
	ui.alt.visible = d.has("alt_product") and archive != null and not expert_raw and _has_relief() \
			and bool(info.get("ground_possible", false))
	ui.side.visible = star != null
	ui.side.text = "Turn to the day side" if far_side else "Turn to the night side"
	ui.alt.text = d.get("alt_label", "")
	ui.anomaly.visible = _anomaly_allowed()
	ui.alt.set_pressed_no_signal(alt)
	ui.anomaly.set_pressed_no_signal(anomaly)
	ui.maps.visible = not expert_raw
	ui.level.visible = not expert_raw and d["style"] == "winds"
	ui.ocean_level.visible = not expert_raw and d["style"] == "ocean" and _has_currents("layer")
	ui.ocean_level.select(1 if ocean_layer else 0)
	ui.level.select(WIND_ORDER.find(wind_level))
	# the drawn-ground choice is global: made on a value map, it also sets the planet's growing season
	ui.view.visible = _has_view(d["style"]) or _drawn_possible()
	ui.view.set_item_disabled(1, not _has_view(d["style"]))
	ui.view.set_item_disabled(2, not _ground_possible())
	ui.view.set_item_tooltip(2, VIEW_GROUND_TIP if _ground_possible() else VIEW_GROUND_NONE)
	ui.view.set_item_disabled(3, not _drawn_possible())
	ui.view.select(3 if _drawn_chosen() else (2 if ground else (0 if smooth or not _has_view(d["style"]) else 1)))
	ui.storms.visible = _drawn_chosen()
	ui.storms.set_pressed_no_signal(storms_switch)
	ui.raw_box.visible = expert_raw
	for i in order.size():
		if order[i] == map_id:
			ui.maps.select(i)
	for i in ui.raw.item_count:
		if ui.raw.get_item_text(i) == raw_var:
			ui.raw.select(i)
	ui.raw_level.set_value_no_signal(raw_level)


## Play or pause the timeline (with drawn detail, as fast as its hours are drawn).
func _toggle_play() -> void:
	playing = not playing
	play_failed = false
	if not playing:
		# a paused picture is always a saved hour
		play.stop()
	ui.play.text = "❚❚" if playing else "▶"


## The view menu: 0 smooth, 1 model grid, 2 drawn ground, 3 drawn detail.
func set_view(i: int) -> void:
	if i == 3:
		drawn[map_id] = true
		legend_key = ""
		refresh()
		return
	if drawn.has(map_id):
		drawn[map_id] = false
	set_ground(i == 2)
	set_smooth(i == 0 or i == 2)


## Whether the run can show values at the drawn ground (a heightmap and the model's lapse rate).
func _ground_possible() -> bool:
	return archive != null and not expert_raw and bool(info.get("ground_possible", false))


## Values at the drawn ground (on) or at the model's surface (off); smooth either way.
func set_ground(on: bool) -> void:
	ground = on and _ground_possible()
	if archive != null:
		archive.set_ground(ground)


## The smooth view or the model grid (the data are the same; a click shows the cell value
## in both).
func set_smooth(on: bool) -> void:
	smooth = on
	if not on and ground:
		set_ground(false)
	ui.view.select(2 if ground else (0 if on else 1))
	if archive != null:
		archive.set_smooth(on)
	legend_key = ""
	refresh()
	if picked != null:
		pick(picked.x, picked.y)


func set_projection(p: int) -> void:
	projection = p
	ui.proj.select(p)
	map_mat.set_shader_parameter("projection", 1 if p == 2 else 0)
	host.show_projection(p)


func set_visible(on: bool) -> void:
	panel.visible = on
	bar.visible = on
	ui.marks.visible = on
	ui.notice_box.visible = on and ui.notice.text != ""
	ui.detail_label.visible = on and detail_labelled
	if not on:
		_flow_off()


func _set_wind_level(lv: String) -> void:
	wind_level = lv
	if model != null and archive == null:
		model.set_fields(live_fields())
	refresh()


## The legend's sentence on the H and L marks, from `get_pressure`'s answer.
func _centre_note(pr: Dictionary) -> String:
	var n: int = pr.get("centre_samples", 1)
	if scale != 3:
		return "H and L: centres of high and low pressure in the mean pressure shown (number: hPa)."
	if n <= 1:
		return "H and L: centres of high and low pressure of this saved hour (number: hPa)."
	return ("H and L: centres of high and low pressure found on the pressure averaged over %.0f h around this hour (%d saved hours; number: that mean, hPa), so that they do not flicker from hour to hour; while playing they move or fade between hours. The isobars are this hour's."
			% [float(pr.get("centre_window_h", 24.0)), n])


## The marks to draw while mixing from centres `a` to `b` by `mix` (0–1): [lat, lon, hPa,
## kind, alpha] each. A mark of `a` and the nearest of the same kind in `b` within
## `max_deg` degrees of arc are the same centre: drawn once, moved between them at full
## strength; the others fade out (`a`) or in (`b`). Display only.
static func fade_marks(a: PackedFloat64Array, b: PackedFloat64Array, mix: float, max_deg: float) -> Array:
	var out := []
	var used := {}
	for i in range(0, a.size(), 4):
		var best := -1
		var bd := max_deg
		if mix > 0.0:
			for j in range(0, b.size(), 4):
				if used.has(j) or roundi(a[i + 3]) != roundi(b[j + 3]):
					continue
				var d := _arc_deg(a[i], a[i + 1], b[j], b[j + 1])
				if d <= bd:
					bd = d
					best = j
		if best >= 0:
			used[best] = true
			var dl := wrapf(b[best + 1] - a[i + 1], -180.0, 180.0)
			out.append([lerpf(a[i], b[best], mix), a[i + 1] + mix * dl,
					lerpf(a[i + 2], b[best + 2], mix), a[i + 3], 1.0])
		else:
			out.append([a[i], a[i + 1], a[i + 2], a[i + 3], 1.0 - mix])
	if mix > 0.0:
		for j in range(0, b.size(), 4):
			if not used.has(j):
				out.append([b[j], b[j + 1], b[j + 2], b[j + 3], mix])
	return out


## Great-circle angle between two points [degrees].
static func _arc_deg(la1: float, lo1: float, la2: float, lo2: float) -> float:
	var a := deg_to_rad(la1)
	var b := deg_to_rad(la2)
	var c := sin(a) * sin(b) + cos(a) * cos(b) * cos(deg_to_rad(lo2 - lo1))
	return rad_to_deg(acos(clampf(c, -1.0, 1.0)))


## Same centre from one hour to the next: within this arc (about 800 km on Earth, two or
## three T42 cells).
const MARK_MATCH_DEG := 7.0


func _draw_marks() -> void:
	var font := ThemeDB.fallback_font
	for m in fade_marks(centres, centres_next, centres_mix, MARK_MATCH_DEG):
		var alpha: float = m[4]
		if alpha <= 0.02:
			continue
		var pos = host.lat_lon_to_screen(m[0], m[1])
		if pos == null or pos.x < host.CONTENT_LEFT + 10 or pos.y > ui.marks.size.y - 70:
			continue
		var high: bool = m[3] > 0.5 and m[3] < 1.5
		var storm: bool = m[3] > 1.5
		var col := Color(0.55, 0.8, 1.0) if high else (Color(1.0, 0.62, 0.1) if storm else Color(1.0, 0.5, 0.4))
		col.a = alpha
		var shade := Color(0, 0, 0, 0.7 * alpha)
		ui.marks.draw_string_outline(font, pos + Vector2(-7, 8), "H" if high else "L",
				HORIZONTAL_ALIGNMENT_LEFT, -1, 22, 4, shade)
		ui.marks.draw_string(font, pos + Vector2(-7, 8), "H" if high else "L",
				HORIZONTAL_ALIGNMENT_LEFT, -1, 22, col)
		# no pressure at an invented storm's L: the 0.5° image's minimum is not its centre, and
		# its drawn central pressure is too low (open question 133; owner, storm checkpoint,
		# ruling 5)
		if not storm:
			ui.marks.draw_string(font, pos + Vector2(-12, 22), "%d" % roundi(m[2]),
					HORIZONTAL_ALIGNMENT_LEFT, -1, 11, col)
		if storm:
			ui.marks.draw_string_outline(font, pos + Vector2(-20, 34), "invented",
					HORIZONTAL_ALIGNMENT_LEFT, -1, 10, 3, shade)
			ui.marks.draw_string(font, pos + Vector2(-20, 34), "invented",
					HORIZONTAL_ALIGNMENT_LEFT, -1, 10, col)


## Archive mode: Tab switches between the maps and the raw variables (Expert).
func toggle_expert() -> void:
	expert_raw = not expert_raw
	refresh()


func select_map(id: String) -> void:
	if defs.has(id):
		map_id = id
		fallback_note = ""
		# a live model puts only the fields of the current map in its snapshots
		if model != null and archive == null:
			model.set_fields(live_fields())
		refresh()


func _anomaly_allowed() -> bool:
	return scale == 3 and archive != null and defs[map_id].has("anomaly") and not expert_raw


func _status(s: String) -> void:
	last_status = s
	ui.status.text = s
	# every failed draw reports here: no particles, isobars or H/L marks of an earlier map
	# may stay over it
	if s != "":
		_flow_off()
