extends Node
## Particle layer of the explorer (SPEC.md P9, V1): GPU particles moving with a flow field
## in an equirectangular SubViewport whose texture the atlas shaders draw on top of the map
## (`particles`, premultiplied). Trails come from multiplying the previous frame by
## `keep` before the particles are drawn.

const W := 1440
const H := 720

var viewport: SubViewport
var particles: GPUParticles2D
var fade: ColorRect
var mat: ShaderMaterial
var flow_tex: ImageTexture


func _ready() -> void:
	viewport = SubViewport.new()
	viewport.size = Vector2i(W, H)
	viewport.transparent_bg = true
	viewport.disable_3d = true
	viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	viewport.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
	add_child(viewport)
	fade = ColorRect.new()
	fade.size = Vector2(W, H)
	var fm := ShaderMaterial.new()
	fm.shader = Shader.new()
	fm.shader.code = "shader_type canvas_item;\nrender_mode blend_mul;\nuniform float keep = 0.93;\nvoid fragment() { COLOR = vec4(keep); }\n"
	fade.material = fm
	viewport.add_child(fade)
	particles = GPUParticles2D.new()
	mat = ShaderMaterial.new()
	mat.shader = load("res://shaders/flow_particles.gdshader")
	mat.set_shader_parameter("view_size", Vector2(W, H))
	particles.process_material = mat
	particles.amount = 7000
	particles.lifetime = 3.0
	particles.preprocess = 3.0
	particles.visibility_rect = Rect2(-W, -H, 3 * W, 3 * H)
	var dot := Image.create(2, 2, false, Image.FORMAT_RGBA8)
	dot.fill(Color.WHITE)
	particles.texture = ImageTexture.create_from_image(dot)
	var pm := CanvasItemMaterial.new()
	pm.blend_mode = CanvasItemMaterial.BLEND_MODE_PREMULT_ALPHA
	particles.material = pm
	particles.emitting = false
	viewport.add_child(particles)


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
		viewport.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
		particles.restart()
	particles.emitting = true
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
