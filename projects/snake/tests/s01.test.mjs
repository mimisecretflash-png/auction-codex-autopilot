// FROZEN ACCEPTANCE TEST - S01. Do not edit.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync, statSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

test('S01 package.json is an ES module project with node --test', () => {
  const pkg = JSON.parse(readFileSync(join(ROOT, 'package.json'), 'utf8'));
  assert.equal(pkg.type, 'module');
  assert.match(pkg.scripts.test, /node --test/);
  assert.equal(Object.keys(pkg.dependencies || {}).length, 0, 'no runtime dependencies');
});

test('S01 src directory and architecture README exist', () => {
  assert.ok(existsSync(join(ROOT, 'src')) && statSync(join(ROOT, 'src')).isDirectory());
  const readme = readFileSync(join(ROOT, 'README.md'), 'utf8');
  assert.match(readme, /Glowtail/);
  assert.match(readme, /架构/);
});
