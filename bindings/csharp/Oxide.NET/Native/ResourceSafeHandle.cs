using System.Runtime.InteropServices;

namespace Oxide.Native;

// Disposal becomes visible to new calls immediately, even if P/Invoke still
// holds a reference delaying the underlying SafeHandle's physical release.
internal abstract class ResourceSafeHandle : SafeHandle
{
    private int disposed;
    private readonly object pressureLock = new();
    private long pressure;
    internal void ReportMemory(ulong bytes)
    {
        long next=(long)System.Math.Min(bytes,(ulong)long.MaxValue);
        lock(pressureLock)
        {
            if(IsClosed || IsDisposed) return;
            long delta=next-pressure;
            if(delta>0) GC.AddMemoryPressure(delta);
            else if(delta<0) GC.RemoveMemoryPressure(-delta);
            pressure=next;
        }
    }
    protected sealed override bool ReleaseHandle()
    {
        try { return ReleaseNativeHandle(); }
        finally
        {
            lock(pressureLock)
            {
                if(pressure>0) GC.RemoveMemoryPressure(pressure);
                pressure=0;
            }
        }
    }
    protected abstract bool ReleaseNativeHandle();
    protected ResourceSafeHandle(IntPtr invalidHandle, bool ownsHandle) : base(invalidHandle, ownsHandle) { }
    internal bool IsDisposed => System.Threading.Volatile.Read(ref disposed) != 0;
    public new void Dispose()
    {
        System.Threading.Interlocked.Exchange(ref disposed, 1);
        base.Dispose();
    }
}
