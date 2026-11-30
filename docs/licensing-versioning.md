# Licensing and versioning

Oxide's code, bindings, examples and documentation use the [MIT license](../LICENSE).
The author confirmed the current sample assets are original work and provides
them under the same license; see [asset notices](../ASSET-NOTICES.md). Dependency
code retains its own licenses. Oxide's license does not dictate the license of a
game's own code or assets. Keep the applicable license and attribution notices
when redistributing Oxide or its dependencies.

## Third-party notices

From the repository root:

```powershell
python scripts/generate-notices.py
```

This builds the pinned `cargo-about 0.9.3` tool into an ignored local directory
under `target/tools` if necessary. First use requires network access and may take
several minutes; it does not install a global Cargo command. Then it scans the
locked Windows x64 graph using [cargo-about](https://embarkstudios.github.io/cargo-about/)
with `--locked --fail`. The reviewed license families and target are in
`about.toml`. Unknown or unacceptable licenses stop generation; do not bypass
errors or add blanket exceptions to make a dependency update pass.

The generated `target/third-party-notices/` bundle contains:

- Oxide's `LICENSE` and the sample-asset notice/inventory.
- `THIRD-PARTY-NOTICES.txt`: full selected license text and package attribution,
  plus license/copyright/NOTICE files found in the dependency sources, including
  nested bundled native code.
- `dependencies.json`: the detailed cargo-about report.
- `dependency-source-notices/`: byte-for-byte source notices, including legacy
  Windows-1252 files. The readable text report converts these to UTF-8, and the
  manifest records each detected encoding and original hash.
- `rust-standard-library/`: Rust's standard-library copyright report and MIT/Apache
  texts copied from the actual build toolchain, which is recorded in the manifest.
- `manifest.json`: the tool/version/target, dependency count, input hashes and
  generated-file/source-notice hashes.

Build and development dependencies are included as a conservative SDK superset.
The generator preserves source notices rather than listing only SPDX identifiers.
Review the actual generated texts and any upstream custom terms when changing
dependencies. A generated report is not a substitute for reviewing what the
finished distribution contains. Python bindings currently have no runtime PyPI
dependencies; C# bindings have no external NuGet package references. Language
runtimes and system DLLs/fonts are installed separately, not copied into Oxide.
DXC is a build prerequisite; it is not bundled by this work. If a future package
ships a compiler, runtime, font or other new component, include its own terms too.

Windows CI runs generation as part of the full release gate and uploads the bundle
alongside its validation reports. Packaging (checklist item 12) must carry these
notices and Oxide's license into SDKs and game distributions automatically; the
current source-only Python project is not yet a distributable native wheel. This
item does not publish packages or ask game code to manage notices or resources.

`ASSET-LICENSES.json` records the exact Git blob hashes for the author-confirmed
assets. Validation rejects new, removed or changed sample assets until their
provenance inventory is reviewed and updated. Never label an imported asset MIT
unless its owner actually provides that permission.

## Versions and compatibility

`VERSION` is the canonical engine version. The current **0.1.0** is an unreleased
development version. Rust and NuGet use SemVer; Python uses the equivalent PEP 440
spelling. All three bindings are released together with their matching native
library. The C header exposes `OXIDE_VERSION`, Python exposes `oxide.__version__`,
and `oxide-deploy --version` reports the version compiled into the tool. .NET
assembly/package metadata carries the same release version.

| Canonical / Rust / NuGet | Python |
| --- | --- |
| `1.0.0` | `1.0.0` |
| `1.0.0-alpha.1` | `1.0.0a1` |
| `1.0.0-beta.2` | `1.0.0b2` |
| `1.0.0-rc.3` | `1.0.0rc3` |

Use only these release forms; leading zeroes, arbitrary prerelease labels and
build metadata are deliberately rejected to keep cross-language mapping exact.
These examples describe spelling; they do not schedule or declare a 1.0 release.

```powershell
# Maintainers only: select the next version, then review every generated change.
python scripts/version.py --set 0.2.0-alpha.1
# After editing VERSION directly, synchronize with:
python scripts/version.py
# Read-only consistency check:
python scripts/version.py --check
```

The script updates Cargo.toml, only Oxide's Cargo.lock entry, Python metadata and
version constant, NuGet/.NET metadata and the C header. It also synchronizes the
Python source-package copy of the MIT license. It does not tag or publish anything.

Before 1.0, breaking API changes increment the minor version; fixes increment the
patch version. Starting with 1.0, compatible additions increment minor, fixes
increment patch, and breaking public behavior/API changes increment major.
Document changes and migration steps in `CHANGELOG.md`. Release tags use the
canonical spelling `vVERSION`; CI rejects tag/version mismatches. Never overwrite
an existing published version/tag with different artifacts.

Native ABI revision **1** remains a separate compatibility guard. Change it only
when the [native contract](api-abi.md) changes, updating bindings and ABI baselines
together. A package version bump does not automatically change the ABI revision,
and an unchanged ABI does not promise unchanged high-level API behavior.

After a version, dependency or license change, regenerate notices and run the full
[release gate](release-validation.md) on the exact clean commit to be released.
The subsequent packaging/reference-game/release-candidate checklist items still
apply before 1.0.
