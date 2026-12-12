//! Offline driver of the ocean transport (`surface::ocean_transport::heating`): the code's own
//! Ekman and diffusive heating for an imposed temperature and stress on an all-ocean Gaussian
//! grid. Used by `tools/ekman_analytic.py` (question 31, step 4).
//!
//!     ekman_offline DIR source|surface
//!
//! DIR holds t.npy [K], taux.npy, tauy.npy [N m⁻²] (float64, [lat][lon], north to south). Writes
//! ekman.npy and diffusion.npy [W m⁻²] there. Settings: Codron (2012), ε 1e-5 s⁻¹, α 2/3,
//! D 25 000 m² s⁻¹, 50 m slab, T₀ 271.35 K; Earth preset radius and rotation rate.

use std::path::Path;
use toyclim_core::grid::GaussianGrid;
use toyclim_core::io::npy;
use toyclim_core::planet::Planet;
use toyclim_core::surface::ocean_transport::{
    heating, Ekman, Heating, OceanGrid, Params, ReturnCell,
};

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let dir = Path::new(&a[1]);
    let return_cell = match a[2].as_str() {
        "source" => ReturnCell::Source,
        "surface" => ReturnCell::Surface,
        o => panic!("unknown return flow {o}"),
    };
    let rd = |n: &str| npy::read::<f64>(&dir.join(n)).expect(n);
    let (t, shape) = rd("t.npy");
    let (tx, ty) = (rd("taux.npy").0, rd("tauy.npy").0);
    let g = GaussianGrid::new(shape[0], shape[1]);
    let e = Planet::earth();
    let og = OceanGrid::new(&g, e.radius, e.rotation_rate);
    let p = Params {
        diffusivity: 25_000.0,
        ekman: Ekman::OnePointFive,
        epsilon: 1e-5,
        alpha: 2.0 / 3.0,
        return_cell,
    };
    let (mut ek, mut di) = (vec![0.0; t.len()], vec![0.0; t.len()]);
    let ocean = vec![1.0; t.len()];
    let out = Heating {
        ekman: &mut ek,
        diffusion: &mut di,
    };
    let c_ml = toyclim_core::surface::ocean_slab::heat_capacity(50.0);
    heating(&og, &p, &t, &tx, &ty, &ocean, c_ml, 271.35, out);
    npy::write(&dir.join("ekman.npy"), &ek, &shape).unwrap();
    npy::write(&dir.join("diffusion.npy"), &di, &shape).unwrap();
}
