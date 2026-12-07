import math

from oxide.app import Game
from oxide.content import Material, Mesh, Vertex
from oxide.graphics import Camera, Color, DirectionalLight
from oxide.input import Keyboard, Keys, Mouse, MouseButtons
from oxide.math import Angle, Quaternion, Transform, Vec2, Vec3


class MyGame(Game):
    def __init__(self):
        super().__init__()

        self.cube_mesh = create_cube()
        self.cube_transform = Transform()
        self.cube_material = Material.solid(Color.rgb(1, 0, 0))
        self.light = DirectionalLight(
            Vec3(-0.5, -0.5, -0.5),
            Color.WHITE,
            2.0,
        )
        self.camera = Camera()
        self.camera.position = Vec3(0, 0, 5)
        self.camera_pitch = 0.0
        self.camera_yaw = 0.0
        self.captured = False

    def initialize(self):
        self.set_window_name(
            "MyGame | Click to capture · WASD to move · Esc to release"
        )

    def update(self, time):
        keyboard = Keyboard.get_state()
        mouse = Mouse.get_state()

        if mouse.is_button_pressed(MouseButtons.LEFT) and not self.captured:
            self.captured = True
            self.set_cursor_visible(False)
            self.set_cursor_grabbed(True)

        if keyboard.is_key_pressed(Keys.ESCAPE):
            if self.captured:
                self.captured = False
                self.set_cursor_grabbed(False)
                self.set_cursor_visible(True)
            else:
                self.exit()
            return

        if self.captured:
            self.camera_yaw -= mouse.delta.x * 0.0025
            self.camera_pitch = max(
                -math.pi / 2 + 0.01,
                min(math.pi / 2 - 0.01, self.camera_pitch - mouse.delta.y * 0.0025),
            )

        self.camera.set_euler(
            Angle.from_radians(self.camera_pitch),
            Angle.from_radians(self.camera_yaw),
            Angle.zero(),
        )

        rotation = Quaternion.from_euler(
            Angle.zero(),
            Angle.from_radians(self.camera_yaw),
            Angle.zero(),
        )
        forward = rotation.rotate_vector(Vec3(0, 0, -1))
        right = rotation.rotate_vector(Vec3(1, 0, 0))

        movement = Vec3()
        if keyboard.is_key_down(Keys.W):
            movement = movement + forward
        if keyboard.is_key_down(Keys.S):
            movement = movement - forward
        if keyboard.is_key_down(Keys.D):
            movement = movement + right
        if keyboard.is_key_down(Keys.A):
            movement = movement - right
        if keyboard.is_key_down(Keys.SPACE):
            movement = movement + Vec3(0, 1, 0)
        if keyboard.is_key_down(Keys.LEFT_SHIFT) or keyboard.is_key_down(
            Keys.RIGHT_SHIFT
        ):
            movement = movement - Vec3(0, 1, 0)

        if movement.length > 0:
            self.camera.translate_by(
                movement.normalized() * (5.0 * time.delta_seconds)
            )

    def draw(self, graphics):
        graphics.bind_camera(self.camera, graphics.full_rect)
        graphics.add_light(self.light)
        graphics.draw_mesh(
            self.cube_mesh,
            self.cube_material,
            self.cube_transform,
        )


def create_cube():
    vertices = []
    indices = []

    faces = [
        (Vec3(0, 0, 1), Vec3(1, 0, 0), Vec3(0, 1, 0)),
        (Vec3(0, 0, -1), Vec3(-1, 0, 0), Vec3(0, 1, 0)),
        (Vec3(1, 0, 0), Vec3(0, 0, -1), Vec3(0, 1, 0)),
        (Vec3(-1, 0, 0), Vec3(0, 0, 1), Vec3(0, 1, 0)),
        (Vec3(0, 1, 0), Vec3(1, 0, 0), Vec3(0, 0, -1)),
        (Vec3(0, -1, 0), Vec3(1, 0, 0), Vec3(0, 0, 1)),
    ]

    for normal, right, up in faces:
        start = len(vertices)
        for x, y in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            vertices.append(
                Vertex(
                    (normal + right * x + up * y) * 0.5,
                    normal,
                    Vec2((x + 1) * 0.5, (y + 1) * 0.5),
                )
            )
        indices.extend(
            [start, start + 2, start + 1, start, start + 3, start + 2]
        )

    return Mesh(vertices, indices)
