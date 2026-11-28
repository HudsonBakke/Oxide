use super::*;
#[test]
fn release_preserves_pending_diagnostics_but_reports_its_own_failure() {
    set_last_error("original draw failure");
    let pointer=oxide_last_error_message();
    assert_eq!(ffi_release_boundary(|| OxideStatus::Ok),OxideStatus::Ok);
    assert_eq!(oxide_last_error_message(),pointer);
    assert_eq!(unsafe {std::ffi::CStr::from_ptr(pointer)}.to_str().unwrap(),"original draw failure");
    assert_eq!(ffi_release_boundary(|| {set_last_error("invalid resource");OxideStatus::InvalidArgument}),OxideStatus::InvalidArgument);
    assert_eq!(unsafe {std::ffi::CStr::from_ptr(oxide_last_error_message())}.to_str().unwrap(),"invalid resource");
    clear_last_error();assert_eq!(ffi_release_boundary(|| OxideStatus::Ok),OxideStatus::Ok);
    assert!(oxide_last_error_message().is_null());
    let mut texture=crate::ffi::OxideTextureHandle(0);
    assert_eq!(crate::ffi::resources::oxide_texture_solid(crate::graphics::Color::WHITE,&mut texture),OxideStatus::Ok);
    let mut width=0;
    assert_eq!(crate::ffi::resources::oxide_texture_width(crate::ffi::OxideTextureHandle(0),&mut width),OxideStatus::InvalidArgument);
    let pending=oxide_last_error_message();
    assert_eq!(crate::ffi::resources::oxide_texture_destroy(texture),OxideStatus::Ok);
    assert_eq!(oxide_last_error_message(),pending);
}

#[test]
fn allocation_estimates_validate_handles_and_track_texture_storage() {
    use crate::ffi::{resources::*, OxideTextureHandle, OxideMaterialHandle};
    let mut small = OxideTextureHandle(0);
    let mut large = OxideTextureHandle(0);
    assert_eq!(oxide_texture_solid(crate::graphics::Color::WHITE, &mut small), OxideStatus::Ok);
    let pixels = vec![255u8; 64 * 64 * 4];
    assert_eq!(oxide_texture_create_rgba(64, 64, pixels.as_ptr(), pixels.len(), &mut large), OxideStatus::Ok);
    let (mut small_bytes, mut large_bytes) = (0, 0);
    assert_eq!(oxide_texture_memory_usage(small, &mut small_bytes), OxideStatus::Ok);
    assert_eq!(oxide_texture_memory_usage(large, &mut large_bytes), OxideStatus::Ok);
    assert!(large_bytes >= small_bytes + 64 * 64 * 4 - 4);
    assert_eq!(oxide_texture_memory_usage(large, std::ptr::null_mut()), OxideStatus::InvalidArgument);
    assert_eq!(oxide_texture_destroy(large), OxideStatus::Ok);
    assert_eq!(oxide_texture_memory_usage(large, &mut large_bytes), OxideStatus::InvalidArgument);
    assert_eq!(oxide_texture_destroy(small), OxideStatus::Ok);
    let mut material = OxideMaterialHandle(0);
    assert_eq!(oxide_material_solid(crate::graphics::Color::WHITE, &mut material), OxideStatus::Ok);
    assert_eq!(oxide_material_memory_usage(material, &mut small_bytes), OxideStatus::Ok);
    assert!(small_bytes > 0);
    assert_eq!(oxide_material_destroy(material), OxideStatus::Ok);
}

#[test]
fn raycast_abi_validates_outputs_handles_and_clears_misses() {
    use crate::{collision::RayHit, ffi::{collision::oxide_collision_raycast, resources::*}, math::{Transform, Vec3}};
    let mesh = crate::graphics::Mesh::new(vec![],vec![]);
    let handle = insert_mesh(mesh);
    let mut hit = RayHit { distance: 42.0, ..Default::default() };
    let mut found = 99;
    let mut transform = Transform::new();
    // Empty mesh has an origin pivot and no intersections.
    transform.set_position(Vec3::default());
    let direction = Vec3::new(0.0,0.0,1.0);
    assert_eq!(oxide_collision_raycast(handle,transform,Vec3::default(),direction,10.0,std::ptr::null_mut(),&mut found),OxideStatus::InvalidArgument);
    assert_eq!(found,99);
    assert_eq!(oxide_collision_raycast(handle,transform,Vec3::default(),direction,10.0,&mut hit,&mut found),OxideStatus::Ok);
    assert_eq!(found,0); assert_eq!(hit,RayHit::default());
    assert_eq!(oxide_mesh_destroy(handle),OxideStatus::Ok);
    found = 77;
    assert_eq!(oxide_collision_raycast(handle,transform,Vec3::default(),direction,10.0,&mut hit,&mut found),OxideStatus::InvalidArgument);
    assert_eq!(found,77);
}

#[test]
fn world_raycast_abi_empty_errors_and_layout() {
    use crate::ffi::collision::{NativeWorldRayHit, oxide_collision_raycast_world};
    use crate::math::Vec3;
    crate::collision::world::clear();
    assert_eq!(std::mem::size_of::<NativeWorldRayHit>(),112);
    let mut hit=NativeWorldRayHit::default(); let mut found=88;
    assert_eq!(oxide_collision_raycast_world(Vec3::default(),Vec3::new(0.0,0.0,1.0),10.0,&mut hit,&mut found),OxideStatus::Ok);
    assert_eq!(found,0);
    found=88;
    assert_eq!(oxide_collision_raycast_world(Vec3::default(),Vec3::default(),10.0,&mut hit,&mut found),OxideStatus::InvalidArgument);
    assert_eq!(found,88);
}
