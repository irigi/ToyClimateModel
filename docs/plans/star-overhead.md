# Plan: a locked world with the star over a chosen place

1 January 2027. Accepted with changes the same day (question 460); the changes are worked in. **First comes a trial without the viewer (section 7).** [r] recorded or read in the code, [g] guessed.

**Goal.** Take an imported or generated world, choose the place under the star and the star itself, and run it.

## 1. What exists, what is missing [r]
- **Case format:** `substellar_lon` (`config/v2.rs:67`); year and light follow from star and distance, a locked planet turns once a year (`v2.rs:413-440`). On a circular orbit without tilt the star stays over the equator (`system/orbit.rs:174`).
- **Stars:** a black body, or a spectrum file (`system/star.rs:16-19`). Only the Sun's file is in git. The recipe for TRAPPIST-1 and AD Leo, `tools/star_spectra.py`, is not in main yet (branch `planet-item-rules`).
- **Viewer:** already draws day side, day-night line and a ring under the star (`explorer.gd:973`, `atlas.gdshaderinc:261`) and turns a click into a place (`main.gd:1123`).
- **Missing:** the generator panel (nothing built; put off to viewer stage V2), a list of worlds (the start page lists only `cases/`, `start_page.gd:46`), any way to write a case from the viewer, and a template for a locked world with land.
- **Found while reading:** with the star over exactly 0° N, 0° E the live view draws no night, because (0, 0) there means "no sun" (`explorer.gd:1315`). Step 1 mends it.

## 2. Step 1: choose place and star in the viewer (own PR)
- **Where:** a small page "Locked world", opened from a new list of worlds on the start page. Not the generator panel: that makes worlds, this page uses one. The other set-up panels stay put off (29 December); this page alone is the exception.
- **Place:** click, then "Star overhead here". The light moves at once. "Make the case" writes a new case file into the world's folder and opens it, paused.
- **Off the equator:** only the longitude can be used. The page says: "Without tilt the star stands over the equator only. It will stand over 0°, 40° E. At your place, 35° N, it stands 55° above the horizon." The ring is drawn there, not at the click. After step 2 a second button offers to turn the world.
- **Star:** "Sun, measured (TSIS-1)"; "TRAPPIST-1, computed spectrum (BT-Settl, 2600 K)"; "AD Leo, measured"; "Black body, … K". A star whose file is missing is grey, with the file's name and the recipe. It is **never** quietly replaced by a black body. AD Leo stays grey until a published source for its luminosity and mass is cited in the case. `tools/star_spectra.py` comes in with this step, byte for byte the file of `planet-item-rules`.
- **Sea:** two named choices, each with what it costs:
  - **"Quick look: 1 m sea"** (default). The water follows the light within weeks [g]. Ice on the night side can go on growing for decades: our Hab 1 run had a 1 m sea and had **not** settled after 20 years [r].
  - **"50 m sea: decades to settle."** One such planet, with a day and a night, settled within 25 years [r].
  - Under both: "A short run shows weather, not climate. Sea ice behaves differently over 1 m of water."
  - *Why 1 m may be used:* without tilt and with a round orbit there are no seasons. In THAI the UM used 1 m; the paper says the sea's set-up "does not affect the time averaged steady state of the atmosphere" (Sergeev et al. 2022, p. 2 and Table 2; looked up in the paper). It says so of a planet without land.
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
  3. There and back, compared on the model grid, weighted by area. Limits, **guesses** for a tool's own test: land share of the cells 0.01 rms at T21, 0.02 at T42; mean height 10 and 20 m rms; land of the whole globe 0.002. Tried once, then frozen. **Result, 1 January 2027: 1 and 2 met; 3 not met on the model grid in this wording**, with up to 0.027 (T21) and 0.054 (T42) in land share, 36 and 84 m.
     **Changed after the numbers were seen** (coordinator's ruling, same day): there and back is compared with the old map cut into the same 0.25° pixels, limits unchanged. So worded it is met: at most 0.0014 and 0.0027, 2.2 and 3.8 m. Both tables: `docs/progress.md`, entry "`toyclim world turn`".
     *Why cutting alone changes the cells:* the model gives each pixel whole to the cell its centre lies in, also where the cell's edge runs through the pixel (`crates/toyclim-core/src/grid.rs`, `box_average`, lines 294 to 348; called in `surface/geography.rs:28` and `:30`). On a map of 1° or 2° steps the pixels at the edges are large, so a cell gets too much or too little of them. Cut finer, the same map is shared out better. This is a small fault of its own: question 461, open, nothing changed.

## 4. What planet it is
| | value | shown |
|---|---|---|
| year = rotation | follows from star and light; about 6 days for TRAPPIST-1 at 900 W/m², a year for the Sun at 1361 | yes, large |
| size, gravity | Earth's | yes |
| air | 1 bar nitrogen, 400 ppm CO₂, no ozone (as Hab 1) | yes |
| sea | 1 m or 50 m deep (section 2), carries no heat | yes |
| tilt, orbit | none, circular | one line |
| start | 300 K, air at rest | in the case file |

CO₂ is fixed in step 1, because our heat radiation is wrong below 348 ppm (question 394). Luminosity and mass are on record for the Sun, TRAPPIST-1 (`star.rs:41`) and a 3000 K star (`docs/papers/haqq_misra2018.md`). For a black body the user types them.

## 5. The viewer's note
> **For information, not a benchmark.** Our records hold no check of a locked world with both land and sea. On the water planet Hab 1 our run of 28 December 2026 was warmer than all four published models: 248.6 K against 231.6 to 245.6 K, on the night side 230.1 K against 202.4 to 224.2 K. It had a 1 m sea and had not settled after 20 years. In another locked test, with simplified heat radiation, our coldest night place was too cold: 234 K against about 240 K.

Added for a star outside the range: "Our absorption of starlight was fitted for the Sun and for stars of 3000 to 3400 K. This star lies outside." Sources: `progress/coordinator-2026-12-26.md` (29 Dec, 00:20), `progress.md` (front page), `progress/P7.md` (16 Dec), `progress/P8.md` ("Tidally locked worlds that exist"). They are replaced when a newer run is read (the planet tests of January).

## 6. Work, risks, left out
| | agent's working time [g] | machine |
|---|---|---|
| step 1 | 2 to 3 h | build about 5 min at 2 threads [r]; viewer checks; one 30-day run at T21, 5 to 7 min [r, like worlds] |
| step 2 | 1 to 2 h | tests under a minute [g]; one 30-day run |

- **Can go wrong:** a locked world with land may break down. Two warnings: a locked water planet of a 3000 K star, in air without CO₂, broke down on day 138 (29 Dec), and I found no case in main that starts air at rest over mountains with the full physics. Thirty days prove only that it starts. Then we report it and change no physics.
- **Also:** `planet-item-rules` and `planet-tests-january` change the same viewer files in Rust (`catalog.rs`, `inputs.rs`, `lib.rs`).
- **Left out:** tilt and oval orbits, other air, sea currents, plants, turning the plate history, the generator panel, any long run.

## 7. Trial before the viewer
Written and pushed before the run starts. **Information, no benchmark.** Case: [star-overhead-trial.toml](star-overhead-trial.toml), where every setting and its source is named. In short: the committed test world at T21, star over the coast at 0° N, 215° E, TRAPPIST-1's computed spectrum, 900 W/m², 6.1 days, Earth's size and gravity, 1 m sea, 300 K, air at rest, the three repairs and the cloud constants x787 (at that time not yet confirmed; on the same afternoon they were **not** confirmed) as in the planet round.

**It holds if all of these are met** (`tools/star_trial.py` reads them and nothing else):
1. The program ends with 0 on the last day; every saved number is finite.
2. The spectral and the vertical Courant number never pass 1.0. Steps above 0.8 are named.
3. Energy closure within 0.5 W/m² over the whole run. Water closure within 0.001 mm/day **from day 1 on**. The first day's water is printed and not judged: its books are known to be off (question 434).
4. Ground between 150 and 350 K in every cell and step, air between 120 and 350 K in the 5-daily snapshots. The model has no such limits of its own; these are **chosen here**. Hab 1 had 180 to 317 K at the ground. More than 0.1 kg/kg of vapour stops the program by itself.

The global mean is printed beside the tested range of 285 to 302 K; leaving that range is no miss.

**Order:** 30 days. If they hold, 200 days from the start with the same case. If either does not hold: stop, no viewer code, no change of physics; report day, place, values and the last output. One or two maps are looked at as information. Then wait for the coordinator.

**Result, 1 January 2027: both runs hold by this rule.** Numbers and figure: `docs/progress.md`, entry "A locked world with land, mountains and sea holds for 200 days". The climate is far from settled after 200 days. The 30 days repeated with the program's default cloud constants, which the page uses, hold too.
