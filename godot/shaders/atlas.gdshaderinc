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
// Playback between two saved hours (owner, 2026-12-17, ruling 6): the next hour's textures and
// the fraction of the way to it. 0 is the saved hour itself (the code paths of a paused
// picture are then those without playback).
uniform float play_mix = 0.0;
uniform sampler2D field_next : filter_linear, repeat_enable;
uniform sampler2D surface_next : source_color, filter_linear, repeat_enable;
uniform sampler2D clouds_next : filter_linear, repeat_enable;
uniform sampler2D iso_next : filter_linear, repeat_enable;
uniform bool has_particles = false;
// the particle canvas's window: lon0 (°E), northern edge, width and height in degrees
// (explorer/flow_layer.gd)
uniform vec4 part_win = vec4(0.0, 90.0, 360.0, 180.0);
// ocean currents: no particles over the drawn land (the flow's coastal model cells reach
// inland at a close zoom)
uniform bool particles_sea_only = false;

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
// screen): drawn once per hour into a latitude-longitude texture by detail_bake.gdshader
// (explorer.gd `_bake_detail`): cover 0–1, rain mm/day, cloud water kg m⁻² (−1 without),
// cloud brightness (−1 without cloud water). Texel centres at lon = (i + ½) 360 / W − 180.
uniform bool has_detail = false;
// 0 cloud cover 0–1 (planet), 1 cover in %, 2 rain in mm/day (the value maps)
uniform int detail_out = 0;
uniform sampler2D det_tex : filter_linear, repeat_disable;
// playback: the drawing before, faded into det_tex as det_fade goes from 0 to 1 (1: det_tex alone)
uniform sampler2D det_prev : filter_linear, repeat_disable;
uniform float det_fade = 1.0;

vec4 detail_tex(float lat, float lon) {
	vec2 p = vec2(fract((lon + 180.0) / 360.0), (90.0 - lat) / 180.0);
	vec4 d = texture(det_tex, p);
	if (det_fade < 1.0) {
		d = mix(texture(det_prev, p), d, det_fade);
	}
	return d;
}

// The value of a value map at a point: the drawn detail when it is on, else the field
// texture.
float map_value(vec2 uv, float lat, float lon) {
	if (has_detail && detail_out > 0) {
		vec4 d = detail_tex(lat, lon);
		return detail_out == 1 ? 100.0 * d.x : d.y;
	}
	float f = texture(field, vin(uv, textureSize(field, 0))).r;
	if (play_mix > 0.0) {
		f = mix(f, texture(field_next, vin(uv, textureSize(field_next, 0))).r, play_mix);
	}
	return f * value_scale + value_offset;
}

vec3 planet_colour(vec2 uv, float lat, float lon) {
	vec3 base = texture(surface, vin(uv, textureSize(surface, 0))).rgb;
	if (play_mix > 0.0) {
		base = mix(base, texture(surface_next, vin(uv, textureSize(surface_next, 0))).rgb, play_mix);
	}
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
		// whose mean over each model cell is the model's cover, as bright as its drawn cloud
		// water makes it (c τ / (τ + 7.7)) where the run saved cloud water, else by its cover
		float a;
		if (has_detail) {
			vec4 d = detail_tex(lat, lon);
			a = clamp(d.w >= 0.0 ? d.w : d.x, 0.0, 1.0);
		} else {
			float cv = texture(clouds, vin(uv, textureSize(clouds, 0))).r;
			if (play_mix > 0.0) {
				cv = mix(cv, texture(clouds_next, vin(uv, textureSize(clouds_next, 0))).r, play_mix);
			}
			a = clamp(cv * cloud_scale / 100.0, 0.0, 1.0);
		}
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
		if (play_mix > 0.0) {
			pv = mix(pv, texture(iso_next, vin(uv, textureSize(iso_next, 0))).r, play_mix);
		}
		float x = pv / iso_interval;
		float d = abs(x - round(x)) / max(fwidth(x), 1e-6);
		c = mix(c, vec3(0.92), (1.0 - clamp(d, 0.0, 1.0)) * 0.55);
	}
	if (has_particles) {
		vec2 pu = vec2(mod(lon - part_win.x, 360.0) / part_win.z, (part_win.y - lat) / part_win.w);
		if (pu.x <= 1.0 && pu.y >= 0.0 && pu.y <= 1.0) {
			vec4 q = texture(particles, pu);
			if (particles_sea_only) {
				q *= 1.0 - on_land;
			}
			c = c * (1.0 - q.a) + q.rgb;
		}
	}
	return star_marks(c, lat, lon);
}
