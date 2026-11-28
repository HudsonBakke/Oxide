using System.Reflection;
using System.Runtime.CompilerServices;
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
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static (WeakReference Owner, ulong Token) TemporaryTexture()
    {
        var texture=Texture.FromRgba(128,128,new byte[128*128*4]);
        var safe=(SafeHandle)typeof(Texture).GetField("_handle",BindingFlags.Instance|BindingFlags.NonPublic)!.GetValue(texture)!;
        return (new WeakReference(texture),unchecked((ulong)safe.DangerousGetHandle().ToInt64()));
    }
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static WeakReference TemporaryOwner(Func<object> factory) => new(factory());

    internal static void Run()
    {
        var texture=Texture.Solid(Color.White);
        var material=new Material(texture);
        ResourceTestCleanup.Close(texture);ResourceTestCleanup.Close(texture);Closed(()=>_=texture.Width);
        var alias=material.BaseTexture;
        if(alias.Width!=1) throw new Exception("Material lost its independently owned texture");
        ResourceTestCleanup.Close(material);ResourceTestCleanup.Close(material);Closed(()=>_=material.Roughness);
        if(alias.Height!=1) throw new Exception("Texture alias died with its material");
        var content=new ContentManager();
        var mesh=content.Load<Mesh>("assets/blender_cube.glb");
        ResourceTestCleanup.Close(content);ResourceTestCleanup.Close(content);Closed(()=>_=content.CacheDirectory);
        if(mesh.VertexCount==0) throw new Exception("Loader disposal invalidated loaded mesh");
        var camera=new Camera();ResourceTestCleanup.Close(camera);ResourceTestCleanup.Close(camera);Closed(()=>_=camera.Position);
        ResourceTestCleanup.Close(mesh);ResourceTestCleanup.Close(mesh);Closed(()=>_=mesh.VertexCount);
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
            ResourceTestCleanup.Close(pinned);Closed(()=>_=pinned.Width);
            if(RawWidth(token,out var width)!=0 || width!=1) throw new Exception("Pinned native storage was released early");
        }
        finally { if(added) safe.DangerousRelease(); ResourceTestCleanup.Close(pinned); }
        if(RawWidth(token,out _)!=1) throw new Exception("Disposed native storage survived its last pin");
        var audioNative=typeof(Mesh).Assembly.GetType("Oxide.Audio.AudioNative")!;
        foreach(var method in audioNative.GetMethods(BindingFlags.Static|BindingFlags.NonPublic))
            if(!method.Name.EndsWith("_destroy") && method.GetParameters().Any(p=>!p.IsOut && p.ParameterType==typeof(ulong)))
                throw new Exception($"Unprotected audio owner in {method.Name}");
        for(int cycle=0;cycle<50;cycle++)
        {
            var value=Texture.Solid(Color.White);
            var reader=Task.Run(()=> {for(int i=0;i<200;i++){try{_=value.Width;}catch(ObjectDisposedException){return;}}});
            ResourceTestCleanup.Close(value);reader.GetAwaiter().GetResult();
        }
        foreach(var type in new[] {typeof(Mesh),typeof(Material),typeof(Texture),typeof(Camera),typeof(ContentManager),typeof(Oxide.Audio.Audio),typeof(Oxide.Audio.AudioSettings),typeof(Oxide.Audio.AudioSource),typeof(Oxide.Audio.AudioListener)})
            if(typeof(IDisposable).IsAssignableFrom(type) || type.GetMethod("Dispose",BindingFlags.Public|BindingFlags.Instance) is not null)
                throw new Exception($"Manual cleanup leaked into {type.Name}'s public API");
        foreach(var factory in new Func<object>[] {()=>new Camera(),()=>new ContentManager(),()=>Material.Solid(Color.White),()=>new ContentManager().Load<Mesh>("assets/blender_cube.glb")})
        {
            var owner=TemporaryOwner(factory);
            GC.Collect();GC.WaitForPendingFinalizers();GC.Collect();
            if(owner.IsAlive) throw new Exception("Unreachable resource owner stayed alive");
        }
        for(int i=0;i<16;i++)
        {
            var temporary=TemporaryTexture();
            GC.Collect();GC.WaitForPendingFinalizers();GC.Collect();
            if(temporary.Owner.IsAlive || RawWidth(temporary.Token,out _)!=1)
                throw new Exception("Ordinary locals did not release native data automatically");
        }
        Console.WriteLine("Resource ownership and disposal checks passed");
    }
}
