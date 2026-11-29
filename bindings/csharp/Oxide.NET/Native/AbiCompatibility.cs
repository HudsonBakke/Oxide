namespace Oxide.Native;

// Runtime bootstrap is automatic. It runs before resource creation or any
// by-value call, including the independently declared audio entry points.
internal static class AbiCompatibility
{
    internal const uint Version = 1;
    internal static void ValidateVersion(uint actual)
    {
        if (actual != Version)
            throw new InvalidOperationException($"Oxide native ABI mismatch: bindings require {Version}, library reports {actual}. Use matching Oxide packages, or rebuild the native library for this checkout.");
    }
    internal static void EnsureCompatible()
    {
        if (!System.Environment.Is64BitProcess)
            throw new PlatformNotSupportedException("Oxide requires a 64-bit process.");
        try { ValidateVersion(NativeMethods.oxide_abi_version()); }
        catch (EntryPointNotFoundException error)
        {
            throw new InvalidOperationException("The Oxide native library predates this binding's ABI contract. Use matching Oxide packages, or rebuild the native library for this checkout.",error);
        }
    }
}
