// 输入映射：触控滑动与键盘按键 → 方向。纯函数，无 DOM 依赖。

const KEY_DIRECTIONS = new Map([
  ['ArrowUp', 'up'],
  ['ArrowDown', 'down'],
  ['ArrowLeft', 'left'],
  ['ArrowRight', 'right'],
  ['w', 'up'],
  ['s', 'down'],
  ['a', 'left'],
  ['d', 'right'],
]);

/**
 * 根据起点与终点判断滑动方向。
 * 位移的最大分量不足 threshold 时视为无效滑动，返回 null。
 */
export function detectSwipe(start, end, threshold) {
  const dx = end.x - start.x;
  const dy = end.y - start.y;
  if (Math.max(Math.abs(dx), Math.abs(dy)) < threshold) return null;
  if (Math.abs(dx) >= Math.abs(dy)) return dx > 0 ? 'right' : 'left';
  return dy > 0 ? 'down' : 'up';
}

/** 将键盘按键映射为方向，未知按键返回 null。 */
export function keyToDirection(key) {
  return KEY_DIRECTIONS.get(key) ?? null;
}
