using Oxide.App;

using var game = new MyGame.MyGame();

game.Run(new AppConfig
{
    Title = "MyGame",
    Width = 1280,
    Height = 720,
});
