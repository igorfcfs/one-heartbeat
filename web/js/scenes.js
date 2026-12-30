// The five scenes of film.py: same meshes, lights, cameras and timing. Positions in cm (capillary: 10 micrometres).
import { vec } from './engine.js';
const { sub, cross, len, norm } = vec;
export const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export const sm = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
export const mod = (a, n) => ((a % n) + n) % n;
export const sysk = (x) => { x = mod(x, 1); return sm(.20, .36, x) * (1 - sm(.58, .74, x)); };
export const atk = (x) => { x = mod(x, 1); return sm(.02, .10, x) * (1 - sm(.14, .24, x)); };
const lerp = (a, b, t) => a.map((q, i) => q * (1 - t) + b[i] * t);
export const interp = (x, X, Y) => { if (x <= X[0]) return Y[0]; for (let i = 1; i < X.length; i++) if (x <= X[i]) return Y[i - 1] + (Y[i] - Y[i - 1]) * (x - X[i - 1]) / (X[i] - X[i - 1]); return Y[Y.length - 1]; };
const ease = (t, T) => .5 - .5 * Math.cos(Math.PI * clamp(t / T, 0, 1));
const rad = Math.PI / 180, O = [0, 0, 0];

const TYPES = { float32: Float32Array, uint32: Uint32Array, uint16: Uint16Array };
export async function load(name, onp) {
  const man = await (await fetch(`data/${name}.json`)).json(), r = await fetch(`data/${name}.bin`); if (!r.ok) throw new Error(name);
  const total = +r.headers.get('content-length') || 0; let buf;
  if (total && r.body) { const out = new Uint8Array(total), rd = r.body.getReader(); let o = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; out.set(value, o); o += value.length; onp && onp(o / total); } buf = out.buffer; } else buf = await r.arrayBuffer();
  const a = {}; for (const [k, m] of Object.entries(man.arrays)) a[k] = new TYPES[m.type](buf, m.off, m.shape.reduce((p, q) => p * q, 1)); return { man, a };
}
const stat = (E, d, k, o = {}) => E.mesh({ v: d.a[k + '.v'], n: d.a[k + '.n'], c: d.a[k + '.c'], q: d.a[k + '.q'], t: d.a[k + '.t'], aux: d.a[k + '.aux'], mat: d.man.meshes[k].mat, ...o });
function normals(v, t, out) {
  out = out && out.length === v.length ? out.fill(0) : new Float32Array(v.length);
  for (let i = 0; i < t.length; i += 3) { const a = 3 * t[i], b = 3 * t[i + 1], c = 3 * t[i + 2], x1 = v[b] - v[a], y1 = v[b + 1] - v[a + 1], z1 = v[b + 2] - v[a + 2], x2 = v[c] - v[a], y2 = v[c + 1] - v[a + 1], z2 = v[c + 2] - v[a + 2], x = y1 * z2 - z1 * y2, y = z1 * x2 - x1 * z2, z = x1 * y2 - y1 * x2; for (const k of [a, b, c]) { out[k] += x; out[k + 1] += y; out[k + 2] += z; } }
  for (let i = 0; i < out.length; i += 3) { const l = 1 / (Math.hypot(out[i], out[i + 1], out[i + 2]) + 1e-12); out[i] *= l; out[i + 1] *= l; out[i + 2] *= l; } return out;
}
const fill4 = (n, r, g, b, a) => { const o = new Float32Array(4 * n); for (let i = 0; i < n; i++) { o[4 * i] = r; o[4 * i + 1] = g; o[4 * i + 2] = b; o[4 * i + 3] = a; } return o; };
const withA = (v, A) => { const n = v.length / 3, o = new Float32Array(4 * n); for (let i = 0; i < n; i++) { o[4 * i] = v[3 * i]; o[4 * i + 1] = v[3 * i + 1]; o[4 * i + 2] = v[3 * i + 2]; o[4 * i + 3] = A ? A[i] : 1; } return o; };
// valve.tubes for a flat list of centre points Q, radii R, strand lengths
class Tubes {
  constructor(E, lens, sides, color, mat, alpha) {
    this.lens = lens; this.s = sides; const N = lens.reduce((a, b) => a + b, 0), t = []; let off = 0; this.v = new Float32Array(N * sides * 3); this.a = alpha;
    for (const n of lens) { for (let i = 0; i < n - 1; i++) for (let j = 0; j < sides; j++) { const k = (j + 1) % sides, w = off + i * sides + j, x = off + i * sides + k, y = off + (i + 1) * sides + k, z = off + (i + 1) * sides + j; t.push(w, x, y, w, y, z); } off += n * sides; }
    this.t = new Uint32Array(t); this.n = new Float32Array(this.v.length); this.m = E.mesh({ v: this.v, n: this.n, c: fill4(N * sides, ...color, 1), q: withA(this.v, alpha), t: this.t, mat, dynamic: true }); this.E = E;
  }
  set(Q, R) {
    const { s, v } = this; let o = 0, b = 0; for (const n of this.lens) {
      for (let i = 0; i < n; i++) {
        const p = 3 * (b + Math.max(i - 1, 0)), q = 3 * (b + Math.min(i + 1, n - 1)), h = i > 0 && i < n - 1 ? .5 : 1; let dx = (Q[q] - Q[p]) * h, dy = (Q[q + 1] - Q[p + 1]) * h, dz = (Q[q + 2] - Q[p + 2]) * h, l = 1 / (Math.hypot(dx, dy, dz) + 1e-9); dx *= l; dy *= l; dz *= l;
        let ax = dy * .17 - dz * .93, ay = dz * .31 - dx * .17, az = dx * .93 - dy * .31; l = 1 / (Math.hypot(ax, ay, az) + 1e-9); ax *= l; ay *= l; az *= l; const bx = dy * az - dz * ay, by = dz * ax - dx * az, bz = dx * ay - dy * ax, r = R[b + i], c = 3 * (b + i);
        for (let j = 0; j < s; j++) { const C = Math.cos(j * 2 * Math.PI / s) * r, S = Math.sin(j * 2 * Math.PI / s) * r; v[o++] = Q[c] + C * ax + S * bx; v[o++] = Q[c + 1] + C * ay + S * by; v[o++] = Q[c + 2] + C * az + S * bz; }
      } b += n;
    } normals(v, this.t, this.n); this.E.update(this.m, { v, n: this.n, q: withA(v, this.a) }); return this.m;
  }
}
const SV = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], ST = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]];
class Specks {
  constructor(E, color, n = 420) { this.E = E; const N = n * 6; this.v = new Float32Array(N * 3); const nn = new Float32Array(N * 3), t = new Uint32Array(n * 24); for (let i = 0; i < n; i++) { SV.forEach((s, j) => nn.set(s, (i * 6 + j) * 3)); ST.forEach((f, j) => f.forEach((q, k) => { t[i * 24 + j * 3 + k] = i * 6 + q; })); } this.t = t; this.m = E.mesh({ v: this.v, n: nn, c: fill4(N, ...color, 1), q: withA(this.v), t, mat: 7, dynamic: true }); }
  set(C, r, cam, far) { let k = 0; for (let i = 0; i < C.length; i++) { const p = C[i]; if (!p || Math.hypot(p[0] - cam[0], p[1] - cam[1], p[2] - cam[2]) <= far) continue; for (const s of SV) { this.v[k++] = p[0] + r[i] * s[0]; this.v[k++] = p[1] + r[i] * s[1]; this.v[k++] = p[2] + r[i] * s[2]; } } this.E.update(this.m, { v: this.v, q: withA(this.v) }); this.m.count = k / 18 * 24; return this.m; }
}
const HL = [[[7, 9, 9], [1, .93, .86], 215, 1.5], [[-10, 5, 2], [.62, .78, 1], 130, 1.2], [[8, -7, 3], [1, .55, .40], 260, 1.], [[-3, 8, -9], [1, .7, .6], 36, 1.5]];

// scenes.Heart.beat on the CPU, for labels and the small valves of the section
export function beat(v, k, a, B, ax) {
  const d = sub(v, B), l = d[0] * ax[0] + d[1] * ax[1] + d[2] * ax[2], w = sm(-.6, 1.6, l), sh = clamp(l, 0, 9) * .055 * k; let o = v.map((q, i) => q + (B[i] + l * ax[i] - q) * w * .115 * k - ax[i] * sh);
  const wa = (1 - sm(-1.2, .6, l)) * sm(5.2, 2.6, v[2]) * .045 * a, c = [-.8, -.9, 1.7]; o = o.map((q, i) => q + (c[i] - q) * wa); o[2] -= .22 * k * sm(-.2, -2., l) * sm(-6., -2., l); return o;
}
export const mirror = (p) => [-p[0], p[1], p[2]];

class Ext {
  static files = ['ext']; T = 6.5; ns = 7; period = 1.55; zoom = [9, 34]; pitch = 1.35;
  constructor(E, d) { this.d = d.ext; this.m = stat(E, this.d, 'ext', { mode: 1 }); this.ax = this.d.man.ax; this.B = this.d.man.B; }
  phase(t) { return .90 + t / 1.55; }
  camera(t) { const e = ease(t, this.T * 1.1), az = rad * (-24 + 34 * e), d = 23.5 - 1.6 * e, bx = -4.6 * Math.cos(az), by = 4.6 * Math.sin(az); return { cam: [d * Math.sin(az) + bx, d * Math.cos(az) + by, 2.6 - .6 * e], to: [bx, -.6 + by, 1.25], pivot: [0, 0, 1.0], hfov: 64, lens: .10, focus: (c) => d - 1.2 }; }
  home() { return { cam: [-3.2, 23, 2.6], to: [0, 0, 1.1] }; }
  focusFree(D) { return D - 1.2; }
  frame(x) { return { meshes: [this.m], k: sysk(x), a: atk(x), ax: this.ax, B: this.B, lights: HL, amb: [.13, .10, .11], env: .65, fog: O, shadow: [[0, [O, 62]], [1, [O, 75]], [2, [O, 75]]], exp: 1.05 }; }
}
class Cut {
  static files = ['cut']; T = 10.8; ns = 8; period = 1.55; zoom = [6, 34]; pitch = 1.35;
  constructor(E, d) {
    this.d = d.cut; const M = this.d.man; this.ax = M.ax; this.B = M.B; this.pn = M.pn; this.p0 = M.p0; this.fl = M.fl; this.E = E; this.cut = stat(E, this.d, 'cut', { mode: 1 }); this.cap = stat(E, this.d, 'cap', { mode: 1, fixN: true });
    const nt = 72, ns = 16, t = []; for (let i = 0; i < nt - 1; i++) for (let j = 0; j < ns - 1; j++) { const A = i * ns + j; t.push([A, A + ns, A + ns + 1]); } for (let i = 0; i < nt - 1; i++) for (let j = 0; j < ns - 1; j++) { const A = i * ns + j; t.push([A, A + ns + 1, A + 1]); } this.ft = t;
    const N = 2 * nt * ns; this.leaf = E.mesh({ v: new Float32Array(N * 3), n: new Float32Array(N * 3), c: fill4(N, .60, .44, .34, 1), q: new Float32Array(N * 4), t: new Uint32Array(3), mat: 4, dynamic: true }); this.tb = new Map();
  }
  phase(t) { return .90 + t / 1.55; }
  camera(t) { const e = ease(t, this.T * 1.05), az = rad * (-16 + 20 * e), d = 22.8 - 1.0 * e, bx = -3 * Math.cos(az), by = 3 * Math.sin(az); return { cam: [d * Math.sin(az) + bx, d * Math.cos(az) + by, 5.6 - .8 * e], to: [bx, -.5 + by, .35], pivot: [0, 0, .5], hfov: 58, lens: .06, focus: () => d - .8 }; }
  home() { return { cam: [-2.6, 21.4, 5.4], to: [0, -.2, .8] }; }
  focusFree(D) { return D - .8; }
  valves(op, k, a) {
    const nt = 72, ns = 16, V = [], tri = [], Q = [], R = [], lens = [], st = [.034, .024, .020, .018, .017, .017, .024], side = (p) => (p[0] - this.p0[0]) * this.pn[0] + (p[1] - this.p0[1]) * this.pn[1] + (p[2] - this.p0[2]) * this.pn[2];
    this.fl.forEach((f, fi) => {
      const P = [], base = fi * nt * ns; for (let i = 0; i < nt; i++) for (let j = 0; j < ns; j++) { const T = 2 * Math.PI * i / (nt - 1), q = j / (ns - 1), ln = 1.55 * (1 + .22 * Math.cos(2 * T) + .05 * Math.cos(9 * T)), an = rad * (20 + 58 * op), r0 = f.R - ln * q * Math.cos(an), mn = .10 + .26 * Math.abs(Math.sin(T)), r = Math.max(r0, mn) + .05 * Math.sin(9 * T) * q * q, dz = ln * q * Math.sin(an) - .25 * Math.sin(Math.PI * q) * (1 - op) + clamp(mn - r0, 0, .55) * .9; P.push(beat(f.c.map((c, m) => c + r * (Math.cos(T) * f.u[m] + Math.sin(T) * f.w[m]) + dz * f.d[m]), k, a, this.B, this.ax)); }
      const ok = P.map((p) => side(p) < .03); for (const t of this.ft) if (ok[t[0]] && ok[t[1]] && ok[t[2]]) tri.push(t[0] + base, t[1] + base, t[2] + base); V.push(...P); const hd = f.hd.map((h) => beat(h, k, a, this.B, this.ax));
      for (let i = 0; i < nt - 1; i += 3) { const e = P[i * ns + ns - 1]; if (side(e) > .02) continue; const h0 = hd[(i / 3) % 2], h = [h0[0] + .05 * Math.sin(i * 1.7), h0[1], h0[2] + .05 * Math.cos(i * 2.3)]; for (let g = 0; g < 7; g++) { const w = g / 6; Q.push(h[0] * (1 - w) + e[0] * w, h[1] * (1 - w) + e[1] * w - (g > 0 && g < 6 ? .04 * Math.sin(Math.PI * w) : 0), h[2] * (1 - w) + e[2] * w); R.push(st[g]); } lens.push(7); }
    });
    // built in model space, mirrored afterwards; normals come from the mirrored mesh, as in the original
    const v = new Float32Array(V.length * 3); V.forEach((p, i) => { v[3 * i] = -p[0]; v[3 * i + 1] = p[1]; v[3 * i + 2] = p[2]; }); const t = new Uint32Array(tri); this.E.update(this.leaf, { v, n: normals(v, t), q: withA(v), t });
    let T = this.tb.get(lens.length); if (!T) { T = new Tubes(this.E, lens, 6, [.90, .78, .64], 2); this.tb.set(lens.length, T); }
    T.set(Q, R); for (let i = 0; i < T.v.length; i += 3) T.v[i] = -T.v[i]; this.E.update(T.m, { v: T.v, n: normals(T.v, T.t, T.n), q: withA(T.v) }); return [this.leaf, T.m];
  }
  frame(x) { const k = sysk(x), a = atk(x); return { meshes: [this.cut, this.cap, ...this.valves(1 - k, k, a)], k, a, ax: this.ax, B: this.B, lights: HL, amb: [.12, .095, .10], env: .5, fog: O, shadow: [[0, [O, 62]], [1, [O, 75]]], exp: .92 }; }
  hinge(q, sg, k, a) { const f = this.fl[q], s = sg * (f.u[0] > 0 ? 1 : -1) * f.R * .72; return mirror(beat(f.c.map((c, i) => c + f.u[i] * s + f.d[i] * .30), k, a, this.B, this.ax)); }
}
class Mitral {
  static files = ['mit']; T = 10; ns = 7; period = 10 / .87; zoom = [.9, 4.6]; pitch = 1.1; up = [0, 0, 1]; cone = .7;
  constructor(E, d) {
    this.E = E; d = this.d = d.mit; const M = d.man, { NT, NS } = M; this.wall = stat(E, d, 'wall', { mode: 2 }); const W = (NS - 1) * 2 + 1, H = NT * 2, den = d.a.den, c = new Float32Array(W * H * 4), q = new Float32Array(W * H * 4);
    for (let i = 0, k = 0; i < H; i++) for (let j = 0; j < W; j++, k++) { const w = den[k]; c.set([.62 * (1 - w) + .92 * w, .37 * (1 - w) + .80 * w, .27 * (1 - w) + .66 * w, 1], 4 * k); q.set([i / H * 40, j / (W - 1) * 7, 0, clamp(.72 + .55 * w, 0, 1)], 4 * k); }
    const t = new Uint32Array(H * (W - 1) * 6); let o = 0; for (let i = 0; i < H; i++) for (let j = 0; j < W - 1; j++) { const e = (i + 1) % H, a = i * W + j, b = e * W + j; t[o++] = a; t[o++] = b; t[o++] = b + 1; t[o++] = a; t[o++] = b + 1; t[o++] = a + 1; }
    this.cw = NS + 4; this.ch = NT + 4; this.g = E.grid(this.cw, this.ch, W, H, true, den); this.leaf = E.mesh({ c, q, t, mat: 1, mode: 3, grid: this.g }); this.buf = new Float32Array(this.cw * this.ch * 3);
    const L = [...d.a.strandLen], al = []; for (const n of L) for (let i = 0; i < n; i++) for (let s = 0; s < 7; s++) al.push(n === 5 ? [1, 1, .62, .25, 0][i] : 1); this.tb = new Tubes(E, L, 7, [.90, .76, .62], 2, al); this.nq = d.a.strandR.length * 3; this.Q = new Float32Array(this.nq); this.sp = new Specks(E, [.75, .20, .13]); this.r = Array.from({ length: 420 }, (_, i) => .0045 + .0075 * d.a.pt[5 * i + 4]);
  }
  phase(t) { return interp(t, [0, 2.6, 6.4, 8.3, 10.0], [.03, .185, .395, .64, .90]); }
  camera(t) { const e = ease(t, this.T); return { cam: lerp([.80, 1.88, -3.80], [-.30, 1.72, -3.42], e), to: lerp([.55, -.25, -1.72], [.38, -.3, -1.38], e), hfov: 88, lens: .018, focus: (D) => D * .97 }; }
  home() { return this.camera(5.8); }
  focusFree(D) { return D * .97; }
  frame(x, _, cam) {
    const d = this.d.a, { F, lo, hi } = this.d.man, f = mod(x, 1) * F, k = Math.floor(f) % F, k1 = (k + 1) % F, w = f - Math.floor(f), n = this.buf.length, s = lo.map((l, i) => (hi[i] - l) / 65535), a = k * n, b = k1 * n, c = d.coef; for (let i = 0; i < n; i += 3) for (let j = 0; j < 3; j++) this.buf[i + j] = lo[j] + s[j] * ((1 - w) * c[a + i + j] + w * c[b + i + j]);
    this.E.gridUpdate(this.g, this.buf); const nq = this.nq; for (let i = 0; i < nq; i++) this.Q[i] = (1 - w) * d.strandQ[k * nq + i] + w * d.strandQ[k1 * nq + i]; this.tb.set(this.Q, d.strandR);
    const hd = [0, 1].map((h) => [0, 1, 2].map((j) => (1 - w) * d.hd[k * 6 + h * 3 + j] + w * d.hd[k1 * 6 + h * 3 + j])), K = sysk(x), fl = interp(mod(x, 1), [0, .2, .3, .64, .74, 1], [0, 1.5, 1.75, 1.8, 2.6, 4.0]) + 4 * Math.floor(x), C = [];
    for (let i = 0; i < 420; i++) { const [u0, u1, u2, u3] = d.pt.subarray(5 * i, 5 * i + 4), z = 1.4 - mod(u2 * 7 + fl * 2.2, 7), rr = .75 * Math.sqrt(u0) * (1 + .55 * clamp(-z - 1.6, 0, 3)), th = u1 * 6.283 + .5 * clamp(-z - 1, 0, 4) * (u3 - .5); C.push(K > .5 && z >= -1.6 && z <= -.2 ? null : [rr * Math.cos(th) * 1.1, rr * Math.sin(th) * .8 - .25, z]); }
    return { meshes: [this.wall, this.leaf, this.tb.m, this.sp.set(C, this.r, cam, 1.2)], k: K, hd, lights: [[[-.3, -.2, 1.6], [1, .80, .55], 46, .40], [[-1.9, 1.5, -2.2], [1, .95, .9], 5.0, .22], [[1.9, 1.0, -3.6], [1, .85, .76], 5.5, .22], [[.2, 1.6, -5.6], [1, .72, .62], 9, .35], [[0, -1.7, -2.0], [1, .70, .5], 4, .3]], amb: [.085, .036, .036], env: .45, fog: [.030, .006, .005], fogd: .11, fog0: 2.4, shadow: [[0, [[0, 0, -2], 100]], [1, [[.3, -.4, -2.6], 110]], [2, [[-.4, -.8, -3], 110]]], exp: 1.0 };
  }
}
class Aortic {
  static files = ['ao']; T = 8.5; ns = 8; period = 15; zoom = [1.6, 5.2]; pitch = 1.2; up = [0, 1, 0]; cone = .5;
  constructor(E, d) {
    this.E = E; d = this.d = d.ao; const { NT, NS } = d.man; this.wall = stat(E, d, 'wall'); const W = (NS - 1) * 2 + 1, H = (NT - 1) * 2 + 1, den = d.a.den, c = new Float32Array(W * H * 4), q = new Float32Array(W * H * 4);
    for (let i = 0, k = 0; i < H; i++) for (let j = 0; j < W; j++, k++) { const w = den[k]; c.set([.70 * (1 - w) + .95 * w, .42 * (1 - w) + .84 * w, .29 * (1 - w) + .68 * w, .85], 4 * k); q.set([i / 2 * .10, j / 2 * .6, 0, clamp(.80 + .4 * w, 0, 1)], 4 * k); }
    const t = new Uint32Array((H - 1) * (W - 1) * 6); let o = 0; for (let i = 0; i < H - 1; i++) for (let j = 0; j < W - 1; j++) { const a = i * W + j; t[o++] = a; t[o++] = a + W; t[o++] = a + W + 1; t[o++] = a; t[o++] = a + W + 1; t[o++] = a + 1; }
    this.cw = NS + 4; this.ch = NT + 4; this.g = [0, 1, 2].map(() => E.grid(this.cw, this.ch, W, H, false, den)); this.leaf = this.g.map((grid) => E.mesh({ c, q, t, mat: 1, mode: 3, grid })); this.buf = new Float32Array(this.cw * this.ch * 3);
    this.tb = new Tubes(E, [NT, NT, NT], 8, [.93, .82, .67], 2); this.R = []; for (let k = 0; k < 3; k++) for (let i = 0; i < NT; i++) { const u = -1 + 2 * i / (NT - 1); this.R.push(.012 + .022 * Math.exp(-((u / .07) ** 2)) + .006 * Math.abs(u)); } this.Q = new Float32Array(NT * 9); this.sp = new Specks(E, [.80, .16, .10]); this.r = Array.from({ length: 420 }, (_, i) => .004 + .007 * d.a.pt[5 * i + 4]);
  }
  phase(t) { return interp(t, [0, 1.7, 2.6, 4.9, 6.5, 8.5], [.315, .36, .43, .60, .658, .70]); }
  camera(t) { const e = ease(t, this.T), h = 1 - sm(0, 4, t), c = lerp([.95, -1.0, 4.15], [-.30, -.80, 3.75], e); return { cam: [c[0] - .42 * h, c[1] + .40 * h, c[2] - .15 * h], to: [0, .02, .80], hfov: 82, lens: .018, focus: (D) => D * .93 }; }
  home() { return this.camera(3.8); }
  focusFree(D) { return D * .93; }
  frame(x, _, cam) {
    const d = this.d.a, { F, NT } = this.d.man, fx = mod(x, 1) * F, k = Math.floor(fx) % F, k1 = (k + 1) % F, w = fx - Math.floor(fx), n = this.buf.length; for (let c = 0; c < 3; c++) { const a = (k * 3 + c) * n, b = (k1 * 3 + c) * n; for (let i = 0; i < n; i++) this.buf[i] = (1 - w) * d.coef[a + i] + w * d.coef[b + i]; this.E.gridUpdate(this.g[c], this.buf); }
    const nq = NT * 9; for (let i = 0; i < nq; i++) this.Q[i] = (1 - w) * d.edge[k * nq + i] + w * d.edge[k1 * nq + i]; this.tb.set(this.Q, this.R);
    const X = mod(x, 1), op = sm(.355, .41, X) * (1 - sm(.565, .64, X)), go = interp(X, [0, .36, .41, .56, .64, 1], [0, 0, .35, 2.6, 3, 3]) + 3 * Math.floor(x), C = []; for (let i = 0; i < 420; i++) { const [u0, u1, u2] = d.pt.subarray(5 * i, 5 * i + 3), z = -1.8 + mod(u2 * 5.4 + go * 4.2, 5.4), r = .70 * Math.sqrt(u0), th = u1 * 6.283 + .3 * z; C.push(z > 1 || z < .2 || op > .5 ? [r * Math.cos(th), r * Math.sin(th), z] : null); }
    return { meshes: [this.wall, ...this.leaf, this.tb.m, this.sp.set(C, this.r, cam, 1.3)], lights: [[[.35, .2, 4.6], [1, .90, .80], 15, .45], [[-.2, .1, -1.6], [1, .68, .42], 13, .5], [[-.8, .7, 3.0], [1, .8, .7], 2.2, .2]], amb: [.085, .046, .042], env: .45, fog: [.045, .007, .005], fogd: .05, fog0: 3.3, shadow: [[0, [O, 95]], [1, [[0, 0, 2], 120]]], exp: 1.0 };
  }
}
class Capillary {
  static files = ['cap']; T = 7.2; ns = 12; period = 1.55; zoom = [1.6, 6.5]; pitch = 1.0; flow = true; cone = .9;
  constructor(E, d) {
    this.E = E; d = this.d = d.cap; this.L = d.man.L; this.sp_ = d.man.sp; this.wall = stat(E, d, 'wall', { mode: 4 }); this.net = stat(E, d, 'net'); this.sheet = stat(E, d, 'sheet'); this.max = Math.floor(this.L / this.sp_) + 2; const RT = d.a.RT, nv = 1920; this.v = new Float32Array(this.max * nv * 3); this.t = new Uint32Array(this.max * RT.length); for (let i = 0; i < this.max; i++) for (let j = 0; j < RT.length; j++) this.t[i * RT.length + j] = RT[j] + i * nv; this.n = new Float32Array(this.v.length); this.rb = E.mesh({ v: this.v, n: this.n, c: new Float32Array(this.max * nv * 4), q: new Float32Array(this.max * nv * 4), t: this.t, mat: 5, dynamic: true });
    // red cell template: ring radius and height, see Capillary.cell
    this.tp = []; for (let i = 0; i < 40; i++) { const ph = Math.PI * i / 39, rr = Math.pow(Math.max(Math.sin(ph), 0), .82), sq = .36 * Math.sqrt(clamp(1 - (rr * .985) ** 2, 0, 1)); this.tp.push([rr, (ph < Math.PI / 2 ? sq : sq * .62 - .13 * (1 - rr ** 5) - .02) - .10]); }
  }
  phase(t) { return t / 1.55 + (.315 - .5 / 1.55); }
  camera(t) { const e = ease(t, this.T); return { cam: lerp([-4.4, -2.05, 1.25], [-1.2, -2.5, .95], e), to: lerp([-.9, .25, .12], [2.3, .15, .02], e), hfov: 58, lens: .055, focus: (D) => D * .86 }; }
  home() { return this.camera(3.6); }
  focusFree(D) { return D * .86; }
  frame(x, t) {
    const d = this.d.a, L = this.L, tm = t + 3, sp = this.sp_, n0 = Math.floor(-.62 * tm / sp), P = d.path, N = P.length / 9 - 1, q = new Float32Array(this.rb_len || (this.rb_len = this.max * 1920 * 4)), c = new Float32Array(this.rb_len); let o = 0, cnt = 0;
    for (let k = n0; k < n0 + Math.floor(L / sp) + 1; k++) {
      const K = mod(k, 200), l = k * sp + .62 * tm + d.jit[K] * .8; if (!(l > .3 && l < L - .5)) continue; const R = .315 * d.sz[K], f = 1 + .4 * Math.sin(tm * 1.3 + k), t0 = d.tl[2 * K] * f, t1 = d.tl[2 * K + 1] * f, ox = sm(.26, .62, l / L), col = [.15 * (1 - ox) + .70 * ox, .010 * (1 - ox) + .050 * ox, .024 * (1 - ox) + .026 * ox];
      for (const [rr, z0] of this.tp) for (let j = 0; j < 48; j++) { const az = 2 * Math.PI * j / 48, X = R * rr * Math.cos(az), Y = R * rr * Math.sin(az), z = z0 + .02 * Math.sin(2 * az + k) * rr * rr + t0 * X * 1.6 + t1 * Y * 1.6, s = clamp(l + z, 0, L) / L * N, i = Math.min(Math.floor(s), N - 1), w = s - i, a = 9 * i, e = o * 3; for (let m = 0; m < 3; m++) { const g = (h) => P[a + h + m] * (1 - w) + P[a + 9 + h + m] * w; this.v[e + m] = g(0) + g(3) * X + g(6) * Y; q[4 * o + m] = this.v[e + m] * 6; c[4 * o + m] = col[m]; } q[4 * o + 3] = 1; c[4 * o + 3] = .9; o++; } cnt++;
    }
    const T = this.t.subarray(0, cnt * this.d.a.RT.length); normals(this.v, T, this.n); this.E.update(this.rb, { v: this.v, n: this.n, q, c }); this.rb.count = T.length;
    return { meshes: [this.rb, this.wall, this.net, this.sheet], lights: [[[3, 6.5, 4.0], [1, .86, .72], 120, 2.0], [[-4, -5, 4], [1, .92, .88], 24, 1.], [[-6, 1.2, -3], [.60, .74, 1], 14, .8], [[9, -2, 3], [1, .78, .66], 48, 1.2]], amb: [.085, .050, .058], env: .8, fog: [.050, .013, .016], fogd: .035, fog0: 3.0, shadow: [[1, [O, 100]], [3, [O, 110]]], exp: 1.15 };
  }
}
export const SCENES = { ext: Ext, cap: Capillary, mit: Mitral, ao: Aortic, cut: Cut };
export const ORDER = [['ext', 6.5], ['cap', 7.2], ['mit', 10], ['ao', 8.5], ['cut', 10.8]];
// full description of one frame, ready for the engine
export function compose(s, x, t, view) { const f = s.frame(x, t, view.cam), D = len(sub(view.to, view.cam)); return Object.assign(f, { cam: view.cam, to: view.to, up: s.up || [0, 0, 1], hfov: view.hfov, lens: view.lens, focus: view.focus(D) }); }
