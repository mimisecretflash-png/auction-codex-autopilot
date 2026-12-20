// 核心游戏引擎：纯函数，随机数可注入种子。不访问 DOM、时间或存储。

const DIRS = {
  up: { x: 0, y: -1 },
  down: { x: 0, y: 1 },
  left: { x: -1, y: 0 },
  right: { x: 1, y: 0 },
};
const OPPOSITE = { up: 'down', down: 'up', left: 'right', right: 'left' };

// mulberry32：内部状态为一个 32 位整数，每次抽取返回 [值 in [0,1), 新状态]。
function draw(state) {
  const s = (state + 0x6d2b79f5) | 0;
  let t = Math.imul(s ^ (s >>> 15), 1 | s);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return [((t ^ (t >>> 14)) >>> 0) / 4294967296, s];
}

export function createRng(seed) {
  let state = Number(seed) | 0;
  return () => {
    const [value, next] = draw(state);
    state = next;
    return value;
  };
}

function placeFood(blocked, cols, rows, rng) {
  const occupied = new Set(blocked.map(p => p.y * cols + p.x));
  const free = [];
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      if (!occupied.has(y * cols + x)) free.push({ x, y });
    }
  }
  if (free.length === 0) return null;
  return free[Math.floor(rng.next() * free.length)];
}

// rng 以可变闭包的形式在一次 step/createGame 内部使用，状态以 state.rng 整数保存，保证纯性。
function rngFrom(state) {
  let s = state;
  return {
    next() {
      const [value, n] = draw(s);
      s = n;
      return value;
    },
    get state() {
      return s;
    },
  };
}

export function createGame({ cols = 20, rows = 20, seed = 1, obstacles = [] } = {}) {
  const cx = Math.floor(cols / 2);
  const cy = Math.floor(rows / 2);
  const snake = [
    { x: cx, y: cy },
    { x: cx - 1, y: cy },
    { x: cx - 2, y: cy },
  ];
  const rng = rngFrom(Number(seed) | 0);
  const food = placeFood([...snake, ...obstacles], cols, rows, rng);
  return {
    cols,
    rows,
    snake,
    obstacles,
    dir: 'right',
    food,
    score: 0,
    alive: true,
    rng: rng.state,
  };
}

export function changeDirection(state, dir) {
  if (!DIRS[dir] || dir === OPPOSITE[state.dir]) return { ...state };
  return { ...state, dir };
}

export function step(state) {
  if (!state.alive) return { ...state };

  const d = DIRS[state.dir];
  const head = { x: state.snake[0].x + d.x, y: state.snake[0].y + d.y };
  const ate = !!state.food && head.x === state.food.x && head.y === state.food.y;

  const outOfBounds = head.x < 0 || head.y < 0 || head.x >= state.cols || head.y >= state.rows;
  // 未进食时尾巴会同步移开，因此尾格不算碰撞。
  const body = ate ? state.snake : state.snake.slice(0, -1);
  const hitSelf = body.some(p => p.x === head.x && p.y === head.y);
  const hitObstacle = (state.obstacles || []).some(p => p.x === head.x && p.y === head.y);
  if (outOfBounds || hitSelf || hitObstacle) {
    return { ...state, alive: false };
  }

  const snake = [head, ...body];
  if (!ate) {
    return { ...state, snake };
  }

  const rng = rngFrom(state.rng);
  const food = placeFood([...snake, ...(state.obstacles || [])], state.cols, state.rows, rng);
  return { ...state, snake, food, score: state.score + 1, rng: rng.state };
}
