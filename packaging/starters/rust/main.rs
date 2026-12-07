mod game;

use game::MyGame;
use oxide::app::{self, AppConfig};

fn main() -> Result<(), app::AppError> {
    app::run(
        MyGame::new(),
        AppConfig {
            title: "MyGame".into(),
            width: 1280,
            height: 720,
        },
    )
}
