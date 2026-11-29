# GPU resource lifetime and capacity

A draw captures the geometry version and rendering state it needs. Dropping a
mesh or material after submitting its draw is safe: GPU buffers, texture data,
and descriptor ranges stay valid until the frame completes. Oxide currently
waits for the GPU at frame end, and only reclaims resources at these idle
boundaries. Reclamation must remain fence-protected if frames later overlap.

GPU mesh entries are retired when their CPU mesh is dropped or a newer drawn
geometry version replaces them. Immutable texture clones share CPU pixel storage, an identity, and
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

## Automatic ownership in language bindings

Declare assets, cameras, audio objects, and content managers as ordinary local
variables or fields. C# and Python manage their native ownership automatically;
no resource `using`, `with`, cleanup override, or explicit release is needed.
Keep objects in fields or collections while your game needs them.

```csharp
var content = new ContentManager();
var mesh = content.Load<Mesh>("assets/blender_cube.glb");
var texture = Texture.Solid(Color.White);
var material = new Material(texture);
```

```python
content = ContentManager()
mesh = content.load(Mesh, "assets/blender_cube.glb")
texture = Texture.solid(Color.WHITE)
material = Material(texture)
```

A content manager owns loader configuration, independently of returned assets.
Loaded assets remain valid after the loader becomes unreachable. Materials and
configured environments retain their textures; texture getters return independently
managed aliases. Audio sources retain the samples and settings they need. Store
an audio source in your game state for as long as playback should continue.

Runtime collection releases unreachable managed owners, including Python cycles.
C# reports conservative native allocation estimates to the garbage collector so
large assets contribute to collection pressure. Shared data can be counted by
more than one owner. Collection timing follows the language runtime; game code
does not need to invoke collection. Internal handles protect active native calls,
and submitted draws retain GPU resources until frame completion.

Rust uses ordinary ownership and `Drop`. The low-level C ABI exposes paired
create/destroy functions for binding implementers; the managed bindings handle
these internally. Graphics callback tokens are borrowed and valid only during
the draw callback. Startup cleanup, where present, belongs to generated game
entry-point boilerplate. Games do not override a disposal method.

## Collision acceleration lifetime

Collision BVHs now belong to their mesh instead of a process/thread-local map.
An immutable mesh builds one tree lazily and shares it across collision-query
threads. Requesting mutable vertices/indices or recalculating tangents drops its
cached tree immediately; the next collision builds from the new geometry. Pivot,
transform, and attachment orientation changes do not rebuild model-space bounds.
Mesh clones have independent identity and acceleration caches. Vertex/index
buffers share immutable storage until an edit detaches the affected buffer.

Dropping the mesh releases its collision tree immediately, without another query,
rendered frame, or cleanup call. A query's temporary shared reference protects
its tree until that query ends. There is no global cache left accumulating BVHs
from unloaded scenes. Repeated load/collide/drop, mutation, cross-thread sharing,
automatic managed collection, native stale-handle rejection, and GPU in-flight ownership
regressions all live under `tests/` and run in Windows CI.

## Open raycast snapshots

Successful DrawMesh submissions retain CPU geometry snapshots for open raycasts.
Snapshots are reused while geometry/pivot versions are unchanged and replaced at
completed-frame boundaries. Native snapshots retain their own geometry; managed
bindings also keep the original mesh wrapper for result identity across the frame
boundary. Dropping a game or omitting meshes from later frames retires this state
automatically. A retained hit can retain its mesh, like any ordinary reference.
No world registration or manual cleanup is required.
