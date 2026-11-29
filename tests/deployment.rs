use std::{fs, path::PathBuf, time::{SystemTime,UNIX_EPOCH}};
use oxide::{content::ContentManager, graphics::{Texture,Mesh}};

struct Fixture(PathBuf);
impl Fixture {
    fn new() -> Self {let path=std::env::temp_dir().join(format!("oxide-deploy-{}-{}",std::process::id(),SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos()));fs::create_dir_all(&path).unwrap();Self(path)}
}
impl Drop for Fixture {fn drop(&mut self) {let _=fs::remove_dir_all(&self.0);}}
#[test]
fn roots_are_independent_of_working_directory_and_cache_failures_are_nonfatal() {
    let f=Fixture::new();let root=f.0.join("game-世界");fs::create_dir_all(root.join("assets")).unwrap();
    image::RgbaImage::from_pixel(2,2,image::Rgba([255,0,0,255])).save(root.join("assets/texture.png")).unwrap();
    let blocked=f.0.join("cache-is-a-file");fs::write(&blocked,b"not a directory").unwrap();
    let mut content=ContentManager::with_directories(&root,&blocked);
    assert_eq!(content.root_directory(),root.as_path());
    assert_eq!(content.load::<Texture>("assets/texture.png").unwrap().width(),2);
    let moved=f.0.join("moved-game");fs::rename(&root,&moved).unwrap();
    let mut relocated=ContentManager::with_directories(&moved,f.0.join("writable-cache"));
    assert_eq!(relocated.load::<Texture>("assets/texture.png").unwrap().height(),2);
    assert!(root.join("assets/texture.png").exists()==false);
}
#[test]
fn relocating_gltf_with_sidecars_rebuilds_disposable_cache() {
    let f=Fixture::new();let root=f.0.join("original");fs::create_dir_all(root.join("assets")).unwrap();
    let mut bytes=Vec::new();for value in [-1.0f32,-1.0,0.0,1.0,-1.0,0.0,0.0,1.0,0.0] {bytes.extend_from_slice(&value.to_le_bytes());}
    fs::write(root.join("assets/mesh.bin"),&bytes).unwrap();
    fs::write(root.join("assets/mesh.gltf"),r#"{"asset":{"version":"2.0"},"buffers":[{"uri":"mesh.bin","byteLength":36}],"bufferViews":[{"buffer":0,"byteLength":36}],"accessors":[{"bufferView":0,"componentType":5126,"count":3,"type":"VEC3","min":[-1,-1,0],"max":[1,1,0]}],"meshes":[{"primitives":[{"attributes":{"POSITION":0}}]}],"nodes":[{"mesh":0}],"scenes":[{"nodes":[0]}],"scene":0}"#).unwrap();
    let cache=f.0.join("cache");let mut first=ContentManager::with_directories(&root,&cache);
    assert_eq!(first.load::<Mesh>("assets/mesh.gltf").unwrap().vertex_count(),3);
    let relocated=f.0.join("relocated");fs::rename(root,&relocated).unwrap();
    let mut second=ContentManager::with_directories(&relocated,&cache);
    assert_eq!(second.load::<Mesh>("assets/mesh.gltf").unwrap().vertex_count(),3);
    fs::remove_file(relocated.join("assets/mesh.bin")).unwrap();
    assert!(second.load::<Mesh>("assets/mesh.gltf").is_err());
}

#[test]
fn relocated_executable_uses_its_own_assets_without_source_checkout() {
    let f=Fixture::new();let game=f.0.join("deployed");fs::create_dir_all(game.join("assets")).unwrap();
    fs::write(game.join("oxide.game"),"root").unwrap();
    image::RgbaImage::from_pixel(2,2,image::Rgba([0,255,0,255])).save(game.join("assets/pixel.png")).unwrap();
    let executable=game.join("probe.exe");fs::copy(std::env::current_exe().unwrap(),&executable).unwrap();
    let foreign=f.0.join("foreign");fs::create_dir(&foreign).unwrap();
    let result=std::process::Command::new(executable).args(["--exact","relocated_application_probe","--nocapture"])
        .current_dir(foreign).env("OXIDE_DEPLOYMENT_PROBE","1").env("LOCALAPPDATA",f.0.join("user-data")).output().unwrap();
    assert!(result.status.success(),"{}\n{}",String::from_utf8_lossy(&result.stdout),String::from_utf8_lossy(&result.stderr));
}
#[test]
fn relocated_application_probe() {
    if std::env::var_os("OXIDE_DEPLOYMENT_PROBE").is_none() {return;}
    let mut loader=ContentManager::new();let executable=std::env::current_exe().unwrap();
    assert_eq!(loader.root_directory(),executable.parent().unwrap());
    assert!(!loader.cache_directory().starts_with(loader.root_directory()));
    assert_eq!(loader.load::<Texture>("assets/pixel.png").unwrap().width(),2);
}
