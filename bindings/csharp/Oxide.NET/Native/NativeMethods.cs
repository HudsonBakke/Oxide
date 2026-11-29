using System;
using System.Runtime.InteropServices;

using Oxide.Graphics;
using Oxide.Math;

namespace Oxide.Native;

internal static class NativeMethods
{
    static NativeMethods() => AbiCompatibility.EnsureCompatible();
    internal static void EnsureCompatible() { }
    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern uint oxide_abi_version();

    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_mesh_memory_usage(MeshSafeHandle value, out ulong bytes);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_texture_memory_usage(TextureSafeHandle value, out ulong bytes);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_memory_usage(MaterialSafeHandle value, out ulong bytes);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_draw_2d_with_options(NativeGraphicsHandle graphics, TextureSafeHandle texture, Rect target, NativeDraw2DOptions options);
    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_draw_text(NativeGraphicsHandle graphics, byte[] text, nuint length, Vec2 position, byte[] family, nuint familyLength, float size, NativeDraw2DOptions options);
    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_measure_text(NativeGraphicsHandle graphics, byte[] text, nuint length, byte[] family, nuint familyLength, float size, NativeDraw2DOptions options, out Vec2 result);

    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_rect3d_create(Vec3 topLeft, Vec3 topRight, Vec3 bottomRight, Vec3 bottomLeft, Vec3 normal, out Rect3D result);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_bind_camera_3d(NativeGraphicsHandle graphics, CameraSafeHandle camera, Rect3D destination);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_bind_camera_3d_with_resolution(NativeGraphicsHandle graphics, CameraSafeHandle camera, Rect3D destination, uint width, uint height);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_draw_mesh_with_transparency(NativeGraphicsHandle graphics, MeshSafeHandle mesh, MaterialSafeHandle material, Transform transform, float transparency);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_get_exposure(NativeGraphicsHandle graphics, out float result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_set_exposure(NativeGraphicsHandle graphics, float exposure);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_run(NativeAppConfig config,
                                                 NativeGameCallbacks callbacks);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern IntPtr oxide_last_error_message();

    internal static void Check(OxideStatus status)
    {
        if (status == OxideStatus.Ok)
        {
            return;
        }

        IntPtr messagePtr = oxide_last_error_message();

        string message = messagePtr == IntPtr.Zero ? $"Oxide failed with status {status}."
                                                   : Marshal.PtrToStringUTF8(messagePtr) ??
                                                         $"Oxide failed with status {status}.";

        throw new OxideException(status, message);
    }

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_full_rect(NativeGraphicsHandle graphics,
                                                                out Rect result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_clear_lights(NativeGraphicsHandle graphics);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_create(out NativeCameraHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_destroy(NativeCameraHandle camera);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_get_position(CameraSafeHandle camera,
                                                                 out Vec3 result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_set_position(CameraSafeHandle camera,
                                                                 Vec3 position);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_translate_by(CameraSafeHandle camera,
                                                                 Vec3 translation);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_get_rotation(CameraSafeHandle camera,
                                                                 out Quaternion result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_set_rotation(CameraSafeHandle camera,
                                                                 Quaternion rotation);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_set_euler(CameraSafeHandle camera,
                                                              Angle pitch, Angle yaw, Angle roll);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_get_field_of_view(CameraSafeHandle camera,
                                                                      out Angle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_set_field_of_view(CameraSafeHandle camera,
                                                                      Angle fieldOfView);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_set_clip_planes(CameraSafeHandle camera,
                                                                    float nearPlane,
                                                                    float farPlane);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_bind_camera(NativeGraphicsHandle graphics,
                                                                  CameraSafeHandle camera,
                                                                  Rect destination);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_add_point_light(NativeGraphicsHandle graphics,
                                                                      PointLight light);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_add_spot_light(NativeGraphicsHandle graphics,
                                                                     SpotLight light);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_add_directional_light(
        NativeGraphicsHandle graphics, DirectionalLight light);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_content_manager_create(
        out NativeContentManagerHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_content_manager_destroy(
        NativeContentManagerHandle manager);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_content_load_mesh(ContentManagerSafeHandle manager,
                                                               IntPtr path,
                                                               out NativeMeshHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_content_load_material(
        ContentManagerSafeHandle manager, IntPtr path, out NativeMaterialHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_mesh_destroy(NativeMeshHandle mesh);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_destroy(NativeMaterialHandle material);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_draw_mesh(NativeGraphicsHandle graphics,
                                                                MeshSafeHandle mesh,
                                                                MaterialSafeHandle material,
                                                                Transform transform);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_mesh_vertex_count(MeshSafeHandle mesh,
                                                               out nuint result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_mesh_index_count(MeshSafeHandle mesh,
                                                              out nuint result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_mesh_get_pivot(MeshSafeHandle mesh, out Vec3 result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_mesh_set_pivot(MeshSafeHandle mesh, Vec3 pivot);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_mesh_recalculate_pivot(MeshSafeHandle mesh);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_mesh_get_direction(MeshSafeHandle mesh,
                                                                out Vec3 result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_mesh_get_reference(MeshSafeHandle mesh,
                                                                out Vec3 result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_mesh_get_side(MeshSafeHandle mesh, out Vec3 result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_mesh_set_direction(MeshSafeHandle mesh,
                                                                Vec3 direction);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_mesh_set_reference(MeshSafeHandle mesh,
                                                                Vec3 reference);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_mesh_set_orientation(MeshSafeHandle mesh,
                                                                  Vec3 direction, Vec3 reference);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern unsafe OxideStatus oxide_mesh_copy_vertices(MeshSafeHandle mesh,
                                                                       Vertex *destination,
                                                                       nuint capacity);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern unsafe OxideStatus oxide_mesh_copy_indices(MeshSafeHandle mesh,
                                                                      uint *destination,
                                                                      nuint capacity);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern unsafe OxideStatus oxide_mesh_set_vertices(MeshSafeHandle mesh,
                                                                      Vertex *vertices,
                                                                      nuint count);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern unsafe OxideStatus oxide_mesh_set_indices(MeshSafeHandle mesh,
                                                                     uint *indices, nuint count);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern unsafe OxideStatus oxide_mesh_create(Vertex *vertices, nuint vertexCount,

                                                                uint *indices, nuint indexCount,

                                                                out NativeMeshHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_texture_destroy(NativeTextureHandle texture);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_texture_solid(Color color,
                                                           out NativeTextureHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_texture_width(TextureSafeHandle texture,
                                                           out uint result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_texture_height(TextureSafeHandle texture,
                                                            out uint result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_create(TextureSafeHandle texture,
                                                             out NativeMaterialHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_solid(Color color,
                                                            out NativeMaterialHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_base_texture(MaterialSafeHandle material,
                                                                   out NativeTextureHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_content_load_texture(
        ContentManagerSafeHandle manager, IntPtr path, out NativeTextureHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_content_load_mesh_sub(
        ContentManagerSafeHandle manager, IntPtr path, IntPtr subObject,
        out NativeMeshHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_content_load_material_sub(
        ContentManagerSafeHandle manager, IntPtr path, IntPtr subObject,
        out NativeMaterialHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_content_load_texture_sub(
        ContentManagerSafeHandle manager, IntPtr path, IntPtr subObject,
        out NativeTextureHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_content_manager_create_with_cache_directory(
        IntPtr path, out NativeContentManagerHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_content_manager_cache_directory_length(
        ContentManagerSafeHandle manager, out nuint result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern unsafe OxideStatus oxide_content_manager_copy_cache_directory(
        ContentManagerSafeHandle manager, byte *destination, nuint capacity);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_transform_from_attachment(
        MeshSafeHandle parent, Transform parentTransform, Vec3 parentAttachPoint,

        MeshSafeHandle child, Vec3 childAttachPoint,

        Vec3 direction, Angle rotation, Vec3 scale,

        out Transform result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_rotate_pitch_by(CameraSafeHandle camera,
                                                                    Angle angle);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_rotate_yaw_by(CameraSafeHandle camera,
                                                                  Angle angle);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_rotate_roll_by(CameraSafeHandle camera,
                                                                   Angle angle);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_get_near_plane(CameraSafeHandle camera,
                                                                   out float result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_camera_get_far_plane(CameraSafeHandle camera,
                                                                  out float result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_collision_collides(MeshSafeHandle meshA,
                                                                Transform transformA,

                                                                MeshSafeHandle meshB,
                                                                Transform transformB,

                                                                out byte result);
    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_collision_raycast(MeshSafeHandle mesh,
        Transform transform, Vec3 origin, Vec3 direction, float maxDistance,
        out Oxide.Collision.RayHit hit, out byte found);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_collision_raycast_world(Vec3 origin, Vec3 direction,
        float maxDistance,out Oxide.Collision.NativeWorldRayHit hit,out byte found);
    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_draw_mesh_instance(NativeGraphicsHandle graphics,
        MeshSafeHandle mesh, MaterialSafeHandle material, Transform transform, float transparency, ulong instanceId);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_keyboard_get_state(out NativeKeyboardState result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_mouse_get_state(out NativeMouseState result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_app_exit();

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_app_set_window_name(IntPtr name);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_app_set_window_logo(TextureSafeHandle texture);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_app_set_preferred_backbuffer_size(uint width,
                                                                               uint height);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern uint oxide_app_window_width();

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern uint oxide_app_window_height();

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern byte oxide_app_is_window_focused();

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_app_set_fullscreen(byte fullscreen);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern byte oxide_app_is_fullscreen();

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_app_set_cursor_visible(byte visible);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_app_set_cursor_grabbed(byte grabbed);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_get_base_color(MaterialSafeHandle material,
                                                                     out Color result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_set_base_color(MaterialSafeHandle material,
                                                                     Color value);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_get_metallic(MaterialSafeHandle material,
                                                                   out float result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_set_metallic(MaterialSafeHandle material,
                                                                   float value);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_get_roughness(MaterialSafeHandle material,
                                                                    out float result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_set_roughness(MaterialSafeHandle material,
                                                                    float value);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_get_emissive_color(
        MaterialSafeHandle material, out Color result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_set_emissive_color(
        MaterialSafeHandle material, Color value);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_get_emissive_strength(
        MaterialSafeHandle material, out float result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_set_emissive_strength(
        MaterialSafeHandle material, float value);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern unsafe OxideStatus oxide_texture_create_rgba(
        uint width, uint height, byte *pixels, nuint pixelCount, out NativeTextureHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_normal_texture(
        MaterialSafeHandle material, out NativeTextureHandle result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_set_normal_texture(
        MaterialSafeHandle material, TextureSafeHandle texture);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_get_normal_strength(
        MaterialSafeHandle material, out float result);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_material_set_normal_strength(
        MaterialSafeHandle material, float value);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_clear_environment(
        NativeGraphicsHandle graphics);

    [DllImport("oxide", CallingConvention = CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_graphics_set_environment_explicit(
        NativeGraphicsHandle graphics, Color ambientColor, float ambientIntensity,
        TextureSafeHandle environmentTexture,
        [MarshalAs(UnmanagedType.I1)] bool hasEnvironmentTexture, float environmentIntensity,
        TextureSafeHandle backgroundTexture,
        [MarshalAs(UnmanagedType.I1)] bool hasBackgroundTexture, Color backgroundColor);
}
