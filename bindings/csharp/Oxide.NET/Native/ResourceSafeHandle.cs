using System.Runtime.InteropServices;

namespace Oxide.Native;

// Disposal becomes visible to new calls immediately, even if P/Invoke still
// holds a reference delaying the underlying SafeHandle's physical release.
internal abstract class ResourceSafeHandle : SafeHandle
{
    private int disposed;
    protected ResourceSafeHandle(IntPtr invalidHandle, bool ownsHandle) : base(invalidHandle, ownsHandle) { }
    internal bool IsDisposed => System.Threading.Volatile.Read(ref disposed) != 0;
    public new void Dispose()
    {
        System.Threading.Interlocked.Exchange(ref disposed, 1);
        base.Dispose();
    }
}
