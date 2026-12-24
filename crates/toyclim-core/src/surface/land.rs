//! Land water and snow of one cell (SPEC.md §9.4.5), per unit land area.
//!
//! - Bucket (Manabe 1969): capacity W_max = 150 kg m⁻² **[knob]**, evaporation efficiency
//!   β = min(1, W / (0.75 W_max)), runoff (`mrro`) when full; runoff leaves the system. With
//!   prognostic vegetation W_max and β come from the fractions ([`super::vegetation`]).
//! - Snow water equivalent S: snowfall accumulates; the snow-covered fraction
//!   f_snow = S / (S + 15 kg m⁻²) **[knob]** evaporates with β = 1 and sublimates
//!   (L_v + L_f); the surface temperature is held at T_melt while snow remains and the
//!   surplus melts it (melt water into the bucket); S is capped at 5000 kg m⁻², the
//!   excess leaves as (frozen) runoff and its latent energy is reported (`ice_cap_flux`).
//! - The soil column takes the surface solve's heat flux, plus any melt energy left when
//!   the snow is gone. The surface solve caps the melt at the energy the snow can take
//!   (L_f S/Δt_p); snow still left on a skin above T_melt after the step (fallen during it)
//!   melts with the heat of the top soil layer.

use super::Surface;

/// Per land area: runoff \[kg m⁻² s⁻¹\], cap energy \[W m⁻²\].
#[derive(Debug, Clone, Copy, Default)]
pub struct LandResult {
    pub runoff: f64,
    pub ice_cap: f64,
}

/// Advance the land of point p over `dt` with the surface solve's heat flux into the soil
/// `ground`, evaporation `evap`, melt `melt` and the rain and snow falling on it. `shares`: the
/// parts of the evaporation from the snow and from the top store of drying bare soil, as the
/// surface solve found them (read only with [`super::drying_layer`]).
#[allow(clippy::too_many_arguments)]
pub fn step(
    s: &mut Surface,
    p: usize,
    ground: f64,
    evap: f64,
    melt: f64,
    shares: [f64; 2],
    rain: f64,
    snow: f64,
    dt: f64,
) -> LandResult {
    let (fs, beta) = s.land_cover(p);
    let capacity = s.bucket_capacity(p);
    let pr = &s.params;
    let lf = pr.lf;
    let beff = fs + (1.0 - fs) * beta;
    let share = if s.drying.is_some() {
        shares[0]
    } else if beff > 0.0 {
        fs / beff
    } else {
        0.0
    };
    let mut sn = s.snow[p] + snow * dt;
    let mut w = s.bucket[p] + rain * dt;
    let mut f_soil = ground;
    let e = evap * dt;
    // rain, melt and dew (for the top store of drying bare soil)
    let mut inflow = rain * dt;
    if e >= 0.0 {
        let es = share * e;
        let take = es.min(sn);
        sn -= take;
        // sublimation charged with L_f but taken from the bucket: return L_f to the soil
        let deficit = es - take;
        f_soil += lf * deficit / dt;
        w -= e - es + deficit;
    } else {
        // dew and frost
        let ds = share * -e;
        sn += ds;
        w += -e - ds;
        inflow += -e - ds;
    }
    if melt > 0.0 && lf > 0.0 {
        let em = melt * dt;
        let ms = sn.min(em / lf);
        sn -= ms;
        w += ms;
        inflow += ms;
        f_soil += (em - ms * lf) / dt;
    } else {
        f_soil += melt;
    }
    let mut t = s.soil_t[p];
    pr.soil.step(&mut t, dt, f_soil);
    // snow left on a skin above T_melt (fallen during the step after the surface solve
    // capped the melt at the snow it saw) melts with the heat of the top soil layer
    if lf > 0.0 && sn > 0.0 && t[0] > pr.t_melt {
        let m = sn.min(pr.soil.c[0] * (t[0] - pr.t_melt) / lf);
        sn -= m;
        w += m;
        inflow += m;
        t[0] -= m * lf / pr.soil.c[0];
    }
    if let Some(d) = &mut s.drying {
        d.advance(p, shares[1] * e.max(0.0), inflow, w.min(capacity));
    }
    let mut r = 0.0;
    // with vegetation the capacity follows the fractions: water above a capacity that shrank
    // since the last step leaves here as runoff too
    if w > capacity {
        r += w - capacity;
        w = capacity;
    }
    let mut cap = 0.0;
    if sn > pr.snow_cap {
        let ex = sn - pr.snow_cap;
        r += ex;
        cap += lf * ex / dt;
        sn = pr.snow_cap;
    }
    s.soil_t[p] = t;
    s.bucket[p] = w;
    s.snow[p] = sn;
    LandResult {
        runoff: r / dt,
        ice_cap: cap,
    }
}
