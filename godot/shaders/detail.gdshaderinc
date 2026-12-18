// Drawn detail (view 4 of docs/plans/fine-detail.md; "Now" only; INVENTED, labelled on
// screen): clouds and rain inside the model cells that keep each cell's total over the cell's
// bent region. The same pattern, bends and cell values as toyclim_core::atlas::detail
// (`Detail::eval_at`); the values come from ClimateArchive.get_detail (explorer.gd
// `_bake_detail`). Used by detail_bake.gdshader, once per hour.
const float DET_DEG = 0.017453292519943295;
uniform sampler2D det0 : filter_nearest, repeat_disable; // d, e, u, v
uniform sampler2D det1 : filter_nearest, repeat_disable; // wet, largest cover, rain k, water k
uniform sampler2D det2 : filter_nearest, repeat_disable; // cover a, b, rain a, b
uniform sampler2D det3 : filter_nearest, repeat_disable; // water a, b, largest rain, bare
uniform sampler2D det_mu : filter_nearest, repeat_disable; // μ of cell centres; of edges
uniform int det_nlat = 2;
uniform int det_nlon = 4;
uniform int det_nwaves = 0;
uniform float det_wave[64]; // fade, back, scale, offset per wave
uniform int det_seed[16];
uniform float det_k[9]; // see toyclim_core::atlas::detail::shader_constants
uniform int det_nbends = 0;
uniform float det_bend[120]; // axis x, y, z, amplitude, wavenumber, phase per bend
uniform bool det_has_water = false;
uniform float det_tau = 150.0; // optical depth per kg m⁻² of cloud water (the run's droplets)
// Invented storms on the pattern (toyclim_core::atlas::detail::storms::swirl_g, the same
// formula): centre x, y, z, sense, rm, r0 (radians), bands, eye, phase per storm.
uniform int det_nswirls = 0;
uniform float det_swirl[144]; // 16 storms (MAX_STORMS in toyclim-godot archive.rs)
const float DET_INFLOW_TAN = 0.36397023426620234; // tan 20°, storms::INFLOW
// the model cell (j · nlon + i) at each texel centre, worked out in f64 on the CPU
// (DetailGrid::cell_map): in f32 a point within ~1e-6 rad of a bent border can fall into the
// neighbouring cell, where the drawing jumps
uniform sampler2D det_cellmap : filter_nearest, repeat_disable;

struct DetLoc {
	int j;
	int i;
	int j0;
	float wj;
	int i0;
	float wi;
	float py;
	float px;
};

// sin and cos of x [rad] to f32 rounding, from + and * only. The built-in ones may be off by
// 1e-4 and more on some GPUs (Intel's), which is 1 km on the ground, and a tenth of a polar cell in μ.
vec2 det_sincos(float x) {
	float q = floor(x * 0.6366197723675814 + 0.5);
	// π/2 in two parts, so that the reduction keeps its digits
	float y = (x - q * 1.5703125) - q * 4.838267948966e-4;
	float z = y * y;
	float s = y + y * z * (-1.6666654611e-1 + z * (8.3321608736e-3 - z * 1.9515295891e-4));
	float c = 1.0 - 0.5 * z + z * z * (4.166664568298827e-2 + z * (-1.388731625493765e-3 + z * 2.443315711809948e-5));
	int k = int(q) & 3;
	vec2 r = (k & 1) == 0 ? vec2(s, c) : vec2(c, s);
	if (k == 1 || k == 2) {
		r.y = -r.y;
	}
	if (k >= 2) {
		r.x = -r.x;
	}
	return r;
}

uint det_hash(ivec3 q, uint seed) {
	uint h = (uint(q.x) * 73856093u) ^ (uint(q.y) * 19349663u) ^ (uint(q.z) * 83492791u)
			^ (seed * 2654435761u);
	h = (h ^ (h >> 15u)) * 739982445u;
	h = (h ^ (h >> 12u)) * 695872825u;
	return h ^ (h >> 15u);
}

float det_noise(vec3 p, uint seed) {
	vec3 fi = floor(p);
	vec3 f = p - fi;
	f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	ivec3 b = ivec3(fi);
	float o = 0.0;
	for (int c = 0; c < 8; c++) {
		ivec3 d = ivec3(c & 1, (c >> 1) & 1, (c >> 2) & 1);
		vec3 w3 = mix(1.0 - f, f, vec3(d));
		o += w3.x * w3.y * w3.z * (float(det_hash(b + d, seed)) / 2147483648.0 - 1.0);
	}
	return o;
}

// g with the invented storms' spiral bands, eyewall and eye drawn in (storms::swirl_g).
float det_swirl_g(float g, vec3 x) {
	for (int k = 0; k < det_nswirls; k++) {
		vec3 c = vec3(det_swirl[9 * k], det_swirl[9 * k + 1], det_swirl[9 * k + 2]);
		float sense = det_swirl[9 * k + 3];
		float rm = max(det_swirl[9 * k + 4], 1e-9);
		float r0 = det_swirl[9 * k + 5];
		float bands = det_swirl[9 * k + 6];
		float eye = det_swirl[9 * k + 7];
		float phase = det_swirl[9 * k + 8];
		float r = atan(length(cross(c, x)), dot(c, x));
		if (r >= 0.8 * r0 || bands <= 0.0) {
			continue;
		}
		float ch = length(c.xy);
		vec2 cs = ch > 0.0 ? c.xy / ch : vec2(1.0, 0.0);
		vec3 e = vec3(-cs.y, cs.x, 0.0);
		vec3 n = vec3(-c.z * cs.x, -c.z * cs.y, ch);
		float th = atan(dot(x, n), dot(x, e));
		float rho = r / rm;
		float arms = cos(2.0 * (th * sense - log(rho + 0.05) / DET_INFLOW_TAN - phase));
		float br = 0.25 * r0;
		float q = (rho - 1.0) / 0.5;
		float q2 = (r - br) / br;
		float q4 = rho / 0.6;
		float shape = 0.9 * eye * exp(-q * q) + 0.55 * arms * exp(-q2 * q2)
				- 2.5 * eye * exp(-(q4 * q4) * (q4 * q4));
		float h = r / (0.5 * r0);
		float kk = bands * exp(-(h * h) * (h * h));
		g = g * (1.0 - 0.65 * kk) + shape * kk;
	}
	return g;
}

float det_pattern(vec3 r, vec3 v) {
	float g = 0.0;
	for (int w = 0; w < 16; w++) {
		if (w >= det_nwaves) {
			break;
		}
		vec3 p = r - v * det_wave[4 * w + 1];
		p = p / length(p) * det_wave[4 * w + 2] + det_wave[4 * w + 3];
		g += det_wave[4 * w] * det_noise(p, uint(det_seed[w]));
	}
	return g;
}

float det_mu_c(int j) {
	return texelFetch(det_mu, ivec2(j, 0), 0).r;
}
float det_mu_e(int j) {
	return texelFetch(det_mu, ivec2(j, 1), 0).r;
}

// DetailGrid::locate, with the cell (j, i) given (from det_cellmap) instead of found: the
// weights and the place within the cell follow from (mu, lon) as there.
DetLoc det_locate(float mu, float lon, int cj, int ci) {
	float dl = 6.283185307179586 / float(det_nlon);
	lon = mod(lon + 0.5 * dl, 6.283185307179586) - 0.5 * dl;
	// first centre not north of mu (the centres run north to south)
	int lo = 0;
	int hi = det_nlat;
	for (int it = 0; it < 12 && lo < hi; it++) {
		int m = (lo + hi) / 2;
		if (det_mu_c(m) > mu) { lo = m + 1; } else { hi = m; }
	}
	int k = lo;
	DetLoc l;
	l.j = cj;
	if (k == 0) {
		l.j0 = 0;
		l.wj = 0.0;
	} else if (k >= det_nlat) {
		l.j0 = det_nlat - 2;
		l.wj = 1.0;
	} else {
		float a = det_mu_c(k - 1);
		l.j0 = k - 1;
		l.wj = (a - mu) / (a - det_mu_c(k));
	}
	l.j0 = min(l.j0, det_nlat - 2);
	float c = lon / dl;
	float f = floor(c);
	float x = (lon + 0.5 * dl) / dl;
	l.i = ci;
	l.i0 = int(mod(f, float(det_nlon)));
	l.wi = c - f;
	float e0 = det_mu_e(l.j);
	float e1 = det_mu_e(l.j + 1);
	l.py = 2.0 * (e0 - mu) / (e0 - e1) - 1.0;
	// the place within the given cell (slightly outside [−1, 1] where f32 alone would have
	// chosen the neighbour), across longitude 0 too
	float xr = x - float(ci);
	if (xr > 0.5 * float(det_nlon)) {
		xr -= float(det_nlon);
	} else if (xr < -0.5 * float(det_nlon)) {
		xr += float(det_nlon);
	}
	l.px = 2.0 * xr - 1.0;
	return l;
}

vec4 det_cell(sampler2D t, int j, int i) {
	return texelFetch(t, ivec2((i % det_nlon + det_nlon) % det_nlon, clamp(j, 0, det_nlat - 1)), 0);
}

// DetailGrid::smooth at the point, all four channels
vec4 det_smooth(sampler2D t, DetLoc l) {
	int j1 = min(l.j0 + 1, det_nlat - 1);
	vec4 up = det_cell(t, l.j0, l.i0) * (1.0 - l.wi) + det_cell(t, l.j0, l.i0 + 1) * l.wi;
	vec4 dn = det_cell(t, j1, l.i0) * (1.0 - l.wi) + det_cell(t, j1, l.i0 + 1) * l.wi;
	return up * (1.0 - l.wj) + dn * l.wj;
}

// DetailGrid::pole_min: the value of smooth_min at a pole, the mean of the whole polar row (all
// its cells meet there) without the cells that have no shape to scale (EMPTY_K, 1e30)
vec4 det_pole(sampler2D t, int j) {
	vec4 s = vec4(0.0);
	vec4 n = vec4(0.0);
	for (int i = 0; i < det_nlon; i++) {
		vec4 v = texelFetch(t, ivec2(i, j), 0);
		vec4 use = vec4(lessThan(v, vec4(1e29)));
		s += min(v, vec4(1e29)) * use;
		n += use;
	}
	return mix(vec4(1e30), s / max(n, vec4(1.0)), vec4(greaterThan(n, vec4(0.0))));
}

// DetailGrid::smooth_min at the point, all four channels
vec4 det_smooth_min(sampler2D t, DetLoc l) {
	int dj = l.py < 0.0 ? -1 : 1;
	int di = l.px < 0.0 ? -1 : 1;
	float wy = abs(l.py);
	float wx = abs(l.px);
	vec4 own = det_cell(t, l.j, l.i);
	int jn = l.j + dj;
	bool beyond = jn < 0 || jn >= det_nlat;
	vec4 pole = beyond ? det_pole(t, l.j) : vec4(0.0);
	vec4 ns = min(own, beyond ? pole : det_cell(t, jn, l.i));
	vec4 ew = min(own, det_cell(t, l.j, l.i + di));
	vec4 corner = min(min(ns, ew), beyond ? pole : det_cell(t, jn, l.i + di));
	return (own * (1.0 - wx) + ew * wx) * (1.0 - wy) + (ns * (1.0 - wx) + corner * wx) * wy;
}

// The point of the straight cells drawn at the planet's point x (DetailGrid::unbend): the
// bends undone in reverse order, each a turn about its axis by −amp sin(k a·x + phase).
vec3 det_unbend(vec3 x) {
	for (int b = 19; b >= 0; b--) {
		if (b >= det_nbends) {
			continue;
		}
		vec3 a = vec3(det_bend[6 * b], det_bend[6 * b + 1], det_bend[6 * b + 2]);
		float d = dot(a, x);
		// the argument reaches ~130 rad: reduced to [0, 2π) first, as some GPUs' sin (Intel's)
		// loses accuracy on large arguments
		float arg = det_bend[6 * b + 4] * d + det_bend[6 * b + 5];
		arg -= 6.283185307179586 * floor(arg / 6.283185307179586);
		float t = -det_bend[6 * b + 3] * det_sincos(arg).x;
		float sh = det_sincos(0.5 * t).x;
		// 1 − cos t as 2 sin²(t/2): t is small, and 1 − cos t would lose its digits in f32
		x = x * (1.0 - 2.0 * sh * sh) + cross(a, x) * det_sincos(t).x + a * d * (2.0 * sh * sh);
	}
	return x;
}

// Cover (0–1), rain (mm/day), cloud water (−1 without) and brightness (−1 without cloud water)
// at (lat, lon) in degrees, drawn in model cell `cell` (j · nlon + i, from det_cellmap).
vec4 detail_at(float lat, float lon, int cell) {
	vec2 scl = det_sincos(lat * DET_DEG);
	float mu = scl.x;
	float lr = lon * DET_DEG;
	// cos φ directly: √(1 − μ²) would magnify the GPU's rounding of μ near the poles (by
	// μ / cos φ, about 100 at 89.5°) and move the point in the noise lattice
	float c0 = scl.y;
	vec2 sco = det_sincos(lr);
	float sl = sco.x;
	float cl = sco.y;
	vec3 r = vec3(c0 * cl, c0 * sl, mu);
	// the place in the straight cells drawn here (its cell from the CPU)
	vec3 y = det_unbend(r);
	DetLoc l = det_locate(clamp(y.z, -1.0, 1.0), atan(y.y, y.x), cell / det_nlon, cell % det_nlon);
	vec4 s0 = det_smooth(det0, l);
	vec3 v = vec3(-s0.z * sl - s0.w * mu * cl, s0.z * cl - s0.w * mu * sl, s0.w * c0);
	float g = det_swirl_g(det_pattern(r, v), r);
	vec4 a = det_cell(det2, l.j, l.i);
	float c = a.x * clamp((g + s0.x) / det_k[0] + 0.5, 0.0, 1.0) + a.y;
	vec4 b = det_cell(det3, l.j, l.i);
	vec4 m = det_smooth_min(det1, l);
	float gate = m.y > 0.0 ? clamp((c / m.y - det_k[5]) / (det_k[6] - det_k[5]), 0.0, 1.0) : 1.0;
	float drizzle = det_k[7] * exp(3.0 * g);
	float edge = clamp((g + s0.x + det_k[1] * (m.x - det_k[2])) / det_k[3] + 0.5, det_k[4], 1.0);
	float bare_w = floor(b.w * 0.5 + 0.25);
	float bare_r = b.w - 2.0 * bare_w;
	float core = ((max(g + s0.y, 0.0) + drizzle) * c + drizzle * bare_r) * edge * gate;
	float rain = a.z * (core * m.z) + a.w;
	float wet = b.z > 0.0 ? rain / b.z : 0.0;
	float f = c * exp(2.0 * g) * (1.0 + (det_k[8] - 1.0) * wet) + det_k[7] * exp(2.0 * g) * bare_w;
	if (!det_has_water) {
		return vec4(c, rain, -1.0, -1.0);
	}
	float w = b.x * (f * m.w) + b.y;
	float tau = det_tau * max(w, 0.0);
	return vec4(c, rain, w, c * tau / (tau + 7.7));
}

