# P3 (2026-11-17): the gray scheme's latitude-dependent optical depth is off by default and
# off in the tidally locked cases (prototype defect 4). With the old code, tau_pole = tau_eq
# (6, the default) gives the same uniform τ₀ = tau_eq bit for bit.
/^scheme = "gray"$/a tau_pole = 6.0
# P5 freeze (owner decision of 2026-12-02, stage F, 2026-12-03): the SBM defaults became
# deep_requires_pt = true and bl_trigger_rh = 0.85. The reference copy states them, so the old
# build runs the new configuration. Deliberate change, for the owner's sign-off.
/^scheme = "sbm"$/a bl_trigger_rh = 0.85
/^scheme = "sbm"$/a deep_requires_pt = true
# Question 30 freeze (owner decision of 2026-12-11, ruling 3): the default saturation rule of the
# world physics became "ifs_mixed" (IFS Cy41r2 Part IV eqs. 7.4-7.6, 7.90). The reference copy
# states it, so the old build runs the new configuration. Deliberate change, for the owner's
# sign-off.
/^condensable = "water"$/a saturation = "ifs_mixed"
