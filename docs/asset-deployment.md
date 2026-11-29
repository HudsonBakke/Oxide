# Asset paths and deployment

Game code keeps ordinary asset paths:

```csharp
var content = new ContentManager();
var mesh = content.Load<Mesh>("assets/enemy.glb");
```

```python
content = ContentManager()
mesh = content.load(Mesh, "assets/enemy.glb")
```

```rust,ignore
let mesh = ContentManager::new().load::<Mesh>("assets/enemy.glb")?;
```

No working-directory changes, asset copying in game code, disposal blocks, or DLL
configuration are required. Build/publish tooling stages the files.

## Location rules

Each loader captures its game root when constructed. Relative loads use that root;
absolute loads retain their meaning. Later shell/current-directory changes do not
redirect the loader. Roots are resolved as follows:

| Language | Starting location |
| --- | --- |
| Rust / low-level C ABI | Directory containing the running executable |
| C# | `AppContext.BaseDirectory`, including when launched through `dotnet` |
| Python | Main script's directory; frozen applications use their executable directory |

From that starting location, Oxide selects the nearest directory containing
`oxide.game` or an `assets` folder. This supports development layouts such as
Cargo's `target/debug/examples` and scripts under `examples/python`. If no match
exists, the starting directory is used. Interactive Python hosts have no script
and capture their current directory when constructing a loader.

Build/deployment tooling writes `oxide.game` beside the application. It anchors a
shipped game even if an asset is accidentally missing, so an ancestor project's
assets do not silently substitute for missing deployment content. No search uses
the process's arbitrary launch directory as a runtime fallback.

Advanced hosts can override the root: Rust `with_root_directory` or
`with_directories`; C# `new ContentManager(rootDirectory: path)`; Python
`ContentManager(root_directory=path)`. `RootDirectory` / `root_directory` reports
it. Existing explicit-cache constructors retain their meaning; relative cache
paths are captured at construction. These overrides are optional, not onboarding
steps.

## C# build and publish

The examples now share one automatic build/publish target. `dotnet build` copies
the complete asset tree into the application's output, and `dotnet publish`
includes the assets and native library. Launching the result from another folder
works without the checkout as a runtime dependency.

```powershell
cargo build --locked --lib --examples --bins
dotnet publish examples/csharp/Raycasting/Raycasting.csproj -c Release -o dist/Raycasting
```

Use the full published directory. A framework-dependent .NET game still requires
its matching .NET runtime; normal .NET self-contained publishing is also available.
The shared targets are at `bindings/csharp/Oxide.NET/build/Oxide.Content.targets`;
future project templates/packages can import them automatically. Their default
asset source is the game's `assets` directory; repository examples override it to
the shared example assets. Game code does not perform this setup.

Generated asset output is marked and replaced on subsequent builds/publishes,
including `publish --no-build`, so deleted source files do not linger. The target
refuses to overwrite source assets or an unrelated unmarked asset directory.

## Rust/native and Python deployment tool

Build the SDK helper once in this source checkout:

```powershell
cargo build --locked --lib --bin oxide-deploy
```

Stage a Rust/native executable and its assets:

```powershell
.\target\debug\oxide-deploy.exe --app target/release/mygame.exe --assets assets --output dist/MyGame
```

The executable must already be built. For an application with multiple build
files, pass its build/publish directory as `--app`. A neighboring SDK `oxide.dll`
is included automatically for a single native executable; Rust games linked to
the crate do not require it. The helper itself needs no additional language
runtime. Shipping the helper as a ready-built SDK tool belongs to packaging.

For Python, supply a project directory with `main.py`, or an entry script whose
sibling modules form the project:

```powershell
.\target\debug\oxide-deploy.exe --app path/to/game --assets path/to/game/assets --output path/to/game/dist/MyGame --python
```

The tool includes game code, the asset tree, Oxide's Python package, and its native
library automatically. It excludes development directories such as `target`,
`bin`, `obj`, `dist`, `.git`, virtual environments, and bytecode caches. The staged
game runs with the user's installed Python:

```powershell
python path/to/game/dist/MyGame/main.py
```

No editable install, `PYTHONPATH`, `OXIDE_LIBRARY`, or manual DLL copy is needed.
Python's loader prefers the native library bundled in its package or beside the
entry script before checking development-tree locations. The interpreter's own
bytecode-cache behavior remains standard Python behavior. A standalone Python
interpreter bundler is not part of this asset-deployment step.

The helper builds a fresh sibling staging directory before replacing an earlier
Oxide-owned deployment. Unrelated output directories are refused; failed staging
leaves the existing deployment untouched. Output must be separate from inputs,
except the explicitly excluded `dist/` directory inside a project. Symlinks are
rejected rather than following files outside the supplied trees.

## Files to ship and writable caches

This version ships source assets, including all glTF/GLB external buffers and
images. Keep referenced sidecars inside the supplied asset tree with their relative
paths intact. The tools copy that tree recursively rather than selecting only
recognized top-level extensions. Missing/invalid dependencies report normal
content errors; they never return a stale cached mesh or material.

Compiled `.oxasset` files remain disposable, machine-local caches, not a portable
shipping format. They include canonical source dependency metadata and are rebuilt
when assets move or change. They are not a substitute for shipping source assets.
A source-free cooked-content format is outside this step.

The default cache is now `%LOCALAPPDATA%/Oxide/Cache`, with the OS temporary
location as fallback when the user-data variable is unavailable. Cache keys include
the canonical source path, asset type, and named selector. Games do not write
compiled caches into their install/assets directory. Loading still succeeds when
cache writes fail, including read-only or unavailable cache locations.

## Verification

All tests live under `tests/`. Rust checks relocate a real test executable and
load assets from an unrelated working directory, exercise explicit roots and
unwritable caches, and move glTF sources with external buffers. Windows CI also
publishes a C# application, deploys a Python game without runtime repository
imports, relocates both to Unicode paths, loads glTF/GLB buffers/images/materials,
removes stale output assets, and checks read-only runtime files and safe replacement.

Run `python tests/run_deployment_checks.py` after building the native library and
binaries. Normal Rust/content, binding, ABI, and example checks continue to run.
