extends Node
## Start page of the viewer (owner tasks of 2026-12-16 and 12-17): what plain `./run` opens.
## First a short list of recommended runs and live cases (godot/recommended.json, each with
## the maps it lacks); behind "All runs" the saved runs the explorer can show (name,
## resolution, length) under the runs folder (`--runs-dir=`, default out/ of the repository);
## behind "All cases" the live cases with explorer maps, and those that cannot start here
## with the missing input file named. The test cases stay in the Expert view. The lists come
## from `ViewerCatalog` (Rust).

const PANEL_W := 600.0

var host: Node  # main.gd
var catalog: RefCounted  # ViewerCatalog
var panel: ScrollContainer
var ui := {}
var runs := []  # dictionaries from ViewerCatalog.list_runs
var cases := []  # dictionaries from ViewerCatalog.list_cases: with maps, runnable here
var blocked := []  # cases with maps whose input files are missing here
var recommended := []  # shown entries: {kind, path, title, line, lacks, error}
var runs_dir := ""


func setup(host_: Node, layer: CanvasLayer, runs_dir_: String) -> void:
	host = host_
	runs_dir = runs_dir_
	catalog = ClassDB.instantiate("ViewerCatalog")
	_build_ui(layer)


func set_visible(on: bool) -> void:
	panel.visible = on


## Fill the lists (on first show and on "Rescan").
func scan() -> void:
	var t0 := Time.get_ticks_msec()
	runs = catalog.list_runs(runs_dir) if DirAccess.dir_exists_absolute(runs_dir) else []
	var hidden: int = catalog.hidden_run_count() if DirAccess.dir_exists_absolute(runs_dir) else 0
	cases = []
	blocked = []
	for c in catalog.list_cases(host.repo_root.path_join("cases")):
		if not c["has_maps"]:
			continue
		if c["missing"].is_empty():
			cases.append(c)
		else:
			blocked.append(c)
	if not DirAccess.dir_exists_absolute(runs_dir):
		ui.runs_note.text = "The runs folder does not exist. Give another one with --runs-dir=<folder>."
	elif runs.is_empty():
		ui.runs_note.text = "No saved run here has maps to show. Give another folder with --runs-dir=<folder>."
	else:
		ui.runs_note.text = "%d runs with maps%s. Double-click a run to open it; * marks a planned length (no diagnostics written)." % [runs.size(),
				"; %d other run folders have nothing the explorer can show (no climatology and no near-surface temperature)" % hidden if hidden > 0 else ""]
	_fill_runs()
	_fill_cases()
	_fill_recommended()
	_fill_worlds()
	_fill_histories()
	print("toyclim viewer: start page lists %d recommended, %d runs (%d hidden) in %s, %d live cases, %d that cannot start here (%d ms)" % [
			recommended.size(), runs.size(), hidden, runs_dir, cases.size(), blocked.size(), Time.get_ticks_msec() - t0])


## The recommended entries that exist here, with the maps each lacks.
func _fill_recommended() -> void:
	recommended = []
	for c in ui.rec.get_children():
		c.queue_free()
	var f := FileAccess.open("res://recommended.json", FileAccess.READ)
	var data = JSON.parse_string(f.get_as_text()) if f != null else null
	if not data is Dictionary:
		ui.rec.add_child(_label("godot/recommended.json is missing or not valid JSON.", 12, true))
		return
	for e in data.get("runs", []):
		var path: String = runs_dir.path_join(e["path"])
		if not FileAccess.file_exists(path.path_join("meta.json")):
			continue  # not in this runs folder
		var lacks = host.explorer.run_lacks(path)
		recommended.append({"kind": "run", "path": path, "title": e["title"], "line": e["line"],
				"lacks": lacks if lacks != null else [], "error": "" if lacks != null else "does not open"})
	for e in data.get("cases", []):
		var path: String = host.repo_root.path_join("cases").path_join(e["case"] + ".toml")
		if not FileAccess.file_exists(path):
			continue
		var cf: Dictionary = catalog.case_fields(path)
		var lacks: Array = [] if cf.has("error") else host.explorer.live_lacks(cf["fields"], cf["has_relief"])
		recommended.append({"kind": "case", "path": e["case"], "title": e["title"], "line": e["line"],
				"lacks": lacks, "error": cf.get("error", "")})
	for r in recommended:
		var b := Button.new()
		b.text = r["title"]
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.autowrap_mode = TextServer.AUTOWRAP_WORD
		b.disabled = r["error"] != ""
		b.pressed.connect(_open_recommended.bind(r))
		ui.rec.add_child(b)
		var kind: String = "saved run " + r["path"].trim_prefix(runs_dir).trim_prefix("/") if r["kind"] == "run" else "live case " + r["path"]
		ui.rec.add_child(_label("%s\n%s" % [r["line"], kind], 12, true))
		var lacks_txt: String
		if r["error"] != "":
			lacks_txt = "Cannot open here: " + r["error"]
		elif r["lacks"].is_empty():
			lacks_txt = "Has every map."
		else:
			lacks_txt = "Lacks: " + ", ".join(r["lacks"]) + "."
		var l := _label(lacks_txt, 12)
		l.modulate = Color(1.0, 0.86, 0.45) if r["error"] != "" or not r["lacks"].is_empty() else Color(0.7, 0.9, 0.7)
		ui.rec.add_child(l)


## Every world with a map: each opens the page "Locked world" (docs/plans/star-overhead.md).
func _fill_worlds() -> void:
	for c in ui.worlds.get_children():
		c.queue_free()
	var found: Array = host.locked.list_worlds()
	ui.worlds_title.visible = not found.is_empty()
	for w in found:
		var b := Button.new()
		b.text = w["name"]
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.pressed.connect(func():
			if not host.open_locked(w["heightmap"]):
				ui.status.text = "Cannot open %s: %s" % [w["name"], host.locked.world_data.get_last_error()])
		ui.worlds.add_child(b)


## Generated worlds with a plate history (worlds/<name>/history/, SPEC.md P10, G5).
func _fill_histories() -> void:
	for c in ui.histories.get_children():
		c.queue_free()
	var folder: String = host._run_dir_path(host.args.get("worlds-dir", "worlds"))
	var found: PackedStringArray = host.history.worlds_in(folder)
	ui.histories_title.visible = not found.is_empty()
	for path in found:
		var b := Button.new()
		b.text = path.get_file()
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.pressed.connect(_open_history.bind(path))
		ui.histories.add_child(b)


func _open_history(path: String) -> void:
	if not host.open_history(path):
		ui.status.text = "Cannot open %s: %s" % [path, host.history.last_status]


func _open_recommended(r: Dictionary) -> void:
	if r["kind"] == "run":
		if not host.open_run(r["path"]):
			ui.status.text = "Cannot open %s: %s" % [r["path"], host.explorer.ui.status.text]
	elif not host.open_case(r["path"], true):
		ui.status.text = "Cannot load %s: %s" % [r["path"], host.ui.error.text]


## "6.0 years (2191 days)", "30 days".
static func length_text(days: float) -> String:
	if days >= 2.0 * 365.25:
		return "%.1f yr" % (days / 365.25)
	if days >= 1.0:
		return "%d d" % roundi(days)
	return "%.2f d" % days


func _fill_runs() -> void:
	var t: Tree = ui.runs
	t.clear()
	var root := t.create_item()
	var f: String = ui.filter.text.strip_edges().to_lower()
	for i in runs.size():
		var r: Dictionary = runs[i]
		if f != "" and not r["name"].to_lower().contains(f):
			continue
		var it := t.create_item(root)
		it.set_text(0, r["name"])
		# names are never cut off: long ones wrap
		it.set_autowrap_mode(0, TextServer.AUTOWRAP_ARBITRARY)
		it.set_autowrap_mode(3, TextServer.AUTOWRAP_WORD)
		it.set_text(1, "T%d L%d" % [r["truncation"], r["levels"]])
		var len_txt := length_text(r["days"])
		var tip := ["%s, %s" % [r["path"], r["planet"]]]
		if r["days_configured"]:
			# no diagnostics.csv: the length the case asked for, not what was run
			len_txt += "*"
			tip.append("* planned length (the run wrote no diagnostics)")
		it.set_text(2, len_txt)
		# which months the run covers (every run: a run short of a year has no annual mean)
		var what := [r["months"]]
		if r["climatology"]:
			# which months the climate means cover: a run short of a year has no annual mean
			what.append("climate")
			if r["climate_from_days"] > 0.0:
				tip.append("climate means from day %d" % roundi(r["climate_from_days"]))
		if r["weather_hours"] > 0.0:
			what.append("weather every %s h" % ("%d" % roundi(r["weather_hours"]) if r["weather_hours"] >= 1.0 else "%.2f" % r["weather_hours"]))
		elif r["now"]:
			what.append("snapshots")
		what.append("winds" if r["winds"] else "no winds")
		what.append("currents" if r["currents"] else "no currents")
		if r["tidally_locked"]:
			what.append("locked")
		it.set_text(3, ", ".join(what))
		it.set_metadata(0, i)
		for c in 4:
			it.set_tooltip_text(c, "\n".join(tip))


func _fill_cases() -> void:
	var t: Tree = ui.cases
	t.clear()
	var root := t.create_item()
	for i in cases.size():
		var c: Dictionary = cases[i]
		var it := t.create_item(root)
		it.set_text(0, "%s   (T%d)" % [c["name"], c["truncation"]])
		it.set_autowrap_mode(0, TextServer.AUTOWRAP_ARBITRARY)
		it.set_tooltip_text(0, c["description"] if c["description"] != "" else c["name"])
		it.set_metadata(0, i)
	var lines := []
	for c in blocked:
		lines.append("%s: %s" % [c["name"], "; ".join(c["missing"])])
	ui.blocked.text = "" if lines.is_empty() else ("Cannot start here, input files missing (give the folder that holds them with --data-root=<folder>):\n" + "\n".join(lines))
	ui.blocked.visible = not lines.is_empty()


func _open_selected_run() -> void:
	var it: TreeItem = ui.runs.get_selected()
	if it == null:
		ui.status.text = "Select a run first."
		return
	var r: Dictionary = runs[it.get_metadata(0)]
	ui.status.text = "opening %s …" % r["name"]
	if not host.open_run(r["path"]):
		ui.status.text = "Cannot open %s: %s" % [r["name"], host.explorer.ui.status.text]


func _open_selected_case() -> void:
	var it: TreeItem = ui.cases.get_selected()
	if it == null:
		ui.status.text = "Select a case first."
		return
	var c: Dictionary = cases[it.get_metadata(0)]
	if not host.open_case(c["name"], true):
		ui.status.text = "Cannot load %s: %s" % [c["name"], host.ui.error.text]


func _toggle(text: String) -> Button:
	var b := Button.new()
	b.text = text
	b.toggle_mode = true
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY
	b.toggled.connect(func(on): b.text = ("▾ " if on else "▸ ") + text)
	b.text = "▸ " + text
	return b


func _label(text: String, size: int = 0, dim := false) -> Label:
	var l := Label.new()
	l.text = text
	l.autowrap_mode = TextServer.AUTOWRAP_WORD
	if size > 0:
		l.add_theme_font_size_override("font_size", size)
	if dim:
		l.modulate = Color(1, 1, 1, 0.7)
	return l


func _build_ui(layer: CanvasLayer) -> void:
	panel = host.left_scroll(PANEL_W)
	panel.name = "StartPage"
	layer.add_child(panel)
	var pc := PanelContainer.new()
	pc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	panel.add_child(pc)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 6)
	pc.add_child(box)
	box.add_child(_label("toyclim viewer", 20))
	box.add_child(_label("Recommended", 16))
	ui.rec = VBoxContainer.new()
	ui.rec.add_theme_constant_override("separation", 2)
	box.add_child(ui.rec)
	box.add_child(HSeparator.new())

	ui.all_runs = _toggle("All runs in %s" % runs_dir)
	box.add_child(ui.all_runs)
	ui.runs_box = VBoxContainer.new()
	ui.runs_box.visible = false
	ui.all_runs.toggled.connect(func(on): ui.runs_box.visible = on)
	box.add_child(ui.runs_box)
	var rbox: VBoxContainer = ui.runs_box
	var row := HBoxContainer.new()
	ui.filter = LineEdit.new()
	ui.filter.placeholder_text = "filter by name, e.g. p9 or t42"
	ui.filter.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ui.filter.text_changed.connect(func(_t): _fill_runs())
	row.add_child(ui.filter)
	var rescan := Button.new()
	rescan.text = "Rescan"
	rescan.pressed.connect(scan)
	row.add_child(rescan)
	rbox.add_child(row)

	ui.runs = Tree.new()
	ui.runs.columns = 4
	ui.runs.column_titles_visible = true
	ui.runs.hide_root = true
	ui.runs.select_mode = Tree.SELECT_ROW
	for c in 4:
		ui.runs.set_column_title(c, ["Run", "Grid", "Length", "Contents"][c])
		ui.runs.set_column_expand(c, c == 0 or c == 3)
	ui.runs.set_column_expand_ratio(0, 3)
	ui.runs.set_column_expand_ratio(3, 2)
	ui.runs.set_column_custom_minimum_width(1, 74)
	ui.runs.set_column_custom_minimum_width(2, 70)
	ui.runs.custom_minimum_size = Vector2(0, 280)
	ui.runs.item_activated.connect(_open_selected_run)
	rbox.add_child(ui.runs)
	ui.runs_note = _label("", 12, true)
	rbox.add_child(ui.runs_note)
	var open_run := Button.new()
	open_run.text = "Open the selected run in the Explorer"
	open_run.pressed.connect(_open_selected_run)
	rbox.add_child(open_run)

	ui.worlds_title = _label("Worlds: choose the star's place", 16)
	box.add_child(ui.worlds_title)
	ui.worlds = VBoxContainer.new()
	box.add_child(ui.worlds)
	ui.histories_title = _label("Plate histories of generated worlds", 16)
	box.add_child(ui.histories_title)
	ui.histories = VBoxContainer.new()
	box.add_child(ui.histories)
	ui.all_cases = _toggle("All cases")
	box.add_child(ui.all_cases)
	ui.cases_box = VBoxContainer.new()
	ui.cases_box.visible = false
	ui.all_cases.toggled.connect(func(on): ui.cases_box.visible = on)
	box.add_child(ui.cases_box)
	var cbox: VBoxContainer = ui.cases_box
	cbox.add_child(_label("Live cases with maps (the model runs in the viewer). The maps fill in once the model has run a few steps (Space runs and pauses it).", 12, true))
	ui.cases = Tree.new()
	ui.cases.hide_root = true
	ui.cases.custom_minimum_size = Vector2(0, 200)
	ui.cases.item_activated.connect(_open_selected_case)
	cbox.add_child(ui.cases)
	var open_case := Button.new()
	open_case.text = "Run the selected case live"
	open_case.pressed.connect(_open_selected_case)
	cbox.add_child(open_case)
	ui.blocked = _label("", 12)
	ui.blocked.modulate = Color(1.0, 0.86, 0.45)
	ui.blocked.visible = false
	cbox.add_child(ui.blocked)
	cbox.add_child(_label("Expert view: every case under cases/ (the shallow-water and dynamical-core test cases too), every field and level.", 12, true))
	var expert := Button.new()
	expert.text = "Open the Expert view (%s)" % host.DEFAULT_CASE
	expert.pressed.connect(func(): host.open_case(host.DEFAULT_CASE, false))
	cbox.add_child(expert)
	ui.status = _label("")
	ui.status.add_theme_color_override("font_color", Color(1, 0.5, 0.4))
	box.add_child(ui.status)
	box.add_child(_label("Keys: Tab Explorer/Expert, space run/pause or play, M globe/map, arrows step the time. Command line: ./run -- --runs-dir=<folder> | --run-dir=<run> | --case=<case>", 12, true))
