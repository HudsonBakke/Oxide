using Oxide.Content;
using Oxide.Graphics;
var content=new ContentManager();
if(Path.GetFullPath(content.RootDirectory)!=Path.TrimEndingDirectorySeparator(AppContext.BaseDirectory))
    throw new Exception("Content did not anchor to the deployed .NET application");
if(content.CacheDirectory.StartsWith(content.RootDirectory,StringComparison.OrdinalIgnoreCase))
    throw new Exception("Default cache is inside the install directory");
if(content.Load<Texture>("assets/pixel.png").Width!=2 || content.Load<Mesh>("assets/mesh.gltf").VertexCount!=3)
    throw new Exception("Relocated content did not load");
Console.WriteLine("C# relocated deployment passed");
