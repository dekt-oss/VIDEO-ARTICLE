// 모든 화면은 시각 t 하나로 정해진다(draw(t)) — 렌더러가 어느 순간을 불러도 같은 그림.
// 세로 1칸 = 환율 10원, y=0 이 지금 환율(엘리베이터 바닥).
const D = __DATA__, T3 = window.THREE, W = 1080, H = 1920;
const $ = s => document.querySelector(s);
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ss = (t, a, b) => { const k = clamp((t - a) / (b - a)); return k * k * (3 - 2 * k); };
const back = (t, a, d) => { const k = clamp((t - a) / d) - 1; return t < a ? 0 : 1 + 2.7 * k * k * k + 1.7 * k * k; };
const rnd = i => { const x = Math.sin(i * 127.1 + 3.7) * 43758.5453; return x - Math.floor(x); };
const yOf = r => (r - D.now) / 10;
const GATE = yOf(1300), TOP = yOf(D.high), TWX = 200, VAX = 400;

const ren = new T3.WebGLRenderer({ canvas: $('#gl'), antialias: true, preserveDrawingBuffer: true });
ren.setPixelRatio(1); ren.setSize(W, H, false);
ren.toneMapping = T3.ACESFilmicToneMapping; ren.toneMappingExposure = 1.15;
ren.shadowMap.enabled = true; ren.shadowMap.type = T3.PCFSoftShadowMap;
const sc = new T3.Scene(); sc.background = new T3.Color('#05080e');
const cam = new T3.PerspectiveCamera(48, W / H, .1, 300);

// 금속에 비칠 작은 방
{ const e = new T3.Scene(); e.background = new T3.Color('#10161f');
  for (const [x, y, z, w, h, c, k] of [[0, 8, 4, 9, 3, '#fff2d6', 5], [-9, 2, 3, 2, 9, '#7fb4ff', 3], [9, 2, 3, 2, 9, '#ffb36b', 3]]) {
    const m = new T3.Mesh(new T3.PlaneGeometry(w, h), new T3.MeshBasicMaterial({ color: new T3.Color(c).multiplyScalar(k), side: 2 })); m.position.set(x, y, z); m.lookAt(0, 0, 0); e.add(m); }
  sc.environment = new T3.PMREMGenerator(ren).fromScene(e, .03).texture; sc.environmentIntensity = .9; }

const mat = (c, r = .5, m = 0, o = {}) => new T3.MeshStandardMaterial({ color: c, roughness: r, metalness: m, ...o });
function box(p, w, h, d, m, x = 0, y = 0, z = 0) { const b = new T3.Mesh(new T3.BoxGeometry(w, h, d), m); b.position.set(x, y, z); b.castShadow = b.receiveShadow = true; p.add(b); return b; }
const paints = [];
function tex(w, h, paint) { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'), t = new T3.CanvasTexture(c); t.colorSpace = T3.SRGBColorSpace; t.anisotropy = 8;
  let was = ''; const go = (...a) => { const k = JSON.stringify(a); if (a.length && k === was) return; was = k; g.clearRect(0, 0, w, h); paint(g, w, h, ...a); t.needsUpdate = true; }; go(); let cur = []; paints.push(() => { was = ''; go(...cur); }); t.go = (...a) => { cur = a; go(...a); }; return t; }
const font = (g, px, w = 900) => { g.font = `${w} ${px}px PretendardHF`; g.textAlign = 'center'; g.textBaseline = 'middle'; };
const rr = (g, x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); };
function sign(p, w, h, t, x, y, z, glow = 1) { const m = new T3.Mesh(new T3.PlaneGeometry(w, h), new T3.MeshBasicMaterial({ map: t, transparent: true, toneMapped: false, color: new T3.Color(glow, glow, glow) })); m.position.set(x, y, z); p.add(m); return m; }
const glowT = tex(256, 256, (g, w) => { const q = g.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2); q.addColorStop(0, 'rgba(255,255,255,1)'); q.addColorStop(.35, 'rgba(255,255,255,.35)'); q.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = q; g.fillRect(0, 0, w, w); });
function glow(p, c, w, h, x, y, z, o = .7) { const m = new T3.Mesh(new T3.PlaneGeometry(w, h), new T3.MeshBasicMaterial({ map: glowT, color: c, transparent: true, opacity: o, blending: T3.AdditiveBlending, depthWrite: false, toneMapped: false })); m.position.set(x, y, z); p.add(m); return m; }

const ledP = (bg, lab, col, sh) => (g, w, h, a = '', b = '') => { g.fillStyle = bg; rr(g, 0, 0, w, h, 26); g.fill(); font(g, 72, 800); g.fillStyle = lab; g.fillText(a, w / 2, 58); font(g, 232); const z = g.measureText(b).width; if (z > w * .92) font(g, Math.floor(232 * w * .92 / z)); g.shadowColor = sh; g.shadowBlur = 34; g.fillStyle = col; g.fillText(b, w / 2, 232); g.shadowBlur = 0; };
const pill = (txt, bg, fg, w = 1024, h = 250) => tex(w, h, g => { rr(g, 8, 8, w - 16, h - 16, 48); g.fillStyle = bg; g.fill(); g.lineWidth = 8; g.strokeStyle = 'rgba(255,255,255,.85)'; g.stroke(); let p = h * .56; font(g, p); const z = g.measureText(txt).width; if (z > w * .9) font(g, p * w * .9 / z); g.fillStyle = fg; g.fillText(txt, w / 2, h / 2 + h * .03); });
const show = (m, k) => { m.visible = k > .001; m.scale.setScalar(Math.max(1e-3, k)); };
const popIO = (t, a, b) => back(t, a, .3) * (1 - ss(t, b, b + .2));
// ---------- 통로 ----------
function shaft(p, wall, y0, y1) {
  const wt = tex(512, 512, (g, w) => { g.fillStyle = wall; g.fillRect(0, 0, w, w); for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(${rnd(i) > .5 ? 255 : 0},${rnd(i) > .5 ? 255 : 0},${rnd(i) > .5 ? 255 : 0},${.02 + .05 * rnd(i + 5)})`; g.fillRect(rnd(i + 9) * w, rnd(i + 33) * w, 4 + 60 * rnd(i + 2), 2 + 10 * rnd(i + 4)); }
    g.strokeStyle = 'rgba(0,0,0,.55)'; g.lineWidth = 7; g.strokeRect(0, 0, w, w); g.strokeStyle = 'rgba(255,255,255,.1)'; g.lineWidth = 3; g.strokeRect(6, 6, w - 12, w - 12); });
  wt.wrapS = wt.wrapT = T3.RepeatWrapping;
  const h = y1 - y0, mk = (n) => { const t = wt.clone(); t.repeat.set(n, h / 2); paints.push(() => t.needsUpdate = true); return mat('#fff', .75, .15, { map: t }); };
  box(p, 5.4, h, .2, mk(3), 0, (y0 + y1) / 2, -2.1); box(p, .2, h, 4.2, mk(2), -2.7, (y0 + y1) / 2, 0); box(p, .2, h, 4.2, mk(2), 2.7, (y0 + y1) / 2, 0);
  const rail = mat('#aeb9c6', .25, .95), n = Math.round(h), beams = new T3.InstancedMesh(new T3.BoxGeometry(5.3, .13, .25), mat('#56657a', .4, .7), n), lamps = new T3.InstancedMesh(new T3.BoxGeometry(.07, .5, .1), new T3.MeshBasicMaterial({ color: new T3.Color('#ffc873').multiplyScalar(1.7) }), n * 2), M = new T3.Matrix4();
  for (const x of [-1.78, 1.78]) box(p, .14, h, .2, rail, x, (y0 + y1) / 2, -.2);
  for (let i = 0; i < n; i++) { beams.setMatrixAt(i, M.makeTranslation(0, y0 + i, -1.92)); for (const k of [0, 1]) lamps.setMatrixAt(i * 2 + k, M.makeTranslation(k ? 2.56 : -2.56, y0 + i + .5, -.9)); }
  beams.receiveShadow = true; p.add(beams, lamps);
}
// ---------- 엘리베이터 ----------
function car(p, ledPaint) {
  const g = new T3.Group(); p.add(g);
  const st = mat('#c3ccd8', .28, .95), gold = mat('#d9a441', .3, .9), wood = mat('#8a5a34', .55, .05, { emissive: '#5a3315', emissiveIntensity: .55 });
  box(g, 3.2, .16, 2.4, st, 0, -.08, 0); box(g, 3.2, .2, 2.4, st, 0, 2.7, 0);
  box(g, 3, 2.6, .08, wood, 0, 1.3, -1.12);
  for (const x of [-1, 0, 1]) box(g, .03, 2.5, .02, gold, x, 1.3, -1.06);
  box(g, 2.8, .07, .07, gold, 0, .95, -1); for (const x of [-1.53, 1.53]) { box(g, .13, 2.7, .13, st, x, 1.3, 1.13); box(g, .13, 2.7, .13, st, x, 1.3, -1.13); }
  for (const x of [-1.53, 1.53]) { const m = new T3.Mesh(new T3.BoxGeometry(.03, 2.6, 2.2), new T3.MeshPhysicalMaterial({ color: '#9fc8ff', transparent: true, opacity: .16, roughness: .05, metalness: .2 })); m.position.set(x, 1.3, 0); g.add(m); }
  box(g, 2.6, .05, 1.8, new T3.MeshBasicMaterial({ color: new T3.Color('#ffe6b0').multiplyScalar(1.5) }), 0, 2.58, 0).castShadow = false;
  const l = new T3.PointLight('#ffd89a', 14, 9, 1.8); l.position.set(0, 2.2, .7); g.add(l);
  box(g, 3.05, 1.12, .26, mat('#11161e', .4, .6), 0, 3.32, 1.02); box(g, 3.15, .07, .3, gold, 0, 3.9, 1.02); box(g, 3.15, .07, .3, gold, 0, 2.76, 1.02);
  const led = tex(1024, 372, ledPaint); sign(g, 2.95, 1.07, led, 0, 3.32, 1.16, 1.25);
  for (const x of [-.35, .35]) { const c = new T3.Mesh(new T3.CylinderGeometry(.045, .045, 60, 8), st); c.position.set(x, 32.7, 0); g.add(c); }
  return { g, led, l };
}
const coinG = new T3.CylinderGeometry(1, 1, 1, 36), coinTop = tex(256, 256, (g, w) => { g.fillStyle = '#f2b92b'; g.fillRect(0, 0, w, w); g.strokeStyle = '#8f6207'; g.lineWidth = 14; g.beginPath(); g.arc(w / 2, w / 2, 100, 0, 7); g.stroke(); g.fillStyle = '#8f6207'; font(g, 170); g.fillText('$', w / 2, w / 2 + 8); });
const coinM = [mat('#f0b429', .25, .85, { emissive: '#6b4300', emissiveIntensity: .5 }), mat('#fff', .35, .45, { map: coinTop, emissive: '#6b4300', emissiveIntensity: .35 }), mat('#f0b429', .3, .8)];
const lights = (p, c) => { const s = new T3.SpotLight(c, 260, 40, .75, .6, 1.6); s.position.set(3, 8, 11); s.target.position.set(0, 0, 0); s.castShadow = true; s.shadow.mapSize.set(1024, 1024); s.shadow.bias = -.002; p.add(s, s.target); return s; };
sc.add(new T3.HemisphereLight('#9fc0ff', '#1a1008', .75));

// ===== 한국 =====
const KR = new T3.Group(); sc.add(KR); shaft(KR, '#4a607d', -14, 44); const krS = lights(KR, '#fff0dc');
const kc = car(KR, ledP('#0b0405', '#ffd9b0', '#ff5a48', '#ff2a1c'));
for (let r = 1220; r <= 1600; r += 10) { if (r === 1300) continue; const b = r % 50 === 0;
  sign(KR, b ? 1.25 : .8, b ? .56 : .36, tex(320, 144, (g, w, h) => { rr(g, 4, 4, w - 8, h - 8, 26); g.fillStyle = b ? '#ffd23f' : 'rgba(16,26,42,.88)'; g.fill(); font(g, 104); g.fillStyle = b ? '#101a2a' : '#c4d2e4'; g.fillText(r.toLocaleString('ko-KR'), w / 2, h / 2 + 6); }), b ? -2.05 : -2.15, yOf(r), 1.45); }
// 1,300원 문
const gate = new T3.Group(); gate.position.y = GATE; KR.add(gate);
const hz = tex(1024, 128, (g, w, h) => { g.fillStyle = '#ffd23f'; g.fillRect(0, 0, w, h); g.fillStyle = '#14181f'; for (let x = -128; x < w; x += 128) { g.beginPath(); g.moveTo(x, h); g.lineTo(x + 64, h); g.lineTo(x + 128, 0); g.lineTo(x + 64, 0); g.fill(); } });
const hzM = mat('#fff', .45, .3, { map: hz, emissive: '#fff', emissiveMap: hz, emissiveIntensity: .22 }), slab = mat('#79879a', .32, .9);
const slabs = []; for (const x of [-1.32, 1.32]) { const G = new T3.Group(); gate.add(G); slabs.push(G); box(G, 2.6, .5, 3.9, [slab, slab, slab, slab, hzM, slab], x, -.25, 0); for (const z of [-1.2, 0, 1.2]) box(G, 2.3, .06, .14, mat('#4d5a6c', .4, .8), x, .02, z); }
const gp = sign(gate, 3.1, 1.02, tex(1024, 336, (g, w, h) => { rr(g, 10, 10, w - 20, h - 20, 50); g.fillStyle = '#e02434'; g.fill(); g.lineWidth = 16; g.strokeStyle = '#fff'; g.stroke(); font(g, 212); g.fillStyle = '#fff'; g.fillText('1,300원', w / 2 + 92, h / 2 + 12);
  g.lineWidth = 24; g.beginPath(); g.arc(142, 140, 44, Math.PI, 0); g.stroke(); rr(g, 78, 142, 128, 112, 18); g.fill(); g.fillStyle = '#e02434'; g.beginPath(); g.arc(142, 190, 17, 0, 7); g.fill(); g.fillRect(134, 194, 16, 34); }), 0, -.27, 2.05, 1.1);
const red = new T3.PointLight('#ff2a2a', 0, 9, 1.6); red.position.set(0, .9, 1.7); gate.add(red); const redG = glow(gate, '#ff3030', 9, 3.6, 0, 0, 2.2, 0);
glow(gate, '#ffbf4d', 8, 5, 0, -2.6, -1, .55); const gl = new T3.PointLight('#ffc24d', 40, 9, 1.6); gl.position.set(0, -2.2, 1); gate.add(gl);
sign(gate, 3, .72, tex(1024, 246, (g, w, h) => { font(g, 176); g.shadowColor = '#ffb52e'; g.shadowBlur = 36; g.fillStyle = '#ffe7a8'; g.fillText('1,200원대 ↓', w / 2, h / 2 + 8); g.shadowBlur = 0; }), 0, -1.35, 1.5, 1.1);
// 올해 내려온 길
const trail = new T3.Group(); KR.add(trail); const tm = new T3.MeshBasicMaterial({ color: new T3.Color('#4ea8ff').multiplyScalar(1.6), toneMapped: false });
const tb = new T3.Mesh(new T3.BoxGeometry(1.3, 1, .1), tm); trail.add(tb); const ta = new T3.Mesh(new T3.ConeGeometry(1.7, 2.2, 4), tm); ta.rotation.set(Math.PI, Math.PI / 4, 0); trail.add(ta);
const tag = (a, b, bg, fg) => tex(900, 420, (g, w, h) => { rr(g, 8, 8, w - 16, h - 16, 56); g.fillStyle = bg; g.fill(); font(g, 120, 800); g.fillStyle = fg; g.fillText(a, w / 2, 118); font(g, 176); g.fillText(b, w / 2, 285); });
const s1 = sign(trail, 10.6, 4.95, tag('올해 최고', '1,555.8원', '#fff', '#0e1a2b'), 11.5, TOP - 2.4, 2.4), s2 = sign(trail, 10.6, 4.95, tag('지금', '1,330.3원', '#ffd23f', '#0e1a2b'), 11.5, 2.6, 2.4);
// 불꽃
const SPN = 170, sp = new T3.InstancedMesh(new T3.BoxGeometry(.03, .26, .03), new T3.MeshBasicMaterial({ color: new T3.Color('#ffd070').multiplyScalar(3), toneMapped: false }), SPN); sp.frustumCulled = false; KR.add(sp);
// 스치는 빛줄기
const STN = 60, stk = new T3.InstancedMesh(new T3.BoxGeometry(.025, 3.2, .025), new T3.MeshBasicMaterial({ color: '#dff0ff', transparent: true, opacity: .5, toneMapped: false }), STN); stk.frustumCulled = false; KR.add(stk);
// 쏟아지는 달러
const CN = 150, cn = new T3.InstancedMesh(coinG, coinM, CN); cn.castShadow = cn.receiveShadow = true; cn.frustumCulled = false; KR.add(cn);

// ===== 대만 =====
const TW = new T3.Group(); TW.position.x = TWX; sc.add(TW); shaft(TW, '#2f7d6e', -16, 40); lights(TW, '#eafff4');
const tc = car(TW, ledP('#03110d', '#c9ffe9', '#ffd23f', '#ffb300'));
sign(tc.g, 3.1, .78, tex(1024, 258, (g, w, h) => { rr(g, 6, 6, w - 12, h - 12, 44); g.fillStyle = '#fff'; g.fill(); font(g, 178); g.fillStyle = '#0b5a47'; g.fillText('대만', w / 2, h / 2 + 10); }), 0, -.55, 1.25);
const tcn = new T3.InstancedMesh(coinG, coinM, 21); tcn.castShadow = tcn.receiveShadow = true; tcn.frustumCulled = false; tc.g.add(tcn);

// 대만: 출발선과 되돌린 이유
box(TW, 5.2, .06, .06, new T3.MeshBasicMaterial({ color: new T3.Color('#ff5a5f').multiplyScalar(1.8), toneMapped: false }), 0, -.04, 1.75).castShadow = false;
const why = [sign(TW, 3.7, .9, pill('외국인, 대만 주식 매도', '#e02434', '#fff'), 0, 1.95, 1.9), sign(TW, 3.7, .9, pill('미국과 금리 차 확대', '#e02434', '#fff'), 0, .95, 1.95)];

// ===== 한국 2막 =====
const rate = [0, 1, 2].map(i => sign(KR, 1.25, .5, pill('금리 인상 ' + (i + 1), '#ffd23f', '#0e1a2b', 640, 256), 1.95, 2.45 - i * .56, 1.75));
const wonT = tex(256, 256, (g, w) => { g.fillStyle = '#2f7df0'; g.fillRect(0, 0, w, w); g.strokeStyle = '#d9e8ff'; g.lineWidth = 14; g.beginPath(); g.arc(w / 2, w / 2, 100, 0, 7); g.stroke(); g.fillStyle = '#fff'; font(g, 160); g.fillText('₩', w / 2, w / 2 + 8); });
const WN = 8, wn = new T3.InstancedMesh(coinG, [mat('#5d9bff', .25, .7), mat('#fff', .35, .3, { map: wonT, emissive: '#0c2f6b', emissiveIntensity: .5 }), mat('#fff', .35, .3, { map: wonT })], WN); wn.frustumCulled = false; wn.castShadow = true; KR.add(wn);
// 1,310원대 받침 스프링
const spr = new T3.Group(); KR.add(spr); const coils = [-1.15, 1.15].map(x => { const pts = []; for (let i = 0; i <= 160; i++) { const a = i / 160 * Math.PI * 2 * 5; pts.push(new T3.Vector3(Math.cos(a) * .42, i / 160, Math.sin(a) * .42)); } const m = new T3.Mesh(new T3.TubeGeometry(new T3.CatmullRomCurve3(pts), 220, .075, 8), mat('#e8eef5', .2, .95)); m.position.set(x, GATE, .6); spr.add(m); return m; });
const plat = box(spr, 3.6, .14, 2.2, mat('#ffd23f', .4, .4), 0, 0, .3), sprT = [sign(spr, 2.35, .62, pill('수입업체 결제', '#ffd23f', '#0e1a2b', 900, 240), -1.22, 0, 2.1), sign(spr, 2.35, .62, pill('해외투자 환전', '#ffd23f', '#0e1a2b', 900, 240), 1.22, 0, 2.1)];
// 자물쇠 두 개
function lock(x, name) { const g = new T3.Group(); g.position.set(x, .84, 2.35); gate.add(g); const m = mat('#d8293a', .3, .55, { emissive: '#d8293a', emissiveIntensity: .25 }); box(g, 1.5, 1, .42, m);
  const s = new T3.Group(); s.position.y = .5; g.add(s); const st = mat('#dfe7f0', .2, .95), a = new T3.Mesh(new T3.TorusGeometry(.42, .1, 14, 36, Math.PI), st); a.position.y = .22; s.add(a); for (const k of [-.42, .42]) { const c = new T3.Mesh(new T3.CylinderGeometry(.1, .1, .3, 14), st); c.position.set(k, .08, 0); s.add(c); }
  sign(g, 1.4, .56, tex(560, 224, (q, w, h) => { font(q, 150); q.fillStyle = '#fff'; q.fillText(name, w / 2, h / 2 + 8); }), 0, 0, .23); return { g, m, s, v: null }; }
const L1 = lock(-1.05, '투자'), L2 = lock(1.05, '소비');
L1.v = sign(gate, 2.3, .78, pill('설비투자 +9.3%', '#1fae6b', '#fff', 900, 300), -1.15, 2.3, 3.1); L2.v = sign(gate, 2.3, .78, pill('민간소비 +1.1%', '#e02434', '#fff', 900, 300), 1.15, 2.3, 3.1);
const flow = [pill('국내 투자 → 달러 팔아 원화로', '#1b63d6', '#fff', 1400, 250), pill('소비 회복 → 금리 인상 가능', '#1b63d6', '#fff', 1400, 250)].map((x, i) => sign(gate, 4.5, .8, x, 0, 2.32, 2.9));
// 열쇠
const keyG = new T3.Group(); gate.add(keyG); { const m = mat('#ffcf3a', .2, .95, { emissive: '#a86a00', emissiveIntensity: .6 }); const a = new T3.Mesh(new T3.TorusGeometry(.42, .13, 14, 40), m); a.position.y = 1; keyG.add(a); box(keyG, .2, 1.5, .2, m, 0, -.1, 0); box(keyG, .42, .16, .18, m, .26, -.72, 0); box(keyG, .32, .16, .18, m, .22, -.42, 0); }
const keyL = sign(gate, 4.3, .8, pill('번 달러를 국내에서 쓰기', '#ffd23f', '#0e1a2b', 1340, 250), 0, 2.36, 2.9);

// ===== 기업 금고 =====
const VA = new T3.Group(); VA.position.x = VAX; sc.add(VA); lights(VA, '#ffe9c4');
{ const wall = mat('#3a4048', .5, .6), st = mat('#aab4c0', .25, .95), gd = mat('#d9a441', .3, .9); box(VA, 16, .3, 9, mat('#2a2622', .35, .4), 0, -.15, 0); box(VA, 16, 16, .3, wall, 0, 5, -3.2);
  const cy = (r, h, m, z) => { const c = new T3.Mesh(new T3.CylinderGeometry(r, r, h, 64), m); c.rotation.x = Math.PI / 2; c.position.set(0, 2.4, z); c.receiveShadow = true; VA.add(c); }; cy(3.3, .3, st, -2.9); cy(2.9, .4, mat('#59636f', .3, .9), -2.8); cy(.55, .8, gd, -2.5);
  for (let i = 0; i < 16; i++) { const a = i / 16 * 6.283, b = new T3.Mesh(new T3.SphereGeometry(.15, 16, 12), gd); b.position.set(3.05 * Math.cos(a), 2.4 + 3.05 * Math.sin(a), -2.7); VA.add(b); } }
const vb = new T3.Group(); VA.add(vb); box(vb, 4.3, 1.5, .26, mat('#11161e', .4, .6), 0, 3.35, 1.1).castShadow = false; const vled = tex(1024, 344, ledP('#0a0f05', '#fff0c2', '#ffd23f', '#ffb300')); sign(vb, 4.1, 1.38, vled, 0, 3.35, 1.25, 1.2);
sign(VA, 3.1, .78, pill('기업 외화 금고', '#fff', '#5a3a08', 1024, 258), 0, -.35, 3.1);
const VN = 270, vn = new T3.InstancedMesh(coinG, coinM, VN); vn.castShadow = vn.receiveShadow = true; vn.frustumCulled = false; VA.add(vn);

// ---------- 시간 → 상태 ----------
const S0 = D.stop, L = D.L, E = D.E, K = D.K, bump = (t, a, b, u = .5, d = .5) => ss(t, a, a + u) * (1 - ss(t, b, b + d));
const SEG = [[-1, 'KR'], [K.door, 'TW'], [K.home, 'KR'], [K.vault, 'VA'], [K.spring0, 'KR']];
const where = t => { let w = 'KR'; for (const [a, n] of SEG) if (t >= a + .24) w = n; return w; };
const CG = new T3.Color('#1fae6b');
function carY(t) { if (t < S0) return TOP * (1 - Math.pow(t / S0, 1.75)); const u = t - S0; let y = -.42 * Math.exp(-5.5 * u) * Math.sin(17 * u);
  if (t > K.hold) { const v = t - K.hold; y += -.16 * Math.exp(-3 * v) * Math.sin(20 * v); }
  y -= .5 * bump(t, K.conv + .55, L[7], .7); { const a = K.spring, k = ss(t, a, a + .55), v = Math.max(0, t - a - .55); y -= (1.32 * k + (v > 0 ? .26 * Math.exp(-3.2 * v) * Math.sin(12 * v) : 0)) * (1 - ss(t, L[10] - .1, L[10] + .5)); }
  if (t > K.keyin) y -= .22 * ss(t, K.keyin + .1, K.keyin + .5); return y; }
// 카메라 [시각, 위치(엘리베이터 바닥 기준), 보는 곳]
const CAM = [[0, 2.7, 8.4, 9.6, 0, 1.9, 0], [S0 - .9, 2.2, 7, 10.6, 0, 1.75, 0], [S0 - .12, .9, 3.2, 12.6, 0, 1.6, 0], [S0 + .5, .5, 2.8, 12.4, 0, 1.5, 0],
  [K.why + .15, -.6, 1, 14.9, 0, -1.2, 0], [E[0], -.9, .7, 14.5, 0, -1.25, 0], [L[1] + .3, -.6, 2, 11.6, 0, .9, 0], [K.wide + .7, 11, 19, 58, 3.8, 10.6, 0], [K.near - .05, 9.5, 18, 57, 3.8, 10.6, 0],
  [K.near + .75, 1.6, 3, 13, 0, 1.75, 0], [E[1], 1.2, 2.4, 12.6, 0, 1.75, 0], [L[2] + .5, 2.4, 1.6, 14.9, 0, -1.2, 0], [E[2], 1.7, 1, 14.5, 0, -1.25, 0], [L[3] + .2, .4, 2.6, 13, 0, 2.05, 0], [K.door + .2, .3, 2.5, 12.8, 0, 2.05, 0],
  [K.home + .25, -1, 2.6, 13.4, 0, 1.75, 0], [K.rate + .9, -.6, 2.4, 12.4, 0, 1.7, 0], [K.lesson, -.4, 2.3, 12.3, 0, 1.7, 0], [K.lesson + .7, -1.6, 1.4, 14.9, 0, -1.15, 0], [L[7], .6, 1, 14.5, 0, -1.15, 0], [K.vault + .2, .8, .9, 14.2, 0, -1.1, 0],
  [K.spring0 + .25, 2, 2.8, 14.9, 0, .6, 0], [K.spring + .1, 1.4, 1.6, 15.8, 0, -.4, 0], [E[9], .6, 1.2, 15.6, 0, -.45, 0], [L[10] + .5, -.5, 1.2, 14.6, 0, -1.1, 0], [L[11] - .1, -.6, 1, 14.4, 0, -1.2, 0],
  [L[11] + .6, 0, -2.6, 12.6, 0, -4.5, 0], [K.cond - .15, 0, -2.7, 12, 0, -4.5, 0], [K.cond + .55, 0, 1.2, 14.9, 0, -1.2, 0], [L[12] + 2.6, -1.4, 1.1, 14.6, 0, -1.2, 0], [K.cons + .4, 1.4, 1.1, 14.6, 0, -1.2, 0], [E[12], .4, 1, 14.8, 0, -1.2, 0],
  [K.inv, -1, 1, 14.4, -.2, -1.2, 0], [K.low, 1, 1, 14.4, .2, -1.2, 0], [E[14], .2, 1.3, 14.9, 0, -1.2, 0], [K.keyin - .2, -.5, .9, 14.7, 0, -1.2, 0], [K.end, 0, .9, 13.9, 0, -1.3, 0]];
const CTW = [[K.door + .3, 1.2, 2.6, 15, -.5, 1.5, 0], [K.surplus, .7, 2.4, 13.6, -.5, 1.45, 0], [K.grow, .3, 2.5, 13.4, -.5, 1.55, 0], [E[3], -.8, 2.3, 13, -.5, 1.55, 0], [K.back, .8, 2, 14, -.5, 1.3, 0], [E[4], -.4, 2.4, 13.2, -.5, 1.5, 0]];
const CVA = [[K.vault + .3, 2, 2.8, 15.5, -.5, 1.6, 0], [K.amount, 1, 2.4, 14, -.5, 1.5, 0], [K.spring0 + .3, -.8, 2.2, 13, -.5, 1.5, 0]];
function key(A, t) { let i = 0; while (i < A.length - 1 && A[i + 1][0] <= t) i++; const a = A[i], b = A[Math.min(i + 1, A.length - 1)], k = b === a ? 0 : ss(t, a[0], b[0]); return a.slice(1).map((v, j) => v + (b[j + 1] - v) * k); }
const M = new T3.Matrix4(), Q = new T3.Quaternion(), EU = new T3.Euler(), P = new T3.Vector3(), SC = new T3.Vector3();
const put = (m, i, x, y, z, rx, ry, rz, sx, sy, sz) => m.setMatrixAt(i, M.compose(P.set(x, y, z), Q.setFromEuler(EU.set(rx, ry, rz)), SC.set(sx, sy, sz)));

// ---------- 입 ----------
function mouthAt(who, t) { for (let i = 0; i < L.length; i++) if (D.who[i] === who && t >= L[i] - .02 && t < E[i]) { const m = D.mouth[i], f = clamp((t - L[i]) * 30, 0, m.length - 1), a = Math.floor(f), b = Math.min(a + 1, m.length - 1), k = f - a; return [m[a][0] + (m[b][0] - m[a][0]) * k, m[a][1] + (m[b][1] - m[a][1]) * k, 1]; } return [0, .8, 0]; }
function mouth(id, o, w, S, shock) { if (shock > 0) { o = o + (1 - o) * shock; w = w + (.6 - w) * shock; }
  const big = id === 'ha' ? .52 : 1; o *= big; w *= id === 'ha' ? .8 : 1; const x = 27 * w * S, h = 44 * o * S, u = 5 * o * S;
  const d = o < .06 ? `M${-x * .85} 0 Q0 ${9 * S} ${x * .85} 0 Q0 ${13 * S} ${-x * .85} 0Z` : `M${-x} 0 C${-x * .7} ${-u * 1.6} ${x * .7} ${-u * 1.6} ${x} 0 C${x * .98} ${h * .85} ${x * .5} ${h} 0 ${h} C${-x * .5} ${h} ${-x * .98} ${h * .85} ${-x} 0Z`;
  $(`#${id}-o`).setAttribute('d', d); $(`#${id}-c`).setAttribute('d', d);
  $(`#${id}-t`).setAttribute('height', o > .22 ? Math.min(9 * S, h * .3) + u : 0); $(`#${id}-g`).setAttribute('cy', h * 1.02); $(`#${id}-g`).setAttribute('rx', x * .62); $(`#${id}-g`).setAttribute('ry', o > .3 ? h * .36 : 0); }
function face(who, id, t, S) { const [o, w, on] = mouthAt(who, t), shock = Math.max(ss(t, S0 - .75, S0 - .35) * .75, ss(t, S0 - .06, S0)) * (1 - ss(t, S0 + .15, S0 + .3)), mine = on ? shock * .35 : shock;
  mouth(id, o, w, S, mine); const bl = (t % 3.1 > 2.95 || (who === 'H' && (t + 1.3) % 3.7 > 3.55)) && shock < .1 ? .1 : 1 + .28 * shock;
  $(`#${id}-eyes`).setAttribute('transform', `translate(0 ${D.eye[who]}) scale(1 ${bl}) translate(0 ${-D.eye[who]})`);
  $(`#${id}-brow`).setAttribute('transform', `translate(0 ${-9 * o * on - 15 * shock})`); return { o, on, shock }; }
function place(sel, x, y, s, r, sq) { $(sel).style.transform = `translate(${x}px,${y}px) rotate(${r}deg) scale(${s * (1 + sq)},${s * (1 - sq)})`; }
function proj(x, y, z) { P.set(x, y, z).project(cam); return [(P.x + 1) * W / 2, (1 - P.y) * H / 2]; }

let lastT = 0;
const fly = (i, a) => { const k = clamp(a / .75), sm = k * k * (3 - 2 * k); return [(-1.35 + (i % 4) * .9), sm]; };
function draw(t) { lastT = t; const loc = where(t), tw = loc === 'TW', va = loc === 'VA', y = carY(t);
  KR.visible = loc === 'KR'; TW.visible = tw; VA.visible = va;
  let c, X = 0, Y = y;
  if (tw) { X = TWX; const g = ss(t, K.grow + .25, K.grow + 1.15), up = ss(t, K.back - .15, K.back + .9), dn = -2.1 * ss(t, K.drop, K.drop + .9) * (1 - up) + (t > K.back + .9 ? .1 * Math.exp(-4 * (t - K.back - .9)) * Math.sin(16 * (t - K.back - .9)) : 0); Y = dn; tc.g.position.y = dn;
    if (t < L[4] - .1) tc.led.go('경상흑자 (GDP 대비)', (12.1 + 9.1 * g).toFixed(1) + '%'); else if (t < K.drop + .15) tc.led.go('1달러 = 대만달러', '32.78'); else if (t < K.back + .75) tc.led.go('대만달러 가치', up > .05 ? '도로 하락' : '강세!'); else tc.led.go('1달러 = 대만달러', '33.04');
    show(why[0], popIO(t, K.sell, K.home + .3)); show(why[1], popIO(t, K.gap, K.home + .3));
    for (let i = 0; i < 21; i++) { const t0 = i < 12 ? K.surplus - .25 + i * .035 : K.grow + .2 + (i - 12) * .1, k = clamp((t - t0) / .24), dy = (1 - k * k) * 2.2, col = i % 3, row = Math.floor(i / 3); put(tcn, i, (col - 1) * .92 + (rnd(i) - .5) * .06, .15 + row * .3 + dy, .35 + (rnd(i + 40) - .5) * .1, .0, rnd(i) * 6, 0, k > 0 ? .43 : 1e-4, .27, k > 0 ? .43 : 1e-4); } tcn.instanceMatrix.needsUpdate = true;
    c = key(CTW, t); }
  else if (va) { X = VAX; Y = 0; c = key(CVA, t); const g = ss(t, K.amount - .1, K.amount + 1.1); if (t < K.amount - .35) vled.go('원화로 바꾸는 신호', '아직 약함'); else vled.go('기업 외화예금', Math.round(1384 * g).toLocaleString('ko-KR') + '억 달러');
    for (let i = 0; i < VN; i++) { const col = i % 18, row = Math.floor(i / 18), cx = (col % 6 - 2.5) * .78, cz = 1.7 - Math.floor(col / 6) * .85, hmax = 5 + Math.floor(rnd(col + 3) * 4) + Math.floor(col / 6) * 3, vis = row < hmax, t0 = row < 3 ? K.vault : K.amount - .15 + (row - 3) * .1 + rnd(i) * .1, k = clamp((t - t0) / .22), on = vis && k > 0; put(vn, i, cx + (rnd(i) - .5) * .05, .1 + row * .2 + (1 - k * k) * 1.8, cz, 0, rnd(i) * 6, 0, on ? .36 : 1e-4, .18, on ? .36 : 1e-4); } vn.instanceMatrix.needsUpdate = true; }
  else { c = key(CAM, t);
    if (t > K.spring && t < L[10]) kc.led.go('신한투자증권 전망', '1,310원대'); else kc.led.go('원/달러 환율', Math.round(t < S0 ? D.now + y * 10 : D.now).toLocaleString('ko-KR') + '원');
    rate.forEach((m, i) => show(m, popIO(t, K.rate + i * .28, K.lesson)));
    wn.visible = t > K.conv - .05 && t < L[7] + .6; if (wn.visible) { const off = 1 - ss(t, L[7], L[7] + .4); for (let i = 0; i < WN; i++) { const a = t - K.conv - i * .07, [gx, k] = fly(i, a), ty = y - .62 - Math.floor(i / 4) * .8, s = a > 0 ? .4 * off : 0; put(wn, i, gx + Math.sin(k * 3.14) * .3, GATE + .7 + (ty - GATE - .7) * k, 1.5, Math.PI / 2 + (1 - k) * 9, Math.PI / 2 * 0, 0, Math.max(1e-4, s), .16, Math.max(1e-4, s)); } wn.instanceMatrix.needsUpdate = true; }
    const sk = bump(t, K.spring0 + .1, L[10], .3, .4); spr.visible = sk > .01; if (spr.visible) { const top = Math.min(GATE + 1.75 * sk, y - .3); plat.position.y = top; coils.forEach(m => m.scale.y = Math.max(.05, top - GATE)); sprT.forEach((m, i) => { m.position.y = top - .55; show(m, popIO(t, i ? K.over : K.imp, L[10])); }); }
    const lk = back(t, K.cond + .35, .35), h1 = bump(t, L[12], K.cons - .1, .2, .2), h2 = bump(t, K.cons, K.both, .2, .2), both = t > K.both && t < E[12] ? .08 * Math.abs(Math.sin((t - K.both) * 9)) : 0;
    const op = ss(t, K.inv + .5, K.inv + .9), fin = ss(t, K.keyin, K.keyin + .35), sh2 = t > K.low && t < K.low + .6 ? Math.exp(-5 * (t - K.low)) * Math.sin((t - K.low) * 50) : t > K.wallet && t < K.wallet + .6 ? Math.exp(-5 * (t - K.wallet)) * Math.sin((t - K.wallet) * 50) : 0;
    show(L1.g, .84 * lk * (1 + .1 * h1 + both)); show(L2.g, .84 * back(t, K.cond + .55, .35) * (1 + .1 * h2 + both)); L1.s.position.y = .5 + .2 * op; L1.s.rotation.y = .5 * op; L2.s.position.y = .5 + .12 * fin; L2.g.rotation.z = .16 * sh2;
    L1.m.color.set('#d8293a').lerp(CG, op); L1.m.emissive.copy(L1.m.color); L2.m.emissiveIntensity = .25 + .5 * Math.abs(sh2) + .5 * fin;
    show(flow[0], popIO(t, K.need, K.cons - .15)); show(flow[1], popIO(t, K.cons + .1, E[12])); show(L1.v, popIO(t, K.inv, L[15] - .05)); show(L2.v, popIO(t, K.low - .1, L[15] - .05));
    const kk = ss(t, K.keyin - .45, K.keyin); keyG.visible = t > K.use - .1; keyG.position.set(1.5 * kk, 1.05 - .2 * kk, 2.95); keyG.scale.setScalar(Math.max(1e-3, 0.62 * back(t, K.use - .1, .4))); keyG.rotation.set(0, (1 - kk) * t * 3.2, 0); show(keyL, popIO(t, K.use, K.end + 9));
    slabs[0].position.x = -.34 * fin; slabs[1].position.x = .34 * fin; gl.intensity = 40 + 160 * fin; }
  kc.g.position.y = y;
  krS.position.y = y + 8; krS.target.position.y = y;
  const u = t - S0, sh = (u > 0 && u < .7 ? .34 * Math.exp(-6 * u) : 0) + (t < S0 ? .05 * (t / S0) ** 2 : 0) + (t > K.hold && t < K.hold + .5 ? .1 * Math.exp(-6 * (t - K.hold)) : 0) + (t > K.back + .85 && t < K.back + 1.3 ? .12 * Math.exp(-7 * (t - K.back - .85)) : 0) + (t > K.keyin && t < K.keyin + .6 ? .13 * Math.exp(-5 * (t - K.keyin)) : 0);
  const sx = sh * Math.sin(t * 83), sy = sh * Math.sin(t * 97 + 1);
  cam.fov = 48 + (t < S0 ? 16 * (t / S0) ** 2 : 16 * Math.exp(-9 * Math.max(0, u))); cam.updateProjectionMatrix();
  const base = tw ? Y * .45 : va || u > 0 ? 0 : y; cam.position.set(X + c[0] + sx, base + c[1] + sy, c[2]); cam.lookAt(X + c[3] + sx * .5, base + c[4] + sy * .5, c[5]);
  // 문: '못 깨요'와 동전이 쌓일 때 붉게 경고
  const al = Math.max(ss(t, S0 + .15, S0 + .35) * (1 - ss(t, L[1], L[1] + .4)), bump(t, L[2] + .4, K.vault, .3), bump(t, K.low, L[15], .2)), pl = al * (.6 + .4 * Math.sin(t * 15)); red.intensity = 24 * pl; redG.material.opacity = .55 * pl; const kn = t > K.break && t < K.break + .5 ? Math.exp(-6 * (t - K.break)) * Math.sin((t - K.break) * 45) : 0; gate.position.x = .12 * kn; gp.scale.setScalar(1 + .14 * Math.abs(kn) + .03 * pl);
  // 올해 내려온 길
  const tk = ss(t, K.wide + .55, K.near - .55), vis = t > K.wide && t < K.near + .1; trail.visible = vis; const len = Math.max(.05, (TOP - 2.4) * tk); tb.scale.y = len; tb.position.set(4.6, TOP - len / 2, 2.2); ta.position.set(4.6, TOP - len - .9, 2.2);
  const q1 = back(t, K.wide + .4, .35), q2 = back(t, K.near - .6, .3); s1.scale.setScalar(Math.max(1e-3, q1)); s2.scale.setScalar(Math.max(1e-3, q2));
  // 불꽃·빛줄기
  sp.visible = t > S0 - .5 && t < S0 + .7; if (sp.visible) { for (let i = 0; i < SPN; i++) { const b = S0 - .45 + .75 * rnd(i), a = t - b, s = i % 2 ? 1 : -1, life = .3 + .3 * rnd(i + 7); const v = 3 + 6 * rnd(i + 3), on = a > 0 && a < life; put(sp, i, s * (1.75 + a * v * .22), carY(b) + (i % 4 < 2 ? 0 : 2.7) + a * v - 6 * a * a, .1 + a * (rnd(i + 11) * 6 - 1), .4 * s, 0, -s * .5 - a, on ? 1 : 1e-4, on ? 1 - a / life : 1e-4, on ? 1 : 1e-4); } sp.instanceMatrix.needsUpdate = true; }
  stk.visible = t < S0; if (stk.visible) { for (let i = 0; i < STN; i++) put(stk, i, (rnd(i) > .5 ? 1 : -1) * (1.7 + 1 * rnd(i + 2)), Math.floor((y + 8) / 17) * 17 + ((rnd(i + 5) * 17)) - (rnd(i + 5) * 17 > ((y + 8) % 17 + 17) % 17 ? 17 : 0) + 0, 1 + 3.4 * rnd(i + 8), 0, 0, 0, 1, .4 + t / S0, 1); stk.material.opacity = .15 + .5 * (t / S0); stk.instanceMatrix.needsUpdate = true; }
  // 동전: 통로 앞쪽으로 떨어져 문 위에 쌓인다
  cn.visible = t > L[2] && t < K.vault + .5; if (cn.visible) { for (let i = 0; i < CN; i++) { const t0 = L[2] + .05 + (E[2] - L[2] - .55) * i / CN, a = t - t0, lay = Math.floor(i / 30), R = .34, gx = -2.2 + (i % 30 % 6) * .88 + (rnd(i) - .5) * .5, gz = -1.4 + Math.floor((i % 30) / 6) * .8 + (rnd(i + 60) - .5) * .4, end = GATE + .08 + lay * .15 + .1 * rnd(i + 4), fy = 8 - 13 * a * a - 3 * a, rest = fy <= end; const tilt = (rnd(i + 90) - .5) * .5;
      const bt = rest ? a - .7 : 0, hop = bt > 0 && bt < .16 ? .22 * Math.sin(Math.PI * bt / .16) : 0;
      put(cn, i, gx, (rest ? end + hop : fy), gz, rest ? tilt : a * 9 + i, rnd(i) * 6, rest ? tilt * .7 : a * 6, a > 0 ? R : 1e-4, .1, a > 0 ? R : 1e-4); } cn.instanceMatrix.needsUpdate = true; }
  ren.render(sc, cam);

  // ---------- 인물(화면 위 그림) — 엘리베이터 안 자리를 따라가고, 멀어지면 앞으로 튀어나온다 ----------
  const out = loc !== 'KR' ? 1 : Math.max(ss(t, K.wide, K.wide + .45) * (1 - ss(t, K.near + .15, K.near + .7)), ss(t, L[11] - .05, L[11] + .3) * (1 - ss(t, K.cond, K.cond + .5)), ss(t, K.cta, K.cta + .4)); const f = (w, i, s) => face(w, i, t, s);
  const A = f('T', 'ha', 1.25), B = f('H', 'ju', 1.25);
  const [ax, ay] = proj(-.72, y + .0, .75), [bx, by] = proj(.86, y + .0, .75), [ux, uy] = proj(-.72, y + 1, .75), unit = Math.hypot(ax - ux, ay - uy);
  const flo = t < S0 ? -unit * .28 * ss(t, .1, S0 * .8) : 0, sq = u > 0 && u < .35 ? .22 * Math.exp(-9 * u) * Math.cos(u * 26) : 0;
  const mix = (a, b) => a + (b - a) * out, sT = unit * 1.95 / 360, sJ = unit * 1.45 / 240;
  const bob = (z) => z.on ? -10 * z.o : 0, sw = t < S0 ? 7 * Math.sin(t * 13) * (t / S0) : 0;
  place('#pT', mix(ax, 185), mix(ay + flo, 1400) + bob(A) * 1, mix(sT, 1.12) * (1 + .05 * (A.on ? 1 : 0)), sw + (A.on ? 2.4 * Math.sin(t * 5.5) : 0), sq + .03 * A.o * A.on * -1);
  place('#pH', bx, by + flo * 1.5 + bob(B), sJ * (1 + .08 * (B.on ? 1 : 0)), -sw * 1.6 + (B.on ? 4 * Math.sin(t * 6.5) : 0), sq * 1.3 - .05 * B.o * B.on);
  $('#pH').style.opacity = 1 - clamp(out * 2.5);
  // 화면 전환: 엘리베이터 문
  let dc = 0; for (const [a] of SEG.slice(1)) dc = Math.max(dc, ss(t, a, a + .22) * (1 - ss(t, a + .5, a + .85)));
  dc = Math.max(dc, ss(t, K.cta, K.cta + .22));
  $('#dl').style.transform = `translateX(${-100 + 100 * dc}%)`; $('#dr').style.transform = `translateX(${100 - 100 * dc}%)`; $('#doors').style.visibility = dc > .001 ? 'visible' : 'hidden';
  const hs = $('#hsub'); let hi = 0; D.heads.forEach(([a], i) => { if (t >= a) hi = i; }); const [h0, ht, hc] = D.heads[hi], a3 = t - (hi ? h0 : K.door); if (hs.textContent !== ht) { hs.textContent = ht; } hs.style.background = hc; hs.style.transform = `scale(${1 + (a3 > 0 && a3 < .9 ? .16 * Math.abs(Math.sin(a3 * 10)) : 0)})`;
  D.notes.forEach(([a, b], i) => { $('#n' + i).style.opacity = ss(t, a, a + .2) * (1 - ss(t, b - .15, b)); });
  // 마무리: 닫힌 문 위에서 버튼이 눌린다
  for (const [id, a, p, c0, c1] of [['#ctaSub', K.cta + .3, K.sub + .25, '#e5202e', '#26364d'], ['#ctaLike', K.cta + .5, K.like + .25, '#3d4d63', '#1b63d6']]) { const e = $(id), w = t - p, on = back(t, a, .4), hit = w > -.12 && w < .16 ? .14 * (1 - Math.abs(w - .02) / .14) : 0, idle = w < -.12 ? .025 * Math.sin(t * 9) : 0;
    e.style.opacity = t > a ? 1 : 0; e.style.transform = `scale(${on * (1 - hit + idle)})`; e.style.background = w > 0 ? c1 : c0; const r = clamp(w / .5), i = e.querySelector('i'); i.style.opacity = w > 0 ? 1 - r : 0; i.style.transform = `scale(${1 + .3 * r})`; }
  $('#ctaSub b').textContent = t > K.sub + .25 ? '구독중 ✓' : '구독';
}
draw(0);
Promise.all([900, 800].map(w => document.fonts.load(`${w} 80px PretendardHF`, '환율1'))).then(() => { paints.forEach(f => f()); draw(lastT); });
