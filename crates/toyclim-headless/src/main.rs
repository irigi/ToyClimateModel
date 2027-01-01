//! `toyclim`: headless runner (SPEC.md §6).
#![forbid(unsafe_code)]

use anyhow::{bail, Context, Result};
use clap::{Parser, Subcommand};
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::time::Instant;
use toyclim_core::build::build_model;
use toyclim_core::climatology::{step_stats::StepStats, Climatology};
use toyclim_core::config::{Config, ModelKind};
use toyclim_core::grid::GaussianGrid;
use toyclim_core::io::{
    climatology as clim_io, meta::RunMeta, npy, restart, stations as station_io,
    weather as weather_io,
};
use toyclim_core::model::Model;
use toyclim_core::stations::StationRecorder;
use toyclim_core::weather::WeatherRecorder;

#[derive(Parser)]
#[command(name = "toyclim", version, about = "Toy spectral climate model")]
struct Cli {
    #[command(subcommand)]
    cmd: Cmd,
}

#[derive(Subcommand)]
// made once, from the command line
#[allow(clippy::large_enum_variant)]
enum Cmd {
    /// Run a case and write output.
    Run {
        #[arg(long)]
        config: PathBuf,
        #[arg(long)]
        out: PathBuf,
        /// Continue from a restart directory (written as <out>/restart by a previous run).
        #[arg(long)]
        restart: Option<PathBuf>,
        /// Override the run length (e.g. "2day").
        #[arg(long)]
        length: Option<String>,
    },
    /// Benchmark a case: steps without output, reports model days per wall second.
    Bench {
        #[arg(long)]
        config: PathBuf,
        /// Override the run length (e.g. "1day").
        #[arg(long)]
        length: Option<String>,
    },
    /// Run a single-column case (`model = "scm"`, SPEC.md §9.5.1): writes <out>/scm.csv
    /// (time series of T_s, the scheme diagnostics and the budget residuals) and
    /// <out>/profiles.csv (final T, q, u, v per level).
    Scm {
        #[arg(long)]
        config: PathBuf,
        #[arg(long)]
        out: PathBuf,
        /// Override the run length (e.g. "2day").
        #[arg(long)]
        length: Option<String>,
    },
    /// Evaluate clear-sky columns with the semi-gray radiation (for
    /// `tools/calibrate_radiation.py`): reads `[radiation]` knobs (TOML) and a JSON list of
    /// columns, writes the fluxes as JSON to stdout.
    Radiation {
        #[arg(long)]
        knobs: PathBuf,
        #[arg(long)]
        columns: PathBuf,
    },
    /// World generator (P10; toyclim-terrain).
    World {
        #[command(subcommand)]
        cmd: WorldCmd,
    },
    /// List the invented storms of a saved run (the viewer's drawn detail, a record only:
    /// `tools/storm_stats.py`): every drawn point as CSV.
    Storms {
        run: PathBuf,
        #[arg(long)]
        out: PathBuf,
    },
    /// The model's lapse rate of a saved run (SPEC.md §9.4.9; `toyclim_core::atlas::height`,
    /// the one height correction of question 197), for the P8 tools: writes <out>/gamma.npy
    /// (Γ [K/m], months × nlat × nlon, float64), <out>/filled.npy (1 where Γ was filled from
    /// neighbours) and <out>/lapse.json; with station output, also Γ per month and the model's
    /// surface height at each station (the weights of `stations.rs`). The run is only read.
    Lapse {
        run: PathBuf,
        #[arg(short = 'o', long)]
        out: PathBuf,
    },
    /// List the configs in a cases directory.
    ListCases {
        #[arg(long, default_value = "cases")]
        dir: PathBuf,
    },
}

#[derive(Subcommand)]
enum WorldCmd {
    /// Import a heightmap as a world (G3a): writes <worlds-dir>/<name>/heightmap.npy,
    /// world.json and <name>.toml (the template case with `[surface] geography` set).
    Import {
        /// The heightmap file.
        source: PathBuf,
        /// World name (letters, digits, '_' and '-').
        #[arg(long)]
        name: String,
        /// auto (from the file's first bytes), npy, png, tiff, geotiff, etopo5,
        /// i16be:NLATxNLON or i16le:NLATxNLON.
        #[arg(long, default_value = "auto")]
        format: String,
        /// Metres per stored unit (grey level); estimated for PNG and unsigned TIFF if not given.
        #[arg(long)]
        vscale: Option<f64>,
        /// The stored value of the sea level (at or below it is ocean).
        #[arg(long, allow_negative_numbers = true)]
        sea_level: Option<f64>,
        /// Estimate the sea level so that this fraction of the area is land.
        #[arg(long)]
        land_fraction: Option<f64>,
        /// Row 0 of the source is the southernmost row.
        #[arg(long)]
        south_first: bool,
        /// Longitude [°] of the western edge of the source's column 0.
        #[arg(long, default_value_t = 0.0, allow_negative_numbers = true)]
        lon0: f64,
        /// Template case (schema 2, not a prescribed ocean).
        #[arg(long, default_value = "cases/worlds/testworld_t21.toml")]
        template: PathBuf,
        #[arg(long, default_value = "worlds")]
        worlds_dir: PathBuf,
        /// Replace an existing world of the same name.
        #[arg(long)]
        force: bool,
    },
    /// An alternative Earth (G3b): ETOPO5 (or a palaeogeography file, [base] of the settings)
    /// with edits, applied in order: those of --settings, then --scale-range, --close-strait,
    /// --open-strait, --move, --sea-level-shift. The settings are kept in world.json; --remake
    /// makes the world again from it. REGION: a preset (himalaya_tibet, panama, drake) or
    /// box:W,E,S,N.
    Earth {
        /// World name (letters, digits, '_' and '-'); not with --remake.
        #[arg(long)]
        name: Option<String>,
        /// Settings (TOML: [base] and [[edit]] tables; `toyclim_terrain::edit::earth::EarthSettings`).
        #[arg(long)]
        settings: Option<PathBuf>,
        /// Make a world again from its world.json (same settings, base checked by its hash).
        #[arg(long)]
        remake: Option<PathBuf>,
        /// The sea stands this much higher [m] (-120: ice-age coasts).
        #[arg(long, allow_negative_numbers = true)]
        sea_level_shift: Option<f64>,
        /// REGION:FACTOR, scale the land above the rim's median height (0 removes the range).
        #[arg(long)]
        scale_range: Vec<String>,
        /// REGION, raise its ocean to 200 m.
        #[arg(long)]
        close_strait: Vec<String>,
        /// REGION or a preset path (panama): lower to -1000 m (a path 300 km wide).
        #[arg(long)]
        open_strait: Vec<String>,
        /// REGION:LON,LAT, move the region's land and shelf (above -1000 m) so that its centroid
        /// lies at LON, LAT; the old place becomes sea floor.
        #[arg(long)]
        r#move: Vec<String>,
        #[arg(long, default_value = "cases/worlds/testworld_t21.toml")]
        template: PathBuf,
        /// Parent folder of the world (default "worlds"; with --remake, the world's own parent).
        #[arg(long)]
        worlds_dir: Option<PathBuf>,
        #[arg(long)]
        force: bool,
    },
    /// A painted world (G3b): a mask or grey sketch (PNG or TIFF, width = 2 × height) with the
    /// relief filled in from Earth's hypsometry (measured on ETOPO5), mountain ranges along ridge
    /// strokes. Settings (TOML, `toyclim_terrain::edit::paint::PaintSettings`) or --image; kept in
    /// world.json; --remake makes the world again.
    Paint {
        /// World name (letters, digits, '_' and '-'); not with --remake.
        #[arg(long)]
        name: Option<String>,
        #[arg(long)]
        settings: Option<PathBuf>,
        /// The image, for a world without a settings file (mask mode unless --sketch).
        #[arg(long)]
        image: Option<PathBuf>,
        /// Read --image as a grey sketch (brightness orders the heights).
        #[arg(long)]
        sketch: bool,
        /// Ridge strokes as an image (non-black pixels), with --image.
        #[arg(long)]
        ridges: Option<PathBuf>,
        /// Make a world again from its world.json.
        #[arg(long)]
        remake: Option<PathBuf>,
        #[arg(long, default_value = "cases/worlds/testworld_t21.toml")]
        template: PathBuf,
        /// Parent folder of the world (default "worlds"; with --remake, the world's own parent).
        #[arg(long)]
        worlds_dir: Option<PathBuf>,
        #[arg(long)]
        force: bool,
    },
    /// A turned world: a place of an existing world moves along its meridian to the equator, where the star of a tidally
    /// locked planet stands (docs/plans/star-overhead.md). Another planet, not the old one seen from elsewhere. Nearest
    /// pixel; 0.25°, or the old map's step if finer. Writes a new world; the old one, its plate history and its relief
    /// files stay. Kept in world.json; --remake makes the world again.
    Turn {
        /// The old world: its folder, its .npy map, or its name in the worlds folder; not with --remake.
        world: Option<PathBuf>,
        /// Latitude [°] of the place that comes to the equator.
        #[arg(long, allow_negative_numbers = true)]
        lat: Option<f64>,
        /// Its longitude [°E]; it stays.
        #[arg(long, allow_negative_numbers = true)]
        lon: Option<f64>,
        /// Name of the new world (letters, digits, '_' and '-'); not with --remake.
        #[arg(long)]
        name: Option<String>,
        /// Make a world again from its world.json (the old map checked by its hash).
        #[arg(long)]
        remake: Option<PathBuf>,
        /// Template case (default: the old world's own case, else cases/worlds/testworld_t21.toml).
        #[arg(long)]
        template: Option<PathBuf>,
        /// Parent folder of the new world (default "worlds"; with --remake, the world's own parent).
        #[arg(long)]
        worlds_dir: Option<PathBuf>,
        /// Replace a turned world of that name.
        #[arg(long)]
        force: bool,
    },
    /// Generate a world from a plate history (G1, short form, 500 Myr by default: cores with extended
    /// edges, sea floor of Earth's ages, drawn motions, collisions, belts, rifts, arcs, hotspots; no
    /// fine relief or drainage yet), write its last moment. --land sets the water at the start, kept.
    Generate {
        #[arg(long)]
        seed: u64,
        /// World name (default "plates_s<seed>").
        #[arg(long)]
        name: Option<String>,
        /// Settings (TOML, `toyclim_terrain::generate::GenerateSettings`; missing keys default).
        #[arg(long)]
        settings: Option<PathBuf>,
        /// Icosphere level of the history (overrides the settings).
        #[arg(long)]
        level: Option<usize>,
        /// Land fraction of the start; it sets the world's water, kept after (overrides the settings).
        #[arg(long)]
        land: Option<f64>,
        #[arg(long, default_value = "cases/worlds/testworld_t21.toml")]
        template: PathBuf,
        #[arg(long, default_value = "worlds")]
        worlds_dir: PathBuf,
        #[arg(long)]
        force: bool,
        #[arg(long, default_value_t = 2)]
        threads: usize,
        /// Earlier moments to write as moment_<t>.csv [Myr], comma separated.
        #[arg(long, value_delimiter = ',')]
        snapshots: Vec<f64>,
        /// Keep the history's moments every so many Myr in <world>/history/, for the viewer's
        /// plate-history mode (2.5 is one plate cell of the fastest plate; 66 MB for 500 Myr).
        #[arg(long, value_name = "MYR")]
        history: Option<f64>,
        /// Fine relief as the world's heightmap: 0.25° with detail and erosion (as `world remap --centres --plains
        /// --height --below-tops`), in place of the map of the history's 235 km cells, which stays as
        /// heightmap_cells.npy (about 40 s more). It did not pass its rule. Known to be wrong: on six of nine test worlds
        /// the highest land is lower than the rule allows, by up to 7 %, on four of them it was not before; high plateaus
        /// are too smooth, coasts a little too toothed and steeper to deep water than before, there are no shelves. Some lakes and islands of one cell are lost.
        #[arg(long)]
        fine: bool,
        /// How --fine is made: "plains" (the plate cells' outlines do not show, plains and ranges as rough as Earth's), or
        /// to make an older world again "centres" (the form of 2026-12-30, evenly rough) or "cells" (the one before).
        #[arg(long, value_name = "FORM", requires = "fine", default_value = "plains")]
        fine_form: toyclim_terrain::fine::Form,
    },
    /// Remap a saved moment to fine relief (G2). Built: step a, the raster that keeps the area
    /// mean of every icosphere cell; writes <world>/relief/raster.npy and raster.json.
    Remap {
        /// The world folder (with moment.csv).
        world: PathBuf,
        /// Use moment_<T>.csv instead of moment.csv.
        #[arg(long)]
        moment: Option<String>,
        /// Rows of the fine grid (columns: twice as many); 720 is 0.25°.
        #[arg(long, default_value_t = 720)]
        nlat: usize,
        /// Smoothing sweeps of the raster.
        #[arg(long, default_value_t = 200)]
        iterations: usize,
        /// Keep each pixel within the range of its cell and the cell's neighbours, widened by this
        /// fraction of the range.
        #[arg(long, default_value_t = 0.0)]
        bound: f64,
        /// No bounds (Tobler's smooth surface, which overshoots: troughs around islands).
        #[arg(long)]
        free: bool,
        /// Steps to run: a (raster), ab (with the fractal detail) or abc (with erosion and drainage).
        #[arg(long, default_value = "abc")]
        steps: String,
        /// Stream-power erodibility K [1/a, m = 0.5, n = 1] (default: the Earth fit, docs/tuning.md).
        #[arg(long)]
        k: Option<f64>,
        /// Time step and run length of step c [a].
        #[arg(long)]
        dt: Option<f64>,
        #[arg(long)]
        length: Option<f64>,
        /// Hillslope diffusivity [m^2/a].
        #[arg(long)]
        diffusion: Option<f64>,
        /// Keep the closed basin around this point: "lat,lon" in degrees (repeatable).
        #[arg(long = "keep-basin")]
        keep_basin: Vec<String>,
        /// Run the coasts step between steps a and b (off by default until the owner has seen the report).
        #[arg(long)]
        coasts: bool,
        /// Spectral slope of the coasts' displacement noise (default: fitted on ETOPO).
        #[arg(long)]
        coast_beta: Option<f64>,
        /// RMS displacement of the coasts in cell spacings (default: fitted on ETOPO).
        #[arg(long)]
        coast_amplitude: Option<f64>,
        /// Smoothing length of the crust type in cell spacings (default: the chosen one).
        #[arg(long)]
        coast_sigma: Option<f64>,
        /// Question 203 (c), a measurement: hold the coasts step's volumes with a smooth weight that
        /// falls from 1 at the bare margin to 0 at this many cell spacings, in place of the global
        /// factors (default: the global factors).
        #[arg(long)]
        coast_hold_width: Option<f64>,
        /// The base of the form `world generate --fine` uses (questions 413 to 416, round three; not passed; that form is
        /// this with --plains --height --below-tops), off by default here: the cell values at the cell centres, looked up at shifted
        /// positions with noise on the distances, in place of the raster that keeps every cell's mean; only the
        /// world's totals are held. Optional, for the fit on Earth: factors on the texture's amplitude,
        /// continental and oceanic crust ("1,1").
        #[arg(long, value_name = "TEXTURE", num_args = 0..=1, default_missing_value = "")]
        centres: Option<String>,
        /// Trial, off by default: near sea level the texture gets the size measured on Earth there (design of the
        /// coast specks, docs/plans/p10-g2-relief.md, section 8g).
        #[arg(long, requires = "centres")]
        near_sea: bool,
        /// Off by default here, used by `world generate --fine`: the texture supplies what the base lacks of the roughness Earth has where neighbouring
        /// tiles differ as much in height, in patches, in place of a size by height (docs/plans/p10-g2-relief.md, section
        /// 8h). Optional, for the check on Earth: the share of the texture that a circle of 120 km sees
        /// (0: the measured one).
        #[arg(long, requires = "centres", conflicts_with = "near_sea", value_name = "SHARE", num_args = 0..=1,
              default_missing_value = "0")]
        plains: Option<f64>,
        /// Off by default here, used by `world generate --fine`: the law of --plains also knows the height above the world's own sea level, and the lows
        /// of the texture on land are held up (docs/plans/p10-g2-relief.md, section 8i). A world without sea gets the
        /// law without height; relief/remap.json says which form was used. Optional, for the check on Earth: how much
        /// the lows are held up (0: the measured value).
        #[arg(long, requires = "plains", value_name = "LOWS", num_args = 0..=1, default_missing_value = "0")]
        height: Option<f64>,
        /// Off by default here, used by `world generate --fine`: the world's land and water volumes are held without raising any ground above the
        /// highest tile beside it (nor lowering the sea floor below the deepest), in place of one factor on all heights;
        /// with --height the lows are held up after the areas' means are put back (docs/plans/p10-g2-relief.md, section
        /// 8j). A world without sea keeps the sum of its heights.
        #[arg(long, requires = "centres")]
        below_tops: bool,
        /// Diagnostic: do not restore the cell means during step c.
        #[arg(long)]
        no_restore_means: bool,
        #[arg(long, default_value_t = 2)]
        threads: usize,
    },
    /// The drainage (filling, routing, area, lakes, catchments, flow length) of a heightmap alone, through
    /// the routing of G2 step c (no erosion): for ETOPO's rivers.
    Drainage {
        /// Equirectangular float32 .npy (row 0 north, column 0 at 0° E).
        input: PathBuf,
        /// Output folder.
        out: PathBuf,
    },
    /// Earth for G2's comparison and calibration: ETOPO5's moment on the icosphere, ETOPO at 0.25° and
    /// the relief inside the cells by height and crust type (CRUST1.0).
    EarthMoment {
        /// The output folder (a world folder for `world remap`).
        out: PathBuf,
        #[arg(long, default_value = "reference/derived/earth_heightmap.npy")]
        etopo: PathBuf,
        #[arg(long, default_value = "reference/derived/earth_crust1_continental.npy")]
        crust: PathBuf,
        #[arg(long, default_value_t = 5)]
        level: usize,
        #[arg(long, default_value_t = 2)]
        threads: usize,
    },
}

/// The settings that `world remap`'s --centres, --near-sea, --plains, --height and --below-tops ask for.
fn centre_settings(
    centres: Option<String>,
    near_sea: bool,
    plains: Option<f64>,
    height: Option<f64>,
    below_tops: bool,
) -> Result<Option<toyclim_terrain::relief::centres::CentreSettings>> {
    use toyclim_terrain::relief::{
        centres::CentreSettings,
        plains::{Height, HEIGHT, SEEN},
    };
    anyhow::ensure!(
        plains.is_none_or(|v| (0.0..=1.0).contains(&v)),
        "--plains: a share from 0 to 1"
    );
    anyhow::ensure!(
        height.is_none_or(|v| (0.0..=1.0).contains(&v)),
        "--height: a number from 0 to 1"
    );
    let Some(t) = centres else { return Ok(None) };
    let c: CentreSettings = t.parse().map_err(|e| anyhow::anyhow!("--centres: {e}"))?;
    Ok(Some(CentreSettings {
        near_sea,
        plains: plains.map(|v| if v > 0.0 { v } else { SEEN }),
        height: height.map(|v| Height {
            lows: if v > 0.0 { v } else { HEIGHT.lows },
            ..HEIGHT
        }),
        below_tops,
        ..c
    }))
}

/// `toyclim lapse`: see [`Cmd::Lapse`].
fn write_lapse(run: &Path, out: &Path) -> Result<()> {
    use toyclim_core::atlas::height;
    let a = toyclim_core::atlas::RunArchive::open(run).map_err(anyhow::Error::msg)?;
    let l = a.lapse().map_err(anyhow::Error::msg)?;
    fs::create_dir_all(out).with_context(|| format!("creating {}", out.display()))?;
    let (nm, nlat, nlon) = (l.gamma.len(), a.grid.nlat, a.grid.nlon);
    npy::write(&out.join("gamma.npy"), &l.gamma.concat(), &[nm, nlat, nlon])?;
    let filled: Vec<f32> = l
        .filled
        .iter()
        .flatten()
        .map(|&f| if f { 1.0 } else { 0.0 })
        .collect();
    npy::write(&out.join("filled.npy"), &filled, &[nm, nlat, nlon])?;
    let mut stations = Vec::new();
    let sj = run.join("stations").join("stations.json");
    if let Ok(text) = fs::read_to_string(&sj) {
        let v: serde_json::Value = serde_json::from_str(&text)?;
        for s in v["stations"].as_array().into_iter().flatten() {
            let (Some(name), Some(lat), Some(lon)) =
                (s["name"].as_str(), s["lat"].as_f64(), s["lon"].as_f64())
            else {
                continue;
            };
            let p = height::at_point(&a, lat, lon).map_err(anyhow::Error::msg)?;
            stations.push(serde_json::json!({
                "name": name, "lat": lat, "lon": lon, "z_model_m": p.z_model, "gamma_K_per_m": p.gamma,
            }));
        }
    }
    let info = serde_json::json!({
        "run": run.display().to_string(),
        "note": l.note(),
        "ps_source": l.ps_source,
        "definition": "Γ = (tas − t850) / ((R T̄ / g) ln(p_s / 850 hPa) − 2 m), T̄ = (tas + t850)/2; \
                       only where 0.6 ≤ 850 hPa / p_s ≤ 850/900, filled from the 8 neighbours elsewhere; \
                       inversions kept; Γ ≤ g / c_p (SPEC.md 9.4.9; toyclim_core::atlas::height)",
        "correction": "t(z) = t − Γ (z − z_model), Γ of the calendar month",
        "planet": {"gas_constant": a.planet.gas_constant, "gravity": a.planet.gravity, "cp": a.planet.cp},
        "months": a.months,
        "shape": [nm, nlat, nlon],
        "stations": stations,
        "toyclim_version": env!("CARGO_PKG_VERSION"),
    });
    fs::write(out.join("lapse.json"), serde_json::to_string_pretty(&info)?)?;
    println!("{}", l.note());
    Ok(())
}

fn main() -> Result<()> {
    env_logger::Builder::from_env(env_logger::Env::default().default_filter_or("info")).init();
    match Cli::parse().cmd {
        Cmd::Run {
            config,
            out,
            restart,
            length,
        } => {
            let mut c = Config::from_file(&config)?;
            if let Some(l) = length {
                c.length = l.parse()?;
            }
            if c.model == ModelKind::Dummy {
                run_dummy(&config, &out)
            } else {
                run_model(&c, &out, restart.as_deref())
            }
        }
        Cmd::Bench { config, length } => {
            let mut c = Config::from_file(&config)?;
            if let Some(l) = length {
                c.length = l.parse()?;
            }
            bench(&c)
        }
        Cmd::Scm {
            config,
            out,
            length,
        } => {
            let mut c = Config::from_file(&config)?;
            if let Some(l) = length {
                c.length = l.parse()?;
            }
            run_scm(&c, &out)
        }
        Cmd::ListCases { dir } => list_cases(&dir),
        Cmd::Storms { run, out } => {
            let mut a = toyclim_core::atlas::RunArchive::open(&run).map_err(anyhow::Error::msg)?;
            let csv = toyclim_core::atlas::detail::storms::listing_csv(
                &mut a,
                &run.display().to_string(),
            )
            .map_err(anyhow::Error::msg)?;
            fs::write(&out, csv).with_context(|| format!("writing {}", out.display()))?;
            Ok(())
        }
        Cmd::Lapse { run, out } => write_lapse(&run, &out),
        Cmd::World {
            cmd:
                WorldCmd::Import {
                    source,
                    name,
                    format,
                    south_first,
                    lon0,
                    vscale,
                    sea_level,
                    land_fraction,
                    template,
                    worlds_dir,
                    force,
                },
        } => {
            use toyclim_terrain::{import, world};
            let req = world::ImportRequest {
                name,
                source,
                format: import::Format::parse(&format).map_err(anyhow::Error::msg)?,
                layout: import::Layout { south_first, lon0 },
                vertical: import::Vertical {
                    scale: vscale,
                    sea_level,
                    land_fraction,
                },
                template,
                worlds_dir,
                force,
            };
            let w = world::import_world(&req).map_err(anyhow::Error::msg)?;
            println!("{}", w.case.display());
            Ok(())
        }
        Cmd::World {
            cmd:
                WorldCmd::Remap {
                    world,
                    moment,
                    nlat,
                    iterations,
                    bound,
                    free,
                    steps,
                    k,
                    dt,
                    length,
                    diffusion,
                    keep_basin,
                    no_restore_means,
                    coasts,
                    coast_beta,
                    coast_amplitude,
                    coast_sigma,
                    coast_hold_width,
                    centres,
                    near_sea,
                    plains,
                    height,
                    below_tops,
                    threads,
                },
        } => {
            use toyclim_terrain::relief::{
                coasts::CoastSettings, erosion::ErosionSettings, raster::RasterSettings,
                remap_world, FineGrid, Steps,
            };
            let mut cs = CoastSettings {
                on: coasts,
                ..CoastSettings::default()
            };
            if let Some(v) = coast_beta {
                cs.beta = v;
            }
            if let Some(v) = coast_amplitude {
                cs.amplitude = v;
            }
            if let Some(v) = coast_sigma {
                cs.sigma = v;
            }
            if let Some(v) = coast_hold_width {
                anyhow::ensure!(v > 0.0, "--coast-hold-width: a width > 0 in cell spacings");
                cs.hold_width = Some(v);
            }
            let steps = match steps.as_str() {
                "a" => Steps::A,
                "ab" => Steps::Ab,
                "abc" => Steps::Abc,
                o => anyhow::bail!("--steps: a, ab or abc, not {o}"),
            };
            let mut es = ErosionSettings::default();
            if let Some(v) = k {
                es.k = v;
            }
            if let Some(v) = dt {
                es.dt = v;
            }
            if let Some(v) = length {
                es.length = v;
            }
            if let Some(v) = diffusion {
                es.d = v;
            }
            es.restore_means = !no_restore_means;
            for p in &keep_basin {
                let v: Vec<f64> = p
                    .split(',')
                    .map(|x| x.trim().parse::<f64>())
                    .collect::<Result<_, _>>()?;
                anyhow::ensure!(v.len() == 2, "--keep-basin lat,lon");
                es.keep_basins.push([v[0], v[1]]);
            }
            let centres = centre_settings(centres, near_sea, plains, height, below_tops)?;
            let r = remap_world(
                &world,
                moment.as_deref(),
                FineGrid { nlat },
                RasterSettings {
                    iterations,
                    bound: (!free).then_some(bound),
                    centres,
                },
                steps,
                &cs,
                &es,
                threads,
            )
            .map_err(anyhow::Error::msg)?;
            eprintln!("{}", serde_json::to_string_pretty(&r)?);
            Ok(())
        }
        Cmd::World {
            cmd: WorldCmd::Drainage { input, out },
        } => {
            let r = toyclim_terrain::relief::drainage_of(
                &input,
                &out,
                &toyclim_terrain::relief::erosion::ErosionSettings::default(),
            )
            .map_err(anyhow::Error::msg)?;
            eprintln!("{}", serde_json::to_string_pretty(&r)?);
            Ok(())
        }
        Cmd::World {
            cmd:
                WorldCmd::EarthMoment {
                    out,
                    etopo,
                    crust,
                    level,
                    threads,
                },
        } => {
            let r = toyclim_terrain::relief::earth_world(&etopo, &crust, &out, level, threads)
                .map_err(anyhow::Error::msg)?;
            eprintln!("{}", serde_json::to_string_pretty(&r)?);
            Ok(())
        }
        Cmd::World {
            cmd:
                WorldCmd::Earth {
                    name,
                    settings,
                    remake,
                    sea_level_shift,
                    scale_range,
                    close_strait,
                    open_strait,
                    r#move,
                    template,
                    worlds_dir,
                    force,
                },
        } => {
            use toyclim_terrain::edit::earth;
            let req = if let Some(j) = remake {
                if name.is_some()
                    || settings.is_some()
                    || sea_level_shift.is_some()
                    || !scale_range.is_empty()
                    || !close_strait.is_empty()
                    || !open_strait.is_empty()
                    || !r#move.is_empty()
                {
                    anyhow::bail!(
                        "--remake takes the name, settings and edits from world.json; give no \
                         --name, --settings or edit options with it"
                    );
                }
                earth::remake_request(&j, worlds_dir).map_err(anyhow::Error::msg)?
            } else {
                let mut s: earth::EarthSettings = match settings {
                    Some(p) => toml::from_str(&fs::read_to_string(&p)?)
                        .with_context(|| format!("reading {}", p.display()))?,
                    None => earth::EarthSettings::default(),
                };
                let region = |r: &str| earth::Region::parse(r).map_err(anyhow::Error::msg);
                for a in &scale_range {
                    let (r, f) = a
                        .rsplit_once(':')
                        .ok_or_else(|| anyhow::anyhow!("--scale-range {a}: REGION:FACTOR"))?;
                    s.edits.push(earth::Edit::ScaleRange {
                        region: region(r)?,
                        factor: f.parse()?,
                        base_m: None,
                        taper_deg: 2.0,
                    });
                }
                for (list, action) in [
                    (&close_strait, earth::StraitAction::Close),
                    (&open_strait, earth::StraitAction::Open),
                ] {
                    for a in list.iter() {
                        let is_path = action == earth::StraitAction::Open && a.as_str() == "panama";
                        s.edits.push(earth::Edit::Strait {
                            action,
                            region: (!is_path).then(|| region(a)).transpose()?,
                            path: is_path.then(|| earth::PathSpec::Preset(a.clone())),
                            width_km: 300.0,
                            depth_m: 1000.0,
                            height_m: 200.0,
                        });
                    }
                }
                for a in &r#move {
                    let (r, to) = a
                        .rsplit_once(':')
                        .ok_or_else(|| anyhow::anyhow!("--move {a}: REGION:LON,LAT"))?;
                    let (lo, la) = to
                        .split_once(',')
                        .ok_or_else(|| anyhow::anyhow!("--move {a}: REGION:LON,LAT"))?;
                    s.edits.push(earth::Edit::Move {
                        region: region(r)?,
                        pole: None,
                        angle_deg: None,
                        to: Some([lo.parse()?, la.parse()?]),
                        shelf_m: -1000.0,
                        gap_depth_m: toyclim_terrain::import::EARTH_MEAN_OCEAN_DEPTH_M,
                    });
                }
                if let Some(d) = sea_level_shift {
                    s.edits.push(earth::Edit::SeaLevel { shift_m: d });
                }
                earth::EarthRequest {
                    name: name.ok_or_else(|| anyhow::anyhow!("--name is needed"))?,
                    settings: s,
                    template,
                    worlds_dir: worlds_dir.unwrap_or_else(|| PathBuf::from("worlds")),
                    force,
                }
            };
            let (w, reports) = earth::earth_world(&req).map_err(anyhow::Error::msg)?;
            for (k, r) in reports.iter().enumerate() {
                eprintln!(
                    "edit {}: {} — {} pixels changed, land {:.4} → {:.4}; {}",
                    k + 1,
                    r.kind,
                    r.pixels_changed,
                    r.land_before,
                    r.land_after,
                    r.settled
                );
            }
            println!("{}", w.case.display());
            Ok(())
        }
        Cmd::World {
            cmd:
                WorldCmd::Paint {
                    name,
                    settings,
                    image,
                    sketch,
                    ridges,
                    remake,
                    template,
                    worlds_dir,
                    force,
                },
        } => {
            use toyclim_terrain::edit::paint;
            let req = if let Some(j) = remake {
                if name.is_some()
                    || settings.is_some()
                    || image.is_some()
                    || ridges.is_some()
                    || sketch
                {
                    anyhow::bail!(
                        "--remake takes the name and settings from world.json; give no --name, \
                         --settings, --image, --sketch or --ridges with it"
                    );
                }
                paint::remake_request(&j, worlds_dir).map_err(anyhow::Error::msg)?
            } else {
                let s: paint::PaintSettings = match (settings, image) {
                    (Some(p), None) => {
                        if sketch || ridges.is_some() {
                            anyhow::bail!("--sketch and --ridges go with --image, not --settings");
                        }
                        toml::from_str(&fs::read_to_string(&p)?)
                            .with_context(|| format!("reading {}", p.display()))?
                    }
                    (None, Some(img)) => {
                        let mut j = serde_json::json!({
                            "image": {
                                "file": img,
                                "mode": if sketch { "sketch" } else { "mask" },
                            }
                        });
                        if let Some(r) = ridges {
                            j["ridges"] = serde_json::json!({ "file": r });
                        }
                        serde_json::from_value(j)?
                    }
                    _ => anyhow::bail!("give --settings or --image (one of them)"),
                };
                paint::PaintRequest {
                    name: name.ok_or_else(|| anyhow::anyhow!("--name is needed"))?,
                    settings: s,
                    template,
                    worlds_dir: worlds_dir.unwrap_or_else(|| PathBuf::from("worlds")),
                    force,
                }
            };
            let (w, r) = paint::paint_world(&req).map_err(anyhow::Error::msg)?;
            eprintln!(
                "{} × {}: land {:.4} (image {:.4}), coast mismatch {}, ridge pixels {}",
                r.nlat, r.nlon, r.land_world, r.land_image, r.coast_mismatch, r.ridge_pixels
            );
            println!("{}", w.case.display());
            Ok(())
        }
        Cmd::World {
            cmd:
                WorldCmd::Turn {
                    world,
                    lat,
                    lon,
                    name,
                    remake,
                    template,
                    worlds_dir,
                    force,
                },
        } => {
            use toyclim_terrain::turn;
            let req = if let Some(j) = remake {
                if world.is_some()
                    || lat.is_some()
                    || lon.is_some()
                    || name.is_some()
                    || template.is_some()
                {
                    anyhow::bail!(
                        "--remake takes the world, place, name and template from world.json; give \
                         none of them with it"
                    );
                }
                turn::remake_request(&j, worlds_dir).map_err(anyhow::Error::msg)?
            } else {
                let (Some(world), Some(lat), Some(lon), Some(name)) = (world, lat, lon, name)
                else {
                    anyhow::bail!("give a world, --lat, --lon and --name (or --remake)");
                };
                let worlds_dir = worlds_dir.unwrap_or_else(|| PathBuf::from("worlds"));
                turn::TurnRequest {
                    source: turn::find_world(&world, &worlds_dir).map_err(anyhow::Error::msg)?,
                    lat,
                    lon,
                    name,
                    template,
                    worlds_dir,
                    force,
                    root: std::env::current_dir()?,
                }
            };
            let w = turn::turn_world(&req).map_err(anyhow::Error::msg)?;
            let (_, rows, _) = toyclim_core::io::heightmap::read(&req.source.heightmap)
                .map_err(anyhow::Error::msg)?;
            if let Some(note) = turn::cut_note(rows, req.lat) {
                eprintln!("{note}");
            }
            println!("{}", w.case.display());
            Ok(())
        }
        Cmd::World {
            cmd:
                WorldCmd::Generate {
                    seed,
                    name,
                    settings,
                    level,
                    land,
                    template,
                    worlds_dir,
                    force,
                    threads,
                    snapshots,
                    history,
                    fine,
                    fine_form,
                },
        } => {
            use toyclim_terrain::{generate::GenerateSettings, world};
            let mut s: GenerateSettings = match settings {
                Some(p) => toml::from_str(&fs::read_to_string(&p)?)
                    .with_context(|| format!("reading {}", p.display()))?,
                None => GenerateSettings::default(),
            };
            if let Some(l) = level {
                s.level = l;
            }
            if let Some(f) = land {
                s.land_fraction = f;
            }
            let req = world::GenerateRequest {
                name: name.unwrap_or_else(|| format!("plates_s{seed}")),
                seed,
                settings: s,
                template,
                worlds_dir,
                force,
                threads,
                snapshots_myr: snapshots,
                history_myr: history,
                fine: fine.then_some(toyclim_terrain::fine::Fine {
                    nlat: toyclim_terrain::fine::NLAT,
                    form: fine_form,
                }),
            };
            let (w, r) = world::generate_world(&req).map_err(anyhow::Error::msg)?;
            eprintln!(
                "land fraction: start {:.4} (target {}, map {:.4}{}); last moment {:.4} (map {:.4}), water kept to {:.1e}",
                r.start_land_icosphere,
                r.land_target,
                r.start_land_heightmap,
                r.land_reason.as_ref().map(|s| format!("; {s}")).unwrap_or_default(),
                r.land_icosphere,
                r.land_heightmap,
                r.water_error
            );
            eprintln!(
                "heights {:.0} to {:.0} m (allowed {:.0} to {:.0}); sea level {:.0} m; {} plates, {} pieces, \
                 {} joins; budget error {:.1e}; enclosed ocean cells {}",
                r.lowest_m,
                r.highest_m,
                r.lowest_allowed_m,
                r.highest_allowed_m,
                r.sea_level_m,
                r.plates_left,
                r.pieces,
                r.joins,
                r.budget_error,
                r.enclosed_ocean_cells
            );
            eprintln!(
                "rifts: {} ({} to keep the number of plates); continental area {:.3}",
                r.rifts, r.rifts_for_number, r.continental_area
            );
            eprintln!("missing: {}", r.missing);
            println!("{}", w.case.display());
            Ok(())
        }
        Cmd::Radiation { knobs, columns } => {
            let k: toml::Table = toml::from_str(&fs::read_to_string(&knobs)?)
                .with_context(|| format!("reading {}", knobs.display()))?;
            let cols: Vec<toyclim_core::physics::radiation::offline::Column> =
                serde_json::from_str(&fs::read_to_string(&columns)?)
                    .with_context(|| format!("reading {}", columns.display()))?;
            let r = toyclim_core::physics::radiation::offline::evaluate(&k, &cols)
                .map_err(anyhow::Error::msg)?;
            println!("{}", serde_json::to_string(&r)?);
            Ok(())
        }
    }
}

fn run_scm(c: &Config, out: &Path) -> Result<()> {
    let mut m = toyclim_core::scm::Scm::from_config(c).map_err(anyhow::Error::msg)?;
    fs::create_dir_all(out)?;
    let dt = m.settings.dt;
    let steps = (c.length.0 / dt).round() as u64;
    let every = ((c.output_every.0 / dt).round() as u64).max(1);
    let mut f = std::io::BufWriter::new(fs::File::create(out.join("scm.csv"))?);
    write!(f, "time_s,ts")?;
    for n in &m.names {
        write!(f, ",{n}")?;
    }
    writeln!(f, ",energy_residual,water_residual")?;
    let (mut emax, mut wmax) = (0.0f64, 0.0f64);
    for n in 1..=steps {
        let r = m.step();
        emax = emax.max(r.energy_residual.abs());
        wmax = wmax.max(r.water_residual.abs());
        if n % every == 0 {
            write!(f, "{},{}", r.time, r.ts)?;
            for x in &r.diag {
                write!(f, ",{x}")?;
            }
            writeln!(f, ",{},{}", r.energy_residual, r.water_residual)?;
        }
    }
    let mut p = std::io::BufWriter::new(fs::File::create(out.join("profiles.csv"))?);
    writeln!(p, "level,sigma,p_pa,t,q,u,v")?;
    let s = &m.state;
    for k in 0..s.nlev {
        let q = s.humidity().map_or(0.0, |q| q[k]);
        writeln!(
            p,
            "{k},{},{},{},{q},{},{}",
            m.sigma[k], m.p[k], s.t[k], s.u[k], s.v[k]
        )?;
    }
    log::info!(
        "scm: {steps} steps of {dt} s; max |energy residual| {emax:.2e} W/m², max |water residual| {wmax:.2e} kg/m²/s"
    );
    Ok(())
}

fn list_cases(dir: &Path) -> Result<()> {
    fn walk(dir: &Path, out: &mut Vec<PathBuf>) -> Result<()> {
        for e in fs::read_dir(dir).with_context(|| format!("reading {}", dir.display()))? {
            let p = e?.path();
            if p.is_dir() {
                walk(&p, out)?;
            } else if p.extension().is_some_and(|x| x == "toml") {
                out.push(p);
            }
        }
        Ok(())
    }
    let mut entries = Vec::new();
    walk(dir, &mut entries)?;
    entries.sort();
    for p in entries {
        let name = p.strip_prefix(dir).unwrap_or(&p).with_extension("");
        let name = name.to_string_lossy();
        match Config::from_file(&p) {
            Ok(c) => println!("{name:<40} {:<14} {}", c.model.as_str(), c.description),
            Err(e) => println!("{name:<40} INVALID: {e}"),
        }
    }
    Ok(())
}

fn run_dummy(config_path: &Path, out: &Path) -> Result<()> {
    let config = Config::from_file(config_path)?;
    let planet = config.planet.resolve()?;
    let grid = GaussianGrid::for_truncation(config.truncation);
    log::info!(
        "{}: T{} grid {}x{}, planet {}",
        config_path.display(),
        config.truncation,
        grid.nlat,
        grid.nlon,
        planet.name
    );

    let fields_dir = out.join("fields");
    fs::create_dir_all(&fields_dir).with_context(|| format!("creating {}", out.display()))?;
    let meta = RunMeta {
        toyclim_version: env!("CARGO_PKG_VERSION"),
        git_hash: env!("TOYCLIM_GIT_HASH"),
        precision: RunMeta::precision(),
        model: config.model.as_str(),
        truncation: config.truncation,
        grid: &grid,
        sigma: &[],
        planet: &planet,
        output_interval_s: config.output_every.seconds(),
        config: serde_json::to_value(&config)?,
        calendar: None,
    };
    meta.write(&out.join("meta.json"))?;

    let fields = if config.output_fields.is_empty() {
        vec!["analytic".to_string()]
    } else {
        config.output_fields.clone()
    };
    let mut diag = fs::File::create(out.join("diagnostics.csv"))?;
    writeln!(diag, "step,time_s,global_mean")?;

    let steps_per_output = config.steps_per_output();
    let total = config.total_steps();
    let mut step = 0u64;
    loop {
        let t = step as f64 * config.dt.seconds();
        for f in &fields {
            let data = dummy_field(f, &grid, planet.rotation_rate, t)?;
            let mean = grid.integrate(&data, planet.radius)
                / (4.0 * std::f64::consts::PI * planet.radius * planet.radius);
            let data32: Vec<f32> = data.iter().map(|&x| x as f32).collect();
            let path = fields_dir.join(format!("{f}_{step:06}.npy"));
            npy::write(&path, &data32, &[grid.nlat, grid.nlon])?;
            if f == &fields[0] {
                writeln!(diag, "{step},{t},{mean:.17e}")?;
            }
        }
        if step >= total {
            break;
        }
        step = (step + steps_per_output).min(total);
    }
    log::info!("wrote output to {}", out.display());
    Ok(())
}

/// Analytic test field for the dummy model: a zonal wave-3 pattern on top of a
/// pole-to-pole gradient, drifting eastward at the planet's rotation rate.
/// f = sin φ + cos²φ cos 3(λ − Ω t)
fn dummy_field(name: &str, grid: &GaussianGrid, omega: f64, t: f64) -> Result<Vec<f64>> {
    if name != "analytic" {
        bail!("dummy model only provides the field \"analytic\", not {name:?}");
    }
    let mut out = Vec::with_capacity(grid.len());
    for j in 0..grid.nlat {
        let (mu, c2) = (grid.mu[j], 1.0 - grid.mu[j] * grid.mu[j]);
        for &lon in &grid.lon {
            out.push(mu + c2 * (3.0 * (lon - omega * t)).cos());
        }
    }
    Ok(out)
}

fn write_fields(model: &dyn Model, fields: &[String], dir: &Path) -> Result<()> {
    let g = model.grid();
    for f in fields {
        let field = model
            .field(f)
            .with_context(|| format!("model {} has no field {f:?}", model.kind()))?;
        let data32: Vec<f32> = field.data.iter().map(|&x| x as f32).collect();
        let shape: Vec<usize> = if field.nlev == 1 {
            vec![g.nlat, g.nlon]
        } else {
            vec![field.nlev, g.nlat, g.nlon]
        };
        npy::write(
            &dir.join(format!("{f}_{:06}.npy", model.step_count())),
            &data32,
            &shape,
        )?;
    }
    Ok(())
}

fn dump_restart(model: &dyn Model, config: &Config, dir: &Path) -> Result<()> {
    let (arrays, scalars) = model.restart_state();
    restart::write(dir, &arrays, &scalars, serde_json::to_value(config)?)?;
    Ok(())
}

/// The numerics a run steps with, read from a config echo: `dt`, `[diffusion]` and the
/// `[dynamics]` options that change the solution. Keys an echo lacks take the defaults from
/// before 2026-12-12 (no fixer, spectral transport, no sponge): only echoes written before the
/// defaults changed lack them, since `Config::parse` now fills them in.
fn numerics_of(echo: &serde_json::Value) -> serde_json::Value {
    let d = &echo["dynamics"];
    let sponge = &d["sponge"];
    let sponge = if sponge["enabled"].as_bool().unwrap_or(false) {
        serde_json::json!({
            "sigma_top": sponge.get("sigma_top").cloned().unwrap_or(0.02.into()),
            "tau": sponge.get("tau").cloned().unwrap_or("1day".into()),
        })
    } else {
        "off".into()
    };
    serde_json::json!({
        "dt": echo["dt"],
        "diffusion": echo["diffusion"],
        "energy_fixer": d["energy_fixer"].as_bool().unwrap_or(false),
        "tracer_transport": d["tracer_transport"].as_str().unwrap_or("spectral"),
        "sponge": sponge,
    })
}

/// Refuse a restart whose stored config stepped with other numerics than `config`: a changed
/// dt or default would otherwise switch the scheme in the middle of a run without a word.
fn check_restart_numerics(stored: &serde_json::Value, config: &Config) -> Result<()> {
    if stored.is_null() {
        log::warn!("restart has no config echo; numerics not checked");
        return Ok(());
    }
    let (old, new) = (
        numerics_of(stored),
        numerics_of(&serde_json::to_value(config)?),
    );
    if old != new {
        bail!(
            "the restart stepped with other numerics than this config; pin them in the case \
             to continue\n  restart: {old}\n  config:  {new}"
        );
    }
    Ok(())
}

/// Model time \[s\] of the last complete row of `diagnostics.csv` (second column), if any. A last
/// line without its newline, cut when a run was killed, does not count.
fn last_output_time(diagnostics: &Path) -> Result<Option<f64>> {
    let text = match fs::read_to_string(diagnostics) {
        Ok(t) => t,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(None),
        Err(e) => {
            return Err(e).with_context(|| format!("reading {}", diagnostics.display()));
        }
    };
    let complete = text.rfind('\n').map_or("", |i| &text[..i]);
    Ok(complete
        .lines()
        .rev()
        .find_map(|l| l.split(',').nth(1)?.trim().parse().ok()))
}

/// A restart into a folder that already holds output later than the restart: the climatology's
/// sums would count those days twice (question 293), so it is refused; without a climatology only
/// the rows of `diagnostics.csv` repeat, which is a warning. A true continuation, whose old output
/// ends at the restart, passes. On the safe side: the rows can be newer than the saved sums (a run
/// killed before its next `output_every`), and then the refusal is stricter than necessary.
fn check_run_folder(out: &Path, restart_time: f64, climatology: bool) -> Result<()> {
    let Some(last) = last_output_time(&out.join("diagnostics.csv"))? else {
        return Ok(());
    };
    if last <= restart_time + 1e-6 {
        return Ok(());
    }
    let what = format!(
        "{} already holds output up to day {:.3}, later than the restart (day {:.3})",
        out.display(),
        last / 86400.0,
        restart_time / 86400.0
    );
    if climatology {
        bail!("{what}: its climatology would count these days twice; use a new --out");
    }
    log::warn!("{what}: diagnostics.csv will hold these days twice");
    Ok(())
}

/// Go on with the moisture budget of the earlier segment in this folder; refused, before anything
/// is written, if its sums do not reach from the start of the climatology to the restart.
fn continue_moisture_budget(model: &mut dyn Model, file: &Path) -> Result<()> {
    let old: Option<serde_json::Value> = match fs::read_to_string(file) {
        Ok(t) => {
            Some(serde_json::from_str(&t).with_context(|| format!("reading {}", file.display()))?)
        }
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => None,
        Err(e) => return Err(e).with_context(|| format!("reading {}", file.display())),
    };
    model.continue_moisture_budget(old.as_ref()).map_err(|e| {
        anyhow::anyhow!(
            "{} does not end at this restart or belongs to another run ({e}): use a new --out, or \
             move the file away to begin the budget anew",
            file.display()
        )
    })
}

fn run_model(config: &Config, out: &Path, restart_dir: Option<&Path>) -> Result<()> {
    // before anything is written to `out`: the refused run must leave the earlier segment as it is
    let clim_dir = out.join("climatology");
    if config.climatology.as_ref().is_some_and(|c| {
        (c.heat_budget && clim_dir.join("heat_budget.json").exists())
            || (c.vapour_budget && clim_dir.join("vapour_budget.json").exists())
    }) && restart_dir.is_some()
    {
        bail!(
            "{} holds the heating or vapour budget of an earlier segment, which does not continue \
             through a restart: continue into a new --out",
            clim_dir.display()
        );
    }
    let planet = config.planet.resolve()?;
    let mut model = build_model(config).map_err(anyhow::Error::msg)?;
    if let Some(dir) = restart_dir {
        let r = restart::read(dir).with_context(|| format!("reading restart {}", dir.display()))?;
        check_restart_numerics(&r.config, config)
            .with_context(|| format!("restarting from {}", dir.display()))?;
        model
            .load_restart_state(&r.arrays, &r.scalars)
            .map_err(anyhow::Error::msg)?;
        log::info!(
            "restarted from {} at step {}",
            dir.display(),
            model.step_count()
        );
        check_run_folder(out, model.time(), config.climatology.is_some())?;
    }
    if let Some(c) = config.climatology.as_ref().filter(|c| c.moisture_budget) {
        model
            .enable_moisture_budget(c.start.seconds())
            .map_err(anyhow::Error::msg)?;
        if restart_dir.is_some() {
            continue_moisture_budget(model.as_mut(), &clim_dir.join("moisture_budget.json"))?;
        }
    }
    let fields_dir = out.join("fields");
    fs::create_dir_all(&fields_dir).with_context(|| format!("creating {}", out.display()))?;
    let sigma = model.sigma();
    let meta = RunMeta {
        toyclim_version: env!("CARGO_PKG_VERSION"),
        git_hash: env!("TOYCLIM_GIT_HASH"),
        precision: RunMeta::precision(),
        model: config.model.as_str(),
        truncation: config.truncation,
        grid: model.grid(),
        sigma: &sigma,
        planet: &planet,
        output_interval_s: config.output_every.seconds(),
        config: serde_json::to_value(config)?,
        calendar: config.orbit.as_ref().map(|o| {
            let orb = o.resolve(planet.rotation_rate);
            toyclim_core::system::calendar::Calendar::new(
                orb.year,
                orb.solar_day(),
                o.months.clone(),
            )
        }),
    };
    meta.write(&out.join("meta.json"))?;

    let fields: Vec<String> = if config.output_fields.is_empty() {
        model.field_names().iter().map(|s| s.to_string()).collect()
    } else {
        config.output_fields.clone()
    };
    let diag_path = out.join("diagnostics.csv");
    let append = restart_dir.is_some() && diag_path.exists();
    let mut diag = fs::OpenOptions::new()
        .create(true)
        .append(append)
        .write(true)
        .truncate(!append)
        .open(&diag_path)?;
    let header: Vec<&str> = model.diagnostics().iter().map(|(n, _)| *n).collect();
    if !append {
        writeln!(diag, "step,time_s,{}", header.join(","))?;
    }
    let header_names: Vec<String> = header.iter().map(|s| s.to_string()).collect();
    let write_diag = |model: &dyn Model, diag: &mut fs::File| -> Result<()> {
        let d = model.diagnostics();
        if d.len() != header_names.len() || d.iter().zip(&header_names).any(|((n, _), h)| n != h) {
            bail!("internal error: the set of diagnostics changed during the run");
        }
        let vals: Vec<String> = d.iter().map(|(_, v)| format!("{v:.17e}")).collect();
        writeln!(
            diag,
            "{},{},{}",
            model.step_count(),
            model.time(),
            vals.join(",")
        )?;
        Ok(())
    };

    let every = config.steps_per_output();
    let diag_every = config.steps_per_diagnostics();
    let total = config.total_steps();
    let mut stations =
        StationRecorder::new(model.as_ref(), &config.stations, &config.station_fields);
    let station_every = config.steps_per_station_sample();
    let station_dir = out.join("stations");
    let weather_dir = out.join("weather");
    let mut weather = match &config.weather {
        Some(w) => {
            let rec = WeatherRecorder::new(model.as_ref(), w, config.dt.seconds())
                .map_err(anyhow::Error::msg)?;
            weather_io::write_meta(&rec, &weather_dir, config.dt.seconds())?;
            Some(rec)
        }
        None => None,
    };
    let mut budget_months: Option<clim_io::BudgetMonths> = None;
    let mut clim = match &config.climatology {
        Some(c) => {
            let every = (c.every.seconds() / config.dt.seconds()).round() as u64;
            Some({
                let mut cl = Climatology::new(model.as_ref(), c.start.seconds(), every, &c.maps)
                    .map_err(anyhow::Error::msg)?;
                if c.monthly {
                    let o = config
                        .orbit
                        .as_ref()
                        .ok_or_else(|| anyhow::anyhow!("climatology.monthly needs an [orbit]"))?
                        .resolve(planet.rotation_rate);
                    cl.enable_monthly(toyclim_core::system::calendar::Calendar::new(
                        o.year,
                        o.solar_day(),
                        config.orbit.as_ref().unwrap().months.clone(),
                    ));
                }
                if let Some(e) = &c.energy_flux {
                    cl.enable_energy_flux(model.as_ref(), &e.pressures_hpa)
                        .map_err(anyhow::Error::msg)?;
                }
                match &cl.calendar {
                    Some(cal) if c.heat_budget || c.vapour_budget => {
                        let on = (c.heat_budget, c.vapour_budget);
                        let b = clim_io::BudgetMonths::new(
                            model.as_mut(),
                            cal.clone(),
                            c.start.seconds(),
                            on,
                            &clim_dir,
                        );
                        budget_months = Some(b.map_err(anyhow::Error::msg)?);
                    }
                    _ => {
                        if c.heat_budget {
                            model
                                .enable_heat_budget(c.start.seconds())
                                .map_err(anyhow::Error::msg)?;
                        }
                        if c.vapour_budget {
                            model
                                .enable_vapour_budget(c.start.seconds())
                                .map_err(anyhow::Error::msg)?;
                        }
                    }
                }
                cl
            })
        }
        None => None,
    };
    let mut step_stats = None;
    if let Some(c) = config
        .climatology
        .as_ref()
        .and_then(|c| c.step_stats.as_ref())
    {
        let n = c.every.seconds() / config.dt.seconds();
        if (n - n.round()).abs() > 1e-9 {
            bail!("climatology step_stats: every must be a multiple of dt");
        }
        let s = StepStats::new(model.as_ref(), n.round() as u64, &c.means);
        step_stats = Some(s.map_err(anyhow::Error::msg)?);
    }
    if restart_dir.is_some() {
        station_io::read_into(&mut stations, &station_dir, model.time())?;
        if let Some(w) = &weather {
            weather_io::truncate_after(w, &weather_dir, model.time())?;
        }
        if let Some(c) = clim.as_mut() {
            clim_io::read_into(c, &clim_dir)?;
        }
    }
    if model.step_count() == 0 {
        write_fields(model.as_ref(), &fields, &fields_dir)?;
        write_diag(model.as_ref(), &mut diag)?;
        stations
            .record(model.as_ref())
            .map_err(anyhow::Error::msg)?;
        if let Some(w) = weather.as_mut() {
            w.maybe_sample(model.as_ref()).map_err(anyhow::Error::msg)?;
        }
    }
    let t0 = Instant::now();
    let start_step = model.step_count();
    let first_diag = (model.time(), model.diagnostics());
    let meta_path = out.join("meta.json");
    let health = |model: &dyn Model| write_health(model, &first_diag, &planet, &meta_path);
    // steps with a vertical Courant number above 0.8 already reported in the log
    let mut vertical_warned = 0u64;
    while model.step_count() < total {
        model.step();
        let s = model.step_count();
        if s % station_every == 0 {
            stations
                .record(model.as_ref())
                .map_err(anyhow::Error::msg)?;
        }
        if let Some(c) = clim.as_mut() {
            c.maybe_sample(model.as_ref());
        }
        if let Some(x) = step_stats.as_mut() {
            let block = x.after_step(model.as_ref(), s == total);
            if let Some(b) = block.map_err(anyhow::Error::msg)? {
                clim_io::write_step_block(x, &b, &out.join("step_stats"), model.grid())?;
            }
        }
        if let Some(b) = budget_months.as_mut() {
            b.after_step(model.as_mut(), &clim_dir, s == total)?;
        }
        if let Some(w) = weather.as_mut() {
            if w.maybe_sample(model.as_ref()).map_err(anyhow::Error::msg)? {
                weather_io::write_chunk(w, &weather_dir)?;
                w.clear();
            }
        }
        // Checking every step is cheap (a scan of the spectral state) and stops a blow-up
        // before it pollutes outputs and statistics.
        if let Some(why) = model.failure() {
            health(model.as_ref())?;
            bail!("step {s} (t = {:.3} d): {why}", model.time() / 86400.0);
        }
        if !model.is_finite() {
            health(model.as_ref())?;
            let crash = out.join("restart_crash");
            dump_restart(model.as_ref(), config, &crash)?;
            let vertical = model
                .health()
                .and_then(|h| vertical_courant_note(&h))
                .map(|n| format!("; {n}"))
                .unwrap_or_default();
            bail!(
                "non-finite state at step {s} (t = {:.3} d){vertical}; state dumped to {}",
                model.time() / 86400.0,
                crash.display()
            );
        }
        let output_step = s % every == 0 || s == total;
        if output_step || s % diag_every == 0 {
            write_diag(model.as_ref(), &mut diag)?;
        }
        if output_step {
            health(model.as_ref())?;
            write_fields(model.as_ref(), &fields, &fields_dir)?;
            station_io::write(&stations, &station_dir)?;
            if let Some(w) = &weather {
                weather_io::write_chunk(w, &weather_dir)?;
            }
            if let Some(c) = &clim {
                clim_io::write(c, &clim_dir, model.grid().nlon)?;
                if budget_months.is_none() {
                    if let Some(b) = model.heat_budget() {
                        clim_io::write_heat_budget(&b, &clim_dir)?;
                    }
                    if let Some(b) = model.vapour_budget() {
                        clim_io::write_vapour_budget(&b, &clim_dir)?;
                    }
                }
                if let Some(b) = model.moisture_budget() {
                    fs::write(
                        clim_dir.join("moisture_budget.json"),
                        serde_json::to_string(&b)?,
                    )?;
                }
            }
            let d = model.diagnostics();
            let courant = d
                .iter()
                .find(|(n, _)| *n == "max_courant")
                .map(|x| x.1)
                .unwrap_or(f64::NAN);
            let h = model.health();
            let vertical = h
                .as_ref()
                .and_then(|h| h.get("vertical_courant_last"))
                .map(|p| format!("  vertical {}", courant_text(&p["value"])))
                .unwrap_or_default();
            // the run-health number (`primitive::health`, the one the stability limit and the
            // abort use): the largest of the run so far, not the last step's
            let spectral = h
                .as_ref()
                .and_then(|h| h.get("courant_max"))
                .map(|p| {
                    format!(
                        "  spectral Courant {} (largest so far)",
                        courant_text(&p["value"])
                    )
                })
                .unwrap_or_default();
            // |u| / cos φ · Δt / Δx on the grid at this step, not a stability measure here
            log::info!(
                "step {s:>7}  day {:>9.3}  grid zonal Courant {courant:.3}{spectral}{vertical}",
                model.time() / 86400.0
            );
            if let Some(h) = &h {
                let n = h["vertical_steps_above_warn"].as_u64().unwrap_or(0);
                if n > vertical_warned {
                    log::warn!(
                        "vertical Courant number above {} on {} steps since the last log line; {}",
                        toyclim_core::primitive::health::WARN,
                        n - vertical_warned,
                        vertical_courant_note(h).unwrap_or_default()
                    );
                    vertical_warned = n;
                }
            }
        }
    }
    if let Some(w) = &weather {
        weather_io::write_chunk(w, &weather_dir)?;
    }
    let wall = t0.elapsed().as_secs_f64();
    let days = (model.step_count() - start_step) as f64 * model.dt() / 86400.0;
    log::info!(
        "done: {days:.2} model days in {wall:.2} s wall ({:.2} model days / s)",
        days / wall.max(1e-9)
    );
    health(model.as_ref())?;
    dump_restart(model.as_ref(), config, &out.join("restart"))?;
    Ok(())
}

/// The vertical Courant numbers of a run-health record (last step and largest, with level,
/// σ, place and day), for the log and error messages; None when the model records none.
fn vertical_courant_note(h: &serde_json::Value) -> Option<String> {
    let f = |p: &serde_json::Value| -> Option<String> {
        Some(format!(
            "{} at level {} (σ {:.4}), {:.1}° lat {:.1}° lon, day {:.3}",
            courant_text(&p["value"]),
            p["level"].as_u64()?,
            p["sigma"].as_f64()?,
            p["lat"].as_f64()?,
            p["lon"].as_f64()?,
            p["day"].as_f64()?
        ))
    };
    Some(format!(
        "vertical Courant number |σ̇| Δt/Δσ of the last step {}; largest of the run {}",
        f(&h["vertical_courant_last"])?,
        f(&h["vertical_courant_max"])?
    ))
}

/// A Courant number from the run-health JSON: serde writes a non-finite value as null.
fn courant_text(v: &serde_json::Value) -> String {
    v.as_f64()
        .map_or_else(|| "non-finite".to_string(), |c| format!("{c:.3}"))
}

/// Write the model's run-health record (if any) into `meta.json` under `run_health`,
/// with the energy and water closure residuals of the run segment (first diagnostics of the
/// segment to now, computed as `tools/scorecard.py` does), and to `run_health.json`.
fn write_health(
    model: &dyn Model,
    first: &(f64, Vec<(&'static str, f64)>),
    planet: &toyclim_core::planet::Planet,
    meta_path: &Path,
) -> Result<()> {
    let Some(mut h) = model.health() else {
        return Ok(());
    };
    let (t1, d1) = (model.time(), model.diagnostics());
    let (t0, d0) = first;
    let get = |d: &[(&str, f64)], k: &str| d.iter().find(|(n, _)| *n == k).map(|x| x.1);
    let span = t1 - t0;
    let area = 4.0 * std::f64::consts::PI * planet.radius * planet.radius;
    let rate = |k: &str| Some((get(&d1, k)? - get(d0, k)?) / span / area);
    let mut closure = serde_json::Map::new();
    closure.insert("window_days".into(), (span / 86400.0).into());
    if span > 0.0 {
        if let (Some(e1), Some(e0), Some(toa), Some(sfc)) = (
            get(&d1, "energy"),
            get(d0, "energy"),
            rate("cum_toa_net"),
            rate("cum_sfc_net"),
        ) {
            let lat = |d: &[(&str, f64)]| get(d, "latent_energy").unwrap_or(0.0);
            let de = (e1 + lat(&d1) - e0 - lat(d0)) / span / area;
            closure.insert("energy_atm_W_m2".into(), (de - (toa - sfc)).into());
        }
        let lv = 2.5e6; // water, as the scorecard
        if let (Some(dw), Some(p), Some(e)) = (
            rate("latent_energy").map(|x| x / lv),
            rate("cum_precip"),
            rate("cum_evap"),
        ) {
            closure.insert("water_atm_mm_day".into(), ((dw - (e - p)) * 86400.0).into());
            if let (Some(dws), Some(ro), Some(oc)) = (
                rate("surface_water"),
                rate("cum_runoff"),
                rate("cum_ocean_uptake"),
            ) {
                closure.insert(
                    "water_system_mm_day".into(),
                    ((dw + dws + ro + oc) * 86400.0).into(),
                );
            }
        }
    }
    if let Some(o) = h.as_object_mut() {
        o.insert("closure".into(), serde_json::Value::Object(closure));
        o.insert("model_day".into(), (t1 / 86400.0).into());
    }
    let mut meta: serde_json::Value = serde_json::from_str(&fs::read_to_string(meta_path)?)?;
    if let Some(o) = meta.as_object_mut() {
        o.insert("run_health".into(), h.clone());
    }
    fs::write(meta_path, serde_json::to_string_pretty(&meta)?)?;
    fs::write(
        meta_path.with_file_name("run_health.json"),
        serde_json::to_string_pretty(&h)?,
    )?;
    Ok(())
}

fn bench(config: &Config) -> Result<()> {
    let mut model = build_model(config).map_err(anyhow::Error::msg)?;
    model.set_profiling(true);
    let total = config.total_steps();
    let t0 = Instant::now();
    for _ in 0..total {
        model.step();
    }
    let wall = t0.elapsed().as_secs_f64();
    let days = total as f64 * model.dt() / 86400.0;
    println!(
        "{} T{}: {total} steps, {days:.3} model days in {wall:.3} s -> {:.2} model days/s, {:.3} ms/step (threads: {})",
        model.kind(),
        config.truncation,
        days / wall,
        wall * 1e3 / total as f64,
        rayon_threads()
    );
    for (phase, secs) in model.profile() {
        println!(
            "  {phase:<18} {:8.3} ms/step  {:5.1}%",
            secs * 1e3 / total as f64,
            100.0 * secs / wall
        );
    }
    if let Some(h) = model.health() {
        let c = &h["courant_max"];
        println!(
            "  run health: spectral Courant max {:.3} ({:.1} m/s, σ {:.4}, lat {:.1}, day {:.2}); \
             steps above 0.8 / 1.0: {} / {}; top-level wind max {:.1} m/s",
            c["value"].as_f64().unwrap_or(f64::NAN),
            c["wind"].as_f64().unwrap_or(f64::NAN),
            c["sigma"].as_f64().unwrap_or(f64::NAN),
            c["lat"].as_f64().unwrap_or(f64::NAN),
            c["day"].as_f64().unwrap_or(f64::NAN),
            h["steps_above_warn"],
            h["steps_above_limit"],
            h["top_wind_max"]["value"].as_f64().unwrap_or(f64::NAN),
        );
    }
    let phys = model.physics_profile();
    let phys_total: f64 = phys.iter().map(|(_, s)| s).sum();
    if phys_total > 0.0 {
        println!("  physics by scheme (thread time summed over workers, share of physics):");
        for (name, secs) in &phys {
            println!("    {name:<20} {:5.1}%", 100.0 * secs / phys_total);
        }
    }
    if !model.is_finite() {
        bail!("state became non-finite");
    }
    Ok(())
}

fn rayon_threads() -> String {
    std::env::var("RAYON_NUM_THREADS").unwrap_or_else(|_| "default".into())
}

#[cfg(test)]
mod tests {
    use super::*;

    const CASE: &str = r#"
model = "primitive"
truncation = 21
levels = 10
dt = "30min"
length = "1day"
output_every = "1day"
forcing = { type = "held_suarez" }
"#;

    /// `world generate --fine` without further keys is `world remap --centres --plains --height --below-tops`, and
    /// `--fine-form centres` is `--centres` alone; without --fine there is no fine relief. (That the same settings give
    /// the same map is a test of `toyclim_terrain::fine`.)
    #[test]
    fn fine_is_the_remap_with_its_keys() {
        use toyclim_terrain::fine::{Form, NLAT};
        let parsed = |line: &str| {
            let Cmd::World { cmd } = Cli::try_parse_from(line.split_whitespace()).unwrap().cmd
            else {
                panic!("{line}")
            };
            cmd
        };
        let form = |line: &str| match parsed(line) {
            WorldCmd::Generate {
                fine, fine_form, ..
            } => fine.then_some(fine_form),
            _ => panic!("{line}"),
        };
        // everything else of the remap stays at what `--fine` uses
        let remap = |line: &str| match parsed(line) {
            WorldCmd::Remap {
                nlat,
                steps,
                k: None,
                dt: None,
                length: None,
                diffusion: None,
                coasts: false,
                no_restore_means: false,
                centres,
                near_sea,
                plains,
                height,
                below_tops,
                ..
            } if nlat == NLAT && steps == "abc" => {
                centre_settings(centres, near_sea, plains, height, below_tops).unwrap()
            }
            _ => panic!("{line}"),
        };
        let g = "toyclim world generate --seed 1";
        assert_eq!(form(g), None);
        assert_eq!(form(&format!("{g} --fine")), Some(Form::Plains));
        let all = remap("toyclim world remap W --centres --plains --height --below-tops");
        assert!(all.is_some());
        assert_eq!(Form::Plains.raster().centres, all);
        let old = form(&format!("{g} --fine --fine-form centres")).unwrap();
        assert_eq!(
            old.raster().centres,
            remap("toyclim world remap W --centres")
        );
        assert!(old.raster().centres.is_some_and(|c| Some(c) != all));
        assert_eq!(Form::Cells.raster().centres, remap("toyclim world remap W"));
        assert!(Cli::try_parse_from(format!("{g} --fine-form centres").split(' ')).is_err());
    }

    /// Same numerics pass; another dt, transport or fixer is refused; an echo from before the
    /// defaults changed (no `[dynamics]`, σ diffusion) matches only the pinned earlier values.
    #[test]
    fn restart_numerics_must_match() {
        let cfg = Config::parse(CASE).unwrap();
        let echo = serde_json::to_value(&cfg).unwrap();
        check_restart_numerics(&echo, &cfg).unwrap();
        check_restart_numerics(&serde_json::Value::Null, &cfg).unwrap();
        for other in [
            CASE.replace("30min", "20min"),
            format!("{CASE}[dynamics]\ntracer_transport = \"spectral\"\n"),
            format!("{CASE}[dynamics]\nenergy_fixer = false\n"),
        ] {
            let c = Config::parse(&other).unwrap();
            assert!(check_restart_numerics(&echo, &c).is_err(), "{other}");
        }
        let mut old = echo.clone();
        old["dynamics"] = serde_json::Value::Null;
        old["diffusion"]["temperature"] = "sigma".into();
        assert!(check_restart_numerics(&old, &cfg).is_err());
        let pinned = Config::parse(&format!(
            "{CASE}[diffusion]\ntemperature = \"sigma\"\n\
             [dynamics]\nenergy_fixer = false\ntracer_transport = \"spectral\"\n"
        ))
        .unwrap();
        check_restart_numerics(&old, &pinned).unwrap();
    }

    /// `[diffusion] conserve_energy`: the echo names it only when on, so a restart from before
    /// the key continues with it off; switching it at a restart is refused both ways.
    #[test]
    fn restart_with_the_energy_keeping_smoothing() {
        let off = Config::parse(CASE).unwrap();
        let on = Config::parse(&format!("{CASE}[diffusion]\nconserve_energy = true\n")).unwrap();
        let echo = |c: &Config| serde_json::to_value(c).unwrap();
        assert!(echo(&off)["diffusion"].get("conserve_energy").is_none());
        assert_eq!(echo(&on)["diffusion"]["conserve_energy"], true);
        check_restart_numerics(&echo(&off), &off).unwrap();
        check_restart_numerics(&echo(&on), &on).unwrap();
        assert!(check_restart_numerics(&echo(&off), &on).is_err());
        assert!(check_restart_numerics(&echo(&on), &off).is_err());
    }
}
