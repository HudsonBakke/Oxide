"""Guard version/license drift and the provenance of distributable sample assets."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def check_assets(root):
    inventory = json.loads((root / 'ASSET-LICENSES.json').read_text())
    if inventory['license'] != 'MIT' or inventory['author'] != 'Hudson Bakke':
        raise ValueError('Changed asset provenance requires explicit review')
    expected = {entry['path']: entry['git_blob_sha1'] for entry in inventory['files']}
    actual = {path.relative_to(root).as_posix(): path for path in (root / 'assets').rglob('*') if path.is_file()}
    if expected.keys() != actual.keys():
        raise ValueError('Update asset provenance for added/removed assets: ' + str(expected.keys() ^ actual.keys()))
    for name, path in actual.items():
        data = path.read_bytes()
        digest = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        if digest != expected[name]:
            raise ValueError(f'Asset changed; review ownership/license and update ASSET-LICENSES.json: {name}')


def check_tag(version, reference):
    if reference.startswith('refs/tags/') and reference != 'refs/tags/v' + version:
        raise ValueError('Release tags must match VERSION exactly: v' + version)


def main():
    subprocess.run([sys.executable, str(ROOT / 'scripts/version.py'), '--check'], check=True)
    cargo = tomllib.loads((ROOT / 'Cargo.toml').read_text())['package']
    python = tomllib.loads((ROOT / 'bindings/python/pyproject.toml').read_text())['project']
    managed = ET.parse(ROOT / 'bindings/csharp/Oxide.NET/Oxide.NET.csproj').getroot()
    if (cargo.get('license'), python.get('license'), managed.findtext('.//PackageLicenseExpression')) != ('MIT', 'MIT', 'MIT'):
        raise ValueError('Every binding/package must declare the approved MIT license')
    if python.get('dependencies') or python.get('optional-dependencies') or managed.findall('.//PackageReference'):
        raise ValueError('New PyPI/NuGet dependencies require extending the notice inventory before distribution')
    license = (ROOT / 'LICENSE').read_text()
    if 'MIT License' not in license or 'Hudson Bakke' not in license or 'Permission is hereby granted' not in license:
        raise ValueError('Root MIT license is missing or incomplete')
    check_assets(ROOT)
    check_tag(cargo['version'], os.environ.get('GITHUB_REF', ''))
    print('Release metadata OK: synchronized versions, MIT declarations, asset provenance and release tag')


if __name__ == '__main__':
    main()
