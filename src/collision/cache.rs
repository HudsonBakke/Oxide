use std::{fmt, sync::{Arc, OnceLock}};
use crate::graphics::Mesh;
use super::bvh::Bvh;

// Owned by one immutable mesh geometry version, not by a global/thread cache.
// Collision callers retain an Arc only for the query. Mutable geometry access
// drops the mesh's cached tree immediately; dropping the mesh releases it too.
#[derive(Default)]
pub(crate) struct MeshCollisionCache {
    tree: OnceLock<Arc<Bvh>>,
}
impl fmt::Debug for MeshCollisionCache {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("MeshCollisionCache").field("built", &self.tree.get().is_some()).finish()
    }
}
impl MeshCollisionCache {
    fn get(&self, mesh: &Mesh) -> Arc<Bvh> {
        Arc::clone(self.tree.get_or_init(|| Arc::new(Bvh::build(mesh))))
    }
    pub(crate) fn invalidate(&mut self) { self.tree.take(); }
}
pub(super) fn bvhs_for(mesh_a: &Mesh, mesh_b: &Mesh) -> (Arc<Bvh>, Arc<Bvh>) {
    (mesh_a.collision_cache().get(mesh_a), mesh_b.collision_cache().get(mesh_b))
}
