"""Verify prerelease mapping, drift guards, and preservation of dependency notices."""
import importlib.util
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import tomllib
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


versioning = load('oxide_versioning', 'scripts/version.py')
notices = load('oxide_notices', 'scripts/generate-notices.py')
metadata = load('oxide_release_metadata', 'tests/check_release_metadata.py')


class VersionChecks(unittest.TestCase):
    def test_tag_matches_canonical_semver(self):
        metadata.check_tag('1.2.3-rc.2', 'refs/tags/v1.2.3-rc.2')
        metadata.check_tag('1.2.3', 'refs/heads/master')
        with self.assertRaises(ValueError):
            metadata.check_tag('1.2.3', 'refs/tags/v1.2.4')

    def test_changed_or_added_assets_require_provenance_review(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            (root / 'assets').mkdir()
            (root / 'assets/example.bin').write_bytes(b'original')
            digest = hashlib.sha1(b'blob 8\0original').hexdigest()
            (root / 'ASSET-LICENSES.json').write_text(json.dumps({
                'license': 'MIT', 'author': 'Hudson Bakke',
                'files': [{'path': 'assets/example.bin', 'git_blob_sha1': digest}]}))
            metadata.check_assets(root)
            (root / 'assets/added.bin').write_bytes(b'import')
            with self.assertRaises(ValueError):
                metadata.check_assets(root)
            (root / 'assets/added.bin').unlink()
            (root / 'assets/example.bin').write_bytes(b'changed')
            with self.assertRaises(ValueError):
                metadata.check_assets(root)

    def test_prereleases_map_to_python_and_invalid_versions_are_rejected(self):
        for stage, python in [('alpha', 'a'), ('beta', 'b'), ('rc', 'rc')]:
            self.assertEqual(versioning.versions(f'1.2.3-{stage}.4'), (f'1.2.3-{stage}.4', f'1.2.3{python}4'))
        for value in ['01.2.3', '1.02.3', '1.2', 'v1.2.3', '1.2.3-rc.01', '1.2.3-preview.1', '1.2.3+local']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                versioning.versions(value)

    def test_sync_updates_only_engine_lock_entry_and_check_does_not_write(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            names = ['VERSION', 'Cargo.toml', 'Cargo.lock', 'LICENSE', 'include/oxide.h',
                     'bindings/csharp/Oxide.NET/Oxide.NET.csproj', 'bindings/python/pyproject.toml',
                     'bindings/python/oxide/_version.py', 'bindings/python/LICENSE']
            for name in names:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)
            original = (root / 'Cargo.lock').read_text()
            self.assertTrue(versioning.sync(root, '1.2.3-rc.2', check=True))
            self.assertEqual((root / 'Cargo.lock').read_text(), original)
            versioning.sync(root, '1.2.3-rc.2')
            self.assertFalse(versioning.sync(root, '1.2.3-rc.2', check=True))
            locked = tomllib.loads((root / 'Cargo.lock').read_text())['package']
            before = tomllib.loads(original)['package']
            self.assertEqual([p for p in locked if p['name'] != 'oxide'], [p for p in before if p['name'] != 'oxide'])
            self.assertEqual(next(p['version'] for p in locked if p['name'] == 'oxide'), '1.2.3-rc.2')
            self.assertEqual(tomllib.loads((root / 'bindings/python/pyproject.toml').read_text())['project']['version'], '1.2.3rc2')
            self.assertEqual(ET.parse(root / 'bindings/csharp/Oxide.NET/Oxide.NET.csproj').findtext('.//Version'), '1.2.3-rc.2')
            header = (root / 'include/oxide.h').read_text()
            self.assertIn('#define OXIDE_VERSION "1.2.3-rc.2"', header)
            self.assertIn('#define OXIDE_ABI_VERSION 1u', header)
            (root / 'bindings/python/LICENSE').write_text('drift')
            self.assertIn('bindings/python/LICENSE', versioning.sync(root, '1.2.3-rc.2', check=True))


class NoticeChecks(unittest.TestCase):
    def test_standard_library_notices_come_from_the_selected_toolchain(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            source = root / 'toolchain/share/doc/rust'
            source.mkdir(parents=True)
            for name in ['COPYRIGHT-library.html', 'LICENSE-MIT', 'LICENSE-APACHE']:
                (source / name).write_text('Exact toolchain: ' + name)
            notices.copy_standard_library_notices(root / 'toolchain', root / 'bundle')
            self.assertEqual((root / 'bundle/COPYRIGHT-library.html').read_bytes(),
                             (source / 'COPYRIGHT-library.html').read_bytes())
            # New REUSE-based distributions move license texts into licenses/.
            (source / 'licenses').mkdir()
            (source / 'LICENSE-MIT').rename(source / 'licenses/MIT.txt')
            (source / 'LICENSE-APACHE').rename(source / 'licenses/Apache-2.0.txt')
            notices.copy_standard_library_notices(root / 'toolchain', root / 'reuse-bundle')
            self.assertEqual((root / 'reuse-bundle/LICENSE-MIT').read_bytes(),
                             (source / 'licenses/MIT.txt').read_bytes())
            (source / 'COPYRIGHT-library.html').unlink()
            with self.assertRaises(ValueError):
                notices.copy_standard_library_notices(root / 'toolchain', root / 'missing-bundle')

    def test_full_license_text_and_package_attribution_are_preserved(self):
        data = {'licenses': [{'name': 'License name', 'text': 'Original copyright and full terms',
                             'used_by': [{'crate': {'name': 'demo', 'version': '1.0.0'}}]}]}
        text, used = notices.render(data)
        self.assertIn('Original copyright and full terms', text)
        self.assertIn('demo 1.0.0', text)
        self.assertEqual(used, {('demo', '1.0.0')})
        for value in [{}, {'licenses': [{'name': 'missing', 'text': '', 'used_by': []}]}]:
            with self.assertRaises(ValueError):
                notices.render(value)

    def test_nested_native_notice_and_explicit_license_file_are_preserved(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            (root / 'native').mkdir()
            (root / 'LICENSES').mkdir()
            (root / 'LICENSES/Extra.txt').write_text('Additional REUSE license text')
            (root / 'native/NOTICE.txt').write_text('Bundled native copyright')
            (root / 'terms.txt').write_text('Declared license text')
            legacy = b'Original copyright \x93quotation\x94'
            (root / 'native/LICENSE-legacy').write_bytes(legacy)
            metadata = {'packages': [{'name': 'demo', 'version': '1.0.0',
                                     'manifest_path': str(root / 'Cargo.toml'), 'license_file': 'terms.txt'}]}
            # Keep the output outside the source tree so it cannot be rescanned.
            output = root.parent / (root.name + '-notices')
            self.addCleanup(shutil.rmtree, output, True)
            text, inventory = notices.supplemental_notices(metadata, {('demo', '1.0.0')}, output)
            self.assertIn('Bundled native copyright', text)
            self.assertIn('Declared license text', text)
            self.assertEqual({value['path'] for value in inventory},
                             {'native/NOTICE.txt', 'native/LICENSE-legacy', 'LICENSES/Extra.txt', 'terms.txt'})
            self.assertIn('Additional REUSE license text', text)
            self.assertIn('Original copyright \u201cquotation\u201d', text)
            self.assertEqual((output / 'demo-1.0.0/native/LICENSE-legacy').read_bytes(), legacy)
            self.assertEqual(next(value['encoding'] for value in inventory if value['path'] == 'native/LICENSE-legacy'), 'windows-1252')
            self.assertTrue(all(len(value['sha256']) == 64 for value in inventory))
            with self.assertRaises(ValueError):
                notices.supplemental_notices(metadata, {('absent', '1.0.0')})


if __name__ == '__main__':
    unittest.main()
