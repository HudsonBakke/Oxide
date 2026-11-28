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
