use std::{fmt, sync::{Arc, OnceLock}};
use crate::graphics::Mesh;
use super::bvh::Bvh;

// Owned by one immutable mesh geometry version, not by a global/thread cache.
// Collision callers retain an Arc only for the query. Mutable geometry access
// drops the mesh's cached tree immediately; dropping the mesh releases it too.
#[derive(Default)]
pub(crate) struct MeshCollisionCache {
    tree: OnceLock<Arc<Bvh>>,
    raycast_valid: OnceLock<bool>,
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
    pub(super) fn raycast_tree(&self, mesh: &Mesh) -> crate::OxideResult<Arc<Bvh>> {
        let valid = self.raycast_valid.get_or_init(|| {
            mesh.indices().len() % 3 == 0
                && mesh.indices().iter().all(|&i| (i as usize) < mesh.vertices().len())
                && mesh.vertices().iter().all(|v| v.position.x.is_finite() && v.position.y.is_finite() && v.position.z.is_finite())
        });
        if !*valid { return Err(crate::OxideError::InvalidArgument { argument: "mesh", message: "requires finite positions and valid triangle indices" }); }
        Ok(self.get(mesh))
    }
    // Internal drawn snapshots have identical immutable geometry. Share the
    // already validated tree; either owner's later edits invalidate only its cache.
    pub(super) fn seed_snapshot(&self, tree: Arc<Bvh>) {
        let _ = self.raycast_valid.set(true);
        let _ = self.tree.set(tree);
    }
    pub(crate) fn invalidate(&mut self) { self.tree.take(); self.raycast_valid.take(); }
}
pub(super) fn bvhs_for(mesh_a: &Mesh, mesh_b: &Mesh) -> (Arc<Bvh>, Arc<Bvh>) {
    (mesh_a.collision_cache().get(mesh_a), mesh_b.collision_cache().get(mesh_b))
}
