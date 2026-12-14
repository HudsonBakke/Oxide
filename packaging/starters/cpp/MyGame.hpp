#pragma once

#include <oxide.hpp>

class MyGame : public Oxide::App::Game
{
public:
    MyGame();

protected:
    void Initialize() override;
    void Update(Oxide::App::GameTime time) override;
    void Draw(Oxide::Graphics::Graphics& graphics) override;

private:
    static Oxide::Graphics::Mesh CreateCube();

    Oxide::Graphics::Mesh cubeMesh_;
    Oxide::Math::Transform cubeTransform_;
    Oxide::Graphics::Material cubeMaterial_;
    Oxide::Graphics::DirectionalLight light_;
    Oxide::Graphics::Camera camera_;
    float cameraPitch_ = 0;
    float cameraYaw_ = 0;
    bool captured_ = false;
};
