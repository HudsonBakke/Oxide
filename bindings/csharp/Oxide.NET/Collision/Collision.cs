using Oxide.Graphics;
using Oxide.Math;
using Oxide.Native;

namespace Oxide.Collision;

/// <summary>Triangle-mesh intersection and containment queries.</summary>
public static class Collision
{
    /// <summary>Tests intersection of two transformed triangle meshes, including containment, using their model-space pivots.</summary>
    public static bool Collides(Mesh meshA, Transform transformA,

                                Mesh meshB, Transform transformB)
    {
        ArgumentNullException.ThrowIfNull(meshA);

        ArgumentNullException.ThrowIfNull(meshB);

        NativeMethods.Check(NativeMethods.oxide_collision_collides(meshA.Handle, transformA,

                                                                   meshB.Handle, transformB,

                                                                   out byte result));

        return result != 0;
    }
    /// <summary>Returns the nearest hit on either face, or null when the ray misses.</summary>
    /// <remarks>Direction is normalized internally. The inclusive maximum distance is in world units; defaults to unlimited. Origin, direction, and transform must be finite, direction nonzero, and the limit nonnegative. Invalid arguments throw. Pivot, nonuniform/reflected/flattened scale, and geometry edits follow rendering. Degenerate triangles and coplanar rays miss; equal-distance ties use the lowest original triangle index.</remarks>
    public static RayHit? Raycast(Mesh mesh, Transform transform, Vec3 origin, Vec3 direction,
                                  float maxDistance = float.PositiveInfinity)
    {
        ArgumentNullException.ThrowIfNull(mesh);
        NativeMethods.Check(NativeMethods.oxide_collision_raycast(mesh.Handle, transform,
            origin, direction, maxDistance, out RayHit hit, out byte found));
        return found != 0 ? hit : null;
    }
    /// <summary>Returns the closest mesh instance submitted in the last completed draw frame, or null.</summary>
    /// <remarks>Call on the game thread. Before the first draw and after shutdown the world is empty. Uses captured geometry/transforms, including off-camera and transparent DrawMesh submissions; 2D and camera-surface quads are excluded. InstanceId identifies objects that share a mesh. Ray validation and distance units match the per-mesh overload.</remarks>
    public static WorldRayHit? Raycast(Vec3 origin, Vec3 direction, float maxDistance = float.PositiveInfinity)
    {
        NativeMethods.Check(NativeMethods.oxide_collision_raycast_world(origin,direction,maxDistance,
            out NativeWorldRayHit hit,out byte found));
        return found != 0 ? new WorldRayHit(hit,DrawnMeshes.Resolve(hit.SourceMesh)) : null;
    }
}
