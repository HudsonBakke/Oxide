"""Native ray queries: result layout, finite segments, edits, and diagnostics."""
import ctypes
import math
import unittest
from unittest.mock import patch, Mock
from oxide.collision import (_NativeWorldRayHit, _begin_draw_frame, _record_drawn_mesh, _clear_drawn_meshes)
from oxide import raycast_world, _native
from oxide import Mesh, Vertex, Vec2, Vec3, Transform, RayHit, raycast, InvalidArgumentError

class RaycastTests(unittest.TestCase):
    def test_world_layout_empty_validation_and_original_mesh_identity(self):
        self.assertEqual(ctypes.sizeof(_NativeWorldRayHit),112)
        self.assertIsNone(raycast_world(Vec3(),Vec3(0,0,1)))
        with self.assertRaises(InvalidArgumentError): raycast_world(Vec3(),Vec3())
        mesh=Mesh([],[])
        _begin_draw_frame()
        _record_drawn_mesh(mesh)
        def world_query(origin,direction,limit,hit,found):
            value=ctypes.cast(hit,ctypes.POINTER(_NativeWorldRayHit)).contents
            value.source_mesh=mesh._handle.value
            value.instance_id=73
            value.hit.distance=2.5
            ctypes.cast(found,ctypes.POINTER(ctypes.c_uint8)).contents.value=1
            return 0
        try:
            # Real native empty/error calls above; injected result checks marshaling
            # and source identity across the previous/current managed frame boundary.
            _begin_draw_frame()
            with patch.object(_native.lib,'oxide_collision_raycast_world',side_effect=world_query):
                hit=raycast_world(Vec3(),Vec3(0,0,1))
            self.assertIs(hit.mesh,mesh)
            self.assertEqual(hit.instance_id,73)
            self.assertEqual(hit.distance,2.5)
            _clear_drawn_meshes()
            self.assertIs(hit.mesh,mesh)
        finally:
            _clear_drawn_meshes()

    def test_demo_update_and_draw_keep_shared_mesh_instance_tags(self):
        import importlib.util
        from pathlib import Path
        from oxide import GameTime, Rect
        path=Path(__file__).resolve().parents[1]/'examples/python/raycasting.py'
        spec=importlib.util.spec_from_file_location('raycast_demo',path)
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        demo=module.Raycasting()
        demo.update(GameTime(1/60,1/60))
        graphics=Mock(full_rect=Rect(0,0,900,600))
        demo.draw(graphics)
        calls=graphics.draw_mesh.call_args_list
        self.assertEqual([call.kwargs['instance_id'] for call in calls],[1,2])
        self.assertIs(calls[0].args[0],calls[1].args[0])

    def test_layout_hits_misses_and_edits(self):
        self.assertEqual(ctypes.sizeof(RayHit),44)
        mesh=Mesh([Vertex(Vec3(-1,-1,0),Vec3(0,0,1),Vec2()),
                   Vertex(Vec3(1,-1,0),Vec3(0,0,1),Vec2()),
                   Vertex(Vec3(0,1,0),Vec3(0,0,1),Vec2())],[0,1,2])
        mesh.pivot=Vec3()
        transform=Transform()
        hit=raycast(mesh,transform,Vec3(0,0,2),Vec3(0,0,-20))
        self.assertIsInstance(hit,RayHit)
        self.assertAlmostEqual(hit.distance,2)
        self.assertAlmostEqual(hit.normal.z,1)
        self.assertEqual(hit.triangle_index,0)
        self.assertAlmostEqual(hit.barycentric.z,0.5)
        self.assertIsNone(raycast(mesh,transform,Vec3(0,0,2),Vec3(0,0,-1),1.99))
        self.assertIsNotNone(raycast(mesh,transform,Vec3(0,0,2),Vec3(0,0,-1),2))
        vertices=mesh.get_vertices()
        for vertex in vertices: vertex.position=vertex.position+Vec3(0,0,-1)
        mesh.set_vertices(vertices)
        self.assertAlmostEqual(raycast(mesh,transform,Vec3(0,0,2),Vec3(0,0,-1)).distance,3)
        for direction,limit in [(Vec3(),1),(Vec3(0,0,-1),-1),(Vec3(0,0,-1),math.nan)]:
            with self.assertRaises(InvalidArgumentError): raycast(mesh,transform,Vec3(),direction,limit)
        with self.assertRaises(TypeError): raycast(None,transform,Vec3(),Vec3(0,0,-1))

if __name__=='__main__': unittest.main()
