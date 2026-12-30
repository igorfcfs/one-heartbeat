// Valve closure sounds, ported from thump()/lub()/dub() in one-heartbeat/src/audio.py
let ctx, bufs = {};
function thump(f, dur, dec, click, seed) {
  const SR = ctx.sampleRate, k = Math.floor(dur * SR), b = ctx.createBuffer(1, k, SR), d = b.getChannelData(0); let p = 0, s = seed * 7919 + 1; const w = 2 * Math.PI * 420 / SR, al = Math.sin(w) / Math.SQRT2, c = Math.cos(w), a0 = 1 + al, B = (1 - c) / 2 / a0; let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < k; i++) { const u = i / SR; p += 2 * Math.PI * f * (1 + .55 * Math.exp(-u * 38)) / SR; const n = Math.sqrt(-2 * Math.log(rnd())) * Math.cos(6.28318 * rnd()), y = B * (n + 2 * x1 + x2) + 2 * c / a0 * y1 - (1 - al) / a0 * y2; x2 = x1; x1 = n; y2 = y1; y1 = y;
    let v = Math.sin(p) * Math.exp(-u * dec) + .5 * Math.sin(p * 1.93 + .6) * Math.exp(-u * dec * 1.7) + .32 * Math.sin(p * 3.1) * Math.exp(-u * dec * 2.6) + click * y * 3 * Math.exp(-u * dec * 2.2); v *= Math.min(1, u / .004); d[i] = Math.tanh(v * 1.3) * Math.min(1, (dur - u) / .03); }
  return b;
}
const LAY = { lub: (s) => [[0, 46 / s ** .35, .55 * s ** .5, 11 / s ** .6, .30, 1, .95, 0], [.022 * s, 63 / s ** .35, .4, 15 / s ** .5, .2, 2, .5, .12]], dub: (s) => [[0, 66 / s ** .35, .34 * s ** .5, 19 / s ** .6, .42, 3, .75, 0], [.030 * s, 84 / s ** .35, .26, 25 / s ** .5, .3, 4, .34, -.12]] };
export function enable(on) { if (on) { ctx = ctx || new AudioContext(); ctx.resume(); } else ctx && ctx.suspend(); }
export function hit(name, slow, gain = .7) { if (!ctx || ctx.state !== 'running') return; LAY[name](slow).forEach(([at, f, dur, dec, cl, seed, g, pan], i) => { const key = name + slow + i, b = bufs[key] || (bufs[key] = thump(f, dur, dec, cl, seed)), n = new AudioBufferSourceNode(ctx, { buffer: b }), G = new GainNode(ctx, { gain: g * gain }), P = new StereoPannerNode(ctx, { pan }); n.connect(G).connect(P).connect(ctx.destination); n.start(ctx.currentTime + at); }); }
