# Showers and convective cloud that do not hang on the time step: design (questions 305–309)

Investigation week, first stage. Sources and existing programs only; no model code is changed.

## P. Pilot with existing keys (written 2026-12-26, before its first number)
**Purpose:** to find columns that show the fault that is left when the humidity trigger is off. The two known shower columns S2 and S5 rain at every step then, so they cannot show it.
**No verdict, no limits.** The numbers only choose columns; whatever is seen here is no longer blind and will be named as such.
- Program: `columns_of_the_convection_switch` (test code, unchanged), 300 days, last 200 read, one start each.
- Columns: fixed sea at 285, 290, 295, 300 K with wind 2.5, 5, 8 m/s, with and without clouds; a day-and-night sun over a 2 m and a 50 m deep sea and over wet land (one soil layer).
- Settings: as is; trigger off; trigger off with "shallower" and with "qref"; trigger off with the closure `lengthen_tau_q`; the last two together.
- Steps 15, 7.5 and 3.75 min. One thread.
- Read: share of steps with raining convection, showers per day, their length in minutes, share of the convective rain in showers of at most 2 steps, exits, rain in its two parts, longwave, sunlight, cover.
