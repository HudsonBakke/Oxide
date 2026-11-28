"""Triangle-mesh collision queries using world transforms and model-space pivots."""

from __future__ import annotations

import ctypes

from . import _native
from .content import Mesh
from .math import Transform, Vec3


def collides(
    mesh_a: Mesh,
    transform_a: Transform,
    mesh_b: Mesh,
    transform_b: Transform,
) -> bool:
    """Tests intersection of two transformed triangle meshes, including containment, using their model-space pivots."""
    if not isinstance(mesh_a, Mesh):
        raise TypeError("mesh_a must be a Mesh")

    if not isinstance(mesh_b, Mesh):
        raise TypeError("mesh_b must be a Mesh")

    result = ctypes.c_uint8()

    _native.check(
        _native.lib.oxide_collision_collides(
            mesh_a._handle,
            transform_a,
            mesh_b._handle,
            transform_b,
            ctypes.byref(result),
        )
    )

    return result.value != 0


class RayHit(ctypes.Structure):
    """Nearest triangle hit: distance/position are world-space; normal follows transformed
    winding (including reflections), never flipped toward the ray. barycentric contains
    weights for original triangle vertices; triangle_index is the original triangle number.
    This is a plain value with no native resource ownership.
    """
    _fields_ = [("distance", ctypes.c_float), ("position", Vec3), ("normal", Vec3),
                ("barycentric", Vec3), ("triangle_index", ctypes.c_uint32)]


_native.lib.oxide_collision_raycast.argtypes = [
    _native.NativeMeshHandle, Transform, Vec3, Vec3, ctypes.c_float,
    ctypes.POINTER(RayHit), ctypes.POINTER(ctypes.c_uint8)]
_native.lib.oxide_collision_raycast.restype = ctypes.c_int


def raycast(mesh: Mesh, transform: Transform, origin: Vec3, direction: Vec3,
            max_distance: float = float("inf")) -> RayHit | None:
    """Finds the nearest hit on either face, or None. Direction is normalized internally.

    max_distance is inclusive in world units (infinity by default; zero tests the origin).
    Origin/direction/transform must be finite, direction nonzero, and the limit nonnegative.
    Invalid inputs/geometry raise InvalidArgumentError. Pivot and all scales match rendering;
    geometry edits invalidate acceleration automatically. Degenerate/coplanar triangles miss.
    Equal-distance ties choose the lowest original triangle index.
    """
    if not isinstance(mesh, Mesh):
        raise TypeError("mesh must be a Mesh")
    hit, found = RayHit(), ctypes.c_uint8()
    _native.check(_native.lib.oxide_collision_raycast(mesh._handle, transform, origin,
        direction, max_distance, ctypes.byref(hit), ctypes.byref(found)))
    return hit if found.value else None


class _NativeWorldRayHit(ctypes.Structure):
    _fields_ = [("hit", RayHit), ("transform", Transform), ("mesh_id", ctypes.c_uint64),
                ("instance_id", ctypes.c_uint64), ("source_mesh", ctypes.c_uint64)]


class WorldRayHit:
    """Closest drawn instance. mesh is the original Mesh wrapper, transform is its
    drawn placement, instance_id is the optional draw tag (zero if omitted), and
    mesh_id identifies the original asset. hit holds the geometric RayHit details.
    All ownership is automatic, including when a result outlives its draw frame.
    """
    def __init__(self, native, mesh):
        """Constructs a result value from native hit details and its managed mesh owner."""
        self.hit, self.mesh, self.transform = native.hit, mesh, native.transform
        self.mesh_id, self.instance_id = native.mesh_id, native.instance_id

    @property
    def distance(self):
        """Distance from the origin in world units."""
        return self.hit.distance

    @property
    def position(self):
        """World-space intersection position."""
        return self.hit.position

    @property
    def normal(self):
        """Unit geometric normal following transformed winding."""
        return self.hit.normal

    @property
    def barycentric(self):
        """Weights for the original triangle's three vertices."""
        return self.hit.barycentric

    @property
    def triangle_index(self):
        """Original zero-based triangle index."""
        return self.hit.triangle_index


import threading as _threading
_drawn = _threading.local()


def _begin_draw_frame():
    _drawn.previous = getattr(_drawn, "current", {})
    _drawn.current = {}


def _record_drawn_mesh(mesh):
    if not hasattr(_drawn, "current"):
        _drawn.current = {}
    _drawn.current[mesh._handle.value] = mesh


def _clear_drawn_meshes():
    _drawn.current, _drawn.previous = {}, {}


_native.lib.oxide_collision_raycast_world.argtypes = [Vec3, Vec3, ctypes.c_float,
    ctypes.POINTER(_NativeWorldRayHit), ctypes.POINTER(ctypes.c_uint8)]
_native.lib.oxide_collision_raycast_world.restype = ctypes.c_int


def raycast_world(origin: Vec3, direction: Vec3,
                  max_distance: float = float("inf")) -> WorldRayHit | None:
    """Returns the closest instance submitted in the last completed draw frame, or None.

    Call on the game thread. The world is empty before the first draw and after shutdown.
    Uses captured geometry/transforms for all DrawMesh submissions, regardless of cameras
    or transparency; 2D and camera-surface quads are excluded. Ray validation and units
    match raycast(). Use draw_mesh(instance_id=...) to distinguish shared-mesh objects.
    """
    hit, found = _NativeWorldRayHit(), ctypes.c_uint8()
    _native.check(_native.lib.oxide_collision_raycast_world(origin,direction,max_distance,
        ctypes.byref(hit),ctypes.byref(found)))
    if not found.value:
        return None
    mesh = getattr(_drawn, "current", {}).get(hit.source_mesh)
    if mesh is None:
        mesh = getattr(_drawn, "previous", {}).get(hit.source_mesh)
    if mesh is None:
        raise RuntimeError("drawn mesh owner is unavailable outside its game session")
    return WorldRayHit(hit,mesh)
