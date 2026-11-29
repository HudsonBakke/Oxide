include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/ffi/abi.rs"));
#[path = "abi_checks.rs"]
mod checks;
