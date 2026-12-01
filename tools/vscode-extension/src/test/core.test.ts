import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { languageById, languageDescriptions, validateProjectName } from '../core.js';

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
