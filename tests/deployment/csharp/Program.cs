using Oxide.Content;
using Oxide.Graphics;
var content=new ContentManager();
var actual=Path.TrimEndingDirectorySeparator(Path.GetFullPath(content.RootDirectory));
var expected=Path.TrimEndingDirectorySeparator(Path.GetFullPath(AppContext.BaseDirectory));
if(!String.Equals(actual,expected,StringComparison.OrdinalIgnoreCase))
    throw new Exception($"Content did not anchor to the deployed .NET application: actual={actual}; expected={expected}");
if(content.CacheDirectory.StartsWith(content.RootDirectory,StringComparison.OrdinalIgnoreCase))
    throw new Exception("Default cache is inside the install directory");
if(content.Load<Texture>("assets/pixel.png").Width!=2 || content.Load<Mesh>("assets/mesh.gltf").VertexCount!=3)
    throw new Exception("Relocated content did not load");
Console.WriteLine("C# relocated deployment passed");
