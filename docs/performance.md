# Performance and memory

Oxide keeps performance management internal. Assets, mesh snapshots, and GPU
storage still retire automatically; game code does not dispose resources, sweep
caches, rebuild acceleration structures, or choose allocation policies.

## Changes from the item 8 baseline

| Path | Previous behavior | Current behavior |
| --- | --- | --- |
| Immutable texture aliases, including material textures | Copied RGBA/HDR pixel arrays despite sharing GPU identity | Share immutable CPU arrays and GPU identity |
| Mesh clones and draw snapshots | Copied every vertex and index immediately | Share arrays; mutable access detaches only the edited buffer |
| Warm mesh/world ray traversal | Allocated heap stacks for each query | Inline stack for normal trees, safe heap spill for exceptional depth |
| World-query candidates | Repeated ray normalization and matrix construction per mesh | Prepare the ray once and use captured instance matrices |
| Transformed ray bounds | Transform eight corners for each visited box | Compute the same affine interval directly in double precision |
| Draw-world publication | Allocate new instance/node vectors every frame | Reuse the previous completed scene's buffers after publication |
| Initial mesh BVH reserve | Reserve two nodes per triangle | Reserve for ordinary four-triangle leaves and grow if required |
| Renderer draw constants | Clone the active-light vector per mesh | Copy one small light value at a time |
| GPU mesh-cache retirement | Allocate a temporary set of live mesh IDs | Check the retained mesh-version key directly |

These changes preserve mesh identity, captured geometry, nearest-hit rules,
normal orientation, transparency/shadow behavior, cache formats, and the native
ABI. Mesh clones keep independent mutable behavior: editing one cannot change
another or a previously completed frame. Requesting mutable access still marks
geometry changed, as before. Recalculating tangents detaches vertices as needed.

## Allocation and lifetime budgets

Ordinary warmed ray queries and a stable drawn-world workload have a zero-heap-
allocation budget in the native core. Texture aliasing, including material texture getters, has the same
budget regardless of image size. First use, new scene sizes, geometry edits,
resource creation, and unusually deep traversal may allocate normally.

The private tests use a thread-local global-allocator counter. Assertions check
allocation requests rather than elapsed time, avoiding machine-speed and scheduler
noise. An eight-corner oracle checks affine bounds under rotation, reflection,
nonuniform scale, flattened scale, translation, and pivots. Stack spill tests
verify LIFO order beyond inline capacity; existing ray oracles still check hits.

Two sets of world instance/node buffers are reused while the scene remains active.
A much smaller nonempty scene automatically trims disproportionate spare
capacity with hysteresis; ordinary steady frames keep reusing their buffers.
An empty completed draw frame releases the index, snapshot cache, and their spare
capacities automatically. Game shutdown does the same. Retained hit values can
still retain their mesh, just like ordinary references. Copy-on-write tests verify
that old snapshots survive source edits and that only the changed buffer detaches.
Texture tests verify shared RGBA/HDR storage and release after the last owner.

BVHs remain mesh-owned and shared by immutable queries; changes invalidate them.
A balanced 512-triangle fixture needs roughly 255 nodes rather than a reservation
for 1,024 nodes. Degenerate/unbalanced data grows the vector as necessary; there is
no artificial geometry-size or traversal-depth cutoff.

Native allocation estimates supplied to .NET remain conservative retained-size
estimates. They are not exclusive-allocation or process-RSS counters, and shared
owners can be counted more than once. Engine ownership tests, allocation budgets,
and actual process/GPU measurements answer different questions.

## Reproduce the measurements

A paired release report runs the same generated workloads against item 8's
`8f9a4503328f22464ec9e7255ecea46e0d6cc1c0` and the current checkout, on the same
Windows runner:

```powershell
python tests/run_performance_checks.py --baseline 8f9a4503328f22464ec9e7255ecea46e0d6cc1c0
```

This requires a git checkout and previously compiled shaders. It uses an isolated
baseline worktree and a shared Cargo target directory for dependencies. The
baseline receives only test instrumentation; both measurements execute their
respective production implementations. Reports are written to
`target/performance/comparison.json` and `.md`, and to the GitHub Actions job
summary. The report covers:

- 128 clones of a 1 MiB texture and 128 aliases obtained from a material using that texture.
- 2,000 nearest-hit mesh rays against a 512-triangle mesh.
- 2,000 world rays across 256 registered draw instances of that mesh.
- 50 publications of an unchanged 256-instance scene after warmup.

Timings use optimized release builds and are informational, not hard CI gates.
Allocation counts and bytes measure requests during each batch, not retained RSS.
The current core must make zero allocation requests for these warmed workloads.
Small timing differences can reflect runner noise; the measurements are not FPS
promises. Ordinary CI runs the deterministic budgets and full behavior suites.
Run the Windows workflow manually, or include `[performance]` in a commit message,
to request the slower paired release job as well.

For interactive benchmarking of existing mesh collision workloads:

```powershell
cargo bench --locked --bench collision
```

## Practical limits and remaining measurements

C# and Python still allocate their own wrapper/result values and incur interop
costs. Native zero-allocation counts do not mean a managed game has no GC activity.
Load content when needed and retain it in ordinary fields/collections while in
use, instead of decoding assets in Draw. Shared immutable clones now avoid copying
large image payloads across these boundaries.

The current renderer waits for GPU completion at frame end. Constant buffers grow
in upload pages, descriptor capacity is finite, and shadows/transparency add render
passes. See [resource capacity](resources.md) and [shadow limits](shadows.md).
WARP tests verify rendering and GPU resource retirement; their timings do not
represent a player's physical GPU. This step does not claim graphics FPS, hardware
VRAM budgets, or total-game memory from CPU microbenchmarks. Release validation
still needs representative scenes, target hardware, and frame-time/VRAM profiles.
No asynchronous frame-overlap or visual-quality changes are hidden in this pass.
