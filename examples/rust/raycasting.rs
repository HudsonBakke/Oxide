//! Left/Right moves a cube through a centre-screen picking ray; Escape exits.
use oxide::{app::{self, AppConfig, Game, GameTime}, collision::{raycast_world, WorldRayHit}, content::ContentManager,
    graphics::{Camera, Color, DirectionalLight, Environment, Graphics, Material, Mesh},
    input::{Keyboard, Keys}, math::{Angle, Transform, Vec2, Vec3}};

struct Raycasting {
    mesh: Mesh, transform: Transform, camera: Camera, blue: Material, gold: Material,
    light: DirectionalLight, environment: Environment, hit: Option<WorldRayHit>,
}
impl Raycasting {
    fn new() -> Self {
        let mut camera = Camera::new(); camera.set_position(Vec3::new(0.0,0.0,5.0));
        Self { mesh: ContentManager::new().load::<Mesh>("assets/blender_cube.glb").unwrap(),
            transform: Transform::new(), camera, blue: Material::solid(Color::rgb(0.1,0.35,0.8)),
            gold: Material::solid(Color::rgb(1.0,0.65,0.1)),
            light: DirectionalLight::new(Vec3::new(-0.5,-1.0,-0.5),Color::WHITE,2.0).unwrap(),
            environment: Environment::new(Color::WHITE,0.2,None,0.0,None,Color::rgb(0.02,0.03,0.05)).unwrap(), hit: None }
    }
}
impl Game for Raycasting {
    fn update(&mut self, time: &GameTime) {
        let keys = Keyboard::get_state(); let dt = time.delta_seconds() as f32;
        if keys.is_key_pressed(Keys::Escape) { app::exit(); }
        let movement = i32::from(keys.is_key_down(Keys::Right)) - i32::from(keys.is_key_down(Keys::Left));
        self.transform.translate_by(Vec3::new(movement as f32 * 2.0 * dt,0.0,0.0));
        self.transform.rotate_yaw_by(Angle::radians(dt * 0.5));
        // Query logic belongs in Update and needs no renderer or scene registration.
        self.hit = raycast_world(self.camera.position(),Vec3::new(0.0,0.0,-1.0),20.0).unwrap();
    }
    fn draw(&mut self, graphics: &mut Graphics) {
        graphics.set_environment(&self.environment); graphics.add_light(&self.light);
        let screen = graphics.full_rect(); graphics.bind_camera(&self.camera,screen).unwrap();
        graphics.draw_mesh_with_instance(&self.mesh,if self.hit.as_ref().is_some_and(|h| h.instance_id==1) { &self.gold } else { &self.blue },&self.transform,0.0,1).unwrap();
        // The same mesh asset represents two gameplay objects, distinguished by ID.
        let mut wall=Transform::new(); wall.set_position(Vec3::new(0.0,0.0,-4.0)); wall.set_scale(Vec3::new(5.0,3.0,0.3));
        graphics.draw_mesh_with_instance(&self.mesh,&self.blue,&wall,0.0,2).unwrap();
        graphics.draw_text("+",Vec2::new(screen.width*0.5-5.0,screen.height*0.5-10.0),Color::WHITE).unwrap();
        let status = self.hit.as_ref().map_or_else(|| "Miss".to_string(),|h| format!("{}: {:.2} units | triangle {}",if h.instance_id==1 {"Enemy"} else {"World wall"},h.hit.distance,h.hit.triangle_index));
        graphics.draw_text(&format!("Left/Right: move cube | Escape: quit\nOpen ray: 20 world units\n{status}"),Vec2::new(24.0,24.0),Color::WHITE).unwrap();
    }
}
fn main() -> Result<(), oxide::app::AppError> {
    app::run(Raycasting::new(),AppConfig {title:"Oxide Raycasting".into(),width:900,height:600})
}
