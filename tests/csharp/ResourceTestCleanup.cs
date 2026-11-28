using System.Reflection;
internal static class ResourceTestCleanup
{
    internal static void Close(object value) => value.GetType().GetMethod("Dispose",BindingFlags.NonPublic|BindingFlags.Instance)!.Invoke(value,null);
}
