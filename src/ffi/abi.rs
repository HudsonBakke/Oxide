use std::mem::{align_of, offset_of, size_of};
use super::{OxideStatus, error::{ffi_boundary, set_last_error}};

// This is the native binding contract revision, independent of package SemVer.
// Change it when published function, layout, enum, or calling contracts change.
pub(crate) const ABI_VERSION: u32 = 1;

#[repr(C)]
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub struct OxideAbiTypeInfo {
    pub size: u32,
    pub alignment: u32,
    pub field_count: u32,
    pub field_offsets: [u32; 16],
}

fn info<T>(offsets: &[u32]) -> OxideAbiTypeInfo {
    let mut value = OxideAbiTypeInfo { size: size_of::<T>() as u32,
        alignment: align_of::<T>() as u32, field_count: offsets.len() as u32,
        field_offsets: [0;16] };
    value.field_offsets[..offsets.len()].copy_from_slice(offsets);
    value
}

// Pure bootstrap call: safe before any by-value struct calls and preserves diagnostics.
#[unsafe(no_mangle)]
pub extern "C" fn oxide_abi_version() -> u32 { ABI_VERSION }

#[unsafe(no_mangle)]
pub extern "C" fn oxide_abi_type_info(type_id: u32, result: *mut OxideAbiTypeInfo) -> OxideStatus {
    ffi_boundary(|| {
        if result.is_null() {
            set_last_error("ABI type output pointer cannot be null");
            return OxideStatus::InvalidArgument;
        }
        let value = match type_id {
            1 => info::<crate::math::Angle>(crate::math::Angle::ABI_FIELD_OFFSETS),
            2 => info::<crate::math::Vec2>(&[offset_of!(crate::math::Vec2, x) as u32, offset_of!(crate::math::Vec2, y) as u32]),
            3 => info::<crate::math::Vec3>(&[offset_of!(crate::math::Vec3, x) as u32, offset_of!(crate::math::Vec3, y) as u32, offset_of!(crate::math::Vec3, z) as u32]),
            4 => info::<crate::math::Vec4>(&[offset_of!(crate::math::Vec4, x) as u32, offset_of!(crate::math::Vec4, y) as u32, offset_of!(crate::math::Vec4, z) as u32, offset_of!(crate::math::Vec4, w) as u32]),
            5 => info::<crate::math::Quaternion>(&[offset_of!(crate::math::Quaternion, x) as u32, offset_of!(crate::math::Quaternion, y) as u32, offset_of!(crate::math::Quaternion, z) as u32, offset_of!(crate::math::Quaternion, w) as u32]),
            6 => info::<crate::math::Rect>(&[offset_of!(crate::math::Rect, x) as u32, offset_of!(crate::math::Rect, y) as u32, offset_of!(crate::math::Rect, width) as u32, offset_of!(crate::math::Rect, height) as u32]),
            7 => info::<crate::math::Transform>(crate::math::Transform::ABI_FIELD_OFFSETS),
            8 => info::<crate::math::Rect3D>(crate::math::Rect3D::ABI_FIELD_OFFSETS),
            9 => info::<crate::graphics::Color>(&[offset_of!(crate::graphics::Color, r) as u32, offset_of!(crate::graphics::Color, g) as u32, offset_of!(crate::graphics::Color, b) as u32, offset_of!(crate::graphics::Color, a) as u32]),
            10 => info::<crate::graphics::Vertex>(&[offset_of!(crate::graphics::Vertex, position) as u32, offset_of!(crate::graphics::Vertex, normal) as u32, offset_of!(crate::graphics::Vertex, tex_coord) as u32, offset_of!(crate::graphics::Vertex, tangent) as u32]),
            11 => info::<crate::graphics::ShadowSettings>(&[offset_of!(crate::graphics::ShadowSettings, center) as u32, offset_of!(crate::graphics::ShadowSettings, size) as u32, offset_of!(crate::graphics::ShadowSettings, depth) as u32, offset_of!(crate::graphics::ShadowSettings, resolution) as u32, offset_of!(crate::graphics::ShadowSettings, depth_bias) as u32, offset_of!(crate::graphics::ShadowSettings, normal_bias) as u32, offset_of!(crate::graphics::ShadowSettings, near_plane) as u32, offset_of!(crate::graphics::ShadowSettings, far_plane) as u32]),
            12 => info::<crate::graphics::PointLight>(crate::graphics::PointLight::ABI_FIELD_OFFSETS),
            13 => info::<crate::graphics::SpotLight>(crate::graphics::SpotLight::ABI_FIELD_OFFSETS),
            14 => info::<crate::graphics::DirectionalLight>(crate::graphics::DirectionalLight::ABI_FIELD_OFFSETS),
            15 => info::<crate::app::GameTime>(crate::app::GameTime::ABI_FIELD_OFFSETS),
            16 => info::<super::types::OxideAppConfig>(&[offset_of!(super::types::OxideAppConfig, title) as u32, offset_of!(super::types::OxideAppConfig, width) as u32, offset_of!(super::types::OxideAppConfig, height) as u32]),
            17 => info::<super::types::OxideGameCallbacks>(&[offset_of!(super::types::OxideGameCallbacks, user_data) as u32, offset_of!(super::types::OxideGameCallbacks, initialize) as u32, offset_of!(super::types::OxideGameCallbacks, update) as u32, offset_of!(super::types::OxideGameCallbacks, draw) as u32]),
            18 => info::<super::types::OxideGraphicsHandle>(&[offset_of!(super::types::OxideGraphicsHandle, 0) as u32]),
            19 => info::<super::types::OxideCameraHandle>(&[offset_of!(super::types::OxideCameraHandle, 0) as u32]),
            20 => info::<super::types::OxideContentManagerHandle>(&[offset_of!(super::types::OxideContentManagerHandle, 0) as u32]),
            21 => info::<super::types::OxideMeshHandle>(&[offset_of!(super::types::OxideMeshHandle, 0) as u32]),
            22 => info::<super::types::OxideMaterialHandle>(&[offset_of!(super::types::OxideMaterialHandle, 0) as u32]),
            23 => info::<super::types::OxideTextureHandle>(&[offset_of!(super::types::OxideTextureHandle, 0) as u32]),
            24 => info::<super::input::OxideKeyboardState>(&[offset_of!(super::input::OxideKeyboardState, current) as u32, offset_of!(super::input::OxideKeyboardState, previous) as u32]),
            25 => info::<super::input::OxideMouseState>(&[offset_of!(super::input::OxideMouseState, current_buttons) as u32, offset_of!(super::input::OxideMouseState, previous_buttons) as u32, offset_of!(super::input::OxideMouseState, position) as u32, offset_of!(super::input::OxideMouseState, delta) as u32, offset_of!(super::input::OxideMouseState, scroll_delta) as u32]),
            26 => info::<super::graphics::OxideDraw2DOptions>(&[offset_of!(super::graphics::OxideDraw2DOptions, tint) as u32, offset_of!(super::graphics::OxideDraw2DOptions, source) as u32, offset_of!(super::graphics::OxideDraw2DOptions, rotation) as u32, offset_of!(super::graphics::OxideDraw2DOptions, origin) as u32, offset_of!(super::graphics::OxideDraw2DOptions, clip) as u32, offset_of!(super::graphics::OxideDraw2DOptions, flags) as u32]),
            27 => info::<crate::audio::SettingsValues>(&[offset_of!(crate::audio::SettingsValues, volume) as u32, offset_of!(crate::audio::SettingsValues, pitch) as u32, offset_of!(crate::audio::SettingsValues, reference_distance) as u32, offset_of!(crate::audio::SettingsValues, max_distance) as u32, offset_of!(crate::audio::SettingsValues, rolloff) as u32, offset_of!(crate::audio::SettingsValues, low_pass_cutoff) as u32, offset_of!(crate::audio::SettingsValues, modulation_frequency) as u32, offset_of!(crate::audio::SettingsValues, modulation_depth) as u32, offset_of!(crate::audio::SettingsValues, looping) as u32]),
            28 => info::<crate::collision::RayHit>(&[offset_of!(crate::collision::RayHit, distance) as u32, offset_of!(crate::collision::RayHit, position) as u32, offset_of!(crate::collision::RayHit, normal) as u32, offset_of!(crate::collision::RayHit, barycentric) as u32, offset_of!(crate::collision::RayHit, triangle_index) as u32]),
            29 => info::<super::collision::NativeWorldRayHit>(&[offset_of!(super::collision::NativeWorldRayHit, hit) as u32, offset_of!(super::collision::NativeWorldRayHit, transform) as u32, offset_of!(super::collision::NativeWorldRayHit, mesh_id) as u32, offset_of!(super::collision::NativeWorldRayHit, instance_id) as u32, offset_of!(super::collision::NativeWorldRayHit, source_mesh) as u32]),
            30 => info::<OxideAbiTypeInfo>(&[offset_of!(OxideAbiTypeInfo,size) as u32,offset_of!(OxideAbiTypeInfo,alignment) as u32,offset_of!(OxideAbiTypeInfo,field_count) as u32,offset_of!(OxideAbiTypeInfo,field_offsets) as u32]),
            _ => { set_last_error("unknown ABI type ID"); return OxideStatus::InvalidArgument; }
        };
        unsafe { *result = value; }
        OxideStatus::Ok
    })
}
