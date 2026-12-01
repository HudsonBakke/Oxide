"""Test release input integrity and native dependency rejection without Windows."""
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('oxide_packaging', Path(__file__).resolve().parents[1] / 'scripts/build-packages.py')
packaging = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packaging)


class PackagingChecks(unittest.TestCase):
    def test_stale_inputs_and_modified_notices_are_rejected(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            notices = root / 'notices'
            notices.mkdir()
            (root / 'input').write_bytes(b'current source')
            (notices / 'LICENSE').write_bytes(b'original terms')
            data = {'inputs': {'input': packaging.sha256(root / 'input')},
                    'files': {'LICENSE': packaging.sha256(notices / 'LICENSE')}}
            (notices / 'manifest.json').write_text(json.dumps(data))
            packaging.validate_notices(root, notices)
            (root / 'input').write_bytes(b'changed source')
            with self.assertRaisesRegex(ValueError, 'Stale license'):
                packaging.validate_notices(root, notices)
            (root / 'input').write_bytes(b'current source')
            (notices / 'LICENSE').write_bytes(b'changed terms')
            with self.assertRaisesRegex(ValueError, 'notice file'):
                packaging.validate_notices(root, notices)

    def test_native_dependency_guard_reads_real_pe_layout(self):
        def binary(name):
            data = bytearray(0x600)
            data[:2] = b'MZ'
            struct.pack_into('<I', data, 0x3c, 0x80)
            data[0x80:0x84] = b'PE\0\0'
            struct.pack_into('<HH', data, 0x84, 0x8664, 1)
            struct.pack_into('<H', data, 0x94, 240)
            struct.pack_into('<H', data, 0x98, 0x20b)
            struct.pack_into('<II', data, 0x98 + 112 + 8, 0x1000, 40)
            struct.pack_into('<IIII', data, 0x188 + 8, 0x400, 0x1000, 0x400, 0x200)
            struct.pack_into('<IIIII', data, 0x200, 0x1050, 0, 0, 0x1040, 0x1050)
            encoded = name.encode() + b'\0'
            data[0x240:0x240 + len(encoded)] = encoded
            return data
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / 'oxide.dll'
            path.write_bytes(binary('KERNEL32.dll'))
            self.assertEqual(packaging.pe_imports(path), ['kernel32.dll'])
            for name in ['VCRUNTIME140.dll', 'MSVCP140.dll', 'dxcompiler.dll', 'dxil.dll', 'ucrtbased.dll']:
                path.write_bytes(binary(name))
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'Undeployed'):
                    packaging.pe_imports(path)
            data = binary('KERNEL32.dll')
            struct.pack_into('<H', data, 0x84, 0x14c)
            path.write_bytes(data)
            with self.assertRaisesRegex(ValueError, 'x64'):
                packaging.pe_imports(path)


if __name__ == '__main__':
    unittest.main()
