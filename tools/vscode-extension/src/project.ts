import * as path from 'node:path';
import * as vscode from 'vscode';
import { LanguageDescription, languageDescriptions, validateProjectName } from './core.js';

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

async function resolveSdk(): Promise<vscode.Uri | undefined> {
  const configuration = vscode.workspace.getConfiguration('oxide');
  const configured = configuration.get<string>('sdkPath', '').trim();
  if (configured !== '') return vscode.Uri.file(configured);
  const selected = await vscode.window.showOpenDialog({
    canSelectFiles: false, canSelectFolders: true, canSelectMany: false,
    openLabel: 'Use SDK', title: 'Select the extracted Oxide SDK'
  });
  if (selected === undefined) return undefined;
  await configuration.update('sdkPath', selected[0].fsPath, vscode.ConfigurationTarget.Global);
  return selected[0];
}

export async function createGame(): Promise<void> {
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
  const sdk = await resolveSdk();
  if (sdk === undefined) return;
  const starter = vscode.Uri.joinPath(sdk, 'starters', language.starterDirectory);
  if (!(await exists(starter))) {
    throw new Error(`The selected SDK does not contain ${path.join('starters', language.starterDirectory)}.`);
  }
  await vscode.window.withProgress({
    location: vscode.ProgressLocation.Notification, title: `Creating ${name}`, cancellable: false
  }, async (): Promise<void> => {
    await copyDirectory(starter, project);
    const metadata = Buffer.from(JSON.stringify({ format: 1, name, language: language.id }, undefined, 2) + '\n');
    await vscode.workspace.fs.writeFile(vscode.Uri.joinPath(project, 'oxide.project.json'), metadata);
  });
  const action = await vscode.window.showInformationMessage(`Created ${name}.`, 'Open Project');
  if (action === 'Open Project') await vscode.commands.executeCommand('vscode.openFolder', project, true);
}
