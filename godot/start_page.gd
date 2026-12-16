extends Node
## Start page of the viewer (owner task of 2026-12-16): what plain `./run` opens. Lists the
## saved runs the explorer can show (name, resolution, length) under the runs folder
## (`--runs-dir=`, default out/ of the repository) and the live cases with explorer maps;
## the test cases stay in the Expert view. The lists come from `ViewerCatalog` (Rust).

const PANEL_W := 600.0

var host: Node  # main.gd
var catalog: RefCounted  # ViewerCatalog
var panel: ScrollContainer
var ui := {}
var runs := []  # dictionaries from ViewerCatalog.list_runs
var cases := []  # dictionaries from ViewerCatalog.list_cases, only those with maps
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
	for c in catalog.list_cases(host.repo_root.path_join("cases")):
		if c["has_maps"]:
			cases.append(c)
	if not DirAccess.dir_exists_absolute(runs_dir):
		ui.runs_note.text = "The runs folder does not exist. Give another one with --runs-dir=<folder>."
	elif runs.is_empty():
		ui.runs_note.text = "No saved run here has maps to show. Give another folder with --runs-dir=<folder>."
	else:
		ui.runs_note.text = "%d runs with maps%s. Double-click a run to open it; * marks a planned length (no diagnostics written)." % [runs.size(),
				"; %d other run folders have nothing the explorer can show (no climatology and no near-surface temperature)" % hidden if hidden > 0 else ""]
	_fill_runs()
	_fill_cases()
	print("toyclim viewer: start page lists %d runs (%d hidden) in %s and %d live cases (%d ms)" % [
			runs.size(), hidden, runs_dir, cases.size(), Time.get_ticks_msec() - t0])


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
		it.set_text(1, "T%d L%d" % [r["truncation"], r["levels"]])
		var len_txt := length_text(r["days"])
		var tip := ["%s, %s" % [r["path"], r["planet"]]]
		if r["days_configured"]:
			# no diagnostics.csv: the length the case asked for, not what was run
			len_txt += "*"
			tip.append("* planned length (the run wrote no diagnostics)")
		it.set_text(2, len_txt)
		var what := []
		if r["climatology"]:
			what.append("climate")
			if r["climate_from_days"] > 0.0:
				tip.append("climate means from day %d" % roundi(r["climate_from_days"]))
		if r["weather"]:
			what.append("weather")
		elif r["now"]:
			what.append("snapshots")
		if r["tidally_locked"]:
			what.append("locked")
		it.set_text(3, ", ".join(what))
		it.set_metadata(0, i)
		for c in 4:
			it.set_tooltip_text(c, "\n".join(tip))


func _fill_cases() -> void:
	var l: ItemList = ui.cases
	l.clear()
	for c in cases:
		var i := l.add_item("%s   (T%d)" % [c["name"], c["truncation"]])
		l.set_item_tooltip(i, c["description"] if c["description"] != "" else c["name"])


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
	var sel: PackedInt32Array = ui.cases.get_selected_items()
	if sel.is_empty():
		ui.status.text = "Select a case first."
		return
	var c: Dictionary = cases[sel[0]]
	if not host.open_case(c["name"], true):
		ui.status.text = "Cannot load %s: %s" % [c["name"], host.ui.error.text]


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
	box.add_child(_label("Saved runs in %s" % runs_dir, 16))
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
	box.add_child(row)

	ui.runs = Tree.new()
	ui.runs.columns = 4
	ui.runs.column_titles_visible = true
	ui.runs.hide_root = true
	ui.runs.select_mode = Tree.SELECT_ROW
	for c in 4:
		ui.runs.set_column_title(c, ["Run", "Grid", "Length", "Contents"][c])
		ui.runs.set_column_expand(c, c == 0 or c == 3)
		ui.runs.set_column_clip_content(c, true)
	ui.runs.set_column_custom_minimum_width(1, 74)
	ui.runs.set_column_custom_minimum_width(2, 70)
	ui.runs.set_column_custom_minimum_width(3, 150)
	ui.runs.custom_minimum_size = Vector2(0, 280)
	ui.runs.item_activated.connect(_open_selected_run)
	box.add_child(ui.runs)
	ui.runs_note = _label("", 12, true)
	box.add_child(ui.runs_note)
	var open_run := Button.new()
	open_run.text = "Open the selected run in the Explorer"
	open_run.pressed.connect(_open_selected_run)
	box.add_child(open_run)

	box.add_child(HSeparator.new())
	box.add_child(_label("Live cases with maps (the model runs in the viewer)", 16))
	box.add_child(_label("Worlds with a surface: the maps fill in once the model has run a few steps (Space runs and pauses it).", 12, true))
	ui.cases = ItemList.new()
	ui.cases.custom_minimum_size = Vector2(0, 160)
	ui.cases.item_activated.connect(func(_i): _open_selected_case())
	box.add_child(ui.cases)
	var open_case := Button.new()
	open_case.text = "Run the selected case live"
	open_case.pressed.connect(_open_selected_case)
	box.add_child(open_case)

	box.add_child(HSeparator.new())
	box.add_child(_label("Expert view", 16))
	box.add_child(_label("Every case under cases/ (the shallow-water and dynamical-core test cases too), every field and level.", 12, true))
	var expert := Button.new()
	expert.text = "Open the Expert view (%s)" % host.DEFAULT_CASE
	expert.pressed.connect(func(): host.open_case(host.DEFAULT_CASE, false))
	box.add_child(expert)
	ui.status = _label("")
	ui.status.add_theme_color_override("font_color", Color(1, 0.5, 0.4))
	box.add_child(ui.status)
	box.add_child(_label("Keys: Tab Explorer/Expert, space run/pause or play, M globe/map, arrows step the time. Command line: ./run -- --runs-dir=<folder> | --run-dir=<run> | --case=<case>", 12, true))
