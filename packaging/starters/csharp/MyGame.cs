using System;

using Oxide.App;
using Oxide.Graphics;
using Oxide.Input;
using Oxide.Math;

namespace MyGame;

public class MyGame : Game
{
    private readonly Mesh _cubeMesh;
    private readonly Transform _cubeTransform;
    private readonly Material _cubeMaterial;
    private readonly DirectionalLight _light;
    private readonly Camera _camera;

    private float _cameraPitch;
    private float _cameraYaw;
    private bool _captured;

    public MyGame()
    {
        _cubeMesh = CreateCube();
        _cubeTransform = new Transform();
        _cubeMaterial = Material.Solid(Color.Red);
        _light = new DirectionalLight(
            new Vec3(-0.5f, -0.5f, -0.5f),
            Color.White,
            2.0f
        );
        _camera = new Camera
        {
            Position = new Vec3(0, 0, 5),
        };
    }

    protected override void Initialize()
    {
        SetWindowName("MyGame | Click to capture · WASD to move · Esc to release");
    }

    protected override void Update(GameTime time)
    {
        var keyboard = Keyboard.GetState();
        var mouse = Mouse.GetState();

        if (mouse.IsButtonPressed(MouseButtons.Left) && !_captured)
        {
            _captured = true;
            SetCursorVisible(false);
            SetCursorGrabbed(true);
        }

        if (keyboard.IsKeyPressed(Keys.Escape))
        {
            if (_captured)
            {
                _captured = false;
                SetCursorGrabbed(false);
                SetCursorVisible(true);
            }
            else
            {
                Exit();
            }

            return;
        }

        if (_captured)
        {
            _cameraYaw -= mouse.Delta.X * 0.0025f;
            _cameraPitch = Math.Clamp(
                _cameraPitch - mouse.Delta.Y * 0.0025f,
                -MathF.PI / 2 + 0.01f,
                MathF.PI / 2 - 0.01f
            );
        }

        _camera.SetEuler(
            Angle.Radians(_cameraPitch),
            Angle.Radians(_cameraYaw),
            Angle.Zero
        );

        Quaternion rotation = Quaternion.FromEuler(
            Angle.Zero,
            Angle.Radians(_cameraYaw),
            Angle.Zero
        );
        Vec3 forward = rotation.RotateVector(new Vec3(0, 0, -1));
        Vec3 right = rotation.RotateVector(new Vec3(1, 0, 0));

        Vec3 movement = new();
        if (keyboard.IsKeyDown(Keys.W)) movement += forward;
        if (keyboard.IsKeyDown(Keys.S)) movement -= forward;
        if (keyboard.IsKeyDown(Keys.D)) movement += right;
        if (keyboard.IsKeyDown(Keys.A)) movement -= right;
        if (keyboard.IsKeyDown(Keys.Space)) movement += new Vec3(0, 1, 0);
        if (keyboard.IsKeyDown(Keys.LeftShift) || keyboard.IsKeyDown(Keys.RightShift))
            movement -= new Vec3(0, 1, 0);

        if (movement.Length > 0)
        {
            _camera.TranslateBy(
                movement.Normalized() * (5.0f * (float)time.DeltaSeconds)
            );
        }
    }

    protected override void Draw(Graphics graphics)
    {
        graphics.BindCamera(_camera, graphics.FullRect);
        graphics.AddLight(_light);
        graphics.DrawMesh(_cubeMesh, _cubeMaterial, _cubeTransform);
    }

    private static Mesh CreateCube()
    {
        var vertices = new List<Vertex>();
        var indices = new List<uint>();

        (Vec3 normal, Vec3 right, Vec3 up)[] faces =
        [
            (new(0, 0, 1), new(1, 0, 0), new(0, 1, 0)),
            (new(0, 0, -1), new(-1, 0, 0), new(0, 1, 0)),
            (new(1, 0, 0), new(0, 0, -1), new(0, 1, 0)),
            (new(-1, 0, 0), new(0, 0, 1), new(0, 1, 0)),
            (new(0, 1, 0), new(1, 0, 0), new(0, 0, -1)),
            (new(0, -1, 0), new(1, 0, 0), new(0, 0, 1)),
        ];

        foreach (var (normal, right, up) in faces)
        {
            uint start = (uint)vertices.Count;
            (float x, float y)[] corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)];

            foreach (var (x, y) in corners)
            {
                vertices.Add(new Vertex(
                    (normal + right * x + up * y) * 0.5f,
                    normal,
                    new Vec2((x + 1) * 0.5f, (y + 1) * 0.5f)
                ));
            }

            indices.AddRange(
            [
                start, start + 2, start + 1,
                start, start + 3, start + 2,
            ]);
        }

        return new Mesh([.. vertices], [.. indices]);
    }
}
