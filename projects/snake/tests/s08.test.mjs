// FROZEN ACCEPTANCE TEST - S08. Real headless browser (Edge or Chrome already on this PC). Do not edit.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { existsSync, mkdtempSync } from 'node:fs';
import { execFile } from 'node:child_process';
import { join, dirname, extname, normalize } from 'node:path';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css' };
const CANDIDATES = [process.env.BROWSER,
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe'].filter(Boolean);

function serve() {
  return new Promise(resolve => {
    const srv = createServer(async (req, res) => {
      const rel = normalize(decodeURIComponent(req.url.split('?')[0])).replace(/^([\\/])+/, '') || 'index.html';
      if (rel.includes('..')) { res.writeHead(403); return res.end(); }
      try { const body = await readFile(join(ROOT, rel)); res.writeHead(200, { 'content-type': TYPES[extname(rel)] || 'application/octet-stream' }); res.end(body); }
      catch { res.writeHead(404); res.end(); }
    });
    srv.listen(0, '127.0.0.1', () => resolve(srv));
  });
}

test('S08 headless browser renders the game and reaches the ready state', async () => {
  const browser = CANDIDATES.find(p => existsSync(p));
  assert.ok(browser, 'no Edge or Chrome found');
  const srv = await serve();
  const url = `http://127.0.0.1:${srv.address().port}/index.html`;
  const profile = mkdtempSync(join(tmpdir(), 'glowtail-'));
  try {
    const dom = await new Promise((resolve, reject) => execFile(browser,
      ['--headless=new', '--disable-gpu', '--no-first-run', `--user-data-dir=${profile}`, '--virtual-time-budget=5000', '--dump-dom', url],
      { timeout: 60000, maxBuffer: 8 * 1024 * 1024 }, (err, out) => (err && !out ? reject(err) : resolve(out))));
    assert.match(dom, /<body[^>]*data-ready="1"/, 'page never became ready');
    assert.match(dom, /<canvas[^>]*id="board"/);
    assert.match(dom, /id="score"[^>]*>\s*0\s*</, 'score starts at 0');
  } finally { srv.close(); }
});
