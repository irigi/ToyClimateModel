// Explorer rendering shared by the globe and the flat map (SPEC.md P9, V0).
//
// Every texture is equirectangular: u = longitude / 360° from 0°E, v = 0 at 90°N. The
// including shader computes (lat, lon) in degrees for its fragment and calls atlas_colour().
//
// Styles: 0 continuous colormap; 1 classed (edges + colours, isolines at the edges);
// 2 categorical (value = class index, borders between classes, ocean masked);
// 3 relief (hypsometric classes of the elevation texture); 4 live planet; 5 flow base (a
// dark, muted map under wind or ocean-drift particles, V1).
// Overlays (any style but 4): isobars of `iso_field` every `iso_interval`; the particle
// layer (premultiplied RGBA, equirectangular, see explorer/flow_layer.gd).

uniform int style = 1;
uniform sampler2D field : filter_linear, repeat_enable;
uniform sampler2D field_nearest : filter_nearest, repeat_enable;
uniform sampler2D colormap : filter_linear, repeat_disable;
// live snapshots arrive in model units: v = raw · value_scale + value_offset
uniform float value_scale = 1.0;
uniform float value_offset = 0.0;
uniform float vmin = 0.0;
uniform float vmax = 1.0;
uniform int n_edges = 0;
uniform float edges[32];
uniform vec4 colors[33];
uniform float isoline_strength = 0.35;
uniform bool bold_line_on = false;
uniform float bold_value = 0.0;
// categorical maps are drawn on land only; ocean gets this colour
uniform vec4 ocean_colour : source_color = vec4(0.80, 0.86, 0.90, 1.0);
uniform bool land_only = false;

uniform sampler2D relief : filter_linear, repeat_enable;
uniform sampler2D land : filter_linear, repeat_enable;
uniform bool has_relief = false;
uniform float relief_exaggeration = 30.0;
uniform float hillshade_strength = 0.55;
uniform float coast_strength = 0.6;
uniform float grid_strength = 0.18;
uniform float planet_radius = 6.371e6;

// live planet
uniform sampler2D surface : source_color, filter_linear, repeat_enable;
uniform sampler2D clouds : filter_linear, repeat_enable;
uniform bool has_clouds = false;
uniform float cloud_scale = 1.0; // clouds texture · cloud_scale = cover in %
// 0 atlas light (north-west, no night); 1 the model's sun with day and night;
// 2 noon everywhere (a climatological month or season: daylight follows the season,
// polar night is dark, no time of day)
uniform int sun_mode = 0;
uniform float sun_declination = 0.0; // degrees
uniform float sun_lon = 0.0;         // substellar longitude, degrees
// tidally locked planets: the day-night line (star on the horizon) and a ring at the
// substellar point (star overhead), degrees
uniform bool star_on = false;
uniform float star_lat = 0.0;
uniform float star_lon = 0.0;

// V1 overlays
uniform sampler2D iso_field : filter_linear, repeat_enable;
uniform bool has_iso = false;
uniform float iso_interval = 4.0;
uniform sampler2D particles : filter_linear, repeat_enable;
uniform bool has_particles = false;

const float DEG = 0.017453292519943295;

vec2 tex_uv(float lat, float lon) {
	return vec2(fract(lon / 360.0), clamp((90.0 - lat) / 180.0, 0.0, 1.0));
}

// Textures repeat (for longitude); keep the latitude half a texel inside so the polar
// rows do not blend with the opposite pole.
vec2 vin(vec2 uv, ivec2 size) {
	float h = 0.5 / float(size.y);
	return vec2(uv.x, clamp(uv.y, h, 1.0 - h));
}

// Elevation gradient [m per m] towards east and north.
vec2 relief_gradient(vec2 uv, float lat) {
	vec2 px = 1.0 / vec2(textureSize(relief, 0));
	float ze = texture(relief, vin(uv + vec2(px.x, 0.0), textureSize(relief, 0))).r;
	float zw = texture(relief, vin(uv - vec2(px.x, 0.0), textureSize(relief, 0))).r;
	float zn = texture(relief, vin(uv - vec2(0.0, px.y), textureSize(relief, 0))).r;
	float zs = texture(relief, vin(uv + vec2(0.0, px.y), textureSize(relief, 0))).r;
	float dx = 2.0 * px.x * 6.283185307 * planet_radius * max(cos(lat * DEG), 0.05);
	float dy = 2.0 * px.y * 3.141592654 * planet_radius;
	// the ocean floor is not shaded
	return vec2(max(ze, 0.0) - max(zw, 0.0), max(zn, 0.0) - max(zs, 0.0)) / vec2(dx, dy);
}

// Classic atlas hillshade: light from the north-west, 45° above the horizon.
float hillshade(vec2 uv, float lat) {
	if (!has_relief) {
		return 1.0;
	}
	vec2 g = relief_gradient(uv, lat) * relief_exaggeration;
	vec3 n = normalize(vec3(-g.x, -g.y, 1.0));
	vec3 l = normalize(vec3(-1.0, 1.0, 1.4142));
	float flat_l = l.z;
	float s = clamp(dot(n, l) / flat_l, 0.0, 2.0);
	return mix(1.0, s, hillshade_strength);
}

// Isoline where the class coordinate crosses an edge (an integer 1 .. n_edges).
float edge_line(float x, float strength) {
	float k = round(x);
	if (k < 1.0 || k > float(n_edges)) {
		return 0.0;
	}
	float d = abs(x - k) / max(fwidth(x), 1e-6);
	return (1.0 - clamp(d, 0.0, 1.0)) * strength;
}

float graticule(float lat, float lon) {
	vec2 deg = vec2(lon, lat);
	vec2 dist = abs(mod(deg + 15.0, 30.0) - 15.0) / max(fwidth(deg), vec2(1e-6));
	return (1.0 - clamp(min(dist.x, dist.y), 0.0, 1.0)) * grid_strength;
}

float coastline(vec2 uv) {
	if (!has_relief) {
		return 0.0;
	}
	float f = texture(land, vin(uv, textureSize(land, 0))).r - 0.5;
	float d = abs(f) / max(fwidth(f), 1e-6);
	return (1.0 - clamp(d, 0.0, 1.0)) * coast_strength;
}

// Class index (0 .. n_edges) of a value and a continuous class coordinate for isolines.
// Below the first and above the last edge the coordinate continues with the width of
// the nearest class, so that it varies smoothly and isolines stay at the edges.
float class_coord(float v) {
	if (n_edges == 0) {
		return 0.0;
	}
	if (n_edges == 1) {
		return v < edges[0] ? 0.5 : 1.5;
	}
	if (v < edges[0]) {
		return max(1.0 + (v - edges[0]) / max(edges[1] - edges[0], 1e-12), 0.0);
	}
	for (int i = 0; i < n_edges - 1; i++) {
		if (v < edges[i + 1]) {
			return float(i + 1) + (v - edges[i]) / max(edges[i + 1] - edges[i], 1e-12);
		}
	}
	float w = max(edges[n_edges - 1] - edges[n_edges - 2], 1e-12);
	return min(float(n_edges) + (v - edges[n_edges - 1]) / w, float(n_edges) + 0.999);
}

vec3 classed(float v, out float coord) {
	coord = class_coord(v);
	int k = clamp(int(floor(coord)), 0, n_edges);
	return colors[k].rgb;
}

// ---------------------------------------------------------------------------------------
// Drawn detail (view 4 of docs/plans/fine-detail.md; "Now" only; INVENTED, labelled on
// screen): clouds and rain inside the model cells that keep each cell's mean. The same
// pattern and cell values as toyclim_core::atlas::detail (`Detail::eval_at`), evaluated per
// pixel; the values come from ClimateArchive.get_detail (explorer.gd `_upload_detail`).
uniform bool has_detail = false;
// 0 cloud cover 0–1 (planet), 1 cover in %, 2 rain in mm/day (the value maps)
uniform int detail_out = 0;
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

DetLoc det_locate(float mu, float lon) {
	float dl = 6.283185307179586 / float(det_nlon);
	lon = mod(lon + 0.5 * dl, 6.283185307179586) - 0.5 * dl;
	// first centre not north of mu, first edge south of mu (both run north to south)
	int lo = 0;
	int hi = det_nlat;
	for (int it = 0; it < 12 && lo < hi; it++) {
		int m = (lo + hi) / 2;
		if (det_mu_c(m) > mu) { lo = m + 1; } else { hi = m; }
	}
	int k = lo;
	lo = 0;
	hi = det_nlat + 1;
	for (int it = 0; it < 12 && lo < hi; it++) {
		int m = (lo + hi) / 2;
		if (det_mu_e(m) >= mu) { lo = m + 1; } else { hi = m; }
	}
	DetLoc l;
	l.j = clamp(lo - 1, 0, det_nlat - 1);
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
	l.i = int(mod(floor(x), float(det_nlon)));
	l.i0 = int(mod(f, float(det_nlon)));
	l.wi = c - f;
	float e0 = det_mu_e(l.j);
	float e1 = det_mu_e(l.j + 1);
	l.py = 2.0 * (e0 - mu) / (e0 - e1) - 1.0;
	l.px = 2.0 * (x - floor(x)) - 1.0;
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

// DetailGrid::smooth_min at the point, all four channels
vec4 det_smooth_min(sampler2D t, DetLoc l) {
	int dj = l.py < 0.0 ? -1 : 1;
	int di = l.px < 0.0 ? -1 : 1;
	float wy = abs(l.py);
	float wx = abs(l.px);
	vec4 own = det_cell(t, l.j, l.i);
	vec4 ns = min(own, det_cell(t, l.j + dj, l.i));
	vec4 ew = min(own, det_cell(t, l.j, l.i + di));
	vec4 corner = min(min(ns, ew), det_cell(t, l.j + dj, l.i + di));
	return (own * (1.0 - wx) + ew * wx) * (1.0 - wy) + (ns * (1.0 - wx) + corner * wx) * wy;
}

// Cover (0–1), rain (mm/day) and cloud water at (lat, lon) in degrees; with `full` false only
// the cover (the planet view needs no more).
vec3 detail_at(float lat, float lon, bool full) {
	float mu = sin(lat * DEG);
	float lr = lon * DEG;
	DetLoc l = det_locate(mu, lr);
	vec4 s0 = det_smooth(det0, l);
	// cos φ directly: √(1 − μ²) would magnify the GPU's rounding of μ near the poles (by
	// μ / cos φ, about 100 at 89.5°) and move the point in the noise lattice
	float c0 = cos(lat * DEG);
	float sl = sin(lr);
	float cl = cos(lr);
	vec3 r = vec3(c0 * cl, c0 * sl, mu);
	vec3 v = vec3(-s0.z * sl - s0.w * mu * cl, s0.z * cl - s0.w * mu * sl, s0.w * c0);
	float g = det_pattern(r, v);
	vec4 a = det_cell(det2, l.j, l.i);
	float c = a.x * clamp((g + s0.x) / det_k[0] + 0.5, 0.0, 1.0) + a.y;
	if (!full) {
		return vec3(c, 0.0, 0.0);
	}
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
	return vec3(c, rain, b.x * (f * m.w) + b.y);
}

// The value of a value map at a point: the drawn detail when it is on, else the field
// texture.
float map_value(vec2 uv, float lat, float lon) {
	if (has_detail && detail_out > 0) {
		vec3 d = detail_at(lat, lon, detail_out == 2);
		return detail_out == 1 ? 100.0 * d.x : d.y;
	}
	return texture(field, vin(uv, textureSize(field, 0))).r * value_scale + value_offset;
}

vec3 planet_colour(vec2 uv, float lat, float lon) {
	vec3 base = texture(surface, vin(uv, textureSize(surface, 0))).rgb;
	vec3 sun_local;
	float cosz;
	bool real_sun = sun_mode != 0;
	if (real_sun) {
		float d = sun_declination * DEG;
		float h = sun_mode == 2 ? 0.0 : (sun_lon - lon) * DEG;
		float phi = lat * DEG;
		// sun direction in the local (east, north, up) frame
		sun_local = vec3(cos(d) * sin(h),
				cos(phi) * sin(d) - sin(phi) * cos(d) * cos(h),
				sin(phi) * sin(d) + cos(phi) * cos(d) * cos(h));
	} else {
		sun_local = normalize(vec3(-1.0, 1.0, 1.4142));
	}
	cosz = sun_local.z;
	vec3 n = vec3(0.0, 0.0, 1.0);
	if (has_relief) {
		vec2 g = relief_gradient(uv, lat) * relief_exaggeration;
		n = normalize(vec3(-g.x, -g.y, 1.0));
	}
	float day = smoothstep(-0.08, 0.06, cosz);
	float lambert = max(dot(n, sun_local), 0.0);
	float light = real_sun ? (0.15 + 0.85 * lambert) * day : clamp(lambert / sun_local.z, 0.0, 1.6);
	vec3 col = base * light;
	if (has_detail || has_clouds) {
		// the model's cover, smooth; or, at "Now" with drawn detail, the invented detail
		// whose mean over each model cell is the model's cover
		float a = has_detail
				? clamp(detail_at(lat, lon, false).x, 0.0, 1.0)
				: clamp(texture(clouds, vin(uv, textureSize(clouds, 0))).r * cloud_scale / 100.0, 0.0, 1.0);
		float cl = real_sun ? (0.2 + 0.8 * max(cosz, 0.0)) * day : 1.0;
		col = mix(col, vec3(0.97) * cl, a);
	}
	if (real_sun) {
		col += vec3(0.010, 0.014, 0.030) * (1.0 - day); // faint night side
	}
	return col;
}

// The day-night line and the substellar ring over colour `c` (star_on only).
vec3 star_marks(vec3 c, float lat, float lon) {
	if (!star_on) {
		return c;
	}
	float p = lat * DEG, l = lon * DEG, p0 = star_lat * DEG, l0 = star_lon * DEG;
	float cz = sin(p) * sin(p0) + cos(p) * cos(p0) * cos(l - l0);
	float line = 1.0 - clamp(abs(cz) / max(fwidth(cz), 1e-6) * 0.6, 0.0, 1.0);
	vec3 gold = vec3(1.0, 0.82, 0.25);
	c = mix(c, vec3(0.05), line * 0.5);
	c = mix(c, gold, line * 0.9 * step(0.5, fract((lat + lon) / 6.0)));
	// ring of 4 degrees radius
	float a = acos(clamp(cz, -1.0, 1.0)) / DEG;
	float ring = 1.0 - clamp(abs(a - 4.0) / max(fwidth(a), 1e-6) * 0.5, 0.0, 1.0);
	float dot_ = 1.0 - smoothstep(0.6, 1.2, a);
	c = mix(c, vec3(0.05), max(ring, dot_) * 0.4);
	return mix(c, gold, max(ring, dot_));
}

vec3 atlas_colour(float lat, float lon) {
	vec2 uv = tex_uv(lat, lon);
	vec3 c;
	float iso = 0.0;
	if (style == 6 || style == 7) {
		// check of the drawn detail (viewer --detail-check), no overlays: 6 the cover as
		// grey; 7 the rain, 0–2 mm/day as grey
		vec3 d = has_detail ? detail_at(lat, lon, style == 7) : vec3(0.0);
		return vec3(style == 6 ? clamp(d.x, 0.0, 1.0) : clamp(d.y / 2.0, 0.0, 1.0));
	}
	if (style == 4) {
		c = planet_colour(uv, lat, lon);
		return star_marks(mix(c, vec3(1.0), graticule(lat, lon) * 0.3), lat, lon);
	}
	if (style == 3) {
		float coord;
		c = classed(texture(relief, vin(uv, textureSize(relief, 0))).r, coord);
		iso = edge_line(coord, isoline_strength * 0.5);
	} else if (style == 5) {
		float z = has_relief ? texture(relief, vin(uv, textureSize(relief, 0))).r : -4000.0;
		float lnd = has_relief ? texture(land, vin(uv, textureSize(land, 0))).r : 0.0;
		vec3 sea = mix(vec3(0.13, 0.17, 0.24), vec3(0.08, 0.10, 0.16), clamp(-z / 5000.0, 0.0, 1.0));
		vec3 ground = mix(vec3(0.26, 0.26, 0.24), vec3(0.42, 0.40, 0.37), clamp(z / 4000.0, 0.0, 1.0));
		c = mix(sea, ground, smoothstep(0.3, 0.7, lnd));
	} else if (style == 2) {
		float k = texture(field_nearest, vin(uv, textureSize(field_nearest, 0))).r;
		c = colors[clamp(int(round(k)), 0, 32)].rgb;
		float border = fwidth(k) > 0.01 ? 0.35 : 0.0;
		iso = border;
		if (land_only && has_relief && texture(land, vin(uv, textureSize(land, 0))).r < 0.5) {
			c = ocean_colour.rgb;
			iso = 0.0;
		}
	} else if (style == 1) {
		float v = map_value(uv, lat, lon);
		float coord;
		c = classed(v, coord);
		iso = edge_line(coord, isoline_strength);
		if (bold_line_on) {
			float d = abs(v - bold_value) / max(fwidth(v), 1e-6);
			iso = max(iso, (1.0 - clamp(d * 0.5, 0.0, 1.0)) * 0.9);
		}
	} else {
		float v = map_value(uv, lat, lon);
		float t = clamp((v - vmin) / max(vmax - vmin, 1e-30), 0.0, 1.0);
		c = texture(colormap, vec2(t, 0.5)).rgb;
	}
	float on_land = has_relief ? smoothstep(0.3, 0.7, texture(land, vin(uv, textureSize(land, 0))).r) : 0.0;
	c *= mix(1.0, hillshade(uv, lat), on_land);
	c = mix(c, vec3(0.12), iso);
	c = mix(c, vec3(0.05), coastline(uv));
	c = mix(c, style == 5 ? vec3(0.4) : vec3(0.0), graticule(lat, lon));
	// isobars: not over high ground (sea-level pressure is an extrapolation there) nor
	// near the poles
	float ground = has_relief ? texture(relief, vin(uv, textureSize(relief, 0))).r : 0.0;
	if (has_iso && ground < 1500.0 && abs(lat) < 80.0) {
		vec2 iu = vin(uv, textureSize(iso_field, 0));
		float pv = texture(iso_field, iu).r;
		float x = pv / iso_interval;
		float d = abs(x - round(x)) / max(fwidth(x), 1e-6);
		c = mix(c, vec3(0.92), (1.0 - clamp(d, 0.0, 1.0)) * 0.55);
	}
	if (has_particles) {
		vec4 q = texture(particles, uv);
		c = c * (1.0 - q.a) + q.rgb;
	}
	return star_marks(c, lat, lon);
}
