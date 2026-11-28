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
