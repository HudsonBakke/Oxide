import * as vscode from 'vscode';
import { createGame } from './project.js';

export function activate(context: vscode.ExtensionContext): void {
  context.subscriptions.push(vscode.commands.registerCommand('oxide.createGame', async (): Promise<void> => {
    try { await createGame(); }
    catch (error: unknown) {
      const message = error instanceof Error ? error.message : String(error);
      void vscode.window.showErrorMessage(`Could not create the Oxide game: ${message}`);
    }
  }));
}

export function deactivate(): void {}
