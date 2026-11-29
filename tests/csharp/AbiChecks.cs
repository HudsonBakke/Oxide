using System.Reflection;
using System.Runtime.InteropServices;
using System.Text.Json;

internal static class AbiChecks
{
    [StructLayout(LayoutKind.Sequential)]
    private struct TypeInfo
    {
        internal uint Size, Alignment, FieldCount;
        [MarshalAs(UnmanagedType.ByValArray, SizeConst=16)] internal uint[] Offsets;
    }
    [DllImport("oxide",CallingConvention=CallingConvention.Cdecl)]
    private static extern uint oxide_abi_version();
    [DllImport("oxide",CallingConvention=CallingConvention.Cdecl)]
    private static extern int oxide_abi_type_info(uint id,out TypeInfo result);
    internal static void Run()
    {
        if(oxide_abi_version()!=1) throw new Exception("ABI revision mismatch");
        var assembly=typeof(Oxide.App.Game).Assembly;
        using var contract=JsonDocument.Parse(File.ReadAllText("tests/abi_contract.json"));
        foreach(var entry in contract.RootElement.EnumerateArray())
        {
            var type=entry.GetProperty("csharp").GetString() is string typeName ? assembly.GetType(typeName)! : typeof(TypeInfo);
            if(oxide_abi_type_info(entry.GetProperty("id").GetUInt32(),out var native)!=0)
                throw new Exception($"Cannot inspect {type.Name}");
            if(Marshal.SizeOf(type)!=entry.GetProperty("size").GetInt32() || native.Size!=Marshal.SizeOf(type) || native.Alignment!=entry.GetProperty("alignment").GetUInt32())
                throw new Exception($"ABI size/alignment mismatch: {type.Name}");
            var fields=entry.GetProperty("cs_fields").EnumerateArray().ToArray();
            var offsets=entry.GetProperty("offsets").EnumerateArray().ToArray();
            if(native.FieldCount!=fields.Length) throw new Exception($"ABI field count mismatch: {type.Name}");
            for(int i=0;i<fields.Length;i++)
                if(Marshal.OffsetOf(type,fields[i].GetString()!).ToInt32()!=offsets[i].GetInt32() || native.Offsets[i]!=offsets[i].GetUInt32())
                    throw new Exception($"ABI field offset mismatch: {type.Name}.{fields[i]}");
        }
        var keyboard=assembly.GetType("Oxide.Native.NativeKeyboardState")!;
        if(Marshal.OffsetOf(keyboard,"Current1").ToInt32()!=8 || Marshal.OffsetOf(keyboard,"Previous1").ToInt32()!=24)
            throw new Exception("Keyboard word stride mismatch");
        using var enums=JsonDocument.Parse(File.ReadAllText("tests/abi_enums.json"));
        foreach(var entry in enums.RootElement.EnumerateArray())
        {
            var type=entry.GetProperty("csharp").GetString() is string typeName ? assembly.GetType(typeName)! : typeof(TypeInfo);
            var actual=Enum.GetNames(type).ToDictionary(n=>n.Replace("_","").ToUpperInvariant(),n=>Convert.ToInt32(Enum.Parse(type,n)));
            foreach(var value in entry.GetProperty("values").EnumerateObject())
                if(!actual.TryGetValue((type.Name=="Keys" && char.IsDigit(value.Name[0]) ? "KEY"+value.Name : value.Name.Replace("_","")),out var number) || number!=value.Value.GetInt32())
                    throw new Exception($"ABI enum mismatch: {type.Name}.{value.Name}");
        }
        IntPtr library=NativeLibrary.Load("oxide",assembly,null);
        try
        {
            foreach(var type in assembly.GetTypes())
            foreach(var method in type.GetMethods(BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic))
            {
                var import=method.GetCustomAttribute<DllImportAttribute>();
                if(import is null || import.Value!="oxide") continue;
                if(import.CallingConvention!=CallingConvention.Cdecl || !NativeLibrary.TryGetExport(library,import.EntryPoint??method.Name,out _))
                    throw new Exception($"Missing export or wrong calling convention: {method.Name}");
            }
        }
        finally {NativeLibrary.Free(library);}
        // A mismatch must fail before a resource can be created.
        var validate=assembly.GetType("Oxide.Native.AbiCompatibility")!.GetMethod("ValidateVersion",BindingFlags.NonPublic|BindingFlags.Static)!;
        try { validate.Invoke(null,new object[] {999u}); throw new Exception("ABI mismatch was accepted"); }
        catch(TargetInvocationException e) when(e.InnerException is InvalidOperationException && e.InnerException.Message.Contains("ABI mismatch")) { }
        foreach(float value in new[] {float.NaN,float.PositiveInfinity,float.NegativeInfinity})
        {
            bool rejected=false;
            try { _=new Oxide.Graphics.PointLight(new Oxide.Math.Vec3(),Oxide.Graphics.Color.White,value); }
            catch(ArgumentOutOfRangeException) {rejected=true;}
            if(!rejected) throw new Exception("Nonfinite light intensity was accepted");
        }
        Console.WriteLine("C# native ABI contract passed");
    }
}
