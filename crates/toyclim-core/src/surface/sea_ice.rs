//! Slab ocean and zero-layer sea ice of one cell (SPEC.md §9.4.5), per unit ocean area.
//!
//! State: mixed-layer temperature T_ml (shared by open water and the water under the ice),
//! mean ice thickness h (concentration sic = min(1, h/h₀), floes h/sic ≥ h₀ thick), snow on
//! the ice S (per ocean area), ice surface temperature.
//!
//! Over a step Δt:
//! 1. open water: the mixed layer gains the surface solve's net flux and the q-flux; rain
//!    and snow falling into it join the ocean reservoir, snow melting with ocean heat;
//! 2. ice: snow accumulates; sublimation takes snow first, then ice; surface melt (the
//!    surplus above T_melt) melts snow first, then ice; the conductive flux at the base
//!    grows ice (ρ_i L_f dh/dt = −G) or melts it; rain on the ice runs into the ocean;
//! 3. the mixed layer freezes new ice when it would cool below T_f (the energy deficit
//!    grows ice, T_ml = T_f) and melts ice from below with any heat above T_f;
//! 4. caps: ice thickness ≤ 50 m, snow on ice ≤ 5000 kg m⁻²; frozen mass above a cap is
//!    discarded and its latent energy reported (`ice_cap_flux`).
//!
//! Melted snow, sublimated ice and dumped snow are exchanges with the ocean reservoir
//! (`uptake`). Ice is ocean water: freezing and melting change neither.

use super::Surface;

/// Results of the surface solve for the ice tile (per ice area).
#[derive(Debug, Clone, Copy)]
pub struct IceFluxes {
    /// T_s⁺ − T_s \[K\].
    pub dts: f64,
    /// Conductive flux into the ice (to the base) \[W m⁻²\].
    pub ground: f64,
    /// Sublimation \[kg m⁻² s⁻¹\] and surface melt \[W m⁻²\].
    pub evap: f64,
    pub melt: f64,
}

/// Fluxes of one ocean cell over a step.
#[derive(Debug, Clone, Copy)]
pub struct OceanFluxes {
    /// Open water: (net flux into the water \[W m⁻²\], evaporation \[kg m⁻² s⁻¹\]).
    pub open: Option<(f64, f64)>,
    pub ice: Option<IceFluxes>,
    /// Rain and snow \[kg m⁻² s⁻¹\], q-flux \[W m⁻²\].
    pub rain: f64,
    pub snow: f64,
    pub qflux: f64,
}

/// Per ocean area: water into the ocean reservoir \[kg m⁻² s⁻¹\], cap energy \[W m⁻²\].
#[derive(Debug, Clone, Copy, Default)]
pub struct OceanResult {
    pub uptake: f64,
    pub ice_cap: f64,
}

pub fn step(s: &mut Surface, p: usize, o: &OceanFluxes, frac: f64, dt: f64) -> OceanResult {
    let pr = &s.params;
    let (lf, rho, c, tf) = (pr.lf, pr.rho_ice, pr.ocean_c, pr.t_freeze_sea);
    let (h_max, snow_cap, h0) = (pr.ice_h_max, pr.snow_cap, pr.ice_h0);
    let a = s.sic(p);
    let w = 1.0 - a;
    let presc_snow_cap = s.prescribed.as_ref().map_or(0.0, |x| x.snow_cap);
    if pr.fixed && presc_snow_cap > 0.0 {
        return prescribed_with_snow(s, p, o, frac, dt, presc_snow_cap);
    }
    if pr.fixed {
        // the ocean takes any flux; prescribed ice (super::prescribed) is part of it:
        // its skin temperature moves, snow and sublimation exchange with the reservoir
        let e = w * o.open.map_or(0.0, |x| x.1);
        let mut up = o.rain + o.snow - e;
        if a > 0.0 {
            let fx = o.ice.expect("ice fluxes for an ice-covered cell");
            up -= a * fx.evap;
            s.ice_ts[p] = (s.ice_ts[p] + frac * fx.dts).min(pr.t_melt);
        }
        return OceanResult {
            uptake: up,
            ice_cap: 0.0,
        };
    }
    let mut up = 0.0;
    let mut de = dt * o.qflux; // energy into the mixed layer [J m⁻²]
    if let Some((g, e)) = o.open {
        de += dt * w * (g - o.snow * lf);
        up += w * (o.rain + o.snow - e);
    }
    let (mut h, mut sn) = (s.ice_h[p], s.ice_snow[p]);
    if a > 0.0 {
        let fx = o.ice.expect("ice fluxes for an ice-covered cell");
        up += a * o.rain;
        sn += a * o.snow * dt;
        let subl = a * fx.evap * dt;
        if subl >= 0.0 {
            let take = subl.min(sn);
            sn -= take;
            let rest = subl - take;
            h -= rest / rho;
            up -= rest / dt;
        } else {
            sn -= subl; // frost
        }
        let mut em = a * fx.melt * dt;
        if lf > 0.0 {
            let ms = sn.min(em / lf);
            sn -= ms;
            up += ms / dt;
            em -= ms * lf;
            h -= em / (rho * lf);
            h -= a * fx.ground * dt / (rho * lf);
            if h < 0.0 {
                de += -h * rho * lf;
                h = 0.0;
            }
        }
        s.ice_ts[p] = (s.ice_ts[p] + frac * fx.dts).min(pr.t_melt);
    }
    let mut t = s.t_ml[p] + de / c;
    if lf > 0.0 && pr.sea_ice {
        if t < tf {
            if h <= 0.0 {
                s.ice_ts[p] = tf;
            }
            h += c * (tf - t) / (rho * lf);
            t = tf;
        } else if h > 0.0 {
            let avail = c * (t - tf);
            let need = rho * lf * h;
            if avail >= need {
                t -= need / c;
                h = 0.0;
            } else {
                h -= avail / (rho * lf);
                t = tf;
            }
        }
        if h <= 0.0 && sn > 0.0 {
            // snow without ice falls into the ocean and melts with ocean heat
            t -= lf * sn / c;
            up += sn / dt;
            sn = 0.0;
        }
    }
    let mut cap = 0.0;
    if h > h_max {
        cap += rho * lf * (h - h_max) / dt;
        h = h_max;
    }
    let sn_max = snow_cap * (h / h0).min(1.0);
    if sn > sn_max {
        let ex = sn - sn_max;
        cap += lf * ex / dt;
        up += ex / dt;
        sn = sn_max;
    }
    s.t_ml[p] = t;
    s.ice_h[p] = h;
    s.ice_snow[p] = sn;
    OceanResult {
        uptake: up,
        ice_cap: cap,
    }
}

/// Prescribed ice with snow on it (the CAM 3.0 rule, [`super::prescribed::PrescribedOcean::
/// snow_cap`]), per ocean area. Snowfall on the ice accumulates; rain on it runs into the
/// ocean; sublimation takes snow first, then the (prescribed, unchanged) ice from the ocean
/// reservoir; frost adds to the snow; surface melt energy melts snow first (meltwater to the
/// ocean), the rest goes to the prescribed ocean as without snow; snow above `cap` per ice
/// area and the snow of ice that the prescribed concentration removed go to the ocean. The
/// snow insulates the ice and brightens it through the tile ([`super::Surface::tiles_at`]).
/// Water is conserved: Δ(snow) + uptake Δt = (rain + snow − evaporation) Δt + released.
fn prescribed_with_snow(
    s: &mut Surface,
    p: usize,
    o: &OceanFluxes,
    frac: f64,
    dt: f64,
    cap: f64,
) -> OceanResult {
    let pr = &s.params;
    let a = s.sic(p);
    let w = 1.0 - a;
    let lf = pr.lf;
    let e = w * o.open.map_or(0.0, |x| x.1);
    let mut up = o.rain + w * o.snow - e + s.ice_snow_released[p] / dt;
    s.ice_snow_released[p] = 0.0;
    let mut sn = s.ice_snow[p];
    if a > 0.0 {
        let fx = o.ice.expect("ice fluxes for an ice-covered cell");
        sn += a * o.snow * dt;
        let subl = a * fx.evap * dt;
        if subl >= 0.0 {
            let take = subl.min(sn);
            sn -= take;
            up -= (subl - take) / dt;
        } else {
            sn -= subl; // frost
        }
        if lf > 0.0 {
            let ms = sn.min(a * fx.melt * dt / lf);
            sn -= ms;
            up += ms / dt;
        }
        let sn_max = a * cap;
        if sn > sn_max {
            up += (sn - sn_max) / dt;
            sn = sn_max;
        }
        s.ice_ts[p] = (s.ice_ts[p] + frac * fx.dts).min(pr.t_melt);
    } else {
        up += sn / dt;
        sn = 0.0;
    }
    s.ice_snow[p] = sn;
    OceanResult {
        uptake: up,
        ice_cap: 0.0,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::surface::prescribed::PrescribedOcean;
    use crate::surface::{SurfaceParams, TileKind};

    /// One ocean point with prescribed ice: concentration 0.9 in month 0 down to 0 in
    /// month 6 and back (a 360 s year), SST 271.35 K; `cap` = snow cap per ice area.
    fn surface(cap: f64) -> Surface {
        let params = SurfaceParams {
            fixed: true,
            ..Default::default()
        };
        let mut s = Surface::aquaplanet(params, vec![271.35]);
        let sic: Vec<f64> = (0..12)
            .map(|m| 0.9 * (1.0 - (m.min(12 - m) as f64) / 6.0))
            .collect();
        let mut o =
            PrescribedOcean::new(&[271.35; 12], Some(&sic), &[1.2], [2.0, 1.0], 360.0).unwrap();
        o.snow_cap = cap;
        s.set_prescribed(o);
        s
    }

    fn fluxes(k: usize, a: f64) -> OceanFluxes {
        // snowfall, rain, open-water evaporation, sublimation (frost every 7th step) and
        // melt (every 5th step of steps 600-699) that vary from step to step
        let x = k as f64;
        OceanFluxes {
            open: (a < 1.0).then_some((10.0, 2e-5 * (1.0 + (0.3 * x).sin()))),
            ice: (a > 0.0).then_some(IceFluxes {
                dts: 0.1 * (0.7 * x).cos(),
                ground: 5.0,
                evap: if k.is_multiple_of(7) { -1e-5 } else { 1.5e-5 },
                melt: if k.is_multiple_of(5) && (600..700).contains(&k) {
                    80.0
                } else {
                    0.0
                },
            }),
            rain: 3e-5 * (1.0 + (0.2 * x).cos()),
            snow: 6e-5 * (1.0 + (0.5 * x).sin()),
            qflux: 0.0,
        }
    }

    /// Water: Δ(snow on ice) + Σ uptake Δt = Σ (rain + snow − evaporation) Δt over a year in
    /// which the prescribed ice grows, shrinks to nothing and returns.
    #[test]
    fn snow_on_prescribed_ice_conserves_water() {
        for cap in [165.0, 1e-3] {
            let mut s = surface(cap);
            let dt = 0.5;
            let (mut inflow, mut uptake) = (0.0, 0.0);
            let w0 = s.ice_snow[0] + s.ice_snow_released[0];
            let mut max_depth = 0.0f64;
            for k in 0..1440 {
                s.prescribe(k as f64 * dt);
                let a = s.sic(0);
                let o = fluxes(k, a);
                let e = (1.0 - a) * o.open.map_or(0.0, |x| x.1) + a * o.ice.map_or(0.0, |x| x.evap);
                inflow += (o.rain + o.snow - e) * dt;
                let r = step(&mut s, 0, &o, 1.0, dt);
                uptake += r.uptake * dt;
                assert_eq!(r.ice_cap, 0.0);
                assert!(s.ice_snow[0] >= 0.0 && s.ice_snow_released[0] == 0.0);
                if a > 0.0 {
                    max_depth = max_depth.max(s.ice_snow[0] / a);
                    assert!(s.ice_snow[0] / a <= cap * (1.0 + 1e-12), "cap {cap}");
                } else {
                    assert_eq!(s.ice_snow[0], 0.0);
                }
            }
            let dw = s.ice_snow[0] - w0;
            let err = dw + uptake - inflow;
            assert!(
                err.abs() < 1e-12 * inflow.abs().max(1.0),
                "cap {cap}: {err:e}"
            );
            assert!(
                max_depth > 0.5 * cap.min(0.01),
                "snow accumulated: {max_depth}"
            );
        }
    }

    /// Off (cap 0): no snow on the ice, every flux goes to the ocean as before.
    #[test]
    fn snow_on_prescribed_ice_off_is_unchanged() {
        let mut s = surface(0.0);
        for k in 0..100 {
            s.prescribe(k as f64 * 0.5);
            let a = s.sic(0);
            let o = fluxes(k, a);
            let r = step(&mut s, 0, &o, 1.0, 0.5);
            let e = (1.0 - a) * o.open.map_or(0.0, |x| x.1) + a * o.ice.map_or(0.0, |x| x.evap);
            let want = o.rain + o.snow - e;
            assert!(
                (r.uptake - want).abs() <= 1e-15 * want.abs(),
                "{} {want}",
                r.uptake
            );
            assert_eq!(s.ice_snow[0], 0.0);
        }
    }

    /// Snow insulates the ice (smaller conductance) and brightens it.
    #[test]
    fn snow_on_prescribed_ice_insulates_and_brightens() {
        let mut s = surface(165.0);
        s.prescribe(15.0);
        let ice = |s: &Surface| {
            let mut t = Vec::new();
            s.tiles_at(0, 1.0, &mut t);
            *t.iter().find(|x| x.kind == TileKind::SeaIce).unwrap()
        };
        s.ice_ts[0] = 260.0;
        let bare = ice(&s);
        s.ice_snow[0] = 0.9 * 100.0;
        let snowy = ice(&s);
        assert!(snowy.g1 < 0.6 * bare.g1, "{} {}", snowy.g1, bare.g1);
        assert!(
            snowy.albedo > bare.albedo + 0.05,
            "{} {}",
            snowy.albedo,
            bare.albedo
        );
    }
}
