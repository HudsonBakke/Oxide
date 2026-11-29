using System;
using System.Runtime.InteropServices;

using Oxide.Math;

namespace Oxide.Graphics;

/// <summary>Omnidirectional point light with inverse-square distance attenuation.</summary>
[StructLayout(LayoutKind.Sequential)]
public struct PointLight : ILightSource
{
    private Vec3 _position;
    private Color _color;
    private float _intensity;
    private uint _castsShadows;
    private ShadowSettings _shadowSettings;

    /// <summary>Creates a point light; intensity must be finite and nonnegative.</summary>
    public PointLight(Vec3 position, Color color, float intensity, bool castsShadows = false)
    {
        if (!float.IsFinite(intensity) || intensity < 0.0f)
        {
            throw new ArgumentOutOfRangeException(nameof(intensity),
                                                  "Light intensity must be finite and nonnegative.");
        }

        _position = position;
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
