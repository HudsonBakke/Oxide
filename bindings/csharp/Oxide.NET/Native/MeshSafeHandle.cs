using System;
using System.Runtime.InteropServices;

namespace Oxide.Native;

internal sealed class MeshSafeHandle : ResourceSafeHandle
{
    internal MeshSafeHandle(NativeMeshHandle handle) : base(IntPtr.Zero, true)
    {
        SetHandle(new IntPtr(unchecked((long)handle.Value)));
        RefreshMemory();
    }

    internal void RefreshMemory()
    {
        if (IsInvalid || IsDisposed || IsClosed) return;
        NativeMethods.Check(NativeMethods.oxide_mesh_memory_usage(this,out ulong bytes));
        ReportMemory(bytes);
    }

    public override bool IsInvalid => handle == IntPtr.Zero;

    internal NativeMeshHandle NativeHandle => new() {
        Value = unchecked((ulong)handle.ToInt64()),
    };

    protected override bool ReleaseNativeHandle()
    {
        return NativeMethods.oxide_mesh_destroy(NativeHandle) == OxideStatus.Ok;
    }
}
