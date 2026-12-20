// 难度、障碍物与道具配置：纯函数，障碍物位置由注入的种子决定。不访问 DOM、时间或存储。
import { createRng } from './engine.js';

const BASE_TICK_MS = 200;
const MIN_TICK_MS = 40;
const TICK_STEP_MS = 15;
const SCORE_PER_LEVEL = 50;

// 每级缩短步进间隔，下限 40ms。
export function speedForLevel(level) {
  const lv = Math.max(1, Math.floor(level));
  return Math.max(MIN_TICK_MS, BASE_TICK_MS - (lv - 1) * TICK_STEP_MS);
}

// 每 50 分升一级，从 1 开始。
export function levelForScore(score) {
  return 1 + Math.floor(Math.max(0, score) / SCORE_PER_LEVEL);
}

// 障碍物：前两级没有；之后每级 2 个。开局蛇身附近（中线两侧）留空，保证开局安全。
export function createObstacles(level, cols, rows, seed) {
  const count = Math.max(0, Math.floor(level) - 2) * 2;
  const cx = Math.floor(cols / 2);
  const cy = Math.floor(rows / 2);
  const rng = createRng(seed);
  const taken = new Set();
  const obstacles = [];
  for (let tries = 0; obstacles.length < count && tries < count * 50; tries++) {
    const x = Math.floor(rng() * cols);
    const y = Math.floor(rng() * rows);
    const key = y * cols + x;
    if (taken.has(key)) continue;
    if (Math.abs(y - cy) <= 1 && Math.abs(x - cx) <= 3) continue;
    taken.add(key);
    obstacles.push({ x, y });
  }
  return obstacles;
}

export const POWERUPS = [
  { id: 'slow', name: '慢速', description: '短时间内降低蛇的速度' },
  { id: 'ghost', name: '幽影', description: '短时间内可穿过障碍物' },
  { id: 'double', name: '双倍', description: '短时间内食物得分翻倍' },
];
