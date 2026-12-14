import { Language } from './core.js';

export interface GeneratedFile {
  readonly path: string;
  readonly contents: string;
}

export function rustPackageName(projectName: string): string {
  return projectName.replaceAll('_', '-').toLowerCase();
}

export function pythonModuleName(projectName: string): string {
  return projectName
    .replace(/([A-Z]+)([A-Z][a-z])/g, '$1_$2')
    .replace(/([a-z0-9])([A-Z])/g, '$1_$2')
    .toLowerCase();
}

export function recommendedExtensions(language: Language): readonly string[] {
  if (language === 'python') return ['ms-python.python'];
  if (language === 'csharp') return ['ms-dotnettools.csdevkit'];
  if (language === 'c' || language === 'cpp') return ['ms-vscode.cpptools'];
  return ['rust-lang.rust-analyzer', 'vadimcn.vscode-lldb'];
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
            program: '${workspaceFolder}/run.py', cwd: '${workspaceFolder}',
            console: 'integratedTerminal', justMyCode: true,
            preLaunchTask: 'Oxide: Prepare Python'
          }]
        })
      },
      { path: '.vscode/extensions.json', contents: json({ recommendations: recommendedExtensions(language) }) },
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
      { path: '.vscode/extensions.json', contents: json({ recommendations: recommendedExtensions(language) }) },
      { path: '.vscode/settings.json', contents: json({ 'files.exclude': { '.oxide': true }, 'search.exclude': { '.oxide': true } }) }
    ];
  }

  if (language === 'c' || language === 'cpp') {
    return [
      {
        path: '.vscode/tasks.json',
        contents: json({
          version: '2.0.0',
          tasks: [
            {
              label: 'Oxide: Configure', type: 'process', command: 'cmake',
              args: ['-S', '.', '-B', 'build', '-DOxide_DIR=${workspaceFolder}/.oxide/sdk/cmake'],
              options: { cwd: '${workspaceFolder}' }, problemMatcher: []
            },
            {
              label: 'Oxide: Build', type: 'process', command: 'cmake',
              args: ['--build', 'build', '--config', 'Debug'],
              options: { cwd: '${workspaceFolder}' }, problemMatcher: '$msCompile',
              dependsOn: 'Oxide: Configure', dependsOrder: 'sequence',
              group: { kind: 'build', isDefault: true }
            }
          ]
        })
      },
      {
        path: '.vscode/launch.json',
        contents: json({
          version: '0.2.0',
          configurations: [{
            name: 'Run Oxide Game', type: 'cppvsdbg', request: 'launch',
            preLaunchTask: 'Oxide: Build',
            program: `\${workspaceFolder}/build/Debug/${projectName}.exe`,
            cwd: '${workspaceFolder}'
          }]
        })
      },
      { path: '.vscode/extensions.json', contents: json({ recommendations: recommendedExtensions(language) }) },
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
    { path: '.vscode/extensions.json', contents: json({ recommendations: recommendedExtensions(language) }) },
    { path: '.vscode/settings.json', contents: json({ 'files.exclude': { '.oxide': true }, 'search.exclude': { '.oxide': true } }) }
  ];
}
