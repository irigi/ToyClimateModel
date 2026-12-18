extends Node
## Particle layer of the explorer (SPEC.md P9, V1): GPU particles moving with a flow field
## in a SubViewport whose texture the atlas shaders draw on top of the map (`particles`,
## premultiplied, placed by `part_win`). Owner ruling 2026-12-18: soft round dots, about
## three times as many as before, thin trails that taper and fade, smooth at every zoom.
##
## The canvas covers a longitude/latitude window around what is on the screen (the whole
## planet on a flat map or a globe seen from afar, a small box when zoomed in), with about one
## canvas pixel per screen pixel, so the dots stay sharp at the closest zoom. When the view
## leaves the window, or needs a finer or coarser canvas, a new window is chosen and the
## particles start afresh in it. Trails come from fading the previous frame (by time, not by
## frame) before the particles are drawn.

## Trail fade time constant [s] and the smallest step taken off per 1/60 s (removes the last
## 8-bit remainders a multiply alone would leave; by time, so trails are as long at any frame
## rate).
const TRAIL_S := 0.30
const FLOOR := 2.0 / 255.0
## Dot width [screen px] and the particle quad's texture size (flow_dot.gdshader draws it).
const DOT_PX := 2.0
const TEX := 16
## Particles per steradian at the default globe zoom (screen scale 562 px per radian):
## three times the old 7000 over the whole planet. A flat map has the whole planet's 21 000.
const PER_SR := 21000.0 / (4.0 * PI)
const REF_SCALE := 562.0
const MAX_W := 4096
const MAX_H := 2048
## The narrowest line the canvas draws without stair steps [canvas px].
const MIN_DOT_CANVAS := 1.6

var host: Node  # main.gd (camera, map, projections); set by the explorer
var ex: Node  # explorer.gd (shader parameters)
var viewport: SubViewport
var particles: GPUParticles2D
var fade: ColorRect
var floor_rect: ColorRect
var fade_mat: ShaderMaterial
var mat: ShaderMaterial
var flow_tex: ImageTexture
## The window: lon0 (°E), northern edge, width and height (degrees).
var win := Vector4(0.0, 90.0, 360.0, 180.0)
var scale_px := REF_SCALE  # screen px per radian of surface the window was made for
## The particles' speed factor for the zoom: a globe zoomed in to k times the default scale
## shows them 1/√k as fast on the surface (√k as fast on the screen instead of k), so the
## closest zoom has trails, not streaks. Given in the playback caption.
var speed_zoom := 1.0
var on_map := false
var view_key := []
var fresh := true


func _ready() -> void:
	viewport = SubViewport.new()
	viewport.size = Vector2i(1440, 720)
	viewport.transparent_bg = true
	viewport.disable_3d = true
	viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	viewport.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
	add_child(viewport)
	fade = ColorRect.new()
	fade_mat = ShaderMaterial.new()
	fade_mat.shader = Shader.new()
	fade_mat.shader.code = "shader_type canvas_item;\nrender_mode blend_mul;\nuniform float keep = 0.93;\nvoid fragment() { COLOR = vec4(keep); }\n"
	fade.material = fade_mat
	viewport.add_child(fade)
	# subtract the floor from colour and alpha alike (Godot's subtractive blend takes src.rgb·a
	# and a·a, hence the square root, set in _process)
	floor_rect = ColorRect.new()
	var sm := ShaderMaterial.new()
	sm.shader = Shader.new()
	sm.shader.code = "shader_type canvas_item;\nrender_mode blend_sub;\nuniform float root = 0.0;\nvoid fragment() { COLOR = vec4(root); }\n"
	floor_rect.material = sm
	viewport.add_child(floor_rect)
	particles = GPUParticles2D.new()
	mat = ShaderMaterial.new()
	mat.shader = load("res://shaders/flow_particles.gdshader")
	mat.set_shader_parameter("dot_px", DOT_PX)
	mat.set_shader_parameter("tex_px", float(TEX))
	particles.process_material = mat
	particles.amount = 21000
	# every particle is born at the restart and lives on by itself (the shader gives it new
	# lives), so the engine's own cycle must never come round
	particles.lifetime = 1.0e6
	particles.explosiveness = 1.0
	particles.fixed_fps = 0
	particles.interpolate = false
	var white := Image.create(TEX, TEX, false, Image.FORMAT_RGBA8)
	white.fill(Color.WHITE)
	particles.texture = ImageTexture.create_from_image(white)
	var pm := ShaderMaterial.new()
	pm.shader = load("res://shaders/flow_dot.gdshader")
	particles.material = pm
	particles.emitting = false
	viewport.add_child(particles)
	_resize(Vector2i(1440, 720))


func _resize(size: Vector2i) -> void:
	viewport.size = size
	fade.size = Vector2(size)
	floor_rect.size = Vector2(size)
	particles.visibility_rect = Rect2(-size.x, -size.y, 3 * size.x, 3 * size.y)
	mat.set_shader_parameter("view_size", Vector2(size))


func _process(dt: float) -> void:
	if not particles.emitting:
		return
	var keep := exp(-dt / TRAIL_S)
	fade_mat.set_shader_parameter("keep", keep)
	particles.material.set_shader_parameter("keep", keep)
	floor_rect.material.set_shader_parameter("root", sqrt(minf(FLOOR * dt * 60.0, 1.0)))
	if host == null and ex != null:
		host = ex.host
	if host != null:
		_follow_view()


## Start (or update) the particles: `img` is FORMAT_RGBAF (u, v, value, weight).
func show_flow(img: Image, speed_scale: float, value_limit: float) -> void:
	if img == null:
		hide_flow()
		return
	if flow_tex == null or flow_tex.get_size() != Vector2(img.get_size()):
		flow_tex = ImageTexture.create_from_image(img)
	else:
		flow_tex.update(img)
	mat.set_shader_parameter("flow", flow_tex)
	mat.set_shader_parameter("speed_scale", speed_scale)
	mat.set_shader_parameter("value_limit", value_limit)
	if not particles.emitting:
		particles.emitting = true
		view_key = []
		fresh = true
		if host == null and ex != null:
			host = ex.host
		if host != null:
			_follow_view()
		_restart()
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS


func hide_flow() -> void:
	particles.emitting = false
	viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED


func texture() -> Texture2D:
	return viewport.get_texture()


## Playback (owner, 2026-12-17): the particles move with the flow `m` of the way from `cur` to
## `nxt` (two prepared hours); never restarted. `speed_scale` as in show_flow.
func set_pair(cur: Texture2D, nxt: Texture2D, m: float, speed_scale: float) -> void:
	mat.set_shader_parameter("flow", cur)
	mat.set_shader_parameter("flow_next", nxt)
	mat.set_shader_parameter("flow_mix", m)
	mat.set_shader_parameter("speed_scale", speed_scale)


## Back to the flow of show_flow (a saved hour, no mix).
func end_pair() -> void:
	mat.set_shader_parameter("flow_mix", 0.0)
	if flow_tex != null:
		mat.set_shader_parameter("flow", flow_tex)


func _restart() -> void:
	viewport.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
	particles.restart()


# ---------------------------------------------------------------- the window


## Choose a new window when the view has left the present one or needs another resolution.
func _follow_view() -> void:
	var map: bool = host.map_rect.visible
	var key := [map, host.camera.global_transform, host.get_viewport().get_visible_rect().size,
			host.map_rect.get_global_rect(), host._map_centre()]
	if key == view_key:
		return
	view_key = key
	var want := _map_window() if map else _globe_window()
	if want.is_empty():
		return
	var box: Vector4 = want["box"]
	var s: float = want["scale"]
	var keep := not fresh and map == on_map and s > 0.75 * scale_px and s < 1.33 * scale_px \
			and _inside(box, win)
	if keep:
		return
	fresh = false
	on_map = map
	scale_px = s
	win = box if map else _grow(box)
	var lat_eq := 0.0 if win.y - win.w <= 0.0 and win.y >= 0.0 else minf(absf(win.y), absf(win.y - win.w))
	var w := s * deg_to_rad(win.z) * (1.0 if map else cos(deg_to_rad(lat_eq)))
	var h := s * deg_to_rad(win.w)
	var k := minf(1.0, minf(MAX_W / maxf(w, 1.0), MAX_H / maxf(h, 1.0)))
	var size := Vector2i(clampi(int(w * k), 64, MAX_W), clampi(int(h * k), 64, MAX_H))
	_resize(size)
	var omega := deg_to_rad(win.z) * (sin(deg_to_rad(win.y)) - sin(deg_to_rad(win.y - win.w)))
	# a zoomed-in globe (k times the default scale): k² as many per steradian keeps the
	# number on the screen; the trails are √k as long there (speed_zoom), so √k fewer keep
	# the screen as covered as at the default zoom
	var k_zoom := maxf(s, REF_SCALE) / REF_SCALE
	var n := 21000 if map else int(PER_SR * pow(k_zoom, 1.5) * omega)
	particles.amount = clampi(n, 2000, 40000)
	mat.set_shader_parameter("win", win)
	# radians per screen pixel, so that the dot is DOT_PX wide on the screen, but never under
	# MIN_DOT_CANVAS canvas pixels where the canvas is coarser than the screen
	var canvas_s := float(size.y) / deg_to_rad(win.w)
	mat.set_shader_parameter("px_rad", maxf(1.0 / s, MIN_DOT_CANVAS / DOT_PX / canvas_s))
	mat.set_shader_parameter("surface_round", 0.0 if map else 1.0)
	speed_zoom = 1.0 if map else sqrt(REF_SCALE / maxf(s, REF_SCALE))
	mat.set_shader_parameter("speed_zoom", speed_zoom)
	ex._set_param("part_win", win)
	if OS.is_stdout_verbose() or OS.get_environment("TOYCLIM_FLOW_DEBUG") != "":
		print("toyclim flow: window %s, scale %.0f px/rad, canvas %s (%.0f px/rad), %d particles" % [win, s, size, canvas_s, particles.amount])
	_restart()


## A flat map shows the whole planet: about one canvas pixel per map pixel.
func _map_window() -> Dictionary:
	var r: Rect2 = host.map_rect.get_global_rect()
	var w := minf(r.size.x, 2.0 * r.size.y)
	return {"box": Vector4(0.0, 90.0, 360.0, 180.0), "scale": w / TAU}


## The part of the globe on the screen (right of the explorer's panel), from a grid of screen
## points, with the screen's scale where it is finest (the point nearest the camera).
func _globe_window() -> Dictionary:
	var vp: Vector2 = host.get_viewport().get_visible_rect().size
	var x0: float = host.CONTENT_LEFT
	var nx := 24
	var ny := 14
	var dx := (vp.x - x0) / nx
	var dy := vp.y / ny
	var grid := []
	var lats := []
	var lons := []
	for j in ny + 1:
		var row := []
		for i in nx + 1:
			var ll = host._pick_lat_lon(Vector2(x0 + i * dx, j * dy))
			row.append(ll)
			if ll != null:
				lats.append(ll.x)
				lons.append(wrapf(ll.y, 0.0, 360.0))
		grid.append(row)
	if lats.is_empty():
		return {}
	var s := 0.0
	for j in ny + 1:
		for i in nx:
			var a = grid[j][i]
			var b = grid[j][i + 1]
			if a != null and b != null:
				var ang := _angle(a, b)
				if ang > 1e-6:
					s = maxf(s, dx / ang)
	if s <= 0.0:
		s = REF_SCALE
	# margins of one and a half grid steps (the limb between the grid points)
	var m := rad_to_deg(1.5 * maxf(dx, dy) / s)
	var north: float = minf(90.0, lats.max() + m)
	var south: float = maxf(-90.0, lats.min() - m)
	for pole in [90.0, -90.0]:
		var p = host.lat_lon_to_screen(pole, 0.0)
		if p != null and p.x >= x0 and p.x <= vp.x and p.y >= 0.0 and p.y <= vp.y:
			if pole > 0:
				north = 90.0
			else:
				south = -90.0
	var lon0 := 0.0
	var dlon := 360.0
	if north < 90.0 and south > -90.0:
		lons.sort()
		var gap: float = 360.0 - lons[-1] + lons[0]
		var after: float = lons[0]
		for i in range(1, lons.size()):
			if lons[i] - lons[i - 1] > gap:
				gap = lons[i] - lons[i - 1]
				after = lons[i]
		var ml := m / maxf(cos(deg_to_rad(maxf(absf(north), absf(south)))), 0.1)
		dlon = 360.0 - gap + 2.0 * ml
		lon0 = wrapf(after - ml, 0.0, 360.0)
		if dlon >= 300.0:
			lon0 = 0.0
			dlon = 360.0
	return {"box": Vector4(lon0, north, dlon, north - south), "scale": s}


func _angle(a: Vector2, b: Vector2) -> float:
	var pa := Vector3(cos(deg_to_rad(a.x)) * cos(deg_to_rad(a.y)), cos(deg_to_rad(a.x)) * sin(deg_to_rad(a.y)), sin(deg_to_rad(a.x)))
	var pb := Vector3(cos(deg_to_rad(b.x)) * cos(deg_to_rad(b.y)), cos(deg_to_rad(b.x)) * sin(deg_to_rad(b.y)), sin(deg_to_rad(b.x)))
	return pa.angle_to(pb)


## The box grown by 15 % of its size on every side, so that small turns keep the window.
func _grow(b: Vector4) -> Vector4:
	var north := minf(90.0, b.y + 0.15 * b.w)
	var south := maxf(-90.0, b.y - b.w - 0.15 * b.w)
	if b.z >= 360.0:
		return Vector4(0.0, north, 360.0, north - south)
	var dlon := b.z * 1.3
	if dlon >= 300.0:
		return Vector4(0.0, north, 360.0, north - south)
	return Vector4(wrapf(b.x - 0.15 * b.z, 0.0, 360.0), north, dlon, north - south)


## Whether box `b` lies inside window `w` (both lon0, north, width, height).
func _inside(b: Vector4, w: Vector4) -> bool:
	if b.y > w.y + 1e-6 or b.y - b.w < w.y - w.w - 1e-6:
		return false
	if w.z >= 360.0:
		return true
	if b.z >= 360.0:
		return false
	var off := wrapf(b.x - w.x, 0.0, 360.0)
	return off + b.z <= w.z + 1e-6
