// FROZEN ACCEPTANCE TEST - S03. Do not edit.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const html = () => readFileSync(join(ROOT, 'index.html'), 'utf8');

test('S03 index.html has the required UI elements', () => {
  const h = html();
  assert.match(h, /<title>[^<]*Glowtail[^<]*<\/title>/);
  assert.match(h, /<canvas[^>]*id=["']board["']/);
  for (const id of ['score', 'best', 'start-btn', 'pause-btn', 'leaderboard']) {
    assert.match(h, new RegExp(`id=["']${id}["']`), `missing #${id}`);
  }
  assert.match(h, /<script[^>]*type=["']module["'][^>]*src=["'][^"']*src\/ui\.js["']/);
  assert.match(h, /styles\.css/);
  assert.match(h, /<meta[^>]*name=["']viewport["'][^>]*width=device-width/);
});

test('S03 styles define a dark theme', () => {
  assert.ok(existsSync(join(ROOT, 'styles.css')));
  const css = readFileSync(join(ROOT, 'styles.css'), 'utf8');
  assert.match(css, /--[a-z-]+\s*:/, 'uses CSS custom properties');
  assert.match(css, /background/);
});

test('S03 ui.js wires the engine and marks the page ready', () => {
  const js = readFileSync(join(ROOT, 'src', 'ui.js'), 'utf8');
  assert.match(js, /from\s+['"]\.\/engine\.js['"]/);
  assert.match(js, /dataset\.ready\s*=\s*['"]1['"]/);
  assert.doesNotMatch(js, /https?:\/\//, 'no network requests');
});
