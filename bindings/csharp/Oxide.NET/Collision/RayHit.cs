using System.Runtime.InteropServices;
using Oxide.Math;

namespace Oxide.Collision;

/// <summary>The nearest triangle intersection on a transformed mesh.</summary>
[StructLayout(LayoutKind.Sequential)]
public struct RayHit
{
    /// <summary>Distance from the origin in world units, independent of direction magnitude.</summary>
    public float Distance;
    /// <summary>World-space intersection position.</summary>
    public Vec3 Position;
    /// <summary>Unit geometric normal following transformed winding, including reflections; never flipped toward the ray.</summary>
    public Vec3 Normal;
    /// <summary>Weights for the triangle's three vertices in original index-buffer order.</summary>
    public Vec3 Barycentric;
    /// <summary>Zero-based triangle number in the original index buffer, before BVH reordering.</summary>
    public uint TriangleIndex;
}
