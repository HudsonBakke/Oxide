use oxide::{
    app::{self, Game, GameTime},
    graphics::{Camera, Color, DirectionalLight, Graphics, Material, Mesh, Vertex},
    input::{Keyboard, Keys, Mouse, MouseButton},
    math::{Angle, Quaternion, Transform, Vec2, Vec3},
};

pub struct MyGame {
    cube_mesh: Mesh,
    cube_transform: Transform,
    cube_material: Material,
    light: DirectionalLight,
    camera: Camera,
    camera_pitch: f32,
    camera_yaw: f32,
    captured: bool,
}

impl MyGame {
    pub fn new() -> Self {
        let mut camera = Camera::new();
        camera.set_position(Vec3::new(0.0, 0.0, 5.0));

        Self {
            cube_mesh: create_cube(),
            cube_transform: Transform::new(),
            cube_material: Material::solid(Color::rgb(1.0, 0.0, 0.0)),
            light: DirectionalLight::new(
                Vec3::new(-0.5, -0.5, -0.5),
                Color::WHITE,
                2.0,
            )
            .unwrap(),
            camera,
            camera_pitch: 0.0,
            camera_yaw: 0.0,
            captured: false,
        }
    }
}

impl Game for MyGame {
    fn initialize(&mut self) {
        app::set_window_name("MyGame | Click to capture · WASD to move · Esc to release");
    }

    fn update(&mut self, time: &GameTime) {
        let keyboard = Keyboard::get_state();
        let mouse = Mouse::get_state();

        if mouse.is_button_pressed(MouseButton::Left) && !self.captured {
            self.captured = true;
            app::set_cursor_visible(false);
            app::set_cursor_grabbed(true);
        }

        if keyboard.is_key_pressed(Keys::Escape) {
            if self.captured {
                self.captured = false;
                app::set_cursor_grabbed(false);
                app::set_cursor_visible(true);
            } else {
                app::exit();
            }
            return;
        }

        if self.captured {
            self.camera_yaw -= mouse.delta().x * 0.0025;
            self.camera_pitch = (self.camera_pitch - mouse.delta().y * 0.0025).clamp(
                -std::f32::consts::FRAC_PI_2 + 0.01,
                std::f32::consts::FRAC_PI_2 - 0.01,
            );
        }

        self.camera.set_euler(
            Angle::radians(self.camera_pitch),
            Angle::radians(self.camera_yaw),
            Angle::ZERO,
        );

        let rotation = Quaternion::from_euler(
            Angle::ZERO,
            Angle::radians(self.camera_yaw),
            Angle::ZERO,
        );
        let forward = rotation.rotate_vector(Vec3::new(0.0, 0.0, -1.0));
        let right = rotation.rotate_vector(Vec3::new(1.0, 0.0, 0.0));

        let mut movement = Vec3::default();
        if keyboard.is_key_down(Keys::W) {
            movement = movement + forward;
        }
        if keyboard.is_key_down(Keys::S) {
            movement = movement - forward;
        }
        if keyboard.is_key_down(Keys::D) {
            movement = movement + right;
        }
        if keyboard.is_key_down(Keys::A) {
            movement = movement - right;
        }
        if keyboard.is_key_down(Keys::Space) {
            movement = movement + Vec3::new(0.0, 1.0, 0.0);
        }
        if keyboard.is_key_down(Keys::LeftShift) || keyboard.is_key_down(Keys::RightShift) {
            movement = movement - Vec3::new(0.0, 1.0, 0.0);
        }

        if movement.length() > 0.0 {
            self.camera
                .translate_by(movement.normalized() * (5.0 * time.delta_seconds() as f32));
        }
    }

    fn draw(&mut self, graphics: &mut Graphics) {
        graphics
            .bind_camera(&self.camera, graphics.full_rect())
            .unwrap();
        graphics.add_light(&self.light);
        graphics
            .draw_mesh(
                &self.cube_mesh,
                &self.cube_material,
                &self.cube_transform,
            )
            .unwrap();
    }
}

fn create_cube() -> Mesh {
    let mut vertices = Vec::new();
    let mut indices = Vec::new();
    let faces = [
        (
            Vec3::new(0.0, 0.0, 1.0),
            Vec3::new(1.0, 0.0, 0.0),
            Vec3::new(0.0, 1.0, 0.0),
        ),
        (
            Vec3::new(0.0, 0.0, -1.0),
            Vec3::new(-1.0, 0.0, 0.0),
            Vec3::new(0.0, 1.0, 0.0),
        ),
        (
            Vec3::new(1.0, 0.0, 0.0),
            Vec3::new(0.0, 0.0, -1.0),
            Vec3::new(0.0, 1.0, 0.0),
        ),
        (
            Vec3::new(-1.0, 0.0, 0.0),
            Vec3::new(0.0, 0.0, 1.0),
            Vec3::new(0.0, 1.0, 0.0),
        ),
        (
            Vec3::new(0.0, 1.0, 0.0),
            Vec3::new(1.0, 0.0, 0.0),
            Vec3::new(0.0, 0.0, -1.0),
        ),
        (
            Vec3::new(0.0, -1.0, 0.0),
            Vec3::new(1.0, 0.0, 0.0),
            Vec3::new(0.0, 0.0, 1.0),
        ),
    ];

    for (normal, right, up) in faces {
        let start = vertices.len() as u32;
        for (x, y) in [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)] {
            vertices.push(Vertex::new(
                (normal + right * x + up * y) * 0.5,
                normal,
                Vec2::new((x + 1.0) * 0.5, (y + 1.0) * 0.5),
            ));
        }
        indices.extend_from_slice(&[
            start,
            start + 2,
            start + 1,
            start,
            start + 3,
            start + 2,
        ]);
    }

    Mesh::new(vertices, indices)
}
