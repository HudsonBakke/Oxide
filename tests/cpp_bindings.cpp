// Compile and link the public C++ binding surface without requiring assets at runtime.
#include "../include/oxide.hpp"

using namespace Oxide::Content;
using namespace Oxide::Graphics;
using namespace Oxide::Math;

void compile_binding_surface(ContentManager& content, Graphics& graphics, const Texture& baseTexture)
{
    auto texture = content.Load<Texture>("texture.png");
    auto mesh = content.Load<Mesh>("model.glb", "Cube");
    auto loadedMaterial = content.Load<Material>("model.glb", "Material");

    Material material(baseTexture);
    material.SetNormalTexture(texture);
    material.SetNormalStrength(1.0f);
    material.SetBaseColor(Color::White);
    material.SetMetallic(0.25f);
    material.SetRoughness(0.75f);
    material.SetEmissiveColor(Color::Red);
    material.SetEmissiveStrength(2.0f);

    PointLight point({0, 2, 0}, Color::White, 4.0f);
    SpotLight spot({0, 2, 0}, {0, -1, 0}, Angle::Degrees(30), Color::White, 4.0f);
    graphics.SetExposure(1.0f);
    graphics.AddLight(point);
    graphics.AddLight(spot);
    graphics.DrawMesh(mesh, loadedMaterial, Transform{}, 0.25f, 42);
    graphics.ClearLights();
}

int main()
{
    return 0;
}
