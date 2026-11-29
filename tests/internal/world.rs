include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/collision/world.rs"));
#[path = "world_checks.rs"]
mod checks;

#[path = "world_performance.rs"]
mod performance;
#[path = "world_budgets.rs"]
mod budgets;
