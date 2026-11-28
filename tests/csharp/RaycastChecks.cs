using System.Runtime.InteropServices;
using Oxide.Collision;
using Oxide.Graphics;
using Oxide.Math;

internal static class RaycastChecks
{
    internal static void Run()
    {
        if(Marshal.SizeOf<RayHit>()!=44) throw new Exception("RayHit layout mismatch");
        var native=typeof(Collision).Assembly.GetType("Oxide.Collision.NativeWorldRayHit")!;
        if(Marshal.SizeOf(native)!=112) throw new Exception("WorldRayHit layout mismatch");
        if(Collision.Raycast(new Vec3(),new Vec3(0,0,1)) is not null)
            throw new Exception("World was not empty before its first frame");
        var mesh=new Mesh([
            new Vertex(new Vec3(-1,-1,0),new Vec3(0,0,1),new Vec2()),
            new Vertex(new Vec3(1,-1,0),new Vec3(0,0,1),new Vec2()),
            new Vertex(new Vec3(0,1,0),new Vec3(0,0,1),new Vec2())],[0,1,2]);
        mesh.Pivot=new Vec3();
        var transform=new Transform();
        var hit=Collision.Raycast(mesh,transform,new Vec3(0,0,2),new Vec3(0,0,-20));
        if(hit is not RayHit h || h.Distance!=2 || h.Normal.Z!=1 || h.TriangleIndex!=0 || h.Barycentric.Z!=0.5f)
            throw new Exception("Native ray result mismatch");
        if(Collision.Raycast(mesh,transform,new Vec3(0,0,2),new Vec3(0,0,-1),1.99f)!=null)
            throw new Exception("Ray exceeded its segment");
        var vertices=mesh.GetVertices();
        for(int i=0;i<vertices.Length;i++) vertices[i].Position.Z=-1;
        mesh.SetVertices(vertices);
        if(Collision.Raycast(mesh,transform,new Vec3(0,0,2),new Vec3(0,0,-1))?.Distance!=3)
            throw new Exception("Ray reused stale geometry");
        try { Collision.Raycast(mesh,transform,new Vec3(),new Vec3()); throw new Exception("Invalid ray accepted"); }
        catch(Oxide.OxideException error) when(error.Kind==Oxide.OxideErrorKind.InvalidArgument) { }
        Console.WriteLine("Raycast binding checks passed");
    }
}
