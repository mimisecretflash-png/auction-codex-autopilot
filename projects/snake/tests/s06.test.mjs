// FROZEN ACCEPTANCE TEST - S06. Do not edit.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { addScore, getLeaderboard, saveGame, loadGame } from '../src/storage.js';

function memoryStorage() {
  const m = new Map();
  return { getItem: k => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: k => m.delete(k) };
}

test('S06 leaderboard keeps the top 10 sorted by score', () => {
  const s = memoryStorage();
  for (let i = 1; i <= 15; i++) addScore(s, 'p' + i, i * 10);
  const board = getLeaderboard(s);
  assert.equal(board.length, 10);
  assert.equal(board[0].score, 150);
  assert.equal(board[9].score, 60);
  for (let i = 1; i < board.length; i++) assert.ok(board[i - 1].score >= board[i].score);
});

test('S06 empty or corrupt storage gives an empty leaderboard', () => {
  assert.deepEqual(getLeaderboard(memoryStorage()), []);
  const s = memoryStorage();
  for (const k of ['glowtail.leaderboard', 'leaderboard']) s.setItem(k, '{broken');
  assert.deepEqual(getLeaderboard(s), []);
});

test('S06 game state round-trips through save and load', () => {
  const s = memoryStorage();
  const state = { snake: [{ x: 1, y: 2 }], dir: 'up', food: { x: 3, y: 4 }, score: 70, alive: true };
  saveGame(s, state);
  assert.deepEqual(loadGame(s), state);
  assert.equal(loadGame(memoryStorage()), null);
});
