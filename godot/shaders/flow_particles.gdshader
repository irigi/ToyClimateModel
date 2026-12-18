// Wind and ocean-drift particles (SPEC.md P9, V1; owner ruling 2026-12-18: soft round dots,
// thin trails that taper and fade, smooth at every zoom). They are simulated on the GPU in a
// canvas that covers a longitude/latitude window `win` (lon0 °E, northern edge, width,
// height in degrees; equirectangular inside it), chosen by explorer/flow_layer.gd so that one
// canvas pixel is about one screen pixel. The `flow` texture (whole planet, x from 0°E,
// y = 0 at 90°N) holds per pixel: u, v [m/s], a colouring value (temperature or SST departure
// from the zonal mean) and a weight (steadiness of a climatological wind; 0 where nothing
// flows). Particles are born uniformly by area inside the window, move with the local flow
// (the speed in degrees per second does not depend on the zoom), fade in and out over their
// life and are drawn premultiplied as a soft dot stretched over the way it moved this frame,
// so the trail is continuous; the trail itself is the canvas faded every frame
// (flow_layer.gd), and the dot's soft edge makes it narrow as it fades.
// Blue = colder than the zonal mean, red = warmer.
shader_type particles;
render_mode disable_velocity;

uniform sampler2D flow : filter_linear, repeat_enable;
// playback between two saved hours (owner, 2026-12-17): the next hour's flow and the fraction
// of the way to it; 0 is the saved hour itself
uniform sampler2D flow_next : filter_linear, repeat_enable;
uniform float flow_mix = 0.0;
uniform vec2 view_size = vec2(1440.0, 720.0);
uniform vec4 win = vec4(0.0, 90.0, 360.0, 180.0);
// pixels per second per m/s at the equator of a 1440-pixel-wide map of the whole planet (the
// geographic speed: 2π/1440 radians per second per m/s times this)
uniform float speed_scale = 2.0;
// the colour saturates at ± value_limit
uniform float value_limit = 6.0;
// the dot's width in screen pixels, the radians of the planet's surface per screen pixel
// (at the middle of the window) and the size of the dot texture in pixels
uniform float dot_px = 2.2;
uniform float px_rad = 0.0044;
uniform float tex_px = 16.0;
// 1: dots round on the planet's surface (the globe); 0: round in the canvas (a flat map,
// where the parallels are stretched as in the canvas)
uniform float surface_round = 1.0;
// the particles' speed on the surface is multiplied by this (flow_layer.gd: slower when the
// globe is zoomed in, given in the caption)
uniform float speed_zoom = 1.0;
// a particle's life [s]: each lives between 0.6 and 1 times this
uniform float life = 4.0;


float rnd(uint s) {
	s = (s ^ 61u) ^ (s >> 16u);
	s *= 9u;
	s = s ^ (s >> 4u);
	s *= 0x27d4eb2du;
	s = s ^ (s >> 15u);
	return float(s) / 4294967295.0;
}

vec3 ramp(float x) {
	x = clamp(x, -1.0, 1.0);
	vec3 mid = vec3(0.93, 0.93, 0.90);
	return x < 0.0 ? mix(mid, vec3(0.30, 0.62, 1.0), -x) : mix(mid, vec3(1.0, 0.42, 0.22), x);
}

bool whole_lon() {
	return win.z >= 359.999;
}

// a place uniform by area inside the window, in canvas pixels
vec2 birth(uint seed) {
	float x = rnd(seed) * view_size.x;
	float n = sin(radians(win.y));
	float s = sin(radians(win.y - win.w));
	float lat = degrees(asin(mix(s, n, rnd(seed ^ 0x9e3779b9u))));
	return vec2(x, (win.y - lat) / win.w * view_size.y);
}

uint seed_of(uint index, uint rs, float gen) {
	return index * 747796405u + rs * 2891336453u + uint(gen) * 2246822519u;
}

float life_of(uint seed) {
	return life * (0.6 + 0.4 * rnd(seed ^ 0x85ebca6bu));
}

void start() {
	uint seed = seed_of(INDEX, RANDOM_SEED, 0.0);
	vec2 p = birth(seed);
	// CUSTOM: x generation (whole part) and the length of a cap of the drawn capsule as a
	// fraction of its length (fraction part ÷ 0.999, see flow_dot.gdshader), y age [s],
	// zw position in canvas pixels
	CUSTOM = vec4(0.0, rnd(seed ^ 0xc2b2ae35u) * life_of(seed), p);
	TRANSFORM = mat4(1.0);
	TRANSFORM[3].xy = p;
	TRANSFORM[0].xy = vec2(0.0);
	TRANSFORM[1].xy = vec2(0.0);
	VELOCITY = vec3(0.0);
	COLOR = vec4(0.0);
}

void process() {
	vec2 pos = CUSTOM.zw;
	CUSTOM.y += DELTA;
	uint seed = seed_of(INDEX, RANDOM_SEED, CUSTOM.x);
	bool gone = pos.y < 0.0 || pos.y > view_size.y
			|| (!whole_lon() && (pos.x < 0.0 || pos.x > view_size.x));
	if (CUSTOM.y > life_of(seed) || gone) {
		// a new life somewhere else: nothing is drawn between the two places
		CUSTOM.x = floor(CUSTOM.x) + 1.0;
		seed = seed_of(INDEX, RANDOM_SEED, CUSTOM.x);
		pos = birth(seed);
		CUSTOM.y = 0.0;
		CUSTOM.zw = pos;
		TRANSFORM[3].xy = pos;
		TRANSFORM[0].xy = vec2(0.0);
		TRANSFORM[1].xy = vec2(0.0);
		COLOR = vec4(0.0);
	} else {
		if (whole_lon()) {
			pos.x = mod(pos.x, view_size.x);
		}
		float lon = win.x + pos.x / view_size.x * win.z;
		float lat = win.y - pos.y / view_size.y * win.w;
		vec2 uv = vec2(fract(lon / 360.0), (90.0 - lat) / 180.0);
		vec4 w = texture(flow, uv);
		if (flow_mix > 0.0) {
			w = mix(w, texture(flow_next, uv), flow_mix);
		}
		float cl = max(cos(radians(lat)), 0.15);
		// surface radians → canvas pixels (x along the parallel)
		vec2 to_px = view_size / radians(win.zw) / vec2(cl, 1.0);
		// the way moved this frame on the surface [rad]: 2π/1440 rad/s per m/s × speed_scale
		vec2 mv_s = vec2(w.x, -w.y) * speed_scale * speed_zoom * 2.0 * PI / 1440.0 * DELTA;
		vec2 mv = mv_s * to_px;
		CUSTOM.zw = pos + mv;
		// the dot, round on the surface or the map (surface_round), is drawn stretched over
		// the way from pos to pos + mv
		float d = dot_px * px_rad;
		vec2 to_dot = view_size / radians(win.zw) / vec2(mix(1.0, cl, surface_round), 1.0);
		vec2 dir_d = normalize(mv * (1.0 / to_dot) + vec2(1e-12, 0.0));
		float len_d = length(mv / to_dot);
		// the quad's axes along and across the way, in canvas pixels per texture pixel; the
		// 2-D particle transform is read row by row (measured: columns turn the quad the
		// other way), hence the transposition
		vec2 ax = dir_d * to_dot * (len_d + d) / tex_px;
		vec2 ay = vec2(-dir_d.y, dir_d.x) * to_dot * d / tex_px;
		TRANSFORM[0].xy = vec2(ax.x, ay.x);
		TRANSFORM[1].xy = vec2(ax.y, ay.y);
		TRANSFORM[3].xy = pos + 0.5 * mv;
		CUSTOM.x = floor(CUSTOM.x) + 0.999 * 0.5 * d / (len_d + d);
		float lf = life_of(seed);
		float a = smoothstep(0.0, 0.4, CUSTOM.y) * smoothstep(lf, lf - 0.8, CUSTOM.y)
				* clamp(w.a, 0.0, 1.0);
		COLOR = vec4(ramp(w.z / value_limit) * a, a);
	}
}
