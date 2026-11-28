# Raycasting

Raycasting tests a world-space ray against one transformed mesh and returns its
nearest triangle intersection. It works in Update, without a graphics context or
scene registration, and reuses the mesh-owned collision BVH. Loading, editing, and
releasing meshes require no separate acceleration-structure management.

```csharp
RayHit? hit = Collision.Raycast(mesh, transform, origin, direction, maxDistance: 20);
if (hit is RayHit h)
    Console.WriteLine($"Hit at {h.Distance} world units, triangle {h.TriangleIndex}");
```

Import `Oxide.Collision` for `Collision` and `RayHit`. Python exports both from
`oxide`:

```python
from oxide import raycast

hit = raycast(mesh, transform, origin, direction, max_distance=20)
if hit is not None:
    print(hit.distance, hit.position, hit.normal)
```

```rust,ignore
use oxide::collision::raycast;

if let Some(hit) = raycast(&mesh, &transform, origin, direction, 20.0)? {
    println!("{} units, triangle {}", hit.distance, hit.triangle_index);
}
```

C#/Python default to an unlimited ray when the distance argument is omitted;
Rust uses `f32::INFINITY` for that limit. The C ABI exposes
`oxide_collision_raycast` and the 44-byte `OxideRayHit` value. It returns status
separately from the `found` flag, zeroes the hit on a successful miss, and leaves
outputs unchanged on errors. Results contain no resource handles or cleanup work.

## Query contract

- Origin, direction, and the transform matrix must be finite. Direction must be
  nonzero; its magnitude does not change hit distance. Very small directions are
  normalized using double precision instead of a fixed zero threshold.
- Maximum distance is an inclusive world-space limit. Zero tests the origin;
  positive infinity is unlimited. Negative limits and NaN are errors. Returned
  distances fit a finite `float`/`f32`.
- A miss is `null`/`None`/`Ok(None)`. Invalid arguments or malformed triangle
  geometry are errors through each language's normal error channel.
- Position is in world space. Normal is the geometric face normal, following the
  triangle's transformed winding even under negative scale. Both faces are tested;
  a back-face hit does not flip the normal toward the ray. Vertex shading normals
  and material transparency do not affect the query.
- Barycentric weights correspond to the three vertices of the original triangle.
  Triangle index is the original index-buffer offset divided by three. Internal
  BVH ordering does not change it. Equal-distance ties choose the lowest index.
- Pivot, translation, rotation, and nonuniform/reflected/zero scale follow the
  mesh's rendered placement. Flattened surfaces remain hittable if their triangles
  retain area. Degenerate triangles, parallel rays, and coplanar rays miss. A ray
  starting inside a closed mesh returns the nearest forward surface, rather than
  a synthetic hit at its origin. Shared edges count as hits, with a small numerical
  tolerance for barycentric rounding.

The BVH and its geometry validation are built lazily and shared by immutable
queries. Vertex/index edits invalidate them. Raycasting prunes transformed node
bounds and visits nearer nodes first. There is no separate world/scene index;
applications choose which mesh instances to test and compare distances when
selecting the nearest among multiple objects. Pass the current closest distance
as the next query's limit to shorten traversal.

## Visibility and audio

For a finite visibility segment, use `direction = target - origin` and its length
as the maximum distance. Skip the query when the points coincide. Test the meshes
that should block that segment. Transparency and gameplay filtering are decisions
for the application; the renderer's draw list is not a collision scene.

For audio occlusion, cast that segment toward the source. If a blocker is found,
change the source's live `AudioSettings.Volume` and/or `LowPassCutoff`. Oxide does
not silently apply occlusion or couple audio to rendering. When starting directly
on a surface, offset the ray origin along the desired direction or face normal
if a self-hit at zero should be excluded.

## Matching examples

```powershell
cargo build --locked --lib --examples
cargo run --locked --example raycasting
dotnet run --project examples/csharp/Raycasting/Raycasting.csproj
python .\examples\python\raycasting.py
```

Left/Right moves a rotating cube through a centre-screen ray. The cube turns gold
on a hit; the overlay reports distance and the original triangle number. The ray
is limited to 10 world units. Escape exits. Each example retains Update and Draw
and uses ordinary asset variables with automatic ownership.

All automated tests are under `tests/`: nearest-hit/BVH equivalence, original
triangle IDs and ties, barycentrics, pivots and transforms, reflection/flattening,
finite limits, edges, tiny/huge directions, edits, malformed inputs, ABI output
handling, and C#/Python binding layouts and error propagation.
