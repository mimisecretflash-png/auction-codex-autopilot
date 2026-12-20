// 界面层：唯一接触 DOM 的模块。读取引擎状态并绘制画布，绑定按钮与键盘事件。
import { createGame, step, changeDirection } from './engine.js';

const COLS = 20;
const ROWS = 20;
const CELL = 20;
const TICK_MS = 110;
const KEYS = {
  ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right',
  w: 'up', s: 'down', a: 'left', d: 'right',
  W: 'up', S: 'down', A: 'left', D: 'right',
};
const OPPOSITE = { up: 'down', down: 'up', left: 'right', right: 'left' };
const RECORD_LIMIT = 5;

const $ = id => document.getElementById(id);
const canvas = $('board');
const ctx = canvas.getContext('2d');
const scoreEl = $('score');
const bestEl = $('best');
const startBtn = $('start-btn');
const pauseBtn = $('pause-btn');
const statusEl = $('status');
const leaderboardEl = $('leaderboard');

let game = createGame({ cols: COLS, rows: ROWS, seed: Date.now() });
let timer = null;
let running = false;
let paused = false;
let pendingDir = null;
let best = 0;
const records = [];

function render() {
  const w = canvas.width;
  const h = canvas.height;
  ctx.fillStyle = '#070b1a';
  ctx.fillRect(0, 0, w, h);

  ctx.strokeStyle = 'rgba(94, 234, 212, 0.06)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  for (let i = 1; i < COLS; i++) {
    ctx.moveTo(i * CELL + 0.5, 0);
    ctx.lineTo(i * CELL + 0.5, h);
  }
  for (let j = 1; j < ROWS; j++) {
    ctx.moveTo(0, j * CELL + 0.5);
    ctx.lineTo(w, j * CELL + 0.5);
  }
  ctx.stroke();

  if (game.food) {
    ctx.save();
    ctx.shadowColor = '#ff5c8a';
    ctx.shadowBlur = 16;
    ctx.fillStyle = '#ff5c8a';
    ctx.beginPath();
    ctx.arc(game.food.x * CELL + CELL / 2, game.food.y * CELL + CELL / 2, CELL * 0.32, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  const last = Math.max(1, game.snake.length - 1);
  game.snake.forEach((p, i) => {
    const t = i / last;
    ctx.save();
    ctx.shadowColor = '#5eead4';
    ctx.shadowBlur = i === 0 ? 14 : 8;
    ctx.fillStyle = i === 0 ? '#d9fff7' : `hsl(${170 - 40 * t}, 90%, ${60 - 20 * t}%)`;
    ctx.fillRect(p.x * CELL + 2, p.y * CELL + 2, CELL - 4, CELL - 4);
    ctx.restore();
  });

  if (!running || !game.alive) {
    ctx.fillStyle = 'rgba(5, 7, 15, 0.6)';
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#e6fbf7';
    ctx.textAlign = 'center';
    ctx.font = '600 22px "Microsoft YaHei", sans-serif';
    ctx.fillText(game.alive ? '点击「开始」开始游戏' : '游戏结束', w / 2, h / 2);
  }
}

function updateScores() {
  scoreEl.textContent = String(game.score);
  if (game.score > best) best = game.score;
  bestEl.textContent = String(best);
}

function renderLeaderboard() {
  leaderboardEl.replaceChildren();
  if (records.length === 0) {
    const li = document.createElement('li');
    li.className = 'empty';
    li.textContent = '暂无记录';
    leaderboardEl.append(li);
    return;
  }
  records.forEach((s, i) => {
    const li = document.createElement('li');
    li.textContent = `${i + 1}. ${s} 分`;
    leaderboardEl.append(li);
  });
}

function tick() {
  if (pendingDir) {
    game = changeDirection(game, pendingDir);
    pendingDir = null;
  }
  game = step(game);
  if (!game.alive) {
    finish();
    return;
  }
  updateScores();
  render();
}

function finish() {
  clearInterval(timer);
  timer = null;
  running = false;
  paused = false;
  records.push(game.score);
  records.sort((a, b) => b - a);
  records.splice(RECORD_LIMIT);
  renderLeaderboard();
  pauseBtn.disabled = true;
  pauseBtn.textContent = '暂停';
  startBtn.textContent = '再来一局';
  statusEl.textContent = `游戏结束，本局 ${game.score} 分`;
  updateScores();
  render();
}

function start() {
  clearInterval(timer);
  game = createGame({ cols: COLS, rows: ROWS, seed: Date.now() });
  pendingDir = null;
  running = true;
  paused = false;
  pauseBtn.disabled = false;
  pauseBtn.textContent = '暂停';
  startBtn.textContent = '重新开始';
  statusEl.textContent = '进行中';
  updateScores();
  render();
  timer = setInterval(tick, TICK_MS);
}

function togglePause() {
  if (!running) return;
  paused = !paused;
  if (paused) {
    clearInterval(timer);
    timer = null;
    pauseBtn.textContent = '继续';
    statusEl.textContent = '已暂停';
  } else {
    timer = setInterval(tick, TICK_MS);
    pauseBtn.textContent = '暂停';
    statusEl.textContent = '进行中';
  }
}

document.addEventListener('keydown', e => {
  if (e.key === ' ' && e.target.tagName !== 'BUTTON') {
    e.preventDefault();
    togglePause();
    return;
  }
  const dir = KEYS[e.key];
  if (!dir) return;
  e.preventDefault();
  // 每个 tick 只接受一次转向，且不接受与当前方向相反的指令。
  if (!running || paused || dir === OPPOSITE[game.dir]) return;
  pendingDir = dir;
});

startBtn.addEventListener('click', start);
pauseBtn.addEventListener('click', togglePause);

updateScores();
renderLeaderboard();
render();
document.body.dataset.ready = "1";
