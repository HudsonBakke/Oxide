//! Stages a relocatable game directory. No additional runtime/toolchain is needed
//! to use the built tool; source-checkout users build it with Cargo.
use std::{env, fs, io, path::{Path,PathBuf}};

fn fail(message: impl Into<String>) -> io::Error { io::Error::other(message.into()) }
fn copy_tree(source: &Path, destination: &Path, exclude_development: bool) -> io::Result<()> {
    if fs::symlink_metadata(source)?.file_type().is_symlink() { return Err(fail(format!("deployment does not follow symlinks: {}",source.display()))); }
    if source.is_file() {
        if let Some(parent)=destination.parent() {fs::create_dir_all(parent)?;}
        fs::copy(source,destination)?;
        #[cfg(windows)]
        {
            let mut permissions=fs::metadata(destination)?.permissions();
            if permissions.readonly() {permissions.set_readonly(false);fs::set_permissions(destination,permissions)?;}
        }
    } else {
        fs::create_dir_all(destination)?;
        for item in fs::read_dir(source)? {
            let item=item?; let name=item.file_name();
            if exclude_development && matches!(name.to_str(),Some(".git"|"target"|"bin"|"obj"|"dist"|".venv"|"venv"|"__pycache__")) {continue;}
            copy_tree(&item.path(),&destination.join(name),exclude_development)?;
        }
    }
    Ok(())
}
fn canonical_destination(path: &Path) -> io::Result<PathBuf> {
    if path.exists() {return fs::canonicalize(path);}
    let parent=path.parent().filter(|p| !p.as_os_str().is_empty()).unwrap_or_else(|| Path::new("."));
    fs::create_dir_all(parent)?;
    Ok(fs::canonicalize(parent)?.join(path.file_name().ok_or_else(|| fail("output must name a directory"))?))
}
fn python_bindings(tool: &Path) -> io::Result<PathBuf> {
    for path in [tool.join("oxide"),PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("bindings/python/oxide")] {
        if path.join("__init__.py").is_file() {return Ok(path);}
    }
    Err(fail("Python binding package is missing from this SDK"))
}
fn deploy(app: &Path, assets: &Path, output: &Path, python: bool) -> io::Result<()> {
    let app=fs::canonicalize(app)?; let assets=fs::canonicalize(assets)?;
    if !assets.is_dir() {return Err(fail("--assets must be a directory"));}
    let output=canonical_destination(output)?;
    let generated_subdirectory = app.is_dir() && output.strip_prefix(&app).ok()
        .and_then(|p| p.components().next()).is_some_and(|c| c.as_os_str()=="dist");
    if (output.starts_with(&app) && !generated_subdirectory) || app.starts_with(&output)
        || output.starts_with(&assets) || assets.starts_with(&output) {
        return Err(fail("deployment output must be separate from sources (a project's dist/ directory is allowed)"));
    }
    if output.exists() && !output.join(".oxide-deployment").is_file() {
        return Err(fail("refusing to replace an existing directory not created by oxide-deploy"));
    }
    let parent=output.parent().ok_or_else(|| fail("output cannot be a filesystem root"))?;
    let stage=parent.join(format!(".oxide-stage-{}",std::process::id()));
    let backup=parent.join(format!(".oxide-backup-{}",std::process::id()));
    if stage.exists() || backup.exists() {return Err(fail("a previous deployment staging directory still exists"));}
    fs::create_dir(&stage)?;
    let result=(|| {
        if app.is_dir() {copy_tree(&app,&stage,true)?;} else {copy_tree(&app,&stage.join(app.file_name().unwrap()),false)?;}
        let tool=env::current_exe()?; let tool=tool.parent().ok_or_else(|| fail("SDK directory is unavailable"))?;
        if !python && app.is_file() && tool.join("oxide.dll").is_file() {
            copy_tree(&tool.join("oxide.dll"),&stage.join("oxide.dll"),false)?;
        }
        if python {
            let entry=if app.is_dir() {app.join("main.py")} else {app.clone()};
            if !entry.is_file() {return Err(fail("Python directory must contain main.py, or pass its entry script as --app"));}
            // A script's sibling modules are application code too.
            if app.is_file() {
                let project=app.parent().unwrap();
                if output.starts_with(project) && !output.strip_prefix(project).ok().and_then(|p| p.components().next()).is_some_and(|c| c.as_os_str()=="dist") {
                    return Err(fail("Python output inside its project must use dist/"));
                }
                copy_tree(project,&stage,true)?;
            }
            let package=stage.join("oxide");
            if package.exists() {fs::remove_dir_all(&package)?;}
            copy_tree(&python_bindings(tool)?,&package,true)?;
            let library=[tool.join("oxide.dll"),tool.join("oxide/oxide.dll")].into_iter().find(|p| p.is_file())
                .ok_or_else(|| fail("oxide.dll is missing beside the deployment tool; build the native library first"))?;
            copy_tree(&library,&package.join("oxide.dll"),false)?;
        }
        let notices=[tool.join("licenses"),tool.parent().unwrap_or(tool).join("licenses"),
            PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("licenses"),
            PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("target/third-party-notices")]
            .into_iter().find(|p| p.join("manifest.json").is_file())
            .ok_or_else(|| fail("Oxide runtime notices are missing from the SDK; rebuild the package"))?;
        copy_tree(&notices,&stage.join("oxide-licenses"),false)?;
        // Replace any copied assets with exactly the supplied source tree.
        let staged_assets=stage.join("assets");
        if staged_assets.exists() {fs::remove_dir_all(&staged_assets)?;}
        copy_tree(&assets,&staged_assets,false)?;
        fs::write(stage.join("oxide.game"),"Oxide game content root v1\n")?;
        fs::write(stage.join(".oxide-deployment"),"oxide-deploy v1\n")?;
        if output.exists() {fs::rename(&output,&backup)?;}
        if let Err(error)=fs::rename(&stage,&output) {
            if backup.exists() {let _=fs::rename(&backup,&output);}
            return Err(error);
        }
        if backup.exists() {fs::remove_dir_all(&backup)?;}
        Ok(())
    })();
    if stage.exists() {let _=fs::remove_dir_all(stage);}
    result
}
fn run() -> io::Result<()> {
    let mut app=None;let mut assets=None;let mut output=None;let mut python=false;
    let mut args=env::args_os().skip(1);
    while let Some(argument)=args.next() {
        match argument.to_str() {
            Some("--app") => app=Some(PathBuf::from(args.next().ok_or_else(|| fail("--app requires a path"))?)),
            Some("--assets") => assets=Some(PathBuf::from(args.next().ok_or_else(|| fail("--assets requires a path"))?)),
            Some("--output") => output=Some(PathBuf::from(args.next().ok_or_else(|| fail("--output requires a path"))?)),
            Some("--python") => python=true,
            Some("--version"|"-V") => {println!("oxide-deploy {}",env!("CARGO_PKG_VERSION"));return Ok(());}
            Some("--help"|"-h") => {println!("oxide-deploy --app <binary-or-directory> --assets <directory> --output <directory> [--python]\nPython: use a project directory containing main.py, or its entry script. The SDK supplies bindings and oxide.dll automatically.");return Ok(());}
            _ => return Err(fail(format!("unknown argument: {}",argument.to_string_lossy()))),
        }
    }
    deploy(&app.ok_or_else(|| fail("--app is required"))?,&assets.ok_or_else(|| fail("--assets is required"))?,&output.ok_or_else(|| fail("--output is required"))?,python)
}
fn main() {
    if let Err(error)=run() {eprintln!("Oxide deployment failed: {error}");std::process::exit(1);}
}
