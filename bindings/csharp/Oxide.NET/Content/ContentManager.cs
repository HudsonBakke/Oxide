using System.Runtime.InteropServices;

using Oxide.Graphics;
using AudioAsset = Oxide.Audio.Audio;
using Oxide.Audio;
using Oxide.Native;

namespace Oxide.Content;

/// <summary>Loads source assets and reuses disposable compiled caches, rebuilding them when source dependencies change.</summary>
/// <remarks>Native lifetime is managed automatically. Ordinary variables and fields require no cleanup code. Native failures raise OxideException.</remarks>
public sealed class ContentManager
{
    private readonly ContentManagerSafeHandle _handle;

    /// <summary>Creates an automatically managed loader rooted at the game location, using a user-writable cache.</summary>
    public ContentManager() : this(null,null) { }

    /// <summary>Creates a loader with an explicit disposable-cache directory; relative paths are captured now.</summary>
    public ContentManager(string cacheDirectory) : this(cacheDirectory,null) { }

    /// <summary>Creates a loader with optional cache and game-root overrides. Ordinary games need neither.</summary>
    public ContentManager(string? cacheDirectory = null, string? rootDirectory = null)
    {
        RootDirectory=rootDirectory is null ? AssetPaths.GameRoot() : Path.GetFullPath(rootDirectory);
        NativeContentManagerHandle handle;
        if(cacheDirectory is null)
        {
            NativeMethods.Check(NativeMethods.oxide_content_manager_create(out handle));
        }
        else
        {
            ArgumentException.ThrowIfNullOrEmpty(cacheDirectory);
            IntPtr nativePath=Marshal.StringToCoTaskMemUTF8(Path.GetFullPath(cacheDirectory));
            try { NativeMethods.Check(NativeMethods.oxide_content_manager_create_with_cache_directory(nativePath,out handle)); }
            finally { Marshal.FreeCoTaskMem(nativePath); }
        }
        _handle=new ContentManagerSafeHandle(handle);
    }

    /// <summary>Absolute game directory used for relative asset paths; independent of later working-directory changes.</summary>
    public string RootDirectory { get; }

    /// <summary>Directory containing disposable compiled asset caches; defaults to per-user writable storage.</summary>
    public unsafe string CacheDirectory
    {
        get {
            NativeMethods.Check(NativeMethods.oxide_content_manager_cache_directory_length(
                Handle, out nuint length));

            int byteCount = checked((int)length);

            // Include space for the terminating null.
            var buffer = new byte[byteCount + 1];

            fixed(byte *pointer = buffer)
            {
                NativeMethods.Check(NativeMethods.oxide_content_manager_copy_cache_directory(
                    Handle, pointer, (nuint)buffer.Length));
            }

            return System.Text.Encoding.UTF8.GetString(buffer, 0, byteCount);
        }
    }

    internal ContentManagerSafeHandle Handle
    {
        get {
            if (_handle.IsDisposed || _handle.IsInvalid || _handle.IsClosed)
            {
                throw new ObjectDisposedException(nameof(ContentManager));
            }

            return _handle;
        }
    }
    /// <summary>Loads Audio, Mesh, Material, or Texture from a source path, optionally selecting a named glTF subobject.</summary>
    public T Load<T>(string path, string? subObject = null)
        where T : IContentAsset
    {
        ArgumentException.ThrowIfNullOrEmpty(path);
        path=Path.GetFullPath(path,RootDirectory);

        if (string.IsNullOrEmpty(subObject))
        {
            return LoadDefault<T>(path);
        }

        return LoadSubObject<T>(path, subObject);
    }

    private T LoadDefault<T>(string path)
        where T : IContentAsset
    {
        IntPtr nativePath = Marshal.StringToCoTaskMemUTF8(path);

        try
        {
            object result;

            if (typeof(T) == typeof(Mesh))
            {
                NativeMethods.Check(NativeMethods.oxide_content_load_mesh(
                    Handle, nativePath, out NativeMeshHandle handle));

                result = new Mesh(handle);
            }
            else if (typeof(T) == typeof(Material))
            {
                NativeMethods.Check(NativeMethods.oxide_content_load_material(
                    Handle, nativePath, out NativeMaterialHandle handle));

                result = new Material(handle);
            }
            else if (typeof(T) == typeof(Texture))
            {
                NativeMethods.Check(NativeMethods.oxide_content_load_texture(
                    Handle, nativePath, out NativeTextureHandle handle));

                result = new Texture(handle);
            }
            else if (typeof(T) == typeof(AudioAsset))
            {
                NativeMethods.Check(AudioNative.oxide_content_load_audio(Handle, nativePath, out ulong handle));
                result = new AudioAsset(handle);
            }
            else
            {
                throw new NotSupportedException(
                    $"{typeof(T).Name} is not a supported Oxide content type.");
            }

            return (T)result;
        }
        finally
        {
            Marshal.FreeCoTaskMem(nativePath);
        }
    }

    private T LoadSubObject<T>(string path, string subObject)
        where T : IContentAsset
    {
        IntPtr nativePath = Marshal.StringToCoTaskMemUTF8(path);

        IntPtr nativeSubObject = Marshal.StringToCoTaskMemUTF8(subObject);

        try
        {
            object result;

            if (typeof(T) == typeof(Mesh))
            {
                NativeMethods.Check(NativeMethods.oxide_content_load_mesh_sub(
                    Handle, nativePath, nativeSubObject, out NativeMeshHandle handle));

                result = new Mesh(handle);
            }
            else if (typeof(T) == typeof(Material))
            {
                NativeMethods.Check(NativeMethods.oxide_content_load_material_sub(
                    Handle, nativePath, nativeSubObject, out NativeMaterialHandle handle));

                result = new Material(handle);
            }
            else if (typeof(T) == typeof(Texture))
            {
                NativeMethods.Check(NativeMethods.oxide_content_load_texture_sub(
                    Handle, nativePath, nativeSubObject, out NativeTextureHandle handle));

                result = new Texture(handle);
            }
            else if (typeof(T) == typeof(AudioAsset))
            {
                NativeMethods.Check(AudioNative.oxide_content_load_audio_sub(Handle, nativePath, nativeSubObject, out ulong handle));
                result = new AudioAsset(handle);
            }
            else
            {
                throw new NotSupportedException(
                    $"{typeof(T).Name} is not a supported Oxide content type.");
            }

            return (T)result;
        }
        finally
        {
            Marshal.FreeCoTaskMem(nativeSubObject);

            Marshal.FreeCoTaskMem(nativePath);
        }
    }
    /// <summary>Releases the loader; previously loaded assets and disk caches remain valid. Repeated disposal is safe.</summary>
    internal void Dispose() => _handle.Dispose();
}
