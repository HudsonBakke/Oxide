use crate::collision::raycast;
use super::*;
use crate::{graphics::{Vertex,Texture,Color},math::Vec2,perf_allocator};
use std::{hint::black_box,time::Instant};
fn mesh()->Mesh {
    let mut vertices=Vec::new();let mut indices=Vec::new();
    for i in 0..512 {
        let x=(i%32) as f32*2.0;let y=(i/32) as f32*2.0;let first=vertices.len() as u32;
        for p in [Vec3::new(x,y,0.0),Vec3::new(x+1.0,y,0.0),Vec3::new(x,y+1.0,0.0)] {
            vertices.push(Vertex::new(p,Vec3::new(0.0,0.0,1.0),Vec2::default()));
        }
        indices.extend([first,first+1,first+2]);
    }
    let mut mesh=Mesh::new(vertices,indices);mesh.set_pivot(Vec3::default());mesh
}
fn frame(world:&mut DrawWorld,mesh:&Mesh,count:u64) {
    world.begin();
    for id in 0..count {
        let mut transform=Transform::new();transform.set_position(Vec3::new(id as f32*100.0,0.0,0.0));
        world.record(mesh,&transform,id);
    }
    world.publish();
}
fn sample(name:&str,iterations:u64,mut work:impl FnMut()) {
    let started=Instant::now();let (_,counts)=perf_allocator::measure(||{for _ in 0..iterations {work();}});
    println!("PERF {name}: iterations={iterations} allocations={} bytes={} ns_per_op={:.0}",counts.allocations,counts.bytes,started.elapsed().as_nanos() as f64/iterations as f64);
}
#[test]
#[ignore="Release-mode performance report; run explicitly to avoid timing normal tests"]
fn performance_report() {
    println!("PERF_BUILD={}",option_env!("OXIDE_PERF_REVISION").unwrap_or("functional"));
    println!("PERF_MANIFEST={}",env!("CARGO_MANIFEST_DIR"));
    clear();let mesh=mesh();let origin=Vec3::new(0.2,0.2,5.0);let direction=Vec3::new(0.0,0.0,-1.0);
    black_box(raycast(&mesh,&Transform::new(),origin,direction,10.0).unwrap());
    let texture=Texture::rgba(512,512,vec![255;512*512*4]).unwrap();
    sample("texture_clone_1mib",128,||{black_box(texture.clone());});
    sample("mesh_ray_512_triangles",2000,||{black_box(raycast(&mesh,&Transform::new(),origin,direction,10.0).unwrap());});
    let mut world=DrawWorld::default();for _ in 0..4 {frame(&mut world,&mesh,256);}
    sample("world_ray_256_instances",2000,||{black_box(raycast_world(origin,direction,10.0).unwrap());});
    sample("publish_256_instances",50,||{frame(&mut world,&mesh,256);});
    clear();drop(world);
    // Aliases of a large immutable image must not retain separate payload copies.
    let material=crate::graphics::Material::new(texture.clone());
    sample("material_texture_alias_1mib",128,||{black_box(material.base_texture().clone());});
    black_box(Color::WHITE);
}
