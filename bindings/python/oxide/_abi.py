"""Automatic native contract bootstrap; contains no game-facing setup steps."""
import ctypes

ABI_VERSION = 1


def validate_version(actual):
    if actual != ABI_VERSION:
        raise RuntimeError(
            f"Oxide native ABI mismatch: bindings require {ABI_VERSION}, library reports {actual}. "
            "Use matching Oxide packages, or rebuild the native library for this checkout."
        )


def ensure_compatible(lib):
    if ctypes.sizeof(ctypes.c_void_p) != 8:
        raise RuntimeError("Oxide requires a 64-bit Python process.")
    try:
        version = lib.oxide_abi_version
    except AttributeError as error:
        raise RuntimeError(
            "The Oxide native library predates this binding's ABI contract. "
            "Use matching Oxide packages, or rebuild the native library for this checkout."
        ) from error
    version.argtypes, version.restype = [], ctypes.c_uint32
    validate_version(version())
