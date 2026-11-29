use super::*;
use crate::{graphics::{Mesh,Vertex,Texture,Material},math::Vec2,perf_allocator};
fn mesh()->Mesh {
    let mut mesh=Mesh::new([[-1.0,-1.0,0.0],[1.0,-1.0,0.0],[0.0,1.0,0.0]].map(|v|
        Vertex::new(Vec3::new(v[0],v[1],v[2]),Vec3::new(0.0,0.0,1.0),Vec2::default())).to_vec(),vec![0,1,2]);
    mesh.set_pivot(Vec3::default());mesh
}
fn frame(world:&mut DrawWorld,mesh:&Mesh) {
    world.begin();for i in 0..128 {let mut t=Transform::new();t.set_position(Vec3::new(i as f32*5.0,0.0,0.0));world.record(mesh,&t,i);}world.publish();
}
#[test]
fn warmed_queries_and_frame_publication_do_not_allocate() {
    clear();let mesh=mesh();let mut world=DrawWorld::default();for _ in 0..4 {frame(&mut world,&mesh);}
    let origin=Vec3::new(0.0,0.0,2.0);let direction=Vec3::new(0.0,0.0,-1.0);
    let (_,counts)=perf_allocator::measure(||{for _ in 0..100 {
        assert!(crate::collision::raycast(&mesh,&Transform::new(),origin,direction,10.0).unwrap().is_some());
        assert!(raycast_world(origin,direction,10.0).unwrap().is_some());
        frame(&mut world,&mesh);
    }});
    assert_eq!(counts.allocations,0,"warm frame/query allocation regression: {counts:?}");
    world.begin();world.publish();
    assert_eq!(world.pending.capacity(),0);assert_eq!(world.spare_nodes.capacity(),0);
    assert_eq!(world.cache.capacity(),0);assert_eq!(world.used.capacity(),0);
    COMPLETED.with(|scene| {let scene=scene.borrow();assert_eq!(scene.instances.capacity(),0);assert_eq!(scene.nodes.capacity(),0);});
    clear();
}
#[test]
fn texture_and_material_aliases_share_pixels_without_heap_allocations() {
    let texture=Texture::rgba(512,512,vec![255;512*512*4]).unwrap();
    let material=Material::new(texture.clone());
    let (_,counts)=perf_allocator::measure(||{for _ in 0..100 {std::hint::black_box(texture.clone());std::hint::black_box(material.base_texture().clone());}});
    assert_eq!(counts.allocations,0,"immutable aliases allocated pixels: {counts:?}");
    let clone=texture.clone();assert_eq!(texture.pixels().as_ptr(),clone.pixels().as_ptr());
    drop(texture);assert_eq!(clone.pixels()[0],255);
}
#[test]
fn mesh_clones_and_draw_snapshots_detach_only_the_edited_buffer() {
    clear();let mut original=mesh();let mut clone=original.clone();
    assert_ne!(original.identity(),clone.identity());
    assert_eq!(original.vertices().as_ptr(),clone.vertices().as_ptr());
    assert_eq!(original.indices().as_ptr(),clone.indices().as_ptr());
    let mut world=DrawWorld::default();world.begin();world.record(&original,&Transform::new(),7);world.publish();
    let hit=raycast_world(Vec3::new(0.0,0.0,2.0),Vec3::new(0.0,0.0,-1.0),10.0).unwrap().unwrap();
    assert_eq!(hit.mesh.vertices().as_ptr(),original.vertices().as_ptr());
    clone.vertices_mut()[0].position.x=-3.0;
    assert_ne!(clone.vertices().as_ptr(),original.vertices().as_ptr());
    assert_eq!(clone.indices().as_ptr(),original.indices().as_ptr());
    assert_eq!(original.vertices()[0].position.x,-1.0);
    original.indices_mut().swap(0,1);
    assert_ne!(original.indices().as_ptr(),hit.mesh.indices().as_ptr());
    assert_eq!(hit.mesh.indices(),&[0,1,2]);
    let before=original.vertices()[0].tangent;clone.recalculate_tangents();assert_eq!(original.vertices()[0].tangent,before);
    clear();
}

#[test]
fn large_to_small_nonempty_scenes_retire_spare_capacity() {
    clear();let mesh=mesh();let mut world=DrawWorld::default();world.begin();
    for id in 0..4096 {let mut t=Transform::new();t.set_position(Vec3::new(id as f32*2.0,0.0,0.0));world.record(&mesh,&t,id);}
    world.publish();
    world.begin();world.record(&mesh,&Transform::new(),1);world.publish();
    assert!(world.pending.capacity()<=256);assert!(world.spare_nodes.capacity()<=256);
    COMPLETED.with(|scene| {let scene=scene.borrow();assert!(scene.instances.capacity()<=256);assert!(scene.nodes.capacity()<=256);});
    assert!(raycast_world(Vec3::new(0.0,0.0,1.0),Vec3::new(0.0,0.0,-1.0),2.0).unwrap().is_some());
    clear();
}
