//! Lowering of the typed physics and surface blocks of schema 2 to the internal
//! [`crate::config::PhysicsConfig`] and the schema-1 `[surface]` table.

use super::{copy_params, invalid, put, ConfigV2, SurfaceV2};
use crate::config::ConfigError;
use crate::config::SchemeConfig;
use toml::{Table, Value};

pub(super) fn lower_physics(c: &ConfigV2, t: &mut Table) -> Result<(), ConfigError> {
    let typed = c.radiation.is_some()
        || c.boundary_layer.is_some()
        || c.convection.is_some()
        || c.condensation.is_some()
        || c.clouds.is_some();
    if let Some(f) = &c.forcing {
        if typed {
            return Err(invalid(
                "use either [forcing] (an idealized bundle) or the typed physics blocks",
            ));
        }
        t.insert("forcing".into(), Value::Table(f.clone()));
        return Ok(());
    }
    if !typed {
        return Ok(());
    }
    let block = |b: &Option<SchemeConfig>| {
        b.as_ref().map(|b| {
            let mut x = b.params.clone();
            x.insert("scheme".into(), Value::from(b.scheme.as_str()));
            Value::Table(x)
        })
    };
    let mut p = Table::new();
    p.insert(
        "radiation".into(),
        block(&c.radiation).ok_or_else(|| invalid("world physics needs a [radiation] block"))?,
    );
    p.insert(
        "boundary_layer".into(),
        block(&c.boundary_layer)
            .ok_or_else(|| invalid("world physics needs a [boundary_layer] block"))?,
    );
    if let Some(v) = block(&c.convection) {
        p.insert("convection".into(), v);
    }
    if let Some(v) = block(&c.clouds) {
        p.insert("clouds".into(), v);
    }
    if let Some(cd) = &c.condensation {
        put(&mut p, "condensation", Value::Table(cd.clone()));
    }
    t.insert("physics".into(), Value::Table(p));
    Ok(())
}

pub(super) fn lower_surface(s: &SurfaceV2) -> Result<Table, ConfigError> {
    let mut t = Table::new();
    match s.geography.as_str() {
        "aquaplanet" => {}
        "all_land" => put(&mut t, "all_land", true),
        path => put(&mut t, "heightmap", path),
    }
    if let Some(x) = s.orography_filter {
        put(&mut t, "orography_filter", x);
    }
    if let Some(a) = &s.ice_snow_albedo {
        let pair = match a {
            Value::Array(v) => v.clone(),
            x => vec![x.clone(), x.clone()],
        };
        t.insert("ice_snow_albedo".into(), Value::Array(pair));
    }
    let empty = Table::new();
    let ocean = s.ocean.as_ref().unwrap_or(&empty);
    let mut ocean_map = vec![
        ("mixed_layer_depth", "mixed_layer_depth"),
        ("heat_transport", "ocean_heat_transport"),
        ("diffusivity", "ocean_diffusivity"),
        ("ekman", "ocean_ekman"),
        ("ekman_epsilon", "ocean_ekman_epsilon"),
        ("ekman_alpha", "ocean_ekman_alpha"),
        ("ekman_return", "ocean_ekman_return"),
        ("albedo", "ocean_albedo"),
        ("initial", "initial"),
        ("salinity", "ocean_salinity"),
    ];
    match ocean.get("model").and_then(Value::as_str).unwrap_or("slab") {
        "slab" => {}
        "fixed_sst" => put(&mut t, "fixed", true),
        "prescribed" => {
            // AMIP-style: monthly SST and sea-ice concentration from files
            put(&mut t, "fixed", true);
            if !ocean.contains_key("sst") {
                return Err(invalid(
                    "ocean model \"prescribed\" needs `sst` (a .npy path)",
                ));
            }
            ocean_map.extend([
                ("sst", "prescribed_sst"),
                ("sea_ice", "prescribed_sic"),
                ("ice_thickness", "prescribed_ice_thickness"),
                ("snow_on_ice", "prescribed_ice_snow"),
            ]);
        }
        "wind_driven" => return lower_wind_ocean(s, ocean, t),
        other => return Err(invalid(format!("unknown ocean model {other:?}"))),
    }
    ocean_map.push(("model", ""));
    for (k, v) in ocean {
        let (_, to) = ocean_map
            .iter()
            .find(|(from, _)| from == k)
            .ok_or_else(|| invalid(format!("unknown key {k:?} in [surface.ocean]")))?;
        if !to.is_empty() {
            t.insert(to.to_string(), v.clone());
        }
    }
    lower_land_and_ice(s, &mut t)?;
    Ok(t)
}

/// `model = "wind_driven"` (P6b): its own keys go into the nested block `wind_ocean`.
fn lower_wind_ocean(s: &SurfaceV2, ocean: &Table, mut t: Table) -> Result<Table, ConfigError> {
    put(&mut t, "mixed_layer_depth", 50.0);
    let mut own = Table::new();
    for (k, v) in ocean {
        let to = match k.as_str() {
            "model" => continue,
            "mixed_layer_depth" | "initial" => k.as_str(),
            "albedo" => "ocean_albedo",
            "salinity" => "ocean_salinity",
            "layer_depth"
            | "reduced_gravity"
            | "stommel_cells"
            | "friction_min"
            | "diffusivity"
            | "vertical_diffusivity"
            | "ekman_epsilon"
            | "initial_deep"
            | "initial_state" => {
                own.insert(k.clone(), v.clone());
                continue;
            }
            _ => {
                return Err(invalid(format!(
                    "key {k:?} in [surface.ocean] is unknown for model \"wind_driven\""
                )))
            }
        };
        t.insert(to.to_string(), v.clone());
    }
    t.insert("wind_ocean".into(), Value::Table(own));
    lower_land_and_ice(s, &mut t)?;
    Ok(t)
}

fn lower_land_and_ice(s: &SurfaceV2, t: &mut Table) -> Result<(), ConfigError> {
    if let Some(land) = &s.land {
        copy_params(
            "surface.land",
            land,
            &[
                ("heat_capacity", "land_heat_capacity"),
                ("soil_heat_capacity", "soil_heat_capacity"),
                ("soil_conductivity", "soil_conductivity"),
                ("albedo", "land_albedo"),
                ("bucket_capacity", "bucket_capacity"),
                ("initial_bucket", "initial_bucket"),
                ("snow_cover_scale", "snow_cover_scale"),
                ("snow_cap", "snow_cap"),
                ("soil_evaporation", "soil_evaporation"),
                ("bare_fraction", "bare_fraction"),
                ("evaporable_water", "evaporable_water"),
                ("readily_evaporable", "readily_evaporable"),
                ("dry_layer", "dry_layer"),
                ("vapour_diffusivity", "vapour_diffusivity"),
            ],
            t,
        )?;
    }
    // Sea ice: zero-layer thermodynamics (P2).
    if let Some(ice) = &s.sea_ice {
        let mut ice = ice.clone();
        if let Some(v) = ice.remove("enabled") {
            let on = v
                .as_bool()
                .ok_or_else(|| invalid("sea_ice.enabled must be a bool"))?;
            put(t, "sea_ice", on);
        }
        copy_params(
            "surface.sea_ice",
            &ice,
            &[
                ("freezing_point", "sea_freeze"),
                ("h0", "ice_h0"),
                ("max_thickness", "ice_h_max"),
                ("initial_thickness", "initial_ice"),
                ("initial_snow", "initial_ice_snow"),
            ],
            t,
        )?;
    }
    Ok(())
}
