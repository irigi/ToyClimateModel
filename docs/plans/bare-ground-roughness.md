# Roughness of bare ground: how much does the land default of 0.1 m matter? (question 265)

Saved data and offline arithmetic only: no run, no change, no value proposed. Ordered by the coordinator on 2026-12-24.
**Method and limits below are written before the numbers.** Known to me already: 16.8 mm against 8.0 mm of daily evaporation from held-wet soil for 0.1 m against 4 mm
(`land-soil-resistance.md`, section 14); the model's day-night range at stations is about 3 K too small; three all-land station cells are at least half bare (Riyadh, Tamanrasset, "sahara" 24° N 10° E).

1. **What each land cell of the frozen Earth carries**, from code and stored configuration (`out/q56/gate_view/meta.json`).
2. **Share of land that is bare or sparse**: class 60 of the Copernicus map ("bare / sparse vegetation", plants on less than 10 %), per T42 cell; ice sheets apart.
3. **C_H and C_D** by the model's law (Louis 1979), z₀h = 0.1 z₀, for z₀ = 100, 10, 1 mm; at the lowest level and with 10 m as the reference height; neutral, and at the median Ri of day and night from item 4.
4. **Sensible heat at the three station cells**, hourly, gate year. The lowest-level state is found from the saved 2 m temperature, 10 m wind and skin temperature with the model's own profile functions
   (dry ground: the surface has the humidity of the air). Day: 10–16 h, night: 21–5 h solar time.
   - *Closure:* the rebuilt flux with 0.1 m against the saved flux: day mean within 10 %, night mean within 3 W m⁻². Missed: the numbers are printed, no reading.
   - *(i) Everything held* (air, skin): ΔH for 10 and 1 mm. This is the upper limit.
   - *(ii) Skin held,* the 2 m temperature diagnosed anew.
   - *(iii) Skin answers, air held:* longwave emission, sensible heat and a soil with the model's thermal inertia at the daily period, I √ω = 1414 · √(7.27·10⁻⁵) = 12.1 W m⁻² K⁻¹
     (phase left out). The day-night range of the 2 m temperature follows from it. In a real run the air would answer too.
   - *Beside it:* all all-land cells at least 80 % bare, in the 5-daily snapshots (00 UTC, so mostly nights), lowest level saved, wind from the hourly 10 m wind (method of `tools/night_coupling_earth.py`).
5. **Published values** by kind of ground, and sources for the form drag of relief, which speaks for a larger value on a cell of 300 km.

**What counts as relevant** (10 mm against 100 mm; 1 mm is printed):
- *for the day-night range:* |change| ≥ 0.3 K in (iii), mean of the three cells: a tenth of the missing 3 K. The sign is stated: a larger range helps, a smaller one makes the error worse.
- *for the heat of the land:* |ΔH| of (i), 24-hour mean of the three cells, times the bare share of the land, ≥ 1.4 W m⁻²: a tenth of the land's 14.0.
- Neither: "not relevant at this grid".
