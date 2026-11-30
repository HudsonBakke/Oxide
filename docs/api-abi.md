# API and ABI contract

Oxide's game-facing APIs remain programmatic: ordinary asset variables, Update
and Draw callbacks, and direct mesh/material/transform submissions. Lifetime
management is automatic in Rust, C#, and Python. Cleanup infrastructure stays in
the engine and generated entry-point boilerplate. No scene, entity, or Model
abstraction is required.

## Language surface

| Capability | Rust | C# | Python |
| --- | --- | --- | --- |
| Load assets | `ContentManager::load::<T>` | `ContentManager.Load<T>` | `ContentManager.load(T, path)` |
| Draw meshes | `draw_mesh`, `draw_mesh_with_transparency`, `draw_mesh_with_instance` | `DrawMesh` overloads, optional transparency/instance ID | `draw_mesh`, optional transparency/instance ID |
| Camera targets | `bind_camera` and 3D variants | `BindCamera` overloads | `bind_camera` and 3D variants |
| Screen overlays | `draw_2d`, text methods | `Draw2D`, text methods | `draw_2d`, text methods |
| Per-mesh rays | `raycast` | `Collision.Raycast(mesh, ...)` | `raycast` |
| Open rays | `raycast_world` | `Collision.Raycast(origin, ...)` | `raycast_world` |
| Lights | `LightSource` implementations | `ILightSource` implementations | `LightSource` implementations |
| Audio | assets, sources, shared settings, listener | equivalent managed classes | equivalent managed classes |
| Errors | typed `Result` for fallible operations | native failures use `OxideException.Kind`; local validation uses standard argument exceptions | native failures use typed Oxide exceptions; local validation uses `TypeError`/`ValueError` |

Language naming and overload conventions differ intentionally. Not every low-level
export needs a public wrapper: default-value constructors, native allocation
estimates, destruction functions, and ABI metadata are implementation facilities.
C++ currently consumes the C header; a C++ object wrapper is outside this release's
scope. Pure math/value types can represent invalid values; use documented
constructors and operation constraints. Light directions require a finite float
magnitude above 0.000001; intensities are finite and nonnegative, and spot
half-angles are finite and strictly between zero and pi. C# `default(T)` zero-initializes a value
and bypasses its constructor. In particular, use `new Transform()` for identity
placement and constructors for lights, camera rectangles, and shadow defaults.

## Automatic native compatibility check

The native library exports `oxide_abi_version()`. C# checks it before its first
native operation, including audio; Python checks immediately after loading the
library and before binding struct-taking operations. Both require a 64-bit process
and native contract revision **1**. Older libraries without the bootstrap export
and libraries reporting a different revision fail with an actionable diagnostic,
before game resources are created. No game-code initialization call is required.

This number is independent of the [package/engine semantic version](licensing-versioning.md).
Increment it when the published native contract changes: exported functions,
required entry points, parameter/return conventions, wire layouts, enum meanings,
or ownership rules. Update the matching binding constants and reviewed baselines
in the same change. Managed/native packages must ship compatible artifacts;
repository developers rebuild the DLL when pulling a contract change. This is an
internal compatibility guard, not a request for users to locate or configure DLLs.

## Native wire rules

- Initial target: Windows x64, C calling convention (`extern "C"` / cdecl).
- Scalars use explicit widths. `size_t`/Rust `usize` is 64-bit on this target.
  Boolean parameters use the declared one-byte or explicit integer wire type;
  C# boolean interop specifies its marshalling width. Do not substitute the CLR's
  default four-byte boolean representation.
- Structs use native C layout, with no custom packing. Field order, sizes,
  alignment, and offsets are part of the contract. Keyboard snapshots contain
  two 64-bit words per current/previous key set.
- Owned asset tokens are opaque nonzero 64-bit values. Graphics tokens are borrowed
  callback pointers. Tokens from different resource kinds are not interchangeable.
  Binding implementations own destruction; game-facing managed assets expose no
  disposal requirement. Active calls pin native owners and draws retain submitted
  data through GPU completion.
- Strings are UTF-8. NUL-terminated strings and explicit byte-length strings are
  distinguished by each function's declaration. Arrays require the declared
  element count and correctly typed, readable/writable storage.
- Check status before reading output values. Each operation documents ownership;
  numeric/vector outputs are ordinary values. Caller pointers must be valid and
  correctly aligned even when a function checks null pointers.
- Ordinary status calls clear the calling thread's previous diagnostic on entry.
  `oxide_last_error_message()` returns a borrowed UTF-8 pointer valid until that
  thread's diagnostic changes. Successful destruction preserves a pending error
  so automatic cleanup cannot hide the failure that just returned. Failure to
  destroy still reports its own error. Copy an error message before another call.
- Rust panics are contained at fallible native boundaries; foreign callbacks must
  return normally. C#/Python preserve the first callback exception and rethrow it
  after the native loop returns. Allocation aborts and invalid foreign pointers
  are not recoverable argument errors.

For binding implementers, `oxide_abi_type_info` reports size, alignment, field
count, and offsets in C declaration order for all 30 wire records, including its
own metadata record. IDs are declared in `OxideAbiType`; invalid IDs/null outputs
return `INVALID_ARGUMENT` without modifying output. The bootstrap version call
is pure and preserves pending diagnostics.

## Review findings and regression coverage

This review removed a stale C# environment import that had no native export,
corrected the source-handle type on the C audio settings getter, fixed output
ownership/error-pointer documentation, and aligned finite-value validation in
existing light intensity, direction, and cone-angle APIs. Valid calls retain
their established behavior. Managed asset cleanup remains automatic; the raycast
instance ID remains optional and unrelated to eligibility for detection.

All tests and contract baselines are under `tests/`:

- `check_api_contract.py` compares all 159 native C/Rust signatures, including
  generated material accessors, against a reviewed export baseline.
- `abi_contract.json` and `abi_enums.json` pin wire layouts, field offsets, and
  enum values. C, Rust, C#, and Python checks compare them with actual declarations
  or native metadata. C# resolves every declared DLL import and checks cdecl;
  Python resolves every C-header export and checks configured ctypes arity.
- `abi.c` compiles and links the public C header against the actual DLL and compares
  native layout metadata, C sizes/alignments/offsets, and enum values. Windows CI
  runs it alongside the C example. No compiled test helpers ship in engine source.
- Existing behavior suites continue to cover loading, rendering, window/input
  lifecycle, callback exceptions, ownership, audio, and raycasts. Compatibility
  guard tests cover missing/mismatched native contract versions.

Run `python tests/check_api_contract.py` locally. The Windows workflow runs the
full contract and behavioral checks. This establishes the current contract for
release review; packaging, deployment, performance, and release-candidate checks
remain separate checklist items.
