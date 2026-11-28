# GPU resource lifetime and capacity

A draw captures the geometry version and rendering state it needs. Dropping a
mesh or material after submitting its draw is safe: GPU buffers, texture data,
and descriptor ranges stay valid until the frame completes. Oxide currently
waits for the GPU at frame end, and only reclaims resources at these idle
boundaries. Reclamation must remain fence-protected if frames later overlap.

GPU mesh entries are retired when their CPU mesh is dropped or a newer drawn
geometry version replaces them. Immutable texture clones share an identity and
ownership token; their GPU entry survives while any clone remains alive.
Materials and the configured environment also own texture clones. Derived
irradiance/specular maps, normal views, material descriptor pairs, and environment
descriptor triplets are reclaimed with their source textures. Temporary texture
upload buffers are released after the GPU finishes their copy commands.

Shadow maps are reused between frames while needed. Slots beyond the completed
frame's shadow requests are released, and transmission maps are released after a
frame with no partial casters. Reserved views are reset before retired shadow
storage can be referenced again. Unused constant-buffer pages are also retired
at a later GPU-idle reset.

## Capacity and failure behavior

| Resource | Behavior |
| --- | --- |
| Constant uploads | Grow in 4 MiB pages; existing GPU addresses stay stable throughout the frame. Each individual constant record must be 1 byte through 64 KiB and is aligned to 256 bytes. Allocation failures return errors. |
| Ordinary descriptors | 2,463 reusable slots in the current 4,096-slot heap; 1,633 slots are reserved for HDR/shadows. Material pairs require 2 contiguous slots, environment tables 3. Fragmentation or exhaustion returns an error describing the requested/free/largest ranges. |
| Scene lights | At most 8 point, 8 spot, and 8 directional lights per draw. Extra lights produce a draw error, rather than disappearing silently. Clear or reduce active lights before retrying. |
| Shadow snapshots | At most 32 distinct shadow projections/settings per frame. Exceeding this returns a draw error; changing only intensity or color reuses a projection. |

Descriptor slots are returned to a coalescing allocator, so repeatedly loading
and dropping scenes does not permanently consume the heap. Assets dropped during
a frame still occupy slots until that frame completes. A failed resource
allocation does not enqueue the mesh; earlier queued draws remain valid. A
partially prepared draw may have recorded texture uploads, which stay alive
through frame completion and are then eligible for reclamation. To reclaim such
slots, release unused CPU assets and finish the current frame before retrying.

The C ABI returns the renderer error through its normal status/error channel;
C# and Python surface their existing exceptions. The rendering API does not need
an explicit resource-cache cleanup call.

Rect3D camera targets have independent HDR/depth storage and reusable descriptor
slots. Unused targets retire after GPU completion; frame registrations are cleared
each frame. The default image's longest edge is 512 pixels, explicit sizes are
limited to 2048 per dimension, and a frame supports 16 distinct surfaces. See
[camera surfaces](camera-surfaces.md) for scheduling and lifetime rules.

## Explicit cleanup in language bindings

Rust releases owned data through `Drop`. C callers release each successful
create/load/get-resource handle exactly once with its corresponding `*_destroy`
function. Destroyed resource tokens are rejected on later calls; creating a new
asset does not revive an old token. Graphics is a borrowed callback token, not
an owned resource: it must never be destroyed or retained after draw returns.

C# `Mesh`, `Material`, `Texture`, `Camera`, and `ContentManager` now implement
`IDisposable`, alongside the audio types. Use `using` or `Dispose()` for predictable
cleanup. Repeated disposal is safe, and further resource operations throw
`ObjectDisposedException`. SafeHandle finalizers remain a fallback. Owned inputs
are marshalled as SafeHandle so a concurrent dispose or collection cannot release
a native resource during an active P/Invoke. Disposal becomes visible to new
wrapper calls immediately; native release waits for any existing call/pin.
Successful native destruction preserves a pending error diagnostic so automatic
pin cleanup cannot hide the failure of the call that just returned. A destruction
failure still reports its own diagnostic; callers should always check status.

```csharp
using var content = new ContentManager();
using var mesh = content.Load<Mesh>("assets/blender_cube.glb");
using var texture = Texture.Solid(Color.White);
using var material = new Material(texture);
texture.Dispose(); // Material already retains its own texture ownership.
```

Python `Mesh`, `Material`, `Texture`, `Camera`, and `ContentManager` support
idempotent `close()` and `with` blocks, matching audio. Accessing a closed owner
raises `RuntimeError`; garbage collection remains a fallback. Context blocks
release their owner on normal return and exceptions.

```python
with ContentManager() as content:
    mesh = content.load(Mesh, "assets/blender_cube.glb")
# The loader does not own the returned mesh.
with mesh:
    use_mesh(mesh)
```

A content manager owns loader configuration, not the assets it has returned.
Closing it does not invalidate loaded assets or remove compiled cache files.
Dispose/close assets separately. Material texture getters return a **new owned
handle**; close that handle when done. Closing the material or original texture
wrapper does not invalidate another owned texture alias. Audio sources similarly
retain clips/settings independently of the wrappers that supplied them; dropping
an audio source stops playback, and the worker stops when its last source owner
goes away. See [audio ownership](audio.md) for details.

Submitting a draw captures native resources before the call returns. You may
close the submitted mesh/material/texture afterward: the GPU retains its buffers,
texture views and descriptors until the frame completes. A bound camera's state
is already copied. A configured environment keeps its texture ownership until
replaced/cleared or graphics shutdown. Text's bounded CPU cache lives with the
renderer. No explicit GPU cache sweep is required on scene unload.

The C# and Python `menus` examples demonstrate scoped content loading and explicit
asset cleanup after the game loop returns. C# games can release their owned assets
in `Dispose(bool)`; Python games can use `finally` or context blocks.

## Collision acceleration lifetime

Collision BVHs now belong to their mesh instead of a process/thread-local map.
An immutable mesh builds one tree lazily and shares it across collision-query
threads. Requesting mutable vertices/indices or recalculating tangents drops its
cached tree immediately; the next collision builds from the new geometry. Pivot,
transform, and attachment orientation changes do not rebuild model-space bounds.
Mesh clones own independent geometry and acceleration storage.

Dropping the mesh releases its collision tree immediately, without another query,
rendered frame, or cleanup call. A query's temporary shared reference protects
its tree until that query ends. There is no global cache left accumulating BVHs
from unloaded scenes. Repeated load/collide/drop, mutation, cross-thread sharing,
managed disposal, native stale-handle rejection, and GPU in-flight ownership
regressions all live under `tests/` and run in Windows CI.
