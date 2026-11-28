use oxide::{collision::raycast, graphics::{Mesh, Vertex}, math::{Angle, Transform, Vec2, Vec3}};

fn mesh_at(depths: &[f32]) -> Mesh {
    let mut vertices = Vec::new(); let mut indices = Vec::new();
    for &z in depths {
        let first = vertices.len() as u32;
        for p in [Vec3::new(-1.0,-1.0,z),Vec3::new(1.0,-1.0,z),Vec3::new(0.0,1.0,z)] {
            vertices.push(Vertex::new(p, Vec3::new(0.0,0.0,1.0), Vec2::default()));
        }
        indices.extend([first,first+1,first+2]);
    }
    let mut mesh = Mesh::new(vertices,indices); mesh.set_pivot(Vec3::default()); mesh
}
fn cast(mesh: &Mesh, origin: Vec3, direction: Vec3, limit: f32) -> Option<oxide::collision::RayHit> {
    raycast(mesh,&Transform::new(),origin,direction,limit).unwrap()
}
fn close(a: f32,b: f32) { assert!((a-b).abs()<1.0e-4,"{a} != {b}"); }

#[test]
fn nearest_original_triangle_barycentrics_and_direction_magnitude() {
    let mesh = mesh_at(&[9.0,7.0,5.0,3.0,1.0,8.0,6.0,4.0,2.0,1.0]);
    let hit = cast(&mesh,Vec3::default(),Vec3::new(0.0,0.0,200.0),10.0).unwrap();
    assert_eq!(hit.triangle_index,4); close(hit.distance,1.0);
    close(hit.position.z,1.0); close(hit.normal.z,1.0);
    close(hit.barycentric.x,0.25); close(hit.barycentric.y,0.25); close(hit.barycentric.z,0.5);
    assert!(cast(&mesh,Vec3::default(),Vec3::new(0.0,0.0,1.0),0.99).is_none());
    assert!(cast(&mesh,Vec3::default(),Vec3::new(0.0,0.0,1.0),1.0).is_some());
    let back = cast(&mesh,Vec3::new(0.0,0.0,2.0),Vec3::new(0.0,0.0,-1.0),1.0).unwrap();
    close(back.normal.z,1.0);
}

#[test]
fn pivot_rotation_nonuniform_reflection_and_flattening() {
    let mut mesh = mesh_at(&[0.0]); mesh.set_pivot(Vec3::new(0.0,0.0,2.0));
    let mut transform = Transform::new(); transform.set_scale(Vec3::new(-2.0,3.0,4.0));
    transform.set_position(Vec3::new(0.0,0.0,10.0));
    let hit = raycast(&mesh,&transform,Vec3::default(),Vec3::new(0.0,0.0,1.0),2.0).unwrap().unwrap();
    close(hit.distance,2.0); close(hit.normal.z,-1.0);
    mesh.set_pivot(Vec3::default()); transform.set_position(Vec3::new(2.0,0.0,0.0));
    transform.set_scale(Vec3::new(2.0,3.0,0.0));
    transform.rotate_yaw_by(Angle::degrees(90.0));
    let hit = raycast(&mesh,&transform,Vec3::new(5.0,0.0,0.0),Vec3::new(-1.0,0.0,0.0),10.0).unwrap().unwrap();
    close(hit.distance,3.0); close(hit.normal.x,1.0);
    transform.set_scale(Vec3::new(0.0,0.0,0.0));
    assert!(raycast(&mesh,&transform,Vec3::new(5.0,0.0,0.0),Vec3::new(-1.0,0.0,0.0),10.0).unwrap().is_none());
}

#[test]
fn edges_origin_parallel_and_extreme_direction_sizes() {
    let mesh = mesh_at(&[1.0]);
    for d in [f32::MIN_POSITIVE,1.0,f32::MAX] {
        close(cast(&mesh,Vec3::default(),Vec3::new(0.0,0.0,d),f32::INFINITY).unwrap().distance,1.0);
    }
    assert!(cast(&mesh,Vec3::new(0.0,0.0,1.0),Vec3::new(0.0,0.0,1.0),0.0).is_some());
    assert!(cast(&mesh,Vec3::new(0.0,1.0,0.0),Vec3::new(0.0,0.0,1.0),2.0).is_some());
    assert!(cast(&mesh,Vec3::default(),Vec3::new(1.0,0.0,0.0),f32::INFINITY).is_none());
    assert!(cast(&mesh,Vec3::default(),Vec3::new(0.0,0.0,-1.0),f32::INFINITY).is_none());
    // A tiny nonzero component must not be mistaken for an axis-parallel ray.
    let mut far = mesh_at(&[1.0e8]);
    for v in far.vertices_mut() { v.position.x += 10.0; }
    assert!(cast(&far,Vec3::default(),Vec3::new(1.0e-7,0.0,1.0),f32::INFINITY).is_some());
}

#[test]
fn geometry_edits_and_invalid_inputs() {
    let mut mesh = mesh_at(&[1.0]);
    close(cast(&mesh,Vec3::default(),Vec3::new(0.0,0.0,1.0),10.0).unwrap().distance,1.0);
    for v in mesh.vertices_mut() { v.position.z = 3.0; }
    close(cast(&mesh,Vec3::default(),Vec3::new(0.0,0.0,1.0),10.0).unwrap().distance,3.0);
    mesh.indices_mut()[0] = 99;
    assert!(raycast(&mesh,&Transform::new(),Vec3::default(),Vec3::new(0.0,0.0,1.0),10.0).is_err());
    mesh.indices_mut()[0] = 0;
    assert!(cast(&mesh,Vec3::default(),Vec3::new(0.0,0.0,1.0),10.0).is_some());
    for (o,d,limit) in [(Vec3::default(),Vec3::default(),1.0),(Vec3::new(f32::NAN,0.0,0.0),Vec3::new(0.0,0.0,1.0),1.0),
        (Vec3::default(),Vec3::new(f32::INFINITY,0.0,1.0),1.0),(Vec3::default(),Vec3::new(0.0,0.0,1.0),-1.0),
        (Vec3::default(),Vec3::new(0.0,0.0,1.0),f32::NAN)] {
        assert!(raycast(&mesh,&Transform::new(),o,d,limit).is_err());
    }
    let mut transform = Transform::new(); transform.set_position(Vec3::new(f32::INFINITY,0.0,0.0));
    assert!(raycast(&mesh,&transform,Vec3::default(),Vec3::new(0.0,0.0,1.0),1.0).is_err());
    let mut empty = Mesh::new(vec![],vec![]); empty.set_pivot(Vec3::default());
    assert!(cast(&empty,Vec3::default(),Vec3::new(0.0,0.0,1.0),1.0).is_none());
}

#[test]
fn recursive_bvh_agrees_with_individual_triangles() {
    let depths: Vec<_> = (1..100).rev().map(|v| v as f32 * 0.5).collect();
    let mesh = mesh_at(&depths);
    for x in -16..17 {
        let direction = Vec3::new(x as f32 * 0.02,0.0,1.0);
        let accelerated = cast(&mesh,Vec3::default(),direction,100.0);
        let nearest = depths.iter().enumerate().filter_map(|(id,&z)| {
            cast(&mesh_at(&[z]),Vec3::default(),direction,100.0).map(|h| (id,h))
        }).min_by(|a,b| a.1.distance.total_cmp(&b.1.distance));
        assert_eq!(accelerated.is_some(),nearest.is_some());
        if let (Some(a),Some((id,b))) = (accelerated,nearest) { close(a.distance,b.distance); assert_eq!(a.triangle_index,id as u32); }
    }
}
