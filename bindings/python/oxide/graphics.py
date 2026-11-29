"""Camera, lighting, and rendering commands for a draw callback."""

from __future__ import annotations

from dataclasses import dataclass, field
import ctypes
import math

from . import _native
from .math import (
    Angle,
    Quaternion,
    Rect,
    Rect3D,
    Transform,
    Vec3,
    Vec2,
)
from .content import Material, Mesh, Texture, _OwnedResource


class Color(ctypes.Structure):
    """Floating-point RGBA color; values are stored without clamping.

    Attributes:
        r: Red component.
        g: Green component.
        b: Blue component.
        a: Alpha component: zero is transparent and one is opaque."""

    _fields_ = [
        ("r", ctypes.c_float),
        ("g", ctypes.c_float),
        ("b", ctypes.c_float),
        ("a", ctypes.c_float),
    ]

    def __init__(
        self,
        r: float = 0.0,
        g: float = 0.0,
        b: float = 0.0,
        a: float = 1.0,
    ) -> None:
        """Creates a color from RGBA components without clamping."""
        super().__init__(
            float(r),
            float(g),
            float(b),
            float(a),
        )

    @classmethod
    def rgb(
        cls,
        r: float,
        g: float,
        b: float,
    ) -> Color:
        """Creates an RGB color with alpha set to one."""
        return cls(
            r,
            g,
            b,
            1.0,
        )

    @classmethod
    def rgba(
        cls,
        r: float,
        g: float,
        b: float,
        a: float,
    ) -> Color:
        """Creates a color from red, green, blue, and alpha components without clamping."""
        return cls(
            r,
            g,
            b,
            a,
        )

    def __eq__(
        self,
        other: object,
    ) -> bool:
        """Tests exact component equality; returns NotImplemented for an unrelated type."""
        if not isinstance(
            other,
            Color,
        ):
            return NotImplemented

        return (
            self.r == other.r
            and self.g == other.g
            and self.b == other.b
            and self.a == other.a
        )

    def __repr__(self) -> str:
        """Returns a representation containing the component values."""
        return f"Color(" f"{self.r}, " f"{self.g}, " f"{self.b}, " f"{self.a}" f")"


# Python class attributes corresponding to the Rust/C# constants.
Color.BLACK = Color.rgb(
    0.0,
    0.0,
    0.0,
)

Color.WHITE = Color.rgb(
    1.0,
    1.0,
    1.0,
)

Color.RED = Color.rgb(
    1.0,
    0.0,
    0.0,
)

Color.GREEN = Color.rgb(
    0.0,
    1.0,
    0.0,
)

Color.BLUE = Color.rgb(
    0.0,
    0.0,
    1.0,
)

Color.YELLOW = Color.rgb(
    1.0,
    1.0,
    0.0,
)


class _NativeDraw2DOptions(ctypes.Structure):
    _fields_ = [("tint", Color), ("source", Rect), ("rotation", Angle),
                ("origin", Vec2), ("clip", Rect), ("flags", ctypes.c_uint32)]


@dataclass
class Draw2DOptions:
    """Captured sprite effects in physical pixels.

    tint is linear RGBA in [0,1]. source is a texture pixel rectangle.
    rotation is clockwise; origin is a target-relative pivot and does not move
    an unrotated target. clip uses full-window pixels. Flips mirror UVs only.
    None source/clip selects the entire image/window respectively.
    """
    tint: Color = field(default_factory=lambda: Color(1, 1, 1, 1))
    source: Rect | None = None
    rotation: Angle = field(default_factory=lambda: Angle.from_radians(0))
    origin: Vec2 = field(default_factory=Vec2)
    clip: Rect | None = None
    flip_horizontally: bool = False
    flip_vertically: bool = False

    def _snapshot(self) -> _NativeDraw2DOptions:
        flags = int(self.source is not None) | (int(self.clip is not None) << 1)
        flags |= int(bool(self.flip_horizontally)) << 2 | int(bool(self.flip_vertically)) << 3
        return _NativeDraw2DOptions(self.tint, self.source or Rect(), self.rotation,
                                    self.origin, self.clip or Rect(), flags)


@dataclass
class TextOptions(Draw2DOptions):
    """Unicode menu label controls; installed Segoe UI, 24 physical pixels by default.

    Explicit newlines and system font fallback are supported. Labels must fit
    2048 by 2048 pixels; source cropping is unsupported. Other sprite effects apply.
    """
    font_family: str = "Segoe UI"
    font_size: float = 24.0

    def _label_bytes(self, text: str) -> tuple[bytes, bytes]:
        if not isinstance(text, str) or not isinstance(self.font_family, str):
            raise TypeError("text and font_family must be strings")
        if not self.font_family:
            raise ValueError("font_family cannot be empty")
        return text.encode("utf-8"), self.font_family.encode("utf-8")


class Environment:
    """Independent ambient, image-based lighting, and equirectangular background settings.

    Attributes:
        ambient_color: RGB color of constant ambient lighting.
        ambient_intensity: Finite, non-negative multiplier for constant ambient lighting.
        environment_texture: Optional equirectangular texture used for diffuse and specular image-based lighting.
        environment_intensity: Finite, non-negative multiplier for image-based lighting.
        background_texture: Optional equirectangular texture displayed behind geometry, independent of lighting.
        background_color: Clear color used when no background texture is displayed."""

    def __init__(
        self,
        ambient_color: Color,
        ambient_intensity: float,
        environment_texture: Texture | None,
        environment_intensity: float,
        background_texture: Texture | None,
        background_color: Color,
    ) -> None:
        """Creates explicit lighting and background settings; intensity multipliers must be finite and non-negative."""
        if not math.isfinite(ambient_intensity) or ambient_intensity < 0.0:
            raise ValueError("ambient intensity must be finite and non-negative")
        if not math.isfinite(environment_intensity) or environment_intensity < 0.0:
            raise ValueError("environment intensity must be finite and non-negative")

        self.ambient_color = ambient_color
        self.ambient_intensity = float(ambient_intensity)
        self.environment_texture = environment_texture
        self.environment_intensity = float(environment_intensity)
        self.background_texture = background_texture
        self.background_color = background_color


class ShadowSettings(ctypes.Structure):
    """Orthographic coverage and receiver bias for one directional shadow map.

    Attributes:
        center: Finite world-space volume center (default origin).
        size: Positive finite full square width and height in world units (30).
        depth: Positive finite full extent along light rays (60), centered on center.
        resolution: Power-of-two square map size, 128 through 4096 pixels (1024).
        depth_bias: Finite non-negative normalized depth comparison offset (0.0001).
        normal_bias: Finite non-negative geometric normal offset in world units (0.01).
        near_plane: Positive local-light near distance in world units (0.1).
        far_plane: Local-light far distance greater than near_plane (60).
    """

    _fields_ = [
        ("center", Vec3),
        ("size", ctypes.c_float),
        ("depth", ctypes.c_float),
        ("resolution", ctypes.c_uint32),
        ("depth_bias", ctypes.c_float),
        ("normal_bias", ctypes.c_float),
        ("near_plane", ctypes.c_float),
        ("far_plane", ctypes.c_float),
    ]

    def __init__(
        self,
        center: Vec3 | None = None,
        size: float = 30.0,
        depth: float = 60.0,
        resolution: int = 1024,
        depth_bias: float = 0.0001,
        normal_bias: float = 0.01,
        near_plane: float = 0.1,
        far_plane: float = 60.0,
    ) -> None:
        """Creates optional shadow settings; light submission validates their field values."""
        if (
            not isinstance(resolution, int)
            or not 128 <= resolution <= 4096
            or resolution & (resolution - 1)
        ):
            raise ValueError("resolution must be a power of two from 128 through 4096")
        super().__init__(
            center if center is not None else Vec3(),
            size, depth, resolution, depth_bias, normal_bias, near_plane, far_plane,
        )

    def validate(self) -> None:
        """Raises ValueError if coverage, clipping, resolution, or bias is invalid."""
        if (
            not all(math.isfinite(v) for v in (self.center.x, self.center.y, self.center.z,
                self.size, self.depth, self.depth_bias, self.normal_bias, self.near_plane, self.far_plane))
            or self.size <= 0 or self.depth <= 0
            or not 128 <= self.resolution <= 4096 or self.resolution & (self.resolution - 1)
            or self.depth_bias < 0 or self.normal_bias < 0
            or self.near_plane <= 0 or self.far_plane <= self.near_plane
        ):
            raise ValueError("Invalid shadow coverage, clipping, resolution, or bias")


DirectionalShadowSettings = ShadowSettings


class LightSource(ctypes.Structure):
    """Common interface implemented by point, spot, and directional light values."""
    _fields_ = []
    color: Color
    intensity: float

    def __setattr__(self, name, value):
        """Assigns light controls, rejecting invalid intensity, direction, or cone angle."""
        if name == "intensity" and (not math.isfinite(ctypes.c_float(value).value) or value < 0):
            raise ValueError("light intensity must be finite and nonnegative")
        if name == "direction":
            if not isinstance(value,Vec3):
                raise TypeError("light direction must be a Vec3")
            if not math.isfinite(value.length) or value.length <= 1.0e-6:
                raise ValueError("light direction must have finite nonzero length")
            value=value.normalized()
        if name == "angle":
            if not isinstance(value,Angle):
                raise TypeError("spot angle must be an Angle")
            if not math.isfinite(value.as_radians) or not 0 < value.as_radians < math.pi:
                raise ValueError("spot half-angle must be finite and between zero and pi")
        super().__setattr__(name,value)

    @property
    def casts_shadows(self) -> bool:
        """Whether this light casts shadows; defaults to False."""
        return bool(self._casts_shadows)

    @casts_shadows.setter
    def casts_shadows(self, enabled: bool) -> None:
        self._casts_shadows = int(bool(enabled))

    @property
    def shadow_settings(self) -> ShadowSettings:
        """Optional quality and coverage settings, populated with defaults automatically."""
        return self._shadow_settings

    @shadow_settings.setter
    def shadow_settings(self, settings: ShadowSettings) -> None:
        if not isinstance(settings, ShadowSettings):
            raise TypeError("settings must be ShadowSettings")
        settings.validate()
        self._shadow_settings = settings


class PointLight(LightSource):
    """Omnidirectional point light with inverse-square distance attenuation.

    Attributes:
        position: Position in world space.
        color: RGB light color; alpha is not used for lighting.
        intensity: Non-negative light intensity; point and spot lights attenuate with squared distance.
    """

    _fields_ = [
        ("position", Vec3),
        ("color", Color),
        ("intensity", ctypes.c_float),
        ("_casts_shadows", ctypes.c_uint32),
        ("_shadow_settings", ShadowSettings),
    ]

    def __init__(
        self,
        position: Vec3,
        color: Color,
        intensity: float,
        casts_shadows: bool = False,
    ) -> None:
        """Creates a point light; intensity must not be negative."""
        if not math.isfinite(ctypes.c_float(intensity).value) or intensity < 0.0:
            raise ValueError("Light intensity cannot be negative.")

        super().__init__(
            position,
            color,
            float(intensity),
            int(bool(casts_shadows)),
            ShadowSettings(),
        )

    def __setattr__(self, name, value):
        """Assigns a field, applying this type's normalization and validation rules."""
        if name == "intensity" and float(value) < 0.0:
            raise ValueError("Light intensity cannot be negative.")

        super().__setattr__(name, value)


class SpotLight(LightSource):
    """Point light restricted to a directional cone, with inverse-square distance attenuation.

    Attributes:
        position: Position in world space.
        direction: Normalized world-space direction in which light rays travel.
        angle: Spotlight cone half-angle measured from its direction; use an angle strictly between zero and pi radians.
        color: RGB light color; alpha is not used for lighting.
        intensity: Non-negative light intensity; point and spot lights attenuate with squared distance.
    """

    _fields_ = [
        ("position", Vec3),
        ("direction", Vec3),
        ("angle", Angle),
        ("color", Color),
        ("intensity", ctypes.c_float),
        ("_casts_shadows", ctypes.c_uint32),
        ("_shadow_settings", ShadowSettings),
    ]

    def __init__(
        self,
        position: Vec3,
        direction: Vec3,
        angle: Angle,
        color: Color,
        intensity: float,
        casts_shadows: bool = False,
    ) -> None:
        """Creates a cone light; requires a nonzero direction, non-negative intensity, and half-angle in (0, pi) radians."""
        if not math.isfinite(direction.length) or direction.length <= 1.0e-6:
            raise ValueError("Spot light direction cannot be zero.")

        if not math.isfinite(angle.as_radians) or angle.as_radians <= 0.0 or angle.as_radians >= math.pi:
            raise ValueError("Spot light angle must be " "between 0 and pi radians.")

        if not math.isfinite(ctypes.c_float(intensity).value) or intensity < 0.0:
            raise ValueError("Light intensity cannot be negative.")

        super().__init__(
            position,
            direction.normalized(),
            angle,
            color,
            float(intensity),
            int(bool(casts_shadows)),
            ShadowSettings(),
        )

    def __setattr__(self, name, value):
        """Assigns a field, applying this type's normalization and validation rules."""
        if name == "direction":
            if value.length <= 1.0e-6:
                raise ValueError("Spot light direction cannot be zero.")
            value = value.normalized()
        elif name == "angle":
            if value.as_radians <= 0.0 or value.as_radians >= math.pi:
                raise ValueError("Spot light angle must be between 0 and pi radians.")
        elif name == "intensity" and float(value) < 0.0:
            raise ValueError("Light intensity cannot be negative.")

        super().__setattr__(name, value)


class DirectionalLight(LightSource):
    """Light whose rays travel in one world-space direction, with no distance attenuation.

    Attributes:
        direction: Normalized world-space direction in which light rays travel.
        color: RGB light color; alpha is not used for lighting.
        intensity: Non-negative light intensity; point and spot lights attenuate with squared distance.
    """

    _fields_ = [
        ("direction", Vec3),
        ("color", Color),
        ("intensity", ctypes.c_float),
        ("_casts_shadows", ctypes.c_uint32),
        ("_shadow_settings", ShadowSettings),
    ]

    def __init__(
        self,
        direction: Vec3,
        color: Color,
        intensity: float,
        casts_shadows: bool = False,
    ) -> None:
        """Creates a directional light; requires a nonzero direction and non-negative intensity."""
        if not math.isfinite(direction.length) or direction.length <= 1.0e-6:
            raise ValueError("Directional light direction cannot be zero.")

        if not math.isfinite(ctypes.c_float(intensity).value) or intensity < 0.0:
            raise ValueError("Light intensity cannot be negative.")

        super().__init__(
            direction.normalized(),
            color,
            float(intensity),
            int(bool(casts_shadows)),
            ShadowSettings(),
        )

    def __setattr__(self, name, value):
        """Assigns a field, applying this type's normalization and validation rules."""
        if name == "direction":
            if value.length <= 1.0e-6:
                raise ValueError("Directional light direction cannot be zero.")
            value = value.normalized()
        elif name == "intensity" and float(value) < 0.0:
            raise ValueError("Light intensity cannot be negative.")

        super().__setattr__(name, value)


class Camera(_OwnedResource):
    """Perspective camera looking along local -Z with +Y up at its default orientation.

    Native lifetime is managed automatically; ordinary variables and fields need no cleanup code."""

    _destroy_function = _native.lib.oxide_camera_destroy

    def __init__(self) -> None:
        """Creates a camera at the origin with identity rotation, a 60-degree vertical field of view, and clipping distances 0.1 and 1000."""
        handle = _native.NativeCameraHandle()

        _native.check(_native.lib.oxide_camera_create(ctypes.byref(handle)))

        self._attach_handle(handle)

    @property
    def position(self) -> Vec3:
        """Position in world space."""
        result = Vec3()

        _native.check(
            _native.lib.oxide_camera_get_position(
                self._handle,
                ctypes.byref(result),
            )
        )

        return result

    @position.setter
    def position(
        self,
        value: Vec3,
    ) -> None:
        """Position in world space."""
        _native.check(
            _native.lib.oxide_camera_set_position(
                self._handle,
                value,
            )
        )

    @property
    def rotation(self) -> Quaternion:
        """Orientation quaternion; assigned values are normalized."""
        result = Quaternion()

        _native.check(
            _native.lib.oxide_camera_get_rotation(
                self._handle,
                ctypes.byref(result),
            )
        )

        return result

    @rotation.setter
    def rotation(
        self,
        value: Quaternion,
    ) -> None:
        """Orientation quaternion; assigned values are normalized."""
        _native.check(
            _native.lib.oxide_camera_set_rotation(
                self._handle,
                value,
            )
        )

    @property
    def field_of_view(self) -> Angle:
        """Vertical perspective field of view; use an angle strictly between zero and pi radians."""
        result = Angle()

        _native.check(
            _native.lib.oxide_camera_get_field_of_view(
                self._handle,
                ctypes.byref(result),
            )
        )

        return result

    @field_of_view.setter
    def field_of_view(
        self,
        value: Angle,
    ) -> None:
        """Vertical perspective field of view; use an angle strictly between zero and pi radians."""
        _native.check(
            _native.lib.oxide_camera_set_field_of_view(
                self._handle,
                value,
            )
        )

    @property
    def near_plane(self) -> float:
        """Distance from the camera to the near clipping plane in world units."""
        result = ctypes.c_float()

        _native.check(
            _native.lib.oxide_camera_get_near_plane(
                self._handle,
                ctypes.byref(result),
            )
        )

        return float(result.value)

    @property
    def far_plane(self) -> float:
        """Distance from the camera to the far clipping plane in world units."""
        result = ctypes.c_float()

        _native.check(
            _native.lib.oxide_camera_get_far_plane(
                self._handle,
                ctypes.byref(result),
            )
        )

        return float(result.value)

    def translate_by(
        self,
        translation: Vec3,
    ) -> None:
        """Adds a world-space translation without rotating it by the current orientation."""
        _native.check(
            _native.lib.oxide_camera_translate_by(
                self._handle,
                translation,
            )
        )

    def set_euler(
        self,
        pitch: Angle,
        yaw: Angle,
        roll: Angle,
    ) -> None:
        """Sets orientation to yaw * pitch * roll, about Y, X, and Z respectively."""
        _native.check(
            _native.lib.oxide_camera_set_euler(
                self._handle,
                pitch,
                yaw,
                roll,
            )
        )

    def rotate_pitch_by(
        self,
        angle: Angle,
    ) -> None:
        """Applies an additional rotation about the world X axis."""
        _native.check(
            _native.lib.oxide_camera_rotate_pitch_by(
                self._handle,
                angle,
            )
        )

    def rotate_yaw_by(
        self,
        angle: Angle,
    ) -> None:
        """Applies an additional rotation about the world Y axis."""
        _native.check(
            _native.lib.oxide_camera_rotate_yaw_by(
                self._handle,
                angle,
            )
        )

    def rotate_roll_by(
        self,
        angle: Angle,
    ) -> None:
        """Applies an additional rotation about the world Z axis."""
        _native.check(
            _native.lib.oxide_camera_rotate_roll_by(
                self._handle,
                angle,
            )
        )

    def set_clip_planes(
        self,
        near_plane: float,
        far_plane: float,
    ) -> None:
        """Sets clipping distances in world units; requires 0 < near < far."""
        _native.check(
            _native.lib.oxide_camera_set_clip_planes(
                self._handle,
                float(near_plane),
                float(far_plane),
            )
        )


class Graphics:
    """Rendering interface supplied to the draw callback; bind a camera before drawing geometry.

    Valid only during Game.draw; retaining this object for later use raises RuntimeError.
    """

    def __init__(
        self,
        handle: _native.NativeGraphicsHandle,
    ) -> None:
        """Wraps a borrowed rendering handle supplied by the current draw callback."""
        self._handle = handle
        self._valid = True

    def _require_valid(self) -> None:
        if not self._valid:
            raise RuntimeError(
                "Graphics is only valid during " "the current draw callback."
            )

    def _invalidate(self) -> None:
        self._valid = False

    @property
    def exposure(self) -> float:
        """Linear exposure multiplier; defaults to one and persists across frames.

        The last value set during draw applies to all 3D viewports and backgrounds; 2D overlays are unaffected.
        """
        self._require_valid()
        result = ctypes.c_float()
        _native.check(
            _native.lib.oxide_graphics_get_exposure(self._handle, ctypes.byref(result))
        )
        return result.value

    @exposure.setter
    def exposure(self, value: float) -> None:
        """Set finite, non-negative exposure; zero produces black."""
        self._require_valid()
        _native.check(
            _native.lib.oxide_graphics_set_exposure(self._handle, float(value))
        )

    @property
    def preferred_backbuffer_width(self) -> int:
        """Current client width in physical pixels; assignment requests a resize."""
        return _native.lib.oxide_app_window_width()

    @preferred_backbuffer_width.setter
    def preferred_backbuffer_width(
        self,
        value: int,
    ) -> None:
        """Current client width in physical pixels; assignment requests a resize."""
        if value <= 0:
            raise ValueError("backbuffer width must be greater than zero")

        _native.check(
            _native.lib.oxide_app_set_preferred_backbuffer_size(
                value,
                _native.lib.oxide_app_window_height(),
            )
        )

    @property
    def preferred_backbuffer_height(self) -> int:
        """Current client height in physical pixels; assignment requests a resize."""
        return _native.lib.oxide_app_window_height()

    @preferred_backbuffer_height.setter
    def preferred_backbuffer_height(
        self,
        value: int,
    ) -> None:
        """Current client height in physical pixels; assignment requests a resize."""
        if value <= 0:
            raise ValueError("backbuffer height must be greater than zero")

        _native.check(
            _native.lib.oxide_app_set_preferred_backbuffer_size(
                _native.lib.oxide_app_window_width(),
                value,
            )
        )

    @property
    def full_rect(self) -> Rect:
        """Rectangle covering the entire render surface in physical pixels."""
        self._require_valid()

        result = Rect()

        _native.check(
            _native.lib.oxide_graphics_full_rect(
                self._handle,
                ctypes.byref(result),
            )
        )

        return result

    def bind_camera_3d(self, camera: Camera, destination: Rect3D, width: int = 0, height: int = 0) -> None:
        """Binds a world-space monitor surface for subsequent draws.

        The camera image appears automatically in screen-bound cameras. Feed
        cameras omit all monitor surfaces. The normal selects the visible side.
        Bind visible surfaces each frame, at most 16. Equal rectangles share a
        feed; the last binding wins. Both image dimensions must be 1..2048, or
        both zero for automatic size (512 pixels on the longest edge). Camera
        aspect follows the world rectangle. A rectangle cannot change image
        resolution within a frame.
        """
        self._require_valid()
        if not isinstance(camera, Camera) or not isinstance(destination, Rect3D):
            raise TypeError("camera must be Camera and destination must be Rect3D")
        if not isinstance(width, int) or not isinstance(height, int) or not 0 <= width <= 2048 or not 0 <= height <= 2048 or (width == 0) != (height == 0):
            raise ValueError("image dimensions must both be 1..2048, or both zero")
        _native.check(_native.lib.oxide_graphics_bind_camera_3d_with_resolution(self._handle, camera._handle, destination, width, height))

    def bind_camera(
        self,
        camera: Camera,
        destination: Rect,
    ) -> None:
        """Binds a camera and a positive-size pixel viewport for subsequent draw calls."""
        self._require_valid()

        _native.check(
            _native.lib.oxide_graphics_bind_camera(
                self._handle,
                camera._handle,
                destination,
            )
        )

    def draw_2d(self, texture: Texture, target: Rect, options: Draw2DOptions | None = None) -> None:
        """Draws a straight-alpha texture overlay, independent of camera and exposure.

        Overlays retain submission order. Zero target dimensions or alpha draw
        nothing. Invalid effects/source bounds raise an exception. State is
        captured now; the texture may be released after submission.
        """
        self._require_valid()
        if not isinstance(texture, Texture):
            raise TypeError("texture must be Texture")
        options = options if options is not None else Draw2DOptions()
        _native.check(_native.lib.oxide_graphics_draw_2d_with_options(self._handle, texture._handle, target, options._snapshot()))

    def draw_text(self, text: str, position: Vec2, color: Color | None = None, options: TextOptions | None = None) -> None:
        """Draws a Unicode label at its layout top-left in screen pixels.

        Uses default font/size unless options are supplied. color, when supplied,
        overrides options.tint for this draw without changing the options object.
        """
        self._require_valid()
        options = options if options is not None else TextOptions()
        data, family = options._label_bytes(text)
        draw = options._snapshot()
        if color is not None:
            draw.tint = color
        _native.check(_native.lib.oxide_graphics_draw_text(self._handle, data, len(data), position, family, len(family), options.font_size, draw))

    def measure_text(self, text: str, options: TextOptions | None = None) -> Vec2:
        """Measures logical layout before rotation, including trailing spaces; empty text has zero size."""
        self._require_valid()
        options = options if options is not None else TextOptions()
        data, family = options._label_bytes(text)
        result = Vec2()
        _native.check(_native.lib.oxide_graphics_measure_text(self._handle, data, len(data), family, len(family), options.font_size, options._snapshot(), ctypes.byref(result)))
        return result

    def draw_mesh(
        self,
        mesh: Mesh,
        material: Material,
        transform: Transform,
        transparency: float = 0.0,
        instance_id: int = 0,
    ) -> None:
        """Submits a mesh and captures current draw state for rendering at frame end.

        instance_id optionally identifies this draw in open raycasts; zero is untagged.
        transparency controls visibility and shadows: zero is opaque, one is invisible,
        and intermediate values transmit that fraction per front-facing surface.
        Must be finite and in [0,1]. Up to eight transparent depths are retained per
        light ray. Visible opacity is one minus transparency; the same value
        controls shadow transmission. Submitted assets may be released after this
        call. More than eight lights of any type, 32 distinct shadow projections
        per frame, or exhausted GPU descriptor capacity raises a renderer error.
        Earlier successful draws remain queued.
        """
        if not isinstance(instance_id, int) or not 0 <= instance_id <= 0xFFFFFFFFFFFFFFFF:
            raise ValueError("instance_id must be an unsigned 64-bit integer")
        self._require_valid()

        if not isinstance(mesh, Mesh):
            raise TypeError("mesh must be a Mesh")

        if not isinstance(material, Material):
            raise TypeError("material must be a Material")

        transparency = float(transparency)
        if not math.isfinite(transparency) or not 0.0 <= transparency <= 1.0:
            raise ValueError("transparency must be finite and between zero and one")
        _native.check(
            _native.lib.oxide_graphics_draw_mesh_instance(
                self._handle,
                mesh._handle,
                material._handle,
                transform,
                transparency,
                instance_id,
            )
        )
        from .collision import _record_drawn_mesh
        _record_drawn_mesh(mesh)

    def set_environment(
        self,
        environment: Environment,
    ) -> None:
        """Sets ambient lighting, image-based lighting, and the independent visible background."""
        self._require_valid()
        if not isinstance(environment, Environment):
            raise TypeError("environment must be an Environment")
        _native.check(
            _native.lib.oxide_graphics_set_environment_explicit(
                self._handle,
                environment.ambient_color,
                environment.ambient_intensity,
                (
                    environment.environment_texture._handle
                    if environment.environment_texture is not None
                    else _native.NativeTextureHandle()
                ),
                environment.environment_texture is not None,
                environment.environment_intensity,
                (
                    environment.background_texture._handle
                    if environment.background_texture is not None
                    else _native.NativeTextureHandle()
                ),
                environment.background_texture is not None,
                environment.background_color,
            )
        )

    def clear_environment(self) -> None:
        """Removes environment lighting and its background settings."""
        self._require_valid()
        _native.check(_native.lib.oxide_graphics_clear_environment(self._handle))

    def clear_lights(self) -> None:
        """Removes lights added so far in the current frame."""
        self._require_valid()

        _native.check(_native.lib.oxide_graphics_clear_lights(self._handle))

    def add_light(
        self,
        light: LightSource,
    ) -> None:
        """Adds a point, spot, or directional light for subsequent draws; lights reset at frame start."""
        self._require_valid()

        if isinstance(
            light,
            PointLight,
        ):
            status = _native.lib.oxide_graphics_add_point_light(
                self._handle,
                light,
            )

        elif isinstance(
            light,
            SpotLight,
        ):
            status = _native.lib.oxide_graphics_add_spot_light(
                self._handle,
                light,
            )

        elif isinstance(
            light,
            DirectionalLight,
        ):
            status = _native.lib.oxide_graphics_add_directional_light(
                self._handle,
                light,
            )

        else:
            raise TypeError(
                "light must be a PointLight, " "SpotLight, or DirectionalLight"
            )

        _native.check(status)


for _name in ("base_color", "emissive_color"):
    _get = getattr(_native.lib, f"oxide_material_get_{_name}")
    _get.argtypes = [
        _native.NativeMaterialHandle,
        ctypes.POINTER(Color),
    ]
    _get.restype = ctypes.c_int

    _set = getattr(_native.lib, f"oxide_material_set_{_name}")
    _set.argtypes = [
        _native.NativeMaterialHandle,
        Color,
    ]
    _set.restype = ctypes.c_int


_native.lib.oxide_graphics_set_environment_explicit.argtypes = [
    _native.NativeGraphicsHandle,
    Color,
    ctypes.c_float,
    _native.NativeTextureHandle,
    ctypes.c_bool,
    ctypes.c_float,
    _native.NativeTextureHandle,
    ctypes.c_bool,
    Color,
]
_native.lib.oxide_graphics_set_environment_explicit.restype = ctypes.c_int
_native.lib.oxide_graphics_clear_environment.argtypes = [
    _native.NativeGraphicsHandle,
]
_native.lib.oxide_graphics_clear_environment.restype = ctypes.c_int

_native.lib.oxide_graphics_draw_mesh.argtypes = [
    _native.NativeGraphicsHandle,
    _native.NativeMeshHandle,
    _native.NativeMaterialHandle,
    Transform,
]
_native.lib.oxide_graphics_draw_mesh.restype = ctypes.c_int

_native.lib.oxide_texture_solid.argtypes = [
    Color,
    ctypes.POINTER(_native.NativeTextureHandle),
]
_native.lib.oxide_texture_solid.restype = ctypes.c_int

_native.lib.oxide_material_solid.argtypes = [
    Color,
    ctypes.POINTER(_native.NativeMaterialHandle),
]
_native.lib.oxide_material_solid.restype = ctypes.c_int

_native.lib.oxide_graphics_add_point_light.argtypes = [
    _native.NativeGraphicsHandle,
    PointLight,
]
_native.lib.oxide_graphics_add_point_light.restype = ctypes.c_int

_native.lib.oxide_graphics_add_spot_light.argtypes = [
    _native.NativeGraphicsHandle,
    SpotLight,
]
_native.lib.oxide_graphics_add_spot_light.restype = ctypes.c_int

_native.lib.oxide_graphics_add_directional_light.argtypes = [
    _native.NativeGraphicsHandle,
    DirectionalLight,
]
_native.lib.oxide_graphics_add_directional_light.restype = ctypes.c_int

_native.lib.oxide_graphics_draw_mesh_with_transparency.argtypes = [
    _native.NativeGraphicsHandle, _native.NativeMeshHandle, _native.NativeMaterialHandle,
    Transform, ctypes.c_float,
]
_native.lib.oxide_graphics_draw_mesh_with_transparency.restype = ctypes.c_int


_native.lib.oxide_graphics_draw_2d_with_options.argtypes = [_native.NativeGraphicsHandle, _native.NativeTextureHandle, Rect, _NativeDraw2DOptions]
_native.lib.oxide_graphics_draw_2d_with_options.restype = ctypes.c_int
_native.lib.oxide_graphics_draw_text.argtypes = [_native.NativeGraphicsHandle, ctypes.c_char_p, ctypes.c_size_t, Vec2, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_float, _NativeDraw2DOptions]
_native.lib.oxide_graphics_draw_text.restype = ctypes.c_int
_native.lib.oxide_graphics_measure_text.argtypes = [_native.NativeGraphicsHandle, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_float, _NativeDraw2DOptions, ctypes.POINTER(Vec2)]
_native.lib.oxide_graphics_measure_text.restype = ctypes.c_int

_native.lib.oxide_graphics_draw_mesh_instance.argtypes = [
    _native.NativeGraphicsHandle, _native.NativeMeshHandle, _native.NativeMaterialHandle,
    Transform, ctypes.c_float, ctypes.c_uint64]
_native.lib.oxide_graphics_draw_mesh_instance.restype = ctypes.c_int
