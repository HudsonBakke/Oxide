include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/content/paths.rs"));
#[test]
fn deployment_marker_stops_ancestor_fallback() {
    let root=std::env::temp_dir().join(format!("oxide-root-{}",std::process::id()));
    let _=std::fs::remove_dir_all(&root);
    std::fs::create_dir_all(root.join("assets")).unwrap();
    let game=root.join("game");std::fs::create_dir_all(&game).unwrap();
    assert_eq!(discover_root(&game),root);
    std::fs::write(game.join("oxide.game"),"v1").unwrap();
    assert_eq!(discover_root(&game),game);
    std::fs::remove_dir_all(root).unwrap();
}
