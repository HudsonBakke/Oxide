"""Public Python interface to Oxide. Build the native DLL before importing this package."""

from ._version import __version__

from .input import (
    Keyboard,
    KeyboardState,
    Keys,
    Mouse,
    MouseButtons,
    MouseState,
)
from .errors import (
    ContentError,
    AudioError,
    GraphicsError,
    InternalError,
    InvalidArgumentError,
    InvalidOperationError,
    OxideError,
    OxideStatus,
)
from .audio import Audio, AudioSettings, AudioSource, AudioListener, PlaybackState
from .collision import RayHit, WorldRayHit, collides, raycast, raycast_world
from .app import (
    AppConfig,
    Game,
    GameTime,
)

from .math import (
    Angle,
    Quaternion,
    Rect,
    Rect3D,
    Transform,
    Vec2,
    Vec3,
    Vec4,
)

from .content import (
    ContentManager,
    Material,
    Mesh,
    Texture,
    Vertex,
)

from .native import (
    Buffer,
    NativeCompileError,
    NativeFunction,
    native,
    parallel,
)

from .graphics import (
    Draw2DOptions,
    TextOptions,
    Camera,
    Color,
    DirectionalLight,
    DirectionalShadowSettings,
    ShadowSettings,
    LightSource,
    Graphics,
    PointLight,
    SpotLight,
)

__all__ = [
    "Buffer",
    "NativeCompileError",
    "NativeFunction",
    "native",
    "parallel",
    "Draw2DOptions", "TextOptions",
    "Audio", "AudioSettings", "AudioSource", "AudioListener", "PlaybackState", "AudioError",
    "Keyboard",
    "KeyboardState",
    "Keys",
    "Mouse",
    "MouseButtons",
    "MouseState",
    "ContentError",
    "GraphicsError",
    "InternalError",
    "InvalidArgumentError",
    "InvalidOperationError",
    "OxideError",
    "OxideStatus",
    "collides", "raycast", "RayHit", "raycast_world", "WorldRayHit",
    "Angle",
    "AppConfig",
    "Game",
    "GameTime",
    "Quaternion",
    "Rect",
    "Rect3D",
    "Transform",
    "Vec2",
    "Vec3",
    "Vec4",
    "ContentManager",
    "Material",
    "Mesh",
    "Texture",
    "Vertex",
    "Camera",
    "Color",
    "DirectionalLight",
    "DirectionalShadowSettings",
    "ShadowSettings",
    "LightSource",
    "Graphics",
    "PointLight",
    "SpotLight",
]
