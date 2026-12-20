// FROZEN ACCEPTANCE TEST - S09. Do not edit.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

test('S09 README documents testing', () => {
  const readme = readFileSync(join(ROOT, 'README.md'), 'utf8');
  assert.match(readme, /#+\s*测试/);
  assert.match(readme, /npm test|node --test/);
});

test('S09 every module imports cleanly', async () => {
  for (const f of ['engine.js', 'input.js', 'levels.js', 'storage.js', 'audio.js', 'anim.js']) {
    const m = await import(pathToFileURL(join(ROOT, 'src', f)).href);
    assert.ok(Object.keys(m).length > 0, `${f} exports nothing`);
  }
  assert.equal(readdirSync(join(ROOT, 'tests')).filter(n => /^s\d\d\.test\.mjs$/.test(n)).length, 10);
});
