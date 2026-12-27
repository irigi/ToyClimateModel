//! Other rules for the mixing of the air under a stable surface, for the column test of question 318
//! (docs/plans/stable-column.md, section 9). A test instrument, not a scheme of the model: dry air over
//! one prescribed surface. The surface exchange, the implicit solve and the heat of friction are those of
//! [`KProfile`]; only the diffusivity K differs. With [`Rule::AsIs`] it is the model's own scheme again,
//! which `tests/gabls1.rs` checks.

use toyclim_core::physics::boundary_layer::{implicit_diffusion, KProfile, KPROFILE_DIAGNOSTICS};
use toyclim_core::physics::radiation::STEFAN_BOLTZMANN;
use toyclim_core::physics::surface_flux::{self as sf, KARMAN};
use toyclim_core::physics::{ColumnCtx, ColumnScheme, ColumnState, SurfaceExchange, Workspace};

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Rule {
    /// Frierson et al. (2006), eqs. 16-20, as the model reads them.
    AsIs,
    /// As the model, but the depth h (eq. 16) ends at this Richardson number; the brake (eq. 20) keeps
    /// the scheme's own critical value.
    Depth(f64),
    /// As the model, but the Richardson number in the brake (eq. 20) belongs to the height z:
    /// [`brake_by_height`].
    Height,
    /// Van de Wiel et al. (2008), Table 1, first column, with eqs. 11 and 23c:
    /// K = (κz)² |∂V/∂z| (1 − α Ri)², Ri the local gradient Richardson number; zero for Ri ≥ 1/α,
    /// the neutral value for Ri < 0. No depth h.
    Local(f64),
}

/// φ − 1 of eq. 20 at height z: (Ri/Ri_c) ln(z/z₀)/(1 − Ri/Ri_c); infinite from Ri_c on.
fn eq20(ri: f64, ri_crit: f64, z: f64, z0: f64) -> f64 {
    let r = ri / ri_crit;
    if r <= 0.0 {
        0.0
    } else if r >= 1.0 {
        f64::INFINITY
    } else {
        r * (z / z0).ln().max(0.0) / (1.0 - r)
    }
}

/// φ − 1 at height z with the stability of that height. `z`, `ri`: heights of the full levels from the
/// lowest up and the bulk Richardson numbers between the ground and each. Above the lowest level eq. 20
/// with Ri interpolated to z. Below it no level tells Ri(z); there φ − 1 grows in proportion to z, as
/// φ = 1 + ζ/Ri_c with ζ = z/L demands (p. 2552) and as eq. 2.32 of Frierson's thesis (2005, p. 31) has it.
/// Both agree at the lowest level.
pub fn brake_by_height(z_at: f64, z: &[f64], ri: &[f64], ri_crit: f64, z0: f64) -> f64 {
    if z_at <= z[0] {
        return eq20(ri[0], ri_crit, z[0], z0) * z_at / z[0];
    }
    let i = z.iter().position(|&x| x >= z_at).expect("below the top");
    let w = (z_at - z[i - 1]) / (z[i] - z[i - 1]);
    eq20(ri[i - 1] + w * (ri[i] - ri[i - 1]), ri_crit, z_at, z0)
}

/// K of [`Rule::Local`] from the shear \[1/s\] and N² \[1/s²\].
pub fn local_k(z: f64, shear: f64, n2: f64, alpha: f64) -> f64 {
    if shear <= 0.0 {
        return 0.0;
    }
    let f = (1.0 - alpha * (n2 / (shear * shear)).max(0.0)).max(0.0);
    (KARMAN * z).powi(2) * shear * f * f
}

pub struct StableLaw {
    pub base: KProfile,
    pub rule: Rule,
}

impl ColumnScheme for StableLaw {
    /// The column knows the scheme with the surface solve by this name.
    fn name(&self) -> &'static str {
        "kprofile_boundary_layer"
    }
    fn diagnostics(&self) -> &'static [&'static str] {
        KPROFILE_DIAGNOSTICS
    }
    fn apply(
        &self,
        ctx: &ColumnCtx,
        st: &mut ColumnState,
        sfc: &mut SurfaceExchange,
        diag: &mut [f64],
        _work: &mut Workspace,
    ) {
        assert!(st.humidity().is_none() && st.ntracers() == 0, "dry air");
        assert!(sfc.tiles.len() == 1 && sfc.tiles[0].heat_capacity.is_infinite());
        let (l, dt, b) = (st.nlev, ctx.dt, &self.base);
        let (g, rd, cp) = (ctx.planet.gravity, ctx.planet.gas_constant, ctx.planet.cp);
        let wg2 = b.exchange.gustiness * b.exchange.gustiness;

        // heights of the full levels and of the interfaces under them, virtual static energy, |V|²
        let (mut zf, mut zh) = (vec![0.0; l], vec![0.0; l + 1]);
        for k in (0..l).rev() {
            let h = rd * st.t[k] / g;
            zf[k] = zh[k + 1] + h * (ctx.p_half[k + 1] / ctx.p[k]).ln();
            if k > 0 {
                zh[k] = zh[k + 1] + h * (ctx.p_half[k + 1] / ctx.p_half[k]).ln();
            }
        }
        let s: Vec<f64> = (0..l).map(|k| cp * st.t[k] + g * zf[k]).collect();
        let v2 = |k: usize| st.u[k] * st.u[k] + st.v[k] * st.v[k] + wg2;

        // surface exchange as in the model
        let (a, za) = (l - 1, zf[l - 1]);
        let ts = sfc.tiles[0].ts;
        let wind = v2(a).sqrt();
        let rho = ctx.p[a] / (rd * st.t[a]);
        // bulk Richardson number between the ground and level k
        let ri_ground = |k: usize| g * zf[k] * (s[k] - cp * ts) / (cp * ts) / v2(k);
        let ri_a = ri_ground(a);
        let air = sf::LowestLevel {
            z: za,
            wind,
            t: st.t[a],
            rho,
        };
        let tile = &sfc.tiles[0];
        let x = sf::tile_exchange(
            &b.exchange,
            tile.kind,
            tile.z0,
            sfc.ustar_prev,
            g,
            air,
            ri_a,
        );
        let ustar = x.cd.sqrt() * wind;

        // depth, eq. 16
        let ric_h = match self.rule {
            Rule::Depth(r) => r,
            _ => b.ri_crit_depth.unwrap_or(b.ri_crit),
        };
        let (mut h, mut below) = (zf[0], (0.0, za));
        for k in (0..a).rev() {
            let ri = g * zf[k] * (s[k] - s[a]) / s[a] / v2(k);
            if ri > ric_h {
                h = below.1 + (ric_h - below.0) / (ri - below.0) * (zf[k] - below.1);
                break;
            }
            below = (ri, zf[k]);
        }

        // K at the interfaces
        let up: Vec<f64> = zf.iter().rev().copied().collect();
        let ri_up: Vec<f64> = (0..l).rev().map(ri_ground).collect();
        let kb = |z: f64| {
            let brake = match self.rule {
                Rule::Height => brake_by_height(z, &up, &ri_up, b.ri_crit, x.z0m),
                _ => eq20(ri_a, b.ri_crit, z, x.z0m),
            };
            KARMAN * ustar * z / (1.0 + brake)
        };
        let fbh = b.surface_layer_fraction * h;
        let profile = |z: f64| {
            if z < fbh {
                kb(z)
            } else if z < h {
                let y = 1.0 - (z - fbh) / ((1.0 - b.surface_layer_fraction) * h);
                kb(fbh) * z / fbh * y * y
            } else {
                0.0
            }
        };
        let am: Vec<f64> = (0..a)
            .map(|k| {
                let z = zh[k + 1];
                let kk = match self.rule {
                    Rule::Local(alpha) => {
                        let dz = zf[k] - zf[k + 1];
                        let shear = (st.u[k] - st.u[k + 1]).hypot(st.v[k] - st.v[k + 1]) / dz;
                        let n2 = g * (s[k] - s[k + 1]) / (0.5 * (s[k] + s[k + 1])) / dz;
                        local_k(z, shear, n2, alpha)
                    }
                    _ => profile(z),
                } + b.background_k;
                let rho = ctx.p_half[k + 1] / (rd * 0.5 * (st.t[k] + st.t[k + 1]));
                rho * rho * g * kk / (ctx.p[k + 1] - ctx.p[k])
            })
            .collect();
        let c: Vec<f64> = (0..l).map(|k| dt * g / ctx.dp[k]).collect();

        // the implicit solve: without surface flux first, which gives x_L = A + B J
        let (mut den, mut f) = (vec![0.0; l], vec![0.0; l]);
        let mut solve = |old: &[f64], flux: &dyn Fn(f64, f64) -> f64| {
            let mut y = old.to_vec();
            implicit_diffusion(&mut y, &am, &c, 0.0, &mut den, &mut f);
            let j = flux(y[a], c[a] / den[a]);
            y.copy_from_slice(old);
            implicit_diffusion(&mut y, &am, &c, j, &mut den, &mut f);
            (y, j)
        };
        let (dh, dm) = (rho * x.ch * wind, rho * x.cd * wind);
        let (sn, hs) = solve(&s, &|a_s, b| dh / (1.0 + dh * b) * (cp * ts - a_s));
        let (un, ju) = solve(&st.u.clone(), &|a_u, b| -dm * a_u / (1.0 + b * dm));
        let (vn, jv) = solve(&st.v.clone(), &|a_v, b| -dm * a_v / (1.0 + b * dm));
        for k in 0..l {
            let dke = 0.5 * (un[k] * un[k] + vn[k] * vn[k] - st.u[k] * st.u[k] - st.v[k] * st.v[k]);
            let heat = if b.frictional_heating { -dke } else { 0.0 };
            st.set_u(k, un[k]);
            st.set_v(k, vn[k]);
            st.set_t(k, (sn[k] - g * zf[k] + heat) / cp);
        }

        let t = &mut sfc.tiles[0];
        let up = STEFAN_BOLTZMANN * ts.powi(4);
        let net = sfc.sw_down * (1.0 - t.albedo) + sfc.lw_down - up - hs;
        (t.ts_new, t.ground, t.melt, t.evap) = (ts, net, 0.0, 0.0);
        let (tx, ty) = (-ju, -jv);
        let us = (tx.hypot(ty) / rho).sqrt();
        sfc.shf += hs;
        sfc.taux += tx;
        sfc.tauy += ty;
        sfc.ustar = us;
        sfc.sfc_net += net;
        for (i, x) in [
            (0, hs),
            (3, tx),
            (4, ty),
            (5, us),
            (6, h),
            (7, up),
            (8, net),
        ] {
            diag[i] += x;
        }
    }
}
