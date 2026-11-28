include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/ffi/error.rs"));
#[path = "ffi_release_checks.rs"]
mod checks;
