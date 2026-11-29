use std::{cell::RefCell, collections::{HashMap, HashSet}, sync::Arc};
use crate::{OxideResult, graphics::Mesh, math::{Mat4, Transform, Vec3}};
use super::{RayHit, raycast::{interval, prepare_ray, transformed_bounds,raycast_prepared}};

/// Closest hit among mesh instances submitted in the last completed draw frame.
#[derive(Debug, Clone)]
pub struct WorldRayHit {
    /// Geometric intersection details in world space.
    pub hit: RayHit,
    /// Immutable geometry snapshot captured by DrawMesh, retained automatically.
    pub mesh: Arc<Mesh>,
    /// Identity of the original mesh asset, matching Mesh::identity().
    pub mesh_id: u64,
    /// Optional application ID supplied with the draw; zero means untagged.
    pub instance_id: u64,
    /// Transform captured when this instance was drawn.
    pub transform: Transform,
    pub(crate) source_handle: u64,
}

#[derive(Clone, Copy)]
struct Bounds { low: [f64; 3], high: [f64; 3] }
impl Bounds {
    fn union(self, other: Self) -> Self {
        Self { low: std::array::from_fn(|i| self.low[i].min(other.low[i])),
            high: std::array::from_fn(|i| self.high[i].max(other.high[i])) }
    }
    fn entry(self, origin: [f64; 3], direction: [f64; 3], limit: f64) -> Option<f64> {
        interval(self.low,self.high,origin,direction,limit)
    }
}
#[derive(Clone)]
struct Instance {
    mesh: Arc<Mesh>, mesh_id: u64, instance_id: u64, transform: Transform,
    source_handle: u64, bounds: Bounds, matrix: Mat4,
}
struct Node { bounds: Bounds, children: Option<(usize,usize)>, first: usize, end: usize }
#[derive(Default)]
struct Scene { instances: Vec<Instance>, nodes: Vec<Node> }
// Reuse active working storage, but do not retain a large scene's high-water
// capacity indefinitely after switching to a much smaller nonempty scene.
fn trim_vector<T>(values:&mut Vec<T>, live:usize) {
    if values.capacity()>live.saturating_mul(4).max(256) {
        values.shrink_to(live.saturating_mul(2).max(256));
    }
}
impl Scene {
    fn build(instances: Vec<Instance>, mut nodes: Vec<Node>) -> Self {
        nodes.clear();
        let mut scene = Self { instances, nodes };
        if !scene.instances.is_empty() { scene.build_node(0,scene.instances.len()); }
        let count=scene.instances.len();trim_vector(&mut scene.instances,count);
        let count=scene.nodes.len();trim_vector(&mut scene.nodes,count);
        scene
    }
    fn build_node(&mut self, first: usize, end: usize) -> usize {
        let bounds = self.instances[first..end].iter().skip(1).fold(self.instances[first].bounds,|b,i| b.union(i.bounds));
        let index = self.nodes.len();
        self.nodes.push(Node {bounds, children: None, first, end});
        if end-first > 4 {
            let axis = (0..3).max_by(|&a,&b| (bounds.high[a]-bounds.low[a]).total_cmp(&(bounds.high[b]-bounds.low[b]))).unwrap();
            let middle = first+(end-first)/2;
            self.instances[first..end].select_nth_unstable_by(middle-first,|a,b| {
                (a.bounds.low[axis]+a.bounds.high[axis]).total_cmp(&(b.bounds.low[axis]+b.bounds.high[axis]))
            });
            let left = self.build_node(first,middle); let right = self.build_node(middle,end);
            self.nodes[index].children = Some((left,right));
        }
        index
    }
    fn query(&self, origin: Vec3, direction: Vec3, maximum: f32) -> OxideResult<Option<WorldRayHit>> {
        let (o,d) = prepare_ray(origin,direction,maximum)?;
        let Some(root) = self.nodes.first() else { return Ok(None); };
        let mut limit = maximum;
        let Some(near) = root.bounds.entry(o,d,limit as f64) else { return Ok(None); };
        let mut stack = super::stack::QueryStack::new();stack.push((0,near));
        let mut best: Option<WorldRayHit> = None;
        while let Some((index,near)) = stack.pop() {
            if near > limit as f64 { continue; }
            let node = &self.nodes[index];
            if let Some((left,right)) = node.children {
                let mut children = [left,right].map(|i| (i,self.nodes[i].bounds.entry(o,d,limit as f64)));
                if children[0].1 < children[1].1 { children.swap(0,1); }
                for (i,near) in children { if let Some(near) = near { stack.push((i,near)); } }
            } else {
                for instance in &self.instances[node.first..node.end] {
                    if instance.bounds.entry(o,d,limit as f64).is_none() { continue; }
                    let Some(hit) = raycast_prepared(&instance.mesh,&instance.matrix,o,d,limit as f64)? else { continue; };
                    if best.as_ref().is_some_and(|b| hit.distance > b.hit.distance ||
                        (hit.distance == b.hit.distance && (instance.instance_id,instance.mesh_id) >= (b.instance_id,b.mesh_id))) { continue; }
                    // The public hit distance is f32. Expand pruning by one ULP so
                    // rounding down does not discard another equally near surface.
                    limit = hit.distance.next_up().min(maximum);
                    best = Some(WorldRayHit { hit, mesh: Arc::clone(&instance.mesh), mesh_id: instance.mesh_id,
                        instance_id: instance.instance_id, transform: instance.transform, source_handle: instance.source_handle });
                }
            }
        }
        Ok(best)
    }
}
thread_local! { static COMPLETED: RefCell<Scene> = RefCell::new(Scene::default()); }

/// Casts against every mesh submitted through DrawMesh in the last completed frame.
///
/// Uses the same ray contract as [`super::raycast`], and a spatial index across
/// instances. Available on the game thread in Update or Draw, independent of
/// camera visibility, materials, transparency, and 2D/camera-surface quads.
/// Before the first frame and after game shutdown the result is None. The snapshot
/// uses drawn geometry/transforms; edits take effect when drawn and completed again.
/// Equal f32 distances choose the lowest (instance ID, mesh identity). IDs default
/// to zero; give distinct IDs to multiple gameplay objects sharing one mesh.
pub fn raycast_world(origin: Vec3, direction: Vec3, max_distance: f32) -> OxideResult<Option<WorldRayHit>> {
    COMPLETED.with(|scene| scene.borrow().query(origin,direction,max_distance))
}
pub(crate) fn clear() { COMPLETED.with(|scene| *scene.borrow_mut() = Scene::default()); }

type GeometryKey = (u64,u64,u64,[u32;3]);
#[derive(Default)]
pub(crate) struct DrawWorld {
    cache: HashMap<GeometryKey,Arc<Mesh>>,
    used: HashSet<GeometryKey>,
    pending: Vec<Instance>,
    spare_nodes: Vec<Node>,
    last_recorded: bool,
}
impl DrawWorld {
    pub(crate) fn begin(&mut self) { self.pending.clear(); self.used.clear(); }
    pub(crate) fn record(&mut self, mesh: &Mesh, transform: &Transform, instance_id: u64) {
        self.last_recorded = false;
        let matrix = transform.matrix_around(mesh.pivot());
        if !(0..4).all(|i| (0..4).all(|j| matrix.get(i,j).is_finite())) { return; }
        let Ok(tree) = mesh.collision_cache().raycast_tree(mesh) else { return; };
        let Some(root) = tree.nodes.first() else { return; };
        let pivot = mesh.pivot();
        let key = (mesh.identity(),mesh.vertex_generation(),mesh.index_generation(),[pivot.x.to_bits(),pivot.y.to_bits(),pivot.z.to_bits()]);
        let geometry = self.cache.entry(key).or_insert_with(|| {
            let snapshot=mesh.clone();
            snapshot.collision_cache().seed_snapshot(Arc::clone(&tree));
            Arc::new(snapshot)
        });
        self.used.insert(key);
        let (low,high) = transformed_bounds(&root.bounds,&matrix);
        self.pending.push(Instance {mesh: Arc::clone(geometry), mesh_id: mesh.identity(), instance_id,
            transform: *transform, source_handle: 0, bounds: Bounds {low,high},matrix});
        self.last_recorded = true;
    }
    pub(crate) fn tag_source(&mut self, handle: u64) {
        if self.last_recorded { if let Some(last) = self.pending.last_mut() { last.source_handle = handle; } }
    }
    pub(crate) fn publish(&mut self) {
        if self.pending.is_empty() {
            // An empty completed frame is an automatic idle boundary. Release
            // both index buffers and geometry high-water storage, not just assets.
            clear();self.pending=Vec::new();self.spare_nodes=Vec::new();
            self.cache=HashMap::new();self.used=HashSet::new();return;
        }
        self.cache.retain(|key,_| self.used.contains(key));
        if self.cache.capacity()>self.cache.len().saturating_mul(4).max(64) {
            self.cache.shrink_to(self.cache.len().saturating_mul(2).max(64));
        }
        if self.used.capacity()>self.used.len().saturating_mul(4).max(64) {
            self.used.shrink_to(self.used.len().saturating_mul(2).max(64));
        }
        let instance_count=self.pending.len();
        let scene=Scene::build(std::mem::take(&mut self.pending),std::mem::take(&mut self.spare_nodes));
        let node_count=scene.nodes.len();
        let mut previous=COMPLETED.with(|previous| previous.replace(scene));
        previous.instances.clear();previous.nodes.clear();
        trim_vector(&mut previous.instances,instance_count);trim_vector(&mut previous.nodes,node_count);
        self.pending=previous.instances;self.spare_nodes=previous.nodes;
    }
}
