"""Left/Right moves a cube through a centre-screen ray; Escape exits."""
from oxide import (AppConfig, Game, Camera, ContentManager, Mesh, Material, Color,
                   DirectionalLight, Keyboard, Keys, Transform, Vec2, Vec3, Angle, raycast_world)
from oxide.graphics import Environment


class Raycasting(Game):
    def __init__(self):
        super().__init__()
        self.mesh = ContentManager().load(Mesh, "assets/blender_cube.glb")
        self.transform = Transform()
        self.camera = Camera()
        self.camera.position = Vec3(0,0,5)
        self.blue = Material.solid(Color.rgb(0.1,0.35,0.8))
        self.gold = Material.solid(Color.rgb(1,0.65,0.1))
        self.light = DirectionalLight(Vec3(-0.5,-1,-0.5),Color.WHITE,2)
        self.environment = Environment(Color.WHITE,0.2,None,0,None,Color.rgb(0.02,0.03,0.05))
        self.hit = None

    def update(self, time):
        keys = Keyboard.get_state()
        if keys.is_key_pressed(Keys.ESCAPE):
            self.exit()
        movement = int(keys.is_key_down(Keys.RIGHT)) - int(keys.is_key_down(Keys.LEFT))
        self.transform.translate_by(Vec3(movement*2*time.delta_seconds,0,0))
        self.transform.rotate_yaw_by(Angle.from_radians(time.delta_seconds*0.5))
        # Query logic needs no renderer or scene registration.
        self.hit = raycast_world(self.camera.position,Vec3(0,0,-1),20)

    def draw(self, graphics):
        graphics.set_environment(self.environment)
        graphics.add_light(self.light)
        screen = graphics.full_rect
        graphics.bind_camera(self.camera,screen)
        graphics.draw_mesh(self.mesh,self.gold if self.hit and self.hit.instance_id==1 else self.blue,self.transform,instance_id=1)
        wall=Transform(position=Vec3(0,0,-4),scale=Vec3(5,3,0.3))
        graphics.draw_mesh(self.mesh,self.blue,wall,instance_id=2)
        graphics.draw_text("+",Vec2(screen.width*0.5-5,screen.height*0.5-10),Color.WHITE)
        status = f"{'Enemy' if self.hit.instance_id==1 else 'World wall'}: {self.hit.distance:.2f} units | triangle {self.hit.triangle_index}" if self.hit else "Miss"
        graphics.draw_text(f"Left/Right: move cube | Escape: quit\nOpen ray: 20 world units\n{status}",Vec2(24,24),Color.WHITE)


if __name__ == "__main__":
    Raycasting().run(AppConfig(title="Oxide Raycasting",width=900,height=600))
