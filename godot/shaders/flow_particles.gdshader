// Wind and ocean-drift particles (SPEC.md P9, V1), simulated on the GPU in an
// equirectangular viewport (x = longitude from 0°E, y = 0 at 90°N; see
// explorer/flow_layer.gd). The `flow` texture holds per pixel: u, v [m/s], a colouring
// value (temperature or SST departure from the zonal mean) and a weight (steadiness of a
// climatological wind; 0 where nothing flows). Particles are born uniformly by area, move
// with the local flow, fade in and out over their life, and are drawn premultiplied:
// blue = colder than the zonal mean, red = warmer.
shader_type particles;

uniform sampler2D flow : filter_linear, repeat_enable;
// playback between two saved hours (owner, 2026-12-17): the next hour's flow and the fraction
// of the way to it; 0 is the saved hour itself
uniform sampler2D flow_next : filter_linear, repeat_enable;
uniform float flow_mix = 0.0;
uniform vec2 view_size = vec2(1440.0, 720.0);
// screen pixels per second per m/s, at the equator
uniform float speed_scale = 2.0;
// the colour saturates at ± value_limit
uniform float value_limit = 6.0;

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

void start() {
	uint seed = NUMBER * 747796405u + RANDOM_SEED * 2891336453u + uint(TIME * 977.0);
	float x = rnd(seed) * view_size.x;
	// uniform by area: sin(lat) uniform in [-1, 1]
	float lat = asin(2.0 * rnd(seed ^ 0x9e3779b9u) - 1.0);
	float y = (0.5 - lat / 3.14159265) * view_size.y;
	TRANSFORM = mat4(1.0);
	TRANSFORM[3].xy = vec2(x, y);
	VELOCITY = vec3(0.0);
	CUSTOM = vec4(0.0);
	COLOR = vec4(0.0);
}

void process() {
	vec2 pos = TRANSFORM[3].xy;
	if (pos.x < 0.0) {
		pos.x += view_size.x;
	} else if (pos.x >= view_size.x) {
		pos.x -= view_size.x;
	}
	TRANSFORM[3].xy = pos;
	CUSTOM.y += DELTA;
	if (pos.y < 1.0 || pos.y > view_size.y - 1.0) {
		ACTIVE = false;
	}
	vec2 uv = pos / view_size;
	vec4 w = texture(flow, uv);
	if (flow_mix > 0.0) {
		w = mix(w, texture(flow_next, uv), flow_mix);
	}
	float lat = 90.0 - uv.y * 180.0;
	float cl = max(cos(radians(lat)), 0.15);
	VELOCITY = vec3(w.x / cl, -w.y, 0.0) * speed_scale;
	float age = clamp(CUSTOM.y / LIFETIME, 0.0, 1.0);
	float a = sin(3.14159265 * age) * clamp(w.a, 0.0, 1.0);
	COLOR = vec4(ramp(w.z / value_limit) * a, a);
}
