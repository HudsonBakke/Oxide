use super::*;
#[test]
fn affine_bounds_match_the_eight_corner_oracle() {
    for i in 0..1000 {
        let mut t=Transform::new();
        t.set_position(Vec3::new(i as f32*0.3-100.0,-13.0,27.0));
        t.set_scale(Vec3::new(if i%3==0 {0.0} else {-2.3},1.7,0.003));
        t.rotate_yaw_by(crate::math::Angle::radians(i as f32*0.07));
        t.rotate_roll_by(crate::math::Angle::radians(i as f32*0.11));
        let matrix=t.matrix_around(Vec3::new(0.7,-2.0,3.0));
        let bounds=Aabb {min:Vec3::new(-2.0,-7.0,-0.3),max:Vec3::new(5.0,3.0,9.0)};
        let (low,high)=transformed_bounds(&bounds,&matrix);
        for x in [bounds.min.x,bounds.max.x] {for y in [bounds.min.y,bounds.max.y] {for z in [bounds.min.z,bounds.max.z] {
            let point=world(&matrix,Vec3::new(x,y,z));
            for axis in 0..3 {assert!(point[axis]>=low[axis] && point[axis]<=high[axis]);}
        }}}
    }
}
#[test]
fn inline_stack_spills_without_losing_lifo_order() {
    let mut stack=super::super::stack::QueryStack::new();
    for value in 0..500 {stack.push(value);}
    for expected in (0..500).rev() {assert_eq!(stack.pop(),Some(expected));}
    assert_eq!(stack.pop(),None);
}
