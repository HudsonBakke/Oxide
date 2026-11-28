//! Transformed triangle-mesh collision and containment queries.

mod aabb;
mod bvh;
pub(crate) mod cache;
mod containment;
mod traversal;
mod triangle;

mod query;
pub use query::collides;
