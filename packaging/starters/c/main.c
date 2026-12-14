#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>

#include <oxide.h>

typedef struct Game
{
    OxideMeshHandle cube_mesh;
    OxideMaterialHandle cube_material;
    OxideCameraHandle camera;
    OxideTransform cube_transform;
    OxideDirectionalLight light;
    float camera_pitch;
    float camera_yaw;
    bool captured;
    bool failed;
} Game;

static bool check(Game *game, OxideStatus status)
{
    if (status == OXIDE_STATUS_OK)
    {
        return true;
    }

    fprintf(stderr, "Oxide error: %s\n", oxide_last_error_message());
    game->failed = true;
    oxide_app_exit();
    return false;
}

static OxideVec3 add(OxideVec3 a, OxideVec3 b)
{
    return (OxideVec3){a.x + b.x, a.y + b.y, a.z + b.z};
}

static OxideVec3 subtract(OxideVec3 a, OxideVec3 b)
{
    return (OxideVec3){a.x - b.x, a.y - b.y, a.z - b.z};
}

static OxideVec3 multiply(OxideVec3 vector, float scalar)
{
    return (OxideVec3){vector.x * scalar, vector.y * scalar, vector.z * scalar};
}

static float length(OxideVec3 vector)
{
    return sqrtf(vector.x * vector.x + vector.y * vector.y + vector.z * vector.z);
}

static OxideVec3 normalized(OxideVec3 vector)
{
    float magnitude = length(vector);
    return magnitude > 0.0f ? multiply(vector, 1.0f / magnitude) : vector;
}

static bool key_down(const OxideKeyboardState *keyboard, OxideKey key)
{
    uint32_t value = (uint32_t)key;
    return (keyboard->current[value / 64] & (UINT64_C(1) << (value % 64))) != 0;
}

static bool key_pressed(const OxideKeyboardState *keyboard, OxideKey key)
{
    uint32_t value = (uint32_t)key;
    uint64_t mask = UINT64_C(1) << (value % 64);
    return (keyboard->current[value / 64] & mask) != 0 &&
           (keyboard->previous[value / 64] & mask) == 0;
}

static bool mouse_pressed(const OxideMouseState *mouse, OxideMouseButton button)
{
    uint64_t mask = UINT64_C(1) << (uint32_t)button;
    return (mouse->current_buttons & mask) != 0 && (mouse->previous_buttons & mask) == 0;
}

static bool create_cube(Game *game)
{
    const OxideVec3 faces[][3] = {
        {{0, 0, 1}, {1, 0, 0}, {0, 1, 0}},
        {{0, 0, -1}, {-1, 0, 0}, {0, 1, 0}},
        {{1, 0, 0}, {0, 0, -1}, {0, 1, 0}},
        {{-1, 0, 0}, {0, 0, 1}, {0, 1, 0}},
        {{0, 1, 0}, {1, 0, 0}, {0, 0, -1}},
        {{0, -1, 0}, {1, 0, 0}, {0, 0, 1}},
    };
    const float corners[][2] = {{-1, -1}, {1, -1}, {1, 1}, {-1, 1}};
    OxideVertex vertices[24] = {0};
    uint32_t indices[36] = {0};

    for (uint32_t face = 0; face < 6; ++face)
    {
        OxideVec3 normal = faces[face][0];
        OxideVec3 right = faces[face][1];
        OxideVec3 up = faces[face][2];
        uint32_t start = face * 4;

        for (uint32_t corner = 0; corner < 4; ++corner)
        {
            float x = corners[corner][0];
            float y = corners[corner][1];
            vertices[start + corner].position =
                multiply(add(add(normal, multiply(right, x)), multiply(up, y)), 0.5f);
            vertices[start + corner].normal = normal;
            vertices[start + corner].tex_coord =
                (OxideVec2){(x + 1.0f) * 0.5f, (y + 1.0f) * 0.5f};
        }

        uint32_t *output = &indices[face * 6];
        output[0] = start;
        output[1] = start + 2;
        output[2] = start + 1;
        output[3] = start;
        output[4] = start + 3;
        output[5] = start + 2;
    }

    return check(game, oxide_mesh_create(vertices, 24, indices, 36, &game->cube_mesh));
}

static void initialize(void *user_data)
{
    Game *game = user_data;
    if (!create_cube(game))
    {
        return;
    }
    if (!check(game, oxide_material_solid(
                         (OxideColor){1, 0, 0, 1}, &game->cube_material)))
    {
        return;
    }
    if (!check(game, oxide_camera_create(&game->camera)) ||
        !check(game, oxide_camera_set_position(game->camera, (OxideVec3){0, 0, 5})) ||
        !check(game, oxide_directional_light_init(
                         (OxideVec3){-0.5f, -0.5f, -0.5f},
                         (OxideColor){1, 1, 1, 1}, 2.0f, &game->light)))
    {
        return;
    }

    game->cube_transform = (OxideTransform){
        .rotation = {0, 0, 0, 1},
        .scale = {1, 1, 1},
    };
    check(game, oxide_app_set_window_name(
                    "MyGame | Click to capture - WASD to move - Esc to release"));
}

static void update(void *user_data, OxideGameTime time)
{
    Game *game = user_data;
    OxideKeyboardState keyboard;
    OxideMouseState mouse;
    if (game->failed || !check(game, oxide_keyboard_get_state(&keyboard)) ||
        !check(game, oxide_mouse_get_state(&mouse)))
    {
        return;
    }

    if (mouse_pressed(&mouse, OXIDE_MOUSE_BUTTON_LEFT) && !game->captured)
    {
        game->captured = true;
        if (!check(game, oxide_app_set_cursor_visible(0)) ||
            !check(game, oxide_app_set_cursor_grabbed(1)))
        {
            return;
        }
    }

    if (key_pressed(&keyboard, OXIDE_KEY_ESCAPE))
    {
        if (game->captured)
        {
            game->captured = false;
            check(game, oxide_app_set_cursor_grabbed(0));
            check(game, oxide_app_set_cursor_visible(1));
        }
        else
        {
            check(game, oxide_app_exit());
        }
        return;
    }

    if (game->captured)
    {
        const float limit = 1.57079632679f - 0.01f;
        game->camera_yaw -= mouse.delta.x * 0.0025f;
        game->camera_pitch -= mouse.delta.y * 0.0025f;
        if (game->camera_pitch < -limit) game->camera_pitch = -limit;
        if (game->camera_pitch > limit) game->camera_pitch = limit;
    }

    if (!check(game, oxide_camera_set_euler(
                         game->camera,
                         (OxideAngle){game->camera_pitch},
                         (OxideAngle){game->camera_yaw},
                         (OxideAngle){0})))
    {
        return;
    }

    float sine = sinf(game->camera_yaw);
    float cosine = cosf(game->camera_yaw);
    OxideVec3 forward = {-sine, 0, -cosine};
    OxideVec3 right = {cosine, 0, -sine};
    OxideVec3 movement = {0};
    if (key_down(&keyboard, OXIDE_KEY_W)) movement = add(movement, forward);
    if (key_down(&keyboard, OXIDE_KEY_S)) movement = subtract(movement, forward);
    if (key_down(&keyboard, OXIDE_KEY_D)) movement = add(movement, right);
    if (key_down(&keyboard, OXIDE_KEY_A)) movement = subtract(movement, right);
    if (key_down(&keyboard, OXIDE_KEY_SPACE)) movement.y += 1;
    if (key_down(&keyboard, OXIDE_KEY_LEFT_SHIFT) ||
        key_down(&keyboard, OXIDE_KEY_RIGHT_SHIFT)) movement.y -= 1;

    if (length(movement) > 0)
    {
        check(game, oxide_camera_translate_by(
                        game->camera,
                        multiply(normalized(movement), 5.0f * (float)time.delta_seconds)));
    }
}

static void draw(void *user_data, OxideGraphicsHandle graphics)
{
    Game *game = user_data;
    OxideRect viewport;
    if (game->failed || !check(game, oxide_graphics_full_rect(graphics, &viewport)) ||
        !check(game, oxide_graphics_bind_camera(graphics, game->camera, viewport)) ||
        !check(game, oxide_graphics_add_directional_light(graphics, game->light)))
    {
        return;
    }
    check(game, oxide_graphics_draw_mesh(
                    graphics, game->cube_mesh, game->cube_material, game->cube_transform));
}

int main(void)
{
    Game game = {0};
    OxideGameCallbacks callbacks = {
        .user_data = &game,
        .initialize = initialize,
        .update = update,
        .draw = draw,
    };
    OxideStatus run_status = oxide_run(
        (OxideAppConfig){.title = "MyGame", .width = 1280, .height = 720},
        callbacks);

    if (game.camera.value != 0) oxide_camera_destroy(game.camera);
    if (game.cube_material.value != 0) oxide_material_destroy(game.cube_material);
    if (game.cube_mesh.value != 0) oxide_mesh_destroy(game.cube_mesh);

    if (run_status != OXIDE_STATUS_OK)
    {
        fprintf(stderr, "Oxide error: %s\n", oxide_last_error_message());
        return 1;
    }
    return game.failed ? 1 : 0;
}
