# Packages and the Windows x64 SDK

Download `oxide-packages-windows-x64-<commit>` from a successful run of the
**Windows packages and isolated consumers** workflow, then extract the SDK zip
inside it. Native binaries, compiled shaders and notices are included. C# and
Python users do not need Rust, DXC or a C++ compiler. Games require Windows x64
and a hardware D3D12 adapter.

| Artifact | Contents |
| --- | --- |
| `oxide-<version>.crate` | Rust sources, precompiled shader bytecode, examples, assets and notices. Consumer builds do not invoke DXC. |
| `Oxide.NET.<version>.nupkg` | .NET assembly/XML documentation, native DLL, transitive build/publish integration and notices. |
| `oxide_engine-<version>-py3-none-win_amd64.whl` | Python bindings and DLL, tagged Windows x64 rather than as a portable pure-Python wheel. |
| `oxide-sdk-<version>-windows-x64.zip` | All packages, unpacked Rust source, C header/import library, native runtime, deployment tool, CMake integration, starters and notices. |

`manifest.json` records versions, source commit in CI, compiler, DLL imports,
shader hashes and artifact hashes. `SHA256SUMS` also covers the manifest. These
are development/CI artifacts; registry publication and the 1.0 release are
separate release decisions. Building them requires no registry credentials.

## Start coding

Install your chosen language/toolchain: .NET 10 SDK, 64-bit Python 3.11+, Rust/MSVC,
or MSVC with CMake 3.20+ for low-level C/C++. Open an SDK `starters/` directory.
Keep the SDK structure intact so its local package references resolve.

- **C#:** from `starters/csharp`, run `dotnet run`. The supplied NuGet configuration
  finds the included package. Native files, assets and notices are copied on build
  and publish, including transitive consumption through another managed project.
- **Rust:** from `starters/rust`, run `cargo run`. Cargo builds from the SDK crate
  and fetches its dependencies as usual. The supplied configuration selects
  Windows x64 and a static C runtime.
- **Python:** from `starters/python`, run `python run.py`. Generated startup
  boilerplate creates a virtual environment and installs the SDK wheel on first
  run. Later runs reuse it. Game code lives in `main.py`; no environment handling
  or resource cleanup is added to the Game class. Existing projects can install
  the wheel directly once, using their chosen interpreter/environment.
- **C/C++:** from `starters/c`, run `cmake -S . -B build`, then
  `cmake --build build --config Release`. Run `build/Release/MyGame.exe`.
  `oxide_add_game` handles linking and runtime staging. C++ uses the C ABI;
  no C++ object wrapper is added.

Games keep ordinary asset variables and Update/Draw callbacks. Users do not copy
DLLs, compile shaders or add asset-disposal code. The planned VS Code Create Game
workflow will build on these packages after the 1.0 readiness work.

## Deploy

C# uses standard `dotnet publish`; the package supplies assets, native runtime and
`oxide-licenses/`, including `--no-build` publish. Unsupported explicit targets
are rejected. For Rust, C/C++ and Python use the SDK's `bin/oxide-deploy.exe` with
`--app`, `--assets` and `--output`; add `--python` for Python. The tool supplies
runtime/binding files and notices automatically. Source assets and glTF sidecars
stay together; caches remain per-user and disposable. See [deployment](asset-deployment.md).

Python deployments require Python. Framework-dependent C# deployments require
.NET. Native distribution binaries use a static C runtime, checked for accidental
Visual C++ redistributable/debug-runtime and DXC imports. Windows supplies system
DLLs. Keep generated `oxide-licenses/` with a distribution; build tools handle
this as infrastructure, not game code.

## Maintainer build and verification

With the contributor prerequisites installed, run:

```powershell
python tests/run_package_checks.py --build
```

This prepares shaders/notices, builds native release binaries, creates artifacts
under `target/packages/`, and checks installed consumers. After preparation,
`python scripts/build-packages.py` rebuilds artifacts and
`python tests/run_package_checks.py` checks existing artifacts independently.
Stale or modified notice inputs are rejected.

The package workflow runs alongside the Debug/Release engine workflow; both must
pass for release signoff. Checks use temporary Unicode/space directories outside
the checkout, fresh Python and NuGet environments, local packages and unrelated
working directories. They verify transitive publishing, linking, relocation,
missing-runtime failures, shader payloads and notices. Runtime probes remove
development path/library overrides. Rust builds solely from shipped sources and
bytecode. All test code remains under `tests/`.

Consumer checks exercise loading, ABI and content operations without a window.
The engine workflow separately verifies renderer output on WARP.
[Hardware, input and listening signoff](release-validation.md) still applies.
