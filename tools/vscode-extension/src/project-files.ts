import { Language } from './core.js';

export interface GeneratedFile {
  readonly path: string;
  readonly contents: string;
}

export function rustPackageName(projectName: string): string {
  return projectName.replaceAll('_', '-').toLowerCase();
}

function json(value: unknown): string {
  return `${JSON.stringify(value, undefined, 2)}\n`;
}

export function editorFiles(language: Language, projectName: string): readonly GeneratedFile[] {
  if (language === 'python') {
    return [
      {
        path: '.vscode/tasks.json',
        contents: json({
          version: '2.0.0',
          tasks: [{
            label: 'Oxide: Prepare Python', type: 'process', command: 'python',
            args: ['.oxide/prepare.py', '--install-only'], options: { cwd: '${workspaceFolder}' },
            problemMatcher: []
          }]
        })
      },
      {
        path: '.vscode/launch.json',
        contents: json({
          version: '0.2.0',
          configurations: [{
            name: 'Run Oxide Game', type: 'debugpy', request: 'launch',
            python: '${workspaceFolder}/.venv/Scripts/python.exe',
            program: '${workspaceFolder}/main.py', cwd: '${workspaceFolder}',
            console: 'integratedTerminal', justMyCode: true,
            preLaunchTask: 'Oxide: Prepare Python'
          }]
        })
      },
      { path: '.vscode/extensions.json', contents: json({ recommendations: ['ms-python.python'] }) },
      {
        path: '.vscode/settings.json',
        contents: json({
          'files.exclude': { '.oxide': true, '.venv': true },
          'search.exclude': { '.oxide': true, '.venv': true }
        })
      }
    ];
  }

  if (language === 'csharp') {
    return [
      {
        path: '.vscode/tasks.json',
        contents: json({
          version: '2.0.0',
          tasks: [{
            label: 'Oxide: Build', type: 'process', command: 'dotnet',
            args: ['build', `${projectName}.csproj`], options: { cwd: '${workspaceFolder}' },
            problemMatcher: '$msCompile', group: { kind: 'build', isDefault: true }
          }]
        })
      },
      {
        path: '.vscode/launch.json',
        contents: json({
          version: '0.2.0',
          configurations: [{
            name: 'Run Oxide Game', type: 'coreclr', request: 'launch',
            preLaunchTask: 'Oxide: Build',
            program: `\${workspaceFolder}/bin/Debug/net10.0/${projectName}.dll`,
            cwd: '${workspaceFolder}', stopAtEntry: false
          }]
        })
      },
      { path: '.vscode/extensions.json', contents: json({ recommendations: ['ms-dotnettools.csdevkit'] }) },
      { path: '.vscode/settings.json', contents: json({ 'files.exclude': { '.oxide': true }, 'search.exclude': { '.oxide': true } }) }
    ];
  }

  const executable = rustPackageName(projectName);
  return [
    {
      path: '.vscode/tasks.json',
      contents: json({
        version: '2.0.0',
        tasks: [{
          label: 'Oxide: Build', type: 'process', command: 'cargo', args: ['build'],
          options: { cwd: '${workspaceFolder}' }, problemMatcher: '$rustc',
          group: { kind: 'build', isDefault: true }
        }]
      })
    },
    {
      path: '.vscode/launch.json',
      contents: json({
        version: '0.2.0',
        configurations: [{
          name: 'Run Oxide Game', type: 'lldb', request: 'launch',
          preLaunchTask: 'Oxide: Build',
          program: `\${workspaceFolder}/target/x86_64-pc-windows-msvc/debug/${executable}.exe`,
          cwd: '${workspaceFolder}'
        }]
      })
    },
    { path: '.vscode/extensions.json', contents: json({ recommendations: ['rust-lang.rust-analyzer', 'vadimcn.vscode-lldb'] }) },
    { path: '.vscode/settings.json', contents: json({ 'files.exclude': { '.oxide': true }, 'search.exclude': { '.oxide': true } }) }
  ];
}
