# Oxide 1.0 readiness checklist

This is the agreed implementation order, including the two additions placed
before the original audit. The initial release targets Windows x64/D3D12, Rust,
the C ABI (also used by C++), C#, and Python. Tests belong under `tests/`.

1. [x] Rect3D camera surfaces.
2. [x] Basic 2D rendering and menu text.
3. [x] Application startup and failure propagation.
4. [x] Window, input, and frame lifecycle.
5. [x] Automatic resource lifetime; no manual asset cleanup in game code.
6. [x] Raycasting.
7. [x] API/ABI review and automatic native compatibility checks.
8. [x] Asset deployment and working-directory-independent loading.
9. [x] Performance/memory pass, allocation budgets, and paired release profiling.
10. [x] Repeatable Debug/Release validation gate and hardware signoff procedure.
11. [x] MIT licensing, asset/dependency notices and synchronized versioning.
12. [x] Matched Rust, NuGet, Python wheel and native SDK artifacts with isolated consumer checks.
13. [ ] Reference game.
14. [ ] Documentation and release-candidate validation.

Items 1–12 are implemented; interactive window/focus checks for item 4 are described
in [the lifecycle guide](application-lifecycle.md). Completing implementation
items does not replace [manual/hardware release signoff](release-validation.md)
or the later release-candidate steps. Automated release reports leave hardware
signoff pending until it has actually been performed.
