"""Check native layouts/exports against every Python wire declaration and the C baseline."""
import ctypes
import importlib
import json
from pathlib import Path
import re
import unittest
from unittest.mock import Mock
from oxide import _native
from oxide._abi import ensure_compatible, validate_version

ROOT=Path(__file__).resolve().parents[1]

class TypeInfo(ctypes.Structure):
    _fields_=[('size',ctypes.c_uint32),('alignment',ctypes.c_uint32),('field_count',ctypes.c_uint32),('offsets',ctypes.c_uint32*16)]

class AbiTests(unittest.TestCase):
    def test_wire_layouts(self):
        query=_native.lib.oxide_abi_type_info
        query.argtypes=[ctypes.c_uint32,ctypes.POINTER(TypeInfo)]
        query.restype=ctypes.c_int
        for entry in json.loads((ROOT/'tests/abi_contract.json').read_text()):
            with self.subTest(name=entry['name']):
                wire=TypeInfo
                if entry['python'] is not None:
                    module,name=entry['python'].split('.')
                    wire=getattr(importlib.import_module('oxide.'+module),name)
                value=TypeInfo()
                self.assertEqual(query(entry['id'],ctypes.byref(value)),0)
                self.assertEqual((ctypes.sizeof(wire),ctypes.alignment(wire)),(entry['size'],entry['alignment']))
                self.assertEqual((value.size,value.alignment),(entry['size'],entry['alignment']))
                offsets=[getattr(wire,field).offset for field in entry['py_fields']]
                self.assertEqual(offsets,entry['offsets'])
                self.assertEqual(list(value.offsets)[:value.field_count],offsets)
        from oxide._native import NativeKeyboardState
        self.assertEqual(NativeKeyboardState.current1.offset,8)
        self.assertEqual(NativeKeyboardState.previous1.offset,24)
        value=TypeInfo();value.size=123
        self.assertEqual(query(999,ctypes.byref(value)),1)
        self.assertEqual(value.size,123)
        self.assertEqual(query(1,None),1)

    def test_header_exports_and_ctypes_declarations(self):
        header=re.sub(r'/\*.*?\*/','',(ROOT/'include/oxide.h').read_text(),flags=re.S)
        exports={name:args for name,args in re.findall(r'\b(oxide_\w+)\s*\((.*?)\)\s*;',header,re.S)}
        for name in exports: self.assertTrue(callable(getattr(_native.lib,name)),name)
        # Only declarations configured by the binding are required to have ctypes
        # prototypes; the header deliberately includes low-level tooling functions.
        for name,function in list(vars(_native.lib).items()):
            if name not in exports or not isinstance(function,ctypes._CFuncPtr) or function.argtypes is None: continue
            args=exports[name].strip()
            count=0 if args in ('','void') else len(args.split(','))
            self.assertEqual(len(function.argtypes),count,name)

    def test_nonfinite_light_controls(self):
        from oxide import PointLight, DirectionalLight, SpotLight, Vec3, Color, Angle
        for value in (float('nan'),float('inf'),float('-inf')):
            with self.assertRaises(ValueError): PointLight(Vec3(),Color.WHITE,value)
            with self.assertRaises(ValueError): DirectionalLight(Vec3(value,0,-1),Color.WHITE,1)
            with self.assertRaises(ValueError): SpotLight(Vec3(),Vec3(0,0,-1),Angle.from_radians(value),Color.WHITE,1)
            light=PointLight(Vec3(),Color.WHITE,1)
            with self.assertRaises(ValueError): light.intensity=value
            self.assertEqual(light.intensity,1)

    def test_enum_values(self):
        for entry in json.loads((ROOT/'tests/abi_enums.json').read_text()):
            module,name=entry['python'].split('.')
            kind=getattr(importlib.import_module('oxide.'+module),name)
            self.assertEqual({(item.name.removeprefix('KEY_') if item.name.startswith('KEY_') and item.name[4:].isdigit() else item.name):item.value for item in kind},entry['values'])

    def test_bootstrap_rejects_old_or_mismatched_libraries(self):
        validate_version(1)
        with self.assertRaisesRegex(RuntimeError,'ABI mismatch'): validate_version(999)
        class OldLibrary: pass
        with self.assertRaisesRegex(RuntimeError,'predates'): ensure_compatible(OldLibrary())
        lib=Mock();lib.oxide_abi_version.return_value=999
        with self.assertRaisesRegex(RuntimeError,'ABI mismatch'): ensure_compatible(lib)

if __name__=='__main__': unittest.main()
