using System;
using System.Runtime.InteropServices;

namespace Oxide.Native;

internal sealed class TextureSafeHandle : ResourceSafeHandle
{
    // A live zero-valued sentinel marshals absent environment textures as NULL.
    internal static readonly TextureSafeHandle Null = new(default);

    internal TextureSafeHandle(NativeTextureHandle handle) : base(IntPtr.Zero, true)
    {
        SetHandle(new IntPtr(unchecked((long)handle.Value)));
        RefreshMemory();
    }

    internal void RefreshMemory()
    {
        if (IsInvalid || IsDisposed || IsClosed) return;
        NativeMethods.Check(NativeMethods.oxide_texture_memory_usage(this,out ulong bytes));
        ReportMemory(bytes);
    }

    public override bool IsInvalid => handle == IntPtr.Zero;

    internal NativeTextureHandle NativeHandle => new() {
        Value = unchecked((ulong)handle.ToInt64()),
    };

    protected override bool ReleaseNativeHandle()
    {
        return NativeMethods.oxide_texture_destroy(NativeHandle) == OxideStatus.Ok;
    }
}
