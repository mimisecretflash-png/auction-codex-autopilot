// FROZEN ACCEPTANCE TEST - S05. Do not edit.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { speedForLevel, levelForScore, createObstacles, POWERUPS } from '../src/levels.js';
import { createGame, step } from '../src/engine.js';

test('S05 higher levels are faster (smaller tick ms) and stay positive', () => {
  assert.ok(speedForLevel(1) > speedForLevel(5));
  assert.ok(speedForLevel(5) > speedForLevel(10));
  assert.ok(speedForLevel(99) >= 40);
});

test('S05 level grows with score', () => {
  assert.equal(levelForScore(0), 1);
  assert.ok(levelForScore(500) > levelForScore(50));
});

test('S05 obstacles are deterministic, inside the board, and grow with level', () => {
  const a = createObstacles(3, 20, 20, 9), b = createObstacles(3, 20, 20, 9);
  assert.deepEqual(a, b);
  assert.ok(createObstacles(6, 20, 20, 9).length > createObstacles(1, 20, 20, 9).length);
  for (const o of a) assert.ok(o.x >= 0 && o.x < 20 && o.y >= 0 && o.y < 20);
});

test('S05 at least three power-ups are defined with ids', () => {
  assert.ok(Array.isArray(POWERUPS) && POWERUPS.length >= 3);
  for (const p of POWERUPS) assert.equal(typeof p.id, 'string');
});

test('S05 hitting an obstacle ends the game', () => {
  const g0 = createGame({ cols: 20, rows: 20, seed: 1 });
  const head = g0.snake[0];
  const d = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] }[g0.dir];
  const g = createGame({ cols: 20, rows: 20, seed: 1, obstacles: [{ x: head.x + d[0], y: head.y + d[1] }] });
  assert.equal(step(g).alive, false);
});
