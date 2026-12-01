import * as vscode from 'vscode';
import { createGame } from './project.js';
import { clearCachedSdk } from './sdk.js';

export function activate(context: vscode.ExtensionContext): void {
  context.subscriptions.push(vscode.commands.registerCommand('oxide.createGame', async (): Promise<void> => {
    try { await createGame(context); }
    catch (error: unknown) {
      const message = error instanceof Error ? error.message : String(error);
      void vscode.window.showErrorMessage(`Could not create the Oxide game: ${message}`);
    }
  }));
  context.subscriptions.push(vscode.commands.registerCommand('oxide.refreshSdk', async (): Promise<void> => {
    try {
      await clearCachedSdk(context);
      void vscode.window.showInformationMessage('The cached Oxide SDK was removed. It will be downloaded when the next game is created.');
    } catch (error: unknown) {
      const message = error instanceof Error ? error.message : String(error);
      void vscode.window.showErrorMessage(`Could not refresh the Oxide SDK: ${message}`);
    }
  }));
}

export function deactivate(): void {}
