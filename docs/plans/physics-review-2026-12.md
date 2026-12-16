# Review of the core physics code, December 2026 (draft, in progress)

Read at origin/main `20a1362`. Findings only; nothing was changed in the code.
Draft list, measurements still running:

1. Cloud scheme: fixed pressure bounds of Earth (680, 700, 750 hPa) decide low cloud at every surface pressure
   (`physics/clouds/low.rs:65, 100, 108`, `physics/clouds/mod.rs:137, 143, 147`). Confirmed on columns.
2. Orbit: substellar longitude uses the ecliptic longitude, not the right ascension
   (`system/orbit.rs:136`). Confirmed against exact geometry; matters for oblique synchronous planets.
3. Temperature-diffusion correction over mountains uses the U.S. Standard Atmosphere in absolute pressure
   (`primitive/tdiff.rs:19`). Off below 226 hPa surface pressure.
4. Weather stream stores pressure as a half-precision departure from 1013 hPa (`weather.rs:26`): infinite at 3 bar and 0.3 bar.
