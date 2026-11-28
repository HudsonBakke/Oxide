using System.Runtime.InteropServices;
using Oxide.Graphics;
using Oxide.Math;

namespace Oxide.Collision;

/// <summary>Closest drawn mesh instance from the last completed frame.</summary>
public sealed class WorldRayHit
{
    internal WorldRayHit(NativeWorldRayHit hit, Mesh mesh)
    { Hit=hit.Hit; Mesh=mesh; Transform=hit.Transform; MeshId=hit.MeshId; InstanceId=hit.InstanceId; }
    /// <summary>The original mesh wrapper submitted to DrawMesh, retained automatically.</summary>
    public Mesh Mesh { get; }
    /// <summary>The transform captured by that draw, independent of later edits.</summary>
    public Transform Transform { get; }
    /// <summary>Stable native mesh asset identity; several instances can share it.</summary>
    public ulong MeshId { get; }
    /// <summary>Application instance ID passed to DrawMesh; zero when omitted.</summary>
    public ulong InstanceId { get; }
    /// <summary>Geometric intersection details.</summary>
    public RayHit Hit { get; }
    /// <summary>World-space distance from the origin.</summary>
    public float Distance => Hit.Distance;
    /// <summary>World-space intersection position.</summary>
    public Vec3 Position => Hit.Position;
    /// <summary>Geometric normal following transformed winding.</summary>
    public Vec3 Normal => Hit.Normal;
    /// <summary>Original triangle's vertex weights.</summary>
    public Vec3 Barycentric => Hit.Barycentric;
    /// <summary>Original zero-based triangle index.</summary>
    public uint TriangleIndex => Hit.TriangleIndex;
}

[StructLayout(LayoutKind.Sequential)]
internal struct NativeWorldRayHit
{
    internal RayHit Hit;
    internal Transform Transform;
    internal ulong MeshId, InstanceId, SourceMesh;
}

// Keeps original managed owners through the native scene's frame boundary.
// Queries and draw callbacks use the same game thread; no user cleanup is needed.
internal static class DrawnMeshes
{
    [ThreadStatic] private static Dictionary<ulong,Mesh>? current;
    [ThreadStatic] private static Dictionary<ulong,Mesh>? previous;
    internal static void BeginFrame() { previous=current; current=new(); }
    internal static void Record(Mesh mesh) { (current??=new())[mesh.Handle.NativeHandle.Value]=mesh; }
    internal static Mesh Resolve(ulong id)
    {
        if(current is not null && current.TryGetValue(id,out var mesh)) return mesh;
        if(previous is not null && previous.TryGetValue(id,out mesh)) return mesh;
        throw new InvalidOperationException("Drawn mesh owner is unavailable outside its game session.");
    }
    internal static void Clear() { current=null; previous=null; }
}
