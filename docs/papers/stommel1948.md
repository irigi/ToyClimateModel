# Stommel (1948), The westward intensification of wind-driven ocean currents

Trans. Amer. Geophys. Union 29 (2), 202–206. Read in full on 2026-12-12 (scan on the "Classic papers"
page of the University of Exeter). **Read after the gyre test was written and had passed**: the test
used the solution from memory. The comparison below found no difference, so nothing was changed.

- Homogeneous layer of depth D, shores at x = 0, λ and y = 0, b; stress −F cos(πy/b); friction −Ru, −Rv;
  steady and linear; h ≪ D (eqs. 1–3, 7).
- u = ∂ψ/∂y, v = −∂ψ/∂x (8); ∇²ψ + α ∂ψ/∂x = γ sin(πy/b), α = (D/R) ∂f/∂y, γ = Fπ/(Rb) (6, 9);
  ψ = 0 on the shores (10).
- ψ = γ (b/π)² sin(πy/b) [p e^{Ax} + q e^{Bx} − 1] (19); A, B = −α/2 ± √(α²/4 + (π/b)²);
  p = (1 − e^{Bλ}) / (e^{Aλ} − e^{Bλ}), q = 1 − p (20).
- Examples: λ 10 000 km, b 6249 km (printed as 2π × 10⁸ cm), D 200 m, F 1 dyn cm⁻², R 0.02 (cgs),
  ∂f/∂y 10⁻¹³ cm⁻¹ s⁻¹.

**In `crates/toyclim-core/tests/ocean_layer.rs`:** the opposite sign of ψ and the transport instead of the
velocity streamfunction, R = ρ r H: H γ (b/π)² = F b/(ρ r π). Basin, r and F are the model's, not the
paper's examples.
