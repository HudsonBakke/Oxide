"""Explicit cleanup, independent ownership, stale handles, and finalizer fallback."""
import ctypes
import gc
import unittest
import weakref
from oxide import Camera, Color, ContentManager, Material, Mesh, Texture, Vec3
from oxide import _native


class ResourceTests(unittest.TestCase):
    def test_explicit_close_contexts_and_disposed_access(self):
        for resource, read in [(Texture.solid(Color.WHITE), lambda x:x.width),
                               (Material.solid(Color.WHITE), lambda x:x.roughness),
                               (Camera(), lambda x:x.position),
                               (ContentManager(), lambda x:x.cache_directory)]:
            with self.subTest(kind=type(resource).__name__):
                read(resource)
                resource.close(); resource.close()
                with self.assertRaises(RuntimeError): read(resource)
                with self.assertRaises(RuntimeError): resource.__enter__()
        resource=Texture.solid(Color.WHITE)
        with self.assertRaisesRegex(ValueError,'body'):
            with resource:
                raise ValueError('body')
        with self.assertRaises(RuntimeError): _=resource.width

    def test_loaded_assets_and_texture_aliases_have_independent_ownership(self):
        with ContentManager() as content:
            mesh=content.load(Mesh,'assets/blender_cube.glb')
        self.assertGreater(mesh.vertex_count,0)
        mesh.close()
        with self.assertRaises(RuntimeError): _=mesh.vertex_count
        texture=Texture.solid(Color.WHITE)
        material=Material(texture)
        texture.close()
        alias=material.base_texture
        self.assertEqual(alias.width,1)
        material.close()
        self.assertEqual(alias.height,1)
        alias.close()

    def test_native_handle_is_invalid_after_close_and_finalizers_still_release(self):
        for _ in range(128):
            texture=Texture.solid(Color.WHITE)
            handle=texture._handle
            finalizer=texture._finalizer
            texture.close()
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
