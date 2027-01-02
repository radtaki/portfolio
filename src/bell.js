/* kring kring, and the small sounds of the game. Nothing plays until someone has pressed something. */
let ctx, off = false;
const ready = () => {
  if (off) return null;
  ctx ||= new (window.AudioContext || window.webkitAudioContext)();
  ctx.resume();
  return ctx;
};
function tone(f, t, len, vol, type = "sine") {
  const o = ctx.createOscillator(), g = ctx.createGain();
  o.type = type;
  o.frequency.value = f;
  g.gain.setValueAtTime(vol, t);
  g.gain.exponentialRampToValueAtTime(0.0001, t + len);
  o.connect(g).connect(ctx.destination);
  o.start(t);
  o.stop(t + len + 0.02);
}
export function quiet(v) { off = v; }
export function bell() {
  try {
    if (!ready()) return;
    for (let k = 0; k < 10; k++) {
      const t = ctx.currentTime + (k < 5 ? k * 0.055 : 0.36 + (k - 5) * 0.055);
      [2350, 3870, 5920].forEach((f, i) => tone(f * (k % 2 ? 1.012 : 1), t, 0.38, 0.09 / (i + 1)));
    }
  } catch {}
}
/* a plucked string, one step higher for every flower in a row */
const SCALE = [0, 2, 4, 7, 9];
export function pluck(n) {
  try {
    if (!ctx || !ready()) return;
    const k = Math.min(n - 1, 14), f = 392 * 2 ** ((SCALE[k % 5] + 12 * Math.floor(k / 5)) / 12), t = ctx.currentTime;
    tone(f, t, 0.5, 0.07, "triangle");
    tone(f * 2, t, 0.22, 0.025);
  } catch {}
}
export function splash() {
  try {
    if (!ctx || !ready()) return;
    const n = ctx.sampleRate * 0.45, b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0), s = ctx.createBufferSource(), q = ctx.createBiquadFilter(), g = ctx.createGain();
    for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / n) ** 2.6;
    s.buffer = b;
    q.type = "bandpass"; q.frequency.value = 1300; q.Q.value = 0.6;
    g.gain.value = 0.22;
    s.connect(q).connect(g).connect(ctx.destination);
    s.start();
  } catch {}
}
export function found() {
  try {
    if (!ready()) return;
    [0, 4, 7, 12].forEach((k, i) => tone(523 * 2 ** (k / 12), ctx.currentTime + i * 0.09, 0.7, 0.07, "triangle"));
  } catch {}
}
export function tick() {
  try { if (ready()) tone(210, ctx.currentTime, 0.09, 0.08, "triangle"); } catch {}
}
