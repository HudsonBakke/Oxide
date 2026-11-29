namespace Oxide.Content;

internal static class AssetPaths
{
    internal static string GameRoot()
    {
        var start=new DirectoryInfo(AppContext.BaseDirectory);
        for(var directory=start;directory is not null;directory=directory.Parent)
            if(File.Exists(Path.Combine(directory.FullName,"oxide.game")) || Directory.Exists(Path.Combine(directory.FullName,"assets")))
                return Path.TrimEndingDirectorySeparator(directory.FullName);
        return Path.TrimEndingDirectorySeparator(start.FullName);
    }
}
