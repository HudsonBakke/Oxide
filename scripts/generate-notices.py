"""Generate a locked Windows dependency notice bundle for subsequent SDK packaging."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TOOL_VERSION = '0.9.3'
TARGET = 'x86_64-pc-windows-msvc'


def run(command):
    result = subprocess.run([str(value) for value in command], cwd=ROOT, capture_output=True,
                            text=True, encoding='utf-8', errors='replace')
    if result.stderr:
        print(result.stderr, end='', flush=True)
    if result.returncode:
        raise RuntimeError(f'Command failed ({result.returncode}): {command}\n{result.stdout[-3000:]}')
    return result.stdout


def render(data):
    licenses = data.get('licenses', [])
    if not licenses:
        raise ValueError('No dependency licenses were produced')
    text = ['Oxide third-party notices', '',
            'Windows x64 dependency graph, including build/development dependencies.',
            'This is a conservative SDK superset; individual games may use fewer components.', '']
    used = set()
    for license in licenses:
        if not license.get('text', '').strip() or not license.get('used_by'):
            raise ValueError('A dependency license is missing text or package attribution')
        packages = []
        for entry in license['used_by']:
            crate = entry['crate']
            identity = (crate['name'], crate['version'])
            used.add(identity)
            packages.append(' '.join(identity))
        text += ['=' * 72, license['name'], 'Used by: ' + ', '.join(sorted(packages)), '', license['text'], '']
    return '\n'.join(text), used


def supplemental_notices(metadata, used, destination=None):
    """Preserve source copyright/NOTICE files, including nested bundled native code."""
    blocks, inventory, found = [], [], set()
    for package in sorted(metadata['packages'], key=lambda value: (value['name'], value['version'])):
        identity = (package['name'], package['version'])
        if identity not in used:
            continue
        found.add(identity)
        root = Path(package['manifest_path']).parent
        declared = package.get('license_file')
        for path in sorted(root.rglob('*')):
            if not path.is_file() or path.is_symlink():
                continue
            name = path.name.upper()
            relative = path.relative_to(root)
            if not (name.startswith(('LICENSE', 'LICENCE', 'COPYING', 'COPYRIGHT', 'NOTICE', 'PATENTS'))
                    or any(part.upper() in ('LICENSES', 'LICENCES') for part in relative.parts[:-1])
                    or (declared and path.resolve() == (root / declared).resolve())):
                continue
            raw = path.read_bytes()
            if b'\0' in raw:
                raise ValueError(f'Non-text license/notice file requires review: {path}')
            try:
                decoded, encoding = raw.decode('utf-8-sig'), 'utf-8'
            except UnicodeDecodeError:
                # Some bundled native projects publish Windows-1252 notices.
                # Keep the original bytes too; never replace undecodable characters.
                try:
                    decoded, encoding = raw.decode('cp1252'), 'windows-1252'
                except UnicodeDecodeError as error:
                    raise ValueError(f'Unrecognized notice encoding requires review: {path}') from error
            relative = relative.as_posix()
            digest = hashlib.sha256(raw).hexdigest()
            bundled = Path(f'{identity[0]}-{identity[1]}') / relative
            if destination is not None:
                target = destination / bundled
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            inventory.append({'crate': identity[0], 'version': identity[1], 'path': relative,
                              'sha256': digest, 'encoding': encoding,
                              'bundle_path': 'dependency-source-notices/' + bundled.as_posix()})
            blocks += ['=' * 72, f'{identity[0]} {identity[1]} / {relative}', '',
                       decoded, '']
    if found != used:
        raise ValueError(f'Missing dependency source metadata: {sorted(used - found)}')
    return '\n'.join(blocks), inventory


def copy_standard_library_notices(sysroot, destination):
    source = sysroot / 'share/doc/rust'
    destination.mkdir()
    for name, alternatives in [
        ('COPYRIGHT-library.html', ['COPYRIGHT-library.html']),
        ('LICENSE-MIT', ['LICENSE-MIT', 'licenses/MIT.txt']),
        ('LICENSE-APACHE', ['LICENSE-APACHE', 'licenses/Apache-2.0.txt']),
    ]:
        path = next((source / value for value in alternatives
                     if (source / value).is_file() and (source / value).stat().st_size), None)
        if path is None:
            raise ValueError(f'The selected Rust toolchain is missing {name}; checked {alternatives} under {source}')
        shutil.copyfile(path, destination / name)


def main():
    tool_root = ROOT / f'target/tools/cargo-about-{TOOL_VERSION}'
    tool = tool_root / 'bin' / ('cargo-about.exe' if os.name == 'nt' else 'cargo-about')
    if not tool.is_file():
        print(f'Building local notice tool cargo-about {TOOL_VERSION} in {tool_root}', flush=True)
        run(['cargo', 'install', 'cargo-about', '--version', TOOL_VERSION, '--locked',
             '--features', 'cli', '--root', tool_root])
    version = run([tool, '--version']).strip()
    if version != f'cargo-about {TOOL_VERSION}':
        raise ValueError(f'Unexpected notice tool: {version}')
    # cargo-about deliberately rejects redirected stdout under PowerShell.
    with tempfile.TemporaryDirectory(prefix='oxide-about-') as scratch:
        report = Path(scratch) / 'dependencies.json'
        run([tool, 'generate', '--locked', '--fail', '--format', 'json',
             '--config', ROOT / 'about.toml', '--manifest-path', ROOT / 'Cargo.toml',
             '--output-file', report])
        payload = report.read_text(encoding='utf-8')
    data = json.loads(payload)
    text, used = render(data)
    metadata = json.loads(run(['cargo', 'metadata', '--locked', '--format-version', '1',
                               '--filter-platform', TARGET]))
    rust_version = run(['rustc', '-vV']).strip()
    sysroot = Path(run(['rustc', '--print', 'sysroot']).strip())
    output = ROOT / 'target/third-party-notices'
    output.parent.mkdir(exist_ok=True)
    # Write a complete bundle before replacing an earlier successful generation.
    with tempfile.TemporaryDirectory(prefix='oxide-notices-', dir=output.parent) as scratch:
        stage = Path(scratch)
        for name in ['LICENSE', 'ASSET-NOTICES.md', 'ASSET-LICENSES.json']:
            shutil.copyfile(ROOT / name, stage / name)
        supplemental, inventory = supplemental_notices(metadata, used, stage / 'dependency-source-notices')
        copy_standard_library_notices(sysroot, stage / 'rust-standard-library')
        (stage / 'THIRD-PARTY-NOTICES.txt').write_text(
            text + '\n' + supplemental + '\nRust standard-library notices: rust-standard-library/COPYRIGHT-library.html\n',
            encoding='utf-8', newline='\n')
        (stage / 'dependencies.json').write_text(payload, encoding='utf-8', newline='\n')
        manifest = {'schema_version': 1, 'engine_version': (ROOT / 'VERSION').read_text().strip(),
                    'tool': version, 'rust_toolchain': rust_version, 'target': TARGET, 'dependency_count': len(used),
                    'inputs': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                               for name in ['Cargo.toml', 'Cargo.lock', 'about.toml', 'VERSION', 'LICENSE',
                                            'ASSET-NOTICES.md', 'ASSET-LICENSES.json', 'scripts/generate-notices.py']},
                    'source_notices': inventory}
        manifest['files'] = {path.relative_to(stage).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                             for path in sorted(stage.rglob('*')) if path.is_file()}
        (stage / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8', newline='\n')
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(stage, output)
    print(f'Generated {len(used)} dependency notices: {output}', flush=True)


if __name__ == '__main__':
    main()
