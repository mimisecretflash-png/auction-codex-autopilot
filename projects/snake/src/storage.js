// 排行榜与存档：兼容 localStorage 的 getItem/setItem 接口。数据损坏时降级为空，不抛异常。
const LEADERBOARD_KEY = 'glowtail.leaderboard';
const SAVE_KEY = 'glowtail.save';
const MAX_ENTRIES = 10;

function readJson(storage, key) {
  try {
    const raw = storage.getItem(key);
    return raw == null ? null : JSON.parse(raw);
  } catch {
    return null;
  }
}

// 排行榜：按分数降序，只保留前 10 名。
export function getLeaderboard(storage) {
  const board = readJson(storage, LEADERBOARD_KEY);
  return Array.isArray(board) ? board : [];
}

export function addScore(storage, name, score) {
  const board = getLeaderboard(storage);
  board.push({ name: String(name), score: Number(score) });
  board.sort((a, b) => b.score - a.score);
  const top = board.slice(0, MAX_ENTRIES);
  storage.setItem(LEADERBOARD_KEY, JSON.stringify(top));
  return top;
}

export function saveGame(storage, state) {
  storage.setItem(SAVE_KEY, JSON.stringify(state));
}

// 没有存档或存档损坏时返回 null。
export function loadGame(storage) {
  return readJson(storage, SAVE_KEY);
}
