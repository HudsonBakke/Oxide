using System.Reflection;
using System.Runtime.InteropServices;
using Oxide.Content;
using Oxide.Graphics;
using Oxide.Math;

internal static class ResourceChecks
{
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl, EntryPoint="oxide_texture_width")]
    private static extern int RawWidth(ulong handle, out uint width);
    private static void Closed(Action action)
    {
        try { action(); throw new Exception("Disposed resource remained usable"); }
        catch(ObjectDisposedException) { }
    }
    internal static void Run()
    {
        using var texture=Texture.Solid(Color.White);
        using var material=new Material(texture);
        texture.Dispose();texture.Dispose();Closed(()=>_=texture.Width);
        using var alias=material.BaseTexture;
        if(alias.Width!=1) throw new Exception("Material lost its independently owned texture");
        material.Dispose();material.Dispose();Closed(()=>_=material.Roughness);
        if(alias.Height!=1) throw new Exception("Texture alias died with its material");
        using var content=new ContentManager();
        using var mesh=content.Load<Mesh>("assets/blender_cube.glb");
        content.Dispose();content.Dispose();Closed(()=>_=content.CacheDirectory);
        if(mesh.VertexCount==0) throw new Exception("Loader disposal invalidated loaded mesh");
        using var camera=new Camera();camera.Dispose();camera.Dispose();Closed(()=>_=camera.Position);
        mesh.Dispose();mesh.Dispose();Closed(()=>_=mesh.VertexCount);
        var native=typeof(Mesh).Assembly.GetType("Oxide.Native.NativeMethods")!;
        foreach(var method in native.GetMethods(BindingFlags.Static|BindingFlags.NonPublic))
        {
            if(method.Name.EndsWith("_destroy")) continue;
            foreach(var parameter in method.GetParameters())
                if(!parameter.IsOut && parameter.ParameterType.Name is "NativeMeshHandle" or "NativeMaterialHandle" or "NativeTextureHandle" or "NativeCameraHandle" or "NativeContentManagerHandle")
                    throw new Exception($"Unprotected owning handle in {method.Name}");
        }
        // Exercise the null texture sentinel through the real native ABI, with a
        // borrowed null Graphics token that must return an error rather than fault.
        var graphicsType=typeof(Graphics);var handleType=typeof(Mesh).Assembly.GetType("Oxide.Native.NativeGraphicsHandle")!;
        var graphics=(Graphics)Activator.CreateInstance(graphicsType,BindingFlags.Instance|BindingFlags.NonPublic,null,[Activator.CreateInstance(handleType)!],null)!;
        try { graphics.SetEnvironment(new Oxide.Graphics.Environment(Color.White,0,null,0,null,Color.Black)); }
        catch(Oxide.OxideException) { }
        var pinned=Texture.Solid(Color.White);
        var safe=(SafeHandle)typeof(Texture).GetField("_handle",BindingFlags.NonPublic|BindingFlags.Instance)!.GetValue(pinned)!;
        bool added=false;
        ulong token=unchecked((ulong)safe.DangerousGetHandle().ToInt64());
        try
        {
            safe.DangerousAddRef(ref added);
            pinned.Dispose();Closed(()=>_=pinned.Width);
            if(RawWidth(token,out var width)!=0 || width!=1) throw new Exception("Pinned native storage was released early");
        }
        finally { if(added) safe.DangerousRelease(); pinned.Dispose(); }
        if(RawWidth(token,out _)!=1) throw new Exception("Disposed native storage survived its last pin");
        var audioNative=typeof(Mesh).Assembly.GetType("Oxide.Audio.AudioNative")!;
        foreach(var method in audioNative.GetMethods(BindingFlags.Static|BindingFlags.NonPublic))
            if(!method.Name.EndsWith("_destroy") && method.GetParameters().Any(p=>!p.IsOut && p.ParameterType==typeof(ulong)))
                throw new Exception($"Unprotected audio owner in {method.Name}");
        for(int cycle=0;cycle<50;cycle++)
        {
            var value=Texture.Solid(Color.White);
            var reader=Task.Run(()=> {for(int i=0;i<200;i++){try{_=value.Width;}catch(ObjectDisposedException){return;}}});
            value.Dispose();reader.GetAwaiter().GetResult();
        }
        Console.WriteLine("Resource ownership and disposal checks passed");
    }
}
