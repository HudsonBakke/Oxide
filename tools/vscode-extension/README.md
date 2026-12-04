# Oxide for Visual Studio Code

This extension provides the Oxide project-creation experience. The first
development increment adds **Oxide: Create New Game** for C#, Python and Rust.

## Development

1. Open this directory in VS Code.
2. Run `npm install`.
3. Press **F5** and choose **Run Oxide Extension**.
4. In the Extension Development Host, run **Oxide: Create New Game**.

The extension downloads `oxide.sdkRelease` from GitHub Releases, verifies the
SDK archive against `manifest.json`, and caches the extracted SDK in VS Code's
extension storage. **Oxide: Refresh Installed SDK** clears that cache. Set
`oxide.sdkPath` only to override acquisition with an extracted development SDK.

Generated projects contain language-specific build or environment-preparation
tasks and an F5 **Run Oxide Game** configuration. Project creation checks the
selected toolchain first and recommends the corresponding VS Code language and
debugging extensions. Generated infrastructure lives under the hidden `.oxide`
directory so the project root stays focused on game code and assets.

## Install a development package

Download `oxide-vscode-win32-x64` from a successful **VS Code extension**
workflow run, extract the artifact, and use **Extensions: Install from VSIX...**
to install the contained file. End users do not need Node.js, npm, an Oxide
checkout, or an Extension Development Host.

Maintainers can build the same package locally with `npm run package:vsix`.
