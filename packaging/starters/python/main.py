from oxide.app import AppConfig

from my_game import MyGame


MyGame().run(
    AppConfig(
        title="MyGame",
        width=1280,
        height=720,
    )
)
