use crate::collision::raycast;
use super::*;
use crate::{graphics::Vertex, math::Vec2};
fn mesh() -> Mesh {
    let mut mesh = Mesh::new([[-1.0,-1.0,0.0],[1.0,-1.0,0.0],[0.0,1.0,0.0]].map(|v|
        Vertex::new(Vec3::new(v[0],v[1],v[2]),Vec3::new(0.0,0.0,1.0),Vec2::default())).to_vec(),vec![0,1,2]);
    mesh.set_pivot(Vec3::default()); mesh
}
fn transform(x: f32,z: f32) -> Transform { let mut t=Transform::new();t.set_position(Vec3::new(x,0.0,z));t }
fn cast() -> Option<WorldRayHit> { raycast_world(Vec3::default(),Vec3::new(0.0,0.0,10.0),100.0).unwrap() }
#[test]
fn frame_world_nearest_instance_and_replacement_are_automatic() {
    clear(); let mesh=mesh(); let mut frame=DrawWorld::default();
    assert!(cast().is_none());
    frame.begin(); frame.record(&mesh,&transform(0.0,5.0),2); frame.tag_source(72);
    frame.record(&mesh,&transform(0.0,2.0),1); frame.tag_source(71);
    assert!(cast().is_none()); frame.publish();
    let hit=cast().unwrap(); assert_eq!(hit.instance_id,1); assert_eq!(hit.hit.distance,2.0);
    assert_eq!(hit.mesh_id,mesh.identity()); assert_eq!(hit.source_handle,71);
    frame.begin(); frame.record(&mesh,&transform(0.0,4.0),3);
    assert_eq!(cast().unwrap().instance_id,1); frame.publish();
    assert_eq!(cast().unwrap().instance_id,3);
    frame.begin(); frame.publish(); assert!(cast().is_none()); assert!(frame.cache.is_empty());
    assert_eq!(hit.mesh.vertices().len(),3); clear();
}
#[test]
fn snapshots_reuse_geometry_capture_edits_and_release_old_versions() {
    clear(); let mut mesh=mesh(); let mut frame=DrawWorld::default();
    frame.begin(); frame.record(&mesh,&transform(0.0,2.0),10); frame.publish();
    let first=cast().unwrap(); let old=Arc::downgrade(&first.mesh);
    frame.begin(); frame.record(&mesh,&transform(0.0,3.0),10); frame.publish();
    let second=cast().unwrap(); assert!(Arc::ptr_eq(&first.mesh,&second.mesh));
    for v in mesh.vertices_mut() {v.position.z=1.0;}
    assert_eq!(cast().unwrap().hit.distance,3.0);
    frame.begin(); frame.record(&mesh,&transform(0.0,3.0),10); frame.publish();
    let third=cast().unwrap(); assert_eq!(third.hit.distance,4.0); assert!(!Arc::ptr_eq(&second.mesh,&third.mesh));
    drop(first); drop(second); assert!(old.upgrade().is_none()); clear();
}
#[test]
fn spatial_index_matches_per_mesh_oracle_and_stable_ties() {
    clear(); let mesh=mesh(); let mut frame=DrawWorld::default(); frame.begin();
    // A large spread creates internal nodes and lets the ray skip most instances.
    for id in (1..201).rev() {frame.record(&mesh,&transform((id%21) as f32-10.0,id as f32),id);}
    frame.publish();
    COMPLETED.with(|scene| assert!(scene.borrow().nodes.len()>1));
    for x in -10..11 {
        let origin=Vec3::new(x as f32,0.0,0.0); let direction=Vec3::new(0.0,0.0,1.0);
        let result=raycast_world(origin,direction,1000.0).unwrap();
        let expected=(1..201).filter_map(|id| raycast(&mesh,&transform((id%21) as f32-10.0,id as f32),origin,direction,1000.0).unwrap().map(|h| (id,h)))
            .min_by(|a,b| a.1.distance.total_cmp(&b.1.distance));
        assert_eq!(result.as_ref().map(|h| h.instance_id),expected.map(|h| h.0));
    }
    frame.begin(); frame.record(&mesh,&transform(0.0,2.0),9);frame.record(&mesh,&transform(0.0,2.0),4);frame.publish();
    assert_eq!(cast().unwrap().instance_id,4);
    assert!(raycast_world(Vec3::default(),Vec3::new(0.0,0.0,1.0),1.0).unwrap().is_none());
    clear(); assert!(raycast_world(Vec3::default(),Vec3::default(),1.0).is_err());
}
#[test]
fn empty_invalid_draw_does_not_steal_previous_source_and_threads_are_isolated() {
    clear(); let mesh=mesh(); let mut frame=DrawWorld::default(); frame.begin();
    frame.record(&mesh,&transform(0.0,2.0),1); frame.tag_source(55);
    frame.record(&Mesh::new(vec![],vec![]),&Transform::new(),2); frame.tag_source(66);
    frame.publish(); assert_eq!(cast().unwrap().source_handle,55);
    assert!(std::thread::spawn(cast).join().unwrap().is_none());
    clear(); assert!(cast().is_none());
}
