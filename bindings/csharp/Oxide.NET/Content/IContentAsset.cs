namespace Oxide.Content;
/// <summary>Marks engine types supported by ContentManager: Audio, Mesh, Material, and Texture; each owns a disposable handle.</summary>
public interface IContentAsset : IDisposable
{
}
