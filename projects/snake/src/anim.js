// 动画缓动函数：输入进度 t（会被限制在 [0,1]），返回缓出的进度值，t=0 得 0，t=1 得 1。
export function easeOutCubic(t) {
  const x = Math.min(1, Math.max(0, t));
  return 1 - (1 - x) ** 3;
}
