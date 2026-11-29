use std::path::{Path, PathBuf};

// Deployment markers win even if an assets directory was accidentally omitted:
// a broken deployment must not silently load an ancestor project's assets.
pub(crate) fn discover_root(base: &Path) -> PathBuf {
    for directory in base.ancestors() {
        if directory.join("oxide.game").is_file() || directory.join("assets").is_dir() {
            return directory.to_path_buf();
        }
    }
    base.to_path_buf()
}

pub(crate) fn absolute(path: PathBuf) -> PathBuf {
    if path.is_absolute() { path }
    else { std::env::current_dir().unwrap_or_else(|_| std::env::temp_dir()).join(path) }
}

pub(crate) fn application_root() -> PathBuf {
    let executable = std::env::current_exe().unwrap_or_else(|_| std::env::temp_dir().join("game.exe"));
    discover_root(executable.parent().unwrap_or_else(|| Path::new(".")))
}

pub(crate) fn default_cache() -> PathBuf {
    // Cache failures remain nonfatal. Never require a writable install directory.
    std::env::var_os("LOCALAPPDATA").filter(|p| !p.is_empty())
        .map(PathBuf::from).filter(|p| p.is_absolute())
        .unwrap_or_else(std::env::temp_dir).join("Oxide").join("Cache")
}
