# P5 freeze (owner decision of 2026-12-02, stage F, 2026-12-03): the SBM defaults became
# deep_requires_pt = true and bl_trigger_rh = 0.85. The reference copy states them, so the old
# build runs the new configuration. Deliberate change, for the owner's sign-off.
/^scheme = "sbm"$/a bl_trigger_rh = 0.85
/^scheme = "sbm"$/a deep_requires_pt = true
# P5 (owner decision of 2026-12-03, ruling 5 and step 3b; gate of 2026-12-05): the default
# snow_cover_scale became 8.8 kg m⁻² (was 15). The reference copy states it, so the old build
# runs the new configuration. Deliberate change, for the owner's sign-off.
/^\[surface.land\]$/a snow_cover_scale = 8.8
# Question 30 freeze (owner decision of 2026-12-11, ruling 3): the default saturation rule of the
# world physics became "ifs_mixed" (IFS Cy41r2 Part IV eqs. 7.4-7.6, 7.90). The reference copy
# states it, so the old build runs the new configuration. Deliberate change, for the owner's
# sign-off.
/^condensable = "water"$/a saturation = "ifs_mixed"
