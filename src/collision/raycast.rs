use crate::{OxideError, OxideResult, graphics::Mesh, math::{Mat4, Transform, Vec3}};
use super::{aabb::Aabb, bvh::Bvh};

/// The nearest triangle intersection, expressed in world space.
#[repr(C)]
#[derive(Debug, Default, Clone, Copy, PartialEq)]
pub struct RayHit {
    /// Distance from the ray origin in world units, independent of direction magnitude.
    pub distance: f32,
    /// World-space intersection position.
    pub position: Vec3,
    /// Unit geometric normal following transformed triangle winding; never flipped toward the ray.
    pub normal: Vec3,
    /// Weights for the triangle's three vertices in original index-buffer order.
    pub barycentric: Vec3,
    /// Zero-based triangle number in the original index buffer, before BVH reordering.
    pub triangle_index: u32,
}

type D3 = [f64; 3];
fn vector(v: Vec3) -> D3 { [v.x as f64, v.y as f64, v.z as f64] }
fn vec3(v: D3) -> Vec3 { Vec3::new(v[0] as f32, v[1] as f32, v[2] as f32) }
fn sub(a: D3, b: D3) -> D3 { std::array::from_fn(|i| a[i] - b[i]) }
fn dot(a: D3, b: D3) -> f64 { a[0]*b[0] + a[1]*b[1] + a[2]*b[2] }
fn cross(a: D3, b: D3) -> D3 {
    [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
}
fn world(matrix: &Mat4, p: Vec3) -> D3 {
    let p = vector(p);
    std::array::from_fn(|i| (0..3).map(|j| matrix.get(i,j) as f64 * p[j]).sum::<f64>() + matrix.get(i,3) as f64)
}
fn invalid(argument: &'static str, message: &'static str) -> OxideError {
    OxideError::InvalidArgument { argument, message }
}

// Transform bounds in double precision, just like the narrow phase. This also
// supports flattened transforms without an inverse and avoids tiny-direction cutoffs.
fn entry(bounds: &Aabb, matrix: &Mat4, origin: D3, direction: D3, limit: f64) -> Option<f64> {
    let (low, high) = transformed_bounds(bounds, matrix);
    interval(low, high, origin, direction, limit)
}

pub(super) fn transformed_bounds(bounds: &Aabb, matrix: &Mat4) -> (D3, D3) {
    let minimum = vector(bounds.min);
    let maximum = vector(bounds.max);
    let mut low = [0.0;3];
    let mut high = [0.0;3];
    // An affine row is monotone in each input coordinate. Selecting each
    // endpoint independently gives exactly the extremal corners, without
    // transforming all eight. Preserve the narrow phase's summation order.
    for row in 0..3 {
        for column in 0..3 {
            let coefficient=matrix.get(row,column) as f64;
            let a=coefficient*minimum[column];let b=coefficient*maximum[column];
            low[row]+=a.min(b);high[row]+=a.max(b);
        }
        low[row]+=matrix.get(row,3) as f64;
        high[row]+=matrix.get(row,3) as f64;
    }
    (low, high)
}

pub(super) fn interval(mut low: D3, mut high: D3, origin: D3, direction: D3, limit: f64) -> Option<f64> {
    let (mut near, mut far) = (0.0f64, limit);
    for i in 0..3 {
        // Rounding in the affine sums must not exclude a triangle on a box face.
        let pad = 32.0 * f64::EPSILON * low[i].abs().max(high[i].abs()).max(1.0);
        low[i] -= pad; high[i] += pad;
        if direction[i] == 0.0 {
            if origin[i] < low[i] || origin[i] > high[i] { return None; }
        } else {
            let a = (low[i]-origin[i])/direction[i];
            let b = (high[i]-origin[i])/direction[i];
            near = near.max(a.min(b)); far = far.min(a.max(b));
            if near > far { return None; }
        }
    }
    Some(near)
}

fn triangle(a: D3, b: D3, c: D3, origin: D3, direction: D3) -> Option<(f64, D3, D3)> {
    let e1 = sub(b,a); let e2 = sub(c,a);
    let p = cross(direction,e2); let determinant = dot(e1,p);
    if determinant == 0.0 { return None; }
    let offset = sub(origin,a);
    let u = dot(offset,p)/determinant;
    let q = cross(offset,e1);
    let v = dot(direction,q)/determinant;
    // Include shared edges despite roundoff. Degenerate/coplanar triangles miss.
    let tolerance = 1.0e-12;
    if u < -tolerance || v < -tolerance || u+v > 1.0+tolerance { return None; }
    let distance = dot(e2,q)/determinant;
    if distance < 0.0 { return None; }
    let n = cross(e1,e2); let length = dot(n,n).sqrt();
    if length == 0.0 { return None; }
    let mut weights = [(1.0-u-v).max(0.0), u.max(0.0), v.max(0.0)];
    let sum: f64 = weights.iter().sum();
    for weight in &mut weights { *weight /= sum; }
    Some((distance, n.map(|v| v/length), weights))
}

/// Finds the nearest intersection with a transformed mesh, testing both faces.
///
/// `origin` and nonzero `direction` must be finite. Direction is normalized
/// internally. `max_distance` is an inclusive world-space limit; positive infinity
/// means unlimited. Zero includes only the origin. Invalid inputs/geometry return
/// an error; a miss returns `Ok(None)`. Degenerate triangles and coplanar rays miss.
/// Scale (including reflection/flattening), rotation, translation, and mesh pivot
/// match rendering. Equal-distance ties choose the lowest original triangle index.
/// Geometry edits invalidate the shared mesh-owned BVH automatically.
pub fn raycast(mesh: &Mesh, transform: &Transform, origin: Vec3, direction: Vec3, max_distance: f32) -> OxideResult<Option<RayHit>> {
    let (origin, direction) = prepare_ray(origin, direction, max_distance)?;
    let matrix = transform.matrix_around(mesh.pivot());
    if !(0..4).all(|i| (0..4).all(|j| matrix.get(i,j).is_finite())) { return Err(invalid("transform", "matrix and mesh pivot must be finite")); }
    raycast_prepared(mesh,&matrix,origin,direction,max_distance as f64)
}

pub(super) fn raycast_prepared(mesh:&Mesh,matrix:&Mat4,origin:D3,direction:D3,limit:f64)->OxideResult<Option<RayHit>> {
    let tree=mesh.collision_cache().raycast_tree(mesh)?;
    Ok(traverse(mesh,&tree,matrix,origin,direction,limit))
}

pub(super) fn prepare_ray(origin: Vec3, direction: Vec3, max_distance: f32) -> OxideResult<(D3, D3)> {
    let origin = vector(origin); let mut direction = vector(direction);
    if !origin.iter().all(|v| v.is_finite()) { return Err(invalid("origin", "must be finite")); }
    let length = dot(direction,direction).sqrt();
    if !length.is_finite() || length == 0.0 { return Err(invalid("direction", "must be finite and nonzero")); }
    for v in &mut direction { *v /= length; }
    if max_distance.is_nan() || max_distance < 0.0 { return Err(invalid("max_distance", "must be nonnegative or positive infinity")); }
    Ok((origin, direction))
}

fn traverse(mesh: &Mesh, tree: &Bvh, matrix: &Mat4, origin: D3, direction: D3, mut limit: f64) -> Option<RayHit> {
    let root = tree.nodes.first()?;
    let mut stack = super::stack::QueryStack::new();
    stack.push((0usize,entry(&root.bounds,matrix,origin,direction,limit)?));
    let mut hit: Option<RayHit> = None;
    while let Some((index, near)) = stack.pop() {
        if near > limit { continue; }
        let node = &tree.nodes[index];
        if node.is_leaf() {
            for index in node.first as usize..(node.first+node.count) as usize {
                let indices = tree.ordered_triangles[index];
                let [a,b,c] = indices.map(|i| world(matrix,mesh.vertices()[i as usize].position));
                let Some((distance,normal,weights)) = triangle(a,b,c,origin,direction) else { continue; };
                let id = tree.ordered_triangle_ids[index];
                if distance > limit || distance > f32::MAX as f64 { continue; }
                if distance == limit && hit.is_some_and(|h| h.triangle_index <= id) { continue; }
                limit = distance;
                hit = Some(RayHit { distance: distance as f32, position: vec3(std::array::from_fn(|i| origin[i]+direction[i]*distance)),
                    normal: vec3(normal), barycentric: vec3(weights), triangle_index: id });
            }
        } else {
            let mut children = [node.first as usize,node.second as usize].map(|i| (i,entry(&tree.nodes[i].bounds,matrix,origin,direction,limit)));
            // Push the farther node first so the nearer hit can prune its sibling.
            if children[0].1 < children[1].1 { children.swap(0,1); }
            for (i,near) in children { if let Some(near) = near { stack.push((i,near)); } }
        }
    }
    hit
}
