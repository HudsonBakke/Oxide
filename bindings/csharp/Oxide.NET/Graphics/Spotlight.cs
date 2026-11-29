using System;
using System.Runtime.InteropServices;

using Oxide.Math;

namespace Oxide.Graphics;

/// <summary>Point light restricted to a directional cone, with inverse-square distance attenuation.</summary>
[StructLayout(LayoutKind.Sequential)]
public struct SpotLight : ILightSource
{
    private Vec3 _position;
    private Vec3 _direction;
    private Angle _angle;
    private Color _color;
    private float _intensity;
    private uint _castsShadows;
    private ShadowSettings _shadowSettings;

    /// <summary>Creates a cone light; requires a nonzero direction, non-negative intensity, and half-angle in (0, pi) radians.</summary>
    public SpotLight(Vec3 position, Vec3 direction, Angle angle, Color color, float intensity, bool castsShadows = false)
    {
        if (!float.IsFinite(direction.Length) || direction.Length <= 1.0e-6f)
        {
            throw new ArgumentException("Spot light direction cannot be zero.", nameof(direction));
        }

        if (!float.IsFinite(angle.AsRadians) || angle.AsRadians <= 0.0f || angle.AsRadians >= MathF.PI)
        {
            throw new ArgumentOutOfRangeException(
                nameof(angle), "Spot light angle must be between 0 and pi radians.");
        }

        if (!float.IsFinite(intensity) || intensity < 0.0f)
        {
            throw new ArgumentOutOfRangeException(nameof(intensity),
                                                  "Light intensity must be finite and nonnegative.");
        }

        _position = position;

        _direction = direction.Normalized();

        _angle = angle;
        _color = color;
        _intensity = intensity;
        _castsShadows = castsShadows ? 1u : 0u;
        _shadowSettings = new ShadowSettings();
    }

    /// <summary>Position in world space.</summary>
    public Vec3 Position
    {
        readonly get => _position;

        set => _position = value;
    }
    /// <summary>Normalized world-space direction in which light rays travel.</summary>
    public Vec3 Direction
    {
        readonly get => _direction;

        set
        {
            if (!float.IsFinite(value.Length) || value.Length <= 1.0e-6f)
            {
                throw new ArgumentException("Spot light direction cannot be zero.", nameof(value));
            }

            _direction = value.Normalized();
        }
    }
    /// <summary>Spotlight cone half-angle measured from its direction; use an angle strictly between zero and pi radians.</summary>
    public Angle Angle
    {
        readonly get => _angle;

        set
        {
            if (!float.IsFinite(value.AsRadians) || value.AsRadians <= 0.0f || value.AsRadians >= MathF.PI)
            {
                throw new ArgumentOutOfRangeException(
                    nameof(value), "Spot light angle must be between 0 and pi radians.");
            }

            _angle = value;
        }
    }
    /// <summary>RGB light color; alpha is not used for lighting.</summary>
    public Color Color
    {
        readonly get => _color;

        set => _color = value;
    }
    /// <summary>Non-negative light intensity; point and spot lights attenuate with squared distance.</summary>
    public float Intensity
    {
        readonly get => _intensity;

        set
        {
            if (!float.IsFinite(value) || value < 0.0f)
            {
                throw new ArgumentOutOfRangeException(nameof(value),
                                                      "Light intensity must be finite and nonnegative.");
            }

            _intensity = value;
        }
    }
    /// <summary>Whether this light casts shadows; defaults to false. Default quality settings are supplied automatically.</summary>
    public bool CastsShadows
    {
        readonly get => _castsShadows != 0;
        set
        {
            if (value && _shadowSettings.Resolution == 0) _shadowSettings = new ShadowSettings();
            _castsShadows = value ? 1u : 0u;
        }
    }

    /// <summary>Optional shadow quality, directional coverage, and local-light clipping settings.</summary>
    public ShadowSettings ShadowSettings
    {
        readonly get => _shadowSettings;
        set { value.Validate(); _shadowSettings = value; }
    }

}

