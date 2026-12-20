// FROZEN ACCEPTANCE TEST - S04. Do not edit.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { detectSwipe, keyToDirection } from '../src/input.js';

test('S04 swipes map to directions', () => {
  assert.equal(detectSwipe({ x: 100, y: 100 }, { x: 200, y: 110 }, 30), 'right');
  assert.equal(detectSwipe({ x: 100, y: 100 }, { x: 10, y: 90 }, 30), 'left');
  assert.equal(detectSwipe({ x: 100, y: 100 }, { x: 105, y: 10 }, 30), 'up');
  assert.equal(detectSwipe({ x: 100, y: 100 }, { x: 95, y: 220 }, 30), 'down');
});

test('S04 short swipes are ignored', () => {
  assert.equal(detectSwipe({ x: 100, y: 100 }, { x: 110, y: 105 }, 30), null);
});

test('S04 keyboard keys map to directions', () => {
  assert.equal(keyToDirection('ArrowUp'), 'up');
  assert.equal(keyToDirection('s'), 'down');
  assert.equal(keyToDirection('a'), 'left');
  assert.equal(keyToDirection('ArrowRight'), 'right');
  assert.equal(keyToDirection('q'), null);
});
