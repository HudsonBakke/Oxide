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
bounds and visits nearer nodes first. For a specific mesh, use the per-mesh API above. For a query over drawn
geometry, use an open world raycast below.

## Open raycasts from DrawMesh

Every successful `DrawMesh` submission automatically contributes an instance to
an internal spatial index. No registration, world object, or cleanup code is
required. C# adds an overload; Rust and Python export `raycast_world`:

```csharp
// Draw: ordinary calls participate automatically. IDs are optional, but let
// multiple enemies share one mesh while remaining distinguishable on a hit.
graphics.DrawMesh(enemyMesh, enemyMaterial, enemyTransform, instanceId: enemy.Id);
graphics.DrawMesh(wallMesh, wallMaterial, wallTransform);

// Update: one query finds the closest drawn enemy or piece of world geometry.
var hit = Collision.Raycast(camera.Position, aimDirection, maxDistance: 100);
if (hit is not null)
{
    if (enemies.TryGetValue(hit.InstanceId, out var enemy))
        enemy.TakeDamage(10);
    else
        AddBulletHole(hit.Position, hit.Normal);
}
```

```python
# Draw
graphics.draw_mesh(enemy_mesh, material, enemy_transform, instance_id=enemy.id)
# Update
hit = raycast_world(camera.position, aim_direction, max_distance=100)
if hit is not None:
    print(hit.mesh, hit.instance_id, hit.distance)
```

```rust,ignore
// Draw: ordinary draw_mesh/draw_mesh_with_transparency also participate, with ID 0.
graphics.draw_mesh_with_instance(&mesh, &material, &transform, 0.0, enemy_id)?;
// Update
if let Some(hit) = oxide::collision::raycast_world(origin, direction, 100.0)? {
    println!("instance {} at {}", hit.instance_id, hit.hit.distance);
}
```

C#/Python return `WorldRayHit` with the original `Mesh` wrapper, captured transform,
mesh asset identity, optional application instance ID, and geometric hit details.
Distance, position, normal, barycentrics, and triangle index are also available
directly on that result. Rust exposes `hit` plus an automatically retained
`Arc<Mesh>` geometry snapshot; `mesh_id` matches the original mesh's `identity()`.
This snapshot retains its geometry automatically. Immutable buffers are shared;
later edits detach the affected vertex/index buffer. The application instance ID is
an unsigned 64-bit value; zero is the default untagged value. Assign distinct IDs
when gameplay objects share a mesh. IDs identify objects; they do not register or
retain gameplay entities. Existing per-mesh calls and draw signatures still work.

### Frame and visibility rules

An open query uses the **most recently completed draw frame**, including its
captured transforms, pivots, and vertex/index data. It works in Update and Draw on
the game thread. A draw currently being assembled is published only after frame
completion, so a query never sees a partially submitted scene. Before the first
completed frame and after game shutdown the world is empty. Other threads have
no current game snapshot and return no hit for a valid ray.

Changes made in Update appear in open raycasts after they have been drawn and
that frame completes. This is an inherent one-frame boundary of using draw
submissions as the world. Use the original per-mesh API for queries against a
transform or geometry edit that has not been drawn yet.

All submitted mesh instances participate, including ones outside a camera's view,
fully transparent meshes, and meshes drawn through monitor cameras. Camera
viewports, depth order, lights, materials, and transparency do not filter hits.
Internal shadow passes do not add extra instances. Screen-space sprites/text and
camera-surface quads are excluded. An instance absent from the next completed
frame automatically leaves the world. Invisible collision geometry can participate
by submitting its mesh with transparency one.

The index tests instance bounds before descending into the candidate meshes' BVHs;
it does not call into C#/Python once per mesh. Geometry snapshots are reused while
mesh geometry/pivot versions remain unchanged, and retired automatically. C#/Python
retain original mesh owners across frame boundaries; retaining a result also
retains its mesh. Equal returned float distances choose the lowest pair of
application instance ID and original mesh identity. Repeated submissions with the
same mesh, transform, and ID have the same query meaning, including multi-camera
draws.

The C ABI adds `oxide_collision_raycast_world`, `OxideWorldRayHit`, and
`oxide_graphics_draw_mesh_instance`. Its result includes the original borrowed
source mesh token for identification; binding implementers retain the corresponding
owner across the frame boundary. No owning resource handle is returned.

## Visibility and audio

For a finite visibility segment, use `direction = target - origin` and its length
as the maximum distance. Skip the query when the points coincide. Use an open query for drawn blockers, or the per-mesh query for explicitly chosen
collision geometry. Transparency and gameplay filtering are decisions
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

Left/Right moves a rotating enemy cube through a centre-screen open ray. A wall
behind it uses the same mesh asset with another instance ID. The enemy turns gold
when it is the closest hit; moving it aside makes the query hit the wall. The
overlay reports which object was hit, its distance, and the original triangle
number. The ray is limited to 20 world units. Escape exits. Each example retains Update and Draw
and uses ordinary asset variables with automatic ownership.

All automated tests are under `tests/`: nearest-hit/BVH equivalence, original
triangle IDs and ties, barycentrics, pivots and transforms, reflection/flattening,
finite limits, edges, tiny/huge directions, edits, malformed inputs, ABI output
handling, and C#/Python binding layouts and error propagation.

Open-world regressions additionally cover closest shared-mesh instances, spatial
index/oracle equivalence, stable instance ties, completed-frame replacement,
geometry snapshot reuse and edits, source identity, thread isolation, retired
storage release, and native/managed result layouts.
