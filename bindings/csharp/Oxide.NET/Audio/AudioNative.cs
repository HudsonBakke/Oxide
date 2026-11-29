using System.Runtime.InteropServices;
using Oxide.Math;
using Oxide.Native;
namespace Oxide.Audio;

[StructLayout(LayoutKind.Sequential)]
internal struct SettingsValues
{
    internal float Volume;
    internal float Pitch;
    internal float ReferenceDistance;
    internal float MaxDistance;
    internal float Rolloff;
    internal float LowPassCutoff;
    internal float ModulationFrequency;
    internal float ModulationDepth;
    internal uint Looping;
}
internal enum ResourceKind { Clip, Settings, Source, Listener }
internal sealed class AudioHandle : ResourceSafeHandle
{
    private readonly ResourceKind kind;
    internal AudioHandle(ulong value, ResourceKind kind) : base(IntPtr.Zero,true) { this.kind=kind; SetHandle(unchecked((IntPtr)(long)value)); }
    public override bool IsInvalid => handle==IntPtr.Zero;
    protected override bool ReleaseNativeHandle() => (kind switch {
        ResourceKind.Clip => AudioNative.oxide_audio_destroy(unchecked((ulong)handle.ToInt64())),
        ResourceKind.Settings => AudioNative.oxide_audio_settings_destroy(unchecked((ulong)handle.ToInt64())),
        ResourceKind.Source => AudioNative.oxide_audio_source_destroy(unchecked((ulong)handle.ToInt64())),
        _ => AudioNative.oxide_audio_listener_destroy(unchecked((ulong)handle.ToInt64())),
    }) == OxideStatus.Ok;
}
internal static class AudioNative
{
    static AudioNative() => NativeMethods.EnsureCompatible();
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_destroy(ulong handle);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_settings_destroy(ulong handle);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_source_destroy(ulong handle);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_listener_destroy(ulong handle);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_create_samples(float[] samples, nuint count, uint rate, out ulong result);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_metadata(AudioHandle handle, out uint rate, out ulong count, out double duration);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_settings_create(out ulong result);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_settings_get(AudioHandle handle, out SettingsValues result);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_settings_set(AudioHandle handle, SettingsValues values);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_settings_set_distance_range(AudioHandle handle, float @reference, float maximum);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_settings_set_looping(AudioHandle handle, uint looping);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_settings_set_volume(AudioHandle handle, float value);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_settings_set_pitch(AudioHandle handle, float value);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_settings_set_reference_distance(AudioHandle handle, float value);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_settings_set_max_distance(AudioHandle handle, float value);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_settings_set_rolloff(AudioHandle handle, float value);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_settings_set_low_pass_cutoff(AudioHandle handle, float value);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_settings_set_modulation_frequency(AudioHandle handle, float value);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_settings_set_modulation_depth(AudioHandle handle, float value);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_source_create(Vec3 position, AudioHandle settings_handle, Vec3 direction, out ulong result);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_source_play(AudioHandle handle, AudioHandle clip);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_source_play_directional(AudioHandle handle, AudioHandle clip, Angle inner, Angle outer, float outer_volume);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_source_set_cone(AudioHandle handle, Angle inner, Angle outer, float outer_volume);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_source_set_settings(AudioHandle handle, AudioHandle settings_handle);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_source_get_settings(AudioHandle handle, out ulong result);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_source_get_state(AudioHandle handle, out uint result);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_source_pause(AudioHandle handle);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_source_resume(AudioHandle handle);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_source_stop(AudioHandle handle);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_listener_create(out ulong result);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_listener_activate(AudioHandle handle);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_listener_set_orientation(AudioHandle handle, Vec3 forward, Vec3 up);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_source_get_position(AudioHandle handle, out Vec3 result);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_source_set_position(AudioHandle handle, Vec3 value);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_source_get_direction(AudioHandle handle, out Vec3 result);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_source_set_direction(AudioHandle handle, Vec3 value);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_listener_get_position(AudioHandle handle, out Vec3 result);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_listener_set_position(AudioHandle handle, Vec3 value);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_listener_get_direction(AudioHandle handle, out Vec3 result);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_audio_listener_get_up(AudioHandle handle, out Vec3 result);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_content_load_audio(ContentManagerSafeHandle manager, IntPtr path, out ulong result);
    [DllImport("oxide", CallingConvention=CallingConvention.Cdecl)]
    internal static extern OxideStatus oxide_content_load_audio_sub(ContentManagerSafeHandle manager, IntPtr path, IntPtr subobject, out ulong result);
}
