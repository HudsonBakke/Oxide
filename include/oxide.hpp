#ifndef OXIDE_HPP
#define OXIDE_HPP

#include <oxide.h>

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <exception>
#include <filesystem>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <utility>
#include <vector>

namespace Oxide
{
namespace App { class Game; }
namespace Content { class ContentManager; }

class OxideException : public std::runtime_error
{
public:
    explicit OxideException(OxideStatus status)
        : std::runtime_error(oxide_last_error_message()), status_(status) {}

    [[nodiscard]] OxideStatus Status() const noexcept { return status_; }

private:
    OxideStatus status_;
};

namespace Detail
{
inline void Check(OxideStatus status)
{
    if (status != OXIDE_STATUS_OK) throw OxideException(status);
}
}

namespace Math
{
struct Vec2
{
    float X = 0;
    float Y = 0;

    constexpr Vec2() = default;
    constexpr Vec2(float x, float y) : X(x), Y(y) {}
    [[nodiscard]] float Length() const { return std::sqrt(X * X + Y * Y); }
    [[nodiscard]] Vec2 Normalized() const
    {
        const float length = Length();
        return length == 0 ? Vec2{} : *this / length;
    }
    [[nodiscard]] constexpr float Dot(Vec2 other) const { return X * other.X + Y * other.Y; }
    [[nodiscard]] constexpr OxideVec2 Native() const { return {X, Y}; }

    friend constexpr Vec2 operator+(Vec2 a, Vec2 b) { return {a.X + b.X, a.Y + b.Y}; }
    friend constexpr Vec2 operator-(Vec2 a, Vec2 b) { return {a.X - b.X, a.Y - b.Y}; }
    friend constexpr Vec2 operator*(Vec2 value, float scalar) { return {value.X * scalar, value.Y * scalar}; }
    friend constexpr Vec2 operator*(float scalar, Vec2 value) { return value * scalar; }
    friend constexpr Vec2 operator/(Vec2 value, float scalar) { return {value.X / scalar, value.Y / scalar}; }
};

struct Vec3
{
    float X = 0;
    float Y = 0;
    float Z = 0;

    constexpr Vec3() = default;
    constexpr Vec3(float x, float y, float z) : X(x), Y(y), Z(z) {}
    explicit constexpr Vec3(OxideVec3 value) : X(value.x), Y(value.y), Z(value.z) {}
    [[nodiscard]] float Length() const { return std::sqrt(X * X + Y * Y + Z * Z); }
    [[nodiscard]] Vec3 Normalized() const
    {
        const float length = Length();
        return length == 0 ? Vec3{} : *this / length;
    }
    [[nodiscard]] constexpr float Dot(Vec3 other) const { return X * other.X + Y * other.Y + Z * other.Z; }
    [[nodiscard]] constexpr Vec3 Cross(Vec3 other) const
    {
        return {Y * other.Z - Z * other.Y, Z * other.X - X * other.Z, X * other.Y - Y * other.X};
    }
    [[nodiscard]] constexpr OxideVec3 Native() const { return {X, Y, Z}; }

    Vec3& operator+=(Vec3 other) { X += other.X; Y += other.Y; Z += other.Z; return *this; }
    Vec3& operator-=(Vec3 other) { X -= other.X; Y -= other.Y; Z -= other.Z; return *this; }
    friend constexpr Vec3 operator+(Vec3 a, Vec3 b) { return {a.X + b.X, a.Y + b.Y, a.Z + b.Z}; }
    friend constexpr Vec3 operator-(Vec3 a, Vec3 b) { return {a.X - b.X, a.Y - b.Y, a.Z - b.Z}; }
    friend constexpr Vec3 operator*(Vec3 value, float scalar) { return {value.X * scalar, value.Y * scalar, value.Z * scalar}; }
    friend constexpr Vec3 operator*(float scalar, Vec3 value) { return value * scalar; }
    friend constexpr Vec3 operator/(Vec3 value, float scalar) { return {value.X / scalar, value.Y / scalar, value.Z / scalar}; }
};

class Angle
{
public:
    constexpr Angle() = default;
    [[nodiscard]] static constexpr Angle Radians(float value) { return Angle(value); }
    [[nodiscard]] static constexpr Angle Degrees(float value) { return Angle(value * 0.01745329251994329577f); }
    [[nodiscard]] constexpr float AsRadians() const { return radians_; }
    [[nodiscard]] constexpr float AsDegrees() const { return radians_ * 57.295779513082320876f; }
    [[nodiscard]] constexpr OxideAngle Native() const { return {radians_}; }
    static const Angle Zero;

private:
    explicit constexpr Angle(float radians) : radians_(radians) {}
    float radians_ = 0;
};
inline const Angle Angle::Zero{};

struct Quaternion
{
    float X = 0;
    float Y = 0;
    float Z = 0;
    float W = 1;

    constexpr Quaternion() = default;
    constexpr Quaternion(float x, float y, float z, float w) : X(x), Y(y), Z(z), W(w) {}
    explicit constexpr Quaternion(OxideQuaternion value) : X(value.x), Y(value.y), Z(value.z), W(value.w) {}
    [[nodiscard]] Quaternion Normalized() const
    {
        const float length = std::sqrt(X * X + Y * Y + Z * Z + W * W);
        return length == 0 ? Quaternion{} : Quaternion{X / length, Y / length, Z / length, W / length};
    }
    [[nodiscard]] Vec3 RotateVector(Vec3 vector) const
    {
        const Vec3 q{X, Y, Z};
        const Vec3 t = q.Cross(vector) * 2.0f;
        return vector + t * W + q.Cross(t);
    }
    [[nodiscard]] static Quaternion FromAxisAngle(Vec3 axis, Angle angle)
    {
        axis = axis.Normalized();
        const float half = angle.AsRadians() * 0.5f;
        const float sine = std::sin(half);
        return {axis.X * sine, axis.Y * sine, axis.Z * sine, std::cos(half)};
    }
    [[nodiscard]] static Quaternion FromEuler(Angle pitch, Angle yaw, Angle roll)
    {
        return (FromAxisAngle({0, 1, 0}, yaw) * FromAxisAngle({1, 0, 0}, pitch) *
                FromAxisAngle({0, 0, 1}, roll)).Normalized();
    }
    [[nodiscard]] constexpr OxideQuaternion Native() const { return {X, Y, Z, W}; }
    friend constexpr Quaternion operator*(Quaternion a, Quaternion b)
    {
        return {a.W*b.X + a.X*b.W + a.Y*b.Z - a.Z*b.Y,
                a.W*b.Y - a.X*b.Z + a.Y*b.W + a.Z*b.X,
                a.W*b.Z + a.X*b.Y - a.Y*b.X + a.Z*b.W,
                a.W*b.W - a.X*b.X - a.Y*b.Y - a.Z*b.Z};
    }
};

struct Transform
{
    Vec3 Position{};
    Quaternion Rotation{};
    Vec3 Scale{1, 1, 1};

    void TranslateBy(Vec3 translation) { Position += translation; }
    void SetEuler(Angle pitch, Angle yaw, Angle roll) { Rotation = Quaternion::FromEuler(pitch, yaw, roll); }
    [[nodiscard]] OxideTransform Native() const { return {Position.Native(), Rotation.Normalized().Native(), Scale.Native()}; }
};
}

namespace Graphics
{
class Material;

using Math::Angle;
using Math::Quaternion;
using Math::Transform;
using Math::Vec2;
using Math::Vec3;

struct Color
{
    float R = 0;
    float G = 0;
    float B = 0;
    float A = 1;
    constexpr Color() = default;
    constexpr Color(float r, float g, float b, float a = 1) : R(r), G(g), B(b), A(a) {}
    explicit constexpr Color(OxideColor value) : R(value.r), G(value.g), B(value.b), A(value.a) {}
    [[nodiscard]] static constexpr Color Rgb(float r, float g, float b) { return {r, g, b, 1}; }
    [[nodiscard]] constexpr OxideColor Native() const { return {R, G, B, A}; }
    static const Color Black;
    static const Color White;
    static const Color Red;
};
inline const Color Color::Black{0, 0, 0};
inline const Color Color::White{1, 1, 1};
inline const Color Color::Red{1, 0, 0};

class Texture
{
public:
    [[nodiscard]] static Texture FromRgba(
        std::uint32_t width, std::uint32_t height, const std::vector<std::uint8_t>& pixels)
    {
        OxideTextureHandle handle{};
        Detail::Check(oxide_texture_create_rgba(
            width, height, pixels.data(), pixels.size(), &handle));
        return Texture(handle);
    }
    [[nodiscard]] static Texture Solid(Color color)
    {
        OxideTextureHandle handle{};
        Detail::Check(oxide_texture_solid(color.Native(), &handle));
        return Texture(handle);
    }
    ~Texture() { Reset(); }
    Texture(const Texture&) = delete;
    Texture& operator=(const Texture&) = delete;
    Texture(Texture&& other) noexcept
        : handle_(std::exchange(other.handle_, OxideTextureHandle{})) {}
    Texture& operator=(Texture&& other) noexcept
    {
        if (this != &other)
        {
            Reset();
            handle_ = std::exchange(other.handle_, OxideTextureHandle{});
        }
        return *this;
    }
    [[nodiscard]] std::uint32_t Width() const
    {
        std::uint32_t value{};
        Detail::Check(oxide_texture_width(handle_, &value));
        return value;
    }
    [[nodiscard]] std::uint32_t Height() const
    {
        std::uint32_t value{};
        Detail::Check(oxide_texture_height(handle_, &value));
        return value;
    }
    [[nodiscard]] OxideTextureHandle Handle() const noexcept { return handle_; }

private:
    friend class Oxide::Content::ContentManager;
    friend class Material;
    explicit Texture(OxideTextureHandle handle) : handle_(handle) {}
    void Reset() noexcept
    {
        if (handle_.value != 0) { oxide_texture_destroy(handle_); handle_ = {}; }
    }
    OxideTextureHandle handle_{};
};

struct Vertex
{
    Vec3 Position;
    Vec3 Normal;
    Vec2 TextureCoordinate;
    constexpr Vertex(Vec3 position, Vec3 normal, Vec2 textureCoordinate)
        : Position(position), Normal(normal), TextureCoordinate(textureCoordinate) {}
    [[nodiscard]] constexpr OxideVertex Native() const
    {
        return {Position.Native(), Normal.Native(), TextureCoordinate.Native(), {1, 0, 0, 1}};
    }
};

class Mesh
{
public:
    Mesh(const std::vector<Vertex>& vertices, const std::vector<std::uint32_t>& indices)
    {
        std::vector<OxideVertex> native;
        native.reserve(vertices.size());
        for (const Vertex& vertex : vertices) native.push_back(vertex.Native());
        Detail::Check(oxide_mesh_create(native.data(), native.size(), indices.data(), indices.size(), &handle_));
    }
    ~Mesh() { Reset(); }
    Mesh(const Mesh&) = delete;
    Mesh& operator=(const Mesh&) = delete;
    Mesh(Mesh&& other) noexcept : handle_(std::exchange(other.handle_, OxideMeshHandle{})) {}
    Mesh& operator=(Mesh&& other) noexcept
    {
        if (this != &other) { Reset(); handle_ = std::exchange(other.handle_, OxideMeshHandle{}); }
        return *this;
    }
    [[nodiscard]] OxideMeshHandle Handle() const noexcept { return handle_; }

private:
    friend class Oxide::Content::ContentManager;
    explicit Mesh(OxideMeshHandle handle) : handle_(handle) {}
    void Reset() noexcept { if (handle_.value != 0) { oxide_mesh_destroy(handle_); handle_ = {}; } }
    OxideMeshHandle handle_{};
};

class Material
{
public:
    explicit Material(const Texture& baseTexture)
    {
        Detail::Check(oxide_material_create(baseTexture.Handle(), &handle_));
    }
    [[nodiscard]] static Material Solid(Color color)
    {
        OxideMaterialHandle handle{};
        Detail::Check(oxide_material_solid(color.Native(), &handle));
        return Material(handle);
    }
    ~Material() { Reset(); }
    Material(const Material&) = delete;
    Material& operator=(const Material&) = delete;
    Material(Material&& other) noexcept : handle_(std::exchange(other.handle_, OxideMaterialHandle{})) {}
    Material& operator=(Material&& other) noexcept
    {
        if (this != &other) { Reset(); handle_ = std::exchange(other.handle_, OxideMaterialHandle{}); }
        return *this;
    }
    [[nodiscard]] OxideMaterialHandle Handle() const noexcept { return handle_; }
    [[nodiscard]] Texture BaseTexture() const
    {
        OxideTextureHandle value{};
        Detail::Check(oxide_material_base_texture(handle_, &value));
        return Texture(value);
    }
    [[nodiscard]] Texture NormalTexture() const
    {
        OxideTextureHandle value{};
        Detail::Check(oxide_material_normal_texture(handle_, &value));
        return Texture(value);
    }
    void SetNormalTexture(const Texture& value)
    {
        Detail::Check(oxide_material_set_normal_texture(handle_, value.Handle()));
    }
    [[nodiscard]] float NormalStrength() const
    {
        float value{}; Detail::Check(oxide_material_get_normal_strength(handle_, &value)); return value;
    }
    void SetNormalStrength(float value) { Detail::Check(oxide_material_set_normal_strength(handle_, value)); }
    [[nodiscard]] Color BaseColor() const
    {
        OxideColor value{}; Detail::Check(oxide_material_get_base_color(handle_, &value)); return Color(value);
    }
    void SetBaseColor(Color value) { Detail::Check(oxide_material_set_base_color(handle_, value.Native())); }
    [[nodiscard]] float Metallic() const
    {
        float value{}; Detail::Check(oxide_material_get_metallic(handle_, &value)); return value;
    }
    void SetMetallic(float value) { Detail::Check(oxide_material_set_metallic(handle_, value)); }
    [[nodiscard]] float Roughness() const
    {
        float value{}; Detail::Check(oxide_material_get_roughness(handle_, &value)); return value;
    }
    void SetRoughness(float value) { Detail::Check(oxide_material_set_roughness(handle_, value)); }
    [[nodiscard]] Color EmissiveColor() const
    {
        OxideColor value{}; Detail::Check(oxide_material_get_emissive_color(handle_, &value)); return Color(value);
    }
    void SetEmissiveColor(Color value) { Detail::Check(oxide_material_set_emissive_color(handle_, value.Native())); }
    [[nodiscard]] float EmissiveStrength() const
    {
        float value{}; Detail::Check(oxide_material_get_emissive_strength(handle_, &value)); return value;
    }
    void SetEmissiveStrength(float value) { Detail::Check(oxide_material_set_emissive_strength(handle_, value)); }

private:
    friend class Oxide::Content::ContentManager;
    explicit Material(OxideMaterialHandle handle) : handle_(handle) {}
    void Reset() noexcept { if (handle_.value != 0) { oxide_material_destroy(handle_); handle_ = {}; } }
    OxideMaterialHandle handle_{};
};

class Camera
{
public:
    Camera() { Detail::Check(oxide_camera_create(&handle_)); }
    ~Camera() { Reset(); }
    Camera(const Camera&) = delete;
    Camera& operator=(const Camera&) = delete;
    Camera(Camera&& other) noexcept : handle_(std::exchange(other.handle_, OxideCameraHandle{})) {}
    Camera& operator=(Camera&& other) noexcept
    {
        if (this != &other) { Reset(); handle_ = std::exchange(other.handle_, OxideCameraHandle{}); }
        return *this;
    }
    [[nodiscard]] Vec3 Position() const { OxideVec3 value{}; Detail::Check(oxide_camera_get_position(handle_, &value)); return Vec3(value); }
    void SetPosition(Vec3 value) { Detail::Check(oxide_camera_set_position(handle_, value.Native())); }
    [[nodiscard]] Quaternion Rotation() const { OxideQuaternion value{}; Detail::Check(oxide_camera_get_rotation(handle_, &value)); return Quaternion(value); }
    void SetRotation(Quaternion value) { Detail::Check(oxide_camera_set_rotation(handle_, value.Native())); }
    void TranslateBy(Vec3 value) { Detail::Check(oxide_camera_translate_by(handle_, value.Native())); }
    void SetEuler(Angle pitch, Angle yaw, Angle roll) { Detail::Check(oxide_camera_set_euler(handle_, pitch.Native(), yaw.Native(), roll.Native())); }
    void SetClipPlanes(float nearPlane, float farPlane) { Detail::Check(oxide_camera_set_clip_planes(handle_, nearPlane, farPlane)); }
    [[nodiscard]] OxideCameraHandle Handle() const noexcept { return handle_; }

private:
    void Reset() noexcept { if (handle_.value != 0) { oxide_camera_destroy(handle_); handle_ = {}; } }
    OxideCameraHandle handle_{};
};

class DirectionalLight
{
public:
    DirectionalLight(Vec3 direction, Color color, float intensity, bool castsShadows = false)
    {
        Detail::Check(oxide_directional_light_init(direction.Native(), color.Native(), intensity, &native_));
        native_.casts_shadows = castsShadows ? 1u : 0u;
    }
    [[nodiscard]] OxideDirectionalLight Native() const noexcept { return native_; }

private:
    OxideDirectionalLight native_{};
};

class PointLight
{
public:
    PointLight(Vec3 position, Color color, float intensity, bool castsShadows = false)
    {
        Detail::Check(oxide_point_light_init(position.Native(), color.Native(), intensity, &native_));
        native_.casts_shadows = castsShadows ? 1u : 0u;
    }
    [[nodiscard]] OxidePointLight Native() const noexcept { return native_; }
private:
    OxidePointLight native_{};
};

class SpotLight
{
public:
    SpotLight(Vec3 position, Vec3 direction, Angle angle, Color color,
              float intensity, bool castsShadows = false)
    {
        Detail::Check(oxide_spot_light_init(position.Native(), direction.Native(), angle.Native(),
                                            color.Native(), intensity, &native_));
        native_.casts_shadows = castsShadows ? 1u : 0u;
    }
    [[nodiscard]] OxideSpotLight Native() const noexcept { return native_; }
private:
    OxideSpotLight native_{};
};

class Graphics
{
public:
    [[nodiscard]] float Exposure() const
    {
        float value{}; Detail::Check(oxide_graphics_get_exposure(handle_, &value)); return value;
    }
    void SetExposure(float value) { Detail::Check(oxide_graphics_set_exposure(handle_, value)); }
    [[nodiscard]] OxideRect FullRect() const { OxideRect result{}; Detail::Check(oxide_graphics_full_rect(handle_, &result)); return result; }
    void BindCamera(const Camera& camera, OxideRect destination) { Detail::Check(oxide_graphics_bind_camera(handle_, camera.Handle(), destination)); }
    void AddLight(const DirectionalLight& light) { Detail::Check(oxide_graphics_add_directional_light(handle_, light.Native())); }
    void AddLight(const PointLight& light) { Detail::Check(oxide_graphics_add_point_light(handle_, light.Native())); }
    void AddLight(const SpotLight& light) { Detail::Check(oxide_graphics_add_spot_light(handle_, light.Native())); }
    void ClearLights() { Detail::Check(oxide_graphics_clear_lights(handle_)); }
    void DrawMesh(const Mesh& mesh, const Material& material, const Transform& transform)
    {
        Detail::Check(oxide_graphics_draw_mesh(handle_, mesh.Handle(), material.Handle(), transform.Native()));
    }
    void DrawMesh(const Mesh& mesh, const Material& material, const Transform& transform,
                  float transparency, std::uint64_t instanceId = 0)
    {
        Detail::Check(oxide_graphics_draw_mesh_instance(
            handle_, mesh.Handle(), material.Handle(), transform.Native(), transparency, instanceId));
    }

private:
    friend class Oxide::App::Game;
    explicit Graphics(OxideGraphicsHandle handle) : handle_(handle) {}
    OxideGraphicsHandle handle_{};
};
}

namespace Content
{
class ContentManager
{
public:
    explicit ContentManager(
        std::filesystem::path cacheDirectory = {},
        std::filesystem::path rootDirectory = std::filesystem::current_path())
        : rootDirectory_(std::filesystem::absolute(std::move(rootDirectory)))
    {
        if (cacheDirectory.empty())
            Detail::Check(oxide_content_manager_create(&handle_));
        else
        {
            const std::string path = std::filesystem::absolute(cacheDirectory).u8string();
            Detail::Check(oxide_content_manager_create_with_cache_directory(path.c_str(), &handle_));
        }
    }
    ~ContentManager() { Reset(); }
    ContentManager(const ContentManager&) = delete;
    ContentManager& operator=(const ContentManager&) = delete;
    ContentManager(ContentManager&& other) noexcept
        : handle_(std::exchange(other.handle_, OxideContentManagerHandle{})),
          rootDirectory_(std::move(other.rootDirectory_)) {}
    ContentManager& operator=(ContentManager&& other) noexcept
    {
        if (this != &other)
        {
            Reset();
            handle_ = std::exchange(other.handle_, OxideContentManagerHandle{});
            rootDirectory_ = std::move(other.rootDirectory_);
        }
        return *this;
    }
    [[nodiscard]] const std::filesystem::path& RootDirectory() const noexcept { return rootDirectory_; }

    template<class T>
    [[nodiscard]] T Load(const std::filesystem::path& path, const std::string& subObject = "") const
    {
        const std::string absolute = std::filesystem::absolute(rootDirectory_ / path).u8string();
        if constexpr (std::is_same_v<T, Graphics::Mesh>)
        {
            OxideMeshHandle value{};
            if (subObject.empty())
                Detail::Check(oxide_content_load_mesh(handle_, absolute.c_str(), &value));
            else
                Detail::Check(oxide_content_load_mesh_sub(handle_, absolute.c_str(), subObject.c_str(), &value));
            return Graphics::Mesh(value);
        }
        else if constexpr (std::is_same_v<T, Graphics::Material>)
        {
            OxideMaterialHandle value{};
            if (subObject.empty())
                Detail::Check(oxide_content_load_material(handle_, absolute.c_str(), &value));
            else
                Detail::Check(oxide_content_load_material_sub(handle_, absolute.c_str(), subObject.c_str(), &value));
            return Graphics::Material(value);
        }
        else if constexpr (std::is_same_v<T, Graphics::Texture>)
        {
            OxideTextureHandle value{};
            if (subObject.empty())
                Detail::Check(oxide_content_load_texture(handle_, absolute.c_str(), &value));
            else
                Detail::Check(oxide_content_load_texture_sub(handle_, absolute.c_str(), subObject.c_str(), &value));
            return Graphics::Texture(value);
        }
        else
        {
            static_assert(!sizeof(T), "Unsupported Oxide content type");
        }
    }

private:
    void Reset() noexcept
    {
        if (handle_.value != 0) { oxide_content_manager_destroy(handle_); handle_ = {}; }
    }
    OxideContentManagerHandle handle_{};
    std::filesystem::path rootDirectory_;
};
}

namespace Input
{
enum class Keys : int
{
    A = OXIDE_KEY_A, D = OXIDE_KEY_D, S = OXIDE_KEY_S, W = OXIDE_KEY_W,
    Escape = OXIDE_KEY_ESCAPE, Space = OXIDE_KEY_SPACE,
    LeftShift = OXIDE_KEY_LEFT_SHIFT, RightShift = OXIDE_KEY_RIGHT_SHIFT
};
enum class MouseButtons : int { Left = OXIDE_MOUSE_BUTTON_LEFT, Right = OXIDE_MOUSE_BUTTON_RIGHT, Middle = OXIDE_MOUSE_BUTTON_MIDDLE };

class KeyboardState
{
public:
    [[nodiscard]] bool IsKeyDown(Keys key) const
    {
        const auto value = static_cast<std::uint32_t>(key);
        return (native_.current[value / 64] & (std::uint64_t{1} << (value % 64))) != 0;
    }
    [[nodiscard]] bool IsKeyPressed(Keys key) const
    {
        const auto value = static_cast<std::uint32_t>(key);
        const auto mask = std::uint64_t{1} << (value % 64);
        return (native_.current[value / 64] & mask) != 0 && (native_.previous[value / 64] & mask) == 0;
    }
private:
    friend class Keyboard;
    OxideKeyboardState native_{};
};
class Keyboard
{
public:
    [[nodiscard]] static KeyboardState GetState() { KeyboardState state; Detail::Check(oxide_keyboard_get_state(&state.native_)); return state; }
};
class MouseState
{
public:
    [[nodiscard]] bool IsButtonPressed(MouseButtons button) const
    {
        const auto mask = std::uint64_t{1} << static_cast<std::uint32_t>(button);
        return (native_.current_buttons & mask) != 0 && (native_.previous_buttons & mask) == 0;
    }
    [[nodiscard]] Math::Vec2 Delta() const { return {native_.delta.x, native_.delta.y}; }
private:
    friend class Mouse;
    OxideMouseState native_{};
};
class Mouse
{
public:
    [[nodiscard]] static MouseState GetState() { MouseState state; Detail::Check(oxide_mouse_get_state(&state.native_)); return state; }
};
}

namespace App
{
struct AppConfig
{
    std::string Title = "Oxide";
    std::uint32_t Width = 1280;
    std::uint32_t Height = 720;
};
struct GameTime
{
    double DeltaSeconds = 0;
    double TotalSeconds = 0;
};

class Game
{
public:
    virtual ~Game() = default;
    Game(const Game&) = delete;
    Game& operator=(const Game&) = delete;

    void Run(AppConfig config = {})
    {
        if (hasRun_) throw std::logic_error("An Oxide Game instance can only be run once.");
        if (config.Title.find('\0') != std::string::npos || config.Width == 0 || config.Height == 0)
            throw std::invalid_argument("Window dimensions must be positive and title must not contain NUL.");
        hasRun_ = true;
        OxideGameCallbacks callbacks{this, OnInitialize, OnUpdate, OnDraw};
        const OxideStatus status = oxide_run({config.Title.c_str(), config.Width, config.Height}, callbacks);
        if (callbackException_) std::rethrow_exception(callbackException_);
        Detail::Check(status);
    }

protected:
    Game() = default;
    virtual void Initialize() {}
    virtual void Update(GameTime) {}
    virtual void Draw(Graphics::Graphics&) {}
    void Exit() { Detail::Check(oxide_app_exit()); }
    void SetWindowName(const std::string& name) { Detail::Check(oxide_app_set_window_name(name.c_str())); }
    void SetCursorVisible(bool visible) { Detail::Check(oxide_app_set_cursor_visible(visible)); }
    void SetCursorGrabbed(bool grabbed) { Detail::Check(oxide_app_set_cursor_grabbed(grabbed)); }

private:
    template<class Function>
    void Invoke(Function&& function) noexcept
    {
        if (callbackException_) return;
        try { function(); }
        catch (...) { callbackException_ = std::current_exception(); oxide_app_exit(); }
    }
    static void OnInitialize(void* data) { static_cast<Game*>(data)->Invoke([&] { static_cast<Game*>(data)->Initialize(); }); }
    static void OnUpdate(void* data, OxideGameTime time)
    {
        static_cast<Game*>(data)->Invoke([&] { static_cast<Game*>(data)->Update({time.delta_seconds, time.total_seconds}); });
    }
    static void OnDraw(void* data, OxideGraphicsHandle handle)
    {
        static_cast<Game*>(data)->Invoke([&] { Graphics::Graphics graphics(handle); static_cast<Game*>(data)->Draw(graphics); });
    }
    bool hasRun_ = false;
    std::exception_ptr callbackException_;
};
}
}

#endif
