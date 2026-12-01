import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { languageById, languageDescriptions, validateProjectName } from '../core.js';
import { expectedArchiveDigest, safeArchivePath, selectSdkAssets } from '../sdk-core.js';
import * as path from 'node:path';

describe('project inputs', (): void => {
  it('supports the initial languages', (): void => {
    assert.deepEqual(languageDescriptions.map((item) => item.label), ['C#', 'Python', 'Rust']);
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
