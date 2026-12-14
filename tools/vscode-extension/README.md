# Oxide for Visual Studio Code

Create ready-to-run Oxide game projects for C, C++, C#, Python and Rust directly from
Visual Studio Code.

## Create a game

1. Open the Command Palette with **Ctrl+Shift+P**.
2. Run **Oxide: Create New Game**.
3. Choose C, C++, C#, Python or Rust, then name your game and select its location.
4. Open the generated project and press **F5** to build and run it.

Oxide downloads and verifies the matching Windows x64 SDK automatically. The
generated project includes its starter game, language-specific project files,
recommended editor extensions, and an F5 **Run Oxide Game** configuration.

You need the normal toolchain for your selected language: CMake and the Visual
Studio C++ build tools for C or C++, the .NET SDK for C#, Python for Python projects,
or Rust and Cargo for Rust projects. Oxide prompts
you to install any required VS Code language or debugging extensions.

## SDK management

Run **Oxide: Refresh Installed SDK** to clear the cached SDK and download it
again the next time you create a project. The `oxide.sdkPath` setting is an
optional development override for using an already extracted SDK.

## Development

1. Open this directory in VS Code.
2. Run `npm install`.
3. Press **F5** and choose **Run Oxide Extension**.
4. In the Extension Development Host, run **Oxide: Create New Game**.

## Install a development build

Download `oxide-vscode-win32-x64` from a successful **VS Code extension**
workflow run, extract the artifact, and use **Extensions: Install from VSIX...**
to install the contained file. End users do not need Node.js, npm, an Oxide
checkout, or an Extension Development Host.

Maintainers can build the same package locally with `npm run package:vsix`.
