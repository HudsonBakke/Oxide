"""Native ray queries: result layout, finite segments, edits, and diagnostics."""
import ctypes
import math
import unittest
from oxide import Mesh, Vertex, Vec2, Vec3, Transform, RayHit, raycast, InvalidArgumentError

class RaycastTests(unittest.TestCase):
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
