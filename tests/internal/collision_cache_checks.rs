use super::*;
use crate::{graphics::{Vertex,Mesh},math::{Vec2,Vec3,Transform}};
fn mesh()->Mesh {Mesh::new(vec![Vertex::new(Vec3::new(0.0,0.0,0.0),Vec3::new(0.0,0.0,1.0),Vec2::default()),Vertex::new(Vec3::new(1.0,0.0,0.0),Vec3::new(0.0,0.0,1.0),Vec2::default()),Vertex::new(Vec3::new(0.0,1.0,0.0),Vec3::new(0.0,0.0,1.0),Vec2::default())],vec![0,1,2])}
#[test]
fn dropping_mesh_releases_collision_storage_without_a_later_query() {
    for _ in 0..256 {
        let mesh=mesh();let (a,b)=bvhs_for(&mesh,&mesh);assert!(Arc::ptr_eq(&a,&b));
        let weak=Arc::downgrade(&a);drop(a);drop(b);assert!(weak.upgrade().is_some());
        drop(mesh);assert!(weak.upgrade().is_none());
    }
}
#[test]
fn edits_invalidate_immediately_and_inflight_queries_keep_their_tree() {
    let mut mesh=mesh();
    for edit in 0..3 {
        let old=mesh.collision_cache().get(&mesh);let weak=Arc::downgrade(&old);
        match edit {0=>{mesh.vertices_mut()[0].position.x=0.2;},1=>{mesh.indices_mut().swap(0,1);},_=>mesh.recalculate_tangents()}
        assert!(mesh.collision_cache().tree.get().is_none());
        let fresh=mesh.collision_cache().get(&mesh);assert!(!Arc::ptr_eq(&old,&fresh));
        drop(old);assert!(weak.upgrade().is_none());
    }
    let old=mesh.collision_cache().get(&mesh);let clone=mesh.clone();let copied=clone.collision_cache().get(&clone);
    assert!(!Arc::ptr_eq(&old,&copied));
    mesh.set_pivot(Vec3::new(1.0,2.0,3.0));assert!(Arc::ptr_eq(&old,&mesh.collision_cache().get(&mesh)));
}
#[test]
fn immutable_mesh_shares_one_tree_across_query_threads() {
    let mesh=Arc::new(mesh());let expected=mesh.collision_cache().get(&mesh);
    let workers:Vec<_>=(0..8).map(|_| {let mesh=mesh.clone();std::thread::spawn(move||{
        crate::collision::collides(&mesh,&Transform::new(),&mesh,&Transform::new());
        mesh.collision_cache().get(&mesh)
    })}).collect();
    for worker in workers {assert!(Arc::ptr_eq(&expected,&worker.join().unwrap()));}
}
