# Plan: a locked world with the star over a chosen place

1 January 2027. **Plan only: no code, no run.** [r] recorded or read in the code, [g] guessed.

**Goal.** Take an imported or generated world, choose the place under the star and the star itself, and run it.

## 1. What exists, what is missing [r]
- **Case format:** `substellar_lon` (`config/v2.rs:67`); year and light follow from star and distance, a locked planet turns once a year (`v2.rs:413-440`). On a circular orbit without tilt the star stays over the equator (`system/orbit.rs:174`).
- **Stars:** a black body, or a spectrum file (`system/star.rs:16-19`). Only the Sun's file is in git. The recipe for TRAPPIST-1 and AD Leo, `tools/star_spectra.py`, is not in main yet (branch `planet-item-rules`).
- **Viewer:** already draws day side, day-night line and a ring under the star (`explorer.gd:973`, `atlas.gdshaderinc:261`) and turns a click into a place (`main.gd:1123`).
- **Missing:** the generator panel (nothing built; put off to viewer stage V2), a list of worlds (the start page lists only `cases/`, `start_page.gd:46`), any way to write a case from the viewer, and a template for a locked world with land.
- **Found while reading:** with the star over exactly 0° N, 0° E the live view draws no night, because (0, 0) there means "no sun" (`explorer.gd:1315`). Step 1 mends it.

## 2. Step 1: choose place and star in the viewer (own PR)
- **Where:** a small page "Locked world", opened from a new list of worlds on the start page. Not the generator panel: that makes worlds, this page uses one.
- **Place:** click, then "Star overhead here". The light moves at once. "Make the case" writes a new case file into the world's folder and opens it, paused.
- **Off the equator:** only the longitude can be used. The page says: "Without tilt the star stands over the equator only. It will stand over 0°, 40° E. At your place, 35° N, it stands 55° above the horizon." The ring is drawn there, not at the click. After step 2 a second button offers to turn the world.
- **Star:** "Sun, measured (TSIS-1)"; "TRAPPIST-1, computed spectrum (BT-Settl, 2600 K)"; "AD Leo, measured"; "Black body, … K". A star whose file is missing is grey, with the file's name and the recipe. It is **never** quietly replaced by a black body.
- **Light:** a number in W/m², also as a share of Earth's 1361.

## 3. Step 2: turn the world (own PR)
- **Form:** `toyclim world turn <world> --lat --lon --name`, for every kind of world; the viewer's button calls the same function. It moves the place along its meridian to the equator. It writes a **new** world; the old one stays.
- **Heights:** each new pixel takes the nearest old pixel. Blending would invent heights and drown or raise coasts. The new map has 0.25° or the old map's step if finer.
- **Coasts and poles:** a coast moves by up to about 0.2° on a 0.25° map. A grid cell is 5.6° wide at T21 and 2.8° at T42, so the cells' land shares change mainly because the cells lie differently on the land. Small islands and straits may change, and other land comes to lie at the poles. The result is **another planet**, not the old one seen from elsewhere.
- **What depends on the map:** the model takes land share and mountains from it at every start, so they follow. Soil water, snow and plants start anew. Rivers and lakes are worked out again from the turned map. Sub-grid relief is not written by any world yet. Plate history, `moment.csv`, `plates.json` and `relief/` stay with the old world and are not copied; the viewer says so. Old restarts do not fit the turned world and are not offered.
- **Record:** `world.json` gets mode `turn`, latitude, longitude, method, the old map's hash and the old `world.json` inside. `world turn --remake` needs the old map and checks its hash. Today only `earth` and `paint` worlds have a remake command; for imported and generated ones the settings are recorded, but the command must be typed again.
- **Tests,** on the committed test world and one small generated world:
  1. Turn by 0° gives the same bytes.
  2. A round continent with a known centre lands where the formula says. This shows a wrong direction; there and back does not.
  3. There and back, compared on the model grid, weighted by area. Limits [g]: land share of the cells 0.01 rms at T21, 0.02 at T42; mean height 10 and 20 m rms; land of the whole globe 0.002. Tried once, then frozen before the judged reading.

## 4. What planet it is
| | value | shown |
|---|---|---|
| year = rotation | follows from star and light; about 6 days for TRAPPIST-1 at 900 W/m², a year for the Sun at 1361 | yes, large |
| size, gravity | Earth's | yes |
| air | 1 bar nitrogen, 400 ppm CO₂, no ozone (as Hab 1) | yes |
| sea | 50 m deep, carries no heat | yes |
| tilt, orbit | none, circular | one line |
| start | 300 K, air at rest | in the case file |

CO₂ is fixed in step 1, because our heat radiation is wrong below 348 ppm (question 394). Luminosity and mass are on record for the Sun, TRAPPIST-1 (`star.rs:41`) and a 3000 K star (`docs/papers/haqq_misra2018.md`). For AD Leo they need a source first. For a black body the user types them.

## 5. The viewer's note
> **For information, not a benchmark.** Our records hold no check of a locked world with both land and sea. On the water planet Hab 1 our run of 28 December 2026 was warmer than all four published models: 248.6 K against 231.6 to 245.6 K, on the night side 230.1 K against 202.4 to 224.2 K. It had not settled after 20 years. In another locked test, with simplified heat radiation, our coldest night place was too cold: 234 K against about 240 K.

Added for a star outside the range: "Our absorption of starlight was fitted for the Sun and for stars of 3000 to 3400 K. This star lies outside." Sources: `progress/coordinator-2026-12-26.md` (29 Dec, 00:20), `progress.md` (front page), `progress/P7.md` (16 Dec), `progress/P8.md` ("Tidally locked worlds that exist"). They are replaced when a newer run is read (the planet tests of January).

## 6. Work, risks, left out
| | agent's working time [g] | machine |
|---|---|---|
| step 1 | 2 to 3 h | build about 5 min at 2 threads [r]; viewer checks; one 30-day run at T21, 5 to 7 min [r, like worlds] |
| step 2 | 1 to 2 h | tests under a minute [g]; one 30-day run |

- **Can go wrong:** a locked world with land may break down. Two warnings: a locked water planet of a 3000 K star, in air without CO₂, broke down on day 138 (29 Dec), and I found no case in main that starts air at rest over mountains with the full physics. Thirty days prove only that it starts. Then we report it and change no physics.
- **Also:** `planet-item-rules` and `planet-tests-january` change the same viewer files in Rust (`catalog.rs`, `inputs.rs`, `lib.rs`).
- **Left out:** tilt and oval orbits, other air, sea currents, plants, turning the plate history, the generator panel, any long run.
