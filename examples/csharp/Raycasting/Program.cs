using Oxide.App;
using Oxide.Collision;
using Oxide.Content;
using Oxide.Graphics;
using Oxide.Input;
using Oxide.Math;

internal sealed class Raycasting : Game
{
    private readonly Mesh mesh = new ContentManager().Load<Mesh>("assets/blender_cube.glb");
    private Transform transform = new();
    private readonly Camera camera = new() { Position = new Vec3(0,0,5) };
    private readonly Material blue = Material.Solid(Color.Rgb(0.1f,0.35f,0.8f));
    private readonly Material gold = Material.Solid(Color.Rgb(1,0.65f,0.1f));
    private readonly DirectionalLight light = new(new Vec3(-0.5f,-1,-0.5f),Color.White,2);
    private readonly Oxide.Graphics.Environment environment = new(Color.White,0.2f,null,0,null,new Color(0.02f,0.03f,0.05f));
    private RayHit? hit;

    protected override void Update(GameTime time)
    {
        var keys = Keyboard.GetState(); float dt = (float)time.DeltaSeconds;
        if(keys.IsKeyPressed(Keys.Escape)) Exit();
        int movement = (keys.IsKeyDown(Keys.Right) ? 1 : 0) - (keys.IsKeyDown(Keys.Left) ? 1 : 0);
        transform.TranslateBy(new Vec3(movement*2*dt,0,0));
        transform.RotateYawBy(Angle.Radians(dt*0.5f));
        // Queries work independently of rendering and retain no resource handles.
        hit = Collision.Raycast(mesh,transform,camera.Position,new Vec3(0,0,-1),10);
    }
    protected override void Draw(Graphics graphics)
    {
        graphics.SetEnvironment(environment); graphics.AddLight(light);
        var screen = graphics.FullRect;
        graphics.BindCamera(camera,screen);
        graphics.DrawMesh(mesh,hit.HasValue ? gold : blue,transform);
        graphics.DrawText("+",new Vec2(screen.Width*0.5f-5,screen.Height*0.5f-10),Color.White);
        string status = hit is RayHit h ? $"Hit: {h.Distance:F2} units | triangle {h.TriangleIndex}" : "Miss";
        graphics.DrawText($"Left/Right: move cube | Escape: quit\nCentre ray: 10 world units\n{status}",new Vec2(24,24),Color.White);
    }
    private static void Main()
    {
        using var game = new Raycasting();
        game.Run(new AppConfig {Title="Oxide Raycasting",Width=900,Height=600});
    }
}
