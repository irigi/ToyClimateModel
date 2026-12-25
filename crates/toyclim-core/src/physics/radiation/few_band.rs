//! Few-band longwave (`[radiation] lw_form = "few_band"`; off by default, `docs/plans/lw-few-band-rust.md`).
//!
//! The form is that of `tools/lw_fewband.py` (`docs/plans/lw-dry-repair.md`): the longwave cut
//! into intervals, each with one or more terms (a share of the interval's Planck flux with its
//! own gray optical depth). Intervals, terms, strengths and the stated range are **data**
//! (`few_band_table.json`, written by `tools/lw_few_band_table.py`); no count is in the code.
//! Vertical optical depth of a term in a layer of mass Δp/g:
//!
//! - water vapour lines, after Williams (2026, JAMES, doi:10.1029/2025MS005405): the interval's
//!   strength × p/p_r × exp(a (T' − T_r)), or the term's own table; continuum: strength × e/e_r ×
//!   exp(σ (T_r − T')); both × the vapour mass;
//!   Or, for a term with a vapour class (`docs/plans/lw-dry-repair.md`, 10.23: nothing fitted):
//!   lines exp(a + (b − a) x/x_b), a and b the tables at vapour share 0 and x_b, x the share by
//!   volume; continuum (s x + f (1 − x)) p/p₀, ln s and ln f by T'; both × the vapour molecules;
//! - CO₂: ln κ from a table, bilinear in ln p and T', or κ = k (p/p_ref)^m exp(α d + β d²),
//!   d = T' − t_ref; × the CO₂ molecules;
//! - N₂–N₂ collision-induced absorption (HITRAN): a table in T × the number density of the dry
//!   air without CO₂ (all of it counted as N₂) × its molecules;
//! - CH₄ and N₂O: such power laws, the same in every term of their intervals.
//!
//! T' is T cut to the range of the tables; outside the grid the edge value holds. One more band
//! has no gas: the spectrum outside the intervals, so that the Planck shares sum to 1.

use super::semigray::IntervalTable;
use crate::atmosphere::{gas, R_UNIVERSAL};
use crate::physics::column::{ColumnCtx, ColumnState};
use serde::Deserialize;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, OnceLock};

/// Boltzmann \[J K⁻¹\] and Avogadro \[mol⁻¹\] constants (CODATA 2018, exact).
const BOLTZMANN: f64 = 1.380649e-23;
const AVOGADRO: f64 = 6.022_140_76e23;

const TABLE: &str = include_str!("few_band_table.json");

/// κ = k (p/p_ref)^m exp(α d + β d²) \[cm² molecule⁻¹\], d = T' − t_ref.
#[derive(Debug, Clone, Copy, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Law {
    k: f64,
    p_ref: f64,
    m: f64,
    t_ref: f64,
    alpha: f64,
    beta: f64,
}

impl Law {
    fn at(&self, p: f64, tc: f64) -> f64 {
        let d = tc - self.t_ref;
        self.k * (p / self.p_ref).powf(self.m) * (d * (self.alpha + self.beta * d)).exp()
    }
}

/// Strength of a term for one gas: number of a table, or a power law.
#[derive(Debug, Clone, Copy, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Strength {
    Table(usize),
    Law(Law),
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Interval {
    /// Edges \[cm⁻¹\].
    pub lo: f64,
    pub hi: f64,
    /// Vapour lines at (p_r, T_r) and continuum at (e_r, T_r) \[m² kg⁻¹\].
    pub line: f64,
    pub continuum: f64,
    /// N₂–N₂ on `n2_t` \[cm⁵ molecule⁻²\].
    n2: Option<Vec<f64>>,
}

/// All vapour absorption of a term, computed per class of the spectrum.
#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct VapourClass {
    /// Numbers of the tables of the lines without vapour and at the share `self_share`.
    pub table: usize,
    pub table_self: usize,
    /// ln of the self and the foreign continuum on `t` \[cm² molecule⁻¹ at p₀\].
    pub ln_self: Vec<f64>,
    pub ln_foreign: Vec<f64>,
}

/// What the vapour classes share: p₀ of the continuum \[Pa\], vapour share of `table_self`.
#[derive(Debug, Clone, Copy, Deserialize)]
#[serde(deny_unknown_fields)]
struct ClassReference {
    p_0: f64,
    self_share: f64,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Term {
    pub interval: usize,
    /// Share of the interval's Planck flux; with `emission` that of the class at one temperature,
    /// for the record.
    pub share: f64,
    /// The share on `t`, where it changes with temperature.
    #[serde(default)]
    pub emission: Option<Vec<f64>>,
    #[serde(default)]
    pub co2: Option<Strength>,
    /// Vapour strength in place of the interval's lines \[cm² molecule⁻¹\].
    #[serde(default)]
    pub h2o: Option<Strength>,
    /// Vapour lines and continuum of the term's own part of the spectrum, in place of both of the
    /// interval's.
    #[serde(default)]
    pub class: Option<VapourClass>,
}

impl Term {
    /// Share of the interval's Planck flux at a place on `t`.
    fn share_at(&self, (j, h): (usize, f64)) -> f64 {
        (self.emission.as_ref()).map_or(self.share, |e| (1.0 - h) * e[j] + h * e[j + 1])
    }
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
struct Trace {
    interval: usize,
    law: Law,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
struct Vapour {
    t_ref: f64,
    p_ref: f64,
    e_ref: f64,
    line_t: f64,
    continuum_t: f64,
}

/// What a limit can look at. The first four are known when the model is built.
#[derive(Debug, Clone, Copy, PartialEq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Quantity {
    /// Mean surface pressure at the start \[Pa\].
    SurfacePressure,
    Co2Ppm,
    Ch4Ppm,
    N2oPpm,
    /// Of a layer: temperature \[K\], specific humidity.
    Temperature,
    Humidity,
    /// Of its column: CO₂ and water vapour \[kg m⁻²\].
    Co2Column,
    VapourColumn,
}

impl Quantity {
    fn at_start(self) -> bool {
        use Quantity::*;
        matches!(self, SurfacePressure | Co2Ppm | Ch4Ppm | N2oPpm)
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Deserialize)]
#[serde(rename_all = "lowercase")]
enum Side {
    Below,
    Above,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
struct Condition {
    quantity: Quantity,
    is: Side,
    value: f64,
}

/// A limit of the stated range: it warns when **all** its conditions hold.
#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Limit {
    pub text: String,
    all: Vec<Condition>,
}

impl Limit {
    fn at_start(&self) -> bool {
        self.all.iter().all(|c| c.quantity.at_start())
    }
    fn broken(&self, value: impl Fn(Quantity) -> f64) -> bool {
        self.all.iter().all(|c| match c.is {
            Side::Below => value(c.quantity) < c.value,
            Side::Above => value(c.quantity) > c.value,
        })
    }
    fn message(&self) -> String {
        format!(
            "few-band longwave: {}: outside its stated range, the result there is untested \
             (docs/plans/lw-few-band-rust.md)",
            self.text
        )
    }
}

/// The table file as written by `tools/lw_few_band_table.py`.
#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Data {
    #[serde(rename = "fnv1a64")]
    _checksum: String,
    #[serde(rename = "about")]
    _about: String,
    #[serde(rename = "sources")]
    _sources: std::collections::BTreeMap<String, String>,
    #[serde(rename = "constants")]
    _constants: std::collections::BTreeMap<String, f64>,
    pub ln_p: Vec<f64>,
    pub t: Vec<f64>,
    vapour: Vapour,
    #[serde(default)]
    classes: Option<ClassReference>,
    pub intervals: Vec<Interval>,
    n2_t: Vec<f64>,
    ozone_interval: usize,
    pub terms: Vec<Term>,
    ch4: Vec<Trace>,
    n2o: Vec<Trace>,
    pub limits: Vec<Limit>,
    /// ln κ `[table][ln p][T]`.
    pub tables: Vec<Vec<Vec<f64>>>,
}

/// The data, checked, with the strengths in the order the layers read them and the
/// Planck shares of the intervals.
#[derive(Debug)]
pub struct Table {
    pub data: Data,
    /// ln κ `[(ln p, T), table]`: all tables of a grid point side by side.
    strengths: Vec<f64>,
    planck: Vec<IntervalTable>,
}

/// FNV-1a, 64 bit.
fn fnv(bytes: &[u8]) -> u64 {
    bytes.iter().fold(0xcbf2_9ce4_8422_2325, |h, b| {
        (h ^ u64::from(*b)).wrapping_mul(0x100_0000_01b3)
    })
}

fn rising(x: &[f64]) -> bool {
    x.len() >= 2 && x.iter().all(|v| v.is_finite()) && x.windows(2).all(|w| w[0] < w[1])
}

/// Interval of a rising grid and the weight of its upper edge; the edges outside.
fn place(grid: &[f64], x: f64) -> (usize, f64) {
    let x = x.clamp(grid[0], grid[grid.len() - 1]);
    let i = grid.partition_point(|g| *g <= x).clamp(1, grid.len() - 1) - 1;
    (i, (x - grid[i]) / (grid[i + 1] - grid[i]))
}

impl Table {
    /// Read a table file; the first line holds the checksum of everything after it.
    pub fn read(text: &str) -> Result<Self, String> {
        let (head, body) = text.split_once('\n').ok_or("few-band table: one line")?;
        let sum = format!("{{\"fnv1a64\": \"{:016x}\",", fnv(body.as_bytes()));
        if head.trim_end() != sum {
            return Err(format!(
                "few-band table: checksum {head} does not fit the file ({sum}); it must be \
                 written by tools/lw_few_band_table.py"
            ));
        }
        Self::new(serde_json::from_str(text).map_err(|e| format!("few-band table: {e}"))?)
    }

    pub fn new(data: Data) -> Result<Self, String> {
        let err = |s: String| Err(format!("few-band table: {s}"));
        let d = &data;
        let nb = d.intervals.len();
        if !(rising(&d.ln_p) && rising(&d.t) && rising(&d.n2_t)) {
            return err("the grids must rise".into());
        }
        let mut edge = 0.0;
        for (b, v) in d.intervals.iter().enumerate() {
            if !(v.lo >= edge && v.hi > v.lo && v.hi.is_finite()) {
                return err(format!("interval {b}: {}-{} cm-1", v.lo, v.hi));
            }
            edge = v.hi;
            let n2 = v.n2.iter().flatten();
            if !([v.line, v.continuum].iter().chain(n2)).all(|x| x.is_finite() && *x >= 0.0)
                || v.n2.as_ref().is_some_and(|n| n.len() != d.n2_t.len())
            {
                return err(format!("interval {b}: strengths"));
            }
            if (d.terms.iter()).any(|t| t.emission.as_ref().is_some_and(|e| e.len() != d.t.len())) {
                return err("shares by temperature: size".into());
            }
            for j in 0..d.t.len() {
                let sum: f64 = (d.terms.iter().filter(|t| t.interval == b))
                    .map(|t| t.emission.as_ref().map_or(t.share, |e| e[j]))
                    .sum();
                if (sum - 1.0).abs() > 1e-9 {
                    return err(format!("the shares of interval {b} sum to {sum}"));
                }
            }
        }
        let law_ok = |l: &Law| {
            l.k >= 0.0
                && l.p_ref > 0.0
                && [l.k, l.p_ref, l.m, l.t_ref, l.alpha, l.beta]
                    .iter()
                    .all(|x| x.is_finite())
        };
        if d.terms.windows(2).any(|w| w[0].interval > w[1].interval) {
            return err("the terms must follow the order of the intervals".into());
        }
        for (i, t) in d.terms.iter().enumerate() {
            let ok = |s: &Option<Strength>| match s {
                None => true,
                Some(Strength::Table(n)) => *n < d.tables.len(),
                Some(Strength::Law(l)) => law_ok(l),
            };
            let shares = t.emission.iter().flatten().chain([&t.share]);
            if t.interval >= nb
                || !(shares.into_iter().all(|x| *x >= 0.0) && ok(&t.co2) && ok(&t.h2o))
            {
                return err(format!("term {i}"));
            }
            if let Some(c) = &t.class {
                let fine = |x: &[f64]| x.len() == d.t.len() && x.iter().all(|x| x.is_finite());
                if t.h2o.is_some()
                    || d.classes.is_none()
                    || c.table.max(c.table_self) >= d.tables.len()
                    || !(fine(&c.ln_self) && fine(&c.ln_foreign))
                {
                    return err(format!("vapour class of term {i}"));
                }
            }
        }
        if (d.ch4.iter().chain(&d.n2o)).any(|t| t.interval >= nb || !law_ok(&t.law))
            || d.ozone_interval >= nb
        {
            return err("trace gases or ozone".into());
        }
        if (d.classes).is_some_and(|c| {
            !(c.p_0 > 0.0 && c.p_0.is_finite() && c.self_share > 0.0 && c.self_share <= 1.0)
        }) {
            return err("reference of the vapour classes".into());
        }
        let v = &d.vapour;
        if ![v.t_ref, v.p_ref, v.e_ref].iter().all(|x| *x > 0.0)
            || ![v.t_ref, v.p_ref, v.e_ref, v.line_t, v.continuum_t]
                .iter()
                .all(|x| x.is_finite())
        {
            return err("vapour".into());
        }
        if (d.limits.iter()).any(|l| l.all.is_empty() || l.all.iter().any(|c| c.value.is_nan())) {
            return err("limits".into());
        }
        for (i, t) in d.tables.iter().enumerate() {
            if t.len() != d.ln_p.len()
                || (t.iter()).any(|r| r.len() != d.t.len() || r.iter().any(|x| !x.is_finite()))
            {
                return err(format!("table {i}: size or values"));
            }
        }
        let mut strengths = Vec::with_capacity(d.ln_p.len() * d.t.len() * d.tables.len());
        for i in 0..d.ln_p.len() {
            for j in 0..d.t.len() {
                strengths.extend(d.tables.iter().map(|t| t[i][j]));
            }
        }
        // wavelengths [m] of the edges [cm⁻¹]
        let planck = (d.intervals.iter())
            .map(|v| IntervalTable::new(vec![[0.01 / v.hi, 0.01 / v.lo.max(1e-9)]]))
            .collect();
        Ok(Table {
            strengths,
            planck,
            data,
        })
    }

    /// The table in the program, read once and shared.
    pub fn built_in() -> Result<Arc<Table>, String> {
        static T: OnceLock<Result<Arc<Table>, String>> = OnceLock::new();
        T.get_or_init(|| Table::read(TABLE).map(Arc::new)).clone()
    }

    /// Vapour of a class: optical depth per 1 of `wet` molecules \[cm⁻²\], from the strengths of
    /// `look_up`, the volume share `vm` of vapour and the place on `t`.
    fn class(&self, c: &VapourClass, kappa: &[f64], p: f64, vm: f64, at: (usize, f64)) -> f64 {
        let r = self.data.classes.expect("checked when the table was read");
        let (j, h) = at;
        let on_t = |y: &[f64]| ((1.0 - h) * y[j] + h * y[j + 1]).exp();
        let (a, b) = (kappa[c.table], kappa[c.table_self]);
        (a + (b - a) * vm / r.self_share).exp()
            + (on_t(&c.ln_self) * vm + on_t(&c.ln_foreign) * (1.0 - vm)) * p / r.p_0
    }

    /// Vapour continuum of the terms without a class: optical depth of a layer in every interval, from its pressure \[Pa\], the
    /// volume share `vm` of vapour, the cut temperature and the vapour mass `wet` \[kg m⁻²\]:
    /// strength × e/e_r × exp(σ (T_r − T')), e = p vm.
    fn continuum(&self, p: f64, vm: f64, tc: f64, wet: f64, out: &mut [f64]) {
        let v = &self.data.vapour;
        let c = p * vm / v.e_ref * (v.continuum_t * (v.t_ref - tc)).exp() * wet;
        for (o, iv) in out.iter_mut().zip(&self.data.intervals) {
            *o = iv.continuum * c;
        }
    }

    /// ln κ of every table at a pressure and a temperature.
    fn look_up(&self, p: f64, t: f64, out: &mut [f64]) {
        let (n, nt) = (out.len(), self.data.t.len());
        let ((i, f), (j, h)) = (place(&self.data.ln_p, p.ln()), place(&self.data.t, t));
        let at = |i: usize, j: usize| &self.strengths[(i * nt + j) * n..][..n];
        let (a, b, c, d) = (at(i, j), at(i, j + 1), at(i + 1, j), at(i + 1, j + 1));
        let (wa, wb) = ((1.0 - f) * (1.0 - h), (1.0 - f) * h);
        let (wc, wd) = (f * (1.0 - h), f * h);
        for x in 0..n {
            out[x] = wa * a[x] + wb * b[x] + wc * c[x] + wd * d[x];
        }
    }
}

/// The scheme's settings.
#[derive(Debug, Clone)]
pub struct FewBand {
    pub table: Arc<Table>,
    /// CH₄ and N₂O by volume of dry air \[ppm\] (`ch4_ppm`, `n2o_ppm`; default 0). They are keys of
    /// the radiation and not part of `[atmosphere] composition`, because there they would also
    /// change the gas constant and the heat capacity, which such traces do not. The composition
    /// knows neither gas and refuses them, so an amount cannot be given twice.
    pub ch4_ppm: f64,
    pub n2o_ppm: f64,
    /// The limits of the table that this scheme (and its copies) has warned about.
    warned: Arc<Vec<AtomicBool>>,
}

/// What the semi-gray scheme adds to the gases.
pub struct Extras<'a> {
    pub co2_ppm: f64,
    /// Core share, core and wing optical depth of the column, and the layers' weights.
    pub ozone: Option<([f64; 3], &'a [f64])>,
    /// Absorption optical depth of the aerosol in the window \[m\] by layer.
    pub aerosol: Option<([f64; 2], &'a [f64])>,
}

impl FewBand {
    pub fn new(table: Arc<Table>, ch4_ppm: f64, n2o_ppm: f64) -> Self {
        let n = table.data.limits.len();
        FewBand {
            table,
            ch4_ppm,
            n2o_ppm,
            warned: Arc::new((0..n).map(|_| AtomicBool::new(false)).collect()),
        }
    }

    /// Solver bands: the terms (one more for each that ozone splits) and the gas-free rest.
    pub fn bands(&self, ozone: bool) -> usize {
        let d = &self.table.data;
        let split = |t: &&Term| ozone && t.interval == d.ozone_interval;
        d.terms.len() + d.terms.iter().filter(split).count() + 1
    }

    /// Planck fraction of σT⁴ in each band; the last is the rest of the spectrum.
    pub fn planck_fraction(&self, t: f64, core_share: Option<f64>, out: &mut [f64]) {
        let d = &self.table.data;
        let mut band = 0;
        let mut rest = 1.0;
        let on_t = place(&d.t, t);
        let mut at = usize::MAX;
        let mut fr = 0.0;
        for term in &d.terms {
            if term.interval != at {
                at = term.interval;
                fr = self.table.planck[at].get(t);
                rest -= fr;
            }
            let x = fr * term.share_at(on_t);
            match core_share {
                Some(f) if at == d.ozone_interval => {
                    out[band] = x * f;
                    out[band + 1] = x * (1.0 - f);
                    band += 2;
                }
                _ => {
                    out[band] = x;
                    band += 1;
                }
            }
        }
        out[band] = rest.max(0.0);
    }

    /// Vertical optical depths `[band * nlev + k]`; the gas-free band is left at 0.
    pub fn optical_depth(&self, ctx: &ColumnCtx, st: &ColumnState, x: &Extras, out: &mut [f64]) {
        let d = &self.table.data;
        let l = st.nlev;
        let (rd, g) = (ctx.planet.gas_constant, ctx.planet.gravity);
        let eps = rd / ctx.cond.map_or(WATER_R, |c| c.r_vapor);
        let co2 = x.co2_ppm * 1e-6;
        let (ch4, n2o) = (self.ch4_ppm * 1e-6, self.n2o_ppm * 1e-6);
        // molecules cm⁻² in 1 kg m⁻² of dry air and of vapour
        let per_dry = rd / R_UNIVERSAL * AVOGADRO / 1e4;
        let per_vapour = AVOGADRO / WATER_MOLAR_MASS / 1e4;
        let (t_lo, t_hi) = (d.t[0], d.t[d.t.len() - 1]);
        let in_window: Vec<bool> = (d.intervals.iter())
            .map(|v| {
                let centre = 0.02 / (v.lo + v.hi); // wavelength of the centre [m]
                (x.aerosol.as_ref()).is_some_and(|(w, _)| (w[0]..=w[1]).contains(&centre))
            })
            .collect();
        let mut gray = vec![0.0; d.intervals.len()];
        let mut line = vec![0.0; d.intervals.len()];
        let mut continuum = vec![0.0; d.intervals.len()];
        let mut kappa = vec![0.0; d.tables.len()];
        for k in 0..l {
            let (p, t) = (ctx.p[k], st.t[k]);
            let q = st.humidity().map_or(0.0, |q| q[k].max(0.0));
            let tc = t.clamp(t_lo, t_hi);
            let air = ctx.dp[k] / g;
            let (dry, wet) = (air * (1.0 - q) * per_dry, air * q);
            let vm = q / eps / (1.0 + q * (1.0 / eps - 1.0));
            let v = &d.vapour;
            let lines = p / v.p_ref * (v.line_t * (tc - v.t_ref)).exp() * wet;
            let (i, w) = place(&d.n2_t, t);
            let n2 = p * (1.0 - vm) / (BOLTZMANN * t) / 1e6 * dry * (1.0 - co2).powi(2);
            self.table.continuum(p, vm, tc, wet, &mut continuum);
            gray.fill(0.0);
            let on_t = place(&d.t, t);
            for (b, iv) in d.intervals.iter().enumerate() {
                line[b] = iv.line * lines;
                if let Some(y) = &iv.n2 {
                    gray[b] += ((1.0 - w) * y[i] + w * y[i + 1]) * n2;
                }
                if let (true, Some((_, tau))) = (in_window[b], &x.aerosol) {
                    gray[b] += tau[k];
                }
            }
            for (gases, amount) in [(&d.ch4, ch4), (&d.n2o, n2o)] {
                if amount > 0.0 {
                    for y in gases {
                        gray[y.interval] += y.law.at(p, tc) * dry * amount;
                    }
                }
            }
            self.table.look_up(p, t, &mut kappa);
            let strength = |s: &Strength| match s {
                Strength::Table(n) => kappa[*n].exp(),
                Strength::Law(y) => y.at(p, tc),
            };
            let mut band = 0;
            for term in &d.terms {
                let b = term.interval;
                let mut tau = gray[b]
                    + match (&term.class, &term.h2o) {
                        (Some(c), _) => self.table.class(c, &kappa, p, vm, on_t) * wet * per_vapour,
                        (None, None) => continuum[b] + line[b],
                        (None, Some(s)) => continuum[b] + strength(s) * wet * per_vapour,
                    };
                if let Some(s) = &term.co2 {
                    tau += strength(s) * dry * co2;
                }
                match &x.ozone {
                    Some(([_, core, wing], w)) if b == d.ozone_interval => {
                        out[band * l + k] = tau + core * w[k];
                        out[(band + 1) * l + k] = tau + wing * w[k];
                        band += 2;
                    }
                    _ => {
                        out[band * l + k] = tau;
                        band += 1;
                    }
                }
            }
        }
        self.watch(ctx, st, x.co2_ppm);
    }

    /// Warnings of the start: limits that only need the settings.
    pub fn start_notes(&self, surface_pressure: f64, co2_ppm: f64) -> Vec<String> {
        let value = |q: Quantity| self.setting(q, surface_pressure, co2_ppm);
        let limits = self.table.data.limits.iter();
        limits
            .filter(|l| l.at_start() && l.broken(value))
            .map(Limit::message)
            .collect()
    }

    fn setting(&self, q: Quantity, surface_pressure: f64, co2_ppm: f64) -> f64 {
        match q {
            Quantity::SurfacePressure => surface_pressure,
            Quantity::Co2Ppm => co2_ppm,
            Quantity::Ch4Ppm => self.ch4_ppm,
            Quantity::N2oPpm => self.n2o_ppm,
            _ => f64::NAN,
        }
    }

    /// The limits that need the state, hold no warning yet and are broken in this column.
    fn broken_in_run(&self, ctx: &ColumnCtx, st: &ColumnState, co2_ppm: f64) -> Vec<usize> {
        let limits = &self.table.data.limits;
        let open: Vec<usize> = (0..limits.len())
            .filter(|&i| !limits[i].at_start() && !self.warned[i].load(Ordering::Relaxed))
            .collect();
        if open.is_empty() {
            return open;
        }
        let q = |k: usize| st.humidity().map_or(0.0, |q| q[k].max(0.0));
        let g = ctx.planet.gravity;
        let m_co2 = gas("CO2").map_or(f64::NAN, |x| x.molar_mass);
        let by_mass = co2_ppm * 1e-6 * m_co2 * ctx.planet.gas_constant / R_UNIVERSAL;
        let vapour: f64 = (0..st.nlev).map(|k| q(k) * ctx.dp[k] / g).sum();
        let air: f64 = (0..st.nlev).map(|k| ctx.dp[k] / g).sum();
        let value = |x: Quantity, k: usize| match x {
            Quantity::Temperature => st.t[k],
            Quantity::Humidity => q(k),
            Quantity::VapourColumn => vapour,
            Quantity::Co2Column => (air - vapour) * by_mass,
            _ => self.setting(x, ctx.ps, co2_ppm),
        };
        open.into_iter()
            .filter(|&i| (0..st.nlev).any(|k| limits[i].broken(|x| value(x, k))))
            .collect()
    }

    /// Warn in the log, once per model for each limit of the run.
    fn watch(&self, ctx: &ColumnCtx, st: &ColumnState, co2_ppm: f64) {
        for i in self.broken_in_run(ctx, st, co2_ppm) {
            if !self.warned[i].swap(true, Ordering::Relaxed) {
                log::warn!("{}", self.table.data.limits[i].message());
            }
        }
    }
}

/// Molar mass of water \[kg mol⁻¹\] and its gas constant where the model has no condensable (as
/// `Condensable::water`).
const WATER_MOLAR_MASS: f64 = 18.015e-3;
const WATER_R: f64 = 461.5;

#[cfg(test)]
#[path = "few_band_tests.rs"]
mod tests;
