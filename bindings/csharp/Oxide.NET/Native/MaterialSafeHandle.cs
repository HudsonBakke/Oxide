using System;
using System.Runtime.InteropServices;

namespace Oxide.Native;

internal sealed class MaterialSafeHandle : ResourceSafeHandle
{
    internal MaterialSafeHandle(NativeMaterialHandle handle) : base(IntPtr.Zero, true)
    {
        SetHandle(new IntPtr(unchecked((long)handle.Value)));
        RefreshMemory();
    }

    internal void RefreshMemory()
    {
        if (IsInvalid || IsDisposed || IsClosed) return;
        NativeMethods.Check(NativeMethods.oxide_material_memory_usage(this,out ulong bytes));
        ReportMemory(bytes);
    }

    public override bool IsInvalid => handle == IntPtr.Zero;

    internal NativeMaterialHandle NativeHandle => new() {
        Value = unchecked((ulong)handle.ToInt64()),
    };

    protected override bool ReleaseNativeHandle()
    {
        return NativeMethods.oxide_material_destroy(NativeHandle) == OxideStatus.Ok;
    }
}
