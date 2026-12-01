# Oxide for Visual Studio Code

This extension provides the Oxide project-creation experience. The first
development increment adds **Oxide: Create New Game** for C#, Python and Rust.

## Development

1. Open this directory in VS Code.
2. Run `npm install`.
3. Press **F5** and choose **Run Oxide Extension**.
4. In the Extension Development Host, run **Oxide: Create New Game**.

For this first increment, select an extracted Oxide Windows x64 SDK when
prompted. The extension remembers that path, copies the matching starter,
writes `oxide.project.json`, and opens the new project.

Automatic SDK download and caching, dependency restoration, toolchain
diagnostics, and generated debug configurations are the next increment.
