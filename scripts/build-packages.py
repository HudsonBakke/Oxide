"""Build matched Windows x64 release artifacts; never publishes or changes versions."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TARGET = 'x86_64-pc-windows-msvc'
SHADERS = [f'{name}_{stage}.dxil' for name in
           ['triangle', 'background', 'tonemap', 'shadow', 'camera_surface', 'sprite'] for stage in ['vs', 'ps']]


def run(command, **kwargs):
    print(subprocess.list2cmdline([str(value) for value in command]), flush=True)
    result = subprocess.run([str(value) for value in command], cwd=kwargs.pop('cwd', ROOT),
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding='utf-8', errors='replace', **kwargs)
    print(result.stdout, end='', flush=True)
    if result.returncode:
        raise RuntimeError(f'Command failed ({result.returncode}): {command}\n{result.stdout[-4500:]}')
    return result.stdout


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_notices(root, directory):
    data = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
    for name, digest in data['inputs'].items():
        if sha256(root / name) != digest:
            raise ValueError(f'Stale license inventory: {name}; regenerate notices before packaging')
    for name, digest in data['files'].items():
        if sha256(directory / name) != digest:
            raise ValueError(f'Changed or missing notice file: {name}')
    return data


def pe_imports(path):
    """Read x64 PE imports without depending on dumpbin or a compiler on the player."""
    data = path.read_bytes()
    if data[:2] != b'MZ':
        raise ValueError(f'Not a PE binary: {path}')
    pe = struct.unpack_from('<I', data, 0x3c)[0]
    if data[pe:pe + 4] != b'PE\0\0' or struct.unpack_from('<H', data, pe + 4)[0] != 0x8664:
        raise ValueError(f'Not a Windows x64 binary: {path}')
    optional = pe + 24
    if struct.unpack_from('<H', data, optional)[0] != 0x20b:
        raise ValueError(f'Not a PE32+ binary: {path}')
    count = struct.unpack_from('<H', data, pe + 6)[0]
    sections = optional + struct.unpack_from('<H', data, pe + 20)[0]

    def offset(rva):
        for index in range(count):
            start = sections + index * 40
            virtual_size, address, size, raw = struct.unpack_from('<IIII', data, start + 8)
            if address <= rva < address + max(size, virtual_size):
                return raw + rva - address
        raise ValueError(f'Invalid import RVA in {path}: {rva}')

    rva = struct.unpack_from('<I', data, optional + 112 + 8)[0]
    result = []
    if rva:
        descriptor = offset(rva)
        while any(data[descriptor:descriptor + 20]):
            name = offset(struct.unpack_from('<I', data, descriptor + 12)[0])
            result.append(data[name:data.index(b'\0', name)].decode('ascii').lower())
            descriptor += 20
    forbidden = [name for name in result if name.startswith(('vcruntime', 'msvcp', 'python', 'dxcompiler', 'dxil'))
                 or name in ('ucrtbased.dll', 'msvcrtd.dll')]
    if forbidden:
        raise ValueError(f'Undeployed compiler/runtime dependency in {path.name}: {forbidden}')
    return sorted(result)


def source_tree(root, destination, notices):
    for directory in ['src', 'shaders/compiled', 'examples/rust', 'assets', 'benches', 'docs']:
        shutil.copytree(root / directory, destination / directory)
    for name in ['Cargo.toml', 'Cargo.lock', 'README.md', 'LICENSE', 'VERSION', 'ASSET-NOTICES.md', 'ASSET-LICENSES.json']:
        shutil.copyfile(root / name, destination / name)
    shutil.copytree(notices, destination / 'licenses')


def starters(sdk, version):
    directory = sdk / 'starters'
    for name in ['rust/src', 'rust/.cargo', 'csharp', 'python', 'c', 'cpp']:
        (directory / name).mkdir(parents=True)
    for name in ['game.rs', 'main.rs']:
        shutil.copyfile(ROOT / 'packaging/starters/rust' / name, directory / 'rust/src' / name)
    (directory / 'rust/Cargo.toml').write_text(
        '[package]\nname="my-oxide-game"\nversion="0.1.0"\nedition="2024"\n'
        '[dependencies]\noxide={path="../../rust"}\n', encoding='utf-8')
    (directory / 'rust/.cargo/config.toml').write_text(
        f'[build]\ntarget="{TARGET}"\n[target.{TARGET}]\nrustflags=["-C","target-feature=+crt-static"]\n', encoding='utf-8')
    for name in ['MyGame.cs', 'Program.cs']:
        shutil.copyfile(ROOT / 'packaging/starters/csharp' / name, directory / 'csharp' / name)
    (directory / 'csharp/Game.csproj').write_text(
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType>'
        '<TargetFramework>net10.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings>'
        '<Nullable>enable</Nullable></PropertyGroup><ItemGroup>'
        f'<PackageReference Include="Oxide.NET" Version="{version}" /></ItemGroup></Project>', encoding='utf-8')
    (directory / 'csharp/NuGet.config').write_text(
        '<configuration><config><add key="globalPackagesFolder" value=".packages" /></config>'
        '<packageSources><clear/><add key="OxideSDK" value="../../packages" />'
        '<add key="nuget.org" value="https://api.nuget.org/v3/index.json" />'
        '</packageSources></configuration>', encoding='utf-8')
    for name in ['my_game.py', 'main.py', 'run.py']:
        shutil.copyfile(ROOT / 'packaging/starters/python' / name, directory / 'python' / name)
    shutil.copyfile(ROOT / 'packaging/starters/c/main.c', directory / 'c/main.c')
    (directory / 'c/CMakeLists.txt').write_text(
        'cmake_minimum_required(VERSION 3.20)\nproject(MyGame C)\n'
        'find_package(Oxide CONFIG REQUIRED PATHS "${CMAKE_CURRENT_LIST_DIR}/../../cmake" NO_DEFAULT_PATH)\n'
        'oxide_add_game(MyGame main.c)\n', encoding='utf-8')

    for name in ['MyGame.hpp', 'MyGame.cpp', 'main.cpp']:
        shutil.copyfile(ROOT / 'packaging/starters/cpp' / name, directory / 'cpp' / name)
    (directory / 'cpp/CMakeLists.txt').write_text(
        'cmake_minimum_required(VERSION 3.20)\nproject(MyGame CXX)\n'
        'find_package(Oxide CONFIG REQUIRED PATHS "${CMAKE_CURRENT_LIST_DIR}/../../cmake" NO_DEFAULT_PATH)\n'
        'oxide_add_game(MyGame main.cpp MyGame.cpp)\n', encoding='utf-8')


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    if sys.platform != 'win32' or struct.calcsize('P') != 8:
        raise RuntimeError('Build release packages on Windows x64')
    run([sys.executable, ROOT / 'scripts/version.py', '--check'])
    notices = ROOT / 'target/third-party-notices'
    notice_data = validate_notices(ROOT, notices)
    rust = run(['rustc', '-vV']).strip()
    if notice_data['rust_toolchain'] != rust:
        raise ValueError('Rust toolchain changed since notice generation; regenerate notices')
    version = (ROOT / 'VERSION').read_text().strip()
    python_version = tomllib.loads((ROOT / 'bindings/python/pyproject.toml').read_text())['project']['version']
    for shader in SHADERS:
        if not (ROOT / 'shaders/compiled' / shader).is_file():
            raise ValueError(f'Missing embedded shader: {shader}; compile shaders first')
    output = ROOT / 'target/packages'
    output.mkdir(parents=True, exist_ok=True)
    # Remove only our generated package files, including obsolete versions.
    for pattern in ['*.whl', '*.nupkg', '*.crate', 'oxide-sdk-*.zip', 'manifest.json', 'SHA256SUMS']:
        for path in output.glob(pattern):
            path.unlink()
    environment = os.environ.copy()
    environment.pop('CARGO_ENCODED_RUSTFLAGS', None)
    environment.pop('CARGO_BUILD_TARGET', None)
    environment['RUSTFLAGS'] = '-C target-feature=+crt-static'
    environment['CARGO_TARGET_DIR'] = str(ROOT / 'target/package-native')
    run(['cargo', 'build', '--locked', '--release', '--target', TARGET, '--lib', '--bin', 'oxide-deploy'], env=environment)
    native = ROOT / 'target/package-native' / TARGET / 'release'
    imports = {name: pe_imports(native / name) for name in ['oxide.dll', 'oxide-deploy.exe']}
    with tempfile.TemporaryDirectory(prefix='oxide-pack-', dir=ROOT / 'target') as temporary:
        stage = Path(temporary)
        source = stage / 'rust'
        source.mkdir()
        source_tree(ROOT, source, notices)
        crate_environment = os.environ.copy()
        crate_environment['CARGO_TARGET_DIR'] = str(ROOT / 'target/package-crate')
        run(['cargo', 'package', '--manifest-path', source / 'Cargo.toml', '--locked', '--allow-dirty', '--no-verify'], env=crate_environment)
        crate = ROOT / f'target/package-crate/package/oxide-{version}.crate'
        shutil.copyfile(crate, output / crate.name)
        python = stage / 'python'
        shutil.copytree(ROOT / 'bindings/python', python, ignore=shutil.ignore_patterns('__pycache__', '*.egg-info', 'build', 'dist'))
        shutil.copyfile(native / 'oxide.dll', python / 'oxide/oxide.dll')
        shutil.copytree(notices, python / 'oxide/licenses')
        run([sys.executable, '-m', 'pip', 'wheel', '--no-deps', '--wheel-dir', output, python])
        run(['dotnet', 'pack', ROOT / 'bindings/csharp/Oxide.NET/Oxide.NET.csproj', '--configuration', 'Release',
             '--output', output, f'-p:OxidePackageNativeDirectory={native}', f'-p:OxidePackageNoticesDirectory={notices}'])
        sdk = stage / f'oxide-sdk-{version}-windows-x64'
        for directory in ['bin', 'lib', 'include', 'packages', 'rust', 'cmake']:
            (sdk / directory).mkdir(parents=True, exist_ok=True)
        for name in ['oxide.dll', 'oxide-deploy.exe']:
            shutil.copyfile(native / name, sdk / 'bin' / name)
        shutil.copyfile(native / 'oxide.dll.lib', sdk / 'lib/oxide.dll.lib')
        shutil.copyfile(ROOT / 'include/oxide.h', sdk / 'include/oxide.h')
        shutil.copyfile(ROOT / 'include/oxide.hpp', sdk / 'include/oxide.hpp')
        shutil.copytree(notices, sdk / 'licenses')
        shutil.copytree(python / 'oxide', sdk / 'bin/oxide')
        shutil.copyfile(ROOT / 'packaging/cmake/OxideConfig.cmake', sdk / 'cmake/OxideConfig.cmake')
        with tarfile.open(crate) as archive:
            # Cargo creates this archive from our reviewed source tree.
            archive.extractall(stage / 'unpack', filter='data')
        shutil.copytree(stage / 'unpack' / f'oxide-{version}', sdk / 'rust', dirs_exist_ok=True)
        for path in output.iterdir():
            shutil.copyfile(path, sdk / 'packages' / path.name)
        starters(sdk, version)
        (sdk / 'README.md').write_text(
            f'# Oxide {version} Windows x64 SDK\n\n'
            'Native runtime, precompiled shaders, bindings and notices are included.\n\n'
            '* Rust: open starters/rust and run `cargo run`.\n'
            '* C#: open starters/csharp and run `dotnet run`.\n'
            '* Python: open starters/python and run `python run.py`; first run prepares its environment automatically.\n'
            '* C: configure starters/c with CMake, then build and run MyGame.\n'
            '* C++: configure starters/cpp with CMake, then build and run MyGame.\n\n'
            'Only the chosen language/toolchain must be installed. No DXC, DLL copying or resource cleanup in game code.\n'
            'For deployment use bin/oxide-deploy, or standard dotnet publish for C#.\n', encoding='utf-8')
        shutil.make_archive(str(output / sdk.name), 'zip', root_dir=stage, base_dir=sdk.name)
    manifest = {'schema_version': 1, 'version': version, 'python_version': python_version,
                'source_commit': os.environ.get('GITHUB_SHA'), 'native_rustflags': environment['RUSTFLAGS'],
                'target': TARGET, 'rust_toolchain': rust, 'native_imports': imports,
                'native_sha256': sha256(native / 'oxide.dll'),
                'shaders': {name: sha256(ROOT / 'shaders/compiled' / name) for name in SHADERS},
                'artifacts': {path.name: sha256(path) for path in sorted(output.iterdir())}}
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    sums = {**manifest['artifacts'], 'manifest.json': sha256(output / 'manifest.json')}
    (output / 'SHA256SUMS').write_text(''.join(f'{digest}  {name}\n' for name, digest in sums.items()), encoding='utf-8')
    print('Package artifacts: ' + str(output), flush=True)


if __name__ == '__main__':
    main()
