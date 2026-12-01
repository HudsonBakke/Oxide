# Release validation

From a Windows x64 checkout with the development prerequisites in the root README:

```powershell
git pull
python tests/run_release_checks.py
```

This is the same command used by Windows CI on pushes, pull requests and manual
workflow runs. It requires 64-bit Python 3.11+, stable Rust/MSVC, the .NET 10 SDK,
the Visual Studio C++ tools/Windows SDK, and DXC. It discovers Visual Studio and
PowerShell; an activated developer shell and an editable Python installation are
unnecessary. It does not change the machine execution policy or install language
bindings globally; its notice tool is built locally under `target/tools`.
Run against the default `target` directory with no `CARGO_TARGET_DIR` override.

The gate compiles all embedded shaders, checks the test layout/API contract and
Rust documentation, then runs **both Debug and Release**:

It also checks synchronized versions, MIT declarations and sample-asset provenance,
and generates the locked dependency license bundle. The pinned local notice tool
is built automatically on first use; this requires network access and can add
several minutes. See [licensing and versioning](licensing-versioning.md).

- Rust warning checks, integration tests, D3D12 WARP pixel readbacks, lifetime and
  allocation budgets; builds of the native DLL, tools and every Rust example.
- MSVC C and C++ header/link/runtime ABI checks; compilation of the C example.
- C# native-binding tests and builds of every C# example.
- Python native-binding tests and example-control checks using the selected DLL.
- Real C# publish and Python bundle relocation, launched from unrelated folders
  with Unicode/space paths, sidecar assets, stale-output removal, and missing-DLL
  failures. Hash checks verify the selected DLL reached each deployment.

It stops after the first failed command and marks remaining checks `not_run`.
Every executed command keeps its combined output and exit code. Each command has
a 20-minute timeout; timed-out Windows process trees are terminated. Inspect the
first failed log, fix the cause, then rerun the full gate. A diagnostic-only run
can use `--configuration Debug` or `--configuration Release`; the report labels
these as partial runs. `--timeout` changes the per-command limit in seconds.

Reports are written to `target/release-validation/report.md` and `report.json`,
with logs beside them. JSON records the commit, working-tree changes, environment,
commands, durations, status and native DLL SHA-256 hashes. CI uploads this directory
even on failure and adds the result to its job summary. A dirty checkout is useful
for development, but release evidence must come from the intended clean commit.
Logs may contain local paths; review them before sharing outside the project.

The slower paired release CPU comparison remains available through the manual
Windows workflow or the command in [performance.md](performance.md). WARP validates
rendering behavior, not hardware frame rate or adapter/driver compatibility.
None of these checks signs a release, packages the SDK, or replaces the later
reference-game and release-candidate checklist items.

## Interactive and hardware signoff

Automated reports always leave `manual_hardware_status` as `pending`. Record the
following observations separately for the **same commit** before release approval.
Do not turn a missing test into a pass. Record failures with reproduction steps.

| Check | Procedure and expected result |
| --- | --- |
| Startup and shutdown | Run HelloWindow in Rust, C, C# and Python. Close normally; no crash or hung process. Repeat with a fresh process. |
| Input and window lifecycle | In each first-person demo, test focus loss with held WASD/mouse buttons, minimize/restore, resize, F11 and cursor release. Follow the exact expectations in [application-lifecycle.md](application-lifecycle.md). Test physical-pixel sizing when moving between different-DPI displays if available. |
| Materials and shadows | Run Materials and Shadows in Rust, C# and Python. Exercise the documented controls. Confirm opaque/partial shadows, visible objects behind transparency, and directional/point/spot lighting. |
| Camera surfaces and overlays | Run Monitors and Menus in all three bindings. Confirm front-face visibility, independent live feeds, text, clipping and alpha blending while resizing. |
| Raycasting | Run Raycasting in all three bindings. Confirm the selected instance and nearest hit follow the visible geometry while moving. |
| Audio output | Run Audio in all three bindings using a real output device. Listen for directional/distance changes, looping and live settings. Check normal exit during playback. Record device changes or missing-device behavior and any failures. |
| Sustained hardware run | Run a representative 3D workload for at least 15 minutes. Include repeated scene/resource replacement, camera movement, resize/fullscreen and idle periods. Record frame times and private memory before/after warm-up and repeated cycles; investigate continuing growth, crashes or visible corruption. No universal FPS/RSS threshold is implied. |
| Deployment | Launch a relocated Release C# and Python game from Explorer and an unrelated terminal directory on a machine without the Oxide checkout; the chosen language runtime may be installed. Confirm assets, graphics and audio. No manual DLL copying or asset cleanup in game code. |

Use supported Windows versions and the GPU/driver combinations intended for the
release. Include at least one real hardware D3D12 adapter; record additional vendor
coverage and any untested combinations explicitly. A machine without optional
Graphics Tools is needed to confirm normal startup without the D3D12 debug layer.
Do not advertise an untested platform as validated.

Copy this record into the release issue or release notes preparation:

```text
Commit / clean checkout:
Automated report / CI run:
Date / tester:
Windows version / build:
CPU / RAM / GPU / driver:
Display resolution / DPI / audio endpoint:
Rust / .NET / Python versions:
Graphics Tools installed: yes / no
Each table row: PASS / FAIL / NOT TESTED, observations
Sustained run duration / workload / frame times / memory observations:
Untested platforms and devices:
Outstanding defects / release decision:
```

Item 10 implements this repeatable validation gate and signoff procedure. A passing
automated run alone is not a completed hardware signoff or a declaration of 1.0 readiness.

Package validation is a separate required CI workflow. Run
`python tests/run_package_checks.py --build` for the installed-consumer and SDK
checks described in [packages](packages.md), alongside this Debug/Release gate.
