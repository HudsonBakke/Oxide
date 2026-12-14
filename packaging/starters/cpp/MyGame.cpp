#include "MyGame.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

using namespace Oxide::Graphics;
using namespace Oxide::Input;
using namespace Oxide::Math;

MyGame::MyGame()
    : cubeMesh_(CreateCube()),
      cubeMaterial_(Material::Solid(Color::Red)),
      light_(Vec3{-0.5f, -0.5f, -0.5f}, Color::White, 2.0f)
{
    camera_.SetPosition({0, 0, 5});
}

void MyGame::Initialize()
{
    SetWindowName("MyGame | Click to capture - WASD to move - Esc to release");
}

void MyGame::Update(Oxide::App::GameTime time)
{
    const KeyboardState keyboard = Keyboard::GetState();
    const MouseState mouse = Mouse::GetState();

    if (mouse.IsButtonPressed(MouseButtons::Left) && !captured_)
    {
        captured_ = true;
        SetCursorVisible(false);
        SetCursorGrabbed(true);
    }

    if (keyboard.IsKeyPressed(Keys::Escape))
    {
        if (captured_)
        {
            captured_ = false;
            SetCursorGrabbed(false);
            SetCursorVisible(true);
        }
        else
        {
            Exit();
        }
        return;
    }

    if (captured_)
    {
        cameraYaw_ -= mouse.Delta().X * 0.0025f;
        cameraPitch_ = std::clamp(
            cameraPitch_ - mouse.Delta().Y * 0.0025f,
            -1.57079632679f + 0.01f,
            1.57079632679f - 0.01f);
    }

    camera_.SetEuler(Angle::Radians(cameraPitch_), Angle::Radians(cameraYaw_), Angle::Zero);
    const Quaternion rotation = Quaternion::FromEuler(Angle::Zero, Angle::Radians(cameraYaw_), Angle::Zero);
    const Vec3 forward = rotation.RotateVector({0, 0, -1});
    const Vec3 right = rotation.RotateVector({1, 0, 0});

    Vec3 movement;
    if (keyboard.IsKeyDown(Keys::W)) movement += forward;
    if (keyboard.IsKeyDown(Keys::S)) movement -= forward;
    if (keyboard.IsKeyDown(Keys::D)) movement += right;
    if (keyboard.IsKeyDown(Keys::A)) movement -= right;
    if (keyboard.IsKeyDown(Keys::Space)) movement += {0, 1, 0};
    if (keyboard.IsKeyDown(Keys::LeftShift) || keyboard.IsKeyDown(Keys::RightShift)) movement -= {0, 1, 0};

    if (movement.Length() > 0)
        camera_.TranslateBy(movement.Normalized() * (5.0f * static_cast<float>(time.DeltaSeconds)));
}

void MyGame::Draw(Graphics& graphics)
{
    graphics.BindCamera(camera_, graphics.FullRect());
    graphics.AddLight(light_);
    graphics.DrawMesh(cubeMesh_, cubeMaterial_, cubeTransform_);
}

Mesh MyGame::CreateCube()
{
    std::vector<Vertex> vertices;
    std::vector<std::uint32_t> indices;
    const struct { Vec3 normal; Vec3 right; Vec3 up; } faces[] = {
        {{0, 0, 1}, {1, 0, 0}, {0, 1, 0}},
        {{0, 0, -1}, {-1, 0, 0}, {0, 1, 0}},
        {{1, 0, 0}, {0, 0, -1}, {0, 1, 0}},
        {{-1, 0, 0}, {0, 0, 1}, {0, 1, 0}},
        {{0, 1, 0}, {1, 0, 0}, {0, 0, -1}},
        {{0, -1, 0}, {1, 0, 0}, {0, 0, 1}},
    };
    const Vec2 corners[] = {{-1, -1}, {1, -1}, {1, 1}, {-1, 1}};

    for (const auto& face : faces)
    {
        const auto start = static_cast<std::uint32_t>(vertices.size());
        for (const Vec2 corner : corners)
        {
            vertices.emplace_back(
                (face.normal + face.right * corner.X + face.up * corner.Y) * 0.5f,
                face.normal,
                Vec2{(corner.X + 1) * 0.5f, (corner.Y + 1) * 0.5f});
        }
        indices.insert(indices.end(), {start, start + 2, start + 1, start, start + 3, start + 2});
    }
    return Mesh(vertices, indices);
}
