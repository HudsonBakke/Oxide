//! Transformed triangle-mesh collision, containment, and ray queries.

mod aabb;
mod bvh;
pub(crate) mod cache;
mod containment;
mod traversal;
mod triangle;

mod query;
pub use query::collides;

mod raycast;
pub use raycast::{RayHit, raycast};

pub(crate) mod world;
pub use world::{WorldRayHit, raycast_world};

mod stack;
