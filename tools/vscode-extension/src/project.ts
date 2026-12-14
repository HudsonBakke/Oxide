import * as path from 'node:path';
import * as vscode from 'vscode';
import { LanguageDescription, languageDescriptions, validateProjectName } from './core.js';
import { editorFiles, pythonModuleName, recommendedExtensions, rustPackageName } from './project-files.js';
import { resolveSdk } from './sdk.js';
import { ensureToolchain } from './toolchain.js';

async function exists(uri: vscode.Uri): Promise<boolean> {
  try { await vscode.workspace.fs.stat(uri); return true; } catch { return false; }
}

async function copyDirectory(source: vscode.Uri, destination: vscode.Uri): Promise<void> {
  await vscode.workspace.fs.createDirectory(destination);
  for (const [name, type] of await vscode.workspace.fs.readDirectory(source)) {
    const from = vscode.Uri.joinPath(source, name);
    const to = vscode.Uri.joinPath(destination, name);
    if (type === vscode.FileType.Directory) await copyDirectory(from, to);
    else if (type === vscode.FileType.File) await vscode.workspace.fs.copy(from, to);
  }
}

async function replaceInFile(file: vscode.Uri, search: string, replacement: string): Promise<void> {
  const original = Buffer.from(await vscode.workspace.fs.readFile(file)).toString('utf8');
  if (!original.includes(search)) throw new Error(`The SDK starter has an unexpected format: ${file.fsPath}`);
  await vscode.workspace.fs.writeFile(file, Buffer.from(original.replaceAll(search, replacement), 'utf8'));
}

async function materializeDependencies(
  language: LanguageDescription,
  sdk: vscode.Uri,
  project: vscode.Uri,
  projectName: string
): Promise<void> {
  const privateDirectory = vscode.Uri.joinPath(project, '.oxide');
  if (language.id === 'rust') {
    await copyDirectory(vscode.Uri.joinPath(sdk, 'rust'), vscode.Uri.joinPath(privateDirectory, 'rust'));
    await replaceInFile(vscode.Uri.joinPath(project, 'Cargo.toml'),
      'oxide={path="../../rust"}', 'oxide={path=".oxide/rust"}');
    await replaceInFile(vscode.Uri.joinPath(project, 'Cargo.toml'),
      'name="my-oxide-game"', `name="${rustPackageName(projectName)}"`);
    await replaceInFile(vscode.Uri.joinPath(project, 'src/game.rs'), 'MyGame', projectName);
    await replaceInFile(vscode.Uri.joinPath(project, 'src/main.rs'), 'MyGame', projectName);
    return;
  }
  if (language.id === 'c' || language.id === 'cpp') {
    const sdkDirectory = vscode.Uri.joinPath(privateDirectory, 'sdk');
    for (const directory of ['bin', 'lib', 'include', 'cmake', 'licenses']) {
      await copyDirectory(vscode.Uri.joinPath(sdk, directory), vscode.Uri.joinPath(sdkDirectory, directory));
    }
    await replaceInFile(vscode.Uri.joinPath(project, 'CMakeLists.txt'), '../../cmake', '.oxide/sdk/cmake');
    await replaceInFile(vscode.Uri.joinPath(project, 'CMakeLists.txt'), 'MyGame', projectName);
    if (language.id === 'c') {
      await replaceInFile(vscode.Uri.joinPath(project, 'main.c'), 'MyGame', projectName);
    } else {
      await replaceInFile(vscode.Uri.joinPath(project, 'MyGame.hpp'), 'MyGame', projectName);
      await replaceInFile(vscode.Uri.joinPath(project, 'MyGame.cpp'), 'MyGame', projectName);
      await replaceInFile(vscode.Uri.joinPath(project, 'main.cpp'), 'MyGame', projectName);
      await vscode.workspace.fs.rename(
        vscode.Uri.joinPath(project, 'MyGame.hpp'),
        vscode.Uri.joinPath(project, `${projectName}.hpp`)
      );
      await vscode.workspace.fs.rename(
        vscode.Uri.joinPath(project, 'MyGame.cpp'),
        vscode.Uri.joinPath(project, `${projectName}.cpp`)
      );
    }
    return;
  }
  await copyDirectory(vscode.Uri.joinPath(sdk, 'packages'), vscode.Uri.joinPath(privateDirectory, 'packages'));
  if (language.id === 'csharp') {
    await replaceInFile(vscode.Uri.joinPath(project, 'NuGet.config'),
      'value="../../packages"', 'value=".oxide/packages"');
    await vscode.workspace.fs.rename(
      vscode.Uri.joinPath(project, 'Game.csproj'),
      vscode.Uri.joinPath(project, `${projectName}.csproj`)
    );
    await replaceInFile(vscode.Uri.joinPath(project, 'MyGame.cs'), 'MyGame', projectName);
    await replaceInFile(vscode.Uri.joinPath(project, 'Program.cs'), 'MyGame', projectName);
    await vscode.workspace.fs.rename(
      vscode.Uri.joinPath(project, 'MyGame.cs'),
      vscode.Uri.joinPath(project, `${projectName}.cs`)
    );
  } else {
    await replaceInFile(vscode.Uri.joinPath(project, 'run.py'),
      "(project.parents[1] / 'packages')", "(project / '.oxide/packages')");
    await replaceInFile(vscode.Uri.joinPath(project, 'run.py'),
      'project = Path(__file__).resolve().parent',
      'project = Path(__file__).resolve().parent.parent');
    await vscode.workspace.fs.rename(
      vscode.Uri.joinPath(project, 'run.py'),
      vscode.Uri.joinPath(privateDirectory, 'prepare.py')
    );
    const moduleName = pythonModuleName(projectName);
    await replaceInFile(vscode.Uri.joinPath(project, 'my_game.py'), 'MyGame', projectName);
    await replaceInFile(vscode.Uri.joinPath(project, 'main.py'), 'MyGame', projectName);
    await replaceInFile(vscode.Uri.joinPath(project, 'main.py'), 'my_game', moduleName);
    await vscode.workspace.fs.rename(
      vscode.Uri.joinPath(project, 'my_game.py'),
      vscode.Uri.joinPath(project, `${moduleName}.py`)
    );
    await vscode.workspace.fs.rename(
      vscode.Uri.joinPath(project, 'main.py'),
      vscode.Uri.joinPath(project, 'run.py')
    );
  }
}

async function writeEditorFiles(
  project: vscode.Uri,
  language: LanguageDescription,
  projectName: string
): Promise<void> {
  await vscode.workspace.fs.createDirectory(vscode.Uri.joinPath(project, '.vscode'));
  for (const file of editorFiles(language.id, projectName)) {
    await vscode.workspace.fs.writeFile(
      vscode.Uri.joinPath(project, ...file.path.split('/')),
      Buffer.from(file.contents, 'utf8')
    );
  }
}

async function offerEditorSupport(language: LanguageDescription): Promise<void> {
  const missing = recommendedExtensions(language.id).filter(
    (identifier) => vscode.extensions.getExtension(identifier) === undefined
  );
  if (missing.length === 0) return;
  const action = await vscode.window.showInformationMessage(
    `${language.label} editor support is required for the generated F5 configuration.`,
    'Install Support',
    'Not Now'
  );
  if (action !== 'Install Support') return;
  await vscode.window.withProgress({
    location: vscode.ProgressLocation.Notification,
    title: `Installing ${language.label} editor support`,
    cancellable: false
  }, async (): Promise<void> => {
    for (const identifier of missing) {
      await vscode.commands.executeCommand('workbench.extensions.installExtension', identifier);
    }
  });
}

export async function createGame(context: vscode.ExtensionContext): Promise<void> {
  const language = await vscode.window.showQuickPick<LanguageDescription>(languageDescriptions, {
    placeHolder: 'Choose the language for your Oxide game', title: 'Oxide: Create New Game'
  });
  if (language === undefined) return;
  const name = await vscode.window.showInputBox({
    prompt: 'Name the new game', placeHolder: 'MyGame',
    title: 'Oxide: Create New Game', validateInput: validateProjectName
  });
  if (name === undefined) return;
  const selected = await vscode.window.showOpenDialog({
    canSelectFiles: false, canSelectFolders: true, canSelectMany: false,
    openLabel: 'Create Here', title: 'Choose the parent directory for the game'
  });
  if (selected === undefined) return;
  const project = vscode.Uri.joinPath(selected[0], name);
  if (await exists(project)) throw new Error(`The destination already exists: ${project.fsPath}`);
  await ensureToolchain(language.id);
  const sdk = await resolveSdk(context);
  const starter = vscode.Uri.joinPath(sdk, 'starters', language.starterDirectory);
  if (!(await exists(starter))) {
    throw new Error(`The selected SDK does not contain ${path.join('starters', language.starterDirectory)}.`);
  }
  await vscode.window.withProgress({
    location: vscode.ProgressLocation.Notification, title: `Creating ${name}`, cancellable: false
  }, async (): Promise<void> => {
    try {
      await copyDirectory(starter, project);
      await materializeDependencies(language, sdk, project, name);
      await writeEditorFiles(project, language, name);
      const metadata = Buffer.from(JSON.stringify({ format: 1, name, language: language.id }, undefined, 2) + '\n');
      await vscode.workspace.fs.writeFile(vscode.Uri.joinPath(project, 'oxide.project.json'), metadata);
    } catch (error) {
      await vscode.workspace.fs.delete(project, { recursive: true, useTrash: false });
      throw error;
    }
  });
  await offerEditorSupport(language);
  const action = await vscode.window.showInformationMessage(`Created ${name}.`, 'Open Project');
  if (action === 'Open Project') await vscode.commands.executeCommand('vscode.openFolder', project, true);
}
