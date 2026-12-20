// FROZEN ACCEPTANCE TEST - S07. Do not edit.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createAudio } from '../src/audio.js';
import { easeOutCubic } from '../src/anim.js';
import { createGame, step, changeDirection } from '../src/engine.js';

test('S07 audio degrades to silent when no AudioContext exists', () => {
  const a = createAudio(() => { throw new Error('no audio'); });
  assert.equal(typeof a.play, 'function');
  assert.doesNotThrow(() => a.play('eat'));
  const b = createAudio(undefined);
  assert.doesNotThrow(() => b.play('die'));
});

test('S07 easing curve is correct at the ends and monotonic', () => {
  assert.equal(easeOutCubic(0), 0);
  assert.equal(easeOutCubic(1), 1);
  let prev = -1;
  for (let t = 0; t <= 1; t += 0.1) { const v = easeOutCubic(t); assert.ok(v >= prev); prev = v; }
});

test('S07 engine runs 10000 steps within 1.5 seconds', () => {
  const dirs = ['up', 'right', 'down', 'left'];
  const start = performance.now();
  let g = createGame({ cols: 40, rows: 40, seed: 11 }), n = 0;
  for (let i = 0; i < 10000; i++) {
    if (!g.alive) g = createGame({ cols: 40, rows: 40, seed: i });
    if (i % 7 === 0) g = changeDirection(g, dirs[(i / 7) % 4 | 0]);
    g = step(g); n++;
  }
  const ms = performance.now() - start;
  assert.equal(n, 10000);
  assert.ok(ms < 1500, `took ${ms.toFixed(0)} ms`);
});
