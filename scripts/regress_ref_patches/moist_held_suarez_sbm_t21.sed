# P5 freeze (owner decision of 2026-12-02, stage F, 2026-12-03): the SBM defaults became
# deep_requires_pt = true and bl_trigger_rh = 0.85. The reference copy states them, so the old
# build runs the new configuration. Deliberate change, for the owner's sign-off.
/^convection = "sbm"$/a bl_trigger_rh = 0.85
/^convection = "sbm"$/a deep_requires_pt = true
