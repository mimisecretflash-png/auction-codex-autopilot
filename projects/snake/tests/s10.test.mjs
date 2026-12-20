// FROZEN ACCEPTANCE TEST - S10. Do not edit.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

test('S10 package script builds a zip with the game files', () => {
  execFileSync(process.execPath, [join(ROOT, 'scripts', 'package.mjs')], { cwd: ROOT, stdio: 'pipe' });
  const zip = join(ROOT, 'dist', 'glowtail.zip');
  assert.ok(existsSync(zip));
  const buf = readFileSync(zip);
  assert.equal(buf.readUInt32LE(0), 0x04034b50, 'not a zip file');
  const text = buf.toString('latin1');
  for (const name of ['index.html', 'styles.css', 'src/engine.js']) assert.ok(text.includes(name), `zip lacks ${name}`);
});

test('S10 release notes give version and how to run', () => {
  const notes = readFileSync(join(ROOT, 'dist', 'RELEASE.md'), 'utf8');
  assert.match(notes, /\d+\.\d+\.\d+/);
  assert.match(notes, /index\.html/);
});
