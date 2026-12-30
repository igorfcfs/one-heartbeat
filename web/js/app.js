import { Engine, look, vec } from './engine.js'; import { SCENES, ORDER, load, compose, clamp, sm, mod, sysk, atk, beat, mirror } from './scenes.js';
import { NAMES, INTRO, FILM, PARTS } from './content.js'; import * as audio from './audio.js';
const $ = (q) => document.querySelector(q), { sub, cross, len, norm } = vec, add = (a, b, k = 1) => a.map((q, i) => q + b[i] * k), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const canvas = $('#view'), LUB = .315, DUB = .655, MENU = ['ext', 'cut', 'mit', 'ao', 'cap']; let E;
const fail = (h) => { $('#load').classList.remove('off'); $('#load p').textContent = h; $('#load i').hidden = true; };
try { E = new Engine(canvas); } catch (e) { console.error(e); fail('Este navegador não oferece os recursos gráficos necessários (WebGL 2 com texturas de ponto flutuante). Tente o Chrome ou o Edge com a aceleração gráfica ligada.'); throw e; }
canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); fail('A placa de vídeo reiniciou. Recarregue a página para continuar.'); });

const cache = {}, st = { name: null, s: null, x: .9, t: 0, playing: !matchMedia('(prefers-reduced-motion:reduce)').matches, bpm: 38.7, view: null, film: -1, labels: true, sound: false, max: false, sel: null, dirty: true, spp: 1, busy: false };
// ---- camera: orbit moves both eye and target around the pivot, so any framing is kept
const vel = { yaw: 0, pitch: 0, zoom: 0 }; let fly = null;
const rot = (p, c, ax, a) => { const v = sub(p, c), C = Math.cos(a), S = Math.sin(a), k = dot(ax, v) * (1 - C), x = cross(ax, v); return v.map((q, i) => c[i] + q * C + x[i] * S + ax[i] * k); };
const filmView = (s, t) => { const c = s.camera(t); return { ...c, focus: typeof c.focus === 'function' ? c.focus : () => c.focus, pivot: c.pivot || c.to.slice() }; };
const homeView = (s) => { const b = filmView(s, s.T * .5), h = s.home(); return { ...b, cam: h.cam.slice(), to: h.to.slice(), pivot: h.to.slice(), focus: (D) => s.focusFree(D) }; };
function orbit(yaw, pitch, zoom, px = 0, py = 0) {
  const v = st.view, s = st.s, up = s.up || [0, 0, 1], n = { ...v }; v.focus === s.ff || (n.focus = (D) => s.focusFree(D));
  if (yaw) { n.cam = rot(n.cam, n.pivot, up, yaw); n.to = rot(n.to, n.pivot, up, yaw); }
  if (pitch) { const r = look(n.cam, n.to, up)[0], c = rot(n.cam, n.pivot, r, pitch), o = rot(n.to, n.pivot, r, pitch); if (Math.abs(dot(norm(sub(o, c)), up)) < Math.sin(s.pitch)) { n.cam = c; n.to = o; } }
  if (s.cone) { const h = s.home(); if (dot(norm(sub(n.cam, n.pivot)), norm(sub(h.cam, h.to))) < Math.cos(s.cone) && dot(norm(sub(n.cam, n.pivot)), norm(sub(h.cam, h.to))) < dot(norm(sub(v.cam, v.pivot)), norm(sub(h.cam, h.to)))) return; }
  if (zoom) { const d = len(sub(n.cam, n.pivot)), k = clamp(d * Math.exp(zoom), ...s.zoom) / d; n.cam = add(n.pivot, sub(n.cam, n.pivot), k); n.to = add(n.pivot, sub(n.to, n.pivot), k); }
  if (px || py) { const [r, u] = look(n.cam, n.to, up), k = len(sub(n.cam, n.to)) * 1.2, m = add(r.map((q) => -q * px * k), u, py * k), lim = s.zoom[1] * .25, np = add(n.pivot, m); if (len(sub(np, s.home().to)) < lim) { n.cam = add(n.cam, m); n.to = add(n.to, m); n.pivot = np; } }
  st.view = n; st.dirty = true;
}
const pts = new Map(); let moved = 0;
const release = () => { if (st.film >= 0) stopFilm(true); fly = null; };
canvas.addEventListener('pointerdown', (e) => { canvas.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; vel.yaw = vel.pitch = 0; canvas.classList.add('drag'); });
canvas.addEventListener('pointermove', (e) => {
  const p = pts.get(e.pointerId); if (!p || !st.view) return; const dx = e.clientX - p[0], dy = e.clientY - p[1], k = 2.6 / innerHeight; moved += Math.abs(dx) + Math.abs(dy); if (moved < 3) return; release();
  if (pts.size === 2) { const o = [...pts.entries()].find(([i]) => i !== e.pointerId)[1], a = Math.hypot(p[0] - o[0], p[1] - o[1]), b = Math.hypot(e.clientX - o[0], e.clientY - o[1]); orbit(0, 0, Math.log(a / Math.max(b, 1)), dx / innerHeight / 2, dy / innerHeight / 2); }
  else if (e.shiftKey || e.buttons & 6) orbit(0, 0, 0, dx / innerHeight, dy / innerHeight); else { vel.yaw = -dx * k; vel.pitch = -dy * k; orbit(vel.yaw, vel.pitch, 0); vel.at = performance.now(); } pts.set(e.pointerId, [e.clientX, e.clientY]);
});
const up = (e) => { pts.delete(e.pointerId); if (!pts.size) canvas.classList.remove('drag'); if (performance.now() - (vel.at || 0) > 60) vel.yaw = vel.pitch = 0; if (moved < 3) select(null); }; canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up); canvas.addEventListener('contextmenu', (e) => e.preventDefault());
canvas.addEventListener('wheel', (e) => { e.preventDefault(); if (!st.view) return; release(); vel.zoom += clamp(e.deltaY * (e.deltaMode ? 16 : 1), -120, 120) * .00022; }, { passive: false });
function flyTo(v) { vel.yaw = vel.pitch = vel.zoom = 0; const a = st.view, D = (q) => len(sub(q.cam, q.pivot)); fly = { a, b: v, k: 0, da: D(a), db: D(v) }; }
function flyStep(dt) { if (!fly) return; fly.k = Math.min(1, fly.k + dt / .9); const e = sm(0, 1, fly.k), { a, b } = fly, m = (p, q) => p.map((z, i) => z * (1 - e) + q[i] * e), pivot = m(a.pivot, b.pivot), dir = norm(m(norm(sub(a.cam, a.pivot)), norm(sub(b.cam, b.pivot)))); st.view = { ...b, pivot, to: m(a.to, b.to), cam: add(pivot, dir, fly.da * (1 - e) + fly.db * e) }; st.dirty = true; if (fly.k >= 1) { st.view = b; fly = null; } }

// ---- scenes
async function get(n) { if (!cache[n]) { const d = {}; for (const f of SCENES[n].files) d[f] = await load(f, (p) => { $('#load b').style.width = p * 100 + '%'; }); cache[n] = new SCENES[n](E, d); } return cache[n]; }
async function go(n, film = false) {
  if (st.busy) return false; if (st.name === n && !film) { flyTo(homeView(st.s)); return true; } st.busy = true; select(null); $('#fade').classList.add('on'); if (!film) { st.film = -1; document.body.classList.remove('film'); }
  const slow = setTimeout(() => { $('#load b').style.width = 0; $('#load').classList.remove('off'); }, 350);
  try { const [s] = await Promise.all([get(n), new Promise((r) => setTimeout(r, st.name ? 340 : 0))]); st.s = s; st.name = n; if (!film) { st.view = homeView(s); st.x = n === 'mit' ? .30 : n === 'ao' ? .33 : .9; st.t = 0; setRate(60 / s.period); } fly = null; vel.yaw = vel.pitch = vel.zoom = 0; st.dirty = true; }
  catch (e) { console.error(e); clearTimeout(slow); fail('Não foi possível carregar esta cena. Verifique se o servidor local está ativo e recarregue a página.'); return false; } finally { st.busy = false; }
  clearTimeout(slow); $('#load').classList.add('off'); $('#fade').classList.remove('on'); [...$('#scenes').children].forEach((b) => b.setAttribute('aria-current', b.dataset.n === n)); if (!film) caption(INTRO[n]); buildLabels(); return true;
}
let capKey; function caption(c) { const k = c ? c.join() : ''; if (k === capKey) return; capKey = k; const el = $('#caption'); el.style.opacity = 0; if (!c) return; setTimeout(() => { if (capKey !== k) return; el.children[0].textContent = c[0]; el.children[1].textContent = c[1]; el.children[2].textContent = c[2] || ''; el.style.opacity = 1; }, 180); }
for (const n of MENU) { const b = document.createElement('button'); b.textContent = NAMES[n]; b.dataset.n = n; b.onclick = () => { if (st.film >= 0) stopFilm(false); go(n); }; $('#scenes').append(b); }

// ---- film
const total = ORDER.reduce((a, b) => a + b[1], 0);
async function startFilm() { if (st.busy) return; document.body.classList.add('film'); $('#bfilm').textContent = 'Sair do filme'; if (await go('ext', true)) { st.film = 0; st.playing = true; icon(); } else stopFilm(false); }
function stopFilm(keep) { st.film = -1; document.body.classList.remove('film'); $('#bfilm').textContent = 'Assistir ao filme'; if (st.s) { setRate(60 / st.s.period); if (keep) st.view = { ...st.view }; caption(INTRO[st.name]); buildLabels(); } }
function filmStep(dt) {
  if (st.busy) return; if (st.playing) st.film += dt; let t = st.film, i = 0; while (i < ORDER.length - 1 && t >= ORDER[i][1]) t -= ORDER[i++][1]; if (st.film >= total) { stopFilm(false); go('ext'); return; }
  const n = ORDER[i][0]; if (n !== st.name) { const at = st.film - t; go(n, true).then(() => { if (st.film >= 0) st.film = at; }); return; } st.t = t; st.x = st.s.phase(t); st.view = filmView(st.s, t); document.body.classList.toggle('wide', (n === 'ext' || n === 'cut') && innerWidth > 900); const c = FILM[n].find((q) => t >= q[0] && t < q[1]); caption(c && c.slice(2));
}

// ---- labels
const world = { ext: () => { const M = cache.ext.d.man, k = sysk(st.x), a = atk(st.x); return Object.entries(M.anchors).filter(([id]) => PARTS[id]).map(([id, o]) => ({ id, p: mirror(beat(o.p, k, a, M.B, M.ax)), n: mirror(o.n), vis: o.vis })); },
  cut: () => { const s = cache.cut, k = sysk(st.x), a = atk(st.x), n = mirror(s.pn), b = (id, p) => ({ id, p: mirror(beat(p, k, a, s.B, s.ax)), n }); return [b('c_ra', [-3.0, -.2, 1.2]), { id: 'c_tri', p: s.hinge(1, -1, k, a), n }, b('c_rv', [-1.0, 1.2, -2.6]), b('c_la', [.9, -1.6, 2.2]), { id: 'c_mit', p: s.hinge(0, 1, k, a), n }, b('c_lv', [2.1, -.2, -2.4])]; },
  mit: () => { const s = cache.mit, g = (i, j) => { const o = ((i + 2) * s.cw + j + 2) * 3; return [...s.buf.subarray(o, o + 3)]; }, Q = s.Q; return [{ id: 'm_ant', p: g(105, 46) }, { id: 'm_post', p: g(300, 20) }, { id: 'm_ch', p: [Q[15], Q[16], Q[17]] }, { id: 'm_pap', p: [1.12, -.25, -2.95] }]; },
  ao: () => { const s = cache.ao, o = (50 * s.cw + 26) * 3; return [{ id: 'a_c0', p: [...s.buf.subarray(o, o + 3)] }, { id: 'a_ost', p: [-.86, 1.49, 1.36] }]; },
  cap: () => { const s = cache.cap, v = s.v, n = s.rb.count / s.d.a.RT.length, i = Math.floor(n * .45) * 1920 * 3 + 300, w = s.d.a.path, o = Math.floor(4096 * .62) * 9; return [{ id: 'p_cell', p: [v[i], v[i + 1], v[i + 2]] }, { id: 'p_wall', p: [w[o], w[o + 1], w[o + 2] + .42] }, { id: 'p_net', p: [-1.5, 3.2, 1.5] }]; } };
let lab = {};
function buildLabels() { $('#labels').innerHTML = ''; $('#leaders').innerHTML = ''; lab = {}; if (!st.labels || !st.s) return; }
function project(p) { const v = st.view, R = look(v.cam, v.to, st.s.up || [0, 0, 1]), d = sub(p, v.cam), z = dot(R[2], d); if (z < .3) return null; const k = innerWidth / E.W, F = E.focal(v.hfov); return [innerWidth / 2 + F * k * dot(R[0], d) / z, innerHeight / 2 - F * (innerHeight / E.H) * dot(R[1], d) / z, z]; }
// visibility table made by tools/export.py: 36 azimuths x 12 elevations, model space
const seen = (t, v) => { const d = norm(mirror(v)), i = Math.floor(mod(Math.atan2(d[1], d[0]) / (2 * Math.PI), 1) * 36), j = Math.min(11, Math.floor((d[2] + 1) * 6)); return t[j * 36 + i] === '1'; };
const NS = 'http://www.w3.org/2000/svg';
function drawLabels() {
  if (!st.labels || !st.s || st.film >= 0 || st.busy) return; const L = [], cy = innerHeight * .46;
  for (const a of world[st.name]()) { const q = project(a.p), v = sub(st.view.cam, a.p), vis = q && q[0] > 20 && q[0] < innerWidth - 20 && q[1] > 45 && q[1] < innerHeight - 130 && (!a.n || dot(norm(v), a.n) > .18) && (!a.vis || seen(a.vis, v)); let o = lab[a.id];
    if (!o) { const b = document.createElement('button'), l = document.createElementNS(NS, 'line'), c = document.createElementNS(NS, 'circle'); b.textContent = PARTS[a.id][0]; b.onclick = () => select(a.id); c.setAttribute('r', 3); $('#labels').append(b); $('#leaders').append(l, c); o = lab[a.id] = { b, l, c, w: b.offsetWidth, h: b.offsetHeight, y: null, side: 0 }; }
    for (const e of [o.b, o.l, o.c]) e.style.display = vis ? '' : 'none'; if (vis) L.push({ o, q, id: a.id }); }
  const cap = $('#caption').getBoundingClientRect(), c = project(st.view.pivot) || [innerWidth / 2]; for (const e of L) { if (!e.o.side || Math.abs(e.q[0] - c[0]) > 40) e.o.side = e.q[0] < c[0] ? -1 : 1; }
  for (const sd of [-1, 1]) { const G = L.filter((e) => e.o.side === sd).sort((a, b) => a.q[1] - b.q[1]); if (!G.length) continue; const ext = sd < 0 ? Math.min(...G.map((e) => e.q[0])) - 46 : Math.max(...G.map((e) => e.q[0])) + 46; let y = -1e9; for (const e of G) { const x = sd < 0 ? ext - e.o.w : ext; e.y = Math.max(e.q[1], y + 32, 84, x < cap.right + 16 ? cap.bottom + 22 : 0); y = e.y; } const over = y - (innerHeight - 150); if (over > 0) for (const e of G) e.y -= over;
    for (const e of G) { const o = e.o, w = o.w, x = clamp(ext, sd < 0 ? w + 10 : 10, sd < 0 ? innerWidth : innerWidth - w - 10); o.y = o.y === null ? e.y : o.y + (e.y - o.y) * .25; o.b.style.transform = `translate(${sd < 0 ? x - w : x}px,${o.y - o.h / 2}px)`; o.b.classList.toggle('sel', st.sel === e.id); o.l.setAttribute('x1', e.q[0]); o.l.setAttribute('y1', e.q[1]); o.l.setAttribute('x2', x); o.l.setAttribute('y2', o.y); o.c.setAttribute('cx', e.q[0]); o.c.setAttribute('cy', e.q[1]); } }
}
function select(id) {
  st.sel = id; const el = $('#info'); if (!id) { el.hidden = true; return; } const [t, b, to, cta] = PARTS[id]; el.hidden = false; el.querySelector('h2').textContent = t; el.querySelector('.body').innerHTML = ''; const p = document.createElement('p'); p.textContent = b; el.querySelector('.body').append(p); const g = el.querySelector('.go'); g.hidden = !to; g.textContent = cta || ''; g.onclick = () => go(to);
  if (st.name === 'ext') { const a = world.ext().find((q) => q.id === id), H = homeView(st.s), d = norm(add(norm([a.n[0], a.n[1], a.n[2] * .3]), norm(sub(st.view.cam, st.view.pivot)), .8)); flyTo({ ...H, cam: add(H.pivot, d, 21) }); }
}
$('#info .x').onclick = () => select(null);

// ---- timeline: one cycle of the ECG used in the film
const g = (x, c, w, a) => a * Math.exp(-(((x - c) / w) ** 2)), ecg = (x) => g(x, .07, .022, .13) + g(x, .183, .006, -.12) + g(x, .2, .0085, 1) + g(x, .219, .008, -.26) + g(x, .5, .045, .26);
const ec = $('#ecg'), cx = ec.getContext('2d'), inkA = (a) => `rgba(255,244,232,${a})`;
const phaseName = (x) => (x < .02 ? 'Enchimento' : x < .2 ? 'Os átrios contraem' : x < LUB ? 'A pressão sobe' : x < .36 ? 'A mitral está fechada' : x < .58 ? 'Ejeção para a aorta' : x < DUB ? 'O ventrículo relaxa' : 'Enchimento');
function drawEcg() {
  const w = ec.clientWidth, h = ec.clientHeight, r = Math.min(devicePixelRatio, 2); if (ec.width !== Math.round(w * r)) { ec.width = Math.round(w * r); ec.height = Math.round(h * r); } cx.setTransform(r, 0, 0, r, 0, 0); cx.clearRect(0, 0, w, h); const x = mod(st.x, 1), Y = (p) => h - 16 - ecg(p) * (h - 24);
  cx.lineWidth = 1.5; cx.lineJoin = 'round'; for (const [a, b, al] of [[0, 1, .35], [0, x, 1]]) { cx.strokeStyle = inkA(al); cx.beginPath(); for (let i = 0; i <= 400; i++) { const p = a + (b - a) * i / 400; i ? cx.lineTo(p * w, Y(p)) : cx.moveTo(p * w, Y(p)); } cx.stroke(); }
  cx.font = '300 12px Inter'; cx.textAlign = 'center'; for (const [p, n] of [[LUB, 'tum'], [DUB, 'tá']]) { cx.fillStyle = inkA(.75); cx.fillText(n, p * w, h - 1); cx.fillRect(p * w - .5, h - 20, 1, 7); } cx.fillStyle = inkA(1); cx.beginPath(); cx.arc(x * w, Y(x), 5, 0, 7); cx.fill();
  const s = phaseName(x); if ($('#phase').textContent !== s) $('#phase').textContent = s; ec.setAttribute('aria-valuenow', Math.round(x * 100)); ec.setAttribute('aria-valuetext', s);
}
const scrub = (e) => { const r = ec.getBoundingClientRect(); if (st.film >= 0) stopFilm(true); setX(Math.floor(st.x) + clamp((e.clientX - r.left) / r.width, 0, .9999)); };
const setX = (x) => { if (st.s && st.s.flow) st.t += (x - st.x) * 1.55; st.x = x; st.dirty = true; };
let scr = false; ec.addEventListener('pointerdown', (e) => { ec.setPointerCapture(e.pointerId); scr = true; st.playing = false; icon(); scrub(e); }); ec.addEventListener('pointermove', (e) => scr && scrub(e)); ec.addEventListener('pointerup', () => { scr = false; }); ec.addEventListener('pointercancel', () => { scr = false; });
const step = (d) => { if (st.film >= 0) stopFilm(true); st.playing = false; icon(); setX(st.x + d); };
function icon() { $('#play').setAttribute('aria-label', st.playing ? 'Pausar' : 'Reproduzir'); $('#play path').setAttribute('d', st.playing ? 'M7 5h3.5v14H7zM13.5 5H17v14h-3.5z' : 'M8 4.5v15l12-7.5z'); }
const toggle = () => { st.playing = !st.playing; st.dirty = true; icon(); }; $('#play').onclick = toggle;
const ri = $('#rate input'), R0 = 2, R1 = 120; function setRate(b) { st.bpm = b; ri.value = Math.log(b / R0) / Math.log(R1 / R0) * 100; $('#rate output').textContent = `${Math.round(b)} bpm`; } ri.oninput = () => { if (st.film >= 0) stopFilm(true); setRate(R0 * (R1 / R0) ** (ri.value / 100)); };
$('#bfilm').onclick = () => (st.film >= 0 ? stopFilm(true) : startFilm()); $('#bhome').onclick = () => { if (st.film >= 0) stopFilm(true); st.s && flyTo(homeView(st.s)); };
const press = (id, k, f) => { const b = $(id); b.onclick = () => { st[k] = !st[k]; b.setAttribute('aria-pressed', st[k]); st.dirty = true; f && f(); }; }; press('#blab', 'labels', buildLabels); press('#bsnd', 'sound', () => audio.enable(st.sound)); press('#bq', 'max');
$('#babout').onclick = () => $('#about').showModal(); $('#about .x').onclick = () => $('#about').close(); $('#about').onclick = (e) => { if (e.target === $('#about')) $('#about').close(); };
addEventListener('keydown', (e) => { if ($('#about').open || e.ctrlKey || e.metaKey || e.altKey || e.target.type === 'range') return; const k = e.key.toLowerCase(), btn = e.target.tagName === 'BUTTON'; if (k === ' ' && !btn) { e.preventDefault(); toggle(); } else if (k === 'arrowright') step(.01); else if (k === 'arrowleft') step(-.01); else if (k >= '1' && k <= '5') $('#scenes').children[k - 1].click(); else if (k === 'f') $('#bfilm').click(); else if (k === 'l') $('#blab').click(); else if (k === 'escape') select(null); });

function scale() { const el = $('#scale'), n = st.name, u = { mit: [1, '10 mm', .1], ao: [1, '10 mm', .1], cap: [.5, '5 µm', .1] }[n]; el.hidden = !u; if (!u) return; const D = len(sub(st.view.to, st.view.cam)), px = E.focal(st.view.hfov) * innerWidth / E.W / D * u[0]; el.children[0].textContent = u[1]; el.children[1].style.width = Math.min(px, innerWidth * .6) + 'px'; }

// ---- main loop
function size() { const d = Math.min(devicePixelRatio || 1, 2), h = innerHeight * d, w = innerWidth * d, k = Math.min(1, Math.sqrt(1920 * 1080 / (w * h))); if (E.resize(w * k, h * k)) st.dirty = true; }
addEventListener('resize', size); size();
const FN = 96; let last = 0, acc = 0, avg = 40, seed = 0, still = 0, prev = '';
const stat = window.__hb = { st, E, go, frame: 0, ms: 0, homeView, setX };
function tick(now) {
  requestAnimationFrame(tick); const raw = now - last; last = now; const dt = Math.min(raw, 100) / 1000; if (!st.s || st.busy) return;
  const x0 = st.x; if (st.film >= 0) { filmStep(dt); if (st.busy || !st.s) return; } else if (st.playing) { const k = st.bpm / 60; st.x += dt * k; st.t += dt * (st.s.flow ? k * st.s.period : 1); }
  if (st.x > x0 && st.x - x0 < .5) for (const [p, n] of [[LUB, 'lub'], [DUB, 'dub']]) if (Math.floor(st.x - p) > Math.floor(x0 - p)) audio.hit(n, st.bpm < 20 || st.name === 'mit' || st.name === 'ao' ? 2.5 : 1, st.name === 'cap' ? .15 : .7);
  if (!pts.size && (Math.abs(vel.yaw) + Math.abs(vel.pitch) > 1e-4)) { orbit(vel.yaw, vel.pitch, 0); const f = Math.exp(-dt * 5); vel.yaw *= f; vel.pitch *= f; } if (Math.abs(vel.zoom) > 1e-5) { const f = Math.exp(-dt * 9); orbit(0, 0, vel.zoom * (1 - f) * 3); vel.zoom *= f; } flyStep(dt);
  const camKey = st.view.cam.concat(st.view.to).map((q) => q.toFixed(5)).join(), camStill = camKey === prev; prev = camKey; const moving = st.playing || st.dirty || !camStill; st.dirty = false;
  if (moving) {
    // aim for at least 20 frames per second by changing only the number of samples per frame
    const n = st.s.ns; if (raw < 400) avg += (raw - avg) * .15; if (st.max) st.spp = n; else if (avg > 56 && st.spp > 1) { st.spp--; avg = 46; } else if (avg < 36 && st.spp < n) { st.spp++; avg = 45; }
    const sc = compose(st.s, st.x, st.t, st.view); st.sc = sc; E.shadows(sc); const ns = Math.min(st.spp, n), hist = camStill && !st.max && ns < n && st.playing && still !== 0; E.accumulate(sc, ns, seed, n, hist ? Math.max(.5, ns / n) : 1); seed = (seed + ns) % (n * 97); still = -1; acc = 0; stat.acc = 0; stat.frame++;
    E.present(sc.exp, 1, 1, .012, seed);
  } else if (acc < FN) {
    const sc = st.sc, k = Math.max(1, st.max ? 2 : 1); if (acc === 0) E.shadows(sc); for (let i = 0; i < k && acc < FN; i++, acc++) { const p = Engine.pattern(acc, FN, sc.lens), r = Math.sqrt((acc * .6180339887 + .5) % 1) * sc.lens, a = acc * 2.39996; E.subframe(sc, acc, p[0], p[1], r * Math.cos(a), r * Math.sin(a), 1, acc === 0); } if (acc >= Math.min(st.s.ns, 4)) E.present(sc.exp, 1 / acc, 1, .012, 1); stat.acc = acc;
  }
  stat.ms = avg; stat.spp = st.spp; drawEcg(); drawLabels(); scale();
}
document.fonts.ready.then(buildLabels); icon(); go('ext').then(() => requestAnimationFrame(tick));
