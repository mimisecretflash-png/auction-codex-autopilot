// 音效：通过注入的 AudioContext 工厂播放简单方波提示音。无可用上下文（或工厂抛错）时静音降级。
// AudioContext 延迟到首次 play 时才创建，以满足浏览器“需用户手势后才能发声”的限制。

// 每个音效为 [频率 Hz, 时长 秒] 的序列。
const TONES = {
  eat: [[660, 0.06]],
  die: [[220, 0.25]],
  powerup: [[880, 0.05], [1320, 0.08]],
};

export function createAudio(ctxFactory) {
  let ctx = null;
  let unavailable = false;

  function context() {
    if (ctx || unavailable) return ctx;
    try {
      ctx = typeof ctxFactory === 'function' ? ctxFactory() : null;
    } catch {
      ctx = null;
    }
    if (!ctx) unavailable = true;
    return ctx;
  }

  return {
    play(name) {
      const seq = TONES[name];
      const c = seq && context();
      if (!c) return;
      try {
        let t = c.currentTime;
        for (const [freq, dur] of seq) {
          const osc = c.createOscillator();
          const gain = c.createGain();
          osc.type = 'square';
          osc.frequency.value = freq;
          gain.gain.value = 0.05;
          osc.connect(gain);
          gain.connect(c.destination);
          osc.start(t);
          osc.stop(t + dur);
          t += dur;
        }
      } catch {
        // 音频出错不影响游戏本身。
      }
    },
  };
}
