// FROZEN ACCEPTANCE TEST - S02. Do not edit.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createGame, step, changeDirection, createRng } from '../src/engine.js';

test('S02 seeded rng is deterministic', () => {
  const a = createRng(42), b = createRng(42);
  for (let i = 0; i < 5; i++) assert.equal(a(), b());
  const v = createRng(7)();
  assert.ok(v >= 0 && v < 1);
});

test('S02 new game has a snake, food inside the board and score 0', () => {
  const g = createGame({ cols: 20, rows: 20, seed: 1 });
  assert.ok(Array.isArray(g.snake) && g.snake.length >= 3);
  assert.equal(g.score, 0);
  assert.equal(g.alive, true);
  assert.ok(g.food.x >= 0 && g.food.x < 20 && g.food.y >= 0 && g.food.y < 20);
  assert.ok(!g.snake.some(p => p.x === g.food.x && p.y === g.food.y), 'food not on snake');
});

test('S02 step moves the head one cell and is pure', () => {
  const g = createGame({ cols: 20, rows: 20, seed: 1 });
  const before = JSON.stringify(g);
  const n = step(g);
  assert.equal(JSON.stringify(g), before, 'step must not mutate input');
  const dx = Math.abs(n.snake[0].x - g.snake[0].x) + Math.abs(n.snake[0].y - g.snake[0].y);
  assert.equal(dx, 1);
  assert.equal(n.snake.length, g.snake.length);
});

test('S02 reversing direction is ignored', () => {
  const g = createGame({ cols: 20, rows: 20, seed: 1 });
  const opposite = { up: 'down', down: 'up', left: 'right', right: 'left' }[g.dir];
  assert.equal(changeDirection(g, opposite).dir, g.dir);
});

test('S02 eating food grows the snake and adds score', () => {
  let g = createGame({ cols: 20, rows: 20, seed: 3 });
  const head = g.snake[0];
  const d = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] }[g.dir];
  g = { ...g, food: { x: head.x + d[0], y: head.y + d[1] } };
  const n = step(g);
  assert.equal(n.snake.length, g.snake.length + 1);
  assert.ok(n.score > 0);
});

test('S02 hitting the wall ends the game', () => {
  let g = createGame({ cols: 10, rows: 10, seed: 5 });
  for (let i = 0; i < 30 && g.alive; i++) g = step(g);
  assert.equal(g.alive, false);
});
