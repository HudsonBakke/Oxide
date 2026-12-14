import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { languageById, languageDescriptions, validateProjectName } from '../core.js';
import { expectedArchiveDigest, safeArchivePath, selectSdkAssets } from '../sdk-core.js';
import { editorFiles, pythonModuleName, recommendedExtensions, rustPackageName } from '../project-files.js';
import { firstVersion, toolchainRequirement } from '../toolchain.js';
import * as path from 'node:path';

describe('project inputs', (): void => {
  it('supports the initial languages', (): void => {
    assert.deepEqual(languageDescriptions.map((item) => item.label), ['C#', 'C++', 'C', 'Python', 'Rust']);
  });
  it('looks up language metadata', (): void => {
    assert.equal(languageById('python')?.starterDirectory, 'python');
    assert.equal(languageById('missing'), undefined);
  });
  it('validates portable project names', (): void => {
    assert.equal(validateProjectName('MyGame'), undefined);
    assert.equal(validateProjectName('game_2'), undefined);
    assert.notEqual(validateProjectName('../game'), undefined);
    assert.notEqual(validateProjectName('2game'), undefined);
  });
});

describe('SDK packages', (): void => {
  const archive = { name: 'oxide-sdk-0.1.0-windows-x64.zip', browser_download_url: 'https://example/archive' };
  it('selects the SDK and manifest assets', (): void => {
    const selected = selectSdkAssets({ tag_name: 'sdk-development', assets: [archive,
      { name: 'manifest.json', browser_download_url: 'https://example/manifest' }] });
    assert.equal(selected.archive, archive);
  });
  it('reads a validated archive checksum', (): void => {
    const digest = 'a'.repeat(64);
    assert.equal(expectedArchiveDigest({ version: '0.1.0', artifacts: { [archive.name]: digest } }, archive.name), digest);
  });
  it('rejects archive path traversal', (): void => {
    const root = path.resolve('cache');
    assert.equal(safeArchivePath(root, 'sdk/file.txt'), path.join(root, 'sdk/file.txt'));
    assert.throws(() => safeArchivePath(root, '../outside.txt'));
    assert.throws(() => safeArchivePath(root, 'C:/outside.txt'));
  });
});

describe('generated editor projects', (): void => {
  it('normalizes Rust package names', (): void => {
    assert.equal(rustPackageName('My_Oxide_Game'), 'my-oxide-game');
  });
  it('normalizes Python module names', (): void => {
    assert.equal(pythonModuleName('MyOxideGame'), 'my_oxide_game');
    assert.equal(pythonModuleName('My_Oxide_Game'), 'my_oxide_game');
  });
  it('generates an F5 configuration for every language', (): void => {
    for (const language of ['python', 'csharp', 'cpp', 'c', 'rust'] as const) {
      const files = editorFiles(language, 'MyGame');
      const launch = files.find((file) => file.path === '.vscode/launch.json');
      assert.ok(launch?.contents.includes('Run Oxide Game'));
      assert.ok(files.some((file) => file.path === '.vscode/tasks.json'));
      assert.ok(files.some((file) => file.path === '.vscode/extensions.json'));
      for (const file of files) assert.doesNotThrow(() => JSON.parse(file.contents));
    }
  });
  it('generates project-specific managed and native outputs', (): void => {
    assert.ok(editorFiles('csharp', 'MyGame')[1].contents.includes('MyGame.dll'));
    assert.ok(editorFiles('c', 'MyGame')[1].contents.includes('MyGame.exe'));
    assert.ok(editorFiles('cpp', 'MyGame')[1].contents.includes('MyGame.exe'));
    assert.ok(editorFiles('rust', 'My_Game')[1].contents.includes('my-game.exe'));
  });
  it('keeps Python preparation behind the generated editor configuration', (): void => {
    const files = editorFiles('python', 'MyGame');
    const tasks = files.find((file) => file.path === '.vscode/tasks.json')?.contents ?? '';
    const settings = files.find((file) => file.path === '.vscode/settings.json')?.contents ?? '';
    assert.ok(tasks.includes('.oxide/prepare.py'));
    assert.ok(!tasks.includes('"run.py"'));
    assert.ok(editorFiles('python', 'MyGame')[1].contents.includes('/run.py'));
    assert.equal(JSON.parse(settings)['files.exclude']['.oxide'], true);
  });
  it('requires CodeLLDB for Rust F5 support', (): void => {
    assert.deepEqual(recommendedExtensions('rust'), ['rust-lang.rust-analyzer', 'vadimcn.vscode-lldb']);
  });
  it('requires the Microsoft C debugger for C F5 support', (): void => {
    assert.deepEqual(recommendedExtensions('c'), ['ms-vscode.cpptools']);
  });
  it('requires the Microsoft C++ debugger for C++ F5 support', (): void => {
    assert.deepEqual(recommendedExtensions('cpp'), ['ms-vscode.cpptools']);
  });
});

describe('toolchain detection', (): void => {
  it('parses common version output', (): void => {
    assert.deepEqual(firstVersion('Python 3.11.9 64'), [3, 11, 9]);
    assert.deepEqual(firstVersion('10.0.100'), [10, 0, 100]);
  });
  it('selects the language-native command', (): void => {
    assert.equal(toolchainRequirement('python').command, 'python');
    assert.equal(toolchainRequirement('csharp').command, 'dotnet');
    assert.equal(toolchainRequirement('c').command, 'cmake');
    assert.equal(toolchainRequirement('cpp').command, 'cmake');
    assert.equal(toolchainRequirement('rust').command, 'cargo');
  });
});
