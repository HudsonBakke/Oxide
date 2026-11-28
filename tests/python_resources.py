"""Automatic ownership, private release fault injection, and stale-handle rejection."""
import ctypes
import gc
import unittest
import weakref
from oxide import Camera, Color, ContentManager, Material, Mesh, Texture, Vec3
from oxide import _native


class ResourceTests(unittest.TestCase):
    def test_private_release_fault_injection_and_public_api(self):
        for resource, read in [(Texture.solid(Color.WHITE), lambda x:x.width),
                               (Material.solid(Color.WHITE), lambda x:x.roughness),
                               (Camera(), lambda x:x.position),
                               (ContentManager(), lambda x:x.cache_directory)]:
            with self.subTest(kind=type(resource).__name__):
                read(resource)
                resource._close(); resource._close()
                with self.assertRaises(RuntimeError): read(resource)
                self.assertFalse(hasattr(resource, 'close'))
                self.assertFalse(hasattr(resource, '__enter__'))
    def test_loaded_assets_and_texture_aliases_have_independent_ownership(self):
        content = ContentManager()
        mesh=content.load(Mesh,'assets/blender_cube.glb')
        del content
        gc.collect()
        self.assertGreater(mesh.vertex_count,0)
        mesh._close()
        with self.assertRaises(RuntimeError): _=mesh.vertex_count
        texture=Texture.solid(Color.WHITE)
        material=Material(texture)
        texture._close()
        alias=material.base_texture
        self.assertEqual(alias.width,1)
        material._close()
        self.assertEqual(alias.height,1)
        alias._close()

    def test_automatic_locals_and_cycles_release_without_cleanup_calls(self):
        for factory in (Camera, ContentManager, lambda: Texture.solid(Color.WHITE), lambda: Material.solid(Color.WHITE)):
            resource=factory()
            finalizer=resource._finalizer
            owner=weakref.ref(resource)
            resource.cycle=resource
            del resource
            gc.collect()
            self.assertIsNone(owner())
            self.assertFalse(finalizer.alive)

    def test_native_handle_is_invalid_after_close_and_finalizers_still_release(self):
        for _ in range(128):
            texture=Texture.solid(Color.WHITE)
            handle=texture._handle
            finalizer=texture._finalizer
            texture._close()
            self.assertFalse(finalizer.alive)
            width=ctypes.c_uint32()
            self.assertEqual(_native.lib.oxide_texture_width(handle,ctypes.byref(width)),1)
        texture=Texture.solid(Color.WHITE)
        handle=texture._handle
        owner=weakref.ref(texture)
        del texture
        gc.collect()
        self.assertIsNone(owner())
        width=ctypes.c_uint32()
        self.assertEqual(_native.lib.oxide_texture_width(handle,ctypes.byref(width)),1)


if __name__=='__main__': unittest.main()
