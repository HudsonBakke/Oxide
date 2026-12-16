#ifndef OXIDE_H
#define OXIDE_H

/** Engine package SemVer; independent of OXIDE_ABI_VERSION. */
#define OXIDE_VERSION "0.1.0"

/**
 * @file oxide.h
 * @brief C interface to the Oxide engine.
 *
 * Use a 64-bit Windows process and link the import library alongside oxide.dll.
 * All strings are NUL-terminated UTF-8 unless an explicit byte count is given.
 * Status-returning calls report failures through oxide_last_error_message().
 * Output pointers must be valid and writable; inspect outputs only on success.
 * Array pointers must reference the declared number of elements.
 * Resource handles are owned: release each successful create/load result once.
 * Graphics handles are borrowed and valid only inside the current draw callback.
 */

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>



#ifdef _WIN32
/** Import visibility for declarations supplied by oxide.dll. */
#define OXIDE_API __declspec(dllimport)
#else
/** Import visibility for declarations supplied by oxide.dll. */
#define OXIDE_API
#endif

#ifdef __cplusplus
extern "C"
{
#endif

    /* ============================================================
 * Status / errors
 * ============================================================ */

    /** Native operation status; zero indicates success and nonzero values identify failure categories. */
    typedef enum OxideStatus
    {
        /** Operation succeeded. */
        OXIDE_STATUS_OK = 0,
        /** Invalid argument or handle. */
        OXIDE_STATUS_INVALID_ARGUMENT = 1,
        /** Invalid operation for the current state. */
        OXIDE_STATUS_INVALID_OPERATION = 2,
        /** Content import or I/O failure. */
        OXIDE_STATUS_CONTENT_ERROR = 3,
        /** Graphics initialization or rendering failure. */
        OXIDE_STATUS_GRAPHICS_ERROR = 4,
        /** Unexpected internal failure. */
        OXIDE_STATUS_INTERNAL_ERROR = 5,
        /** Audio output initialization or playback failure. */
        OXIDE_STATUS_AUDIO_ERROR = 6
    } OxideStatus;

    /**
 * @brief Returns the last diagnostic for the calling thread. The borrowed UTF-8 string remains valid until another call changes the thread diagnostic; do not free it. Ordinary status calls clear the previous diagnostic on entry; successful destruction preserves it for automatic cleanup.
 */
    OXIDE_API const char *oxide_last_error_message(void);

    /** Exact native binding contract revision, independent of package SemVer. */
#define OXIDE_ABI_VERSION 1u
    /** Pure bootstrap query; does not alter the calling thread's diagnostic. */
    OXIDE_API uint32_t oxide_abi_version(void);

    /** Stable wire-type identifiers for binding implementers. */
    typedef enum OxideAbiType {
        OXIDE_ABI_ANGLE = 1,
        OXIDE_ABI_VEC2 = 2,
        OXIDE_ABI_VEC3 = 3,
        OXIDE_ABI_VEC4 = 4,
        OXIDE_ABI_QUATERNION = 5,
        OXIDE_ABI_RECT = 6,
        OXIDE_ABI_TRANSFORM = 7,
        OXIDE_ABI_RECT3D = 8,
        OXIDE_ABI_COLOR = 9,
        OXIDE_ABI_VERTEX = 10,
        OXIDE_ABI_SHADOWSETTINGS = 11,
        OXIDE_ABI_POINTLIGHT = 12,
        OXIDE_ABI_SPOTLIGHT = 13,
        OXIDE_ABI_DIRECTIONALLIGHT = 14,
        OXIDE_ABI_GAMETIME = 15,
        OXIDE_ABI_APPCONFIG = 16,
        OXIDE_ABI_GAMECALLBACKS = 17,
        OXIDE_ABI_GRAPHICSHANDLE = 18,
        OXIDE_ABI_CAMERAHANDLE = 19,
        OXIDE_ABI_CONTENTMANAGERHANDLE = 20,
        OXIDE_ABI_MESHHANDLE = 21,
        OXIDE_ABI_MATERIALHANDLE = 22,
        OXIDE_ABI_TEXTUREHANDLE = 23,
        OXIDE_ABI_KEYBOARDSTATE = 24,
        OXIDE_ABI_MOUSESTATE = 25,
        OXIDE_ABI_DRAW2DOPTIONS = 26,
        OXIDE_ABI_AUDIOSETTINGSVALUES = 27,
        OXIDE_ABI_RAYHIT = 28,
        OXIDE_ABI_WORLDRAYHIT = 29,
        OXIDE_ABI_ABITYPEINFO = 30,
    } OxideAbiType;
    /** Native wire layout; offsets follow declaration order in this header. */
    typedef struct OxideAbiTypeInfo {
        uint32_t size;
        uint32_t alignment;
        uint32_t field_count;
        uint32_t field_offsets[16];
    } OxideAbiTypeInfo;
    /** Writes layout metadata for an OxideAbiType ID. Invalid ID/null output is
     * INVALID_ARGUMENT; errors leave output unchanged. Binding tooling only.
     */
    OXIDE_API OxideStatus oxide_abi_type_info(uint32_t type_id, OxideAbiTypeInfo *result);

    /* ============================================================
 * Math types
 * ============================================================ */

    /** Angle stored in radians; construct from radians or degrees explicitly. */
    typedef struct OxideAngle
    {
        /** Angle storage measured in radians. */
        float radians;
    } OxideAngle;

    /** Two-component floating-point vector with X and Y coordinates. */
    typedef struct OxideVec2
    {
        /** X component. */
        float x;
        /** Y component. */
        float y;
    } OxideVec2;

    /** Three-component floating-point vector for positions, directions, and scales. */
    typedef struct OxideVec3
    {
        /** X component. */
        float x;
        /** Y component. */
        float y;
        /** Z component. */
        float z;
    } OxideVec3;

    /** Four-component floating-point vector; W distinguishes homogeneous positions from directions. */
    typedef struct OxideVec4
    {
        /** X component. */
        float x;
        /** Y component. */
        float y;
        /** Z component. */
        float z;
        /** W component. */
        float w;
    } OxideVec4;

    /** Rotation quaternion with XYZW components; normalize manually constructed values before rotating vectors. */
    typedef struct OxideQuaternion
    {
        /** X component. */
        float x;
        /** Y component. */
        float y;
        /** Z component. */
        float z;
        /** W component. */
        float w;
    } OxideQuaternion;

    /** Pixel rectangle with top-left X/Y coordinates and width/height extents. */
    typedef struct OxideRect
    {
        /** Left edge in physical pixels. */
        float x;
        /** Top edge in physical pixels. */
        float y;
        /** Width in physical pixels. */
        float width;
        /** Height in physical pixels. */
        float height;
    } OxideRect;

    /** World-space position, quaternion orientation, and component-wise local scale. A default constructed transform has unit scale. */
    typedef struct OxideTransform
    {
        /** World-space light position. */
        OxideVec3 position;
        /** Normalized orientation quaternion. */
        OxideQuaternion rotation;
        /** Component-wise scale along the model's local axes. */
        OxideVec3 scale;
    } OxideTransform;

    /* ============================================================
 * Graphics value types
 * ============================================================ */

    /** Floating-point RGBA color; values are stored without clamping. */
    typedef struct OxideColor
    {
        /** Red component. */
        float r;
        /** Green component. */
        float g;
        /** Blue component. */
        float b;
        /** Alpha component: zero is transparent and one is opaque. */
        float a;
    } OxideColor;

    /** Model-space vertex with position, normal, UV coordinates, and tangent XYZ plus handedness W. */
    typedef struct OxideVertex
    {
        /** Model-space vertex position. */
        OxideVec3 position;
        /** Model-space surface normal used for lighting. */
        OxideVec3 normal;
        /** Texture UV coordinates; (0, 0) addresses the top-left corner. */
        OxideVec2 tex_coord;
        /** Model-space tangent XYZ and bitangent handedness W (normally +1 or -1). */
        OxideVec4 tangent;
    } OxideVertex;

    /** Optional shadow quality, directional coverage, and local-light clipping. Light initializers supply defaults. */
    typedef struct OxideShadowSettings
    {
        /** Finite world-space volume center; default origin. */
        OxideVec3 center;
        /** Finite positive full square width and height in world units; default 30. */
        float size;
        /** Finite positive full depth along light rays, centered on center; default 60. */
        float depth;
        /** Power-of-two square resolution from 128 through 4096; default 1024. */
        uint32_t resolution;
        /** Finite non-negative comparison offset in normalized depth units; default 0.0001. */
        float depth_bias;
        /** Finite non-negative receiver offset along the geometric normal in world units; default 0.01. */
        float normal_bias;
        /** Positive local-light near clipping distance in world units; default 0.1. */
        float near_plane;
        /** Local-light far clipping distance, greater than near_plane; default 60. */
        float far_plane;
    } OxideShadowSettings;
    /** Compatibility name for common shadow settings. */
    typedef OxideShadowSettings OxideDirectionalShadowSettings;

    /** Omnidirectional point light with inverse-square distance attenuation. */
    typedef struct OxidePointLight
    {
        /** World-space light position. */
        OxideVec3 position;
        /** RGB light color; alpha is not used for lighting. */
        OxideColor color;
        /** Non-negative light intensity; point and spot lights attenuate with squared distance. */
        float intensity;
        /** Nonzero enables shadows; initialize the light with oxide_*_light_init for automatic settings. */
        uint32_t casts_shadows;
        /** Optional overrides; initialization functions supply defaults. */
        OxideShadowSettings shadow_settings;
    } OxidePointLight;

    /** Point light restricted to a directional cone, with inverse-square distance attenuation. */
    typedef struct OxideSpotLight
    {
        /** World-space light position. */
        OxideVec3 position;
        /** World-space light-ray direction; use a nonzero vector. */
        OxideVec3 direction;
        /** Spotlight cone half-angle measured from its direction; use an angle strictly between zero and pi radians. */
        OxideAngle angle;
        /** RGB light color; alpha is not used for lighting. */
        OxideColor color;
        /** Non-negative light intensity; point and spot lights attenuate with squared distance. */
        float intensity;
        /** Nonzero enables shadows; initialize the light with oxide_*_light_init for automatic settings. */
        uint32_t casts_shadows;
        /** Optional overrides; initialization functions supply defaults. */
        OxideShadowSettings shadow_settings;
    } OxideSpotLight;

    /** Light whose rays travel in one world-space direction, with no distance attenuation. */
    typedef struct OxideDirectionalLight
    {
        /** World-space light-ray direction; use a nonzero vector. */
        OxideVec3 direction;
        /** RGB light color; alpha is not used for lighting. */
        OxideColor color;
        /** Non-negative light intensity; point and spot lights attenuate with squared distance. */
        float intensity;
        /** Nonzero enables shadows; initialize the light with oxide_*_light_init for automatic settings. */
        uint32_t casts_shadows;
        /** Optional overrides; initialization functions supply defaults. */
        OxideShadowSettings shadow_settings;
    } OxideDirectionalLight;

    /* ============================================================
 * Handles
 * ============================================================ */

    /** Borrowed draw-callback token; never dereference, retain beyond the callback, or destroy it. */
    typedef struct OxideGraphicsHandle
    {
        /** Opaque callback token; do not dereference. */
        void *ptr;
    } OxideGraphicsHandle;

/**
 * @brief Reads the persistent linear exposure multiplier (default one).
 * @param graphics Borrowed handle valid during the current draw callback.
 * @param[out] result Non-NULL output pointer.
 * @return OXIDE_STATUS_OK on success, or an error with a thread-local diagnostic.
 */
OXIDE_API OxideStatus oxide_graphics_get_exposure(OxideGraphicsHandle graphics, float* result);

/**
 * @brief Sets finite, non-negative linear exposure; zero produces black.
 * The last value set in a draw callback applies to the entire final frame,
 * including every viewport and background, and persists across frames.
 * @param graphics Borrowed handle valid during the current draw callback.
 * @param exposure Linear exposure multiplier; must be finite and non-negative.
 * @return OXIDE_STATUS_OK on success, or an error with a thread-local diagnostic.
 */
OXIDE_API OxideStatus oxide_graphics_set_exposure(OxideGraphicsHandle graphics, float exposure);


    /** Opaque owned Camera resource handle. Copying the number does not transfer or duplicate ownership. */
    typedef struct OxideCameraHandle
    {
        /** Opaque registry identifier; do not inspect or modify. */
        uint64_t value;
    } OxideCameraHandle;

    /** Opaque owned ContentManager resource handle. Copying the number does not transfer or duplicate ownership. */
    typedef struct OxideContentManagerHandle
    {
        /** Opaque registry identifier; do not inspect or modify. */
        uint64_t value;
    } OxideContentManagerHandle;

    /** Opaque owned Mesh resource handle. Copying the number does not transfer or duplicate ownership. */
    typedef struct OxideMeshHandle
    {
        /** Opaque registry identifier; do not inspect or modify. */
        uint64_t value;
    } OxideMeshHandle;

    /** Opaque owned Material resource handle. Copying the number does not transfer or duplicate ownership. */
    typedef struct OxideMaterialHandle
    {
        /** Opaque registry identifier; do not inspect or modify. */
        uint64_t value;
    } OxideMaterialHandle;

    /** Opaque owned Texture resource handle. Copying the number does not transfer or duplicate ownership. */
    typedef struct OxideTextureHandle
    {
        /** Opaque registry identifier; do not inspect or modify. */
        uint64_t value;
    } OxideTextureHandle;

    /* ============================================================
 * Application
 * ============================================================ */

    /** Frame timing in seconds; delta time varies with actual frame duration. */
    typedef struct OxideGameTime
    {
        /** Active simulation step, capped at 0.1 seconds; zero on first update after a pause. */
        double delta_seconds;
        /** Sum of delivered steps; excludes initialization, paused time, and capped stall excess. */
        double total_seconds;
    } OxideGameTime;

    /** Initial window title and logical-pixel client size; defaults to Oxide at 1280 by 720. */
    typedef struct OxideAppConfig
    {
        /** NUL-terminated UTF-8 initial window title. */
        const char *title;
        /** Initial logical-pixel width. */
        uint32_t width;
        /** Initial logical-pixel height. */
        uint32_t height;
    } OxideAppConfig;

    /** Called once after the window and graphics are ready; load persistent resources here. Never unwind exceptions across this callback boundary. */
    typedef void (*OxideInitializeCallback)(void *user_data);

    /** Called once before drawing each frame with elapsed time in seconds; update game logic and read input here. Never unwind exceptions across this callback boundary. */
    typedef void (*OxideUpdateCallback)(void *user_data, OxideGameTime time);

    /** Called each frame to bind cameras, set lighting, and submit draw calls. The graphics token expires when this function returns. Never unwind exceptions across this callback boundary. */
    typedef void (*OxideDrawCallback)(void *user_data, OxideGraphicsHandle graphics);

    /** Lifecycle callbacks and caller-owned state; callback pointers may be NULL. */
    typedef struct OxideGameCallbacks
    {
        /** Caller-owned state passed unchanged to every callback. */
        void *user_data;

        /** Optional initialization callback invoked after window and graphics setup. */
        OxideInitializeCallback initialize;
        /** Optional update callback invoked before drawing each frame. */
        OxideUpdateCallback update;
        /** Optional drawing callback; its graphics token expires on return. */
        OxideDrawCallback draw;
    } OxideGameCallbacks;

    /**
 * @brief Runs the blocking event loop, invoking initialize once and update/draw each frame. Callback function pointers and user_data must remain valid until return.
 * @param config Window configuration; title is a NUL-terminated UTF-8 string.
 * @param callbacks Callback table; a NULL callback is skipped.
 * @return OXIDE_STATUS_OK on clean exit; invalid configuration/overlapping runs
 * return INVALID_ARGUMENT/INVALID_OPERATION; graphics failures return GRAPHICS_ERROR;
 * window/event-loop failures return INTERNAL_ERROR, with a thread-local diagnostic.
 * @note Run on the main event-loop thread, once per process. A callback that cannot
 * continue must call oxide_app_exit and return normally; never unwind across the ABI.
 * An exit during update skips draw, and an exit during draw skips frame submission.
 */
    OXIDE_API OxideStatus oxide_run(OxideAppConfig config, OxideGameCallbacks callbacks);

    /* ============================================================
 * Application / window control
 * ============================================================ */

    /**
 * @brief Queues a request to leave the application event loop.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_app_exit(void);
    /**
 * @brief Queues a change to the native window title.
 * @param name NUL-terminated UTF-8 window title.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_app_set_window_name(const char *name);
    /**
 * @brief Queues an icon change using an RGBA8 texture.
 * @param texture Live texture handle.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_app_set_window_logo(OxideTextureHandle texture);

    /**
 * @brief Requests a client/backbuffer size in physical pixels; both dimensions must be positive.
 * @param width Width in pixels.
 * @param height Height in pixels.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_app_set_preferred_backbuffer_size(uint32_t width, uint32_t height);

    OXIDE_API uint32_t oxide_app_window_width(void);
    OXIDE_API uint32_t oxide_app_window_height(void);
    OXIDE_API uint8_t oxide_app_is_window_focused(void);

    /**
 * @brief Requests borderless fullscreen on the current monitor, or restores windowed mode.
 * @param fullscreen Whether to request borderless fullscreen.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_app_set_fullscreen(uint8_t fullscreen);
    OXIDE_API uint8_t oxide_app_is_fullscreen(void);

    /**
 * @brief Queues a change to the visibility of the OS cursor over the game window.
 * @param visible Whether the OS cursor should be visible.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_app_set_cursor_visible(uint8_t visible);
    /**
 * @brief Requests cursor locking, falling back to confinement when locking is unavailable.
 * @param grabbed Whether to lock or confine the OS cursor.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_app_set_cursor_grabbed(uint8_t grabbed);

    /* ============================================================
 * Camera
 * ============================================================ */

    /**
 * @brief Creates a camera at the origin with identity rotation, a 60-degree vertical field of view, and clipping distances 0.1 and 1000. Writes a new owned handle on success.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_create(OxideCameraHandle *result);

    /**
 * @brief Releases this owned Camera handle; do not use it after a successful call.
 * @param camera Live camera handle.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_destroy(OxideCameraHandle camera);

    /**
 * @brief Position in world space.
 * @param camera Live camera handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_get_position(OxideCameraHandle camera, OxideVec3 *result);

    /**
 * @brief Sets the position in world space.
 * @param camera Live camera handle.
 * @param position Position in world space.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_set_position(OxideCameraHandle camera, OxideVec3 position);

    /**
 * @brief Adds a world-space translation without rotating it by the current orientation.
 * @param camera Live camera handle.
 * @param translation World-space displacement.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_translate_by(OxideCameraHandle camera,
                                                    OxideVec3 translation);

    /**
 * @brief Orientation quaternion; assigned values are normalized.
 * @param camera Live camera handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_get_rotation(OxideCameraHandle camera,
                                                    OxideQuaternion *result);

    /**
 * @brief Sets the orientation to a normalized copy of the quaternion.
 * @param camera Live camera handle.
 * @param rotation Additional twist about direction.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_set_rotation(OxideCameraHandle camera,
                                                    OxideQuaternion rotation);

    /**
 * @brief Sets orientation to yaw * pitch * roll, about Y, X, and Z respectively.
 * @param camera Live camera handle.
 * @param pitch Rotation angle about X.
 * @param yaw Rotation angle about Y.
 * @param roll Rotation angle about Z.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_set_euler(OxideCameraHandle camera, OxideAngle pitch,
                                                 OxideAngle yaw, OxideAngle roll);

    /**
 * @brief Applies an additional rotation about the world X axis.
 * @param camera Live camera handle.
 * @param angle Spotlight cone half-angle measured from its direction; use an angle strictly between zero and pi radians.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_rotate_pitch_by(OxideCameraHandle camera, OxideAngle angle);

    /**
 * @brief Applies an additional rotation about the world Y axis.
 * @param camera Live camera handle.
 * @param angle Spotlight cone half-angle measured from its direction; use an angle strictly between zero and pi radians.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_rotate_yaw_by(OxideCameraHandle camera, OxideAngle angle);

    /**
 * @brief Applies an additional rotation about the world Z axis.
 * @param camera Live camera handle.
 * @param angle Spotlight cone half-angle measured from its direction; use an angle strictly between zero and pi radians.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_rotate_roll_by(OxideCameraHandle camera, OxideAngle angle);

    /**
 * @brief Vertical perspective field of view; use an angle strictly between zero and pi radians.
 * @param camera Live camera handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_get_field_of_view(OxideCameraHandle camera,
                                                         OxideAngle *result);

    /**
 * @brief Sets the vertical field of view; returns an error outside the open interval (0, pi) radians.
 * @param camera Live camera handle.
 * @param field_of_view Vertical field of view, strictly between zero and pi radians.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_set_field_of_view(OxideCameraHandle camera,
                                                         OxideAngle field_of_view);

    /**
 * @brief Distance from the camera to the near clipping plane in world units.
 * @param camera Live camera handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_get_near_plane(OxideCameraHandle camera, float *result);

    /**
 * @brief Distance from the camera to the far clipping plane in world units.
 * @param camera Live camera handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_get_far_plane(OxideCameraHandle camera, float *result);

    /**
 * @brief Sets clipping distances in world units; requires 0 < near < far.
 * @param camera Live camera handle.
 * @param near_plane Near clipping distance; must be greater than zero.
 * @param far_plane Far clipping distance; must be greater than near_plane.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_camera_set_clip_planes(OxideCameraHandle camera, float near_plane,
                                                       float far_plane);

    /* ============================================================
 * Graphics
 * ============================================================ */

    /**
 * @brief Rectangle covering the entire render surface in physical pixels.
 * @param graphics Borrowed rendering handle, valid only during the current draw callback.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_graphics_full_rect(OxideGraphicsHandle graphics, OxideRect *result);

    /**
 * @brief Binds a camera and a positive-size pixel viewport for subsequent draw calls.
 * @param graphics Borrowed rendering handle, valid only during the current draw callback.
 * @param camera Live camera handle.
 * @param destination Caller-owned output buffer, or the positive-size pixel viewport for camera binding.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_graphics_bind_camera(OxideGraphicsHandle graphics,
                                                     OxideCameraHandle camera,
                                                     OxideRect destination);

    /** Initializes shadow settings to documented defaults; result must not be null. */
    OXIDE_API OxideStatus oxide_directional_shadow_settings_default(OxideDirectionalShadowSettings *result);

    /** Initializes common shadow settings to defaults; result must be non-null. */
    OXIDE_API OxideStatus oxide_shadow_settings_default(OxideShadowSettings *result);
    /** Initializes a point light with shadows disabled and automatic default shadow settings. */
    OXIDE_API OxideStatus oxide_point_light_init(OxideVec3 position, OxideColor color, float intensity, OxidePointLight *result);
    /** Initializes a directional light with shadows disabled and automatic default shadow settings. */
    OXIDE_API OxideStatus oxide_directional_light_init(OxideVec3 direction, OxideColor color, float intensity, OxideDirectionalLight *result);
    /** Initializes a spot light with shadows disabled and automatic default shadow settings. */
    OXIDE_API OxideStatus oxide_spot_light_init(OxideVec3 position, OxideVec3 direction, OxideAngle angle, OxideColor color, float intensity, OxideSpotLight *result);

    /** Submits geometry with finite transparency in [0,1]: zero is opaque, one is invisible and casts no shadow. Visible opacity is one minus transparency; the same value controls shadow transmission. State is captured now; rendering occurs at frame end. Up to eight transparent depths are retained per ray. */
    /** Screen-space effects: linear tint, pixel source/clip, clockwise angle,
     * target-relative rotation pivot. Flags: 1=source, 2=clip, 4=flip X, 8=flip Y.
     * Initialize with oxide_draw_2d_options_default (zero bytes means transparent). */
    typedef struct OxideDraw2DOptions {
        /** Linear RGBA multiplier in [0,1], initially opaque white. */
        OxideColor tint;
        /** Positive source region in texture pixels, enabled by flag 1. */
        OxideRect source;
        /** Clockwise screen-space angle, initially zero. */
        OxideAngle rotation;
        /** Target-relative rotation pivot in pixels; does not move an unrotated target. */
        OxideVec2 origin;
        /** Screen-space clip in physical pixels, enabled by flag 2; empty clips draw nothing. */
        OxideRect clip;
        /** Bits 1/2 enable source/clip; bits 4/8 flip sampled X/Y. Other bits are invalid. */
        uint32_t flags;
    } OxideDraw2DOptions;
    /** Writes opaque-white defaults. */
    OXIDE_API OxideStatus oxide_draw_2d_options_default(OxideDraw2DOptions *result);
    /** Draws over all 3D content without a camera, in overlay submission order.
     * Uses full-window physical pixels and ignores 3D exposure/tone mapping. */
    OXIDE_API OxideStatus oxide_graphics_draw_2d(OxideGraphicsHandle graphics, OxideTextureHandle texture, OxideRect target);
    /** Captures straight-alpha sprite effects. Source must fit inside texture. */
    OXIDE_API OxideStatus oxide_graphics_draw_2d_with_options(OxideGraphicsHandle graphics, OxideTextureHandle texture, OxideRect target, OxideDraw2DOptions options);
    /** Draws UTF-8 text in an installed font; default family when family_length=0.
     * Lengths exclude NUL. Default em size is 24 pixels (pass explicitly).
     * Supports newlines and fallback, no automatic wrapping or source crop.
     * Labels must fit 2048x2048 pixels. Strings are borrowed only during call. */
    OXIDE_API OxideStatus oxide_graphics_draw_text(OxideGraphicsHandle graphics, const uint8_t *text, size_t length, OxideVec2 position, const uint8_t *family, size_t family_length, float size, OxideDraw2DOptions options);
    /** Measures logical layout including trailing spaces, before rotation. */
    OXIDE_API OxideStatus oxide_graphics_measure_text(OxideGraphicsHandle graphics, const uint8_t *text, size_t length, const uint8_t *family, size_t family_length, float size, OxideDraw2DOptions options, OxideVec2 *result);

    OXIDE_API OxideStatus oxide_graphics_draw_mesh_with_transparency(OxideGraphicsHandle graphics,
        OxideMeshHandle mesh, OxideMaterialHandle material, OxideTransform transform, float transparency);

    /**
 * @brief Submits a mesh with opaque shadows and captures its material, transform, lighting, and camera state for rendering at frame end.
 * @param graphics Borrowed rendering handle, valid only during the current draw callback.
 * @param mesh Live mesh handle.
 * @param material Live material handle.
 * @param transform World-space placement, applied around the mesh's model-space pivot.
 * Submitted mesh/material handles can be released after this call. More than eight lights of any type,
 * 32 shadow projections per frame, or GPU descriptor exhaustion returns an error without discarding earlier draws.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_graphics_draw_mesh(OxideGraphicsHandle graphics,
                                                   OxideMeshHandle mesh,
                                                   OxideMaterialHandle material,
                                                   OxideTransform transform);

    /**
 * @brief Sets independent ambient, image-based lighting, and visible background inputs. Intensity multipliers must be finite and non-negative.
 * @param graphics Borrowed rendering handle, valid only during the current draw callback.
 * @param ambient_color RGB color of constant ambient lighting.
 * @param ambient_intensity Finite, non-negative multiplier for constant ambient lighting.
 * @param environment_texture Lighting texture handle; ignored when has_environment_texture is false.
 * @param has_environment_texture Whether environment_texture is supplied.
 * @param environment_intensity Finite, non-negative multiplier for image-based lighting.
 * @param background_texture Visible background handle; ignored when has_background_texture is false.
 * @param has_background_texture Whether background_texture is supplied.
 * @param background_color Clear color used when no background texture is displayed.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_graphics_set_environment_explicit(
        OxideGraphicsHandle graphics, OxideColor ambient_color, float ambient_intensity,
        OxideTextureHandle environment_texture, bool has_environment_texture,
        float environment_intensity, OxideTextureHandle background_texture,
        bool has_background_texture, OxideColor background_color);

    /**
 * @brief Removes environment lighting and its background settings.
 * @param graphics Borrowed rendering handle, valid only during the current draw callback.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_graphics_clear_environment(OxideGraphicsHandle graphics);

    /**
 * @brief Removes lights added so far in the current frame.
 * @param graphics Borrowed rendering handle, valid only during the current draw callback.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_graphics_clear_lights(OxideGraphicsHandle graphics);

    /**
 * @brief Adds a point, spot, or directional light for subsequent draws; lights reset at frame start.
 * @param graphics Borrowed rendering handle, valid only during the current draw callback.
 * @param light Light value; position and direction use world coordinates.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_graphics_add_point_light(OxideGraphicsHandle graphics,
                                                         OxidePointLight light);

    /**
 * @brief Adds a point, spot, or directional light for subsequent draws; lights reset at frame start.
 * @param graphics Borrowed rendering handle, valid only during the current draw callback.
 * @param light Light value; position and direction use world coordinates.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_graphics_add_spot_light(OxideGraphicsHandle graphics,
                                                        OxideSpotLight light);

    /**
 * @brief Adds a point, spot, or directional light for subsequent draws; lights reset at frame start.
 * @param graphics Borrowed rendering handle, valid only during the current draw callback.
 * @param light Light value; position and direction use world coordinates.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_graphics_add_directional_light(OxideGraphicsHandle graphics,
                                                               OxideDirectionalLight light);

    /* ============================================================
 * Content manager
 * ============================================================ */

    /**
 * @brief Creates a game-root-relative loader using a per-user writable compiled-content cache. Writes a new owned handle on success.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_content_manager_create(OxideContentManagerHandle *result);

    /**
 * @brief Creates an owned content manager with a caller-selected cache directory.
 * @param path NUL-terminated UTF-8 cache directory; relative paths are captured against the working directory at construction.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_content_manager_create_with_cache_directory(
        const char *path, OxideContentManagerHandle *result);

    /**
 * @brief Releases this owned ContentManager handle; do not use it after a successful call.
 * @param manager Live content-manager handle.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_content_manager_destroy(OxideContentManagerHandle manager);

    /**
 * @brief Writes the UTF-8 cache-directory byte length, excluding its terminating NUL.
 * @param manager Live content-manager handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus
    oxide_content_manager_cache_directory_length(OxideContentManagerHandle manager, size_t *result);

    /**
 * @brief Copies the UTF-8 cache directory including NUL; capacity must be at least the reported byte length plus one.
 * @param manager Live content-manager handle.
 * @param destination Caller-owned output buffer, or the positive-size pixel viewport for camera binding.
 * @param capacity Number of elements available in destination, measured in the element type rather than bytes.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_content_manager_copy_cache_directory(
        OxideContentManagerHandle manager, uint8_t *destination, size_t capacity);

    /* ============================================================
 * Content loading
 * ============================================================ */

    /**
 * @brief Loads an owned mesh handle from a source file; multiple compatible glTF objects require a named-subobject load.
 * @param manager Live content-manager handle.
 * @param path NUL-terminated UTF-8 asset path; relative paths use the loader's captured game root.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_content_load_mesh(OxideContentManagerHandle manager,
                                                  const char *path, OxideMeshHandle *result);

    /**
 * @brief Loads an owned mesh handle from a source file, selecting a unique, nonempty glTF node name.
 * @param manager Live content-manager handle.
 * @param path NUL-terminated UTF-8 asset path; relative paths use the loader's captured game root.
 * @param subobject Nonempty NUL-terminated UTF-8 glTF object name, unique within the selected asset category.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_content_load_mesh_sub(OxideContentManagerHandle manager,
                                                      const char *path, const char *subobject,
                                                      OxideMeshHandle *result);

    /**
 * @brief Loads an owned material handle from a source file; multiple compatible glTF objects require a named-subobject load.
 * @param manager Live content-manager handle.
 * @param path NUL-terminated UTF-8 asset path; relative paths use the loader's captured game root.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_content_load_material(OxideContentManagerHandle manager,
                                                      const char *path,
                                                      OxideMaterialHandle *result);

    /**
 * @brief Loads an owned material handle from a source file, selecting a unique, nonempty glTF material name.
 * @param manager Live content-manager handle.
 * @param path NUL-terminated UTF-8 asset path; relative paths use the loader's captured game root.
 * @param subobject Nonempty NUL-terminated UTF-8 glTF object name, unique within the selected asset category.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_content_load_material_sub(OxideContentManagerHandle manager,
                                                          const char *path, const char *subobject,
                                                          OxideMaterialHandle *result);

    /**
 * @brief Loads an owned texture handle from a source file; multiple compatible glTF objects require a named-subobject load.
 * @param manager Live content-manager handle.
 * @param path NUL-terminated UTF-8 asset path; relative paths use the loader's captured game root.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_content_load_texture(OxideContentManagerHandle manager,
                                                     const char *path, OxideTextureHandle *result);

    /**
 * @brief Loads an owned texture handle from a source file, selecting a unique, nonempty glTF texture name.
 * @param manager Live content-manager handle.
 * @param path NUL-terminated UTF-8 asset path; relative paths use the loader's captured game root.
 * @param subobject Nonempty NUL-terminated UTF-8 glTF object name, unique within the selected asset category.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_content_load_texture_sub(OxideContentManagerHandle manager,
                                                         const char *path, const char *subobject,
                                                         OxideTextureHandle *result);

    /* ============================================================
 * Mesh
 * ============================================================ */

    /**
 * @brief Copies vertices and triangle indices into a new mesh and computes its pivot and tangent frame. Input arrays are copied.
 * @param vertices Array of model-space vertices; may be NULL only when the count is zero.
 * @param vertex_count Number of vertices in the input array.
 * @param indices Array of triangle vertex indices; may be NULL only when the count is zero.
 * @param index_count Number of indices in the input array; triangles use groups of three.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_create(const OxideVertex *vertices, size_t vertex_count,

                                            const uint32_t *indices, size_t index_count,

                                            OxideMeshHandle *result);

    /** Conservative native allocation estimates for binding runtime bookkeeping. */
    OXIDE_API OxideStatus oxide_mesh_memory_usage(OxideMeshHandle handle, uint64_t* result);
    /** Conservative native allocation estimate for binding runtime bookkeeping. */
    OXIDE_API OxideStatus oxide_texture_memory_usage(OxideTextureHandle handle, uint64_t* result);
    /** Conservative native allocation estimate for binding runtime bookkeeping. */
    OXIDE_API OxideStatus oxide_material_memory_usage(OxideMaterialHandle handle, uint64_t* result);

/**
 * @brief Releases this owned Mesh handle; do not use it after a successful call.
 * @param mesh Live mesh handle.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_destroy(OxideMeshHandle mesh);

    /**
 * @brief Number of vertices in the mesh.
 * @param mesh Live mesh handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_vertex_count(OxideMeshHandle mesh, size_t *result);

    /**
 * @brief Number of vertex indices; each group of three describes a triangle.
 * @param mesh Live mesh handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_index_count(OxideMeshHandle mesh, size_t *result);

    /**
 * @brief Model-space point placed at the transform's position when drawing or attaching this mesh.
 * @param mesh Live mesh handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_get_pivot(OxideMeshHandle mesh, OxideVec3 *result);

    /**
 * @brief Sets the model-space point used as the mesh's transformation origin.
 * @param mesh Live mesh handle.
 * @param pivot Model-space point used as the mesh transformation origin.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_set_pivot(OxideMeshHandle mesh, OxideVec3 pivot);

    /**
 * @brief Sets the pivot to the arithmetic mean of all model-space vertex positions.
 * @param mesh Live mesh handle.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_recalculate_pivot(OxideMeshHandle mesh);

    /**
 * @brief Normalized forward direction of the mesh's model-space attachment frame.
 * @param mesh Live mesh handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_get_direction(OxideMeshHandle mesh, OxideVec3 *result);

    /**
 * @brief Normalizes the nonzero model-space direction and rebuilds the attachment frame.
 * @param mesh Live mesh handle.
 * @param direction Nonzero desired world-space child direction.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_set_direction(OxideMeshHandle mesh, OxideVec3 direction);

    /**
 * @brief Normalized model-space reference axis perpendicular to the attachment direction.
 * @param mesh Live mesh handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_get_reference(OxideMeshHandle mesh, OxideVec3 *result);

    /**
 * @brief Sets a nonzero reference axis and orthogonalizes it against the attachment direction.
 * @param mesh Live mesh handle.
 * @param reference Nonzero model-space reference axis; must not be parallel to mesh direction.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_set_reference(OxideMeshHandle mesh, OxideVec3 reference);

    /**
 * @brief Normalized side axis computed from direction cross reference.
 * @param mesh Live mesh handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_get_side(OxideMeshHandle mesh, OxideVec3 *result);

    /**
 * @brief Builds an orthonormal model-space attachment frame from nonzero direction and reference vectors.
 * @param mesh Live mesh handle.
 * @param direction Nonzero desired world-space child direction.
 * @param reference Nonzero model-space reference axis; must not be parallel to mesh direction.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_set_orientation(OxideMeshHandle mesh, OxideVec3 direction,
                                                     OxideVec3 reference);

    /**
 * @brief Copies all vertices into caller-owned storage; capacity is measured in vertices and must be at least the current vertex count.
 * @param mesh Live mesh handle.
 * @param destination Caller-owned output buffer, or the positive-size pixel viewport for camera binding.
 * @param capacity Number of elements available in destination, measured in the element type rather than bytes.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_copy_vertices(OxideMeshHandle mesh, OxideVertex *destination,
                                                   size_t capacity);

    /**
 * @brief Copies all indices into caller-owned storage; capacity is measured in indices and must be at least the current index count.
 * @param mesh Live mesh handle.
 * @param destination Caller-owned output buffer, or the positive-size pixel viewport for camera binding.
 * @param capacity Number of elements available in destination, measured in the element type rather than bytes.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_copy_indices(OxideMeshHandle mesh, uint32_t *destination,
                                                  size_t capacity);

    /**
 * @brief Copies replacement vertex data into the mesh; the vertex count must remain unchanged.
 * @param mesh Live mesh handle.
 * @param vertices Array of model-space vertices; may be NULL only when the count is zero.
 * @param count Number of input elements; must match the mesh's current element count.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_set_vertices(OxideMeshHandle mesh, const OxideVertex *vertices,
                                                  size_t count);

    /**
 * @brief Copies replacement triangle indices into the mesh; the index count must remain unchanged.
 * @param mesh Live mesh handle.
 * @param indices Array of triangle vertex indices; may be NULL only when the count is zero.
 * @param count Number of input elements; must match the mesh's current element count.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mesh_set_indices(OxideMeshHandle mesh, const uint32_t *indices,
                                                 size_t count);

    /* ============================================================
 * Texture
 * ============================================================ */

    /**
 * @brief Releases this owned Texture handle; do not use it after a successful call.
 * @param texture Live texture handle.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_texture_destroy(OxideTextureHandle texture);

    /**
 * @brief Creates a texture from row-major RGBA8 bytes; requires exactly width * height * 4 bytes. Pixel data is copied.
 * @param width Width in pixels.
 * @param height Height in pixels.
 * @param pixels Row-major RGBA8 bytes, copied by the call; may be NULL only for an empty input.
 * @param pixel_count Number of input bytes; must equal width * height * 4.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_texture_create_rgba(uint32_t width, uint32_t height,
                                                    const uint8_t *pixels, size_t pixel_count,
                                                    OxideTextureHandle *result);

    /**
 * @brief Creates an opaque or translucent 1x1 RGBA8 texture, clamping color channels to [0, 1].
 * @param color Floating-point RGBA color.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_texture_solid(OxideColor color, OxideTextureHandle *result);

    /**
 * @brief Texture width in pixels.
 * @param texture Live texture handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_texture_width(OxideTextureHandle texture, uint32_t *result);

    /**
 * @brief Texture height in pixels.
 * @param texture Live texture handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_texture_height(OxideTextureHandle texture, uint32_t *result);

    /* ============================================================
 * Material
 * ============================================================ */

    /**
 * @brief Creates an owned texture handle referring to the material's immutable normal map; destroy this handle independently.
 * @param material Live material handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_normal_texture(OxideMaterialHandle material,
                                                        OxideTextureHandle *result);
    /**
 * @brief Sets tangent-space normal map; RGB encodes a direction from -1 to 1.
 * @param material Live material handle.
 * @param texture Live texture handle.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_set_normal_texture(OxideMaterialHandle material,
                                                            OxideTextureHandle texture);
    /**
 * @brief Finite multiplier applied to the normal map's XY components; zero disables perturbation.
 * @param material Live material handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_get_normal_strength(OxideMaterialHandle material,
                                                             float *result);
    /**
 * @brief Sets finite multiplier applied to the normal map's XY components; zero disables perturbation.
 * @param material Live material handle.
 * @param value Replacement material property; see the range and units in this function's description.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_set_normal_strength(OxideMaterialHandle material,
                                                             float value);
    /**
 * @brief RGBA multiplier applied to the base-color texture.
 * @param material Live material handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_get_base_color(OxideMaterialHandle material,
                                                        OxideColor *result);
    /**
 * @brief Sets rGBA multiplier applied to the base-color texture.
 * @param material Live material handle.
 * @param value Replacement material property; see the range and units in this function's description.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_set_base_color(OxideMaterialHandle material,
                                                        OxideColor value);
    /**
 * @brief Metallic factor in [0, 1]: zero is dielectric and one is metallic.
 * @param material Live material handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_get_metallic(OxideMaterialHandle material, float *result);
    /**
 * @brief Sets metallic factor in [0, 1]: zero is dielectric and one is metallic.
 * @param material Live material handle.
 * @param value Replacement material property; see the range and units in this function's description.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_set_metallic(OxideMaterialHandle material, float value);
    /**
 * @brief Perceptual roughness in [0, 1]: zero is smooth and one is fully rough.
 * @param material Live material handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_get_roughness(OxideMaterialHandle material, float *result);
    /**
 * @brief Sets perceptual roughness in [0, 1]: zero is smooth and one is fully rough.
 * @param material Live material handle.
 * @param value Replacement material property; see the range and units in this function's description.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_set_roughness(OxideMaterialHandle material, float value);
    /**
 * @brief RGB color emitted by the surface, multiplied by emissive strength.
 * @param material Live material handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_get_emissive_color(OxideMaterialHandle material,
                                                            OxideColor *result);
    /**
 * @brief Sets rGB color emitted by the surface, multiplied by emissive strength.
 * @param material Live material handle.
 * @param value Replacement material property; see the range and units in this function's description.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_set_emissive_color(OxideMaterialHandle material,
                                                            OxideColor value);
    /**
 * @brief Finite, non-negative multiplier applied to the emissive color.
 * @param material Live material handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_get_emissive_strength(OxideMaterialHandle material,
                                                               float *result);
    /**
 * @brief Sets finite, non-negative multiplier applied to the emissive color.
 * @param material Live material handle.
 * @param value Replacement material property; see the range and units in this function's description.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_set_emissive_strength(OxideMaterialHandle material,
                                                               float value);

    /**
 * @brief Releases this owned Material handle; do not use it after a successful call.
 * @param material Live material handle.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_destroy(OxideMaterialHandle material);

    /**
 * @brief Creates a material using a base-color texture, metallic factor zero, roughness one, and no emission. Writes a new owned handle on success.
 * @param texture Live texture handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_create(OxideTextureHandle texture,
                                                OxideMaterialHandle *result);

    /**
 * @brief Creates an untextured-looking material from a solid-color base texture.
 * @param color Floating-point RGBA color.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_solid(OxideColor color, OxideMaterialHandle *result);

    /**
 * @brief Creates an owned texture handle referring to the material's immutable base image; destroy this handle independently.
 * @param material Live material handle.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_material_base_texture(OxideMaterialHandle material,
                                                      OxideTextureHandle *result);

    /* ============================================================
 * Attachment
 * ============================================================ */

    /**
 * @brief Returns a child transform aligning model-space attachment points using a world-space direction, twist angle, and child scale.
 * @param parent Live parent mesh handle.
 * @param parent_transform World-space placement of the parent mesh.
 * @param parent_attach_point Attachment position in the parent's model coordinates.
 * @param child Live child mesh handle.
 * @param child_attach_point Attachment position in the child's model coordinates.
 * @param direction Nonzero desired world-space child direction.
 * @param rotation Additional twist about direction.
 * @param scale Component-wise child scale.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_transform_from_attachment(
        OxideMeshHandle parent, OxideTransform parent_transform, OxideVec3 parent_attach_point,

        OxideMeshHandle child, OxideVec3 child_attach_point,

        OxideVec3 direction, OxideAngle rotation, OxideVec3 scale,

        OxideTransform *result);

    /* ============================================================
 * Collision
 * ============================================================ */

    /**
 * @brief Tests intersection of two transformed triangle meshes, including containment, using their model-space pivots.
 * @param mesh_a First live mesh handle.
 * @param transform_a First mesh's world-space placement.
 * @param mesh_b Second live mesh handle.
 * @param transform_b Second mesh's world-space placement.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_collision_collides(OxideMeshHandle mesh_a,
                                                   OxideTransform transform_a,

                                                   OxideMeshHandle mesh_b,
                                                   OxideTransform transform_b,

                                                   uint8_t *result);

    /** Nearest triangle intersection; this value owns no resources. */
    typedef struct OxideRayHit {
        /** World-space distance, independent of direction magnitude. */
        float distance;
        /** World-space intersection position. */
        OxideVec3 position;
        /** Unit geometric normal following transformed winding, including reflections. */
        OxideVec3 normal;
        /** Weights for the triangle vertices in original index-buffer order. */
        OxideVec3 barycentric;
        /** Original zero-based triangle number, before BVH reordering. */
        uint32_t triangle_index;
    } OxideRayHit;

    /** Finds the nearest hit on either face using the mesh pivot and world transform.
     * Direction must be finite and nonzero; it is normalized internally. Origin and
     * transform must be finite. max_distance is an inclusive nonnegative world-space
     * limit (INFINITY for unlimited). Degenerate triangles/coplanar rays miss.
     * Both output pointers must be non-NULL. On success found is 0 or 1; hit is zeroed
     * on a miss. Errors leave outputs unchanged. Equal-distance ties use the lowest
     * original triangle index. No resource is created or returned.
     */
    OXIDE_API OxideStatus oxide_collision_raycast(OxideMeshHandle mesh,
        OxideTransform transform, OxideVec3 origin, OxideVec3 direction,
        float max_distance, OxideRayHit *hit, uint8_t *found);

    /** Closest DrawMesh instance in the most recently completed game-thread frame.
     * source_mesh is the original draw's borrowed mesh token, for identification;
     * low-level callers must retain its owner to use the token as a mesh handle.
     * Managed bindings retain/return the original wrapper automatically.
     */
    typedef struct OxideWorldRayHit {
        OxideRayHit hit;
        OxideTransform transform;
        uint64_t mesh_id;
        uint64_t instance_id;
        uint64_t source_mesh;
    } OxideWorldRayHit;

    /** Open world query. Same ray validation/outputs contract as per-mesh raycast.
     * Empty before the first completed draw and after graphics shutdown. Queries
     * use drawn snapshots, including off-camera/transparent mesh submissions.
     * A miss sets found=0; hit has default values. Errors leave outputs unchanged.
     */
    OXIDE_API OxideStatus oxide_collision_raycast_world(OxideVec3 origin,
        OxideVec3 direction, float max_distance, OxideWorldRayHit *hit, uint8_t *found);

    /** DrawMesh with a gameplay instance ID for open raycast results; zero is untagged.
     * Rendering and transparency match oxide_graphics_draw_mesh_with_transparency.
     */
    OXIDE_API OxideStatus oxide_graphics_draw_mesh_instance(OxideGraphicsHandle graphics,
        OxideMeshHandle mesh, OxideMaterialHandle material, OxideTransform transform,
        float transparency, uint64_t instance_id);

    /* ============================================================
 * Input
 * ============================================================ */

    /** Physical keyboard keys, independent of text input and keyboard layout. */
    typedef enum OxideKey
    {

        /** Physical a key. */
        OXIDE_KEY_A = 0,
        /** Physical b key. */
        OXIDE_KEY_B,
        /** Physical c key. */
        OXIDE_KEY_C,
        /** Physical d key. */
        OXIDE_KEY_D,

        /** Physical e key. */
        OXIDE_KEY_E,
        /** Physical f key. */
        OXIDE_KEY_F,
        /** Physical g key. */
        OXIDE_KEY_G,
        /** Physical h key. */
        OXIDE_KEY_H,

        /** Physical i key. */
        OXIDE_KEY_I,
        /** Physical j key. */
        OXIDE_KEY_J,
        /** Physical k key. */
        OXIDE_KEY_K,
        /** Physical l key. */
        OXIDE_KEY_L,

        /** Physical m key. */
        OXIDE_KEY_M,
        /** Physical n key. */
        OXIDE_KEY_N,
        /** Physical o key. */
        OXIDE_KEY_O,
        /** Physical p key. */
        OXIDE_KEY_P,

        /** Physical q key. */
        OXIDE_KEY_Q,
        /** Physical r key. */
        OXIDE_KEY_R,
        /** Physical s key. */
        OXIDE_KEY_S,
        /** Physical t key. */
        OXIDE_KEY_T,

        /** Physical u key. */
        OXIDE_KEY_U,
        /** Physical v key. */
        OXIDE_KEY_V,
        /** Physical w key. */
        OXIDE_KEY_W,
        /** Physical x key. */
        OXIDE_KEY_X,

        /** Physical y key. */
        OXIDE_KEY_Y,
        /** Physical z key. */
        OXIDE_KEY_Z,

        /** Top-row digit 0 key. */
        OXIDE_KEY_0,
        /** Top-row digit 1 key. */
        OXIDE_KEY_1,
        /** Top-row digit 2 key. */
        OXIDE_KEY_2,
        /** Top-row digit 3 key. */
        OXIDE_KEY_3,

        /** Top-row digit 4 key. */
        OXIDE_KEY_4,
        /** Top-row digit 5 key. */
        OXIDE_KEY_5,
        /** Top-row digit 6 key. */
        OXIDE_KEY_6,
        /** Top-row digit 7 key. */
        OXIDE_KEY_7,

        /** Top-row digit 8 key. */
        OXIDE_KEY_8,
        /** Top-row digit 9 key. */
        OXIDE_KEY_9,

        /** Physical escape key. */
        OXIDE_KEY_ESCAPE,
        /** Physical space key. */
        OXIDE_KEY_SPACE,
        /** Physical enter key. */
        OXIDE_KEY_ENTER,

        /** Physical tab key. */
        OXIDE_KEY_TAB,
        /** Physical backspace key. */
        OXIDE_KEY_BACKSPACE,

        /** Physical left shift key. */
        OXIDE_KEY_LEFT_SHIFT,
        /** Physical right shift key. */
        OXIDE_KEY_RIGHT_SHIFT,

        /** Physical left control key. */
        OXIDE_KEY_LEFT_CONTROL,
        /** Physical right control key. */
        OXIDE_KEY_RIGHT_CONTROL,

        /** Physical left alt key. */
        OXIDE_KEY_LEFT_ALT,
        /** Physical right alt key. */
        OXIDE_KEY_RIGHT_ALT,

        /** Physical up key. */
        OXIDE_KEY_UP,
        /** Physical down key. */
        OXIDE_KEY_DOWN,
        /** Physical left key. */
        OXIDE_KEY_LEFT,
        /** Physical right key. */
        OXIDE_KEY_RIGHT,

        /** Physical insert key. */
        OXIDE_KEY_INSERT,
        /** Physical delete key. */
        OXIDE_KEY_DELETE,
        /** Physical home key. */
        OXIDE_KEY_HOME,
        /** Physical end key. */
        OXIDE_KEY_END,

        /** Physical page up key. */
        OXIDE_KEY_PAGE_UP,
        /** Physical page down key. */
        OXIDE_KEY_PAGE_DOWN,

        /** Physical f1 key. */
        OXIDE_KEY_F1,
        /** Physical f2 key. */
        OXIDE_KEY_F2,
        /** Physical f3 key. */
        OXIDE_KEY_F3,
        /** Physical f4 key. */
        OXIDE_KEY_F4,

        /** Physical f5 key. */
        OXIDE_KEY_F5,
        /** Physical f6 key. */
        OXIDE_KEY_F6,
        /** Physical f7 key. */
        OXIDE_KEY_F7,
        /** Physical f8 key. */
        OXIDE_KEY_F8,

        /** Physical f9 key. */
        OXIDE_KEY_F9,
        /** Physical f10 key. */
        OXIDE_KEY_F10,
        /** Physical f11 key. */
        OXIDE_KEY_F11,
        /** Physical f12 key. */
        OXIDE_KEY_F12
    } OxideKey;

    /** Physical mouse button, including OS-specific additional button indices. */
    typedef enum OxideMouseButton
    {

        /** Left mouse button. */
        OXIDE_MOUSE_BUTTON_LEFT = 0,

        /** Right mouse button. */
        OXIDE_MOUSE_BUTTON_RIGHT = 1,

        /** Middle mouse button. */
        OXIDE_MOUSE_BUTTON_MIDDLE = 2,

        /** Back mouse button. */
        OXIDE_MOUSE_BUTTON_BACK = 3,

        /** Forward mouse button. */
        OXIDE_MOUSE_BUTTON_FORWARD = 4
    } OxideMouseButton;

    /** Current and previous physical key state for held and per-frame transition queries. */
    typedef struct OxideKeyboardState
    {
        /** Current-frame key bitset; key value selects bit key % 64 in word key / 64. */
        uint64_t current[2];
        /** Previous-frame key bitset, using the same layout as current. */
        uint64_t previous[2];
    } OxideKeyboardState;

    /** Mouse snapshot; focus loss releases held buttons and clears motion/scroll. Unfocused input is ignored. */
    typedef struct OxideMouseState
    {
        /** Current button bits: named buttons use bits 0 through 4; additional indices 0 through 58 use bits 5 through 63. */
        uint64_t current_buttons;
        /** Previous-frame button bits, using the same layout as current_buttons. */
        uint64_t previous_buttons;
        /** Cursor position in window-relative physical pixels. */
        OxideVec2 position;
        /** Raw mouse motion accumulated this frame in device-reported units. */
        OxideVec2 delta;
        /** Scroll accumulated this frame, in lines or pixels according to the OS event. */
        OxideVec2 scroll_delta;
    } OxideMouseState;

    /**
 * @brief Writes current and previous physical key bitsets for this frame.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_keyboard_get_state(OxideKeyboardState *result);

    /**
 * @brief Writes current/previous button bits, physical-pixel position, raw delta, and scroll delta.
 * @param result [out] Non-NULL output pointer. Written on success; inspect only after OXIDE_STATUS_OK. Resource ownership is specified by the operation.
 * @return OXIDE_STATUS_OK on success; otherwise a status code with a thread-local diagnostic.
 */
    OXIDE_API OxideStatus oxide_mouse_get_state(OxideMouseState *result);


    /** Owned immutable decoded audio handle; destroy once. Playback retains its samples. */
    typedef uint64_t OxideAudioHandle;
    /** Owned shared live settings handle; sources retain their settings independently. */
    typedef uint64_t OxideAudioSettingsHandle;
    /** Owned single-playback source handle; destruction stops the source. */
    typedef uint64_t OxideAudioSourceHandle;
    /** Owned audio viewpoint handle; activation retains native listener state. */
    typedef uint64_t OxideAudioListenerHandle;
    /** Atomic settings snapshot. Start with oxide_audio_settings_create/get defaults.
     * Set validates all fields before changing any value. No occlusion is performed.
     */
    typedef struct OxideAudioSettingsValues {
        /** Linear gain in [0,16], default 1. */ float volume;
        /** Playback-rate ratio in [1/16,16], default 1. */ float pitch;
        /** Positive attenuation-start distance, default 1. */ float reference_distance;
        /** Cutoff distance greater than reference_distance, default 50. */ float max_distance;
        /** Inverse-distance exponent in [0,16], default 1. */ float rolloff;
        /** Low-pass Hz in [20,24000]; default 24000 bypasses filtering. */ float low_pass_cutoff;
        /** Amplitude-modulation Hz in [0,100], default 0. */ float modulation_frequency;
        /** Amplitude-modulation depth in [0,1], default 0. */ float modulation_depth;
        /** Exactly 0 or 1, default 0. */ uint32_t looping;
    } OxideAudioSettingsValues;
    /** Playback state returned by oxide_audio_source_get_state. */
    typedef enum OxidePlaybackState {
        /** No active clip, or nonlooping playback ended. */ OXIDE_PLAYBACK_STOPPED=0,
        /** Cursor advances, even outside audible range. */ OXIDE_PLAYBACK_PLAYING=1,
        /** Retains clip and cursor without advancing. */ OXIDE_PLAYBACK_PAUSED=2
    } OxidePlaybackState;
    /** Audio destroy. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_destroy(OxideAudioHandle handle);
    /** Audio settings destroy. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_settings_destroy(OxideAudioSettingsHandle handle);
    /** Audio source destroy. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_source_destroy(OxideAudioSourceHandle handle);
    /** Audio listener destroy. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_listener_destroy(OxideAudioListenerHandle handle);
    /** Copies 1..67108864 finite mono samples in [-1,1] at 8000..192000 Hz. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_create_samples(const float * samples, size_t count, uint32_t rate, OxideAudioHandle *result);
    /** Returns decoded sample rate, mono sample count, and duration in seconds. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_metadata(OxideAudioHandle handle, uint32_t *rate, uint64_t *count, double *duration);
    /** Audio settings create. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_settings_create(OxideAudioSettingsHandle *result);
    /** Audio settings get. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_settings_get(OxideAudioSettingsHandle handle, OxideAudioSettingsValues *result);
    /** Validates and replaces all controls atomically; sources sharing these settings update live. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_settings_set(OxideAudioSettingsHandle handle, OxideAudioSettingsValues values);
    /** Changes both bounds atomically, with 0 < reference < maximum. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_settings_set_distance_range(OxideAudioSettingsHandle handle, float reference, float maximum);
    /** Audio settings set looping. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_settings_set_looping(OxideAudioSettingsHandle handle, uint32_t looping);
    /** Audio settings set volume. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_settings_set_volume(OxideAudioSettingsHandle handle, float value);
    /** Audio settings set pitch. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_settings_set_pitch(OxideAudioSettingsHandle handle, float value);
    /** Audio settings set reference distance. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_settings_set_reference_distance(OxideAudioSettingsHandle handle, float value);
    /** Audio settings set max distance. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_settings_set_max_distance(OxideAudioSettingsHandle handle, float value);
    /** Audio settings set rolloff. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_settings_set_rolloff(OxideAudioSettingsHandle handle, float value);
    /** Audio settings set low pass cutoff. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_settings_set_low_pass_cutoff(OxideAudioSettingsHandle handle, float value);
    /** Audio settings set modulation frequency. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_settings_set_modulation_frequency(OxideAudioSettingsHandle handle, float value);
    /** Audio settings set modulation depth. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_settings_set_modulation_depth(OxideAudioSettingsHandle handle, float value);
    /** Creates a source, opening output lazily; position/direction must be finite and direction nonzero. Returns an audio error if no device is available. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_source_create(OxideVec3 position, OxideAudioSettingsHandle settings_handle, OxideVec3 direction, OxideAudioSourceHandle *result);
    /** Replaces playback with omnidirectional distance attenuation. Retains clip samples. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_source_play(OxideAudioSourceHandle handle, OxideAudioHandle clip);
    /** Replaces playback with distance and cone attenuation. Angles are half-angles, 0 <= inner <= outer <= pi; outer_volume is in [0,1]. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_source_play_directional(OxideAudioSourceHandle handle, OxideAudioHandle clip, OxideAngle inner, OxideAngle outer, float outer_volume);
    /** Audio source set cone. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_source_set_cone(OxideAudioSourceHandle handle, OxideAngle inner, OxideAngle outer, float outer_volume);
    /** Audio source set settings. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_source_set_settings(OxideAudioSourceHandle handle, OxideAudioSettingsHandle settings_handle);
    /** Returns a new owned handle sharing this source's live settings; caller must destroy it. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_source_get_settings(OxideAudioSourceHandle handle, OxideAudioSettingsHandle *result);
    /** Writes 0=stopped, 1=playing, 2=paused; reports output failures. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_source_get_state(OxideAudioSourceHandle handle, uint32_t *result);
    /** Audio source pause. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_source_pause(OxideAudioSourceHandle handle);
    /** Audio source resume. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_source_resume(OxideAudioSourceHandle handle);
    /** Audio source stop. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_source_stop(OxideAudioSourceHandle handle);
    /** Audio listener create. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_listener_create(OxideAudioListenerHandle *result);
    /** Selects this listener. Later changes apply live; activation retains its native state. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_listener_activate(OxideAudioListenerHandle handle);
    /** Audio listener set orientation. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_listener_set_orientation(OxideAudioListenerHandle handle, OxideVec3 forward, OxideVec3 up);
    /** Audio source get position. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_source_get_position(OxideAudioSourceHandle handle, OxideVec3 *result);
    /** Audio source set position. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_source_set_position(OxideAudioSourceHandle handle, OxideVec3 value);
    /** Audio source get direction. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_source_get_direction(OxideAudioSourceHandle handle, OxideVec3 *result);
    /** Audio source set direction. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_source_set_direction(OxideAudioSourceHandle handle, OxideVec3 value);
    /** Audio listener get position. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_listener_get_position(OxideAudioListenerHandle handle, OxideVec3 *result);
    /** Audio listener set position. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_listener_set_position(OxideAudioListenerHandle handle, OxideVec3 value);
    /** Audio listener get direction. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_listener_get_direction(OxideAudioListenerHandle handle, OxideVec3 *result);
    /** Audio listener get up. Output pointers must be non-null. */
    OXIDE_API OxideStatus oxide_audio_listener_get_up(OxideAudioListenerHandle handle, OxideVec3 *result);
    /** Loads/cache-decodes WAV or MP3, averaging multichannel input to mono. Does not open output. */
    OXIDE_API OxideStatus oxide_content_load_audio(OxideContentManagerHandle manager, const char *path, OxideAudioHandle *result);
    /** Same loader; nonempty subobject names are unsupported and return a content error. */
    OXIDE_API OxideStatus oxide_content_load_audio_sub(OxideContentManagerHandle manager, const char *path, const char *subobject, OxideAudioHandle *result);

    /** World-space image corners and a unit normal selecting the visible front side.
     * Construct with oxide_rect3d_create; raw values are revalidated when bound.
     */
    typedef struct OxideRect3D {
        /** Image top-left world corner. */ OxideVec3 top_left;
        /** Image top-right world corner. */ OxideVec3 top_right;
        /** Image bottom-right world corner. */ OxideVec3 bottom_right;
        /** Image bottom-left world corner. */ OxideVec3 bottom_left;
        /** Unit normal selecting the visible front. */ OxideVec3 normal;
    } OxideRect3D;
    /** Validates a rectangle and normalizes its perpendicular normal. Output must be non-null. */
    OXIDE_API OxideStatus oxide_rect3d_create(OxideVec3 top_left, OxideVec3 top_right, OxideVec3 bottom_right, OxideVec3 bottom_left, OxideVec3 normal, OxideRect3D *result);
    /** Binds a world-space camera surface, automatically visible in screen-bound cameras.
     * Bind visible surfaces every frame; at most 16 distinct rectangles. Feed cameras
     * omit all monitor surfaces. Default image size is 512 pixels on the longest edge.
     * Equal rectangles share an image; the last binding wins.
     */
    OXIDE_API OxideStatus oxide_graphics_bind_camera_3d(OxideGraphicsHandle graphics, OxideCameraHandle camera, OxideRect3D destination);
    /** Explicit width/height must both be 1..2048, or both zero for automatic size.
     * The camera aspect follows the world rectangle. A rectangle cannot use different
     * resolutions in one frame. Rendering and resource transitions are automatic.
     */
    OXIDE_API OxideStatus oxide_graphics_bind_camera_3d_with_resolution(OxideGraphicsHandle graphics, OxideCameraHandle camera, OxideRect3D destination, uint32_t width, uint32_t height);


    /** A contiguous f64 buffer supplied to an Oxide native execution plan.
     * This low-level entry point supports the Python @oxide.native compiler.
     */
    typedef struct OxideNativeBuffer {
        /** Address of length contiguous double values. */ void *data;
        /** Number of addressable values. */ size_t length;
    } OxideNativeBuffer;
    /** Validates and executes a Python-compiled numeric plan.
     * Buffers must cover iteration_count values. parallel permits independent
     * iterations to run concurrently. Program bytes are an internal format.
     */
    OXIDE_API OxideStatus oxide_native_execute_f64(const uint8_t *program, size_t program_length, const OxideNativeBuffer *buffers, size_t buffer_count, const double *scalars, size_t scalar_count, size_t iteration_count, uint8_t parallel);

#ifdef __cplusplus
}
#endif

#endif
