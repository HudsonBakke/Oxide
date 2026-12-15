"""Install actual artifacts into fresh consumers outside the checkout and relocate them."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import traceback
import zipfile

from run_deployment_checks import assets_at

ROOT = Path(__file__).resolve().parents[1]
TARGET = 'x86_64-pc-windows-msvc'


def run(command, **kwargs):
    print(subprocess.list2cmdline([str(value) for value in command]), flush=True)
    result = subprocess.run([str(value) for value in command], cwd=kwargs.pop('cwd', ROOT),
                            capture_output=True, text=True, encoding='utf-8', errors='replace', **kwargs)
    print(result.stdout + result.stderr, end='', flush=True)
    if result.returncode:
        raise RuntimeError(f'Command failed ({result.returncode}): {command}\n{(result.stdout + result.stderr)[-4000:]}')
    return result.stdout


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_notices(directory):
    manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
    for name, expected in manifest['files'].items():
        assert digest(directory / name) == expected, f'Notice missing/changed: {directory / name}'
    assert (directory / 'rust-standard-library/COPYRIGHT-library.html').is_file()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', action='store_true', help='Prepare shaders/notices and build fresh artifacts first')
    options = parser.parse_args()
    if options.build:
        run([sys.executable, ROOT / 'tests/check_release_metadata.py'])
        run([sys.executable, ROOT / 'tests/run_shader_checks.py'])
        run([sys.executable, ROOT / 'scripts/generate-notices.py'])
        run([sys.executable, ROOT / 'scripts/build-packages.py'])
    packages = ROOT / 'target/packages'
    manifest = json.loads((packages / 'manifest.json').read_text(encoding='utf-8'))
    if os.environ.get('GITHUB_SHA'):
        assert manifest['source_commit'] == os.environ['GITHUB_SHA'], 'Artifacts came from a different commit'
    for name, expected in manifest['artifacts'].items():
        assert digest(packages / name) == expected, name
    version = manifest['version']
    with tempfile.TemporaryDirectory(prefix='oxide-package-') as temporary:
        scratch = Path(temporary) / 'consumer 世界 with spaces'
        scratch.mkdir()
        foreign = scratch / 'unrelated-working-directory'
        foreign.mkdir()
        assets = assets_at(scratch / 'assets')
        environment = os.environ.copy()
        for name in ['OXIDE_LIBRARY', 'PYTHONPATH', 'PYTHONHOME', 'CARGO_BUILD_TARGET', 'CARGO_ENCODED_RUSTFLAGS']:
            environment.pop(name, None)
        runtime_environment = environment.copy()
        runtime_environment['PATH'] = os.pathsep.join([str(Path(os.environ['SystemRoot']) / 'System32'), os.environ['SystemRoot']])
        sdk_archive = next(packages.glob('oxide-sdk-*.zip'))
        with zipfile.ZipFile(sdk_archive) as archive:
            archive.extractall(scratch / 'sdk')
        sdk = scratch / 'sdk' / sdk_archive.stem
        starters = sdk / 'starters'
        expected_starters = [
            starters / 'c/main.c',
            starters / 'cpp/MyGame.hpp',
            starters / 'cpp/MyGame.cpp',
            starters / 'cpp/main.cpp',
            starters / 'csharp/MyGame.cs',
            starters / 'csharp/Program.cs',
            starters / 'python/my_game.py',
            starters / 'python/main.py',
            starters / 'python/run.py',
            starters / 'rust/src/game.rs',
            starters / 'rust/src/main.rs',
        ]
        assert all(path.is_file() for path in expected_starters), 'SDK starter files are incomplete'
        assert not (starters / 'c/assets').exists(), 'C starter must be asset-free'
        assert not (starters / 'cpp/assets').exists(), 'C++ starter must be asset-free'
        assert not (starters / 'csharp/assets').exists(), 'C# starter must be asset-free'
        assert not (starters / 'python/assets').exists(), 'Python starter must be asset-free'
        run([sys.executable, '-m', 'py_compile',
             starters / 'python/my_game.py', starters / 'python/main.py'])
        with zipfile.ZipFile(next(packages.glob('*.nupkg'))) as archive:
            required = {'buildTransitive/Oxide.NET.props', 'buildTransitive/Oxide.NET.targets',
                        'buildTransitive/Oxide.Content.targets', 'runtimes/win-x64/native/oxide.dll'}
            assert required.issubset(archive.namelist()), f'NuGet archive is missing build integration: {archive.namelist()}'
            expected_notices = json.loads((ROOT / 'target/third-party-notices/manifest.json').read_text())
            for name, expected in expected_notices['files'].items():
                entry = 'licenses/' + name
                matches = [value for value in archive.namelist() if value.endswith('/' + Path(name).name)]
                assert entry in archive.namelist(), f'NuGet notice path missing: {entry}; actual candidates: {matches[:12]}'
                assert hashlib.sha256(archive.read(entry)).hexdigest() == expected, entry
        assert digest(sdk / 'bin/oxide.dll') == manifest['native_sha256']
        check_notices(sdk / 'licenses')
        check_notices(sdk / 'rust/licenses')
        tool = sdk / 'bin/oxide-deploy.exe'
        assert run([tool, '--version'], cwd=foreign, env=runtime_environment).strip() == f'oxide-deploy {version}'
        launcher = sdk / 'starters/python/run.py'
        run([sys.executable, launcher, '--install-only'], cwd=foreign, env=environment)
        stamp = sdk / 'starters/python/.venv/.oxide-wheel'
        before = stamp.stat().st_mtime_ns
        run([sys.executable, launcher, '--install-only'], cwd=foreign, env=environment)
        assert stamp.stat().st_mtime_ns == before, 'Starter reinstalled an unchanged wheel'
        for name, expected in manifest['shaders'].items():
            shader = sdk / 'rust/shaders/compiled' / name
            assert digest(shader) == expected
            assert shader.read_bytes() in (sdk / 'bin/oxide.dll').read_bytes(), f'DLL lacks embedded shader: {name}'

        # Install a binary wheel into a clean environment, with no source install.
        venv = scratch / 'venv'
        run([sys.executable, '-m', 'venv', venv])
        python = venv / 'Scripts/python.exe'
        wheel = next(packages.glob('*.whl'))
        assert wheel.name.endswith('-py3-none-win_amd64.whl')
        with zipfile.ZipFile(wheel) as archive:
            assert archive.read('oxide/oxide.dll') == (sdk / 'bin/oxide.dll').read_bytes()
            wheel_info = next(name for name in archive.namelist() if name.endswith('.dist-info/WHEEL'))
            assert b'Root-Is-Purelib: false' in archive.read(wheel_info)
        run([python, '-m', 'pip', 'install', '--no-index', '--no-deps', wheel], cwd=foreign, env=environment)
        probe = scratch / 'python-game'
        probe.mkdir()
        shutil.copyfile(launcher, probe / 'run.py')
        shutil.copytree(assets, probe / 'assets')
        (probe / 'main.py').write_text('''from pathlib import Path
import oxide
from oxide import ContentManager, Texture, Mesh
assert 'site-packages' in str(Path(oxide.__file__).resolve()), oxide.__file__
content = ContentManager()
assert content.load(Texture, 'assets/pixel.png').width == 2
assert content.load(Mesh, 'assets/mesh.gltf').vertex_count == 3
print('Installed Python package passed')
''', encoding='utf-8')
        run([python, probe / 'main.py'], cwd=foreign, env=runtime_environment)
        installed = venv / 'Lib/site-packages/oxide'
        check_notices(installed / 'licenses')
        assert digest(installed / 'oxide.dll') == manifest['native_sha256']
        (installed / 'oxide.dll').rename(installed / 'oxide.missing')
        missing = subprocess.run([str(python), str(probe / 'main.py')], cwd=foreign, env=runtime_environment, capture_output=True, text=True)
        assert missing.returncode != 0 and 'native runtime is missing' in missing.stderr
        (installed / 'oxide.missing').rename(installed / 'oxide.dll')
        deployed = scratch / 'python-deployed'
        # Deploy against the SDK, not the development checkout or editable bindings.
        (probe / 'main.py').write_text((probe / 'main.py').read_text().replace(
            "assert 'site-packages' in str(Path(oxide.__file__).resolve()), oxide.__file__",
            'assert Path(oxide.__file__).resolve().is_relative_to(Path(__file__).resolve().parent)'), encoding='utf-8')
        (sdk / 'bin/oxide/sdk-origin.txt').write_text('SDK binding package')
        (sdk / 'licenses/sdk-origin.txt').write_text('SDK notices')
        run([tool, '--app', probe, '--assets', assets, '--output', deployed, '--python'], cwd=foreign, env=runtime_environment)
        relocated = scratch / 'python-relocated'
        deployed.rename(relocated)
        check_notices(relocated / 'oxide-licenses')
        assert (relocated / 'oxide/sdk-origin.txt').read_text() == 'SDK binding package'
        assert (relocated / 'oxide-licenses/sdk-origin.txt').read_text() == 'SDK notices'
        run([python, relocated / 'main.py'], cwd=foreign, env=runtime_environment)
        run([python, relocated / 'run.py'], cwd=foreign, env=runtime_environment)

        # Transitive NuGet consumption through an ordinary project reference.
        managed = scratch / 'managed'
        for name in ['Adapter', 'Game']:
            (managed / name).mkdir(parents=True)
        environment['NUGET_PACKAGES'] = str(scratch / 'nuget-cache')
        (managed / 'NuGet.config').write_text(
            f'<configuration><packageSources><clear/><add key="sdk" value="{sdk / "packages"}" /></packageSources></configuration>', encoding='utf-8')
        (managed / 'Adapter/Adapter.csproj').write_text(
            '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework></PropertyGroup>'
            f'<ItemGroup><PackageReference Include="Oxide.NET" Version="{version}" /></ItemGroup></Project>', encoding='utf-8')
        (managed / 'Adapter/Binding.cs').write_text('public class Binding { public static System.Type Engine => typeof(Oxide.Content.ContentManager); }', encoding='utf-8')
        project = managed / 'Game/Game.csproj'
        project.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType>'
                           '<TargetFramework>net10.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup>'
                           '<ItemGroup><ProjectReference Include="../Adapter/Adapter.csproj" /></ItemGroup></Project>', encoding='utf-8')
        shutil.copyfile(ROOT / 'tests/deployment/csharp/Program.cs', managed / 'Game/Program.cs')
        shutil.copytree(assets, managed / 'Game/assets')
        published = scratch / 'managed-published'
        dotnet = Path(shutil.which('dotnet'))
        run([dotnet, 'publish', project, '--configuration', 'Release', '--output', published, '-p:SelfContained=false', '-p:NuGetAudit=false'], cwd=managed, env=environment)
        run([dotnet, 'publish', project, '--configuration', 'Release', '--output', published, '--no-build', '-p:SelfContained=false', '-p:NuGetAudit=false'], cwd=managed, env=environment)
        assert digest(published / 'oxide.dll') == manifest['native_sha256']
        check_notices(published / 'oxide-licenses')
        managed_relocated = scratch / 'managed-relocated'
        published.rename(managed_relocated)
        run([dotnet, managed_relocated / 'Game.dll'], cwd=foreign, env=runtime_environment)

        # C/C++ link against the extracted SDK and get runtime staging from CMake.
        native = scratch / 'native'
        native.mkdir()
        for source, destination in [('abi.c', 'main.c'), ('consumer.cpp', 'main.cpp'), ('cpp_bindings.cpp', 'bindings.cpp')]:
            (native / destination).write_text((ROOT / 'tests' / source).read_text().replace('"../include/oxide.h"', '<oxide.h>').replace('"../include/oxide.hpp"', '<oxide.hpp>'), encoding='utf-8')
        (native / 'CMakeLists.txt').write_text(
            'cmake_minimum_required(VERSION 3.20)\nproject(Consumer C CXX)\n'
            'find_package(Oxide CONFIG REQUIRED)\noxide_add_game(consumer_c main.c)\noxide_add_game(consumer_cpp main.cpp)\noxide_add_game(consumer_bindings bindings.cpp)\n', encoding='utf-8')
        run(['cmake', '-S', native, '-B', native / 'build', f'-DOxide_DIR={sdk / "cmake"}'], env=environment)
        run(['cmake', '--build', native / 'build', '--config', 'Release'], env=environment)
        for name in ['consumer_c', 'consumer_cpp', 'consumer_bindings']:
            run([native / 'build/Release' / (name + '.exe')], cwd=foreign, env=runtime_environment)
        check_notices(native / 'build/Release/oxide-licenses')
        assert digest(native / 'build/Release/oxide.dll') == manifest['native_sha256']

        # Build Rust solely from the shipped crate, with no DXC or shader build step.
        rust = scratch / 'rust-game'
        (rust / 'src').mkdir(parents=True)
        (rust / 'Cargo.toml').write_text(
            '[package]\nname="package-rust-probe"\nversion="0.0.0"\nedition="2024"\n'
            f'[dependencies]\noxide={{path={json.dumps(str(sdk / "rust"))}}}\n', encoding='utf-8')
        (rust / 'src/main.rs').write_text('''use oxide::{content::ContentManager, graphics::{Texture, Mesh}};
fn main() {
    let mut content = ContentManager::new();
    assert_eq!(content.load::<Texture>("assets/pixel.png").unwrap().width(), 2);
    assert_eq!(content.load::<Mesh>("assets/mesh.gltf").unwrap().vertex_count(), 3);
    println!("Packaged Rust consumer passed");
}
''', encoding='utf-8')
        environment['CARGO_TARGET_DIR'] = str(ROOT / 'target/package-native')
        environment['RUSTFLAGS'] = '-C target-feature=+crt-static'
        run(['cargo', 'build', '--manifest-path', rust / 'Cargo.toml', '--release', '--target', TARGET], cwd=rust, env=environment)
        executable = ROOT / f'target/package-native/{TARGET}/release/package-rust-probe.exe'
        rust_deployed = scratch / 'rust-deployed'
        run([tool, '--app', executable, '--assets', assets, '--output', rust_deployed], cwd=foreign, env=runtime_environment)
        run([rust_deployed / executable.name], cwd=foreign, env=runtime_environment)
        check_notices(rust_deployed / 'oxide-licenses')
        c_starter_build = scratch / 'c-starter-build'
        run(['cmake', '-S', starters / 'c', '-B', c_starter_build], env=environment)
        run(['cmake', '--build', c_starter_build, '--config', 'Release'], env=environment)
        cpp_starter_build = scratch / 'cpp-starter-build'
        run(['cmake', '-S', starters / 'cpp', '-B', cpp_starter_build], env=environment)
        run(['cmake', '--build', cpp_starter_build, '--config', 'Release'], env=environment)
        run([dotnet, 'build', sdk / 'starters/csharp/Game.csproj', '--configuration', 'Release', '-p:NuGetAudit=false'], env=environment)
        run(['cargo', 'build', '--release'], cwd=sdk / 'starters/rust', env=environment)
    print('Packaged consumer and relocation checks passed', flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception:
        detail = traceback.format_exc()
        if os.environ.get('GITHUB_OUTPUT'):
            with Path(os.environ['GITHUB_OUTPUT']).open('a', encoding='utf-8') as output:
                output.write('detail=' + ' '.join(detail[-2500:].split()) + '\n')
        raise
