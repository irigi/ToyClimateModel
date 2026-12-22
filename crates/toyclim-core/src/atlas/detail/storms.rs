//! Invented tropical storms: objects of the drawn layer (`docs/plans/fine-detail.md` §12,
//! owner's rulings on question 114, 2026-12-18; sources in `docs/papers/tropical_cyclones.md`).
//!
//! An invented storm only sharpens a warm-core vortex the model already has, where the
//! environment allows a storm by the genesis tests of Komacek, Chavas & Abbot (2020, Table 1,
//! after Hoogewind et al. 2020). Its strength comes from the ventilated potential intensity,
//! its size from Chavas & Reed (2019), its wind profile from Chavas, Lin & Emanuel (2015).
//! There is no rule by latitude: everything follows from f, β and the model's fields.
//! Nothing here goes back into the model, a score, a climate class or a station value.
//!
//! This part is the physics in one column or one storm: thermodynamics, potential intensity,
//! ventilation, size, the radial profile. Assumptions (no source found) are marked **A**.

/// Gas constant of water vapour \[J/(kg K)\].
pub const RV: f64 = 461.5;
/// Specific heat of liquid water \[J/(kg K)\].
pub const CL: f64 = 4190.0;
/// Specific heat of water vapour at constant pressure \[J/(kg K)\].
pub const CPV: f64 = 1870.0;
/// Latent heat of vaporisation at 0 °C \[J/kg\].
pub const LV0: f64 = 2.501e6;
/// Latent heat in the pseudoadiabatic entropy of Tang & Emanuel (2012, eq. 3, after Bryan
/// 2008) \[J/kg\].
pub const LV_TE12: f64 = 2.555e6;

/// Ck/CD, the ratio of the exchange coefficients of enthalpy and momentum: 0.7 as Komacek et
/// al. (2020, eq. 3) and Hoogewind et al. (2020) use it; one value for every planet (owner,
/// question 114, ruling 2). **A** beyond Earth.
pub const CK_CD: f64 = 0.7;

/// Genesis thresholds of Komacek et al. (2020, Table 1), from Hoogewind et al. (2020): the
/// ventilation index at most this,
pub const VI_MAX: f64 = 0.145;
/// the absolute vorticity at 850 hPa (σ = 0.85) at least this \[1/s\],
pub const ETA_MIN: f64 = 1.2e-5;
/// and the potential intensity at least this \[m/s\].
pub const PI_MIN: f64 = 33.0;

/// Radiative subsidence rate of the outer storm \[m/s\]: 2 mm/s, the QuikSCAT median of Chavas,
/// Lin & Emanuel (2015, Fig. 5), as Lu & Chavas (2022) use it. **A** beyond Earth.
pub const W_COOL: f64 = 0.002;

/// Characteristic speed of the outer circulation in the Rhines scale \[m/s\] (Chavas & Reed
/// 2019, p. 2262: 10 m/s, results "not sensitive" to it).
pub const U_BETA: f64 = 10.0;

/// The eye's reduction of the inner wind, (r/rm)^a for r < rm: a = 0.15, Chavas, Lin &
/// Emanuel (2015, p. 3657: "minimizes model bias in the range r/rm = [0.75, 1] across all
/// intensities").
pub const EYE_EXPONENT: f64 = 0.15;

/// Surface wind over gradient wind (Chavas, Lin & Emanuel 2015, footnote 2: 0.85–0.9, after
/// Powell et al. 2003); the lower value.
pub const SURFACE_FACTOR: f64 = 0.85;

/// Thermodynamic constants of the dry air of a planet.
#[derive(Clone, Copy, Debug)]
pub struct Air {
    /// Gas constant \[J/(kg K)\].
    pub rd: f64,
    /// Specific heat at constant pressure \[J/(kg K)\].
    pub cp: f64,
}

impl Air {
    pub fn earth() -> Self {
        Air {
            rd: 287.04,
            cp: 1004.64,
        }
    }

    fn eps(&self) -> f64 {
        self.rd / RV
    }

    /// Saturation vapour pressure over water \[Pa\] (Bolton 1980, eq. 10).
    pub fn es(&self, t: f64) -> f64 {
        let tc = t - 273.15;
        611.2 * (17.67 * tc / (tc + 243.5)).exp()
    }

    /// Latent heat at `t` (Kirchhoff, with constant specific heats).
    pub fn lv(&self, t: f64) -> f64 {
        LV0 + (CPV - CL) * (t - 273.15)
    }

    /// Saturation mixing ratio \[kg/kg\].
    pub fn rsat(&self, t: f64, p: f64) -> f64 {
        let e = self.es(t);
        self.eps() * e / (p - e).max(1.0)
    }

    /// Vapour pressure of mixing ratio `r` at pressure `p`.
    fn vap(&self, r: f64, p: f64) -> f64 {
        r * p / (self.eps() + r)
    }

    /// Reversible moist entropy per unit mass of dry air (Emanuel 1994, eq. 4.5.9), vapour `r`,
    /// total water `rt`.
    pub fn entropy_rev(&self, t: f64, p: f64, r: f64, rt: f64) -> f64 {
        let e = self.vap(r, p);
        let h = (e / self.es(t)).clamp(1e-10, 1.0);
        (self.cp + rt * CL) * t.ln() - self.rd * (p - e).ln() + self.lv(t) * r / t - r * RV * h.ln()
    }

    /// Pseudoadiabatic moist entropy of Tang & Emanuel (2012, eq. 3): cp ln T − Rd ln pd +
    /// Lv0 r/T − Rv r ln H.
    pub fn entropy_te12(&self, t: f64, p: f64, r: f64) -> f64 {
        let e = self.vap(r, p);
        let h = (e / self.es(t)).clamp(1e-10, 1.0);
        self.cp * t.ln() - self.rd * (p - e).ln() + LV_TE12 * r / t - RV * r * h.ln()
    }

    /// The temperature and vapour of a reversible parcel of entropy `s` and total water `rt`
    /// at pressure `p`.
    fn parcel_at(&self, s: f64, rt: f64, p: f64) -> (f64, f64) {
        let solve = |f: &dyn Fn(f64) -> f64| {
            let (mut lo, mut hi) = (100.0, 400.0);
            for _ in 0..48 {
                let m = 0.5 * (lo + hi);
                if f(m) > s {
                    hi = m;
                } else {
                    lo = m;
                }
            }
            0.5 * (lo + hi)
        };
        let tu = solve(&|t| self.entropy_rev(t, p, rt, rt));
        if self.rsat(tu, p) >= rt {
            return (tu, rt);
        }
        let ts = solve(&|t| self.entropy_rev(t, p, self.rsat(t, p).min(rt), rt));
        (ts, self.rsat(ts, p).min(rt))
    }

    /// CAPE \[J/kg\] of a parcel lifted reversibly from (`t0`, `p0`, `r0`) through the sounding
    /// `p` (decreasing), `t`, `r`, as Bister & Emanuel (2002, ¶19: "a reversible adiabatic
    /// parcel lifting algorithm"), with density temperatures; and the environment's
    /// temperature at the parcel's level of neutral buoyancy (the outflow temperature T0).
    pub fn cape(&self, t0: f64, p0: f64, r0: f64, p: &[f64], t: &[f64], r: &[f64]) -> (f64, f64) {
        let eps = self.eps();
        let s = self.entropy_rev(t0, p0, r0, r0);
        let env_at = |q: f64| -> (f64, f64) {
            // linear in ln p between the sounding's levels
            let k = p.iter().position(|&x| x < q).unwrap_or(p.len() - 1).max(1);
            let (a, b) = (k - 1, k);
            let w = ((q / p[a]).ln() / (p[b] / p[a]).ln()).clamp(0.0, 1.0);
            (t[a] + w * (t[b] - t[a]), r[a] + w * (r[b] - r[a]))
        };
        let mut levels = vec![p0];
        levels.extend(p.iter().copied().filter(|&x| x < p0));
        let mut buoy = Vec::with_capacity(levels.len());
        let mut tenv = Vec::with_capacity(levels.len());
        for &q in &levels {
            let (tp, rp) = self.parcel_at(s, r0, q);
            let tpr = tp * (1.0 + rp / eps) / (1.0 + r0);
            let (te, re) = env_at(q);
            let ter = te * (1.0 + re / eps) / (1.0 + re);
            buoy.push(tpr - ter);
            tenv.push(te);
        }
        let Some(lnb) = buoy.iter().rposition(|&b| b > 0.0) else {
            return (0.0, tenv[0]);
        };
        let mut c = 0.0;
        for k in 0..lnb {
            c += self.rd * 0.5 * (buoy[k] + buoy[k + 1]) * (levels[k] / levels[k + 1]).ln();
        }
        (c.max(0.0), tenv[lnb])
    }

    /// Potential intensity: the largest gradient wind \[m/s\], the surface pressure at its
    /// radius \[Pa\] and the outflow temperature \[K\] (Bister & Emanuel 2002, eqs. 3 and 4, as
    /// printed), solved by iteration (¶19). `sst` \[K\], ambient surface pressure `p0` \[Pa\];
    /// the sounding from the ground up. The boundary layer under the eyewall keeps the
    /// relative humidity of the lowest level (¶18). None where the iteration does not settle
    /// (Emanuel 1988's regime beyond the critical state) or the sounding is too short.
    pub fn potential_intensity(
        &self,
        sst: f64,
        p0: f64,
        p: &[f64],
        t: &[f64],
        r: &[f64],
    ) -> Option<Pi> {
        if p.len() < 3 || !sst.is_finite() {
            return None;
        }
        let (tb, rb, pb) = (t[0], r[0], p[0]);
        let rh = (self.vap(rb, pb) / self.es(tb)).min(1.0);
        let mut pm = p0;
        for _ in 0..200 {
            let (cs, t_out) = self.cape(sst, pm, self.rsat(sst, pm), p, t, r);
            let rm = self.eps() * rh * self.es(tb) / (pm - rh * self.es(tb));
            let (cm, _) = self.cape(tb, pm, rm, p, t, r);
            let v2 = ((sst / t_out) * CK_CD * (cs - cm)).max(0.0);
            let pn = p0 * (-(0.5 * v2 + cm) / (self.cp * sst)).exp();
            if (pn - pm).abs() < 20.0 {
                return Some(Pi {
                    vm: v2.sqrt(),
                    pm: pn,
                    t0: t_out,
                });
            }
            pm = pn;
            if pm < 0.5 * p0 {
                return None;
            }
        }
        None
    }

    /// The mid-level entropy deficit χm of Tang & Emanuel (2012, eq. 2) as Komacek et al.
    /// (2020, eq. 2) apply it: (s*m − sm)/(s*SST − sb), with s*m saturated at the mid level's
    /// temperature, sm the environment there, s*SST saturated at the SST and surface pressure,
    /// sb the boundary layer's.
    #[allow(clippy::too_many_arguments)]
    pub fn chi_m(
        &self,
        tm: f64,
        pmid: f64,
        rm: f64,
        sst: f64,
        ps: f64,
        tb: f64,
        pb: f64,
        rb: f64,
    ) -> f64 {
        let smsat = self.entropy_te12(tm, pmid, self.rsat(tm, pmid));
        let sm = self.entropy_te12(tm, pmid, rm);
        let ssst = self.entropy_te12(sst, ps, self.rsat(sst, ps));
        let sb = self.entropy_te12(tb, pb, rb);
        let den = ssst - sb;
        if den <= 0.0 {
            f64::INFINITY
        } else {
            ((smsat - sm) / den).max(0.0)
        }
    }
}

/// The result of [`Air::potential_intensity`].
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Pi {
    /// Largest gradient wind \[m/s\].
    pub vm: f64,
    /// Surface pressure at its radius \[Pa\].
    pub pm: f64,
    /// Outflow temperature \[K\].
    pub t0: f64,
}

/// The ventilation index of Tang & Emanuel (2012, eq. 1; Komacek et al. 2020, eq. 1):
/// shear × χm / PI.
pub fn ventilation_index(shear: f64, chi: f64, pi: f64) -> f64 {
    if pi > 0.0 {
        shear * chi / pi
    } else {
        f64::INFINITY
    }
}

/// The ventilated potential intensity \[m/s\]: the upper root of ũ³ − ũ + λ = 0, λ =
/// 2 VI / (3√3 VI_MAX) (Chavas 2017, eq. 19; Komacek et al. 2020, eqs. 5–8), ũ = vPI/PI; 0
/// above the threshold, where no steady storm exists.
pub fn ventilated_pi(pi: f64, vi: f64) -> f64 {
    let lam = 2.0 * vi / (3.0 * 3f64.sqrt() * VI_MAX);
    if !(0.0..=2.0 / (3.0 * 3f64.sqrt()) + 1e-12).contains(&lam) {
        return 0.0;
    }
    // upper root between 1/√3 and 1 by bisection (the cubic falls then rises there)
    let (mut lo, mut hi) = (1.0 / 3f64.sqrt(), 1.0);
    for _ in 0..60 {
        let m = 0.5 * (lo + hi);
        if m * m * m - m + lam > 0.0 {
            hi = m;
        } else {
            lo = m;
        }
    }
    pi * 0.5 * (lo + hi)
}

/// The factor on Chavas & Reed's scale ([`outer_radius`]) that gives a drawn storm its outer
/// radius: a viewer constant, calibrated once on Earth and the same on every planet (never
/// changed for another planet; `docs/tuning.md`, 2026-12-18). Chavas & Reed (2019) give the
/// scaling only qualitatively ("the relevant length scale", no prefactor). The factor makes
/// the median radius of the 12 m/s wind of the drawn storms of the Earth year
/// `out/p9/t42_explorer` the observed median, 197 km, the radius Chavas & Emanuel (2010,
/// GRL 37, doi:10.1029/2010GL044558) measured in QuikSCAT winds (owner, 2026-12-18). The radius
/// is measured on the drawn surface wind, the model's own and the storm's addition as drawn
/// ([`drawn_r12`]). Derived again on 2026-12-22 with the published constants of [`ck22`], same
/// year and target: 0.62 gives a median of 195.8 km over the 1325 of 1472 drawn points that
/// reach 12 m/s (0.63: 200.6; the 0.69 used before gives 229.0). Their r0 (423 km)
/// is not a measurement but r12 carried outward with their own outer-model constants; with
/// ours it made every storm too small (r12 89 km, and a radius of largest wind of 4 km at
/// 77 m/s).
pub const SIZE_FACTOR: f64 = 0.62;

/// The outer radius r0 of a storm \[m\] (Chavas & Reed 2019, eqs. 1, 2 and 12): the smaller of
/// the inverse-f scale U_f/|f| and the Rhines scale (π/2)√(U_β/β). Chavas & Reed take U_f
/// as the potential intensity ("the mean value of vp", p. 2262); here it is the storm's own
/// `vp`. Their Fig. 9 compares it with r2, the radius of 2 m/s, coefficient 1.
pub fn outer_radius(vp: f64, f: f64, beta: f64) -> f64 {
    let lf = if f.abs() > 0.0 {
        vp / f.abs()
    } else {
        f64::INFINITY
    };
    let lb = if beta > 0.0 {
        std::f64::consts::FRAC_PI_2 * (U_BETA / beta).sqrt()
    } else {
        f64::INFINITY
    };
    lf.min(lb)
}

/// The drag coefficient of Chavas, Lin & Emanuel (2015, eq. 11; Donelan et al. 2004) at wind
/// `v` \[m/s\].
pub fn drag(v: f64) -> f64 {
    if v <= 6.0 {
        6.16e-4
    } else if v <= 35.4 {
        5.91e-5 * v + 2.614e-4
    } else {
        2.4e-3
    }
}

/// A storm's radial profile of the surface tangential wind \[m/s\] at radii `r` \[m\], from 0
/// to the outer radius r0 (Chavas, Lin & Emanuel 2015): the inner solution of Emanuel &
/// Rotunno (2011; CLE15 eqs. 6–7) up to the merge radius ra, the outer one of Emanuel (2004;
/// CLE15 eqs. 2–3, with eq. 11's drag) beyond it.
#[derive(Clone, Debug, PartialEq)]
pub struct Profile {
    pub r0: f64,
    pub rm: f64,
    pub vm: f64,
    pub ra: f64,
    /// Equal steps from 0 to r0.
    pub v: Vec<f64>,
}

impl Profile {
    /// Number of steps of [`Profile::v`].
    pub const N: usize = 400;

    /// The outermost radius where the wind reaches `v` \[m\] (0 if it never does).
    pub fn radius_of(&self, v: f64) -> f64 {
        let n = Self::N;
        (0..n).rev().find(|&i| self.v[i] >= v).map_or(0.0, |i| {
            // linear between step i (at least v) and i + 1 (below)
            let (a, b) = (self.v[i], self.v[i + 1]);
            let w = if a > b { (a - v) / (a - b) } else { 0.0 };
            self.r0 * (i as f64 + w) / n as f64
        })
    }

    /// The wind at radius `r` (linear between steps; 0 beyond r0).
    pub fn at(&self, r: f64) -> f64 {
        if !(0.0..self.r0).contains(&r) {
            return 0.0;
        }
        let x = r / self.r0 * Self::N as f64;
        let i = (x as usize).min(Self::N - 1);
        let w = x - i as f64;
        self.v[i] * (1.0 - w) + self.v[i + 1] * w
    }

    /// The profile with largest surface wind `vm` and outer radius `r0` at Coriolis parameter
    /// `f` (CLE15's route with Vm and r0 given): rm is found where the inner solution touches
    /// the outer one (CLE15 p. 3650: M and ∂M/∂r continuous at the merge point, a unique
    /// tangent point). None when no merge exists (the storm is too weak for its size).
    pub fn cle15(vm: f64, r0: f64, f: f64) -> Option<Profile> {
        Self::cle15_with(vm, r0, f, CK_CD, |v| 2.0 * drag(v) / W_COOL)
    }

    /// [`Profile::cle15`] with the inner model's Ck/CD `a` and the outer model's χ(V) given
    /// (CLE15 eq. 2: χ = 2 CD / Wcool), for the published examples.
    pub fn cle15_with(
        vm: f64,
        r0: f64,
        f: f64,
        a: f64,
        chi_of: impl Fn(f64) -> f64,
    ) -> Option<Profile> {
        let f = f.abs().max(1e-7);
        let n = Self::N;
        let dr = r0 / n as f64;
        // outer: M(r) of Emanuel (2004) integrated inward from r0 (V = 0 there)
        let mut mo = vec![f64::NAN; n + 1];
        mo[n] = 0.5 * f * r0 * r0;
        let dm = |r: f64, m: f64| -> f64 {
            let v = ((m - 0.5 * f * r * r) / r).max(0.0);
            let chi = chi_of(v);
            chi * (r * v).powi(2) / (r0 * r0 - r * r).max(1e-6 * r0 * r0)
        };
        // half steps near r0 avoid the singular end: start a little inside with the linear
        // solution V ≈ f r0 (r0 − r)/r (CE14 eq. 5 with V → 0)
        for k in (1..n).rev() {
            let r = k as f64 * dr;
            let m1 = if k == n - 1 {
                let v = f * r0 * (r0 - r) / r;
                r * v + 0.5 * f * r * r
            } else {
                let (m, rr) = (mo[k + 1], r + dr);
                // RK4 inward (step −dr)
                let h = -dr;
                let k1 = dm(rr, m);
                let k2 = dm(rr + h / 2.0, m + h / 2.0 * k1);
                let k3 = dm(rr + h / 2.0, m + h / 2.0 * k2);
                let k4 = dm(rr + h, m + h * k3);
                m + h / 6.0 * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
            };
            if !m1.is_finite() || m1 <= 0.0 {
                break;
            }
            mo[k] = m1;
        }
        let inner = |rm: f64, r: f64| -> f64 {
            let mm = rm * vm + 0.5 * f * rm * rm;
            let x2 = (r / rm).powi(2);
            mm * (2.0 * x2 / (2.0 - a + a * x2)).powf(1.0 / (2.0 - a))
        };
        // the largest excess of the inner M over the outer, and where
        let excess = |rm: f64| -> (f64, usize) {
            let mut best = (f64::NEG_INFINITY, 0);
            for k in 1..n {
                if mo[k].is_finite() {
                    let d = inner(rm, k as f64 * dr) - mo[k];
                    if d > best.0 {
                        best = (d, k);
                    }
                }
            }
            best
        };
        let (mut lo, mut hi) = (dr * 0.5, r0 * 0.5);
        if excess(lo).0 > 0.0 || excess(hi).0 < 0.0 {
            return None;
        }
        for _ in 0..60 {
            let m = 0.5 * (lo + hi);
            if excess(m).0 > 0.0 {
                hi = m;
            } else {
                lo = m;
            }
        }
        let rm = 0.5 * (lo + hi);
        let (_, ka) = excess(rm);
        let ra = ka as f64 * dr;
        let v = (0..=n)
            .map(|k| {
                let r = k as f64 * dr;
                if k == 0 || k == n {
                    0.0
                } else {
                    let m = if k <= ka { inner(rm, r) } else { mo[k] };
                    let v = ((m - 0.5 * f * r * r) / r).max(0.0);
                    // inside the eye the inner model overestimates the wind: CLE15 (p. 3657)
                    // reduce it by (r/rm)^a, a = 0.15
                    if r < rm {
                        v * (r / rm).powf(EYE_EXPONENT)
                    } else {
                        v
                    }
                }
            })
            .collect();
        Some(Profile { r0, rm, vm, ra, v })
    }
}

/// Chavas & Knaff (2022): the radius of largest wind from the outer size, as the fraction of
/// absolute angular momentum lost between the radius of 17.5 m/s and the radius of largest wind.
/// Chavas, D. R. & Knaff, J. A. (2022), A simple model for predicting the tropical cyclone
/// radius of maximum wind from outer size, Weather and Forecasting 37, 563–579,
/// doi:10.1175/WAF-D-21-0103.1: eqs. 2–4 (p. 565), eq. 7 and Table 2, Extended Best Track
/// column (p. 570). (Until 2026-12-22 the constants of the arXiv preprint 2106.11809v1 were
/// used: 0.608, −0.00767, −0.00183; question 151.) Fitted on North Atlantic storms (Extended
/// Best Track 2004–2020, west of 50°W, south of 30°N, further from the coast than R17.5,
/// Vmax ≥ 20 m/s; N = 1366; p. 568). Their R17.5 is the mean of the quadrant radii times 0.85
/// (p. 568), an estimate of the azimuthal mean, which is what the profile here gives. Latitude
/// enters only through the Coriolis parameter f; there is no basin or latitude term. Not used:
/// the optional bias adjustment of eq. 8 (p. 574), which the authors say "has no obvious
/// physical explanation".
pub mod ck22 {
    /// Eq. 7: b, β_Vmax \[s/m\], β_VfR \[s²/m²\].
    pub const B: f64 = 0.699;
    pub const BETA_V: f64 = -0.00618;
    pub const BETA_VFR: f64 = -0.00210;
    /// The wind of the outer radius they use: 34 kt.
    pub const V_OUT: f64 = 17.5;
    /// The smallest Vmax of their data (filter 6, p. 568): below it the model is not used.
    pub const V_MIN: f64 = 20.0;
}

/// The radius of largest wind \[m\] of a storm with largest wind `vm` \[m/s\] whose 17.5 m/s
/// wind reaches out to `r17` \[m\], at Coriolis parameter `f` (Chavas & Knaff 2022, eqs. 2, 3,
/// 7 and 4; see [`ck22`]). None outside the range of their data (vm < 20 m/s) or without an
/// outer radius.
pub fn rmax_ck22(vm: f64, r17: f64, f: f64) -> Option<f64> {
    if !(vm >= ck22::V_MIN && r17 > 0.0) {
        return None;
    }
    let f = f.abs();
    // eq. 2
    let m17 = r17 * ck22::V_OUT + 0.5 * f * r17 * r17;
    // eq. 7
    let dv = vm - ck22::V_OUT;
    let ratio = ck22::B * (ck22::BETA_V * dv + ck22::BETA_VFR * dv * (0.5 * f * r17)).exp();
    // eq. 3
    let mm = ratio * m17;
    // eq. 4, Rmax = (Vm/f)(√(1 + 2 f Mm / Vm²) − 1), written without the cancellation at small f
    Some(2.0 * mm / (vm * (1.0 + (1.0 + 2.0 * f * mm / (vm * vm)).sqrt())))
}

impl Profile {
    /// The profile with largest surface wind `vm` and radius of largest wind `rm` at Coriolis
    /// parameter `f` (CLE15's other route, Vm and rm given, as Chavas & Knaff 2022 use it,
    /// p. 575: "Given Vmax and Rmax, a simple parametric model (e.g., the C15 model presented
    /// here […]) may be used to model the entire TC wind field"): the outer radius r0 whose merge point gives
    /// rm ([`Profile::cle15`]; rm grows with r0), found by bisection between 2 rm and `r0_max`.
    /// None if no r0 up to `r0_max` gives it.
    pub fn cle15_rm(vm: f64, rm: f64, f: f64, r0_max: f64) -> Option<Profile> {
        let rm_of = |r0: f64| Self::cle15(vm, r0, f).map(|p| p.rm);
        let mut lo = 2.0 * rm;
        if rm_of(lo).is_some_and(|x| x >= rm) {
            return None;
        }
        let mut hi = lo;
        loop {
            hi = (2.0 * hi).min(r0_max);
            match rm_of(hi) {
                Some(x) if x >= rm => break,
                Some(_) if hi < r0_max => lo = hi,
                _ => return None,
            }
        }
        for _ in 0..30 {
            let m = 0.5 * (lo + hi);
            match rm_of(m) {
                Some(x) if x >= rm => hi = m,
                Some(_) => lo = m,
                None => hi = m,
            }
        }
        Self::cle15(vm, hi, f)
    }
}

// ---------------------------------------------------------------------------------------------
// The storms of a run: the model's vortices, the environment, tracks, and each hour's objects.
// ---------------------------------------------------------------------------------------------

use crate::atlas::{RunArchive, TimeSel};
use std::collections::{HashMap, HashSet};

/// Surface inflow angle of the storm's wind \[rad\]: **A**, 20° (no source opened; Zhang &
/// Uhlhorn 2012, doi:10.1175/JAMC-D-11-0221.1, would settle it).
pub const INFLOW: f64 = 20.0 * std::f64::consts::PI / 180.0;
/// Rate at which a drawn storm's largest wind grows towards its target over sea \[m/s per s\]:
/// 12 m/s per day, the average intensification rate of storms whose peak was not limited by
/// falling potential intensity (Emanuel 2000, MWR 128, 1139, p. 1144 and abstract; best tracks
/// of the North Atlantic from 1958 and the western North Pacific from 1970). Observed on Earth's oceans: on
/// another planet it is an assumption (owner, storm checkpoint, ruling 3). What would settle it:
/// a theory or simulations of the intensification rate that give its dependence on the potential
/// intensity, the Coriolis parameter and the boundary layer, tested on Earth's rate.
pub const GROW_RATE: f64 = 12.0 / 86400.0;
/// Rate at which it falls towards a lower target over sea \[m/s per s\]: 8 m/s per day, the
/// average decline after the peak of the same storms (Emanuel 2000, p. 1144), "very similar"
/// over warm and cold water (abstract). Observed on Earth's oceans; the same assumption on other
/// planets as [`GROW_RATE`].
pub const DECAY_RATE: f64 = 8.0 / 86400.0;
/// Rate at which it falls over land or sea ice \[m/s per s\]: 20 m/s per day, the average decline
/// of storms whose peak was limited by landfall, "about twice" the intensification rate
/// (Emanuel 2000, p. 1148). Observed on Earth; the same assumption on other planets as
/// [`GROW_RATE`].
pub const LAND_RATE: f64 = 20.0 / 86400.0;
/// The wind radius that stands for the model vortex's own outer radius \[m/s\]: 2 m/s, as
/// Chavas & Reed (2019) take r2 for r0.
pub const R0_WIND: f64 = 2.0;
/// Fastest translation of a vortex followed from one saved hour to the next \[m/s\], and the
/// farthest a track is linked across a gap \[m\]: TempestExtremes links candidates of 6-hourly
/// data up to 8.0° of great-circle distance apart, across gaps of up to two time steps
/// (Ullrich & Zarzycki 2017, GMD 10, 1069, doi:10.5194/gmd-10-1069-2017, §3.1:
/// `--range 8.0 --minlength 8 --maxgap 2`). 8° in 6 h on Earth is 41.2 m/s and 890 km; as a
/// speed for other output intervals (and as metres on other planets) it is our translation
/// (**A**).
pub const TRACK_SPEED: f64 = 8.0 * std::f64::consts::PI / 180.0 * 6.371e6 / 21600.0;
pub const TRACK_REACH: f64 = 8.0 * std::f64::consts::PI / 180.0 * 6.371e6;
/// Relative vorticity at 850 hPa \[1/s\] with which a cyclonic pressure minimum continues a
/// track although it fails the tests that start one: Bengtsson et al. (2007, Tellus 59A,
/// 539, doi:10.1111/j.1600-0870.2007.00251.x, §2) follow vortices through their whole life
/// from 0.5 × 10⁻⁵ s⁻¹, "much weaker than the intensities for the TC identification", and
/// call a vortex a TC only where those criteria hold for 4 consecutive 6-hourly steps (1 day),
/// "for only part of their lifecycle" (their 850 hPa vorticity is T42-filtered; ours the 3 × 3
/// mean of the model's own).
pub const ZETA_CONTINUE: f64 = 0.5e-5;

/// Hart's (2003, MWR 131, 585, doi:10.1175/1520-0493(2003)131<0585:ACPSDF>2.0.CO;2, eq. 2)
/// thermal asymmetry B = h (mean Z600−Z900 right of the motion − left of it), semicircles of
/// radius [`HART_RADIUS`], h = +1 north and −1 south: a cyclone is frontal (not tropical) from
/// B = 10 m (p. 591, "a convenient and physically sound threshold"; no major hurricane
/// exceeded it). Applied only where the run saves the geopotential at 900 and 600 hPa hourly
/// ([`THICKNESS_FIELD`], or (Φ600 − Φ900)/g); a stand-in from another quantity is not
/// Hart's B (owner, 2026-12-18).
pub const HART_B: f64 = 10.0;
/// Hart's radius of the semicircles \[m\] (p. 591: results insensitive within 250–1000 km).
pub const HART_RADIUS: f64 = 500e3;
/// Hart's 24-h running mean of B (p. 593, "to remove short-term noise ... from the coarse grid
/// resolution"), here trailing: no drawn hour depends on a later one \[s\].
pub const HART_MEAN: f64 = 24.0 * 3600.0;
/// The motion B is taken across: the last 6 h of the track, the interval of Hart's analyses
/// \[s\].
pub const HART_MOTION: f64 = 6.0 * 3600.0;
/// The drawn strength fades out as the mean B goes from `HART_B − HART_RAMP` to `HART_B`:
/// **A** (2 m: Hart's B of a symmetric storm whose centre is off the grid points, p. 591).
pub const HART_RAMP: f64 = 2.0;
/// The hourly field that switches Hart's test on: the 900–600 hPa thickness \[m\] (`thk900_600`,
/// the coupled Earth run's viewer year, branch `q56-storm-thickness`), or the geopotential at
/// 600 and 900 hPa \[m² s⁻²\] ([`THICKNESS_PAIR`]) from which it follows.
pub const THICKNESS_FIELD: &str = "thk900_600";
/// See [`THICKNESS_FIELD`].
pub const THICKNESS_PAIR: [&str; 2] = ["phi600", "phi900"];
/// Where 900 hPa lies below the lowest model level (σ_L p_s < 900 hPa) the output takes the
/// lowest level's geopotential for it, so the thickness there is too small. Such places, and
/// those within this margin \[Pa\] of it (p_s is estimated from the hourly sea-level pressure,
/// see [`Hour::read`]), are left out of the means (Hart p. 591: heights below ground must not
/// enter B).
pub const THICKNESS_MARGIN: f64 = 500.0;
/// Directions of a vortex's record of the thickness around it (for B across any motion).
pub const HART_BINS: usize = 24;
/// A model vortex: a sea-level pressure minimum at least this much below the mean of the
/// 7 × 7 cells around it \[Pa\] (**A**), with air at 250 hPa warmer than there by at least
/// [`WARM_CORE`].
pub const VORTEX_DEPTH: f64 = 200.0;
/// \[K\]: 0.5 K, the warm-core criterion of the tracker of Yan & Yang (2020, §2.2). At
/// 850 hPa the centre must not be colder than its surroundings, so that the cold-core lows of
/// middle latitudes (whose low tropopause is warm at 250 hPa) are left out: **A**, a crude
/// form of Hart's (2003) cyclone phase space (doi:10.1175/1520-0493(2003)131<0585:ACPSDF>2.0.CO;2).
pub const WARM_CORE: f64 = 0.5;
/// Genesis: the genesis tests hold for the mean over this time \[s\] (Hoogewind et al. 2020
/// test daily means).
pub const GENESIS_WINDOW: f64 = 86400.0;
/// A vortex lost for up to this long \[s\] and found again stays the same track, keeping its
/// strength and genesis: two missed 6-hourly steps, the gap of TempestExtremes (see
/// [`TRACK_SPEED`]; Ullrich & Zarzycki 2017, the tropical cyclone command line of section 3.1,
/// `--range 8.0 --minlength 8 --maxgap 2`); as a time for other output intervals it is our
/// translation (**A**). The same gap is allowed in the warm-core test of a drawn storm
/// ([`TrackPoint::bridged`]; owner, storm checkpoint, ruling 4).
pub const GAP_MAX: f64 = 18.0 * 3600.0;
/// Fraction of land or sea ice above which a cell gives a storm no sea surface (**A**).
pub const SEA_MIN: f64 = 0.5;
/// The storm's wind fades out over the last part of its outer radius (**A**: from 0.8 r0).
pub const TAPER: f64 = 0.8;

/// χ(r): 1 inside [`TAPER`]·r0, falling as cos² to 0 at r0.
pub fn taper(r: f64, r0: f64) -> f64 {
    let x = r / r0;
    if x <= TAPER {
        1.0
    } else if x >= 1.0 {
        0.0
    } else {
        let s = (x - TAPER) / (1.0 - TAPER);
        (0.5 * std::f64::consts::PI * s).cos().powi(2)
    }
}

/// A vortex of the model at one saved hour.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Vortex {
    /// Unit vector of its centre (the depth-weighted mean of the 3 × 3 cells around the
    /// minimum, so that it moves smoothly between cells).
    pub centre: [f64; 3],
    /// The cell of the pressure minimum.
    pub cell: usize,
    /// +1 turning anticlockwise seen from above (the sign of the 850 hPa vorticity there).
    pub sense: f64,
    /// Central sea-level pressure \[Pa\] and its depth below the 7 × 7 mean \[Pa\].
    pub psl: f64,
    pub depth: f64,
    /// The model's largest surface wind in the 3 × 3 cells \[m/s\].
    pub wind: f64,
    /// Absolute vorticity at 850 hPa, the 3 × 3 mean \[1/s\].
    pub eta: f64,
    /// Fraction of sea without ice under the centre's cell.
    pub sea: f64,
    /// |V(upper) − V(850)|, the 7 × 7 mean winds \[m/s\] (upper: 200 hPa, else 250).
    pub shear: f64,
    /// 250 hPa and 850 hPa temperature, the 3 × 3 mean against the 7 × 7 mean \[K\] (the
    /// warm-core tests).
    pub warm: f64,
    pub low: f64,
    /// Relative vorticity at 850 hPa and at the upper level (200 hPa, else 250), 3 × 3 means
    /// \[1/s\]: a record of the vertical structure (Bengtsson et al. 2007 require it to fall
    /// with height), not a test.
    pub zeta: f64,
    pub zeta_up: f64,
    /// Whether it passes every test of [`candidate`] (can start a track); else it only
    /// continues one ([`trackable`]).
    pub full: bool,
    /// The mean 900–600 hPa thickness within [`HART_RADIUS`] in [`HART_BINS`] directions
    /// (anticlockwise from east, area-weighted) \[m\], where the hour has it.
    pub thick: Option<[f32; HART_BINS]>,
}

/// The hourly fields a storm needs.
pub struct Hour {
    pub step: u64,
    pub psl: Vec<f64>,
    pub uas: Vec<f64>,
    pub vas: Vec<f64>,
    pub u850: Vec<f64>,
    pub v850: Vec<f64>,
    pub t250: Vec<f64>,
    pub t850: Vec<f64>,
    pub uup: Vec<f64>,
    pub vup: Vec<f64>,
    pub tas: Vec<f64>,
    pub sic: Option<Vec<f64>>,
    /// The 900–600 hPa thickness \[m\] where the run saves it ([`THICKNESS_FIELD`]); NaN
    /// where 900 hPa is below the lowest model level ([`THICKNESS_MARGIN`]).
    pub thick: Option<Vec<f64>>,
}

impl Hour {
    pub fn read(a: &mut RunArchive, step: u64) -> Result<Hour, String> {
        let sel = TimeSel::Snapshot {
            step,
            anomaly: false,
        };
        let g = a.planet.gravity;
        let sigma_l = a.sigma.last().copied().unwrap_or(1.0);
        let orog = a.orography();
        // the model's lapse rate of the hour's calendar month (question 197; isothermal where
        // the run has none)
        let gamma: Option<Vec<f64>> = {
            let m = a.month_of_step(step);
            a.lapse().ok().map(|l| l.gamma[m].clone())
        };
        let planet = a.planet.clone();
        let mut get = |v: &str| -> Result<Vec<f64>, String> {
            if !a.has(v, sel) {
                return Err(format!("no {v} at step {step}"));
            }
            Ok(a.field(v, sel, 0)?.iter().map(|&x| x as f64).collect())
        };
        let (uup, vup) = match (get("u200"), get("v200")) {
            (Ok(u), Ok(v)) => (u, v),
            _ => (get("u250")?, get("v250")?),
        };
        let thick = match get(THICKNESS_FIELD) {
            Ok(t) => Some(t),
            Err(_) => match (get(THICKNESS_PAIR[0]), get(THICKNESS_PAIR[1])) {
                (Ok(p6), Ok(p9)) => Some(p6.iter().zip(&p9).map(|(a, b)| (a - b) / g).collect()),
                _ => None,
            },
        };
        let psl = get("psl")?;
        let tas = get("tas")?;
        // p_s from the sea-level pressure, hypsometric with the model's lapse rate in the mean
        // temperature (an estimate only for the mask; the model's own reduction is ECMWF's)
        let thick = thick.map(|t: Vec<f64>| {
            t.iter()
                .enumerate()
                .map(|(k, &x)| {
                    let z = orog.get(k).map_or(0.0, |&z| (z as f64).max(0.0));
                    let gm = gamma.as_ref().map_or(0.0, |gm| gm[k]);
                    let ps = super::super::height::ps_from_psl(psl[k], tas[k], z, gm, &planet);
                    if x > 0.0 && sigma_l * ps >= 90000.0 + THICKNESS_MARGIN {
                        x
                    } else {
                        f64::NAN
                    }
                })
                .collect()
        });
        Ok(Hour {
            step,
            psl,
            uas: get("uas")?,
            vas: get("vas")?,
            u850: get("u850")?,
            v850: get("v850")?,
            t250: get("t250")?,
            t850: get("t850")?,
            uup,
            vup,
            tas,
            sic: get("sic").ok(),
            thick,
        })
    }
}

/// The variables of the hourly stream storms need.
pub const HOURLY: [&str; 10] = [
    "psl", "uas", "vas", "u850", "v850", "t250", "t850", "u250", "v250", "tas",
];

/// Geometry of the model grid for storms.
pub struct Geo {
    pub nlat: usize,
    pub nlon: usize,
    pub radius: f64,
    pub omega: f64,
    pub lat: Vec<f64>,
    pub lon: Vec<f64>,
}

impl Geo {
    pub fn new(a: &RunArchive) -> Self {
        Geo {
            nlat: a.grid.nlat,
            nlon: a.grid.nlon,
            radius: a.planet.radius,
            omega: a.planet.rotation_rate,
            lat: a.grid.lat.clone(),
            lon: a.grid.lon.clone(),
        }
    }

    pub fn xyz(&self, k: usize) -> [f64; 3] {
        let (la, lo) = (self.lat[k / self.nlon], self.lon[k % self.nlon]);
        [la.cos() * lo.cos(), la.cos() * lo.sin(), la.sin()]
    }

    /// The cells (j, i) of a (2n+1)² box around cell k (rows clamped, columns wrapped).
    fn boxed(&self, k: usize, n: usize) -> impl Iterator<Item = usize> + '_ {
        let (j, i) = ((k / self.nlon) as i64, (k % self.nlon) as i64);
        let n = n as i64;
        (-n..=n).flat_map(move |dj| {
            (-n..=n).map(move |di| {
                let jj = (j + dj).clamp(0, self.nlat as i64 - 1) as usize;
                let ii = (i + di).rem_euclid(self.nlon as i64) as usize;
                jj * self.nlon + ii
            })
        })
    }

    fn mean(&self, f: &[f64], k: usize, n: usize) -> f64 {
        let (s, c) = self
            .boxed(k, n)
            .fold((0.0, 0.0), |(s, c), q| (s + f[q], c + 1.0));
        s / c
    }

    /// Relative vorticity of (u, v) in each cell (centred differences on the sphere).
    pub fn vorticity(&self, u: &[f64], v: &[f64]) -> Vec<f64> {
        let (nlat, nlon) = (self.nlat, self.nlon);
        let dl = std::f64::consts::TAU / nlon as f64;
        let a = self.radius;
        (0..nlat * nlon)
            .map(|k| {
                let (j, i) = (k / nlon, k % nlon);
                let cl = self.lat[j].cos().max(1e-6);
                let (ie, iw) = ((i + 1) % nlon, (i + nlon - 1) % nlon);
                let dvdx = (v[j * nlon + ie] - v[j * nlon + iw]) / (2.0 * dl * a * cl);
                let (jn, js) = (j.saturating_sub(1), (j + 1).min(nlat - 1));
                let dphi = self.lat[jn] - self.lat[js];
                let ucos = |jj: usize| u[jj * nlon + i] * self.lat[jj].cos();
                let ducos = if dphi.abs() > 0.0 {
                    (ucos(jn) - ucos(js)) / (dphi * a)
                } else {
                    0.0
                };
                dvdx - ducos / cl
            })
            .collect()
    }

    /// Coriolis parameter and β at a unit vector.
    /// Field `f` at the unit vector `x`, bilinear in latitude and longitude (rows in either
    /// order; beyond the outer rows, the outer row).
    pub fn sample(&self, f: &[f64], x: [f64; 3]) -> f64 {
        let la = x[2].clamp(-1.0, 1.0).asin();
        let lo = x[1].atan2(x[0]);
        let n = self.nlat;
        let up = self.lat[0] < self.lat[n - 1];
        // position among the rows, in the order of increasing latitude
        let row = |j: usize| if up { j } else { n - 1 - j };
        let lat = |j: usize| self.lat[row(j)];
        let j = (0..n - 1).rfind(|&j| lat(j) <= la).unwrap_or(0);
        let wy = ((la - lat(j)) / (lat(j + 1) - lat(j))).clamp(0.0, 1.0);
        let dl = std::f64::consts::TAU / self.nlon as f64;
        let xi = (lo - self.lon[0]).rem_euclid(std::f64::consts::TAU) / dl;
        let i0 = (xi as usize) % self.nlon;
        let wx = xi - xi.floor();
        let i1 = (i0 + 1) % self.nlon;
        let at = |j: usize, i: usize| f[row(j) * self.nlon + i];
        (1.0 - wy) * ((1.0 - wx) * at(j, i0) + wx * at(j, i1))
            + wy * ((1.0 - wx) * at(j + 1, i0) + wx * at(j + 1, i1))
    }

    /// The area-weighted mean of `f` within [`HART_RADIUS`] of `centre` in [`HART_BINS`]
    /// directions (anticlockwise from east), 8 radii each.
    pub fn around(&self, f: &[f64], centre: [f64; 3]) -> [f32; HART_BINS] {
        let (e, n) = east_north(centre);
        std::array::from_fn(|b| {
            let az = (b as f64 + 0.5) / HART_BINS as f64 * std::f64::consts::TAU;
            let d: [f64; 3] = std::array::from_fn(|q| az.cos() * e[q] + az.sin() * n[q]);
            let (mut sum, mut wsum) = (0.0, 0.0);
            for i in 0..8 {
                let r = (i as f64 + 0.5) / 8.0 * HART_RADIUS;
                let a = r / self.radius;
                let x: [f64; 3] = std::array::from_fn(|q| a.cos() * centre[q] + a.sin() * d[q]);
                let v = self.sample(f, x);
                if v.is_finite() {
                    sum += r * v;
                    wsum += r;
                }
            }
            if wsum > 0.0 {
                (sum / wsum) as f32
            } else {
                f32::NAN
            }
        })
    }

    pub fn f_beta(&self, x: [f64; 3]) -> (f64, f64) {
        let mu = x[2].clamp(-1.0, 1.0);
        (
            2.0 * self.omega * mu,
            2.0 * self.omega.abs() * (1.0 - mu * mu).sqrt() / self.radius,
        )
    }
}

/// The model's vortices at one hour (see [`Vortex`]); `land` is the land fraction per cell.
pub fn vortices(geo: &Geo, h: &Hour, land: &[f64]) -> Vec<Vortex> {
    let zeta = geo.vorticity(&h.u850, &h.v850);
    let up = geo.vorticity(&h.uup, &h.vup);
    (0..geo.nlat * geo.nlon)
        .filter_map(|k| candidate(geo, h, land, &zeta, &up, k).ok())
        .collect()
}

/// Why a cell is not a model vortex ([`candidate`]).
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Reject {
    /// Not a sea-level pressure minimum among its 3 × 3 cells.
    NotMinimum,
    /// Less than [`VORTEX_DEPTH`] below the 7 × 7 mean \[Pa\].
    Shallow(f64),
    /// 250 hPa less than [`WARM_CORE`] warmer than around \[K\].
    NoWarmCore(f64),
    /// Colder than around at 850 hPa \[K\].
    ColdBelow(f64),
    /// Turning against its hemisphere's rotation (anticyclonic).
    Anticyclonic,
}

/// The model vortex at cell `k` of hour `h` (`zeta`, `up`: the hour's relative vorticity at
/// 850 hPa and at the upper level, [`Geo::vorticity`]), or the first test it fails: a
/// sea-level pressure minimum [`VORTEX_DEPTH`] deep, with a warm core ([`WARM_CORE`]), not
/// colder than around at 850 hPa, cyclonic. Such a vortex can start a track ([`Vortex::full`]).
pub fn candidate(
    geo: &Geo,
    h: &Hour,
    land: &[f64],
    zeta: &[f64],
    up: &[f64],
    k: usize,
) -> Result<Vortex, Reject> {
    let mut v = measure(geo, h, land, zeta, up, k).ok_or(Reject::NotMinimum)?;
    if v.depth < VORTEX_DEPTH {
        return Err(Reject::Shallow(v.depth));
    }
    if v.warm < WARM_CORE {
        return Err(Reject::NoWarmCore(v.warm));
    }
    if v.low < 0.0 {
        return Err(Reject::ColdBelow(v.low));
    }
    if !cyclonic(geo, &v) {
        return Err(Reject::Anticyclonic);
    }
    v.full = true;
    Ok(v)
}

/// Whether a vortex turns with its pressure low: cyclonic is the sense of f where f is not 0.
fn cyclonic(geo: &Geo, v: &Vortex) -> bool {
    let (f, _) = geo.f_beta(geo.xyz(v.cell));
    f == 0.0 || v.sense == f.signum()
}

/// The vortices of an hour that a track may reach: every full vortex ([`candidate`]), and every
/// cyclonic sea-level pressure minimum whose 850 hPa relative vorticity is at least
/// [`ZETA_CONTINUE`], which may continue a track but not start one (Bengtsson et al. 2007).
pub fn trackable(geo: &Geo, h: &Hour, land: &[f64]) -> Vec<Vortex> {
    let zeta = geo.vorticity(&h.u850, &h.v850);
    let up = geo.vorticity(&h.uup, &h.vup);
    (0..geo.nlat * geo.nlon)
        .filter_map(|k| match candidate(geo, h, land, &zeta, &up, k) {
            Ok(v) => Some(v),
            Err(Reject::NotMinimum) => None,
            Err(_) => measure(geo, h, land, &zeta, &up, k)
                .filter(|v| cyclonic(geo, v) && v.zeta.abs() >= ZETA_CONTINUE),
        })
        .collect()
}

/// A sea-level pressure minimum among its 3 × 3 cells at cell `k`, measured (not yet a
/// vortex: [`Vortex::full`] false); None if `k` is not one.
fn measure(
    geo: &Geo,
    h: &Hour,
    land: &[f64],
    zeta: &[f64],
    up: &[f64],
    k: usize,
) -> Option<Vortex> {
    let x = h.psl[k];
    if geo.boxed(k, 1).any(|q| q != k && h.psl[q] <= x) {
        return None;
    }
    let depth = geo.mean(&h.psl, k, 3) - x;
    // warm core: the 3 × 3 mean against the 7 × 7 mean
    let warm = geo.mean(&h.t250, k, 1) - geo.mean(&h.t250, k, 3);
    let low = geo.mean(&h.t850, k, 1) - geo.mean(&h.t850, k, 3);
    let z = geo.mean(zeta, k, 1);
    let (f, _) = geo.f_beta(geo.xyz(k));
    let mut c = [0.0; 3];
    for q in geo.boxed(k, 1) {
        let w = (geo.mean(&h.psl, k, 3) - h.psl[q]).max(0.0).powi(2);
        let p = geo.xyz(q);
        for d in 0..3 {
            c[d] += w * p[d];
        }
    }
    let norm = (c[0] * c[0] + c[1] * c[1] + c[2] * c[2]).sqrt();
    let centre = if norm > 0.0 {
        c.map(|v| v / norm)
    } else {
        geo.xyz(k)
    };
    let wind = geo
        .boxed(k, 1)
        .map(|q| h.uas[q].hypot(h.vas[q]))
        .fold(0.0, f64::max);
    let ice = h.sic.as_ref().map_or(0.0, |s| s[k].clamp(0.0, 1.0));
    let sea = (1.0 - land[k].clamp(0.0, 1.0)) * (1.0 - ice);
    let du = geo.mean(&h.uup, k, 3) - geo.mean(&h.u850, k, 3);
    let dv = geo.mean(&h.vup, k, 3) - geo.mean(&h.v850, k, 3);
    Some(Vortex {
        centre,
        cell: k,
        sense: z.signum(),
        psl: x,
        depth,
        wind,
        eta: f + z,
        sea,
        shear: du.hypot(dv),
        warm,
        low,
        zeta: z,
        zeta_up: geo.mean(up, k, 1),
        full: false,
        thick: h.thick.as_ref().map(|t| geo.around(t, centre)),
    })
}

/// The storm environment of one 5-daily snapshot: potential intensity and χm (Tang &
/// Emanuel 2012, eq. 2) of the column mean of the 7 × 7 sea cells around a cell, computed
/// when first asked (only vortices need them).
pub struct Environment {
    pub step: u64,
    t: Vec<Vec<f32>>,
    q: Vec<Vec<f32>>,
    ps: Vec<f32>,
    sst: Vec<f32>,
    sea: Vec<f64>,
    sigma: Vec<f64>,
    air: Air,
    done: HashMap<usize, (f64, f64, f64)>,
}

impl Environment {
    /// Read snapshot `step`: `t` and `q` on the σ levels, `ps`, the sea surface (`tos`, else
    /// `ts`); `sea` the fraction of open sea per cell.
    pub fn read(a: &mut RunArchive, step: u64, sea: Vec<f64>) -> Result<Self, String> {
        let sel = TimeSel::Snapshot {
            step,
            anomaly: false,
        };
        let nlev = a.snapshot_levels("t");
        if nlev < 3 || a.sigma.len() != nlev {
            return Err(format!(
                "storms need t and q on the model's levels (t has {nlev}, σ has {})",
                a.sigma.len()
            ));
        }
        // each file read once, kept as saved (f32)
        let (t, q) = (
            a.snapshot_all_levels("t", step)?,
            a.snapshot_all_levels("q", step)?,
        );
        if t.len() != nlev || q.len() != nlev {
            return Err(format!(
                "storms need t and q on all {nlev} levels at step {step}"
            ));
        }
        let ps = a.field("ps", sel, 0)?;
        let sst = a.field("tos", sel, 0).or_else(|_| a.field("ts", sel, 0))?;
        Ok(Environment {
            step,
            t,
            q,
            ps,
            sst,
            sea,
            sigma: a.sigma.clone(),
            air: Air {
                rd: a.planet.gas_constant,
                cp: a.planet.cp,
            },
            done: HashMap::new(),
        })
    }

    /// Compute [`Environment::at`] for `cells` now and drop the fields (a run's snapshots
    /// are then not all held at once); a cell asked for later has no environment.
    pub fn settle(&mut self, geo: &Geo, cells: &HashSet<usize>) {
        use rayon::prelude::*;
        if self.ps.is_empty() {
            return;
        }
        let todo: Vec<usize> = cells
            .iter()
            .copied()
            .filter(|k| !self.done.contains_key(k))
            .collect();
        let this = &*self;
        let found: Vec<(usize, (f64, f64, f64))> = todo
            .par_iter()
            .map(|&k| (k, this.compute(geo, k)))
            .collect();
        self.done.extend(found);
        for v in [&mut self.t, &mut self.q] {
            *v = Vec::new();
        }
        self.ps = Vec::new();
        self.sst = Vec::new();
        self.sea = Vec::new();
    }

    /// (potential intensity \[m/s\], χm) around cell `k`; PI 0 where no sea or none settles
    /// (or after [`Environment::settle`], for a cell it was not given).
    pub fn at(&mut self, geo: &Geo, k: usize) -> (f64, f64) {
        let r = self.full(geo, k);
        (r.0, r.1)
    }

    /// The surface pressure at the radius of the potential intensity's wind \[Pa\] around
    /// cell `k` ([`Pi::pm`]); 0 where [`Environment::at`] gives PI 0.
    pub fn pi_pressure(&mut self, geo: &Geo, k: usize) -> f64 {
        self.full(geo, k).2
    }

    fn full(&mut self, geo: &Geo, k: usize) -> (f64, f64, f64) {
        if let Some(&r) = self.done.get(&k) {
            return r;
        }
        if self.ps.is_empty() {
            return (0.0, f64::INFINITY, 0.0);
        }
        let r = self.compute(geo, k);
        self.done.insert(k, r);
        r
    }

    /// (PI, χm, the pressure at PI's radius of largest wind) around cell `k`, from the fields
    /// (which must still be held).
    fn compute(&self, geo: &Geo, k: usize) -> (f64, f64, f64) {
        let cells: Vec<usize> = geo
            .boxed(k, 3)
            .filter(|&q| self.sea[q] >= SEA_MIN)
            .collect();
        let r = if cells.is_empty() || self.sea[k] < SEA_MIN {
            (0.0, f64::INFINITY, 0.0)
        } else {
            let m =
                |f: &[f32]| cells.iter().map(|&q| f[q] as f64).sum::<f64>() / cells.len() as f64;
            let ps = m(&self.ps);
            let sst = m(&self.sst);
            let nlev = self.sigma.len();
            // the sounding from the ground up, down to 70 hPa (Bister & Emanuel 2002, ¶21)
            let mut p = Vec::new();
            let mut t = Vec::new();
            let mut r = Vec::new();
            for l in (0..nlev).rev() {
                let pl = self.sigma[l] * ps;
                if pl < 7000.0 {
                    break;
                }
                p.push(pl);
                t.push(m(&self.t[l]));
                let qq = m(&self.q[l]).max(1e-9);
                r.push(qq / (1.0 - qq));
            }
            let (pi, ppi) = self
                .air
                .potential_intensity(sst, ps, &p, &t, &r)
                .map_or((0.0, 0.0), |x| (x.vm, x.pm));
            // χm at σ = 0.6 (Komacek et al. 2020)
            let lm = (0..nlev)
                .min_by(|&x, &y| {
                    (self.sigma[x] - 0.6)
                        .abs()
                        .total_cmp(&(self.sigma[y] - 0.6).abs())
                })
                .unwrap_or(0);
            let pm = self.sigma[lm] * ps;
            let qm = m(&self.q[lm]).max(1e-9);
            let chi = self.air.chi_m(
                m(&self.t[lm]),
                pm,
                qm / (1.0 - qm),
                sst,
                ps,
                t[0],
                p[0],
                r[0],
            );
            (pi, chi, ppi)
        };
        r
    }
}

/// One point of a storm's track.
#[derive(Clone, Debug, PartialEq)]
pub struct TrackPoint {
    pub step: u64,
    pub vortex: Vortex,
    /// Potential intensity, ventilation index (Komacek et al. 2020, eqs. 1–3).
    pub pi: f64,
    pub vi: f64,
    /// The surface pressure at the potential intensity's radius of largest wind \[Pa\]
    /// ([`Pi::pm`], between the snapshots as `pi`); 0 where PI is 0.
    pub pi_psl: f64,
    /// Whether the genesis tests of Komacek et al. (2020, Table 1) pass here (means over
    /// [`GENESIS_WINDOW`]), and whether they have passed on this track by now.
    pub favourable: bool,
    pub born: bool,
    /// The drawn largest surface wind \[m/s\] (approaching its target, see [`GROW_RATE`]).
    pub vm: f64,
    /// Hart's B, its trailing [`HART_MEAN`] \[m\], where the run saves the thickness.
    pub hart: Option<f64>,
    /// How much of a tropical cyclone the low is \[0–1\]: the drawn storm's weight
    /// ([`tropical_weight`]).
    pub tropical: f64,
    /// The storm's drawn life is over: after genesis it was not tropical for longer than
    /// [`GAP_MAX`]; from then on the track is the model's own low, undrawn.
    pub over: bool,
    /// The point failed the warm-core test inside a gap that a track may bridge
    /// ([`GAP_MAX`]) between two points that passed it: treated as missing, as TempestExtremes
    /// treats a gap in a track, and drawn across ([`TrackPoint::tropical`] is then the
    /// weight interpolated in time between the two).
    pub bridged: bool,
}

/// How much of a tropical cyclone a low with this warm core \[K\] (and Hart's mean B \[m\],
/// where known) is: smoothstep(0, [`WARM_CORE`], warm) × (1 − smoothstep([`HART_B`] −
/// [`HART_RAMP`], [`HART_B`], B)). The drawn storm fades smoothly to nothing as its warm core
/// goes to zero (owner, 2026-12-18, ruling 1); the shape of the fade is **A**.
pub fn tropical_weight(warm: f64, hart: Option<f64>) -> f64 {
    let core = smoothstep(0.0, WARM_CORE, warm);
    let sym = hart.map_or(1.0, |b| 1.0 - smoothstep(HART_B - HART_RAMP, HART_B, b));
    core * sym
}

/// Hart's B \[m\] at point `i` of `points` (`dt` the model step \[s\]): the thickness right of
/// the motion over the last [`HART_MOTION`] (at the first point, to the next) less that
/// left of it, × h; None without thickness or motion.
fn hart_b(points: &[TrackPoint], i: usize, dt: f64) -> Option<f64> {
    let p = &points[i];
    let th = p.vortex.thick?;
    let s1 = p.step;
    let j = points[..i]
        .iter()
        .rposition(|q| (s1 - q.step) as f64 * dt >= HART_MOTION)
        .unwrap_or(0);
    let (a, b) = if j < i {
        (points[j].vortex.centre, p.vortex.centre)
    } else {
        (p.vortex.centre, points.get(i + 1)?.vortex.centre)
    };
    let m: [f64; 3] = std::array::from_fn(|q| b[q] - a[q]);
    let c = p.vortex.centre;
    // right of the motion: m × up
    let right = [
        m[1] * c[2] - m[2] * c[1],
        m[2] * c[0] - m[0] * c[2],
        m[0] * c[1] - m[1] * c[0],
    ];
    if dot(right, right) == 0.0 {
        return None;
    }
    let (e, n) = east_north(c);
    let (mut r, mut l, mut nr, mut nl) = (0.0, 0.0, 0, 0);
    for (k, &t) in th.iter().enumerate() {
        let az = (k as f64 + 0.5) / HART_BINS as f64 * std::f64::consts::TAU;
        let d: [f64; 3] = std::array::from_fn(|q| az.cos() * e[q] + az.sin() * n[q]);
        if !t.is_finite() {
            continue;
        }
        if dot(d, right) > 0.0 {
            r += t as f64;
            nr += 1;
        } else {
            l += t as f64;
            nl += 1;
        }
    }
    if nr == 0 || nl == 0 {
        return None;
    }
    let h = if c[2] >= 0.0 { 1.0 } else { -1.0 };
    Some(h * (r / nr as f64 - l / nl as f64))
}

/// A model vortex followed through the saved hours.
#[derive(Clone, Debug, PartialEq)]
pub struct Track {
    pub id: u32,
    pub points: Vec<TrackPoint>,
}

impl Track {
    /// Whether the invented storm is drawn at point `i`: once the environment has allowed a
    /// storm on this track, while the low is tropical ([`TrackPoint::tropical`] above 0, its
    /// drawn life not over) and the drawn wind is above the model's own.
    pub fn drawn(&self, i: usize) -> bool {
        let p = &self.points[i];
        p.born && !p.over && p.tropical > 0.0 && p.vm > p.vortex.wind
    }

    /// The drawn largest surface wind at point `i` \[m/s\]: the model's own, and the storm's
    /// excess over it in proportion to [`TrackPoint::tropical`].
    pub fn drawn_wind(&self, i: usize) -> f64 {
        let p = &self.points[i];
        p.vortex.wind + p.tropical * (p.vm - p.vortex.wind)
    }
}

/// Follow the model's vortices through the hours `steps` (`dt` the model step \[s\]) and give
/// each track its drawn intensity. `envs` are the 5-daily environments in time order; the
/// potential intensity and χm are interpolated linearly in time between them.
pub fn tracks(
    geo: &Geo,
    hours: &[(u64, Vec<Vortex>)],
    envs: &mut [Environment],
    dt: f64,
) -> Vec<Track> {
    let mut done = follow(geo, hours, envs, dt);
    done.retain(|t| (0..t.points.len()).any(|i| t.drawn(i)));
    done
}

/// Every track of the model's vortices, also those on which no storm is drawn (for the
/// listing: why a vortex never became a storm).
pub fn all_tracks(
    geo: &Geo,
    hours: &[(u64, Vec<Vortex>)],
    envs: &mut [Environment],
    dt: f64,
) -> Vec<Track> {
    follow(geo, hours, envs, dt)
}

/// Follow the model's vortices and give each track its drawn intensity (see [`tracks`]), in
/// the order of their ids.
fn follow(
    geo: &Geo,
    hours: &[(u64, Vec<Vortex>)],
    envs: &mut [Environment],
    dt: f64,
) -> Vec<Track> {
    let mut done: Vec<Track> = Vec::new();
    let mut open: Vec<Track> = Vec::new();
    let mut next_id = 0u32;
    for (step, vs) in hours {
        let mut used = vec![false; vs.len()];
        let mut keep = Vec::new();
        for mut t in open.drain(..) {
            let last = t.points.last().expect("tracks have points");
            let gap = (step - last.step) as f64 * dt;
            if gap > GAP_MAX {
                // lost for longer than a track bridges (also where saved hours are missing)
                done.push(t);
                continue;
            }
            let reach = (TRACK_SPEED * gap).min(TRACK_REACH) / geo.radius;
            let reach = reach.max(2.5 * std::f64::consts::PI / geo.nlat as f64);
            let c = last.vortex.centre;
            let best = vs
                .iter()
                .enumerate()
                .filter(|(i, v)| !used[*i] && v.sense == t.points[0].vortex.sense)
                .map(|(i, v)| (i, angle(c, v.centre)))
                .filter(|(_, d)| *d <= reach)
                .min_by(|a, b| a.1.total_cmp(&b.1));
            if let Some((i, _)) = best {
                used[i] = true;
                let p = point(geo, envs, *step, vs[i]);
                t.points.push(p);
                keep.push(t);
            } else if gap < GAP_MAX {
                keep.push(t);
            } else {
                done.push(t);
            }
        }
        open = keep;
        // only a full vortex starts a track (the others only continue one)
        for (i, v) in vs.iter().enumerate() {
            if !used[i] && v.full {
                let p = point(geo, envs, *step, *v);
                open.push(Track {
                    id: next_id,
                    points: vec![p],
                });
                next_id += 1;
            }
        }
    }
    done.extend(open);
    for t in done.iter_mut() {
        intensify(t, dt);
    }
    done.sort_by_key(|t| t.id);
    done
}

/// The great-circle angle between two unit vectors.
pub fn angle(a: [f64; 3], b: [f64; 3]) -> f64 {
    let c = [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ];
    let s = (c[0] * c[0] + c[1] * c[1] + c[2] * c[2]).sqrt();
    s.atan2(a[0] * b[0] + a[1] * b[1] + a[2] * b[2])
}

fn point(geo: &Geo, envs: &mut [Environment], step: u64, v: Vortex) -> TrackPoint {
    let (pi, chi) = env_at(geo, envs, step, v.cell);
    let vi = ventilation_index(v.shear, chi, pi);
    let pi_psl = pi_pressure_at(geo, envs, step, v.cell);
    TrackPoint {
        step,
        vortex: v,
        pi,
        vi,
        pi_psl,
        favourable: false,
        born: false,
        vm: v.wind,
        hart: None,
        tropical: 0.0,
        over: false,
        bridged: false,
    }
}

/// Genesis and the drawn intensity along a track. Genesis: the means over the last
/// [`GENESIS_WINDOW`] of PI, VI and |η| pass the tests of Komacek et al. (2020, Table 1)
/// over open sea for the whole window. From then on the drawn largest wind approaches the
/// ventilated PI (surface: × [`SURFACE_FACTOR`]) over sea and 0 over land or ice, at the
/// observed average rates of Emanuel (2000): up at [`GROW_RATE`], down at [`DECAY_RATE`] over
/// sea and [`LAND_RATE`] over land or ice (owner, storm checkpoint, ruling 3, question 134
/// option b); before it, it is the model's own. Last, the warm-core gaps are bridged
/// ([`TrackPoint::bridged`]).
fn intensify(t: &mut Track, dt: f64) {
    let n = t.points.len();
    // Hart's B and its trailing mean, then how tropical each point is
    let raw: Vec<Option<f64>> = (0..n).map(|i| hart_b(&t.points, i, dt)).collect();
    for i in 0..n {
        let s1 = t.points[i].step;
        let win: Vec<f64> = (0..=i)
            .filter(|&j| (s1 - t.points[j].step) as f64 * dt < HART_MEAN)
            .filter_map(|j| raw[j])
            .collect();
        let p = &mut t.points[i];
        p.hart = (!win.is_empty()).then(|| win.iter().sum::<f64>() / win.len() as f64);
        p.tropical = tropical_weight(p.vortex.warm, p.hart);
    }
    let mut born = false;
    let mut over = false;
    let mut last_tropical = 0;
    for i in 0..n {
        let s1 = t.points[i].step;
        let span = (s1 - t.points[0].step) as f64 * dt;
        let win: Vec<&TrackPoint> = t.points[..=i]
            .iter()
            .filter(|p| (s1 - p.step) as f64 * dt <= GENESIS_WINDOW)
            .collect();
        let m = win.len() as f64;
        let pi = win.iter().map(|p| p.pi).sum::<f64>() / m;
        let vi = win.iter().map(|p| p.vi.min(1e3)).sum::<f64>() / m;
        let eta = win.iter().map(|p| p.vortex.eta.abs()).sum::<f64>() / m;
        let sea = win.iter().all(|p| p.vortex.sea >= SEA_MIN);
        // a full vortex throughout the window (Bengtsson et al. 2007: the criteria for 1 day)
        let full = win.iter().all(|p| p.vortex.full);
        let fav =
            span >= GENESIS_WINDOW && sea && full && pi >= PI_MIN && vi <= VI_MAX && eta >= ETA_MIN;
        t.points[i].favourable = fav;
        if fav && !born {
            last_tropical = s1;
        }
        born |= fav;
        t.points[i].born = born;
        // the drawn life ends when the low has not been tropical for longer than a track
        // bridges; a storm tropical again within that is drawn again, with no new genesis
        // (a storm tropical again only after longer is not drawn again either: the gap is
        // measured on the point that ends it too)
        if born && !over {
            if (s1 - last_tropical) as f64 * dt > GAP_MAX {
                over = true;
            } else if t.points[i].tropical > 0.0 {
                last_tropical = s1;
            }
        }
        t.points[i].over = over;
        if i == 0 || !t.points[i - 1].born {
            t.points[i].vm = t.points[i].vortex.wind;
            continue;
        }
        let gap = (s1 - t.points[i - 1].step) as f64 * dt;
        let p = &t.points[i];
        let over_sea = p.vortex.sea >= SEA_MIN;
        let target = if over_sea {
            SURFACE_FACTOR * ventilated_pi(p.pi, p.vi)
        } else {
            0.0
        };
        let prev = t.points[i - 1].vm;
        t.points[i].vm = if target > prev {
            (prev + GROW_RATE * gap).min(target)
        } else {
            let rate = if over_sea { DECAY_RATE } else { LAND_RATE };
            (prev - rate * gap).max(target)
        };
    }
    // the warm-core gaps: points that failed the test between two that passed it, within a
    // drawn life (so within GAP_MAX), are treated as missing and drawn across
    let pass = |p: &TrackPoint| p.born && !p.over && p.tropical > 0.0;
    let mut i = 0;
    while i < n {
        if !(t.points[i].born && !t.points[i].over && t.points[i].tropical <= 0.0) {
            i += 1;
            continue;
        }
        let j = i;
        while i < n && t.points[i].born && !t.points[i].over && t.points[i].tropical <= 0.0 {
            i += 1;
        }
        if j == 0 || i == n || !pass(&t.points[j - 1]) || !pass(&t.points[i]) {
            continue;
        }
        let (a, b) = (&t.points[j - 1], &t.points[i]);
        let (sa, sb, wa, wb) = (a.step as f64, b.step as f64, a.tropical, b.tropical);
        for p in &mut t.points[j..i] {
            let x = (p.step as f64 - sa) / (sb - sa);
            p.tropical = wa + (wb - wa) * x;
            p.bridged = true;
        }
    }
}

/// PI and χm at `step` around cell `k`, linear in time between the snapshots before and after.
fn env_at(geo: &Geo, envs: &mut [Environment], step: u64, k: usize) -> (f64, f64) {
    if envs.is_empty() {
        return (0.0, f64::INFINITY);
    }
    let i = envs.partition_point(|e| e.step <= step);
    if i == 0 {
        return envs[0].at(geo, k);
    }
    if i >= envs.len() {
        return envs[envs.len() - 1].at(geo, k);
    }
    let (s0, s1) = (envs[i - 1].step, envs[i].step);
    let w = (step - s0) as f64 / (s1 - s0).max(1) as f64;
    let a = envs[i - 1].at(geo, k);
    let b = envs[i].at(geo, k);
    let chi = if a.1.is_finite() && b.1.is_finite() {
        a.1 + w * (b.1 - a.1)
    } else {
        f64::INFINITY
    };
    (a.0 + w * (b.0 - a.0), chi)
}

/// [`Environment::pi_pressure`] at `step`, between the snapshots as [`env_at`]; 0 if either
/// snapshot has no PI there.
fn pi_pressure_at(geo: &Geo, envs: &mut [Environment], step: u64, k: usize) -> f64 {
    if envs.is_empty() {
        return 0.0;
    }
    let i = envs.partition_point(|e| e.step <= step);
    if i == 0 || i >= envs.len() {
        let j = i.min(envs.len() - 1);
        return envs[j].pi_pressure(geo, k);
    }
    let (s0, s1) = (envs[i - 1].step, envs[i].step);
    let w = (step - s0) as f64 / (s1 - s0).max(1) as f64;
    let a = envs[i - 1].pi_pressure(geo, k);
    let b = envs[i].pi_pressure(geo, k);
    if a > 0.0 && b > 0.0 {
        a + w * (b - a)
    } else {
        0.0
    }
}

/// The land fraction of the run's cells (its `land` snapshot; none: all sea).
pub fn land_of(a: &mut RunArchive) -> Vec<f64> {
    let n = a.grid.len();
    let step = a.snapshots.get("land").and_then(|s| s.first()).copied();
    step.and_then(|st| {
        a.field(
            "land",
            TimeSel::Snapshot {
                step: st,
                anomaly: false,
            },
            0,
        )
        .ok()
    })
    .map_or_else(|| vec![0.0; n], |f| f.iter().map(|&x| x as f64).collect())
}

/// The run's hours with everything storms need, in order.
pub fn hour_steps(a: &RunArchive) -> Vec<u64> {
    a.snapshot_steps(&HOURLY)
}

/// The tracks of the whole run: its vortices hour by hour, the environment of its 5-daily
/// snapshots, the intensities (see [`tracks`]).
pub fn find(a: &mut RunArchive) -> Result<Vec<Track>, String> {
    find_with(a, false)
}

/// The tracks of the whole run, also those on which no storm is drawn ([`all_tracks`]).
pub fn find_all(a: &mut RunArchive) -> Result<Vec<Track>, String> {
    find_with(a, true)
}

fn find_with(a: &mut RunArchive, all: bool) -> Result<Vec<Track>, String> {
    let geo = Geo::new(a);
    let land = land_of(a);
    let steps = hour_steps(a);
    if steps.is_empty() {
        return Err("storms need the hourly weather stream (psl, uas, vas, u850, v850, t250, u250, v250, tas)".into());
    }
    let mut hours = Vec::with_capacity(steps.len());
    for &st in &steps {
        let h = Hour::read(a, st)?;
        hours.push((st, trackable(&geo, &h, &land)));
    }
    let env_steps: Vec<u64> = a
        .snapshot_steps(&["t", "q", "ps"])
        .into_iter()
        .filter(|&s| a.weather_sample("t", s).is_none())
        .collect();
    // the cells each snapshot is asked about: every vortex of the hours it brackets (as
    // `env_at` brackets them)
    let mut need: Vec<HashSet<usize>> = vec![HashSet::new(); env_steps.len()];
    for (st, vs) in &hours {
        if env_steps.is_empty() {
            break;
        }
        let i = env_steps.partition_point(|&e| e <= *st);
        let idx = [i.saturating_sub(1), i.min(env_steps.len() - 1)];
        for v in vs {
            for &j in &idx {
                need[j].insert(v.cell);
            }
        }
    }
    let mut envs = Vec::new();
    for (j, st) in env_steps.into_iter().enumerate() {
        let ice = a
            .field(
                "sic",
                TimeSel::Snapshot {
                    step: st,
                    anomaly: false,
                },
                0,
            )
            .ok();
        let sea = (0..land.len())
            .map(|k| {
                let i = ice.as_ref().map_or(0.0, |s| (s[k] as f64).clamp(0.0, 1.0));
                (1.0 - land[k].clamp(0.0, 1.0)) * (1.0 - i)
            })
            .collect();
        let mut e = Environment::read(a, st, sea)?;
        e.settle(&geo, &need[j]);
        envs.push(e);
    }
    Ok(if all {
        all_tracks(&geo, &hours, &mut envs, a.dt)
    } else {
        tracks(&geo, &hours, &mut envs, a.dt)
    })
}

/// One point of a track: the model vortex, its genesis tests and, where an invented storm is
/// drawn, that storm as every map of that hour draws it (a listing of a run's storms,
/// `toyclim storms`; a record, never an input of the model or a score).
#[derive(Clone, Debug, PartialEq)]
pub struct Listed {
    pub id: u32,
    pub step: u64,
    /// Month of the run's calendar (0-based, [`RunArchive::month_of_step`]).
    pub month: usize,
    /// Latitude and longitude of the centre \[°\] (longitude −180 to 180).
    pub lat: f64,
    pub lon: f64,
    /// Whether the storm is drawn here ([`Track::drawn`]), whether the genesis tests pass
    /// (24 h means) and whether they have passed on the track by now.
    pub drawn: bool,
    pub favourable: bool,
    pub born: bool,
    /// The drawn largest surface wind \[m/s\] ([`Track::drawn_wind`]; before genesis the
    /// model's own), the radius of the storm's largest wind, its outer radius and the radius
    /// of its 12 m/s wind \[m\] (from its profile; NaN where not drawn).
    pub vm: f64,
    pub rm: f64,
    pub r0: f64,
    pub r12: f64,
    /// The track's own strength before the tropical weight \[m/s\] ([`TrackPoint::vm`]), the
    /// weight, Hart's mean B \[m\] (NaN without the thickness) and whether the drawn life is
    /// over.
    pub vm_track: f64,
    pub tropical: f64,
    pub hart: f64,
    pub over: bool,
    /// The radius of the 17.5 m/s wind of the first profile \[m\] and Chavas & Knaff's radius
    /// of largest wind from it \[m\] ([`storm_sized`]; NaN where not used).
    pub r17: f64,
    pub rm_ck: f64,
    /// Drawn across a warm-core gap ([`TrackPoint::bridged`]).
    pub bridged: bool,
    /// The model's sea-level pressure around the storm, the mean over the 800–1000 km
    /// annulus of Knaff & Zehr's (2007) environmental pressure \[Pa\] (NaN where not drawn).
    pub penv: f64,
    /// Drawn central sea-level pressure (before the closure; NaN where not drawn) and the
    /// model's own there \[Pa\].
    pub psl: f64,
    pub psl_model: f64,
    /// The model vortex's own largest surface wind \[m/s\].
    pub wind_model: f64,
    /// Potential intensity \[m/s\], ventilation index, |η850| \[1/s\], fraction of open sea,
    /// deep shear \[m/s\] (this hour's, not the 24 h means of the tests).
    pub pi: f64,
    pub vi: f64,
    pub eta: f64,
    pub sea: f64,
    pub shear: f64,
    /// The vortex's warm core at 250 hPa \[K\] and its relative vorticity at 850 hPa and the
    /// upper level \[1/s\] ([`Vortex`]).
    pub warm: f64,
    pub zeta: f64,
    pub zeta_up: f64,
    /// The potential intensity's surface pressure at its radius of largest wind \[Pa\]
    /// ([`TrackPoint::pi_psl`]): the drawn pressure inside that radius may be lower.
    pub pi_psl: f64,
}

/// Every point of `tracks` in the run `a`, in time order; at drawn points the storm, as
/// [`layer_at`] draws it ([`storm`] on `dg`). A drawn point whose profile cannot be made is
/// listed as not drawn (the maps leave it out).
pub fn listing(
    a: &mut RunArchive,
    dg: &super::DetailGrid,
    tracks: &[Track],
) -> Result<Vec<Listed>, String> {
    let mut steps: Vec<u64> = tracks
        .iter()
        .flat_map(|t| t.points.iter().map(|p| p.step))
        .collect();
    steps.sort_unstable();
    steps.dedup();
    let mut out = Vec::new();
    for st in steps {
        let h = HourStorms::read(a, st, tracks)?;
        for t in tracks {
            let Some(i) = t.points.iter().position(|p| p.step == st) else {
                continue;
            };
            let p = &t.points[i];
            let sized = h
                .as_ref()
                .filter(|_| t.drawn(i))
                .and_then(|h| storm_sized(dg, &h.geo, &h.hour, t.id, p, h.air));
            let (r17, rm_ck) = sized.as_ref().map_or((f64::NAN, f64::NAN), |x| (x.1, x.2));
            let s = sized.map(|x| x.0);
            let c = p.vortex.centre;
            let nan = f64::NAN;
            out.push(Listed {
                id: t.id,
                step: st,
                month: a.month_of_step(st),
                lat: c[2].clamp(-1.0, 1.0).asin().to_degrees(),
                lon: c[1].atan2(c[0]).to_degrees(),
                drawn: s.is_some(),
                favourable: p.favourable,
                born: p.born,
                vm: t.drawn_wind(i),
                rm: s.as_ref().map_or(nan, |s| s.rm),
                r0: s.as_ref().map_or(nan, |s| s.r0),
                r12: match (&s, &h) {
                    (Some(s), Some(h)) => drawn_r12(dg, h, s),
                    _ => nan,
                },
                vm_track: p.vm,
                r17,
                rm_ck,
                bridged: p.bridged,
                tropical: p.tropical,
                hart: p.hart.unwrap_or(nan),
                over: p.over,
                penv: match (&s, &h) {
                    (Some(_), Some(h)) => {
                        let rs: Vec<f64> = (0..=4).map(|i| 800e3 + 50e3 * i as f64).collect();
                        let ring = rings(
                            dg,
                            c,
                            p.vortex.sense,
                            h.geo.radius,
                            &rs,
                            None,
                            Some(&h.hour.psl),
                        );
                        ring.iter().map(|x| x[2]).sum::<f64>() / ring.len() as f64
                    }
                    _ => nan,
                },
                psl: s.as_ref().map_or(nan, |s| s.psl),
                psl_model: p.vortex.psl,
                wind_model: p.vortex.wind,
                pi: p.pi,
                vi: p.vi,
                eta: p.vortex.eta,
                sea: p.vortex.sea,
                shear: p.vortex.shear,
                warm: p.vortex.warm,
                zeta: p.vortex.zeta,
                zeta_up: p.vortex.zeta_up,
                pi_psl: p.pi_psl,
            });
        }
    }
    Ok(out)
}

/// Why each track on which a storm is drawn ends before the run does (the diagnostic of
/// question 117), at the first saved hour beyond the gap a track may bridge ([`GAP_MAX`]),
/// within the reach the tracks use: `taken` (a vortex it could follow is there, followed by
/// another track), `beyond reach` (one within twice the reach), else what the deepest
/// pressure minimum within reach lacks (`weak vorticity`, `anticyclonic`, `other sense`), or
/// `no minimum`.
pub fn end_reasons(a: &mut RunArchive, tracks: &[Track]) -> Result<HashMap<u32, String>, String> {
    let geo = Geo::new(a);
    let land = land_of(a);
    let steps = hour_steps(a);
    let mut out = HashMap::new();
    let mut ends: Vec<(u64, &Track)> = tracks
        .iter()
        .filter(|t| (0..t.points.len()).any(|i| t.drawn(i)))
        .filter_map(|t| {
            let last = t.points.last()?.step;
            // the first hour after the gap a track may bridge
            let i = steps.partition_point(|&s| (s - last.min(s)) as f64 * a.dt < GAP_MAX);
            steps.get(i).map(|&next| (next, t))
        })
        .collect();
    ends.sort_by_key(|e| e.0);
    type Cached = (u64, Hour, Vec<f64>, Vec<f64>, Vec<Vortex>);
    let mut cached: Option<Cached> = None;
    for (next, t) in ends {
        if cached.as_ref().is_none_or(|c| c.0 != next) {
            let h = Hour::read(a, next)?;
            let z = geo.vorticity(&h.u850, &h.v850);
            let u = geo.vorticity(&h.uup, &h.vup);
            let tr = trackable(&geo, &h, &land);
            cached = Some((next, h, z, u, tr));
        }
        let (_, h, zeta, up, tr) = cached.as_ref().expect("read above");
        let last = t.points.last().expect("tracks have points");
        let gap = (next - last.step) as f64 * a.dt;
        let reach = ((TRACK_SPEED * gap).min(TRACK_REACH) / geo.radius)
            .max(2.5 * std::f64::consts::PI / geo.nlat as f64);
        let c = last.vortex.centre;
        let sense = t.points[0].vortex.sense;
        let found = |within: f64| {
            tr.iter()
                .any(|v| v.sense == sense && angle(c, v.centre) <= within)
        };
        let why = if found(reach) {
            "taken".to_string()
        } else if found(2.0 * reach) {
            "beyond reach".to_string()
        } else {
            let deepest = (0..geo.nlat * geo.nlon)
                .filter(|&k| angle(c, geo.xyz(k)) <= reach)
                .filter_map(|k| measure(&geo, h, &land, zeta, up, k))
                .min_by(|a, b| a.psl.total_cmp(&b.psl));
            match deepest {
                None => "no minimum".to_string(),
                Some(v) if !cyclonic(&geo, &v) => "anticyclonic".to_string(),
                Some(v) if v.sense != sense => "other sense".to_string(),
                Some(v) => format!("weak vorticity {:.1e}", v.zeta.abs()),
            }
        };
        out.insert(t.id, why);
    }
    Ok(out)
}

/// Whether the run saves the 900–600 hPa thickness hourly ([`THICKNESS_FIELD`]): Hart's
/// test is on.
pub fn has_thickness(a: &RunArchive) -> bool {
    hour_steps(a).first().is_some_and(|&st| {
        let sel = TimeSel::Snapshot {
            step: st,
            anomaly: false,
        };
        a.has(THICKNESS_FIELD, sel) || THICKNESS_PAIR.iter().all(|v| a.has(v, sel))
    })
}

/// The listing of the run in `a` as CSV (`toyclim storms`, `tools/storm_stats.py`): '#' lines
/// with the run's step, year and span \[s\], then one line per point of every track of the
/// model's vortices ([`find_all`]; km and hPa).
pub fn listing_csv(a: &mut RunArchive, run: &str) -> Result<String, String> {
    let tracks = find_all(a)?;
    let ends = end_reasons(a, &tracks)?;
    let dg = super::DetailGrid::new(&a.grid, super::VIEWER_SUB);
    let rows = listing(a, &dg, &tracks)?;
    let steps = hour_steps(a);
    let span = match (steps.first(), steps.last()) {
        (Some(&f), Some(&l)) => (l - f) as f64 * a.dt,
        _ => 0.0,
    };
    let mut s = format!(
        "# run = {run}\n# dt_s = {}\n# year_s = {}\n# span_s = {span}\n# hours = {}\n# tracks = {}\n# hart = {}\n",
        a.dt,
        a.orbit.year,
        steps.len(),
        tracks.len(),
        if has_thickness(a) {
            "on"
        } else {
            "off (no thk900_600, nor phi600 and phi900, saved hourly: warm core alone)"
        }
    );
    s.push_str(concat!(
        "id,step,month,lat,lon,drawn,favourable,born,vm,rm_km,r0_km,psl_hpa,psl_model_hpa,",
        "wind_model,pi,vi,eta,sea,shear,warm,zeta,zeta_up,pi_psl_hpa,r12_km,vm_track,tropical,",
        "hart_m,over,penv_hpa,r17_km,rm_ck22_km,bridged,end\n"
    ));
    for r in &rows {
        s.push_str(&format!(
            "{},{},{},{:.3},{:.3},{},{},{},{:.2},{:.1},{:.1},{:.2},{:.2},{:.2},{:.2},{:.4},{:.3e},{:.3},{:.2},{:.2},{:.3e},{:.3e},{:.1},{:.1},{:.2},{:.3},{:.1},{},{:.2},{:.1},{:.1},{},{}\n",
            r.id,
            r.step,
            r.month,
            r.lat,
            r.lon,
            u8::from(r.drawn),
            u8::from(r.favourable),
            u8::from(r.born),
            r.vm,
            r.rm / 1e3,
            r.r0 / 1e3,
            r.psl / 100.0,
            r.psl_model / 100.0,
            r.wind_model,
            r.pi,
            r.vi,
            r.eta,
            r.sea,
            r.shear,
            r.warm,
            r.zeta,
            r.zeta_up,
            if r.pi_psl > 0.0 { r.pi_psl / 100.0 } else { f64::NAN },
            r.r12 / 1e3,
            r.vm_track,
            r.tropical,
            r.hart,
            u8::from(r.over),
            r.penv / 100.0,
            r.r17 / 1e3,
            r.rm_ck / 1e3,
            u8::from(r.bridged),
            // why a storm's track ends, on its last point
            ends.get(&r.id)
                .filter(|_| tracks
                    .iter()
                    .find(|t| t.id == r.id)
                    .and_then(|t| t.points.last())
                    .is_some_and(|p| p.step == r.step))
                .map_or("", |s| s.as_str())
        ));
    }
    Ok(s)
}

/// The drawn storm's mark on the pattern g (rain, cloud, cloud water and brightness follow g,
/// with every cell's totals kept by the drawing's fits): spiral bands, an eyewall at rm and
/// a clear eye, faded in over the outer radius, as the prototype of
/// `tools/detail_prototype.py` (`swirl`) with the storm's own radii. Shapes are **A**: bands
/// along logarithmic spirals at the inflow angle [`INFLOW`], two arms; eye radius 0.6 rm;
/// bands fade in from 17 m/s to 33 m/s and the eye from 30 to 40 m/s of largest surface wind;
/// the bands turn once a day.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Swirl {
    pub centre: [f64; 3],
    pub sense: f64,
    /// Radius of the largest wind and outer radius \[rad of the sphere\].
    pub rm: f64,
    pub r0: f64,
    /// Weights of the bands and of the eye \[0–1\].
    pub bands: f64,
    pub eye: f64,
    /// Turn of the bands \[rad\].
    pub phase: f64,
}

/// Number of f64 numbers of a [`Swirl`] (for the viewer's uniforms and the saved hour).
pub const SWIRL_LEN: usize = 9;

fn smoothstep(a: f64, b: f64, x: f64) -> f64 {
    let t = ((x - a) / (b - a)).clamp(0.0, 1.0);
    t * t * (3.0 - 2.0 * t)
}

impl Swirl {
    /// The swirl of `s` at model time `time` \[s\] on a planet of radius `radius` \[m\].
    pub fn of(s: &Storm, time: f64, radius: f64) -> Swirl {
        let day = (time / 86400.0).rem_euclid(1.0);
        Swirl {
            centre: s.centre,
            sense: s.sense,
            rm: s.rm / radius,
            r0: s.r0 / radius,
            bands: smoothstep(17.0, 33.0, s.vm),
            eye: smoothstep(30.0, 40.0, s.vm),
            phase: s.sense * std::f64::consts::TAU * day,
        }
    }

    pub fn to_array(&self) -> [f64; SWIRL_LEN] {
        let c = self.centre;
        [
            c[0], c[1], c[2], self.sense, self.rm, self.r0, self.bands, self.eye, self.phase,
        ]
    }

    pub fn from_array(a: [f64; SWIRL_LEN]) -> Swirl {
        Swirl {
            centre: [a[0], a[1], a[2]],
            sense: a[3],
            rm: a[4],
            r0: a[5],
            bands: a[6],
            eye: a[7],
            phase: a[8],
        }
    }
}

/// g at the unit vector `x` with the swirls drawn in.
pub fn swirl_g(g: f64, x: [f64; 3], sw: &[Swirl]) -> f64 {
    let mut g = g;
    for s in sw {
        let r = angle(s.centre, x);
        if r >= 0.5 * s.r0 * 1.6 || s.bands <= 0.0 {
            continue;
        }
        let (e, n) = east_north(s.centre);
        let th = dot(x, n).atan2(dot(x, e));
        let rho = r / s.rm.max(1e-9);
        let arms = (2.0 * (th * s.sense - (rho + 0.05).ln() / INFLOW.tan() - s.phase)).cos();
        let br = 0.25 * s.r0;
        let shape = 0.9 * s.eye * (-((rho - 1.0) / 0.5).powi(2)).exp()
            + 0.55 * arms * (-((r - br) / br).powi(2)).exp()
            - 2.5 * s.eye * (-(rho / 0.6).powi(4)).exp();
        let k = s.bands * (-(r / (0.5 * s.r0)).powi(4)).exp();
        g = g * (1.0 - 0.65 * k) + shape * k;
    }
    g
}

/// Columns of a storm's table ([`Storm::table`]): what the storm adds to the model's
/// surface wind (tangential, radial outward), to its 850 hPa wind (tangential) \[m/s\] and to
/// its sea-level pressure \[Pa\], each already times [`taper`], before the cell closure.
pub const COLS: usize = 4;

/// One invented storm at one moment: the object every map of that moment reads.
#[derive(Clone, Debug, PartialEq)]
pub struct Storm {
    pub id: u32,
    /// Unit vector of the centre.
    pub centre: [f64; 3],
    /// +1 anticlockwise seen from above.
    pub sense: f64,
    /// The storm's largest surface wind \[m/s\] faded with its tropical weight w (vm × w; the
    /// swirl's bands and eye follow it), its radius and the outer radius \[m\]. At w < 1 the
    /// drawn wind, which the listing reports ([`Track::drawn_wind`]), is larger by (1 − w) × the
    /// model's own wind.
    pub vm: f64,
    pub rm: f64,
    pub r0: f64,
    /// Central sea-level pressure \[Pa\] as drawn (before the closure).
    pub psl: f64,
    /// [`COLS`] values at each of [`Profile::N`] + 1 radii from 0 to r0.
    pub table: Vec<[f64; COLS]>,
}

impl Storm {
    /// The table at radius `r` \[m\] (linear; 0 beyond r0).
    pub fn at(&self, r: f64) -> [f64; COLS] {
        if !(0.0..self.r0).contains(&r) {
            return [0.0; COLS];
        }
        let n = self.table.len() - 1;
        let x = r / self.r0 * n as f64;
        let i = (x as usize).min(n - 1);
        let w = x - i as f64;
        let (a, b) = (self.table[i], self.table[i + 1]);
        std::array::from_fn(|c| a[c] * (1.0 - w) + b[c] * w)
    }
}

/// What the storms add at a point: surface and 850 hPa wind (east, north) \[m/s\], sea-level
/// pressure \[Pa\], and Σ χ (0 where no storm reaches).
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Added {
    pub sfc: [f64; 2],
    pub w850: [f64; 2],
    pub psl: f64,
    pub chi: f64,
}

/// The storms of one moment and the constants that keep every model cell's mean wind and
/// pressure the model's (rule 1 of `docs/plans/fine-detail.md`, ruling 7 of question 114).
#[derive(Clone, Debug, Default, PartialEq)]
pub struct StormLayer {
    /// The storms drawn at this moment (none: the layer changes nothing).
    pub storms: Vec<Storm>,
    /// Per cell: the mean of [`Added`] over the cell's region divided by the mean of χ there
    /// (surface east, north, 850 east, north, pressure); taken off times χ.
    pub closure: Vec<[f64; 5]>,
}

impl StormLayer {
    /// The swirls of the layer's storms at model time `time`.
    pub fn swirls(&self, time: f64, radius: f64) -> Vec<Swirl> {
        self.storms
            .iter()
            .map(|s| Swirl::of(s, time, radius))
            .collect()
    }

    /// The layer as bytes (storms with their tables; the closure of the cells it touches).
    pub fn write(&self, out: &mut Vec<u8>) {
        let put = |out: &mut Vec<u8>, x: f64| out.extend_from_slice(&x.to_le_bytes());
        out.extend_from_slice(&(self.storms.len() as u64).to_le_bytes());
        for s in &self.storms {
            out.extend_from_slice(&s.id.to_le_bytes());
            for x in [
                s.centre[0],
                s.centre[1],
                s.centre[2],
                s.sense,
                s.vm,
                s.rm,
                s.r0,
                s.psl,
            ] {
                put(out, x);
            }
            out.extend_from_slice(&(s.table.len() as u64).to_le_bytes());
            for row in &s.table {
                for x in row {
                    put(out, *x);
                }
            }
        }
        out.extend_from_slice(&(self.closure.len() as u64).to_le_bytes());
        let used: Vec<usize> = (0..self.closure.len())
            .filter(|&k| self.closure[k] != [0.0; 5])
            .collect();
        out.extend_from_slice(&(used.len() as u64).to_le_bytes());
        for k in used {
            out.extend_from_slice(&(k as u64).to_le_bytes());
            for x in self.closure[k] {
                put(out, x);
            }
        }
    }

    /// [`StormLayer::write`] read back; None if the bytes end early.
    pub fn read(take: &mut dyn FnMut(usize) -> Option<Vec<u8>>) -> Option<StormLayer> {
        let u64_ = |t: &mut dyn FnMut(usize) -> Option<Vec<u8>>| -> Option<u64> {
            Some(u64::from_le_bytes(t(8)?.try_into().ok()?))
        };
        let f64_ = |t: &mut dyn FnMut(usize) -> Option<Vec<u8>>| -> Option<f64> {
            Some(f64::from_le_bytes(t(8)?.try_into().ok()?))
        };
        let ns = u64_(take)? as usize;
        let mut storms = Vec::with_capacity(ns.min(1024));
        for _ in 0..ns {
            let id = u32::from_le_bytes(take(4)?.try_into().ok()?);
            let mut v = [0.0; 8];
            for x in &mut v {
                *x = f64_(take)?;
            }
            let nt = u64_(take)? as usize;
            let mut table = Vec::with_capacity(nt.min(1 << 16));
            for _ in 0..nt {
                let mut row = [0.0; COLS];
                for x in &mut row {
                    *x = f64_(take)?;
                }
                table.push(row);
            }
            storms.push(Storm {
                id,
                centre: [v[0], v[1], v[2]],
                sense: v[3],
                vm: v[4],
                rm: v[5],
                r0: v[6],
                psl: v[7],
                table,
            });
        }
        let n = u64_(take)? as usize;
        let mut closure = vec![[0.0; 5]; n.min(1 << 26)];
        let used = u64_(take)? as usize;
        for _ in 0..used {
            let k = u64_(take)? as usize;
            let mut c = [0.0; 5];
            for x in &mut c {
                *x = f64_(take)?;
            }
            *closure.get_mut(k)? = c;
        }
        Some(StormLayer { storms, closure })
    }
}

/// East and north unit vectors at x.
pub fn east_north(x: [f64; 3]) -> ([f64; 3], [f64; 3]) {
    let c = (x[0] * x[0] + x[1] * x[1]).sqrt();
    let (cl, sl) = if c > 0.0 {
        (x[0] / c, x[1] / c)
    } else {
        (1.0, 0.0)
    };
    ([-sl, cl, 0.0], [-x[2] * cl, -x[2] * sl, c])
}

fn cross(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
    [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]
}

fn dot(a: [f64; 3], b: [f64; 3]) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

fn unit(a: [f64; 3]) -> [f64; 3] {
    let n = dot(a, a).sqrt();
    if n > 0.0 {
        a.map(|v| v / n)
    } else {
        a
    }
}

impl StormLayer {
    /// What the storms add at the unit vector `x` before the closure (`radius` \[m\]).
    pub fn raw(&self, x: [f64; 3], radius: f64) -> Added {
        let mut out = Added::default();
        let (east, north) = east_north(x);
        for s in &self.storms {
            let ang = angle(s.centre, x);
            let r = ang * radius;
            if r >= s.r0 {
                continue;
            }
            let t = s.at(r);
            // tangential: anticlockwise seen from above is c × x
            let et = unit(cross(s.centre, x)).map(|v| v * s.sense);
            // radial outward: away from the centre along the surface
            let cx = dot(s.centre, x);
            let er = unit(std::array::from_fn(|d| x[d] * cx - s.centre[d]));
            let sfc: [f64; 3] = std::array::from_fn(|d| t[0] * et[d] + t[1] * er[d]);
            let w8: [f64; 3] = std::array::from_fn(|d| t[2] * et[d]);
            out.sfc[0] += dot(sfc, east);
            out.sfc[1] += dot(sfc, north);
            out.w850[0] += dot(w8, east);
            out.w850[1] += dot(w8, north);
            out.psl += t[3];
            out.chi += taper(r, s.r0);
        }
        out
    }

    /// What the storms add at `x`, in model cell `k`, with the cell's mean taken off.
    pub fn at(&self, x: [f64; 3], k: usize, radius: f64) -> Added {
        let mut a = self.raw(x, radius);
        if a.chi > 0.0 {
            if let Some(c) = self.closure.get(k) {
                a.sfc[0] -= c[0] * a.chi;
                a.sfc[1] -= c[1] * a.chi;
                a.w850[0] -= c[2] * a.chi;
                a.w850[1] -= c[3] * a.chi;
                a.psl -= c[4] * a.chi;
            }
        }
        a
    }

    /// The closure constants over each bent cell's region of `dg` (area-weighted means on
    /// `sub` × `sub` points per cell, as [`super::Detail::settle`] integrates).
    pub fn close(&mut self, dg: &super::DetailGrid, radius: f64, sub: usize) {
        let n = dg.nlat * dg.nlon;
        self.closure = vec![[0.0; 5]; n];
        if self.storms.is_empty() {
            return;
        }
        let dl = std::f64::consts::TAU / dg.nlon as f64;
        let reach: f64 = self
            .storms
            .iter()
            .map(|s| s.r0 / radius)
            .fold(0.0, f64::max);
        for k in 0..n {
            let (j, i) = (k / dg.nlon, k % dg.nlon);
            let (e0, e1) = (dg.mu_edges[j], dg.mu_edges[j + 1]);
            let (p0, p1) = (e0.clamp(-1.0, 1.0).asin(), e1.clamp(-1.0, 1.0).asin());
            // cells far from every storm (centre more than r0 + a cell diagonal away) add 0
            let pc = 0.5 * (p0 + p1);
            let lc = i as f64 * dl;
            let xc = [pc.cos() * lc.cos(), pc.cos() * lc.sin(), pc.sin()];
            let diag = (p0 - p1).abs() + dl;
            if self
                .storms
                .iter()
                .all(|s| angle(s.centre, xc) > s.r0 / radius + 2.0 * diag + 0.1 * reach)
            {
                continue;
            }
            let mut xs: Vec<[f64; 3]> = Vec::with_capacity(sub * sub);
            let mut ws = Vec::with_capacity(sub * sub);
            for p in 0..sub * sub {
                let phi = p0 + (p1 - p0) * ((p / sub) as f64 + 0.5) / sub as f64;
                let lon = (i as f64 - 0.5 + ((p % sub) as f64 + 0.5) / sub as f64) * dl;
                xs.push([phi.cos() * lon.cos(), phi.cos() * lon.sin(), phi.sin()]);
                ws.push(phi.cos());
            }
            dg.bend_all(&mut xs);
            let mut s = [0.0; 6];
            for (x, w) in xs.iter().zip(&ws) {
                let a = self.raw(*x, radius);
                s[0] += w * a.sfc[0];
                s[1] += w * a.sfc[1];
                s[2] += w * a.w850[0];
                s[3] += w * a.w850[1];
                s[4] += w * a.psl;
                s[5] += w * a.chi;
            }
            if s[5] > 0.0 {
                self.closure[k] = std::array::from_fn(|c| s[c] / s[5]);
            }
        }
    }

    /// The layer a fraction `w` of the way to `next` (storms of the same id move and change
    /// linearly; one that exists at one end only fades in or out; the closure is linear).
    pub fn between(&self, next: &StormLayer, w: f64) -> StormLayer {
        let mut storms = Vec::new();
        for a in &self.storms {
            match next.storms.iter().find(|b| b.id == a.id) {
                Some(b) => {
                    let c = unit(std::array::from_fn(|d| {
                        a.centre[d] * (1.0 - w) + b.centre[d] * w
                    }));
                    let lin = |x: f64, y: f64| x * (1.0 - w) + y * w;
                    let r0 = lin(a.r0, b.r0);
                    // the tables on the same relative radii
                    let table = (0..a.table.len())
                        .map(|i| {
                            let r = r0 * i as f64 / (a.table.len() - 1) as f64;
                            let (ta, tb) = (a.at(r), b.at(r));
                            std::array::from_fn(|k| lin(ta[k], tb[k]))
                        })
                        .collect();
                    storms.push(Storm {
                        id: a.id,
                        centre: c,
                        sense: a.sense,
                        vm: lin(a.vm, b.vm),
                        rm: lin(a.rm, b.rm),
                        r0,
                        psl: lin(a.psl, b.psl),
                        table,
                    });
                }
                None => storms.push(fade(a, 1.0 - w)),
            }
        }
        for b in &next.storms {
            if !self.storms.iter().any(|a| a.id == b.id) {
                storms.push(fade(b, w));
            }
        }
        let n = self.closure.len().max(next.closure.len());
        let get = |c: &Vec<[f64; 5]>, k: usize| c.get(k).copied().unwrap_or([0.0; 5]);
        let closure = (0..n)
            .map(|k| {
                let (x, y) = (get(&self.closure, k), get(&next.closure, k));
                std::array::from_fn(|c| x[c] * (1.0 - w) + y[c] * w)
            })
            .collect();
        StormLayer { storms, closure }
    }
}

fn fade(s: &Storm, k: f64) -> Storm {
    let mut s = s.clone();
    for row in s.table.iter_mut() {
        for v in row.iter_mut() {
            *v *= k;
        }
    }
    s.vm *= k;
    s
}

/// Azimuthal means of cell fields around a centre at radii `r` \[m\] (32 directions,
/// interpolated as the drawing interpolates cells): tangential and radial-outward parts of
/// (u, v), or the plain mean of a scalar.
fn rings(
    dg: &super::DetailGrid,
    centre: [f64; 3],
    sense: f64,
    radius: f64,
    rs: &[f64],
    uv: Option<(&[f64], &[f64])>,
    scalar: Option<&[f64]>,
) -> Vec<[f64; 3]> {
    const DIRS: usize = 32;
    let (e, n) = east_north(centre);
    rs.iter()
        .map(|&r| {
            let ang = r / radius;
            let mut acc = [0.0; 3];
            for d in 0..DIRS {
                let th = std::f64::consts::TAU * d as f64 / DIRS as f64;
                let dir: [f64; 3] = std::array::from_fn(|q| th.cos() * e[q] + th.sin() * n[q]);
                let x: [f64; 3] =
                    std::array::from_fn(|q| ang.cos() * centre[q] + ang.sin() * dir[q]);
                let mu = x[2].clamp(-1.0, 1.0);
                let lon = x[1].atan2(x[0]);
                let l = dg.locate(mu, lon);
                if let Some((u, v)) = uv {
                    let (us, vs) = (dg.smooth_at(&l, u), dg.smooth_at(&l, v));
                    let (ex, nx) = east_north(x);
                    let w: [f64; 3] = std::array::from_fn(|q| us * ex[q] + vs * nx[q]);
                    let et = unit(cross(centre, x)).map(|v| v * sense);
                    let er: [f64; 3] =
                        unit(std::array::from_fn(|q| x[q] * dot(centre, x) - centre[q]));
                    acc[0] += dot(w, et);
                    acc[1] += dot(w, er);
                }
                if let Some(s) = scalar {
                    acc[2] += dg.smooth_at(&l, s);
                }
            }
            acc.map(|v| v / DIRS as f64)
        })
        .collect()
}

/// The storm of a drawn track point ([`storm_sized`]).
pub fn storm(
    dg: &super::DetailGrid,
    geo: &Geo,
    hour: &Hour,
    id: u32,
    p: &TrackPoint,
    air: Air,
) -> Option<Storm> {
    storm_sized(dg, geo, hour, id, p, air).map(|s| s.0)
}

/// The storm of a drawn track point and its outer size: the profile (Chavas, Lin & Emanuel
/// 2015) with the drawn largest wind and the outer radius min(the model vortex's r2,
/// [`SIZE_FACTOR`] × Chavas & Reed 2019's scale) gives the radius of the 17.5 m/s wind r17;
/// from it Chavas & Knaff (2022, [`rmax_ck22`]) give the radius of largest wind, and the
/// drawn profile is CLE15's with that largest wind and that radius ([`Profile::cle15_rm`]):
/// the outer radius follows from them (owner, ruling 3 of "open the PR now": the paper keeps
/// the outer wind radius and the radius of largest wind, so the outer radius r0 gives).
/// Below 20 m/s (outside their data) or where no r0 gives their radius, the first profile is
/// drawn. Then the table of what it adds to the model's wind and pressure. Returns the storm,
/// r17 \[m\] (NaN if the wind never reaches 17.5 m/s) and Chavas & Knaff's radius \[m\]
/// (NaN if not used).
pub fn storm_sized(
    dg: &super::DetailGrid,
    geo: &Geo,
    hour: &Hour,
    id: u32,
    p: &TrackPoint,
    air: Air,
) -> Option<(Storm, f64, f64)> {
    let v = &p.vortex;
    let (f, beta) = geo.f_beta(v.centre);
    let l1 = outer_radius(p.pi.max(PI_MIN), f, beta);
    let n = Profile::N;
    // the model vortex's own outer radius: where its mean tangential surface wind falls
    // below R0_WIND beyond its peak (searched out to the Chavas & Reed scale)
    let search = l1.min(0.25 * std::f64::consts::PI * geo.radius);
    let rs: Vec<f64> = (0..=64).map(|i| search * i as f64 / 64.0).collect();
    let model = rings(
        dg,
        v.centre,
        v.sense,
        geo.radius,
        &rs,
        Some((&hour.uas, &hour.vas)),
        None,
    );
    let peak = (0..rs.len())
        .max_by(|&a, &b| model[a][0].total_cmp(&model[b][0]))
        .unwrap_or(0);
    let r2 = (peak..rs.len())
        .find(|&i| model[i][0] < R0_WIND)
        .map_or(search, |i| rs[i]);
    let mut r0 = r2.min(SIZE_FACTOR * l1);
    let mut prof = None;
    for _ in 0..8 {
        prof = Profile::cle15(p.vm, r0, f);
        if prof.is_some() {
            break;
        }
        r0 *= 0.8;
    }
    let mut prof = prof?;
    let r17 = match prof.radius_of(ck22::V_OUT) {
        x if x > 0.0 => x,
        _ => f64::NAN,
    };
    let rm_ck = rmax_ck22(p.vm, r17, f).unwrap_or(f64::NAN);
    if rm_ck.is_finite() {
        let r0_max = 0.25 * std::f64::consts::PI * geo.radius;
        if let Some(q) = Profile::cle15_rm(p.vm, rm_ck, f, r0_max) {
            r0 = q.r0;
            prof = q;
        }
    }
    let rs: Vec<f64> = (0..=n).map(|i| r0 * i as f64 / n as f64).collect();
    let sfc = rings(
        dg,
        v.centre,
        v.sense,
        geo.radius,
        &rs,
        Some((&hour.uas, &hour.vas)),
        Some(&hour.psl),
    );
    let up = rings(
        dg,
        v.centre,
        v.sense,
        geo.radius,
        &rs,
        Some((&hour.u850, &hour.v850)),
        None,
    );
    // the storm's pressure from gradient-wind balance of its gradient-level wind (Holland
    // 1980, eq. 4; Chavas, Reed & Knaff 2017, eq. 1), integrated inward from r0, with the
    // surface density of the place
    let rho = {
        let k = v.cell;
        (v.psl / (air.rd * hour.tas[k])).max(1e-3)
    };
    let mut ps = vec![0.0; n + 1];
    for i in (0..n).rev() {
        let r = 0.5 * (rs[i] + rs[i + 1]).max(1.0);
        let vg = 0.5 * (prof.v[i] + prof.v[i + 1]) / SURFACE_FACTOR;
        let dpdr = rho * (vg * vg / r + f.abs() * vg);
        ps[i] = ps[i + 1] - dpdr * (rs[i + 1] - rs[i]);
    }
    let p_out = sfc[n][2];
    // the storm's weight as a tropical cyclone: its whole addition fades with it, as a storm
    // fades in or out between hours ([`StormLayer::between`])
    let weight = p.tropical;
    let table = (0..=n)
        .map(|i| {
            let chi = taper(rs[i], r0) * weight;
            let vt = prof.v[i];
            let vr = -INFLOW.tan() * vt;
            [
                (vt - sfc[i][0]) * chi,
                (vr - sfc[i][1]) * chi,
                (vt / SURFACE_FACTOR - up[i][0]) * chi,
                (ps[i] - (sfc[i][2] - p_out)) * chi,
            ]
        })
        .collect::<Vec<_>>();
    let psl = sfc[0][2] + table[0][3];
    let storm = Storm {
        id,
        centre: v.centre,
        sense: v.sense,
        // the storm's own strength, faded with it as its whole addition is (and as between
        // hours, [`fade`]): its bands, eye and the clicked place's "strongest wind" fade too
        vm: p.vm * weight,
        rm: prof.rm,
        r0,
        psl,
        table,
    };
    Some((storm, r17, rm_ck))
}

/// The radius \[m\] out to which the drawn surface wind of storm `s` (the azimuthal mean of the
/// model's tangential wind and the storm's addition, as drawn, before the closure) is at least
/// 12 m/s: the quantity Chavas & Emanuel (2010) measured (r12). NaN if it never is.
pub fn drawn_r12(dg: &super::DetailGrid, h: &HourStorms, s: &Storm) -> f64 {
    let n = s.table.len() - 1;
    let rs: Vec<f64> = (0..=n).map(|i| s.r0 * i as f64 / n as f64).collect();
    let sfc = rings(
        dg,
        s.centre,
        s.sense,
        h.geo.radius,
        &rs,
        Some((&h.hour.uas, &h.hour.vas)),
        None,
    );
    let v: Vec<f64> = (0..=n).map(|i| sfc[i][0] + s.table[i][0]).collect();
    // outermost crossing of 12 m/s
    match (0..=n).rev().find(|&i| v[i] >= 12.0) {
        None => f64::NAN,
        Some(i) if i == n => rs[n],
        Some(i) => rs[i] + (rs[i + 1] - rs[i]) * (v[i] - 12.0) / (v[i] - v[i + 1]),
    }
}

/// The storm layer of the saved hour `step` from the run's tracks, closed over `dg`'s cells.
pub fn layer_at(
    dg: &super::DetailGrid,
    geo: &Geo,
    hour: &Hour,
    tracks: &[Track],
    air: Air,
) -> StormLayer {
    let mut storms = Vec::new();
    for t in tracks {
        if let Some(i) = t.points.iter().position(|p| p.step == hour.step) {
            if t.drawn(i) {
                if let Some(s) = storm(dg, geo, hour, t.id, &t.points[i], air) {
                    storms.push(s);
                }
            }
        }
    }
    let mut l = StormLayer {
        storms,
        closure: Vec::new(),
    };
    l.close(dg, geo.radius, CLOSE_SUB);
    l
}

/// What the storm layer of one saved hour needs from the run: its hourly fields, the grid's
/// geometry and the air (read on the caller's thread; [`HourStorms::layer`] may run anywhere).
pub struct HourStorms {
    pub hour: Hour,
    pub geo: Geo,
    pub air: Air,
}

impl HourStorms {
    /// The inputs of the saved hour `step`; None when no storm of `tracks` is drawn then (the
    /// hour's fields are read only when one is).
    pub fn read(a: &mut RunArchive, step: u64, tracks: &[Track]) -> Result<Option<Self>, String> {
        let any = tracks.iter().any(|t| {
            t.points
                .iter()
                .position(|p| p.step == step)
                .is_some_and(|i| t.drawn(i))
        });
        if !any {
            return Ok(None);
        }
        Ok(Some(HourStorms {
            hour: Hour::read(a, step)?,
            geo: Geo::new(a),
            air: Air {
                rd: a.planet.gas_constant,
                cp: a.planet.cp,
            },
        }))
    }

    /// The hour's storm layer, closed over `dg`'s cells.
    pub fn layer(&self, dg: &super::DetailGrid, tracks: &[Track]) -> StormLayer {
        layer_at(dg, &self.geo, &self.hour, tracks, self.air)
    }
}

/// The storm layer of the saved hour `step` from the run's tracks (empty when no storm is
/// drawn then).
pub fn layer_for(
    dg: &super::DetailGrid,
    a: &mut RunArchive,
    step: u64,
    tracks: &[Track],
) -> Result<StormLayer, String> {
    Ok(
        HourStorms::read(a, step, tracks)?
            .map_or_else(StormLayer::default, |h| h.layer(dg, tracks)),
    )
}

/// What the storms add on the viewer's display grid (`width` × `height`, rows from 90°N to
/// 90°S, columns from 0°E, pixel centres): `f(pixel, added)` for each pixel a storm reaches
/// (closure included: [`StormLayer::at`] in the bent cell of the pixel's centre).
pub fn on_display(
    layer: &StormLayer,
    dg: &super::DetailGrid,
    radius: f64,
    width: usize,
    height: usize,
    mut f: impl FnMut(usize, Added),
) {
    if layer.storms.is_empty() {
        return;
    }
    let reach = layer
        .storms
        .iter()
        .map(|s| s.r0 / radius)
        .fold(0.0, f64::max);
    for row in 0..height {
        let lat =
            std::f64::consts::FRAC_PI_2 - std::f64::consts::PI * (row as f64 + 0.5) / height as f64;
        let mu = lat.sin();
        // rows no storm reaches
        if !layer
            .storms
            .iter()
            .any(|s| (s.centre[2].clamp(-1.0, 1.0).asin() - lat).abs() < reach)
        {
            continue;
        }
        for col in 0..width {
            let lon = std::f64::consts::TAU * (col as f64 + 0.5) / width as f64;
            let c = lat.cos();
            let x = [c * lon.cos(), c * lon.sin(), mu];
            if !layer
                .storms
                .iter()
                .any(|s| angle(s.centre, x) * radius < s.r0)
            {
                continue;
            }
            let loc = dg.loc_at(mu, lon);
            let a = layer.at(x, loc.j * dg.nlon + loc.i, radius);
            f(row * width + col, a);
        }
    }
}

/// Points per cell side for the closure integrals.
pub const CLOSE_SUB: usize = 16;

#[cfg(test)]
mod tests {
    use super::*;

    /// Record (owner's order of 2026-12-18, step 3): the storms of a run, per year and their
    /// strongest drawn wind, beside Earth's observed numbers. Not a target. Prints only;
    /// `TOYCLIM_STORM_RUN` names the run.
    #[test]
    #[ignore]
    fn storms_of_a_run() {
        let Ok(run) = std::env::var("TOYCLIM_STORM_RUN") else {
            return;
        };
        let t0 = std::time::Instant::now();
        let mut a = RunArchive::open(std::path::Path::new(&run)).unwrap();
        let tr = find(&mut a).unwrap();
        let steps = hour_steps(&a);
        let span = (steps[steps.len() - 1] - steps[0]) as f64 * a.dt;
        let years = span / a.orbit.year;
        println!(
            "storms_of_a_run: {run}: {} hours over {:.2} years, {} tracks drawn, {:.1} s",
            steps.len(),
            years,
            tr.len(),
            t0.elapsed().as_secs_f64()
        );
        let mut vmax = Vec::new();
        for t in &tr {
            let drawn: Vec<&TrackPoint> = t
                .points
                .iter()
                .enumerate()
                .filter(|(i, _)| t.drawn(*i))
                .map(|(_, p)| p)
                .collect();
            let best = drawn.iter().map(|p| p.vm).fold(0.0, f64::max);
            let model = t.points.iter().map(|p| p.vortex.wind).fold(0.0, f64::max);
            let first = drawn[0];
            let lat = first.vortex.centre[2].asin().to_degrees();
            let lon = first.vortex.centre[1]
                .atan2(first.vortex.centre[0])
                .to_degrees();
            let hours = drawn.len() as f64 * (span / (steps.len() - 1).max(1) as f64) / 3600.0;
            println!(
                "  track {:3}: from {lat:6.1}° {lon:7.1}°, drawn {hours:6.0} h, largest wind {best:5.1} m/s (model's own {model:4.1}), PI {:5.1}, VI {:5.3}",
                t.id, first.pi, first.vi
            );
            let peak = drawn
                .iter()
                .max_by(|a, b| a.vm.total_cmp(&b.vm))
                .expect("a drawn point");
            let c = peak.vortex.centre;
            println!(
                "        strongest at step {} ({:.1}°, {:.1}°)",
                peak.step,
                c[2].asin().to_degrees(),
                c[1].atan2(c[0]).to_degrees()
            );
            vmax.push(best);
        }
        // the most storms drawn at one hour (the viewer's shader takes 16)
        let mut at: std::collections::HashMap<u64, usize> = std::collections::HashMap::new();
        for t in &tr {
            for (i, p) in t.points.iter().enumerate() {
                if t.drawn(i) {
                    *at.entry(p.step).or_default() += 1;
                }
            }
        }
        println!(
            "storms_of_a_run: at most {} storms drawn at one hour",
            at.values().copied().max().unwrap_or(0)
        );
        let n = tr.len() as f64;
        let ts = vmax.iter().filter(|&&v| v >= 17.0).count() as f64;
        let hu = vmax.iter().filter(|&&v| v >= 33.0).count() as f64;
        println!(
            "storms_of_a_run: per year {:.1} drawn, {:.1} with ≥ 17 m/s, {:.1} with ≥ 33 m/s; strongest {:.1} m/s",
            n / years,
            ts / years,
            hu / years,
            vmax.iter().copied().fold(0.0, f64::max)
        );
    }

    /// A tropical sounding: the moist adiabat of a 300 K, 80 % RH surface parcel, with a
    /// 200 K tropopause.
    fn sounding(air: &Air, sst: f64) -> (Vec<f64>, Vec<f64>, Vec<f64>) {
        let p: Vec<f64> = (0..30).map(|k| 101_000.0 - k as f64 * 3200.0).collect();
        let (t0, p0) = (sst - 1.5, p[0]);
        let r0 = 0.8 * air.rsat(t0, p0);
        let s = air.entropy_rev(t0, p0, r0, r0);
        let mut t = Vec::new();
        let mut r = Vec::new();
        for &q in &p {
            // a pseudoadiabat approximated by the reversible one, the condensate dropped
            let (tp, rp) = air.parcel_at(s, r0, q);
            let tq = tp.max(200.0) - 1.0;
            t.push(tq);
            r.push((0.7 * air.rsat(tq, q)).min(rp));
        }
        (p, t, r)
    }

    #[test]
    fn potential_intensity_of_a_tropical_sounding() {
        let air = Air::earth();
        let (p, t, r) = sounding(&air, 302.0);
        let pi = air.potential_intensity(302.0, p[0], &p, &t, &r).unwrap();
        assert!((40.0..110.0).contains(&pi.vm), "{pi:?}");
        assert!(pi.t0 < 230.0, "{pi:?}");
        // warmer sea, stronger storm (Bister & Emanuel 2002, Table 2: −0.1 K, −0.7 m/s)
        let warm = air.potential_intensity(303.0, p[0], &p, &t, &r).unwrap();
        assert!(warm.vm > pi.vm, "{pi:?} {warm:?}");
        eprintln!("PI of the test sounding: {pi:?}; 1 K warmer: {warm:?}");
    }

    #[test]
    fn ventilation_bounds() {
        assert!((ventilated_pi(70.0, 0.0) - 70.0).abs() < 1e-6);
        let at = ventilated_pi(70.0, VI_MAX) / 70.0;
        assert!((at - 1.0 / 3f64.sqrt()).abs() < 1e-3, "{at}");
        assert_eq!(ventilated_pi(70.0, 1.01 * VI_MAX), 0.0);
    }

    #[test]
    fn outer_radius_of_chavas_reed() {
        // Earth at 20° with 70 m/s: U_f/f = 1403 km, the Rhines scale ≈ 1080 km (CR19)
        let om = 7.292e-5;
        let a = 6.371e6;
        let phi = 20f64.to_radians();
        let f = 2.0 * om * phi.sin();
        let beta = 2.0 * om * phi.cos() / a;
        assert!((70.0 / f / 1e3 - 1403.0).abs() < 5.0);
        let r0 = outer_radius(70.0, f, beta);
        assert!((1000e3..1150e3).contains(&r0), "{r0}");
        // no rotation: no f scale, no β scale
        assert!(outer_radius(70.0, 0.0, 0.0).is_infinite());
    }

    /// CLE15's Fig. 2: inputs (rm, Vm) = (30 km, 50 m/s), χ = 1, Ck/Cd = 1 give r0 = 847 km and
    /// the merge (ra, Va) = (79.1 km, 31.7 m/s). The figure's f is not in the text we have;
    /// **assumed f = 5 × 10⁻⁵ s⁻¹** (about 20°). Our route goes from (Vm, r0) back to rm.
    #[test]
    fn cle15_figure_2() {
        let p = Profile::cle15_with(50.0, 847e3, 5e-5, 1.0, |_| 1.0).unwrap();
        assert!((p.rm - 30e3).abs() < 1.5e3, "rm {}", p.rm);
        assert!((p.ra - 79.1e3).abs() < 3e3, "ra {}", p.ra);
        assert!((p.at(p.ra) - 31.7).abs() < 1.0, "Va {}", p.at(p.ra));
    }

    /// The drawn storm fades with the warm core (0 at 0 K, whole from WARM_CORE) and with
    /// Hart's B (whole below HART_B − HART_RAMP, 0 from HART_B); without B, the warm core alone.
    #[test]
    fn tropical_weight_fades() {
        assert_eq!(tropical_weight(0.0, None), 0.0);
        assert_eq!(tropical_weight(-0.3, None), 0.0);
        assert_eq!(tropical_weight(WARM_CORE, None), 1.0);
        let mid = tropical_weight(0.5 * WARM_CORE, None);
        assert!((mid - 0.5).abs() < 1e-12);
        // continuous: small steps make small changes
        let mut last = 0.0;
        for i in 0..=1000 {
            let w = tropical_weight(i as f64 * 1e-3, None);
            assert!((w - last).abs() < 5e-3 && w >= last);
            last = w;
        }
        assert_eq!(tropical_weight(1.0, Some(HART_B - HART_RAMP)), 1.0);
        assert_eq!(tropical_weight(1.0, Some(HART_B)), 0.0);
        assert_eq!(tropical_weight(1.0, Some(-30.0)), 1.0);
    }

    /// A hand-made track point at hour `h` (15°N, moving east 0.1° an hour) whose warm core
    /// is `warm` \[K\], in a favourable environment over the sea.
    fn point_at(h: u64, warm: f64, thick: Option<[f32; HART_BINS]>) -> TrackPoint {
        let (la, lo) = (15f64.to_radians(), (60.0 + 0.1 * h as f64).to_radians());
        let v = Vortex {
            centre: [la.cos() * lo.cos(), la.cos() * lo.sin(), la.sin()],
            cell: 0,
            sense: 1.0,
            psl: 100_000.0,
            depth: 500.0,
            wind: 15.0,
            eta: 6e-5,
            sea: 1.0,
            shear: 3.0,
            warm,
            low: 0.2,
            zeta: 2e-5,
            zeta_up: 0.0,
            full: warm >= WARM_CORE,
            thick,
        };
        TrackPoint {
            step: h * 4,
            vortex: v,
            pi: 70.0,
            vi: 0.01,
            pi_psl: 98_000.0,
            favourable: false,
            born: false,
            vm: 15.0,
            hart: None,
            tropical: 0.0,
            over: false,
            bridged: false,
        }
    }

    /// Owner, 2026-12-18, ruling 1: a storm drawn only while warm-cored; tropical again within
    /// GAP_MAX it is drawn again with no new genesis; not tropical for longer, its drawn life
    /// is over and the track is the model's own low.
    #[test]
    fn drawn_life_follows_the_warm_core() {
        // 36 h warm, `lost` hours without a warm core, 24 h warm again (hourly, dt 900 s)
        let run = |lost: u64| {
            let mut t = Track {
                id: 0,
                points: (0..60 + lost)
                    .map(|h| {
                        let warm = if (36..36 + lost).contains(&h) {
                            -0.5
                        } else {
                            1.0
                        };
                        point_at(h, warm, None)
                    })
                    .collect(),
            };
            intensify(&mut t, 900.0);
            t
        };
        // a gap of at most GAP_MAX (TempestExtremes' maxgap 2 of 6-hourly steps) between two
        // warm points is drawn across, with the weight interpolated (here 1 at both ends)
        let t = run(10);
        assert!(t.drawn(30), "drawn after genesis");
        assert!(
            t.drawn(40) && t.points[40].bridged && t.points[40].tropical == 1.0,
            "drawn across the gap"
        );
        assert!(!t.points[30].bridged && !t.points[50].bridged);
        assert!(
            t.drawn(50) && !t.points[50].over,
            "drawn again, no new wait"
        );
        assert!(t.points[50].vm > t.points[40].vm * 0.9);
        // the longest gap drawn across: 18 h from the last warm point (h 35) to the next (h 53)
        let t = run(17);
        assert!((36..53).all(|i| t.drawn(i) && t.points[i].bridged));
        // one hour longer: the life ends on the point that comes back, never drawn again (the
        // flicker of track 1955)
        let t = run(18);
        assert!((36..54).all(|i| !t.drawn(i) && !t.points[i].bridged));
        assert!(
            (54..78).all(|i| t.points[i].over && !t.drawn(i)),
            "over on its return"
        );
        let t = run(30);
        assert!(t.points[36 + 25].over && !t.drawn(36 + 25));
        assert!(
            (36 + 30..90).all(|i| t.points[i].over && !t.drawn(i)),
            "over for good"
        );
        // halfway through the fade the drawn wind is halfway to the model's own
        let mut t = run(10);
        t.points[30].tropical = 0.5;
        let w = t.drawn_wind(30);
        let p = &t.points[30];
        assert!((w - 0.5 * (p.vm + p.vortex.wind)).abs() < 1e-9);
    }

    /// Chavas & Knaff (2022): eq. 7 by hand at one point, the small-f limit Rmax = Mm / Vm of
    /// eq. 4, no radius outside their data; CLE15 from (vm, rm) gives back that rm.
    #[test]
    fn rmax_of_chavas_knaff() {
        let (vm, r17, f) = (50.0, 150e3, 5e-5);
        // by hand: ½ f R17.5 = 3.75 m/s; ratio 0.699 exp(−0.00618·32.5 − 0.00210·32.5·3.75)
        // = 0.699 · 0.6333 = 0.4427; M17.5 = 3.1875e6, Mm = 1.4111e6 m²/s; Rmax = 27.83 km
        let ratio = 0.699 * (-0.00618f64 * 32.5 - 0.00210 * 32.5 * 3.75).exp();
        let mm = ratio * (r17 * 17.5 + 0.5 * f * r17 * r17);
        let want = vm / f * ((1.0 + 2.0 * f * mm / (vm * vm)).sqrt() - 1.0);
        let got = rmax_ck22(vm, r17, f).unwrap();
        assert!((got - want).abs() < 1e-6 * want, "{got} {want}");
        assert!((got / 1e3 - 27.83).abs() < 0.01, "{got}");
        let m0 = 0.699 * (-0.00618f64 * 32.5).exp() * r17 * 17.5;
        assert!((rmax_ck22(vm, r17, 0.0).unwrap() - m0 / vm).abs() < 1e-6 * m0 / vm);
        assert!(rmax_ck22(19.9, r17, f).is_none() && rmax_ck22(vm, f64::NAN, f).is_none());
        let p = Profile::cle15_rm(vm, 30e3, f, 5e6).unwrap();
        assert!((p.rm - 30e3).abs() < 0.01 * 30e3, "{}", p.rm);
        assert!((p.vm - vm).abs() < 1e-12);
    }

    /// Hart's B from the thickness around a vortex: cold air left of the motion in the north is
    /// positive B (Hart 2003, p. 591); symmetric thickness is 0; no thickness, no B.
    #[test]
    fn hart_b_from_the_thickness() {
        // thickness rising southward by 30 m across the circle: south is right of eastward
        // motion in the north
        let ring: [f32; HART_BINS] = std::array::from_fn(|b| {
            let az = (b as f64 + 0.5) / HART_BINS as f64 * std::f64::consts::TAU;
            (3000.0 - 15.0 * az.sin()) as f32
        });
        let flat = [3000.0f32; HART_BINS];
        let mut pts: Vec<TrackPoint> = (0..12).map(|h| point_at(h, 1.0, Some(ring))).collect();
        let b = hart_b(&pts, 11, 900.0).unwrap();
        assert!(b > 10.0, "{b}");
        pts.iter_mut().for_each(|p| p.vortex.thick = Some(flat));
        assert!(hart_b(&pts, 11, 900.0).unwrap().abs() < 1e-3);
        pts.iter_mut().for_each(|p| p.vortex.thick = None);
        assert!(hart_b(&pts, 11, 900.0).is_none());
        // through intensify: frontal all along, so not tropical
        let mut t = Track {
            id: 0,
            points: (0..40).map(|h| point_at(h, 1.0, Some(ring))).collect(),
        };
        intensify(&mut t, 900.0);
        assert!(t.points[39].hart.unwrap() > HART_B && t.points[39].tropical == 0.0);
        assert!((0..40).all(|i| !t.drawn(i)));
    }

    #[test]
    fn cle15_profile_peaks_at_vm() {
        let f = 5e-5;
        let p = Profile::cle15(50.0, 800e3, f).unwrap();
        let (k, vmax) =
            p.v.iter()
                .enumerate()
                .fold((0, 0.0), |a, (k, &v)| if v > a.1 { (k, v) } else { a });
        let rpeak = k as f64 * p.r0 / Profile::N as f64;
        assert!((vmax - 50.0).abs() < 3.0, "{vmax}");
        assert!((rpeak - p.rm).abs() < 0.3 * p.rm + 4e3, "{rpeak} {}", p.rm);
        assert!(p.rm > 5e3 && p.rm < 150e3, "{}", p.rm);
        eprintln!("CLE15 50 m/s, r0 800 km, f 5e-5: rm {:.1} km, ra {:.1} km, peak {vmax:.1} m/s at {:.1} km", p.rm / 1e3, p.ra / 1e3, rpeak / 1e3);
        assert!(p.ra > p.rm && p.ra < p.r0);
        // continuous at the merge
        let ka = (p.ra / p.r0 * Profile::N as f64) as usize;
        assert!((p.v[ka] - p.v[ka + 1]).abs() < 2.0);
    }
}
