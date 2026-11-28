use crate::{collision::collides, math::Transform};

use super::{
    OxideMeshHandle, OxideStatus,
    error::{ffi_boundary, set_last_error},
    resources::with_two_meshes,
};

#[unsafe(no_mangle)]
pub extern "C" fn oxide_collision_collides(
    mesh_a: OxideMeshHandle,
    transform_a: Transform,

    mesh_b: OxideMeshHandle,
    transform_b: Transform,

    result: *mut u8,
) -> OxideStatus {
    ffi_boundary(|| {
        if result.is_null() {
            set_last_error("result pointer cannot be null");

            return OxideStatus::InvalidArgument;
        }

        let Some(collision) = with_two_meshes(mesh_a, mesh_b, |mesh_a, mesh_b| {
            collides(mesh_a, &transform_a, mesh_b, &transform_b)
        }) else {
            set_last_error("mesh handle is invalid");

            return OxideStatus::InvalidArgument;
        };

        unsafe {
            *result = if collision { 1 } else { 0 };
        }

        OxideStatus::Ok
    })
}

#[unsafe(no_mangle)]
pub extern "C" fn oxide_collision_raycast(
    mesh: OxideMeshHandle,
    transform: Transform,
    origin: crate::math::Vec3,
    direction: crate::math::Vec3,
    max_distance: f32,
    hit: *mut crate::collision::RayHit,
    found: *mut u8,
) -> OxideStatus {
    ffi_boundary(|| {
        if hit.is_null() || found.is_null() {
            set_last_error("hit and found pointers cannot be null");
            return OxideStatus::InvalidArgument;
        }
        let Some(result) = super::resources::with_mesh(mesh, |mesh| {
            crate::collision::raycast(mesh, &transform, origin, direction, max_distance)
        }) else {
            set_last_error("mesh handle is invalid");
            return OxideStatus::InvalidArgument;
        };
        match result {
            Ok(result) => {
                unsafe { *found = u8::from(result.is_some()); *hit = result.unwrap_or_default(); }
                OxideStatus::Ok
            }
            Err(error) => {
                set_last_error(error.to_string());
                OxideStatus::InvalidArgument
            }
        }
    })
}

#[repr(C)]
#[derive(Default, Clone, Copy)]
pub struct NativeWorldRayHit {
    pub hit: crate::collision::RayHit,
    pub transform: Transform,
    pub mesh_id: u64,
    pub instance_id: u64,
    pub source_mesh: u64,
}

#[unsafe(no_mangle)]
pub extern "C" fn oxide_collision_raycast_world(
    origin: crate::math::Vec3, direction: crate::math::Vec3, max_distance: f32,
    hit: *mut NativeWorldRayHit, found: *mut u8,
) -> OxideStatus {
    ffi_boundary(|| {
        if hit.is_null() || found.is_null() {
            set_last_error("hit and found pointers cannot be null");
            return OxideStatus::InvalidArgument;
        }
        match crate::collision::raycast_world(origin,direction,max_distance) {
            Ok(result) => {
                let value = result.map(|r| NativeWorldRayHit {hit:r.hit, transform:r.transform,
                    mesh_id:r.mesh_id, instance_id:r.instance_id, source_mesh:r.source_handle});
                unsafe { *found = u8::from(value.is_some()); *hit = value.unwrap_or_default(); }
                OxideStatus::Ok
            }
            Err(error) => { set_last_error(error.to_string()); OxideStatus::InvalidArgument }
        }
    })
}
